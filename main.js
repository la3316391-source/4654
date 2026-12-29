const { app, BrowserWindow, Menu, ipcMain, dialog, shell } = require('electron');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');
const os = require('os');
const crypto = require('crypto');

// Keep customer settings beside the executable, including when launched from another cwd.
const IS_DARWIN = process.platform === 'darwin';
const PORTABLE_HOME = !IS_DARWIN && (process.env.PORTABLE_EXECUTABLE_DIR || (app.isPackaged ? path.dirname(process.execPath) : null));
if (PORTABLE_HOME) {
  try {
    const dataDir = path.join(PORTABLE_HOME, 'data');
    fs.mkdirSync(dataDir, { recursive: true });
    app.setPath('userData', dataDir);
    app.setPath('sessionData', dataDir);
    app.setAppLogsPath(path.join(dataDir, 'logs'));
  } catch (error) {
    dialog.showErrorBox('启动失败', '程序目录不可写，请解压到可写的文件夹后运行。\n' + error.message);
    app.exit(1);
  }
} else if (IS_DARWIN) {
  try {
    const userDataDir = app.getPath('userData');
    app.setPath('sessionData', userDataDir);
    app.setAppLogsPath(path.join(userDataDir, 'logs'));
    fs.mkdirSync(path.join(userDataDir, 'logs'), { recursive: true });
  } catch (error) {
    dialog.showErrorBox('启动失败', '无法初始化 macOS 用户数据目录。\n' + error.message);
    app.exit(1);
  }
}
function startupLog(event, error) {
  try {
    const dir = app.getPath('userData');
    fs.mkdirSync(dir, { recursive: true });
    fs.appendFileSync(path.join(dir, 'startup.log'), JSON.stringify({ at: new Date().toISOString(), event, error: error ? String(error.stack || error) : undefined }) + '\n');
  } catch (_) {}
}
process.on('uncaughtException', function (error) { startupLog('uncaughtException', error); dialog.showErrorBox('程序运行错误', '错误已记录到 data/startup.log。\n' + error.message); });
process.on('unhandledRejection', function (error) { startupLog('unhandledRejection', error); });

/* 直连补丁：系统代理不可用（如 127.0.0.1:12450 无监听）时，渲染层 fetch 会报 [Failed to fetch] */
app.commandLine.appendSwitch('no-proxy-server');

/* 调试端口默认关闭：只有显式设置 WHALE_DEBUG=1 时才开，避免分发版暴露 CDP */
if (process.env.WHALE_DEBUG === '1') {
  app.commandLine.appendSwitch('remote-debugging-port', process.env.WHALE_DEBUG_PORT || '9222');
}

let win = null;
let execProc = null;
let lastActiveWindow = null;
let extraSlot = 1;
let extraOpenChain = Promise.resolve();
const pendingSeeds = new Map();

/* 单实例协调：所有窗口共用一个主进程，额外窗口使用独立 session 分区保存自己的会话状态 */
const __singleInstanceLock = app.requestSingleInstanceLock();
if (!__singleInstanceLock) {
  app.quit();
} else {
  app.on('second-instance', function () {
    if (app.isReady()) openExtraWindow();
    else app.whenReady().then(openExtraWindow);
  });
}

ipcMain.on('whale-window-seed', function (ev) {
  try { ev.returnValue = pendingSeeds.get(ev.sender.id) || null; }
  catch (e) { ev.returnValue = null; }
});

const DEFAULT_WIN_WIDTH = 1400;
const DEFAULT_WIN_HEIGHT = 860;
const MIN_WIN_WIDTH = 960;
const MIN_WIN_HEIGHT = 600;

/* 按当前显示器工作区计算合适的最小尺寸与默认窗口尺寸（兼容缩放 / 小屏 / 多屏） */
function fitWorkArea(wa) {
  const minW = Math.min(MIN_WIN_WIDTH, Math.max(640, Math.round(wa.width - 16)));
  const minH = Math.min(MIN_WIN_HEIGHT, Math.max(480, Math.round(wa.height - 16)));
  const mx = wa.width >= 1500 ? 160 : (wa.width >= 1200 ? 96 : 24);
  const my = wa.height >= 860 ? 96 : (wa.height >= 700 ? 64 : 20);
  let w = Math.min(DEFAULT_WIN_WIDTH, Math.max(minW, wa.width - mx));
  let h = Math.min(DEFAULT_WIN_HEIGHT, Math.max(minH, wa.height - my));
  w = Math.min(w, wa.width);
  h = Math.min(h, wa.height);
  return { w: Math.round(w), h: Math.round(h), minW, minH };
}
function displayForBounds(b) {
  const electron = require('electron');
  const displays = electron.screen.getAllDisplays();
  let best = null, bestArea = 0;
  for (const d of displays) {
    const a = d.workArea;
    const ix = Math.max(0, Math.min(b.x + b.width, a.x + a.width) - Math.max(b.x, a.x));
    const iy = Math.max(0, Math.min(b.y + b.height, a.y + a.height) - Math.max(b.y, a.y));
    const area = ix * iy;
    if (area > bestArea) { bestArea = area; best = d; }
  }
  if (!best) return null;
  if (bestArea < Math.min(b.width * b.height * 0.25, 60000)) return null;
  return best;
}
function clampToDisplay(display, b, centerIfInvalid) {
  const wa = display.workArea;
  const fit = fitWorkArea(wa);
  const padX = wa.width >= 1200 ? 24 : 8;
  const padY = wa.height >= 700 ? 24 : 8;
  const capW = Math.max(fit.minW, Math.min(wa.width, wa.width - padX));
  const capH = Math.max(fit.minH, Math.min(wa.height, wa.height - padY));
  let w = Math.max(fit.minW, Math.min(Math.round(Number(b.width) || fit.w), capW));
  let h = Math.max(fit.minH, Math.min(Math.round(Number(b.height) || fit.h), capH));
  w = Math.min(w, wa.width); h = Math.min(h, wa.height);
  let x = (typeof b.x === 'number' && isFinite(b.x)) ? Math.round(b.x) : wa.x + Math.round((wa.width - w) / 2);
  let y = (typeof b.y === 'number' && isFinite(b.y)) ? Math.round(b.y) : wa.y + Math.round((wa.height - h) / 2);
  if (centerIfInvalid) { x = wa.x + Math.round((wa.width - w) / 2); y = wa.y + Math.round((wa.height - h) / 2); }
  x = Math.max(wa.x, Math.min(x, wa.x + wa.width - w));
  y = Math.max(wa.y, Math.min(y, wa.y + wa.height - h));
  return { x, y, width: w, height: h };
}

/* ROOT = resources 目录（app.asar 的上一级），所有可写数据放这里，asar 内只读 */
const ROOT = app.isPackaged ? path.join(__dirname, '..') : __dirname;
/* 独立端口：原版大鲸鱼占用 8765，本作改用 8766，可与之并存不抢 token */
const EXEC_PORT = Number(process.env.WHALE_PORT || 8766);
const EXEC_URL = process.env.WHALE_EXEC_URL || ('http://127.0.0.1:' + EXEC_PORT);

