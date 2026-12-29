---
name: electron-asar-license-audit
description: "Electron 应用 app.asar 解包与 main.js 授权校验点定位。适用于 Windows 下 Electron 打包的软件（resources\app.asar、main.js、preload.js、whale-sky.html 这类结构）：解析 asar 头、按偏移切出源码、静态定位 license / 试用计时 / 联网校验 / 机器码分支，改副本（.orig 备份）后运行验证。触发词：Electron 解包、app.asar、asar 解包、license 校验定位、试用期绕过分析、main.js 授权分支。"
---

# Electron 应用 asar 解包与 main.js 授权校验点定位

> 原则：**先解包读明文，再谈动态**。Electron 的授权逻辑 90% 在 `resources\app.asar` 里的 `main.js` / `preload.js` / 前端 bundle 的明文 JS 中，直接从 asar 头按偏移切出来读即可，不要一上来就 frida / 脱壳。

## 1. 什么时候用

- 目标目录有 `resources\app.asar`，或 `resources\app\package.json`（未打包形态）。
- exe 很大（>100MB，如 18MB+ 的 WhaleSky.exe 或 70MB 级），同目录有 `*.pak`、`icudtl.dat`、`v8_context_snapshot.bin`、`libEGL.dll`、`ffmpeg.dll` → 典型 Electron/CEF 分发结构。
- 想找「授权 / 试用到期 / 机器码绑定 / 联网心跳校验 / 登录态」的判断点。

## 2. 第一步：确认语言栈与壳（只读取证，不启动 exe）

```powershell
$root='<安装目录>\resources'; Get-ChildItem -LiteralPath $root -Force | ft Mode,Length,Name
```

判定依据（≥2 项交叉确认）：

| 特征 | 结论 |
|---|---|
| `resources\app.asar` 存在 | Electron，授权逻辑在 asar 内 JS |
| `locales\*.pak`、`icudtl.dat`、`v8_context_snapshot.bin`、`snapshot_blob.bin` | Chromium/Electron 运行时 |
| `chrome_100_percent.pak`、`resources.pak` | 同上 |
| 兄弟目录有 `resources\app\package.json` | 未封装（未打 asar），直接读 |
| 节区名 `.vmp0/.themida/.upx` 或 DIE 报壳 | 先按 `re-unpacking` 脱壳，再回来 |

16 字节头自检：asar 文件前 4 字节是 pickle size（通常 `04 00 00 00`），随后 3 个 uint32 = headerSize / jsonSize / json 长度。自己写解析器可验证真伪：

```python
import json,struct
head=open(p,'rb').read(16)
a,b,c,d=struct.unpack('<IIII',head)   # 4, headerSize, jsonLen…
f.seek(16); hdr=json.loads(f.read(d).decode('utf-8'))
```

## 3. 第二步：解包 asar（无 npm 依赖的纯 Python 版）

`@electron/asar` 需要 npm install；离线环境直接按头偏移切：

```python
import json,struct,os
p=r'...\resources\app.asar'; out=r'...\analysis\asar_out'
f=open(p,'rb'); a,b,c,d=struct.unpack('<IIII',f.read(16))
hdr=json.loads(f.read(d).decode('utf-8'))
base=16+d          # 文件数据区起点
base+= 8*( (d+3)//4*4 - d )  # 若对齐不足，按 4 字节补齐（标准 asar 为 16+d）

def walk(node,path):
    for k,v in node.get('files',{}).items():
        np=os.path.join(path,k)
        if 'files' in v: os.makedirs(np,exist_ok=True); walk(v,np)
        else:
            os.makedirs(path,exist_ok=True)
            f.seek(base+int(v['offset'])); open(np,'wb').write(f.read(v['size']))
walk(hdr,out)
```

验证：解出文件数、大小与头中 `size` 一致；`main.js`/`package.json`/`preload.js`/前端 html 应齐全。

## 4. 第三步：静态定位授权校验点

对 `main.js`（主进程）、`preload.js`、前端 bundle 逐个 `grep -n -i`：

- 关键字：`license`、`licence`、`trial`、`expire`、`激活`、`授权`、`注册码`、`序列号`、`machine`/`hwid`/`机器码`、`card`/`verify`、`sign`/`signature`、`token`、`heartbeat`、`online`、`http`。
- 常见模式：
  - **本地文件计时**：`app.getPath('userData')` 下写 `license.json`/`trial.dat`，含 `firstRun`、`expiresAt`、`lastRun` 时间戳；到期 `show dialog` + `app.quit()`。
  - **联网校验**：`net.request`/`fetch`/`axios` 打固定域名 `/api/v1/verify`，返回 `code===0` 才放行；常有离线宽限 `offlineGrace`。
  - **机器码绑定**：`os.networkInterfaces()` / `machineId` / `node-machine-id` / WMI `processorID` 组合 hash，与授权文件里的字段比对。
  - **进度/功能门**：`isPro`、`plan==='pro'`、`if(!activated) return {ok:false}`。
  - **心跳/定时检查**：`setInterval(verify, 600000)` 或渲染端定期 `postMessage`。
