const { contextBridge, ipcRenderer, webUtils } = require('electron');

(function seedWindowStorage() {
  try {
    const seed = ipcRenderer.sendSync('whale-window-seed');
    if (!seed || typeof seed !== 'object') return;
    Object.keys(seed).forEach(function (k) {
      try { localStorage.setItem(k, String(seed[k])); } catch (e) {}
    });
  } catch (e) {}
})();

contextBridge.exposeInMainWorld('whaleWin', {
  min:   () => ipcRenderer.send('win-min'),
  max:   () => ipcRenderer.send('win-max'),
  close: () => ipcRenderer.send('win-close'),
  newWindow: () => ipcRenderer.invoke('win-new'),
  isMax: () => ipcRenderer.invoke('win-ismax'),
  resetWindow: () => ipcRenderer.invoke('win-reset'),
  top:   (force) => ipcRenderer.invoke('win-top', force),
  isTop: () => ipcRenderer.invoke('win-istop'),
  voiceStart: () => ipcRenderer.invoke('voice-start'),
  voicePause: () => ipcRenderer.invoke('voice-pause'),
  voiceResume: () => ipcRenderer.invoke('voice-resume'),
  voiceStop: () => ipcRenderer.invoke('voice-stop'),
  voiceOnEvent: (cb) => { ipcRenderer.on('voice-event', function (ev, data) { try { cb(data); } catch (e) {} }); },
  skillsHubCount: () => ipcRenderer.invoke('skills-hub-count'),
  skillsHubList: () => ipcRenderer.invoke('skills-hub-list'),
  skillsHubSave: (data) => ipcRenderer.invoke('skills-hub-save', data),
  skillsHubSaveMany: (list) => ipcRenderer.invoke('skills-hub-save-many', list),
  skillsHubDelete: (id) => ipcRenderer.invoke('skills-hub-delete', id),
  skillsHubImportUrl: (url) => ipcRenderer.invoke('skills-hub-import-url', url),
  skillsHubOpenDir: () => ipcRenderer.invoke('skills-hub-open-dir'),
  openExternal: (url) => ipcRenderer.invoke('open-external', url),
  save:  (content, defaultName) => ipcRenderer.invoke('whale-save', { content, defaultName }),
  saveBinary: (b64, defaultName, filters) => ipcRenderer.invoke('whale-save-bin', { b64, defaultName, filters }),
  activate: (code) => ipcRenderer.invoke('whale-activate', code),
  license: () => ipcRenderer.invoke('whale-license'),
  logout: () => ipcRenderer.invoke('whale-logout'),
  audit: (o) => ipcRenderer.invoke('whale-audit', o),
  consent: (o) => ipcRenderer.invoke('whale-consent', o),
  pathForFile: (file) => {
    try {
      if (file && typeof file.path === 'string' && file.path) return file.path;
      if (webUtils && webUtils.getPathForFile) return webUtils.getPathForFile(file) || '';
    } catch (e) {}
    return '';
  }
});
contextBridge.exposeInMainWorld('whaleClose', {
  onAskClose: function (cb) { ipcRenderer.on('whale-ask-close', function () { try { cb(); } catch (e) {} }); },
  hide: function () { ipcRenderer.send('whale-hide'); },
  quit: function () { ipcRenderer.send('whale-quit'); }
});

/* 每个窗口一个独立的 runId 起点，避免多窗口共用同一个 runId 在共享执行器里互相取消 */
try {
  contextBridge.exposeInMainWorld('__whaleWindowRunBase', Date.now() * 1000 + Math.floor(Math.random() * 1000));
} catch (e) {}