/* ── 实时语音对话：Windows 本地语音识别辅助进程 ─────────────────────────── */
let voiceProc = null;
let voiceBuf = '';
let voiceErr = '';
function voiceSendEvent(obj) {
  try {
    BrowserWindow.getAllWindows().forEach(function (w) {
      if (w && !w.isDestroyed()) w.webContents.send('voice-event', obj);
    });
  } catch (e) {}
}
function ensureVoiceScript() {
  const src = path.join(__dirname, 'voice-helper.ps1');
  const content = fs.readFileSync(src, 'utf8');
  const dst = path.join(os.tmpdir(), 'whale-sky-voice-helper.ps1');
  fs.writeFileSync(dst, content, 'utf8');
  return dst;
}
function findMacVoiceHelper() {
  const candidates = [
    path.join(process.resourcesPath || '', 'voice-helper-mac'),
    path.join(__dirname, 'voice-helper-mac'),
    path.join(__dirname, 'build', 'bin', 'voice-helper-mac')
  ];
  for (const candidate of candidates) {
    try { if (candidate && fs.statSync(candidate).isFile()) return candidate; } catch (e) {}
  }
  return null;
}
function stopVoiceHelper() {
  const p = voiceProc;
  voiceProc = null;
  if (!p) return;
  try { if (p.stdin && !p.stdin.destroyed) p.stdin.write('stop\n'); } catch (e) {}
  setTimeout(function () {
    try { if (p && !p.killed) p.kill(); } catch (e2) {}
  }, 600);
}
function startVoiceHelper() {
  if (IS_DARWIN) {
    if (voiceProc && !voiceProc.killed) return { ok: true, already: true };
    const helper = findMacVoiceHelper();
    if (!helper) {
      const hasSwift = process.env.PATH && process.env.PATH.split(path.delimiter).some(function (p) {
        try { return fs.existsSync(path.join(p, 'swift')); } catch (e) { return false; }
      });
      return { ok: false, error: hasSwift ? '未找到已编译的 macOS 语音辅助程序，请先运行 scripts/build-mac-voice.sh。' : '未找到 macOS 语音辅助程序，且系统未检测到 Swift 编译器。' };
    }
    try {
      voiceBuf = ''; voiceErr = '';
      const proc = spawn(helper, [], { stdio: ['pipe', 'pipe', 'pipe'] });
      voiceProc = proc;
      proc.stdout.setEncoding('utf8');
      proc.stdout.on('data', function (chunk) {
        voiceBuf += chunk;
        let idx;
        while ((idx = voiceBuf.indexOf('\n')) >= 0) {
          const line = voiceBuf.slice(0, idx).trim();
          voiceBuf = voiceBuf.slice(idx + 1);
          if (!line) continue;
          try { const ev = JSON.parse(line); if (ev && ev.type) voiceSendEvent(ev); } catch (e) {}
        }
      });
      proc.stderr.setEncoding('utf8');
      proc.stderr.on('data', function (chunk) { voiceErr = (voiceErr + chunk).slice(-3000); });
      proc.on('error', function (err) {
        if (voiceProc === proc) voiceProc = null;
        voiceSendEvent({ type: 'error', message: (err && err.message) || 'macOS 语音识别进程启动失败' });
      });
      proc.on('exit', function (code) {
        if (voiceProc === proc) {
          voiceProc = null;
          voiceSendEvent({ type: 'exit', code: code, message: voiceErr.slice(-500) });
        }
      });
      return { ok: true };
    } catch (e) {
      return { ok: false, error: (e && e.message) || 'macOS 语音识别初始化失败' };
    }
  }
  if (process.platform !== 'win32') return { ok: false, error: '实时语音对话仅支持 Windows 本地语音识别' };
  if (voiceProc && !voiceProc.killed) return { ok: true, already: true };
  try {
    const script = ensureVoiceScript();
    voiceBuf = ''; voiceErr = '';
    const proc = spawn('powershell.exe', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', script, '-Culture', 'zh-CN'], {
      windowsHide: true, stdio: ['pipe', 'pipe', 'pipe']
    });
    voiceProc = proc;
    proc.stdout.setEncoding('utf8');
    proc.stdout.on('data', function (chunk) {
      voiceBuf += chunk;
      let idx;
      while ((idx = voiceBuf.indexOf('\n')) >= 0) {
        const line = voiceBuf.slice(0, idx).trim();
        voiceBuf = voiceBuf.slice(idx + 1);
        if (!line) continue;
        try {
          const ev = JSON.parse(line);
          if (ev && ev.type) voiceSendEvent(ev);
        } catch (e) {}
      }
    });
    proc.stderr.setEncoding('utf8');
    proc.stderr.on('data', function (chunk) { voiceErr = (voiceErr + chunk).slice(-3000); });
    proc.on('error', function (err) {
      if (voiceProc === proc) voiceProc = null;
      voiceSendEvent({ type: 'error', message: (err && err.message) || '语音识别进程启动失败' });
    });
    proc.on('exit', function (code) {
      if (voiceProc === proc) {
        voiceProc = null;
        voiceSendEvent({ type: 'exit', code: code, message: voiceErr.slice(-500) });
      }
    });
    return { ok: true };
  } catch (e) {
    return { ok: false, error: (e && e.message) || '语音识别初始化失败' };
  }
}
function voiceWriteCmd(cmd) {
  try {
    if (voiceProc && voiceProc.stdin && !voiceProc.stdin.destroyed) { voiceProc.stdin.write(cmd + '\n'); return true; }
  } catch (e) {}
  return false;
}
app.on('before-quit', function () {
  app.isQuitting = true;
  stopVoiceHelper();
  // app.quit() skips window-all-closed, so release the executor here as well.
  try { if (execProc) { execProc.kill(); execProc = null; } } catch (e) {}
});

function userRoot() {
  try { return app.getPath('userData'); } catch (e) { return ROOT; }
}

function tokenFile() {
  /* 优先用户数据目录，退回归档到 resources，双写以便兼容 */
  const a = path.join(userRoot(), '.whale-token');
  const b = path.join(ROOT, '.whale-token');
  if (fs.existsSync(a)) return a;
  if (fs.existsSync(b)) return b;
  return a;
}


/* ================= 卡密激活（核心技能包走服务端授权） ================= */
function deviceFile() { return path.join(userRoot(), 'device.json'); }
function deviceId() {
  try {
    const p = deviceFile();
    try { if (!fs.existsSync(p)) _restoreBak('device.bak.json', p); } catch (e) {}
    if (fs.existsSync(p)) { const j = JSON.parse(fs.readFileSync(p, 'utf8')); if (j && j.id) return j.id; }
  } catch (e) {}
  let seed = 'whale';
  try {
    seed = IS_DARWIN
      ? [os.hostname(), process.env.USER || process.env.USERNAME || '', app.getPath('userData')].join('|')
      : [os.hostname(), process.env.COMPUTERNAME || '', process.env.USERNAME || '', app.getPath('userData')].join('|');
  } catch (e) {}
  const id = 'wd-' + crypto.createHash('sha256').update(seed).digest('hex').slice(0, 24);
  try { fs.mkdirSync(userRoot(), { recursive: true }); fs.writeFileSync(deviceFile(), JSON.stringify({ id: id, host: os.hostname(), at: Date.now() }), 'utf8'); } catch (e) {}
  _saveBak('device.bak.json', deviceFile());
  return id;
}
async function apiCall(base, p, body, token) {
  const url = String(base || 'https://api.rebucca.com/whale').replace(/\/+$/, '') + p;
  const ctrl = new AbortController();
  const timer = setTimeout(function () { ctrl.abort(); }, 20000);
  try {
    const r = await fetch(url, {
      method: body ? 'POST' : 'GET',
      signal: ctrl.signal,
      headers: Object.assign({ 'content-type': 'application/json' }, token ? { authorization: 'Bearer ' + token } : {}),
      body: body ? JSON.stringify(body) : undefined
    });
    const txt = await r.text();
    let j = null; try { j = JSON.parse(txt); } catch (e) {}
    return { status: r.status, json: j, text: txt };
  } finally { clearTimeout(timer); }
}
function restartExecutor() {
  try { if (execProc) { execProc.kill(); execProc = null; } } catch (e) {}
  setTimeout(function () { startExecutor(); }, 600);
}
function licenseBakDir() { return path.join(userRoot(), 'backup'); }
function _bakFile(name) { return path.join(licenseBakDir(), name); }
function _restoreBak(name, dst) { try { const b = _bakFile(name); if (fs.existsSync(b) && !fs.existsSync(dst)) { fs.mkdirSync(path.dirname(dst), { recursive: true }); fs.copyFileSync(b, dst); return true; } } catch (e) {} return false; }
function _saveBak(name, src) { try { fs.mkdirSync(licenseBakDir(), { recursive: true }); if (fs.existsSync(src)) fs.copyFileSync(src, _bakFile(name)); } catch (e) {} }
const WHALE_LICENSE_BASE = 'http://43.143.74.199';
function licenseInfo() {
  try {
    const p = path.join(userRoot(), 'license.json');
    if (!fs.existsSync(p)) _restoreBak('license.bak.json', p);
    if (fs.existsSync(p)) {
      const j = JSON.parse(fs.readFileSync(p, 'utf8'));
      if (j && j.code && !j.local && !(j.deviceId && j.deviceId !== deviceId()) && !(j.exp && Date.now() > Number(j.exp))) {
        _saveBak('license.bak.json', p);
        return j;
      }
    }
  } catch (e) {}
  return null;
}

