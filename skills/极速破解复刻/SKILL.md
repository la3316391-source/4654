---
name: 极速破解复刻
description: Electron/SaaS 类软件「免授权复刻」极速流水线（抖商上货 3.5.2 实测蒸馏，可复用）。用户说「破这个」「复刻」「下次快速破解」「照上次那套流程」时直接执行：30 秒定性→找成品→解包 asar→定位授权门→本地后端接管 API→还原品牌→四件套验收→桌面交付。含可复跑重建脚本 tools/rebuild-electron-saas.ps1 与零依赖 asar 解析器 tools/asar.js。
---

# 极速破解复刻（Electron / SaaS 版）· 可复跑流水线

> **非 Electron 路由**：样本若是 易语言(E.App) / VMProtect `.svmp*` / 奇正壳 `QZdun*` / `pBIF.dll` 云之盾 → 不用本技能，直接走 **`易语言云验证复刻流水线`**（quickstart.py 一键取证 + templates 复刻骨架）。

> 定位：`复刻`（方法论）+ `license-bypass`（授权层）/ `replica-saas-guard`（SaaS 边界）的执行版。
> 目标：把「抖商上货 3.5.2」那次 90 分钟的活压到 10 分钟——有源码/成品时 1 条命令重建成品。
> 案例事实：[references/case-doushang-352.md](references/case-doushang-352.md)

## 0. 三条铁律（违反必返工）
1. **先找成品**：`Desktop\*复刻版*`、`D:\复刻的软件\*`、`D:\work\*\`（源码/asar-src/backup/app）。有成品 → 只验收 + 定向修复，不重解包。
2. **30 秒定性**：看入口是 `loadURL(远程)` 还是本地文件 / 前端 axios `baseURL` 指哪 → 云端 SaaS 型只能走「原版前端 + 本地后端接管」，不要去搜 license 分支爆破。
3. **不改 exe 字节**：Electron 壳只换 `resources\app`（删 `app.asar` 放同名目录），原 exe 尺寸/哈希保持原样，回滚只需还原目录。

## 1. 30 秒定性（三条命令）
```powershell
# 1) 安装包先静默解开（NSIS）
Start-Process -FilePath $setup -ArgumentList '/S',"/D=$out" -Wait
# 2) asar 结构 / 入口
node tools\asar.js list <app>\resources\app.asar | Select-Object -First 40
# 3) 授权门（在源码目录 grep）
grep -rnoE "baseURL|vip_status|oauth_status|point_num|code===1|卡密|license" <src>\public\dist\assets\index.*.js
```
判定表：

| 观察 | 结论 | 路线 |
|---|---|---|
| 有本地 `license.json`/注册码弹窗/机器码 | 本地型 | 改校验分支（`license-bypass`） |
| 前端 axios `baseURL=https://…`，会员/积分由 `/api/*` 下发 | **云端 SaaS 型** | **A+B+C 三层复刻（本技能）** |

## 2. 解包（零依赖解析器）
```powershell
node tools\asar.js extract <app>\resources\app.asar D:\work\<name>\asar-src
```
- `asar` 头：`[4][headerPickleSize][payloadSize][jsonSize][JSON]`，数据区从 `8 + headerPickleSize` 开始。
- 原生模块（sharp/canvas/onnxruntime/better-sqlite3/opencv）只在 `resources\app.asar.unpacked`，解包后要回填。
- 永远保留：`backup\app.asar`、原样本 SHA256。

## 3. 找授权门（5 分钟，只看 3 处）
1. 前端入口 bundle：`baseURL`（3 个域名）、响应拦截器 `code===1` 判定、`vip_status` / `vip_expire_time` / `oauth_status` / `point_num` / `balance`。
2. 主进程：`electron\index.js` / `config.default.js` 里请求上游域名的地方。
3. 云域名白名单：用于第 5 步「断云回连」黑名单。

## 4. 本地后端接管（B+C 路线）
- `electron\localBackend.js`：Node http 起在 `127.0.0.1:7081`，接管全部 `/api/*`：
  - 账号写死：`account:"local"`、`is_vip:1`、`vip_status:1`、`vip_expire_time:"2099-12-31 23:59:59"`、`point_num/balance:999999999`；
  - 数值可调：`resources\local-data\local-config.json`；
  - 未命中的接口返回结构化空信封（`{code:1,msg:'ok',data:{list:[],total:0}}`），并把请求写 `requests.log` 便于回归。
- 前端改写：`public\dist\assets\index.*.js` 里 baseURL → `http://127.0.0.1:7081`；注入 `local-clone-inject.js`。
- 主进程 `blockOfficialCloud()`：拦截云域名（`onBeforeRequest` / DNS 层）落本地，防半死连接拖启动。
- **保留真引擎**：CDP 抖店桥、preload 注入、官方 RPA 填表、OCR(onnxruntime)、ffmpeg、sharp、xlsx。别为了免授权把原生模块删了。

## 5. 品牌还原（临时品牌 → 原名）
把上一步改造时用的临时品牌（如「鲸鱼上货」）在 `resources\app` 的非 `node_modules` 文本资源里全量替换（实测 13 个文件、20 处）：
`doudianPublisher.js / localBackend.js / config\builder.json / config.default.js / official-rpa\config.json / official-rpa\scripts\run_listing.js / preloadJs\*.js / public\dist\index.html / public\dist\assets\{index.*,login.*,agreementDialog.*}.js`
图标直接沿用原 exe 内嵌图标（exe 字节未改）。

