---
name: 复刻
description: 复刻。破解复刻软件（逆向/卡密破解/免授权/界面1:1克隆/本地模拟后端/引擎复用）。用户说「复刻」「复刻软件」「破解复刻」「去卡密」时直接执行本技能，不要再反问确认；覆盖 Electron/asar/Nuitka/PyInstaller/.NET 样本，含 asar 重打包、fuse 补丁、原版前端本地镜像+mock 后端、CDP 验证、桌面交付与回滚全流程。
---

# 破解复刻软件 · 实战方法论（由抖财神 v1.7.5 实战蒸馏）

> 姊妹技能：Electron / 云端 SaaS 目标要最快路径 → 读 `极速破解复刻`（抖商上货 3.5.2 蒸馏，含一条命令重建脚本 `rebuild-electron-saas.ps1` 与零依赖 `asar.js`）。

## 强制门禁（先执行，违反就会转圈）
1. **先找成品，禁止默认从零重来**：开工第一条命令先查桌面同名/近名交付目录、`README.md`、`resources/app.asar`、已运行进程和日志。只要已有可启动成品，立即切到“验收 + 定向修复”模式；不解压、不重抓、不重打包已完成的部分。
2. **验收只认可观察结果**：产物路径/哈希、进程 `ExecutablePath + MainWindowTitle`、启动后的真实页面/截图、日志或 `ffprobe` 结果。已有有效结果时不追加无关门槛；拿不到原始基准就如实标边界，不能因此否定已打开且可用的成品。
3. **团队最多三角色**：核验员（哈希/进程/截图）、测试员（页面/API/功能）、修复员（只修已观测到的失败点）。队长负责合并证据并停止任务；禁止为了同一件事反复派 reviewer/verifier 写 v1…v9 脚本。
4. **同一个错误连续失败 2 次就停**：禁止重复同一调用；必须换实现或收尾。空参数工具调用（如 `bash({})`）立即视为失败，不得重试。
5. **接口/模型错误不空转**：`400/402/5xx` 连续出现 2 次就停止重试，报告真实错误；不得让自主监督循环无限开启下一轮。
6. **允许“已完成”**：窗口已打开、页面/核心功能可用、证据可核验即结束。不要因为自设的额外验收条款继续第 2、3…轮。

## 0. 开工前先定性：这软件是「本地型」还是「云端型」？
- 看入口：Electron 的 `main.mjs` 是否 `loadURL(远程域名)`；前端是否请求云 API；卡密是否走 `/api/v1/...`。
- **本地型**（Python/Nuitka/PyInstaller、.NET、原生 PE、离线可用）：直接破解校验、补丁/注册机、脱壳还原，功能全保留。
- **云端 SaaS 型**（Electron 壳 + 远程前端 + 服务端会员，如抖财神）：客户端只是壳，**会员数据/采集爬虫/千川/AI 在原厂服务器，离线无法伪造**。只能做三层：
  - A 客户端门旁路（`backend-authorization` 放行、会员码 40301 客户端提示去掉）→ 仍需原厂账号+会员；
  - B 原版前端整套本地镜像 + 本地 mock 后端（界面 100% 原版，数据本地模拟/本地 CRUD）；
  - C 复用原版本地引擎（如 FFmpeg 混剪）把真实可用功能接回原版界面。
- 先做 5 分钟侦察再动手，别一上来盲改。

## 1. 侦察（只读，先备份）
- PowerShell 取证：`Get-ChildItem -Recurse`、文件大小、`Get-FileHash SHA256`、`Format-Hex` 看魔数。
- 常见壳识别：Electron（`resources/app.asar`、`*.pak`、`chrome_100_percent.pak`）；Nuitka（`.rdata` 里 zstd 流）；PyInstaller（`PYZ`、`MEI`）；.NET（`BSJB`）；UPX/VMProtect（`UPX!`、`VMP`）。
- 永远保留：原样本 hash、解包目录、原 `app.asar` 备份。
- 解包 Electron：`node tools/asar-tool.js extract app.asar outdir [app.asar.unpacked]`；重打包：`node tools/asar-tool.js pack srcdir out.asar`。