function startExecutor() {
  const script = path.join(__dirname, 'whale-exec.mjs');
  if (!fs.existsSync(script)) return;
  const current = licenseInfo();
  if (!current) return;
  try {
    execProc = spawn(process.execPath, [script], {
      cwd: ROOT,
      stdio: 'ignore',
      windowsHide: true,
      env: (function () {
        const lic = current;
        return Object.assign({}, process.env, {
          ELECTRON_RUN_AS_NODE: '1',
          WHALE_PORT: String(EXEC_PORT),
          WHALE_TOKEN_DIR: userRoot(),
          WHALE_API_BASE: (lic && lic.base) || process.env.WHALE_API_BASE || WHALE_LICENSE_BASE,
          WHALE_API_TOKEN: (lic && lic.token) || process.env.WHALE_API_TOKEN || ''
        });
      })()
    });
    execProc.on('error', function () {});
  } catch (e) {}
}

function readToken() {
  try {
    const t = fs.readFileSync(tokenFile(), 'utf8').trim();
    if (/^[a-f0-9]{24,}$/.test(t)) return t;
  } catch (e) {}
  try {
    const t2 = fs.readFileSync(path.join(ROOT, '.whale-token'), 'utf8').trim();
    return /^[a-f0-9]{24,}$/.test(t2) ? t2 : '';
  } catch (e) { return ''; }
}

function injectConfig(w) {
  let tries = 0;
  const timer = setInterval(function () {
    tries++;
    const tok = readToken();
    if (tok) {
      clearInterval(timer);
      w.webContents.executeJavaScript(
        'try{localStorage["whale.execurl"]=' + JSON.stringify(EXEC_URL) + ';' +
        'localStorage["whale.exectoken"]=' + JSON.stringify(tok) + ';}catch(e){}',
        true
      ).catch(function () {});
      setTimeout(function () {
        w.webContents.executeJavaScript('if(window.__whaleRefreshExec) window.__whaleRefreshExec();', true).catch(function () {});
      }, 400);
    } else if (tries > 40) {
      clearInterval(timer);
    }
  }, 300);
}

ipcMain.handle('whale-save-bin', async (ev, opts) => {
  try {
    const o = opts || {};
    const w = BrowserWindow.fromWebContents(ev.sender);
    const r = await dialog.showSaveDialog(w, {
      defaultPath: path.join(app.getPath('documents'), o.defaultName || 'file.bin'),
      filters: o.filters || [{ name: '所有文件', extensions: ['*'] }]
    });
    if (r.canceled || !r.filePath) return { ok: false, canceled: true };
    fs.writeFileSync(r.filePath, Buffer.from(String(o.b64 || ''), 'base64'));
    return { ok: true, path: r.filePath };
  } catch (e) {
    return { ok: false, error: String((e && e.message) || e) };
  }
});


ipcMain.handle('whale-activate', async function (ev, code) {
  const c = String(code || '').trim().toUpperCase();
  if (!c) return { ok: false, error: '请输入卡密' };
  const base = WHALE_LICENSE_BASE;
  const _body = { key: c, machine: deviceId(), productExpected: 'P19', appVersion: (function () { try { return app.getVersion(); } catch (e) { return '1.0.0'; } })(), os: process.platform + ' ' + os.release(), seats: 1 };
  let r;
  try { r = await apiCall(base, '/api/activate', _body); }
  catch (e) { return { ok: false, error: '授权服务器连接失败：' + ((e && e.message) || e) }; }
  if (r.status !== 200 || !r.json || !r.json.ok) {
    const msg = (r.json && (r.json.message || r.json.error || r.json.reason)) || ('HTTP ' + r.status);
    return { ok: false, error: msg, status: r.status, raw: r.json || r.text };
  }
  const permanent = !!r.json.permanent || String(r.json.expiry || '') === '99991231';
  const exp = Number(r.json.expiresAt || 0) || (permanent ? 4102444800000 : (Date.now() + Math.max(1, Number(r.json.daysLeft || 1)) * 86400000));
  const lic = {
    token: '', base: base, code: c, exp,
    product: r.json.product || 'P19', permanent,
    packs: [r.json.product || 'P19'], role: 'user', deviceId: deviceId(), at: Date.now(),
    activatedAt: r.json.activatedAt || Date.now(), serverFp: r.json.serverFp || ''
  };
  try { fs.writeFileSync(path.join(userRoot(), 'license.json'), JSON.stringify(lic), 'utf8'); _saveBak('license.bak.json', path.join(userRoot(), 'license.json')); } catch (e) { return { ok: false, error: '写入授权失败：' + e.message }; }
  restartExecutor();
  return { ok: true, code: lic.code, packs: lic.packs, role: lic.role, product: lic.product, permanent: lic.permanent, expiresAt: lic.exp };
});
ipcMain.handle('whale-license', async function () {
  const lic = licenseInfo();
  if (!lic) return { ok: false, activated: false, deviceId: deviceId() };
  return { ok: true, activated: true, code: lic.code, packs: lic.packs || [], role: lic.role || 'user', product: lic.product || '', permanent: !!lic.permanent, expiresAt: lic.exp, deviceId: deviceId() };
});
ipcMain.handle('whale-logout', function () {
  try { fs.unlinkSync(path.join(userRoot(), 'license.json')); } catch (e) {}
  restartExecutor();
  return { ok: true };
});
ipcMain.handle('whale-save', async (ev, opts) => {
  try {
    const o = opts || {};
    const w = BrowserWindow.fromWebContents(ev.sender);
    const r = await dialog.showSaveDialog(w, {
      title: '保存',
      defaultPath: path.join(app.getPath('documents'), o.defaultName || 'chat.md'),
      filters: [
        { name: 'Markdown', extensions: ['md'] },
        { name: '纯文本', extensions: ['txt'] },
        { name: 'JSON', extensions: ['json'] },
        { name: '所有文件', extensions: ['*'] }
      ]
    });
    if (r.canceled || !r.filePath) return { ok: false, canceled: true };
    fs.writeFileSync(r.filePath, String(o.content || ''), 'utf8');
    return { ok: true, path: r.filePath };
  } catch (e) {
    return { ok: false, error: String((e && e.message) || e) };
  }
});

/* ═══════════════════════════════════════════════════════════════════════════
   技能库 · 获取 / 导入 / 新建 / 编辑 / 删除（v44）
   - 内置技能：resources/skills（只读，由执行器扫描）
   - 自定义技能：resources/skills-all/<custom-*>/SKILL.md（执行器同目录扫描，立即生效）
   ═══════════════════════════════════════════════════════════════════════════ */
