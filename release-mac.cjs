'use strict';

const fs = require('fs');
const path = require('path');
const cp = require('child_process');
const crypto = require('crypto');

const root = __dirname;
const pkgPath = path.join(root, 'package.json');
const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
const outDir = path.join(root, 'dist-mac');
const releaseDir = path.join(root, 'release-mac');
const archArg = (process.argv.find(x => x.startsWith('--arch=')) || '--arch=universal').slice('--arch='.length);
const allowedArch = new Set(['arm64', 'x64', 'universal']);

function assertConfig() {
  if (!allowedArch.has(archArg)) throw new Error(`不支持的架构参数：${archArg}`);
  if (!pkg.build || !pkg.build.mac) throw new Error('package.json 缺少 build.mac 配置');
  const entitlements = path.join(root, pkg.build.mac.entitlements);
  if (!fs.existsSync(entitlements)) throw new Error(`缺少 entitlements 文件：${entitlements}`);
  const text = fs.readFileSync(entitlements, 'utf8');
  for (const key of ['com.apple.security.device.audio-input', 'com.apple.security.personal-information.speech-recognition', 'com.apple.security.cs.allow-jit']) {
    if (!text.includes(key)) throw new Error(`entitlements 缺少：${key}`);
  }
  const targetNames = Array.isArray(pkg.build.mac.target) ? pkg.build.mac.target.map(x => typeof x === 'string' ? x : x && x.target) : [];
  if (!targetNames.includes('dmg') || !targetNames.includes('zip')) {
    throw new Error('build.mac.target 必须包含 dmg 和 zip');
  }
  return { ok: true, arch: archArg, entitlements };
}

function scanText(file, findings) {
  const text = fs.readFileSync(file, 'utf8');
  const patterns = [
    { re: /sk-[A-Za-z0-9_-]{24,}/g, type: 'api_key_candidate' },
    { re: /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/g, type: 'private_key_candidate' },
    { re: /(?:api[_-]?key|token|secret)\s*[:=]\s*['"][^'"]{20,}['"]/ig, type: 'secret_assignment' }
  ];
  for (const item of patterns) {
    for (const match of text.matchAll(item.re)) {
      const value = match[0];
      if (/example|placeholder|replace|your[_-]?key|test[_-]?key/i.test(value)) continue;
      findings.push({ file: path.relative(root, file).replace(/\\/g, '/'), line: text.slice(0, match.index).split('\n').length, type: item.type });
    }
  }
}

function audit() {
  const findings = [];
  for (const file of ['main.js', 'preload.js', 'whale-exec.mjs', 'whale-sky.html', 'voice-helper-mac.swift', 'package.json']) {
    const full = path.join(root, file);
    if (fs.existsSync(full)) scanText(full, findings);
  }
  const report = {
    at: new Date().toISOString(),
    platform: process.platform,
    arch: archArg,
    scanned: ['main.js', 'preload.js', 'whale-exec.mjs', 'whale-sky.html', 'voice-helper-mac.swift', 'package.json'],
    findings,
    passed: findings.length === 0
  };
  fs.mkdirSync(releaseDir, { recursive: true });
  fs.writeFileSync(path.join(releaseDir, 'security-audit.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  if (findings.length) throw new Error('安全审计发现疑似秘密，请查看 release-mac/security-audit.json');
  return report;
}

function build() {
  if (process.platform !== 'darwin') {
    throw new Error(`macOS 打包必须在 macOS 或 GitHub Actions macos-latest 上运行。当前平台：${process.platform}`);
  }
  const helper = path.join(root, 'build', 'bin', 'voice-helper-mac');
  if (!fs.existsSync(helper)) {
    throw new Error('缺少 build/bin/voice-helper-mac，请先运行 scripts/build-mac-voice.sh');
  }
  const helperStat = fs.statSync(helper);
  if (!helperStat.isFile()) throw new Error('build/bin/voice-helper-mac 不是文件');
  try {
    fs.accessSync(helper, fs.constants.X_OK);
  } catch {
    throw new Error('build/bin/voice-helper-mac 不可执行，请检查并运行 scripts/build-mac-voice.sh');
  }
  const args = [
    path.join(root, 'node_modules', 'electron-builder', 'cli.js'),
    '--mac',
    '--publish',
    'never',
    '--config.directories.output=dist-mac'
  ];
  if (archArg === 'arm64' || archArg === 'x64') args.push('--' + archArg);
  else args.push('--arm64', '--x64');
  const result = cp.spawnSync(process.execPath, args, { cwd: root, stdio: 'inherit' });
  if (result.status !== 0) throw new Error(`electron-builder macOS 打包失败：${result.status}`);
}

function sha256File(file) {
  return new Promise((resolve, reject) => {
    const hash = crypto.createHash('sha256');
    const stream = fs.createReadStream(file);
    stream.on('data', chunk => hash.update(chunk));
    stream.on('error', reject);
    stream.on('end', () => resolve(hash.digest('hex')));
  });
}

async function writeHashes() {
  fs.mkdirSync(releaseDir, { recursive: true });
  const rows = [];
  for (const name of fs.readdirSync(outDir)) {
    if (!/\.(dmg|zip)$/i.test(name)) continue;
    const file = path.join(outDir, name);
    const hash = await sha256File(file);
    rows.push(`${hash}  ${name}`);
  }
  fs.writeFileSync(path.join(releaseDir, 'SHA256.txt'), rows.join('\n') + (rows.length ? '\n' : ''));
  console.log(JSON.stringify({ output: releaseDir, artifacts: rows }));
}

(async function main() {
  try {
    assertConfig();
    if (process.argv.includes('--check-config')) {
      console.log(JSON.stringify({ ok: true, platform: process.platform, arch: archArg, mac: pkg.build.mac }, null, 2));
      return;
    }
    audit();
    if (process.argv.includes('--audit-only')) return;
    build();
    audit();
    await writeHashes();
  } catch (error) {
    console.error(error.message || error);
    process.exitCode = 1;
  }
})();