- 记录每个校验点的：**函数名、所在文件与行号、判断表达式、失败后果（退出/降级/弹窗）**，写入 progress.md。

## 5. 第四步：改副本（永远不动原件）

```powershell
Copy-Item -LiteralPath '<dir>\main.js' -Destination '<dir>\main.js.orig'   # 备份
Copy-Item -LiteralPath '<dir>\app.asar' -Destination '<dir>\app.asar.orig'
```

- 改 `main.js` 逻辑后**必须重新打包 asar**（或直接把 `resources\app.asar` 改名、用 `resources\app\` 目录形态启动，Electron 优先读 `app` 目录）。
- 重新打包：`npx @electron/asar pack app_dir out.asar`；离线时手写头：对每个文件算 offset，生成 `{files:{...}}` JSON，前置 4 个 uint32 + 补齐。
- 最小改动策略优先：把 `if (expired)` 改成 `if (false)`，或把校验函数 `return {ok:true}` 短路，而不是删逻辑。

## 6. 第五步：验证（必须有真实运行证据）

1. `node --check main.js` 语法自检（改过的副本）。
2. 启动目标 exe，观察：进程存在、窗口出现、授权墙消失、核心功能可用。
3. 保存截图 / 进程列表 / 日志作为证据；把启动命令、时间、结果写入 progress.md。
4. 有 `log/` 目录的目标，读最新日志确认没有 `license verify failed` 之类报错。

## 7. 常见坑

- 只改前端（渲染进程）不改主进程：主进程仍会 `app.quit()` / 拒发 IPC，界面解锁但功能不通。
- 改完 asar 忘了清缓存：`%APPDATA%\<app>` 下缓存/旧 `license.json` 会覆盖结果，必要时先备份再删。
- 中文路径：PowerShell 用 `-LiteralPath`，脚本文件存为 UTF-8 with BOM；bash 侧用 `/f/...` 形式并加引号。
- `base=16+d` 算漏掉对齐：解出来的文件头部会错位/乱码，用 `package.json` 首个字符是否为 `{` 自检。
- Electron 有 asar 完整性校验（`app.asar.integrity` / Fuse），若启动即崩，回去读 stderr 判断是否是被校验拦下。
- 混淆 JS：`javascript-obfuscator` / `webpack` 会把字符串拆散，先用关键字搜索确认是否混淆，必要时用 `js-reverse` 技能。

## 8. 自检清单

- [ ] 已确认 Electron 结构（app.asar + chromium 文件）
- [ ] asar 已按头偏移解出，文件数与大小核对一致
- [ ] main.js / preload.js / 前端 三处都已搜关键字
- [ ] 每个校验点记录了函数名/行号/判断表达式/失败后果
- [ ] 修改在副本上做，原件有 .orig 备份
- [ ] 改后 `node --check` 通过 + 真实启动成功 + 证据落盘

## 8. 踩坑：激活成功后界面还停在激活卡片（云创AI智剪 1.0.437 实测）

1. **前端激活门只在挂载时取一次状态**：unction rS(){ function I(){ ix().then(g=>s(g)) } useEffect(I,[]) }
   （GET /api/license/status，无轮询、无 focus 刷新）。先用 API / 写 license.json 激活、再让"已挂载的窗口"刷新——它不会自己变。
   → 必须**重启进程**（或 Ctrl+R 重载），不要以为破解失败。
2. **Electron 单实例锁**：日志 [app] another instance is running, quitting。再双击快捷方式不新开窗口也不提示，看着像"码无效"。
   → 改完授权先 Get-Process -Name <app> | Stop-Process -Force 再启动。
3. **验收别只看标题**：开 --remote-debugging-port=9222，用 CDP Runtime.evaluate 查 DOM：
   document.querySelector('.gate-card')?'GATE:VISIBLE':'GATE:none' + document.body.innerText.slice(0,300)。
   websocket 客户端要 suppress_origin=True，否则 CDP 回 403 Rejected an incoming WebSocket connection from the http://127.0.0.1:9222 origin。
   参考脚本 F:\work\云创AI智剪\tools\cdp_probe.py（PowerShell 里先 $env:PYTHONIOENCODING='utf-8' 否则中文/emoji 输出 gbk 报错）。
4. 同类形态的通用打点：canUse===false && enforced 才渲染 gate → 只要 /api/license/status 返回 canUse:true 且页面是新挂载的，就一定是主界面。