const SKILLS_BUILTIN_DIR = path.join(ROOT, 'skills');
const SKILLS_CUSTOM_DIR = path.join(ROOT, 'skills-all');
let __skillsBuiltinCountCache = null;
function skillsBuiltinCount() {
  if (__skillsBuiltinCountCache !== null) return __skillsBuiltinCountCache;
  try {
    __skillsBuiltinCountCache = fs.readdirSync(SKILLS_BUILTIN_DIR, { withFileTypes: true }).filter(function (d) { return d.isDirectory(); }).length;
  } catch (e) { __skillsBuiltinCountCache = 0; }
  return __skillsBuiltinCountCache;
}
function skillsEnsureCustomDir() {
  try { fs.mkdirSync(SKILLS_CUSTOM_DIR, { recursive: true }); return true; } catch (e) { return false; }
}
function skillOneLine(v, max) {
  return String(v == null ? '' : v).replace(/\r?\n/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max || 500);
}
function skillParseTags(v) {
  if (Array.isArray(v)) return v.map(function (x) { return skillOneLine(x, 40); }).filter(Boolean).slice(0, 12);
  return String(v || '').split(/[,，、;；]+/).map(function (x) { return skillOneLine(x, 40); }).filter(Boolean).slice(0, 12);
}
function skillParseMarkdown(raw) {
  raw = String(raw || '').replace(/\r\n/g, '\n');
  var meta = {}, body = raw;
  var m = raw.match(/^---\n([\s\S]*?)\n---\n?/);
  if (m) {
    m[1].split('\n').forEach(function (line) {
      var mm = line.match(/^([A-Za-z_][\w-]*)\s*:\s*(.*)$/);
      if (mm) {
        var v = mm[2].trim().replace(/^["']|["']$/g, '');
        meta[mm[1].toLowerCase()] = v;
      }
    });
    body = raw.slice(m[0].length).replace(/^\s+/, '');
  }
  return { meta: meta, body: body };
}
function skillNormalize(data, opts) {
  opts = opts || {};
  data = data || {};
  var name = skillOneLine(data.name || data.title || '', 80);
  if (!name) throw new Error('请填写技能名称');
  var content = String(data.content != null ? data.content : (data.body || data.instruction || data.prompt || '')).replace(/\r\n/g, '\n');
  if (!content.trim()) throw new Error('请填写技能内容');
  if (Buffer.byteLength(content, 'utf8') > 2 * 1024 * 1024) throw new Error('技能内容超过 2MB');
  var category = skillOneLine(data.category || data.kind || '工具', 40) || '工具';
  var tags = skillParseTags(data.tags);
  var description = skillOneLine(data.description || data.desc || data.summary || '', 400);
  return {
    id: data.id && /^[a-z0-9][a-z0-9._-]{0,80}$/i.test(String(data.id)) ? String(data.id) : null,
    name: name,
    category: category,
    tags: tags,
    description: description,
    content: content.trim() + '\n',
    source: skillOneLine(opts.source || data.source || 'custom', 40) || 'custom',
    created: opts.created || data.created || new Date().toISOString()
  };
}
function skillMakeId(name) {
  skillsEnsureCustomDir();
  var base = String(name || 'skill').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 28);
  if (!base) base = 'skill';
  for (var i = 0; i < 60; i++) {
    var suffix = Date.now().toString(36).slice(-4) + Math.floor(Math.random() * 1296).toString(36).padStart(2, '0');
    var id = 'custom-' + base + '-' + suffix;
    if (!fs.existsSync(path.join(SKILLS_CUSTOM_DIR, id))) return id;
  }
  return 'custom-skill-' + Date.now();
}
function skillWriteFile(skill) {
  skillsEnsureCustomDir();
  var dir = path.join(SKILLS_CUSTOM_DIR, skill.id);
  if (!path.resolve(dir).startsWith(path.resolve(SKILLS_CUSTOM_DIR) + path.sep)) throw new Error('非法技能路径');
  fs.mkdirSync(dir, { recursive: true });
  var fm = [
    '---',
    'name: ' + skillOneLine(skill.name, 160),
    'description: ' + skillOneLine(skill.description, 500),
    'category: ' + skillOneLine(skill.category, 60),
    'tags: ' + skill.tags.join(','),
    'source: ' + skillOneLine(skill.source, 60),
    'created: ' + skillOneLine(skill.created, 60),
    '---',
    ''
  ].join('\n');
  fs.writeFileSync(path.join(dir, 'SKILL.md'), fm + skill.content, 'utf8');
  return skill;
}
function skillSaveOne(data, opts) {
  var skill = skillNormalize(data, opts);
  var editing = false;
  if (skill.id) {
    var existingDir = path.join(SKILLS_CUSTOM_DIR, skill.id);
    if (fs.existsSync(existingDir) && fs.statSync(existingDir).isDirectory()) editing = true;
  }
  if (!editing) skill.id = skillMakeId(skill.name);
  skillWriteFile(skill);
  return { ok: true, editing: editing, skill: skill };
}
function skillFindExisting(name, content) {
  try {
    var dirs = fs.readdirSync(SKILLS_CUSTOM_DIR, { withFileTypes: true }).filter(function (d) { return d.isDirectory(); });
    for (var i = 0; i < dirs.length; i++) {
      var raw = fs.readFileSync(path.join(SKILLS_CUSTOM_DIR, dirs[i].name, 'SKILL.md'), 'utf8');
      var p = skillParseMarkdown(raw);
      if (p.meta.name === name && p.body.trim() === String(content || '').trim()) return dirs[i].name;
    }
  } catch (e) {}
  return null;
}
function skillListCustom() {
  var out = [];
  try {
    if (!fs.existsSync(SKILLS_CUSTOM_DIR)) return out;
    var dirs = fs.readdirSync(SKILLS_CUSTOM_DIR, { withFileTypes: true }).filter(function (d) { return d.isDirectory(); });
    dirs.forEach(function (d) {
      try {
        var raw = fs.readFileSync(path.join(SKILLS_CUSTOM_DIR, d.name, 'SKILL.md'), 'utf8');
        var p = skillParseMarkdown(raw);
        out.push({
          id: d.name,
          name: p.meta.name || d.name,
          description: p.meta.description || '',
          category: p.meta.category || p.meta.kind || '工具',
          tags: skillParseTags(p.meta.tags || ''),
          content: p.body,
          source: p.meta.source || 'custom',
          created: p.meta.created || ''
        });
      } catch (e) {}
    });
    out.sort(function (a, b) { return String(b.created).localeCompare(String(a.created)) || a.name.localeCompare(b.name); });
  } catch (e) {}
  return out;
}
async function skillsFetchText(url, maxBytes) {
  maxBytes = maxBytes || 2 * 1024 * 1024;
  var ctrl = new AbortController();
  var timer = setTimeout(function () { ctrl.abort(); }, 18000);
  try {
    var r = await fetch(url, {
      redirect: 'follow',
      signal: ctrl.signal,
      headers: { 'User-Agent': 'WhaleGirl-SkillHub/1.0', 'Accept': 'application/json,text/plain,text/markdown,*/*' }
    });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    var ab = await r.arrayBuffer();
    if (ab.byteLength > maxBytes) throw new Error('文件超过 2MB');
    return Buffer.from(ab).toString('utf8');
  } finally { clearTimeout(timer); }
}
async function skillsFetchJson(url) {
  var txt = await skillsFetchText(url, 3 * 1024 * 1024);
  try { return JSON.parse(txt); } catch (e) { throw new Error('返回内容不是合法 JSON'); }
}
function skillImportMarkdown(text, hintName, source, results) {
  var p = skillParseMarkdown(text);
  var name = skillOneLine(p.meta.name || hintName || '导入技能', 80);
  var content = (p.body || '').trim() || String(text || '').trim();
  if (!content) throw new Error('内容为空');
  var desc = p.meta.description || '';
  if (!desc) {
    var lines = content.split('\n').map(function (x) { return x.trim(); }).filter(function (x) { return x && !/^#/.test(x) && !/^```/.test(x); });
    desc = skillOneLine(lines[0] || '导入的技能', 300);
  }
  var existing = skillFindExisting(name, content.trim());
  if (existing) { results.skipped.push({ name: name, reason: '已存在' }); return; }
  var saved = skillSaveOne({
    name: name,
    description: desc,
    category: p.meta.category || p.meta.kind || '导入',
    tags: p.meta.tags || '导入',
    content: content
  }, { source: source || 'import', created: p.meta.created || undefined });
  results.imported.push(saved.skill);
}
function skillImportJsonPack(obj, source, results) {
  var arr = [];
  if (Array.isArray(obj)) arr = obj;
  else if (obj && Array.isArray(obj.skills)) arr = obj.skills;
  else if (obj && obj.skill) arr = [obj.skill];
  else if (obj && typeof obj === 'object') arr = [obj];
  arr.slice(0, 20).forEach(function (item, idx) {
    try {
      if (typeof item === 'string') { skillImportMarkdown(item, '导入技能 ' + (idx + 1), source, results); return; }
      if (!item || typeof item !== 'object') return;
      var name = skillOneLine(item.name || item.title || ('导入技能 ' + (idx + 1)), 80);
      var content = String(item.content || item.instruction || item.instructions || item.prompt || item.body || item.markdown || item.content_md || '');
      if (!content.trim()) { results.failed.push({ name: name, reason: '缺少 content / instruction' }); return; }
      var existing = skillFindExisting(name, content.trim());
      if (existing) { results.skipped.push({ name: name, reason: '已存在' }); return; }
      var saved = skillSaveOne({
        name: name,
        description: item.description || item.desc || item.summary || '',
        category: item.category || item.kind || '导入',
        tags: item.tags || '导入',
        content: content
      }, { source: source || 'import' });
      results.imported.push(saved.skill);
    } catch (e) { results.failed.push({ name: item && item.name ? String(item.name) : ('第 ' + (idx + 1) + ' 项'), reason: String(e.message || e) }); }
  });
}
ipcMain.handle('skills-hub-count', function () {
  return { ok: true, builtin: skillsBuiltinCount(), custom: skillListCustom().length };
});
ipcMain.handle('skills-hub-list', function () {
  return { ok: true, builtin: skillsBuiltinCount(), skills: skillListCustom() };
});
ipcMain.handle('skills-hub-save', function (ev, data) {
  try { return skillSaveOne(data || {}); }
  catch (e) { return { ok: false, error: String(e && e.message || e) }; }
});
ipcMain.handle('skills-hub-save-many', function (ev, list) {
  var results = { ok: true, imported: [], failed: [], skipped: [] };
  (Array.isArray(list) ? list : []).slice(0, 80).forEach(function (item, idx) {
    try {
      var existing = skillFindExisting(skillOneLine(item && item.name, 80), String(item && item.content || '').trim());
      if (existing) { results.skipped.push({ name: item.name, reason: '已存在' }); return; }
      results.imported.push(skillSaveOne(item, { source: (item && item.source) || 'import' }).skill);
    } catch (e) { results.failed.push({ name: item && item.name || ('第 ' + (idx + 1) + ' 项'), reason: String(e && e.message || e) }); }
  });
  return results;
});
ipcMain.handle('skills-hub-delete', function (ev, id) {
  try {
    id = String(id || '');
    if (!/^[a-z0-9][a-z0-9._-]{0,80}$/i.test(id)) return { ok: false, error: '非法技能 ID' };
    var dir = path.join(SKILLS_CUSTOM_DIR, id);
    if (!path.resolve(dir).startsWith(path.resolve(SKILLS_CUSTOM_DIR) + path.sep)) return { ok: false, error: '非法路径' };
    if (!fs.existsSync(dir)) return { ok: false, error: '技能不存在' };
    fs.rmSync(dir, { recursive: true, force: true });
    return { ok: true };
  } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
});
ipcMain.handle('skills-hub-open-dir', async function () {
  try {
    if (!skillsEnsureCustomDir()) return { ok: false, error: '无法创建技能目录' };
    var r = await shell.openPath(SKILLS_CUSTOM_DIR);
    return r ? { ok: false, error: String(r) } : { ok: true, path: SKILLS_CUSTOM_DIR };
  } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
});
ipcMain.handle('open-external', async function (ev, url) {
  try {
    var u = new URL(String(url || ''));
    if (u.protocol !== 'https:' && u.protocol !== 'http:') return { ok: false, error: '仅支持 http/https 链接' };
    await shell.openExternal(u.toString());
    return { ok: true };
  } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
});
ipcMain.handle('skills-hub-import-url', async function (ev, rawUrl) {
  var results = { ok: true, imported: [], failed: [], skipped: [] };
  try {
    var url = new URL(String(rawUrl || '').trim());
    if (url.protocol !== 'https:' && url.protocol !== 'http:') throw new Error('仅支持 http/https 链接');
    var host = url.hostname.toLowerCase();
    if (host === 'github.com' || host === 'www.github.com') {
      var parts = url.pathname.replace(/^\/+|\/+$/g, '').split('/');
      if (parts.length < 2) throw new Error('GitHub 链接缺少仓库名');
      var owner = parts[0], repo = parts[1].replace(/\.git$/i, '');
      if (parts[2] === 'blob' && parts.length >= 5) {
        var rawFile = 'https://raw.githubusercontent.com/' + owner + '/' + repo + '/' + parts[3] + '/' + parts.slice(4).join('/');
        var txt = await skillsFetchText(rawFile);
        if (/\.json$/i.test(parts[parts.length - 1])) skillImportJsonPack(JSON.parse(txt), 'github', results);
        else skillImportMarkdown(txt, parts[parts.length - 1].replace(/\.md$/i, ''), 'github', results);
      } else {
        var branch = parts[2] === 'tree' ? parts[3] : '';
        var subdir = parts[2] === 'tree' ? parts.slice(4).join('/') : '';
        if (!branch) {
          var info = await skillsFetchJson('https://api.github.com/repos/' + encodeURIComponent(owner) + '/' + encodeURIComponent(repo));
          branch = info && info.default_branch;
        }
        if (!branch) throw new Error('无法读取默认分支');
        var tree = await skillsFetchJson('https://api.github.com/repos/' + encodeURIComponent(owner) + '/' + encodeURIComponent(repo) + '/git/trees/' + encodeURIComponent(branch) + '?recursive=1');
        var prefix = subdir ? (subdir.replace(/\/+$/, '') + '/') : '';
        var files = (tree && Array.isArray(tree.tree) ? tree.tree : []).filter(function (x) {
          if (!x || x.type !== 'blob' || !/(^|\/)SKILL\.md$/i.test(x.path || '')) return false;
          if (!prefix) return true;
          return x.path === prefix.replace(/\/$/, '') || x.path.indexOf(prefix) === 0;
        }).slice(0, 20);
        if (!files.length) throw new Error('没有在该仓库 / 目录中找到 SKILL.md');
        for (var i = 0; i < files.length; i++) {
          try {
            var rawUrl = 'https://raw.githubusercontent.com/' + owner + '/' + repo + '/' + branch.split('/').map(encodeURIComponent).join('/') + '/' + files[i].path.split('/').map(encodeURIComponent).join('/');
            var md = await skillsFetchText(rawUrl);
            var hint = files[i].path.split('/').slice(-2, -1)[0] || files[i].path.replace(/\/?SKILL\.md$/i, '');
            skillImportMarkdown(md, hint, 'github', results);
          } catch (e1) { results.failed.push({ name: files[i].path, reason: String(e1 && e1.message || e1) }); }
        }
      }
    } else {
      var raw = await skillsFetchText(url.toString());
      if (/\.json(\?|$)/i.test(url.pathname + url.search)) {
        skillImportJsonPack(JSON.parse(raw), host || 'import', results);
      } else {
        var hint2 = decodeURIComponent(url.pathname.split('/').pop() || '导入技能').replace(/\.md$/i, '');
        skillImportMarkdown(raw, hint2 === 'SKILL' ? '导入技能' : hint2, host || 'import', results);
      }
    }
    if (!results.imported.length && !results.skipped.length && results.failed.length) results.ok = false;
    return results;
  } catch (e) {
    return { ok: false, error: String(e && e.message || e), imported: results.imported, failed: results.failed, skipped: results.skipped };
  }
});

function senderWindow(ev) {
  try { return ev && ev.sender ? BrowserWindow.fromWebContents(ev.sender) : null; }
  catch (e) { return null; }
}
ipcMain.on('win-min', function (ev) { const w = senderWindow(ev); if (w) w.minimize(); });
ipcMain.on('win-max', function (ev) {
  const w = senderWindow(ev);
  if (!w || w.isDestroyed()) return;
  /* 防止渲染端重复绑定导致同一次点击触发两次 win-max（最大化后立刻还原） */
  const now = Date.now();
  if (now - (Number(w.__whaleLastMaxAt) || 0) < 120) return;
  w.__whaleLastMaxAt = now;
  /* 使用系统原生最大化：自动适配当前显示器 / 任务栏 / 多屏与 Windows 贴靠 */
  if (w.isMaximized()) w.unmaximize(); else w.maximize();
});
ipcMain.on('win-close', function (ev) { const w = senderWindow(ev); if (w) w.close(); });
ipcMain.handle('win-ismax', function (ev) { const w = senderWindow(ev); return !!(w && !w.isDestroyed() && w.isMaximized()); });
ipcMain.handle('win-reset', function (ev) {
  try {
    const w = senderWindow(ev);
    if (!w || w.isDestroyed()) return false;
    const electron = require('electron');
    const display = electron.screen.getDisplayMatching(w.getBounds()) || electron.screen.getPrimaryDisplay();
    const wa = display.workArea;
    const fit = fitWorkArea(wa);
    const b = { x: wa.x + Math.round((wa.width - fit.w) / 2), y: wa.y + Math.round((wa.height - fit.h) / 2), width: fit.w, height: fit.h };
    if (w.isMaximized()) w.unmaximize();
    try { w.setMinimumSize(fit.minW, fit.minH); } catch (e0) {}
    w.setBounds(b);
    if (w === win) saveWindowState(w);
    return { ok: true, bounds: b };
  } catch (e) { return { ok: false }; }
});
ipcMain.handle('win-top', function (ev, force) {
  try {
    const w = senderWindow(ev);
    if (!w || w.isDestroyed()) return false;
    const next = typeof force === 'boolean' ? force : !w.isAlwaysOnTop();
    w.setAlwaysOnTop(next);
    return !!w.isAlwaysOnTop();
  } catch (e) { return false; }
});
ipcMain.handle('win-istop', function (ev) {
  try { const w = senderWindow(ev); return !!(w && !w.isDestroyed() && w.isAlwaysOnTop()); } catch (e) { return false; }
});
ipcMain.handle('win-new', function () { return openExtraWindow().then(function () { return { ok: true }; }).catch(function (e) { return { ok: false, error: String((e && e.message) || e) }; }); });
ipcMain.handle('voice-start', function () { return startVoiceHelper(); });
ipcMain.handle('voice-pause', function () { return { ok: voiceWriteCmd('pause') }; });
ipcMain.handle('voice-resume', function () { return { ok: voiceWriteCmd('resume') }; });
ipcMain.handle('voice-stop', function () { stopVoiceHelper(); return { ok: true }; });

function winStatePath() {
  try { return path.join(userRoot(), 'window-state.json'); } catch (e) { return path.join(ROOT, 'window-state.json'); }
}
function loadWindowState() {
  try {
    const p = winStatePath();
    if (!fs.existsSync(p)) return null;
    const j = JSON.parse(fs.readFileSync(p, 'utf8'));
    if (!j || typeof j.width !== 'number' || typeof j.height !== 'number') return null;
    let w = Math.round(j.width), h = Math.round(j.height);
    if (!isFinite(w) || !isFinite(h) || w < 640 || h < 480) return null;
    /* 旧版默认 1480×920 状态迁移：改用自适应默认尺寸并重新居中 */
    if (j.v === undefined && w === 1480 && h === 920) return null;
    const electron = require('electron');
    const primary = electron.screen.getPrimaryDisplay();
    const hasPos = typeof j.x === 'number' && typeof j.y === 'number' && isFinite(j.x) && isFinite(j.y);
    let display = hasPos ? displayForBounds({ x: Math.round(j.x), y: Math.round(j.y), width: w, height: h }) : null;
    if (!display) {
      /* 上次位置在已断开的显示器 / 严重越界：保留尺寸并居中到主屏 */
      const b = clampToDisplay(primary, { width: w, height: h }, true);
      return b;
    }
    return clampToDisplay(display, { x: Math.round(j.x), y: Math.round(j.y), width: w, height: h }, false);
  } catch (e) { return null; }
}
function saveWindowState(target) {
  try {
    const w = target || win;
    if (!w || w.isDestroyed() || w !== win) return;
    if (w.isMaximized() || w.isMinimized() || w.isFullScreen()) return;
    const electron = require('electron');
    const b = w.getBounds();
    const display = electron.screen.getDisplayMatching(b) || electron.screen.getPrimaryDisplay();
    const fit = fitWorkArea(display.workArea);
    if (b.width < fit.minW || b.height < fit.minH) return;
    const nb = clampToDisplay(display, b, false);
    fs.writeFileSync(winStatePath(), JSON.stringify({ v: 2, x: nb.x, y: nb.y, width: nb.width, height: nb.height }));
  } catch (e) {}
}
function ensureWindowInDisplay() {
  try {
    if (!win || win.isDestroyed() || win.isMaximized() || win.isMinimized() || win.isFullScreen()) return;
    const electron = require('electron');
    const b = win.getBounds();
    const display = electron.screen.getDisplayMatching(b) || electron.screen.getPrimaryDisplay();
    const fit = fitWorkArea(display.workArea);
    const nb = clampToDisplay(display, b, false);
    const moved = nb.x !== b.x || nb.y !== b.y || nb.width !== b.width || nb.height !== b.height;
    if (moved) { try { win.setBounds(nb); } catch (e1) {} }
    try { win.setMinimumSize(fit.minW, fit.minH); } catch (e2) {}
  } catch (e) {}
}

function collectWindowSettings(sourceWin) {
  const keys = [
    'whale.provider', 'whale.apikey', 'whale.baseurl', 'whale.proto', 'whale.model', 'whale.access',
    'whale.brand', 'whale.theme', 'whale.scene', 'whale.v23.accent', 'whale.fx', 'whale.ui.zen',
    'whale.prompts.custom', 'whale.prompts.fav', 'whale.memory', 'whale.team.cfg', 'whale.brain.cfg',
    'whale.director.maxCycles', 'whale.v15.reasoning', 'whale.v15.web', 'whale.eula.v1', 'whale.guard.v1',
    'whale.closeAction', 'whale.input.expanded', 'whale.layout.alwaysOnTop', 'whale.layout.inspCollapsed',
    'whale.layout.sideCollapsed', 'whale.audio.scene', 'whale.audio.volume', 'whale.v28.telemetry',
    'whale.autotask.engine'
  ];
  return sourceWin.webContents.executeJavaScript(
    '(function(){var ks=' + JSON.stringify(keys) + ';var o={};for(var i=0;i<ks.length;i++){try{var v=localStorage.getItem(ks[i]);if(v!==null)o[ks[i]]=v;}catch(e){}}return o;})()',
    true
  ).then(function (v) { return v && typeof v === 'object' ? v : {}; }).catch(function () { return {}; });
}

function openExtraWindow() {
  extraOpenChain = extraOpenChain.then(async function () {
    const source = BrowserWindow.getFocusedWindow()
      || (lastActiveWindow && !lastActiveWindow.isDestroyed() ? lastActiveWindow : null)
      || (win && !win.isDestroyed() ? win : null)
      || BrowserWindow.getAllWindows()[0]
      || null;
    let seed = {};
    if (source && !source.isDestroyed()) {
      try { seed = await collectWindowSettings(source); } catch (e) {}
    }
    return createWindow({ extra: true, seed: seed });
  }).catch(function (e) {
    try { console.error('openExtraWindow failed', e); } catch (e2) {}
  });
  return extraOpenChain;
}

function createWindow(opts) {
  opts = opts || {};
  const isExtra = !!opts.extra;
  if (!isExtra && win && !win.isDestroyed()) {
    if (win.isMinimized()) win.restore();
    if (!win.isVisible()) win.show();
    win.focus();
    return win;
  }
  const electron = require('electron');
  const primary = electron.screen.getPrimaryDisplay();
  const workArea = primary.workArea;
  const fit = fitWorkArea(workArea);
  let savedState = null;
  let slot = 0;
  let bounds;
  if (isExtra) {
    slot = extraSlot++;
    const anchor = BrowserWindow.getFocusedWindow()
      || (lastActiveWindow && !lastActiveWindow.isDestroyed() ? lastActiveWindow : null)
      || (win && !win.isDestroyed() ? win : null)
      || BrowserWindow.getAllWindows()[0]
      || null;
    let base = null;
    try {
      if (anchor && !anchor.isDestroyed()) {
        base = anchor.getBounds();
        if (anchor.isMaximized() || anchor.isFullScreen()) {
          base = electron.screen.getDisplayMatching(base).workArea;
        }
      }
    } catch (e0) {}
    if (!base) base = { x: workArea.x, y: workArea.y, width: fit.w, height: fit.h };
    const off = 28 + ((slot - 1) % 6) * 28;
    const candidate = {
      x: (typeof base.x === 'number' ? base.x : workArea.x) + off,
      y: (typeof base.y === 'number' ? base.y : workArea.y) + off,
      width: base.width || fit.w,
      height: base.height || fit.h
    };
    const display = electron.screen.getDisplayMatching(candidate) || primary;
    bounds = clampToDisplay(display, candidate, false);
  } else {
    savedState = loadWindowState();
    bounds = savedState || {
      x: workArea.x + Math.round((workArea.width - fit.w) / 2),
      y: workArea.y + Math.round((workArea.height - fit.h) / 2),
      width: fit.w, height: fit.h
    };
  }
  const targetDisplay = electron.screen.getDisplayMatching(bounds) || primary;
  const targetFit = fitWorkArea(targetDisplay.workArea);
  const usingSaved = !!savedState;
  const webPreferences = {
    preload: path.join(__dirname, 'preload.js'),
    contextIsolation: true,
    nodeIntegration: false,
    spellcheck: false,
    zoomFactor: 1.0,
    backgroundThrottling: false,
    devTools: process.env.WHALE_DEBUG === '1'
  };
  if (isExtra) {
    webPreferences.partition = 'persist:whale-extra-' + slot;
    try { require('electron').session.fromPartition(webPreferences.partition).setProxy({ proxyRules: 'direct://' }).catch(function () {}); } catch (e) {}
  }
  const winOpts = {
    x: bounds.x,
    y: bounds.y,
    width: bounds.width,
    height: bounds.height,
    minWidth: targetFit.minW,
    minHeight: targetFit.minH,
    backgroundColor: '#04070D',
    title: isExtra ? '鲸鱼娘 · 独立窗口' : '鲸鱼娘',
    autoHideMenuBar: true,
    frame: false,
    titleBarStyle: 'hidden',
    show: false,
    webPreferences: webPreferences
  };
  const bw = new BrowserWindow(winOpts);
  startupLog('window_created');
  const wcId = bw.webContents.id;
  if (isExtra) pendingSeeds.set(wcId, Object.assign({}, opts.seed || {}));
  if (!isExtra) win = bw;

  bw.loadFile(path.join(__dirname, 'whale-sky.html'));
  bw.webContents.on('did-fail-load', function (event, code, description) { startupLog('did-fail-load', new Error(code + ': ' + description)); });
  const showFallback = setTimeout(function () {
    if (!bw.isDestroyed() && !bw.isVisible() && process.env.WHALE_TEST_HIDDEN !== '1') { bw.show(); bw.focus(); }
  }, 10000);
  bw.once('closed', function () { clearTimeout(showFallback); });
  /* CLOSE-INSERTED */
  try { bw.on('close', function (e) { if (app.isQuitting) return; e.preventDefault(); try { bw.webContents.send('whale-ask-close'); } catch (err) {} }); } catch (e) {}

  bw.on('focus', function () { lastActiveWindow = bw; });
  bw.once('ready-to-show', function () {
    clearTimeout(showFallback);
    startupLog('ready_to_show');
    bw.webContents.setZoomFactor(1.0);
    injectConfig(bw);
    try { if (!usingSaved) bw.setBounds(bounds); } catch (e0) {}
    if (process.env.WHALE_TEST_HIDDEN !== '1') { bw.show(); bw.focus(); }
  });
  bw.on('maximize', function () { try { bw.webContents.send('win-state', true); } catch (e) {} });
  bw.on('unmaximize', function () { try { bw.webContents.send('win-state', false); } catch (e) {} });
  try {
    let winStateTimer = null;
    const scheduleWinState = function () {
      if (isExtra) return;
      clearTimeout(winStateTimer);
      winStateTimer = setTimeout(function () { saveWindowState(bw); }, 350);
    };
    if (!isExtra) {
      bw.on('resize', scheduleWinState);
      bw.on('move', scheduleWinState);
      bw.on('maximize', scheduleWinState);
      bw.on('unmaximize', scheduleWinState);
      bw.on('close', function () { clearTimeout(winStateTimer); saveWindowState(bw); });
    }
    bw.on('closed', function () { clearTimeout(winStateTimer); });
  } catch (e) {}
  bw.webContents.on('did-finish-load', function () { injectConfig(bw); });
  bw.webContents.on('before-input-event', function (ev, input) {
    const k = (input.key || '').toLowerCase();
    if ((input.control || input.meta) && !input.alt && k === 'n') {
      ev.preventDefault();
      openExtraWindow();
      return;
    }
    /* 生产模式下屏蔽 F12 / Ctrl+Shift+I / Ctrl+Shift+J / Ctrl+U */
    if (process.env.WHALE_DEBUG === '1') return;
    if (k === 'f12') { ev.preventDefault(); return; }
    if ((input.control || input.meta) && input.shift && (k === 'i' || k === 'j' || k === 'c')) { ev.preventDefault(); return; }
    if ((input.control || input.meta) && k === 'u') { ev.preventDefault(); }
  });
  /* v1.0.13: 最小化/遮挡时仍保持流式定时器；渲染进程异常时自动恢复，避免白屏卡死 */
  var crashReloadTimes = [];
  function runtimeLog(rec) {
    try {
      var f = path.join(userRoot(), 'whale-runtime.log');
      try { if (fs.existsSync(f) && fs.statSync(f).size > 256 * 1024) fs.renameSync(f, f + '.1'); } catch (e0) {}
      fs.appendFileSync(f, JSON.stringify(Object.assign({ at: new Date().toISOString(), app: app.getVersion() }, rec)) + '\n', 'utf8');
    } catch (e0) {}
  }
  bw.webContents.on('render-process-gone', function (ev, details) {
    var reason = (details && details.reason) || 'unknown';
    if (reason === 'clean-exit' || app.isQuitting) return;
    runtimeLog({ ev: 'renderer_gone', reason: reason, exitCode: details && details.exitCode });
    var now = Date.now();
    crashReloadTimes = crashReloadTimes.filter(function (t) { return now - t < 60000; });
    if (crashReloadTimes.length >= 3) return;
    crashReloadTimes.push(now);
    setTimeout(function () {
      try { if (bw && !bw.isDestroyed()) bw.webContents.reload(); } catch (e1) {}
    }, 700);
  });
  bw.webContents.on('unresponsive', function () { runtimeLog({ ev: 'renderer_unresponsive' }); });
  bw.on('closed', function () {
    pendingSeeds.delete(wcId);
    if (lastActiveWindow === bw) lastActiveWindow = null;
    if (win === bw) win = null;
  });
  return bw;
}


/* ================= 技能包：本地加密 + 授权解锁 ================= */
const PACKS_DIR = path.join(ROOT, 'packs');
const SKILLS_DIR = path.join(ROOT, 'skills');
const LIC_PREFIX = '_lic_';

function packKeyFile() { return path.join(userRoot(), 'packkeys.json'); }
function readKeyMap() { try { return JSON.parse(fs.readFileSync(packKeyFile(), 'utf8')) || {}; } catch (e) { return {}; } }
function saveKeyMap(m) { try { fs.writeFileSync(packKeyFile(), JSON.stringify(m)); } catch (e) {} }
function discoverPacks() {
  try { return fs.readdirSync(PACKS_DIR).filter(function (f) { return /\.enc$/.test(f); }).map(function (f) { return f.replace(/\.enc$/, ''); }); }
  catch (e) { return []; }
}
function unlockPack(pack, keyHex) {
  try {
    if (!/^[a-f0-9]{64}$/i.test(String(keyHex || ''))) return { ok: false, error: 'bad_key' };
    if (!/^[a-z0-9-]+$/.test(String(pack))) return { ok: false, error: 'bad_pack' };
    const enc = path.join(PACKS_DIR, pack + '.enc');
    if (!fs.existsSync(enc)) return { ok: false, error: 'no_blob' };
    const b = fs.readFileSync(enc);
    if (b.subarray(0, 5).toString() !== 'WHPK1') return { ok: false, error: 'bad_magic' };
    const iv = b.subarray(5, 17), tag = b.subarray(17, 33), ct = b.subarray(33);
    let plain = null;
    try {
      const d = crypto.createDecipheriv('aes-256-gcm', Buffer.from(keyHex, 'hex'), iv);
      d.setAuthTag(tag);
      plain = Buffer.concat([d.update(ct), d.final()]);
    } catch (e) { return { ok: false, error: 'decrypt_failed' }; }
    const obj = JSON.parse(plain.toString('utf8'));
    if (!obj || !Array.isArray(obj.files)) return { ok: false, error: 'bad_payload' };
    const outDir = path.join(SKILLS_DIR, LIC_PREFIX + pack);
    try { fs.rmSync(outDir, { recursive: true, force: true }); } catch (e) {}
    let n = 0;
    for (const f of obj.files) {
      const rel = String(f.rel || '').replace(/\\/g, '/');
      if (!rel || rel.indexOf('..') >= 0) continue;
      const dst = path.join(outDir, rel);
      if (dst.indexOf(outDir) !== 0) continue;
      fs.mkdirSync(path.dirname(dst), { recursive: true });
      fs.writeFileSync(dst, Buffer.from(f.data || '', 'base64'));
      n++;
    }
    return { ok: true, pack: pack, files: n, dir: outDir };
  } catch (e) { return { ok: false, error: String((e && e.message) || e) }; }
}
function lockPack(pack) { try { fs.rmSync(path.join(SKILLS_DIR, LIC_PREFIX + pack), { recursive: true, force: true }); } catch (e) {} }
function lockAll() { discoverPacks().forEach(lockPack); }

function pageEval(code) {
  try { return win && win.webContents ? win.webContents.executeJavaScript(code, true) : Promise.resolve(null); }
  catch (e) { return Promise.resolve(null); }
}
async function pageToken() {
  try {
    const v = await pageEval("(function(){var m=/^[A-Za-z0-9_-]{16,}\\.[A-Za-z0-9_-]{16,}$/;for(var i=0;i<localStorage.length;i++){var k=localStorage.key(i);var x=localStorage.getItem(k)||'';if(m.test(x))return x;}return '';})()");
    if (v) return String(v);
  } catch (e) {}
  return '';
}
async function pageBase() {
  try {
    const v = await pageEval("(function(){var ks=['whale.api','whale.base','whale.server','whale.rebucca'];for(var i=0;i<ks.length;i++){var x=localStorage.getItem(ks[i]);if(x&&/^https?:/.test(x))return x;}return 'https://api.rebucca.com/whale';})()");
    if (v && /^https?:/.test(String(v))) return String(v).replace(/\/+$/, '');
  } catch (e) {}
  return 'https://api.rebucca.com/whale';
}
async function syncPacks() {
  const packs = discoverPacks();
  if (!packs.length) return { ok: true, skipped: 'no_packs' };
  const keys = readKeyMap();
  for (const p of packs) { if (keys[p]) unlockPack(p, keys[p]); }
  const tok = await pageToken();
  if (!tok) return { ok: false, error: 'no_token', local: packs.filter(function (p) { return !!keys[p]; }) };
  const base = await pageBase();
  const out = {};
  for (const p of packs) {
    if (keys[p]) { out[p] = 'cached'; continue; }
    try {
      const r = await fetch(base + '/api/packs/key', {
        method: 'POST',
        headers: { 'content-type': 'application/json', authorization: 'Bearer ' + tok },
        body: JSON.stringify({ pack: p })
      });
      if (r.status === 200) {
        const j = await r.json();
        const u = unlockPack(p, j.key);
        if (u.ok) { keys[p] = j.key; out[p] = 'ok'; } else { out[p] = u.error; }
      } else { out[p] = 'http_' + r.status; }
    } catch (e) { out[p] = 'net_error'; }
  }
  saveKeyMap(keys);
  return { ok: true, result: out };
}

ipcMain.handle('whale-pack-state', async function () {
  const keys = readKeyMap();
  return {
    packs: discoverPacks().map(function (p) {
      return { pack: p, unlocked: !!(keys[p] && fs.existsSync(path.join(SKILLS_DIR, LIC_PREFIX + p))) };
    })
  };
});
ipcMain.handle('whale-pack-unlock', async function (ev, opts) { return unlockPack((opts || {}).pack, (opts || {}).key); });
ipcMain.handle('whale-pack-lock', async function (ev, opts) { lockPack((opts || {}).pack); return { ok: true }; });
ipcMain.handle('whale-pack-sync', async function () { return syncPacks(); });

// ---- legal audit / consent (appended) ----
(function(){
  const _fs = require('fs'), _p = require('path'), _c = require('crypto');
  function _dir(){ var d = _p.join(app.getPath('userData'), 'audit'); try { _fs.mkdirSync(d, { recursive: true }); } catch (e) {} return d; }
  function _sha(s){ return _c.createHash('sha256').update(String(s)).digest('hex'); }
  function _head(d){ try { return _fs.readFileSync(_p.join(d, '.head'), 'utf8').trim(); } catch (e) { return ''; } }
  function _mid(){ try { return _sha((IS_DARWIN ? [os.hostname(), process.env.USER || process.env.USERNAME || '', app.getPath('userData')] : [os.hostname(), process.env.COMPUTERNAME || '', process.env.USERNAME || '', app.getPath('userData')]).join('|')).slice(0, 12); } catch (e) { return 'na'; } }
  ipcMain.handle('whale-audit', function (ev, o) {
    try {
      o = o || {}; var d = _dir(); var now = new Date();
      var ym = now.toISOString().slice(0, 7).replace('-', '');
      var f = _p.join(d, 'audit-' + ym + '.jsonl');
      var prev = _head(d);
      var rec = { ts: now.toISOString(), ev: String(o.ev || '').slice(0, 32), rule: String(o.rule || '').slice(0, 64), len: Number(o.len || 0), mid: _mid(), app: String(app.getVersion()), prev: prev };
      rec.h = _sha(JSON.stringify(rec));
      try { if (_fs.existsSync(f) && _fs.statSync(f).size > 5 * 1024 * 1024) return { ok: true, skipped: 'size' }; } catch (e) {}
      _fs.appendFile(f, JSON.stringify(rec) + '\n', function () {});
      _fs.writeFile(_p.join(d, '.head'), rec.h, function () {});
      return { ok: true, h: rec.h };
    } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
  });
  ipcMain.handle('whale-consent', function (ev, o) {
    try {
      o = o || {}; var d = _dir(); var now = new Date();
      var txt = '鲸鱼娘 使用公告 v1（仅限学习研究，禁止违法行为）';
      var rec = { eulaVersion: String(o.eulaVersion || 'v1'), eulaSha256: _sha(txt), agreedAt: new Date(Number(o.agreedAt) || Date.now()).toISOString(), machineId: _mid(), appVersion: app.getVersion(), hostname: os.hostname(), user: process.env.USERNAME || '', prev: _head(d) };
      rec.hmac = _sha(JSON.stringify(rec));
      var f = _p.join(d, 'consent-' + now.toISOString().replace(/[:.]/g, '-') + '.json');
      _fs.writeFileSync(f, JSON.stringify(rec, null, 2));
      _fs.writeFile(_p.join(d, '.head'), rec.hmac, function () {});
      return { ok: true, file: f };
    } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
  });
})();
app.whenReady().then(function () {
  if (!__singleInstanceLock) return;
  try { require('electron').session.defaultSession.setProxy({ proxyRules: 'direct://' }).catch(function () {}); } catch (e) {}
  if (IS_DARWIN) {
    const editRoles = ['undo', 'redo', 'cut', 'copy', 'paste', 'selectAll'];
    Menu.setApplicationMenu(Menu.buildFromTemplate([
      { label: app.getName(), submenu: [{ role: 'about' }, { type: 'separator' }, { role: 'services' }, { type: 'separator' }, { role: 'hide' }, { role: 'hideOthers' }, { role: 'unhide' }, { type: 'separator' }, { role: 'quit' }] },
      { label: '编辑', submenu: editRoles.map(function (role) { return { role: role }; }) },
      { label: '窗口', submenu: [{ label: '新建窗口', accelerator: 'CmdOrCtrl+N', click: function () { openExtraWindow(); } }, { role: 'minimize' }, { role: 'zoom' }, { role: 'front' }] }
    ]));
  } else {
    Menu.setApplicationMenu(null);
  }
  startExecutor();
  createWindow();
  try {
    const elScreen = require('electron').screen;
    const onDisplayChange = function () { setTimeout(ensureWindowInDisplay, 160); };
    elScreen.on('display-metrics-changed', onDisplayChange);
    elScreen.on('display-removed', onDisplayChange);
    elScreen.on('display-added', onDisplayChange);
  } catch (e0) {}
  setTimeout(function () { syncPacks().catch(function () {}); }, 7000);
  setInterval(function () { syncPacks().catch(function () {}); }, 30 * 60 * 1000);
  app.on('activate', function () {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', function () {
  try { lockAll(); } catch (e) {}
  if (execProc) { try { execProc.kill(); } catch (e) {} }
  if (!IS_DARWIN) app.quit();
});


/* ===== CLOSE-CHOICE PATCH ===== */
(function () {
  try {
    const { Tray, Menu, nativeImage } = require('electron');
    let tray = null;
    function showRecentWindow() {
      try {
        const w = (lastActiveWindow && !lastActiveWindow.isDestroyed() ? lastActiveWindow : null)
          || BrowserWindow.getFocusedWindow()
          || BrowserWindow.getAllWindows()[0];
        if (!w) return;
        if (w.isMinimized()) w.restore();
        w.show();
        w.focus();
      } catch (e) {}
    }
    function ensureTray() {
      if (tray) return;
      try {
        const iconPath = path.join(__dirname, 'icon.png');
        const img = fs.existsSync(iconPath) ? nativeImage.createFromPath(iconPath) : nativeImage.createFromPath(process.execPath);
        tray = new Tray(img);
        tray.setToolTip('鲸鱼娘');
        tray.setContextMenu(Menu.buildFromTemplate([
          { label: '显示最近窗口', click: showRecentWindow },
          { label: '新建独立窗口', click: function () { openExtraWindow(); } },
          { type: 'separator' },
          { label: '彻底退出', click: function () { app.isQuitting = true; app.quit(); } }
        ]));
        tray.on('click', showRecentWindow);
      } catch (e) {}
    }
    ipcMain.on('whale-hide', function (ev) { ensureTray(); try { const w = senderWindow(ev); if (w) w.hide(); } catch (e) {} });
    ipcMain.on('whale-quit', function () { app.isQuitting = true; app.quit(); });
  } catch (e) {}
})();