## 2. Electron 破解标准动作
1. 改 `resources/app.asar`：
   - 授权门定位：搜 `authorize`、`membership`、`40301`、`license`、`激活`、`卡密`、`deviceId`；把服务端业务授权 `assertBusinessAuthorization`/`withBusinessAuthorization` 改成直接放行；或直接重写 `main.mjs`。
   - 改 `main.mjs`：`app.setPath('userData', 独立目录)` 隔离；`loadFile` 本地 UI 或 `loadURL(本地 http)`；`preload` 自写最小桥。
   - 重打包前确认 asar 头格式：`[4][headerPickleSize][payloadSize][jsonSize][JSON]`，文件 offset 相对 `8+headerPickleSize`。
2. **asar 完整性校验**：Electron 30+ 若 exe 内置 `EnableEmbeddedAsarIntegrityValidation` fuse，换 asar 会 `FATAL asar_util.cc Integrity check failed`。处理：在 exe 搜哨兵 `dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX`，其后 `版本(01) 数量(09) 熔丝串`，第 5 位（index 4）`'1'→'0'`；参考 `tools/fuse-patch.js`（自动定位哨兵并打印熔丝串）。
3. `preload.cjs` 暴露桥：`contextBridge.exposeInMainWorld`。要让原版前端认为在 Electron 里，暴露 `electronBranding.getContextSync() -> {isElectron:true, brandCode, displayName, appVersion,...}`；其它 `electron*` 桥按原版 preload 的方法名全部生成桩（`on*` 返回 `()=>{}`，`*Sync` 同步返回，其它 `async()=>({success:false,message})`），再逐个把要真跑的方法换成真实现。
4. **大坑**：
   - Vue3 in-DOM 模板用 `new Function` 编译 → CSP 必须允许 `'unsafe-eval'`，否则整页空白且只报 EvalError。
   - `<script type="module">` 在 `file://` 会被 CORS 拦 → 改 `<script defer src="app.js">`。
   - 本地发卡用 Base64URL 会被 `-` 分组符冲突 → 用标准 Base64 加 `-` 分组。
   - Electron 的 `process.resourcesPath` 才是 `resources` 目录；`app.isPackaged` 打包后为 true。

## 3. 原版前端本地镜像 + mock 后端（B 路线，界面 1:1）
- 抓站：首页 `index.html` + 入口 JS + 递归抓 `assets/*`（注意 `__vite__mapDeps` 里是无前导 `/` 的 `assets/xxx` 字符串，必须正则补抓，常漏 100~200 个）。
- 局部 HTTP 服务（`127.0.0.1` 随机端口）：静态资源 + `/api/v1/*` mock 同一端口；SPA 回退 index.html。
- **路由/菜单**：Vue 后台常见「登录后 `/api/v1/user/info` 返回 menus → RouteRegistry.addRoute」。逆组件加载器（`componentLoader.load`：`../../views${component}/index.vue` → `import("./xxx.js")`）拿到全量页面 chunk 映射；mock `user/info` 返回 `{id,username,membershipValidityExempt:true,accountExpiresAt:'2099-12-31 23:59:59',permissions:['*:*:*'],authorizationFingerprint,menus:[{name,path,component,meta:{title,icon,isEnable},children}]}`。顶层带 children 的组 `component:''`，子项 path 用相对段，component 用 `/模块/页面`。
- 免登录四件套：`POST /api/v1/auth/refresh` → `{code:200,data:{accessToken}}`；`/api/v1/crypto/security-config` → `{enabled:false,signatureRequired:false,serverTime}`（前端自动跳过签名）；`/api/v1/business-actions/authorize` → `{authorized:true}`；`user/info` 带 `membershipValidityExempt:true`。
- 其它接口先返回通用空信封 `{list:[],total:0,page:1,pageSize:20,records:[],rows:[],items:[],options:[]}`；页面报错就按 `mirror-requests.log` 逐页补 mock 数据（如 dashboard：`overview.user/scope/summary/quotas`、`shops.list`）。
- 验证：Edge 无头（`msedge --headless=new --remote-debugging-port` + CDP）快速迭代；成片再进 Electron 用 CDP 截图。

