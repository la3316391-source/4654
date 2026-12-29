'use strict';
const fs = require('fs');
const path = require('path');
const cp = require('child_process');
const crypto = require('crypto');
const asar = require('@electron/asar');
const archiver = require('archiver');
const root = __dirname;
const appDir = path.join(root, 'dist-fixed', 'win-unpacked');
const outDir = path.join(root, 'release');
const archive = path.join(outDir, 'P19-大肥鱼.zip');
function run(exe, args) {
  const result = cp.spawnSync(exe, args, { cwd: root, stdio: 'inherit', windowsHide: true });
  if (result.status !== 0) throw new Error(exe + ' failed: ' + result.status);
}
function scanBuffer(buffer, file, findings) {
  const knownKey = process.env.DEEPSEEK_API_KEY;
  if (knownKey && (buffer.includes(Buffer.from(knownKey, 'utf8')) || buffer.includes(Buffer.from(knownKey, 'utf16le')))) findings.push({ file, type: 'seller_deepseek_key' });
  const text = buffer.toString('utf8');
  for (const match of text.matchAll(/\bsk-[A-Za-z0-9_-]{24,}\b/g)) {
    const value = match[0];
    if (/example|your[_-]?key|replace|placeholder|xxxx|test[_-]?key/i.test(value) || new Set(value.slice(3)).size < 10) continue;
    findings.push({ file, line: text.slice(0, match.index).split('\n').length, type: 'api_key_candidate' });
  }
}
function audit() {
  const findings = [];
  let count = 0;
  function walk(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const f = path.join(dir, entry.name);
      const rel = path.relative(appDir, f).replace(/\\/g, '/');
      if (entry.isSymbolicLink()) throw new Error('Release contains symlink: ' + rel);
      if (entry.isDirectory()) { walk(f); continue; }
      count++;
      if (/^(data|userdata|backup|logs)\//i.test(rel) || /(^|\/)(\.env|license\.json|device\.json|packkeys\.json|\.whale-token|session\.bin|session\.device)$/i.test(rel)) findings.push({ file: rel, type: 'private_state' });
      if (!rel.endsWith('.asar')) scanBuffer(fs.readFileSync(f), rel, findings);
    }
  }
  walk(appDir);
  const bundle = path.join(appDir, 'resources', 'app.asar');
  for (const name of asar.listPackage(bundle)) {
    const rel = name.replace(/^[/\\]/, '');
    if (asar.statFile(bundle, rel).files) continue;
    scanBuffer(asar.extractFile(bundle, rel), 'app.asar/' + rel, findings);
  }
  const result = { at: new Date().toISOString(), filesScanned: count, exactSellerKeyChecked: !!process.env.DEEPSEEK_API_KEY, keyCandidates: findings, passed: findings.length === 0 };
  fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(path.join(outDir, 'security-audit.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify(result));
  if (findings.length) throw new Error('Release audit failed; see security-audit.json');
  return result;
}
if (process.argv.includes('--audit-only')) { audit(); process.exit(0); }
if (process.argv.includes('--refresh-ui')) run(process.execPath, [path.join(root, 'refresh-ui.cjs')]);
else if (!process.argv.includes('--package-only')) run(process.execPath, [path.join(root, 'node_modules', 'electron-builder', 'cli.js'), '--win', '--x64', '--dir']);
const exe = path.join(appDir, '鲸鱼娘.exe');
if (fs.existsSync(exe)) fs.renameSync(exe, path.join(appDir, '大肥鱼.exe'));
const version = JSON.parse(fs.readFileSync(path.join(root, 'package.json'), 'utf8')).version;
fs.writeFileSync(path.join(appDir, '使用说明.txt'), '大肥鱼 v' + version + '\r\n\r\n1. 将整个 ZIP 完整解压到可写的文件夹，不能只复制 EXE。\r\n2. 双击“大肥鱼.exe”，无需安装，不申请管理员权限。\r\n3. 首次使用填写购买获得的 P19 卡密，并在设置中填写自己的 API Key。\r\n4. 程序从解压目录运行；聊天、API Key、授权和日志保存在同目录 data 文件夹。\r\n5. 软件包不附带卖家的 API Key、聊天记录或授权数据。\r\n6. 升级时保留原 data 文件夹；不要向他人发送自己的 data 文件夹。\r\n7. 启动异常时查看 data/startup.log。\r\n8. 在设置中修改工作目录并保存；重启后继续使用该工作区选择的目录。\r\n', 'utf8');
audit();
fs.mkdirSync(outDir, { recursive: true });
async function zipPayload() {
  const temp = archive + '.tmp';
  const output = fs.createWriteStream(temp);
  const zip = archiver('zip', { zlib: { level: 6 } });
  const complete = new Promise((resolve, reject) => {
    output.on('close', resolve); output.on('error', reject);
    zip.on('error', reject); zip.on('warning', reject);
  });
  zip.pipe(output);
  zip.directory(appDir, 'P19-大肥鱼');
  await zip.finalize();
  await complete;
  fs.renameSync(temp, archive);
  const hash = crypto.createHash('sha256').update(fs.readFileSync(archive)).digest('hex');
  fs.writeFileSync(path.join(outDir, 'SHA256.txt'), hash + '  P19-大肥鱼.zip\n');
  console.log(JSON.stringify({ archive, bytes: fs.statSync(archive).size, sha256: hash }));
}
zipPayload().catch(error => { console.error(error.message); process.exitCode = 1; });
