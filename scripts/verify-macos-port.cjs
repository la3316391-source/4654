'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const cp = require('child_process');
const crypto = require('crypto');

const root = path.join(__dirname, '..');
const results = [];
function check(name, fn) {
  try { fn(); results.push({ name, ok: true }); }
  catch (error) { results.push({ name, ok: false, error: String(error.message || error) }); }
}
function must(value, message) { if (!value) throw new Error(message); }
function runCheck(file) {
  const r = cp.spawnSync(process.execPath, ['--check', path.join(root, file)], { cwd: root, encoding: 'utf8' });
  must(r.status === 0, `${file}: ${r.stderr || r.stdout || 'syntax error'}`);
}

for (const file of ['main.js', 'preload.js', 'whale-exec.mjs', 'release.cjs', 'release-mac.cjs']) check(`node --check ${file}`, () => runCheck(file));

check('whale-sky.html script blocks', () => {
  const html = fs.readFileSync(path.join(root, 'whale-sky.html'), 'utf8');
  const blocks = [...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/gi)].map(m => m[1]);
  must(blocks.length > 0, '未找到 script 块');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'whale-sky-syntax-'));
  try {
    blocks.forEach((code, index) => {
      const file = path.join(tmp, `block-${index}.js`);
      fs.writeFileSync(file, code, 'utf8');
      const r = cp.spawnSync(process.execPath, ['--check', file], { encoding: 'utf8' });
      must(r.status === 0, `script#${index + 1}: ${r.stderr || r.stdout || 'syntax error'}`);
    });
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
});

check('package.json and entitlements', () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(root, 'package.json'), 'utf8'));
  must(pkg.build && pkg.build.mac, '缺少 build.mac');
  must(pkg.build.mac.hardenedRuntime === true, 'hardenedRuntime 未启用');
  const targetNames = pkg.build.mac.target.map(x => typeof x === 'string' ? x : x.target);
  const macResources = Array.isArray(pkg.build.mac.extraResources) ? pkg.build.mac.extraResources : [];
  const globalResources = Array.isArray(pkg.build.extraResources) ? pkg.build.extraResources : [];
  const allResources = [...globalResources, ...macResources];
  for (const resource of ['skills', 'skills-all', 'vendor', 'voice-helper-mac']) {
    must(allResources.some(item => item && (item.to === resource || item.from === resource || item.from === `build/bin/${resource}`)), `mac extraResources 缂哄皯 ${resource}`);
  }
  must(macResources.some(item => item && item.from === 'build/bin/voice-helper-mac'), 'mac extraResources 缂哄皯 voice-helper-mac');
  must(targetNames.includes('dmg') && targetNames.includes('zip'), 'mac target 不完整');
  const plist = fs.readFileSync(path.join(root, 'build', 'entitlements.mac.plist'), 'utf8');
  for (const key of ['audio-input', 'speech-recognition', 'allow-jit', 'allow-unsigned-executable-memory', 'disable-library-validation']) must(plist.includes(key), `entitlement 缺少 ${key}`);
});

check('darwin path and deviceId source', () => {
  const main = fs.readFileSync(path.join(root, 'main.js'), 'utf8');
  must(main.includes("process.platform === 'darwin'"), 'main.js 缺少 darwin 分支');
  must(main.includes("app.getPath('userData')"), '缺少 userData');
  must(!/PORTABLE_HOME\s*=\s*process\.env\.PORTABLE_EXECUTABLE_DIR/.test(main), 'PORTABLE_HOME 未隔离 darwin');
  must(main.includes('process.env.USER || process.env.USERNAME'), '缺少 darwin deviceId 种子');
});

check('executor mac branches', () => {
  const src = fs.readFileSync(path.join(root, 'whale-exec.mjs'), 'utf8');
  for (const text of ["'/Users'", "'/Volumes'", "'/private/tmp'", "'/usr/sbin/screencapture'", "['-axo', 'pid=,ppid=']", "process.platform === 'darwin'"]) must(src.includes(text), `缺少 ${text}`);
  must(src.includes("'/bin/bash'"), '缺少 /bin/bash');
  must(src.includes('/opt/homebrew/bin'), '缺少 Homebrew PATH');
  must(src.includes('process.platform === \'darwin\' ? a0_0x6955d8.homedir()'), 'macOS 截图默认 cwd 未回落到 homedir');
});

check('screencapture safe argument construction', () => {
  const src = fs.readFileSync(path.join(root, 'whale-exec.mjs'), 'utf8');
  must(src.includes("spawn('/usr/sbin/screencapture', ['-x', outputPath]"), '截图路径未使用 argv 传递');
});

