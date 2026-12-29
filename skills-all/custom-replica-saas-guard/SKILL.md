---
name: replica-saas-guard
description: 复刻/破解软件防转圈守门员。适用于 Electron、app.asar、云端 SaaS、卡密在服务端、已有桌面成品、团队分工、启动取证、PowerShell 嵌套卡死、HTTP 400/402 空转。开工先复用成品、3 个角色封顶、失败两次换路、窗口打开即收尾。
category: 安全研究
tags: 复刻,破解,Electron,app.asar,SaaS,本地镜像,团队,防转圈,PowerShell,启动取证
source: local-fix-20261220
---

# replica-saas-guard · 复刻任务防转圈

命中 `复刻`、`Electron`、`app.asar`、`卡密`、`团队执行`、`启动取证` 时，先按本技能过门禁，再读 `复刻` 正文。

## 1. 先判定路线
- Electron + 远程前端 + 服务端卡密/会员 = **云端 SaaS**。不要继续尝试本地爆破服务端。
- 正确路线：客户端授权门旁路 + 原版前端本地镜像 + mock 登录/菜单/授权 + 复用原版本地引擎。
- 不要伪称已还原原厂账号、计费、采集、千川、AI 云端算力。

## 2. 先找已有成品
- 第一条只读命令查桌面同名/近名目录、`README.md`、`resources/app.asar`、运行进程与日志。
- 若已有可启动成品：只做“验收 + 定向修复”，禁止重新解压、重抓资源、重打包已完成部分。
- 验收只要求真实可核验：产物路径/哈希 + `ExecutablePath` + `MainWindowTitle` + 启动后的页面/截图 + 必要功能日志。
- 不能因缺失“原版基准哈希”否定已打开的窗口；拿不到基准就把边界写清。

## 3. 团队只设三角色
1. **核验员**：哈希、进程、窗口、截图。
2. **测试员**：首页/菜单/关键本地功能与日志。
3. **修复员**：只修已观测到的失败点。

队长合并证据；验收通过立即结束。禁止为了同一证据重复派 reviewer/verifier，禁止把任务拆成 30 轮空计划。

## 4. 失败两次必须换路
- 同一工具/命令连续失败或挂起 2 次：停止重试，换实现或收尾。
- 禁止空调用：`bash({})`、`write({})`、`read({})`。
- 同一路径失败后改用绝对路径；中文脚本先 `write` 到绝对路径再执行。
- HTTP `400/402/5xx` 连续 2 次：停止自主循环，报告模型名、余额或接口原文。
- 模型名用接口支持的真实值（如 `deepseek-flash`）；不在 `max` 长思考无输出时盲等。

## 5. PowerShell 外壳规则
- 鲸鱼 Windows 执行器的 `bash` 工具本身已经是 PowerShell。
- 直接运行：`Get-Process -Name doucaishen`、`Get-FileHash -LiteralPath '...'`。
- **禁止**在这个 PowerShell 包装层里再写内联 `powershell -Command "..."`；父层会先展开 `$var/$_`，把子命令破坏并卡死。
- 多行脚本：`write` 到 `C:\Users\PC\AppData\Local\Temp\<任务>\script.ps1`，再执行 `& 'C:\...\script.ps1'`；确需子进程时只用 `powershell -NoProfile -ExecutionPolicy Bypass -File '绝对路径'`。

## 6. 选技能
- 先 `skill_find` 搜 `复刻 Electron SaaS app.asar 本地镜像 团队 启动取证`，再读 `复刻`、`doucaishen-local-replica`、`launch-and-evidence`、`replica-saas-guard`。
- 不要把 `frida` 搜索命中的 iOS/Android 技能套到 Windows Electron 上；技能必须匹配 OS、运行时和故障现象。

## 7. 收尾与学习写回
- 窗口打开且页面可用就输出“已完成”，列出目录、哈希、PID/窗口、功能、云端边界和回滚方式。
- 每遇一次失败，更新技能必须写四段：触发条件 / 错误做法与报错 / 正确做法 / 可执行验证。

## 8. WinForms/本地复刻验证补钉
- 编译成功且出现登录框 ≠ 可用；必须用本地 mock 卡密（如 `123456`）登录，确认窗口标题进入“主界面（本地复刻版）”。
- UIA 找不到 Button 时，自绘导航可能暴露为 `Pane`：只查 `ControlType.Button` 会连续报 `PAGE-BUTTON-NOT-FOUND` 并产生 5 张相同工作台假截图。出现 1 次即改用名称匹配元素 + BoundingRectangle 中心鼠标点击。
- 每切一页先核对页面文本/标题真的变化，再保存截图；五张图内容相同即判取证失败，不得以文件名冒充完成。
