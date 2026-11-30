
const fs = require('node:fs');
const path = require('node:path');
const { execFile } = require('node:child_process');

const projectDir = __dirname;
const tasksDir = path.join(projectDir, 'tasks');

let previous = '';
let running = false;

function readField(content, names) {
  for (const name of names) {
    const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const pattern = new RegExp(
      '^\\s*(?:[-*]\\s*)?(?:\\*\\*)?' +
      escaped +
      '(?:\\*\\*)?\\s*[:：]\\s*(.+)$',
      'im'
    );
    const match = content.match(pattern);
    if (match) {
      return match[1].replace(/\*\*/g, '').trim();
    }
  }
  return '未填写';
}

function checkTasks() {
  try {
    const files = fs.readdirSync(tasksDir)
      .filter(name => name.endsWith('.md'))
      .sort();

    const snapshot = files.map(name => {
      const stat = fs.statSync(path.join(tasksDir, name));
      return `${name}:${stat.size}:${stat.mtimeMs}`;
    }).join('|');

    if (snapshot === previous) return;
    previous = snapshot;

    console.log('\n===== AI 团队任务列表 =====');

    for (const name of files) {
      if (name.toLowerCase() === 'readme.md') continue;

      const content = fs.readFileSync(
        path.join(tasksDir, name), 'utf8'
      );

      const number = name.match(/^(\d+)/)?.[1] || '未编号';
      const owner = readField(content, [
        '负责人', '执行者', 'Owner', 'Assignee'
      ]);
      const status = readField(content, [
        '任务状态', '状态', 'Status'
      ]);

      console.log(`\n任务编号：${number}`);
      console.log(`文件：${name}`);
      console.log(`负责人：${owner}`);
      console.log(`状态：${status}`);
    }

    console.log('\n==========================');
  } catch (error) {
    console.error('读取任务失败：', error.message);
  }
}

function syncTasks() {
  if (running) return;
  running = true;

  execFile(
    'git',
    ['pull', '--ff-only'],
    { cwd: projectDir, timeout: 20000 },
    (error, stdout, stderr) => {
      if (error) {
        console.error(
          'GitHub 同步失败：',
          stderr || error.message
        );
      } else {
        console.log('GitHub 同步：', stdout.trim());
        checkTasks();
      }
      running = false;
    }
  );
}

console.log('AI Team Dispatcher 已启动');
syncTasks();
setInterval(syncTasks, 30000);