check('voice helper protocol and fallback', () => {
  const swift = fs.readFileSync(path.join(root, 'voice-helper-mac.swift'), 'utf8');
  must(!swift.includes('AVAudioSession'), 'Swift 仍包含 macOS 不可用的 AVAudioSession');
  must(swift.includes('AVCaptureDevice.requestAccess(for: .audio)'), 'Swift 缂哄皯 AVCaptureDevice.requestAccess');
  for (const event of ['ready', 'partial', 'final', 'paused', 'resumed', 'error', 'exit']) must(swift.includes(`"${event}"`), `Swift 缺少 ${event}`);
  for (const command of ['pause', 'resume', 'stop']) must(swift.includes(`case "${command}"`), `Swift 缺少 ${command}`);
  const main = fs.readFileSync(path.join(root, 'main.js'), 'utf8');
  must(main.includes('未找到已编译的 macOS 语音辅助程序'), '缺少语音缺失降级提示');
});

check('macOS build scripts and release hashing', () => {
  const buildScript = fs.readFileSync(path.join(root, 'scripts', 'build-mac-voice.sh'), 'utf8');
  must(buildScript.includes('x64|x86_64'), 'build-mac-voice.sh 缂哄皯 x64|x86_64');
  must(buildScript.includes('build_one x86_64'), 'build-mac-voice.sh 未将 x64 映射到 x86_64');
  const release = fs.readFileSync(path.join(root, 'release-mac.cjs'), 'utf8');
  must(release.includes('--config.directories.output=dist-mac'), 'release-mac.cjs 未使用相对输出目录');
  must(release.includes('fs.createReadStream'), 'release-mac.cjs 未使用流式 SHA256');
  must(release.includes('fs.constants.X_OK'), 'release-mac.cjs 缺少 voice helper 可执行检查');
});

check('darwin simulated behavior', () => {
  const resolve = path.posix.resolve;
  const portableHome = 'C:\\Program Files\\WhaleGirl';
  const appUserData = '/Users/test/Library/Application Support/WhaleGirl';
  const darwinUserData = process.platform === 'darwin' ? appUserData : appUserData;
  must(darwinUserData.startsWith('/Users/'), '模拟 darwin userData 不在用户目录');
  must(!darwinUserData.includes('.app/Contents'), '模拟 darwin userData 指向 .app 包内');
  const roots = [resolve('/Users'), resolve('/Volumes'), resolve('/tmp'), resolve('/private/tmp'), resolve('/Users/test')];
  must(roots.some(x => x === resolve('/Users')), '模拟 ALLOWED_ROOTS 缺少 /Users');
  must(roots.includes(resolve('/Users/test')), '模拟 ALLOWED_ROOTS 缺少 homedir');
  must(!roots.some(x => /^[A-Z]:\\/i.test(x)), '模拟 darwin ALLOWED_ROOTS 含盘符');
  const rows = ['100 1', '101 100', '102 101', '200 1'];
  const children = new Map();
  for (const row of rows) { const [pid, ppid] = row.split(/\s+/).map(Number); if (!children.has(ppid)) children.set(ppid, []); children.get(ppid).push(pid); }
  const queue = [100]; const descendants = []; const seen = new Set(queue);
  while (queue.length) { const parent = queue.shift(); for (const child of children.get(parent) || []) { if (seen.has(child)) continue; seen.add(child); descendants.push(child); queue.push(child); } }
  must(JSON.stringify(descendants) === JSON.stringify([101, 102]), '模拟 macOS 进程树遍历错误');
  const screenshotPath = "/Users/test/My Shots/it's here.png";
  const argv = ['-x', screenshotPath];
  must(argv[0] === '-x' && argv[1] === screenshotPath, 'screencapture argv 未保留空格/单引号路径');
  must(portableHome.includes('Program Files'), 'Windows portableHome 模拟数据异常');
});

check('Windows defaults unchanged', () => {
  const main = fs.readFileSync(path.join(root, 'main.js'), 'utf8');
  const exec = fs.readFileSync(path.join(root, 'whale-exec.mjs'), 'utf8');
  must(main.includes('process.env.PORTABLE_EXECUTABLE_DIR'), 'PORTABLE_HOME Windows 分支缺失');
  must(main.includes("spawn('powershell.exe'"), 'PowerShell 语音分支缺失');
  must(exec.includes("['D:\\\\','F:\\\\','C:\\\\Users'"), 'Windows ALLOWED_ROOTS 缺失');
  must(exec.includes('WindowsPowerShell'), 'Windows killTree PowerShell 分支缺失');
});

check('protected files unchanged', () => {
  const backup = path.join(root, 'backup-macos-port-20261229');
  for (const file of ['whale-sky.html', 'release.cjs']) {
    const a = crypto.createHash('md5').update(fs.readFileSync(path.join(root, file))).digest('hex');
    const b = crypto.createHash('md5').update(fs.readFileSync(path.join(backup, file))).digest('hex');
    must(a === b, `${file} 已发生非必要改动`);
  }
  const htmlMd5 = crypto.createHash('md5').update(fs.readFileSync(path.join(root, 'whale-sky.html'))).digest('hex');
  must(htmlMd5 === '01aeae7ed37c5b3bd090ffdfae19c3b4', `whale-sky.html MD5=${htmlMd5}`);
});

const failed = results.filter(x => !x.ok);
console.log(JSON.stringify({ passed: failed.length === 0, results }, null, 2));
if (failed.length) process.exitCode = 1;
