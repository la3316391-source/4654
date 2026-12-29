---
name: brainhub-hub
description: 本机桌面能力网关「开智中枢」BrainHub（http://127.0.0.1:18734，66 项接口）。当任务需要截屏看屏、语音播报、桌面通知、剪贴板读写、模拟键鼠打字、窗口/进程操作、本地文件读写与哈希、网页抓取、定时提醒、跨会话便签记忆、目录内正则搜索时使用。
agent_created: true
---

# 开智中枢 BrainHub v2 · 使用手册

一个跑在 `127.0.0.1:18734` 的本地 HTTP 能力网关，托盘常驻，零外部依赖。
`/docs` 返回全部接口的纯文本清单，`/capabilities` 返回 JSON，**不确定时先问它**。

## 快速开始

```powershell
# 探活
(Invoke-WebRequest 'http://127.0.0.1:18734/health' -UseBasicParsing).Content

# 中文一律 POST + UTF-8 body（GET 的中文编码在不同客户端会飘）
$b = [Text.Encoding]::UTF8.GetBytes('你好')
Invoke-WebRequest 'http://127.0.0.1:18734/say' -Method POST -Body $b -ContentType 'text/plain; charset=utf-8'
```

Python 侧：

```python
import json, urllib.request
def hub(path, data=None):
    req = urllib.request.Request('http://127.0.0.1:18734' + path,
                                 data=data.encode('utf-8') if data else None,
                                 headers={'Content-Type': 'text/plain; charset=utf-8'})
    return json.loads(urllib.request.urlopen(req, timeout=20).read().decode('utf-8'))
print(hub('/snapshot?scale=0.6'))
```

## 高频配方

| 目的 | 调用 |
|---|---|
| 看屏幕 | `/snapshot?scale=0.6` → 拿 path 再 `read_image` |
| 只看某个窗口 | `/snapshot?window=记事本&scale=0.6` |
| 让用户听结果 | `/say`（POST body 文本），或 `?file=1` 导出 wav |
| 弹提示 | `/notify?title=完成&msg=任务已结束&level=info` |
| 剪贴板往返 | `/clip?set=abc` 再 `/clip` 读回 |
| 往当前窗口打字 | `/focus?title=记事本` → `/type`（POST 文本，中文 OK） |
| 一串动作一次做完 | `/do?ops=click 100 200;wait 300;type 你好;key ctrl+s`（move/click/dclick/rclick/drag/wheel/type/enter/key/wait/focus） |
| 按控件名点按钮 | `/uia?title=窗口名` 看控件树 → `/uia-click?title=&name=确定`；填表 `/uia-set?title=&name=用户名&value=admin` |
| 读界面文字 | `/uia?title=窗口名&text=1`（无 OCR 时的替代） |
| 跑命令 | `/exec?cmd=git status`（或 `shell=cmd`），回 out/err/code |
| 注册表 / 服务 | `/reg?path=HKCU\Software\X&name=Y`、`/svc?name=wuauserv` |
| 下载 / 压缩 | `/download?url=&path=`、`/zip?path=&to=`、`/unzip?path=&to=` |
| 组合键 | `/key?combo=ctrl+shift+esc`、`ctrl+a`、`win+d`、`alt+tab` |
| 点按钮 | `/click?x=400&y=300&button=left`，双击 `&times=2` |
| 找窗口 | `/windows?limit=20`、`/foreground` |
| 抓进程 | `/ps?top=15`；结束 `/kill?name=notepad` |
| 读文件 | `/file?path=C:\x\log.txt&max=200000` |
| 写文件 | POST `/file?path=C:\x\out.md&append=1`，body 为内容 |
| 文件指纹 | `/hash?path=...`（sha256 + md5 + 字节数） |
| 搜代码 | `/grep?dir=C:\proj&pattern=TODO&ext=.js,.ts&max=50` |
| 抓网页 | `/fetch?url=https://...&max=200000` |
| 稍后提醒 | `/remind?minutes=10&text=喝水` → 到点自动播报+通知 |
| 记事情 | POST `/note?tag=项目` 正文，之后 `/note?list=20` 或 `?search=关键字` |
| 系统信息 | `/sysinfo`（内存/磁盘/屏幕/电池/运行时长） |
| 日志排查 | `/log?tail=80` |
| 等窗口/端口就绪 | `/wait?for=window&title=安装完成&timeout=30000`（process/port/file/idle） |
| 显示器与 DPI | `/screen`（多屏边界、工作区、缩放比例） |
| 识别屏幕文字 | `/ocr?rect=0,0,1280,720` 或 `/ocr?image=C:\x\shot.png`（lang=zh-Hans-CN） |
| 剪贴板里的文件 | `/clipfiles`（返回文件路径列表 + 是否含文本/图片） |
| 精确找控件 | `/uia-find?title=&aid=SearchEditBox&wait=1500` |
| 窗口截图带光标 | `/snapshot?window=记事本&cursor=1&format=jpg&quality=80` |
| 绝对时间提醒 | `/remind?at=18:30&text=下班` 或 `at=2026-12-01 09:00` |
| 删便签 | `/note?delete=<id>`；全清 `/note?clear=1` |
| 命令带工作目录/环境 | `/exec?cmd=git status&cwd=C:\proj&env=A=1;B=2` |
| 文件 base64 | `/file?path=..&base64=AAECAw=` 写入；`&base64=1` 读出 |

## 规则

- 中文务必 **POST + UTF-8**；`GET` 只用于纯 ASCII 参数。
- 返回可能是几十 KB 的 JSON，取需要的字段再进上下文，别整段贴回。
- `/type` `/key` `/click` 作用在**当前前台窗口**：先 `/focus` 再操作，操作前用 `/snapshot` 确认画面。
- `/kill`、`/lock`、`/monitoroff`、`/wallpaper`、`/restart` 是有副作用的操作，确认目标再调。
- 中枢掉线时：`powershell -NoProfile -ExecutionPolicy Bypass -File "<workspace>\brainhub\kaizhi.ps1"` 会自动拉起并自检。
- 中枢的源码/文档在 `<workspace>\brainhub\`（`BrainHub.cs`、`README.md`、`build.ps1`、`test-api.ps1`）。

## 与其它桥的分工

| 桥 | 端口 | 用途 |
|---|---|---|
| 开智中枢 BrainHub | 18734 | 本机桌面、文件、语音、记忆（本技能） |
| 浏览器桥 开智台 | 18731 | 真实 Edge 网页操控（登录态持久），`POST /act`、`/run`、`GET /shot.png` |
| windows-mcp 桌面桥 | MCP | 结构化 UI 自动化、注册表 |
