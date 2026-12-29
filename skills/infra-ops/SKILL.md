---
name: "infra-ops"
description: "Windows 上部署/守护/回滚自建服务（Node 脚本、代理、计划任务、SSH 远程机）。当要\"把服务跑起来、开机自启、远程机器部署、崩了怎么恢复、日志在哪\"时使用。产出可复现的部署脚本、自启项、健康检查与回滚步骤。"
title: "环境运维（Infra Ops）"
category: "other"
---
# 环境运维（Infra Ops）

**一句话：能重启、能回滚、能看见日志，才算"部署完成"；跑起来了不算。**

## 1. 这台环境的现状（先认清）

| 项 | 值 |
|---|---|
| 端口占用 | 8789 chat 代理、8791 license、9222 Edge CDP |
| 自启方式 | 计划任务（`ZkChatProxy` onlogon、`DSH-AutoStart`） |
| 远程 | `ssh zk@192.168.1.5`、`ssh zkssh@192.168.1.117`（密码同 `Zk2026abc12345`） |
| 便携 node（台式） | `C:\nodejs\node.exe`（不在 PATH） |
| 笔记本 node | `C:\Program Files\nodejs\node.exe` |
| 代理目录 | `C:\zk-proxy\`（`proxy.mjs` + `start.bat`） |

## 2. 部署五步（少一步就别说完事）

1. **落盘**：文件放到固定目录（`C:\<svc>\`），不要放桌面/临时目录
2. **启动器**：`start.bat` 纯 ASCII，写死环境变量（`CODEX_HOME`、`PROXY_PORT`），用绝对路径调 node
3. **后台起**：`Invoke-CimMethod Win32_Process Create`（SSH 断开不死）；不要用 `start /b > file`（这台机上输出会丢）
4. **健康检查**：必须有 `/health` 或等价探针，返回 JSON，**当场 curl 一次**
5. **自启**：`schtasks /create /tn <name> /tr "<start.bat>" /sc onlogon /rl highest /f`，然后 `schtasks /query /tn <name>` 确认存在

## 3. 守护与重启

- 看进程：`Get-CimInstance Win32_Process -Filter "Name='node.exe'" | Select ProcessId,CommandLine`
- 杀干净：按 `CommandLine -like '*zk-proxy*'` 精确杀，**别 `Stop-Process -Name node`**（会把 license 服务一起干掉）
- 重启：杀 → 等 1s → 重新 `Win32_Process.Create` → 等 2s → curl `/health`
- **重启后必须验证**：health 返回 `ok:true` 才算起来

## 4. 日志（没有日志 = 没有运维）

- 代理：`console.log` 到标准输出，重定向到 `C:\zk-proxy\proxy.log`
- 启动器里加：`>> C:\zk-proxy\proxy.log 2>&1`
- 排查顺序：**health → 进程在不在 → 端口在不在 → 日志最后 50 行**
- 日志滚动：超 10MB 就改名（`proxy.log.1`），别让它涨到几个 G

## 5. 备份与回滚（改之前先想好怎么退）

- **改任何 config 前**：`Copy-Item x x.bak-<yyyyMMdd-HHmmss>`
- **改代码前**：git 提交或 `.bak`
- **回滚**：`Copy-Item x.bak-<ts> x -Force` + 重启 + health 验证
- **不可逆操作清单**（做之前必须有人点头）：删数据文件、改生产 `.env`、`npm i -g` 升级全局包、改系统 PATH

## 6. 远程机操作（SSH）

- 一条命令模式：`ssh user@host "powershell -NoProfile -Command \"...\""`，**引号地狱就写 .py 用 paramiko**
- **ssh 会话不继承 `setx` 的新变量** → 一律走启动器 bat，别依赖环境变量
- 传中文/长脚本：base64 或 sftp 上传文件，**不要在命令行粘中文**
- 执行长命令：写输出到文件再读，避免 stdout 阻塞（paramiko `exec_command` 读不到 EOF 会挂）

## 7. 常见故障对照表

| 现象 | 根因 | 修法 |
|---|---|---|
| `ECONNREFUSED 127.0.0.1:8789` | 代理没起 | 跑 start.bat，看日志 |
| 计划任务显示 `N/A` 但不生效 | 触发条件是 onlogon，需重新登录 | 手动 `schtasks /run /tn ZkChatProxy` |
| `where node` 为空但 node 能用 | 便携版没进 PATH | 用绝对路径 `C:\nodejs\node.exe` |
| 服务起来了但 curl 超时 | 监听在 `127.0.0.1` 且被防火墙拦/端口被占 | `netstat -ano | findstr 8789` |
| SSH 通了但命令报"拒绝访问" | 非管理员会话 | `Start-Process powershell -Verb RunAs` |
| 中文全变乱码 | PowerShell 5.1 按 GBK 读 UTF-8 | 文件用 UTF-8 BOM 写，或 `-Encoding UTF8` 读写 |
| **JSON 报 `Unexpected UTF-8 BOM`** | PS 5.1 `Set-Content -Encoding UTF8` **会写 BOM** | 读时 `utf-8-sig` / 先剥 `\xef\xbb\xbf`；写 JSON 用 `-Encoding utf8` 后手工去 BOM |

## 8. 部署完成的标准（自检 6 条）

1. 文件在固定目录，路径写进文档
2. start.bat 能手动跑通
3. health 返回 ok
4. 计划任务存在且能 `/run` 成功
5. 日志有内容且能滚动
6. **杀掉进程后能按文档 3 步恢复** —— 没演练过不算

## 9. 反模式

- 服务跑在 `start /b` 的临时会话里，SSH 一断就没
- 用 `Stop-Process -Name node` 一把梭，把别的服务杀了
- 改配置不备份，出事只能重装
- 没有 health 接口，只能"看它像在跑"
- 部署完不写文档，三天后自己都忘了怎么起
