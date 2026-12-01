#!/usr/bin/env python3
"""Persist a poll failure with optimistic concurrency control.

Why this exists
---------------
The old workflow failure step did `git add automation/state && git commit &&
git push || { git pull --rebase --autostash --no-edit && git push; }`. That is
unsafe in three ways:

  1. It staged the WHOLE state directory. On the failure path a stale local
     queue.json / processed.json could be committed over a concurrent writer.
  2. `consecutive_failures` was computed from the runner's stale health.json,
     so two concurrent failures both wrote "1" and one increment was lost.
  3. A rebase conflict on errors.md / health.json stopped the rebase, so the
     push never happened and the failure record vanished with the runner.

This script instead recomputes the failure delta from the REMOTE branch tip on
every attempt, stages ONLY errors.md and health.json, and retries a bounded
number of times after a rejected push. It is an optimistic CAS loop: a losing
writer never overwrites a winning writer's state.

It never executes tasks, never calls any API outside git, never deletes files,
never touches .github/workflows/, and never stages queue/processed/baseline.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

COMMIT_PREFIX = "chore(auto): record poll failure state (breaker + errors.md)"
STATE_FILES = ("automation/state/errors.md", "automation/state/health.json")


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    process = subprocess.run(
        ["git", *args], cwd=str(root), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if check and process.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed ({process.returncode}): "
            f"{process.stdout}{process.stderr}"
        )
    return process


def remote_text(root: Path, ref: str, path: str) -> str | None:
    """Read a file from the remote ref without checking out the branch."""
    result = git(root, "show", f"{ref}:{path}", check=False)
    if result.returncode != 0:
        return None
    return result.stdout


def append_error(current: str | None, message: str, at: str) -> str:
    """Append one failure line, idempotently."""
    body = current or (
        "# 自动化错误记录\n\n"
        "只追加，不删除。每行格式：`- UTC时间 | 错误原因`。"
        "连续 3 次失败后 `health.json` 会置 `paused=true`，"
        "所有扫描暂停，需人工确认后恢复。单次运行内不重试。\n\n"
        "暂无错误记录。\n"
    )
    if not body.endswith("\n"):
        body += "\n"
    line = f"- {at} | {message}"
    # A second writer may have recorded the very same failure. Do not double it.
    if line in body:
        return body
    return body + line + "\n"


def bump_health(current: str | None, message: str, at: str, max_failures: int) -> str:
    """Increment the breaker from the REMOTE value, never from a local copy."""
    if current:
        try:
            health = json.loads(current)
        except (ValueError, TypeError):
            health = {}
    else:
        health = {}
    if not isinstance(health, dict):
        health = {}

    count = int(health.get("consecutive_failures", 0) or 0) + 1
    health["consecutive_failures"] = count
    health["last_failure_at"] = at
    health["last_error"] = message
    health.setdefault("max_consecutive_failures", max_failures)
    if count >= int(health.get("max_consecutive_failures", max_failures)):
        health["paused"] = True
        # paused_at is the audit timestamp; never overwrite an earlier pause.
        health.setdefault("paused_at", at)
    return json.dumps(health, ensure_ascii=False, indent=2) + "\n"


def write_state(root: Path, errors: str, health: str) -> None:
    for relative, content in zip(STATE_FILES, (errors, health)):
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def stage_only_state(root: Path) -> bool:
    """Stage only errors.md / health.json. Return False when nothing changed."""
    patched = git(root, "add", "--", *STATE_FILES)
    if patched.returncode != 0:
        raise RuntimeError(f"git add failed: {patched.stderr}")
    diff = git(root, "diff", "--cached", "--quiet", check=False)
    return diff.returncode != 0


def undo_own_commit(root: Path) -> None:
    """Undo the commit created by the previous failed attempt, keeping edits staged."""
    subject = git(root, "log", "-1", "--format=%s").stdout.strip()
    if not subject.startswith(COMMIT_PREFIX):
        raise RuntimeError(
            f"refusing to reset HEAD: unexpected commit subject {subject!r}"
        )
    git(root, "reset", "--soft", "HEAD~1")


def persist(
    root: Path, message: str, branch: str, at: str,
    max_failures: int, max_retries: int,
) -> dict:
    git(root, "fetch", "origin", branch)
    attempts = []
    for attempt in range(1, max_retries + 1):
        remote_ref = "FETCH_HEAD"
        errors = remote_text(root, remote_ref, STATE_FILES[0])
        health = remote_text(root, remote_ref, STATE_FILES[1])
        write_state(root, append_error(errors, message, at),
                    bump_health(health, message, at, max_failures))

        if not stage_only_state(root):
            return {"status": "noop", "attempts": attempts,
                    "reason": "state already current on remote"}
        git(root, "commit", "-m", COMMIT_PREFIX)
        push = git(root, "push", "origin", f"HEAD:{branch}", check=False)
        if push.returncode == 0:
            return {"status": "pushed", "attempts": attempts,
                    "consecutive_failures": json.loads(
                        (root / STATE_FILES[1]).read_text(encoding="utf-8")
                    )["consecutive_failures"]}
        attempts.append({
            "attempt": attempt,
            "push_error": (push.stdout + push.stderr).strip()[-300:],
        })
        if attempt == max_retries:
            break
        # Our commit was rejected. Roll back to its parent (after verifying it
        # is OUR commit), fetch the NEW remote tip, and move HEAD onto it.
        # Without the reset --mixed, the next commit would be based on the old
        # parent and every retry would fail as a non-fast-forward forever.
        undo_own_commit(root)
        git(root, "fetch", "origin", branch)
        git(root, "reset", "--mixed", "FETCH_HEAD")
        git(root, "rebase", "--abort", check=False)  # clear a stale rebase left by an old step
    return {"status": "failed_after_retries", "attempts": attempts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository checkout root")
    parser.add_argument("--message", required=True, help="failure reason from the poll step")
    parser.add_argument("--branch", default="main", help="target branch")
    parser.add_argument("--at", default=None, help="UTC timestamp (for deterministic tests)")
    parser.add_argument("--max-retries", type=int, default=5)
    parser.add_argument("--max-failures", type=int, default=3)
    args = parser.parse_args()

    from datetime import datetime, timezone
    at = args.at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        result = persist(Path(args.root).resolve(), args.message, args.branch,
                         at, args.max_failures, args.max_retries)
    except Exception as exc:
        print(f"persist-failure ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] != "failed_after_retries" else 1


if __name__ == "__main__":
    raise SystemExit(main())