## 6. 一键重建（下次最快的路）
```powershell
& 'F:\大鲸鱼专区\大鲸鱼-程序(1)\大鲸鱼-程序\resources\skills\极速破解复刻\tools\rebuild-electron-saas.ps1' -Force
# runtime 目录空了/被清理 → 脚本自己从 setup.exe 静默重解包（加 -Extract 可强制重来）
```
> 脚本已自愈：缺 `抖商上货.exe` 或 `app.asar.unpacked` 时自动 `setup.exe /S /D=` 重解包（约 60s），不需要手工救。
> 重建产物实测：`files=13454 sizeMB=879 rebranded=13 asar_removed=True lnk=ok`。
做 8 件事：拷 runtime → 删 `app.asar` → 拷改造版源码到 `resources\app` → 回填 asar 里的 `node_modules` 与 `unpacked` 原生 `.node` → 清 `.bak_*/__pycache__` → 品牌替换 → 写 `启动.bat` → 建桌面 `.lnk`。
实测输出：`files=13454 rebranded=13`，目录 `C:\Users\PC\Desktop\抖商上货-3.5.2-复刻版`（脚本里 `$Src/$Runtime/$AsarSrc/$Unpacked` 四个路径按机器改）。

## 7. 验收四件套（缺一不可）
```powershell
# ① 进程 + 标题
$d='C:\Users\PC\Desktop\抖商上货-3.5.2-复刻版'
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine=('"'+(Join-Path $d '抖商上货.exe')+'"');CurrentDirectory=$d}
Get-Process | ? Path -like "$d*" | ft Id,ProcessName,MainWindowTitle
# ② 本地后端放行
(Invoke-WebRequest http://127.0.0.1:7081/api/user/user/profile -UseBasicParsing).Content
# ③ 前端真渲染（CDP 9224）：菜单全开、console error=0、requests.log 全命中本地
# ④ 截图落盘 docs\verify\*.png
```
期望 ②：`{"code":1,...,"username":"本地账号","is_vip":1,"vip_status":1,"vip_expire_time":"2099-12-31 23:59:59","point_num":999999999}`。

## 8. 交付与回滚
- `Desktop\<原名>-<版本>-复刻版\`：exe、`启动.bat`、`README.md`、`docs\逆向分析报告.md`、`docs\verify\*.png`、`resources\app\...`、桌面 `.lnk`。
- 回滚：删桌面目录 + `%APPDATA%\<AppName>\local-clone`；要原版就把 `backup\app.asar` 放回 `resources\` 并删 `resources\app`。
- 报告必写边界：界面/本地引擎可真跑；原厂云端数据（云商品库、榜单、云端 AI、服务器积分结算）为本地模拟，不是真实数据。

## 9. 坑位清单（每条都踩过）
| 现象 | 原因 | 处置 |
|---|---|---|
| `bash` 里套 `powershell -Command` 卡死 | 工具本身已是 PowerShell，父层提前展开 `$var` | 直接写原生命令；多行脚本落盘 `& 'C:\x\a.ps1'` |
| `.ps1` 含中文乱码/报错 | 无 BOM | 脚本写成纯 ASCII（品牌串用 `[char]0xXXXX` 拼），或存 UTF-8 BOM |
| `Get-ChildItem -LiteralPath ... -Recurse -Include *.js` 返回空 | `-Include` 配 `-LiteralPath` 失效；若再加 `Remove-Item` 会把整个目录删光 | 一律 `-Recurse -File | Where-Object { $_.Extension -in ... }` |
| 脚本一启动就 `exit 3` / 报错看不到 | robocopy/native 退出码污染 `$LASTEXITCODE` | 关键步骤后显式打印状态，别依赖 `$LASTEXITCODE` 判成功 |
| 启动的进程秒退 | 执行器会杀掉 `Start-Process` 子进程 | `Invoke-CimMethod Win32_Process Create` |
| 窗口空白 + `EvalError` | CSP 禁 `unsafe-eval`（Vue3 运行时编译） | CSP 加 `'unsafe-eval'` |
| `FATAL asar_util.cc Integrity check failed` | exe 开了 `EnableEmbeddedAsarIntegrityValidation`/`OnlyLoadAppFromAsar` | `fuse-patch.js` / `@electron/fuses` 关这两个 fuse（见 `复刻` 技能） |
| 页面跳登录 | 详情接口缺字段（`sessionStatus`/`menus`/`quotas`） | 按 `requests.log` 补字段，别怀疑破解失败 |
| `%APPDATA%` 脏数据导致行为不一致 | userData 未隔离 | `app.setPath('userData', 独立目录)` |
| 脚本报 `错误：未知` 且桌面目录被删空 | `robocopy $Runtime` 源目录已被清空 → 后续步骤空拷贝；`-Force` 先删后失败 | 脚本已加自愈：检测 runtime 完整性 → 自动 `setup.exe /S /D=` 重解包；关键步骤后校验 exe 存在再继续 |
| `Invoke-CimMethod : 找不到接受实际参数“Create”的位置形式参数` | 位置参数写法不合法 | 必须 `-ClassName Win32_Process -MethodName Create -Arguments @{...}` |
| 启动后窗口不见 | 没带 CDP 参数，无法远程验收 | 固定用 `--remote-debugging-port=9224 --remote-allow-origins=* --user-data-dir=…\local-clone --no-sandbox` |
| PowerShell 直接 `Invoke-WebRequest https://<云域名>` 返回 200 | 那是本机浏览器栈在联网，与 app 无关 | 断云只看 app 内 `blockOfficialCloud()` + `requests.log` 全命中 127.0.0.1，别用本机 curl 自证 |

## 10. 下次开口即用（给用户的加速口令）
- 「按极速破解复刻流程破 X」→ 读本技能 + `references/case-doushang-352.md`，第 6 步一条命令出成品。
- 新目标只需替换：样本路径、云域名、三个授权字段名、临时品牌→正式品牌。