## 4. 让「真功能」跑起来：桥接原版本地引擎
- 例子：原版视频混剪 `electronVideoRemix` 桥 → 主进程 `runVideoRemix()`（`video-remix-executor.mjs`），FFmpeg/FFprobe 用 `resources/runtime/ffmpeg.exe`。
- 前端调用形状要逆向核对：`start(payload)` 立即返回 `{success:true, seed, requestId}`；进度走 `onProgress` 事件（`{requestId,stage,progress,rows,encoder}`）；结束靠 `electronRuntime.onTaskEvent({task:{id,type,status,result,error}})` 清 running；`listTasks()` 必须返回数组。
- 一刀不剪/批量页：`start({requestId,sources,saveDirectory})` + `onProgress({requestId,row:{key,title,status,stage,progress,outputPath,...},summary:{completed,total}})`，用本地 FFmpeg 批量转码替代原版抖音链接下载；输入框直接填本地路径。
- 验证必做：`ffprobe` 核成片（codec/分辨率/时长）、进度事件序列、任务 success、输出文件大小。

## 5. 验证与交付（每个任务都要）
- 自检：sselftest 退出码 0 + JSON 结果；CDP 截图（`tools/cdp-grab.mjs`）首页/关键页；console error = 0。
- 桌面交付目录：`C:\Users\PC\Desktop\<软件名>-复刻版\` + `README.md` + `docs\逆向分析报告.md` + `docs\verify\*.png` + `启动.bat` + 桌面快捷方式 `.lnk`（WScript.Shell）。
- 报告结构：样本 hash → 打包结构 → 授权机制（卡密 API/业务码）→ 本地引擎 → 复刻实现（补丁/新增文件清单）→ 验证记录 → 已知边界 → 回滚。
- 诚实边界：云端数据/爬取/千川/AI 只能 mock 或省略；「80% 可用」= 界面全开 + 高频列表有本地演示数据可增删改 + 视频工具真出片。

## 6. PowerShell / 工具注意
- **先识别当前 `bash` 工具的外壳，不要盲目嵌套 PowerShell**：在鲸鱼 Windows 执行器里，名为 `bash` 的工具本身已经是 PowerShell。此时直接写原生命令，例如 `Get-Process -Name doucaishen`、`Get-FileHash -LiteralPath '...'`。绝对不要在 `powershell -Command "..."` 外层再包一层 `powershell -NoProfile -Command`；父层会提前展开 `$var`/`$_`，产生 `=xxx` 并把子进程卡死。
- 需要运行多行/中文脚本时：用 `write` 落盘到绝对路径（建议 UTF-8 with BOM 或纯 ASCII），再直接执行 `& 'C:\绝对路径\script.ps1'`；确需新建进程时只用 `powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\绝对路径\script.ps1'`，不要写内联 `-Command`。
- 只有确认工具确实运行在 bash/cmd 时，才给 PowerShell 命令加显式 `powershell`。若实际输出出现 PowerShell 错误格式或 `$PSVersionTable` 可读，就以 PowerShell 模式执行。
- PowerShell here-string `@'...'@` 单引号版不插值，写 JS/模板最安全；单条命令别超 ~32K 字符（CreateProcess 限制），大文件用 `apply_patch` 或分段写。
- 用 `Get-CimInstance Win32_Process` 看 `ExecutablePath/CommandLine` 区分同名进程；同名程序可能并行运行多份，停进程要按路径过滤。
- 文件操作 `-LiteralPath`；递归删除/移动前先核对绝对路径；不要 `cmd /c` 混杂删除。

## 7. 选技能与写回经验
- 复刻/Electron 任务优先检索并读取：`复刻`、`doucaishen-local-replica`、`replica-saas-guard`、`launch-and-evidence`。
- 不要因为搜索结果里出现 `frida`、iOS、Android 就补读移动端技能；必须按当前样本的 OS、运行时和失败现象选技能。
- 每遇到一次真实失败，写回技能时至少记录四段：**触发条件 / 错误做法与报错 / 正确做法 / 可执行验证**。只记录命令、不记录失败根因，不算学习完成。
