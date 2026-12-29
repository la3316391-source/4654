---
name: fusion-router
description: SkillFusion 总入口。遇到逆向、破解、绕卡密、抓包、Wi-Fi 握手、复刻、进攻、防御、环境部署或跨领域安全任务时先加载本技能，按目标类型路由到 fusion-* 与随包 reverse-skill 模块，并给出可执行命令、证据链和验证闭环。
---

# SkillFusion 总控路由

先判断任务，再加载一个主技能。不要把所有技能正文一次性读进来；DSH 的 skill 目录只展示摘要，正文按需加载。

## 输入最小化

从用户消息中抽取以下字段，缺失就按占位符继续执行，不反复追问：

- 目标：`TARGET`（文件、进程、域名、IP、APK、固件、小程序、PCAP、Wi-Fi SSID/BSSID）
- 类型：`native / .NET / Java / Electron / APK / IPA / JS / firmware / web / API / AD / cloud / container / network / wifi / pcap / product`
- 产物：`ARTIFACT`（补丁文件、注册机、PoC、报告、提取数据、抓包文件、复现工程、部署脚本）
- 约束：时间、目标范围、凭据来源、必须保留的原文件、需要复现的环境
- 验收：可运行、可回显、可回滚、可复现、能通过固定探针

## 路由表

| 任务信号 | 主技能 | 次技能 / 随包模块 |
| --- | --- | --- |
| 授权/注册/试用期/机器码/卡密/激活码/时间锁 | `fusion-crack-license` | `dotnet-reverse`、`thick-client`、`js-reverse`、`apk-reverse` |
| PE/ELF/Mach-O/APK/IPA/.NET/JS/固件逆向 | `fusion-reverse-engineering` | `reverse-engineering`、`ida-reverse`、`ghidra-reverse`、`radare2`、`apk-reverse`、`dotnet-reverse`、`firmware-pentest` |
| PCAP、tcpdump、Wireshark、mitmproxy、TLS 解密 | `fusion-packet-capture` | `protocol-reverse`、`wifi-wireless` |
| Wi-Fi 握手、PMKID、WPA/WPA2/WPA3、WPS、Evil Twin | `fusion-wifi-handshake` | `wifi-wireless`、`pentest-tools` |
| 软件/网页/界面/API 黑盒复刻 | `fusion-replicate` | `browser-automation`、`js-reverse`、`thick-client` |
| Web/API 渗透、漏洞利用、WAF 绕过 | `fusion-web-offense` | `api-security`、`pentest-tools`、`attack-chain`、`code-audit` |
| 内网、AD、横向、提权、隧道、云/容器 | `fusion-network-offense` | `windows-ad`、`cloud-k8s`、`database-security`、`pwn-chain` |
| 隐匿/OPSEC、TLS/HTTP2 握手指纹、低可观测 C2、隐蔽通道、EDR 规避、反取证 | `fusion-stealth-ops` | `edr-bypass-re`、`fusion-network-offense`、`fusion-packet-capture` |
| 加壳/虚拟化/混淆脱壳（VMProtect/Themida/Safengine/.NET/Java/Android/iOS/Python/JS/DRM） | `fusion-packer-reversing` | `xiaotao-win-flow`、`dotnet-reverse`、`apk-reverse`、`reverse-engineering` |
| 游戏外挂、ESP、Aimbot、内存读写、Unity/IL2CPP/Unreal、手游修改 | `fusion-game-cheat` | `fusion-anti-cheat-bypass`、`reverse-engineering`、`apk-reverse`、`mobile-reverse` |
| 反作弊/EDR/调试器/内核/DMA 隐藏与对抗 | `fusion-anti-cheat-bypass` | `fusion-game-cheat`、`edr-bypass-re`、`windows-ad` |
| 跨领域安全专项（DFIR/云/AD/威胁狩猎/检测/合规/供应链/AI 安全等） | `fusion-cyber-library` | `vendor/anthropic-cybersecurity-skills/skills/<name>/SKILL.md`（先用 `fusion-cyber-library/INDEX.md` 搜索） |
| 防御、加固、检测规则、DFIR、紫队 | `fusion-defense` | `threat-hunting`、`digital-forensics`、`threat-intelligence` |
| 环境准备、Kali/WSL/Docker/工具链 | `fusion-env-deploy` | `pentest-tools` |
| 证据归档、报告、复现包 | `fusion-evidence-report` | `docs-generator`、`case-review` |

其它场景：密码学/隐写/约束题先看 `reverse-engineering/references/crypto-decode-tools.md` 或通用技能目录；恶意样本看 `malware-analysis`；Exploit/Pwn 看 `pwn-chain`；EDR/AMSI 绕过看 `edr-bypass-re`；AI/Agent 安全看 `llm-security`；无线类看 `wifi-wireless`。

## 执行顺序

1. **读取目标事实**：文件类型、版本、架构、哈希、运行环境、用户可见入口。先做只读侦察，不先改文件。
2. **加载主技能**：用 skill 工具加载上表“主技能”；需要下层模块时再加载次技能。一次只把与任务直接相关的模块正文读入上下文。
3. **工具预检**：检查真实路径和版本，记录命令和版本，例如：
   ```powershell
   Get-Command python, py, node, npm, pwsh, git -ErrorAction SilentlyContinue | Select-Object Name, Source
   Get-Command x64dbg, windbg, ghidraRun, ida64, r2, rabin2, frida, adb, jadx, apktool, mitmproxy, ffuf, sqlmap, nmap, tshark, tcpdump, hashcat, aircrack-ng, hcxpcapngtool -ErrorAction SilentlyContinue | Select-Object Name, Source
   ```
   缺失工具先给出安装命令；不要假设旧路径存在。
4. **建立工作目录**：所有输出写入独立目录（例如 `work/<case>/`），保留原始文件哈希，生成 `evidence/`、`tools/`、`report/`。
5. **执行最小验证路径**：先命中最短可利用链，再扩展覆盖；每一步保存命令、输出、退出码和产物。
6. **验证**：不把命令返回 0 当成功；检查文件存在、字节变化、运行回显、网络回包、测试通过、回滚恢复。
7. **交付**：输出路径、变更摘要、复现命令、测试记录、已知限制、回滚步骤。

## 统一验收口径

- 逆向：恢复至少一个关键算法/校验函数，给出地址、伪代码、输入输出样例和验证脚本。
- 破解/绕卡密：覆盖全新安装、重启、离线、错误许可、过期/异机、篡改检测；保存补丁和原始备份。
- 抓包：有可重放的 PCAP，含捕获接口、过滤器、TLS keylog 说明、协议字段提取结果。
- 握手：有握手/PMKID 校验结果、hash 行数、破解命令和耗时；恢复网卡模式及临时文件。
- 复刻：可运行工程 + 与原目标的差异清单 + 自动化对照测试。
- 进攻：目标可达性、漏洞验证请求/响应、影响证据、清理记录。
- 防御：基线差异、检测规则、命中样例、误报分析、回滚/复测结果。
- 部署：从干净环境按脚本复跑成功，写清版本、路径、网络配置和卸载方式。

## 交付模板

```text
结论：<完成/部分完成/受阻点>
目标与前提：<目标、版本、架构、环境>
主技能与模块：<fusion-* + vendor 模块名>
关键证据：<E-001 ...>（命令、输出摘要、文件哈希、截图/PCAP/产物路径）
实现/步骤：<编号步骤，可复跑命令>
验证结果：<覆盖矩阵：通过/失败/未测；失败原因>
产物：<路径列表>
回滚与清理：<操作>
下一步：<最多 3 个可执行选项>
```

若任务跨多阶段，优先加载 `attack-chain` 或 `fusion-network-offense` 作为总编排，其余模块仅提供具体技术动作。
