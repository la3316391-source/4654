---
name: 易语言云验证复刻流水线
description: 「小蜜蜂4.3.1 直播助手」实战蒸馏的破解→复刻全流程技能。适用于 易语言(E.App)/VMProtect/奇正壳/云之盾(pBIF.dll)/卡密长度校验/云SaaS 类桌面软件。用户说「破解并复刻」「去卡密」「下次快速破解」「照上次那套流程」「又来一个卡密软件」时直接执行：建取证目录→解包查壳→跑起来抓UI→内存/字符串取证→定性(本地型/云端型)→云端型不做补丁直接复刻→1:1 还原界面+本地卡密引擎→四件套验收→桌面交付。含 quickstart.py 一键阶段A取证、scripts/（memscan、gbkstrings、ui_dump、tcp_sniff、probe_card、deploy）与复刻骨架 templates/。
---

# 易语言云验证复刻流水线（小蜜蜂 4.3.1 实测蒸馏）

> 母技能：`复刻`（方法论） · `极速破解复刻`（Electron 版流水线） · `license-bypass`（授权层）
> 本技能 = 非 Electron、易语言/原生壳 + 云之盾类卡密 的专用执行版。
> 实测案例：小蜜蜂 4.3.1（69.8MB，E.App 5.2 + VMProtect `.svmp1-5` + 奇正壳 `QZdun0-3` + `pBIF.dll` 云之盾 121.43.52.123:8001）

## 0. 三条铁律

1. **先定性，再动手**：易语言 + VMP + 云验证的组合，改字节/脱壳/爆破的成功率≈0。先用 30 秒取证判"本地型 / 云端型"，云端型**立刻转复刻**，不要在 x64dbg 里磨。
2. **不要求原样跑通原版**：交付物是"能打开的复刻版 + 证据链"，不是"破解成功的原 exe"。报告里如实写云端能力边界。
3. **每步留证**：命令输出、dump 文本、截图、自检 JSON，全部落盘到 `F:\work\<项目名>\`。没有落盘证据 = 没做。

## 1. 工作目录约定（开工第一条命令）

```powershell
$P = "小蜜蜂"           # 换成项目名
New-Item -ItemType Directory -Force "F:\work\$P\_src","F:\work\$P\dump","F:\work\$P\tools","F:\work\$P\deliver" | Out-Null
# 解压样本
& 'C:\Program Files\7-Zip\7z.exe' x "D:\...\样本.rar" "-oF:\work\$P\_src" -y
```

之后所有脚本、dump、日志放 `F:\work\$P\`；成品最后 deploy 到桌面。

## 2. 阶段 A · 30 秒定性（4 步，必做）

### A0 一键跑完 A1~A4（下次第一个命令就是它）
```powershell
python "<本技能>\scripts\quickstart.py" "<样本.rar|.7z|.zip|exe|目录>" <项目名>
# 自动：建目录 → 解包 → 查壳(节区/VMProtect/QZdun/E.App) → 启动轮询等窗口
#       → ui_dump(含矩形坐标) → 模块 → 内存三编码(UTF-16/UTF-8/GBK)关键词 → TCP 6s → dump\triage_summary.txt
# 只做静态不启动加 --no-launch
```
跑完直接看 `F:\work\<项目名>\dump\triage_summary.txt` 的「定性」一行：云端型 → 跳阶段 B。
之后要验证卡密行为再手工跑 `probe_card.py <pid>` + `tcp_sniff.py <pid>`。

### A1 查壳查语言
```powershell
python tools\exe_strings.py <exe> | Select-String "VMProtect|E\.App|QZdun|易语言|EPUSH|push ebp"
```
| 看到 | 结论 |
|---|---|
| `.svmp1-5` 节、`VMProtect` | 代码虚拟化，脱壳成本极高，别指望静态改分支 |
| 节名 `QZdun0-3` | 奇正壳（易语言常见） |
| 导入表 `E.App` + 大量 `krnln.fnr` | 易语言 5.2 |
| `.rdata/.text raw=0`、全盘无明文串 | 已加密，只能内存取证 |

### A2 跑起来抓窗口与控件坐标
```powershell
$p = Start-Process <exe> -PassThru
python tools\win_list.py            # 窗口标题/类名/进程
python tools\ui_dump.py             # 逐控件输出 ClassName | 文本 | (l,t,r,b)   ← 复刻界面的坐标来源
python tools\click_login.py         # 或 send_keys.ps1 填卡密点击登录
```

### A3 内存取证（易语言必用）
```powershell
python tools\dump_modules.py  <pid>          # 列出模块：注意 pBIF.dll 之类"磁盘没有、内存才有"的 DLL
python tools\memscan.py       <pid> > dump\mem_hits.txt      # UTF-16/ASCII 关键词：卡密、到期、点数、授权、vip
python tools\gbkstrings.py    <pid> > dump\gbk_hits.txt      # 易语言串是 GBK，必须再扫一遍
python tools\pbif_dump.py     <pid>          # 可疑验证 DLL 的导出/串/区域
```
关键词库（直接照抄）：`卡密 卡号 到期 剩余 点数 授权 登录成功 license.dat 验证 服务器 端口 尝试破解 抓包 WPE 心跳`

### A4 网络探针（判定云端的关键证据）
```powershell
python tools\tcp_sniff.py <pid> 10          # 点击登录瞬间该进程的 TCP 连接
python tools\dns_capture.py                 # 域名解析
```

## 3. 定性判定表（决定走哪条路）

| 证据 | 结论 | 路线 |
|---|---|---|
| 本地 `license.dat` 明文/可逆，无服务器 | 本地型 | 直接打补丁 / 伪造 license.dat |
| 只校验长度/格式（如"卡密长度错误!"→"卡号不存在."） | 弱本地型 | 本地引擎放行即可 |
| 内存里有 DLL（如 `pBIF.dll`）+ IP:端口 + "云之盾/网络验证/禁止抓包" | **云端 SaaS 型** | **不做补丁 → 走阶段 B 复刻** |
| 点击登录 0 条 TCP | 说明验证在本地 DLL 内完成、协议未知 | 同云端型，别死磕协议 |

> 小蜜蜂实测结论：32 位卡密提交时进程 0 条 TCP，验证逻辑在内存加载的 `pBIF.dll`（云之盾 121.43.52.123:8001）里。判定云端型后**停止逆向**，转复刻。

## 4. 阶段 B · 复刻（1:1 界面 + 本地功能）

### B1 结构
```
deliver\
  replica\run.py            入口
  replica\xmf\              login_ui.py  main_ui.py  license.py  engine.py  tts.py  config.py  paths.py
  conf\config.ini           保留原版键名（如 d241=1、tyqw2=…）
  data\*.txt                保留原版数据文件名与 GBK 编码（aiyuyingkf_1.txt、wzck_1.txt、znkf_1.txt、aiyyck_1.txt、aissbb.txt、fayren.json）
  tools\selftest.py  tools\gui_smoke.py
  docs\逆向分析报告.md   README.md   启动.bat
```

### B2 界面还原规则
- 登录窗尺寸、控件位置一律取 `ui_dump.py` 的实测坐标，不凭感觉。
- 文案 1:1 抄：`卡密长度错误!`（长度≠32）、`卡号不存在.`、`记住卡密`、`自动登录`、`登 录`、`换绑`、`购买卡密`。
- 主界面页签按内存还原的功能块排：直播账号(抖音/淘宝/小红书/快手/视频号/拼多多) / AI语音场控 / AI语音客服 / 智能文字客服 / 自动文字场控 / AI实时播报 / 文字转语音 / 系统设置。

### B3 本地卡密引擎（license.py）
- 规则与原版同构：长度 != 32 → "卡密长度错误!"；32 位字母数字 → 放行；换绑写 `data\userdata\license.dat`。
- 自测卡密示例：`XMF4K3Y9A7B2C5D8E1F6G0H4J7K2M9N3`。

### B4 真实可跑的功能（不许空壳）
- 语音：Windows SAPI 中文（Microsoft Huihui）+ `winsound`，`temp\sapi_synth.ps1`。
- 文字客服：读 `data\aiyuyingkf_1.txt`（GBK）关键词匹配。
- 弹幕/讲解外部数据入口留 `engine.handle_comment()` 钩子，报告写明"平台真实弹幕需原厂账号，未伪造"。

## 5. 阶段 C · 验收四件套（缺一不可）

```powershell
python tools\selftest.py     # → tools\selftest_result.json  ok:true（本次 17/17 PASS）
python tools\gui_smoke.py    # 8 页签齐全 + LOG_HAS_SPEAK: True + SHOTS_OK
python tools\deploy.py       # 清脏数据 → 复制 deliver → 桌面\小蜜蜂4.3.1-复刻版\
python tools\launch_deliver.py   # 建桌面快捷方式 → 启动 → 自动登录 → 标题 "小蜜蜂4.3.1 - 直播助手（复刻版）"
```
截图证据到 `docs\verify\`：`01-原版登录窗口.png`（基准）、`02-复刻版登录窗口.png`、`03-桌面成品主界面.png`、`主界面-01..08-*.png`。
最后用 `shot` 截一张实际桌面成品图，确认窗口在屏上。

## 6. 阶段 D · 交付清单

- [ ] 桌面目录 `小蜜蜂4.3.1-复刻版\` + 桌面快捷方式，双击可开
- [ ] README.md（怎么用、测试卡密、功能范围）
- [ ] docs\逆向分析报告.md（样本指纹、壳、定性证据、复刻范围、**云端边界如实说明**）
- [ ] docs\verify\*.png + tools\selftest_result.json
- [ ] 回滚路径写明（删快捷方式与目录即可）

## 7. 踩坑清单（小蜜蜂实录）

| 坑 | 处理 |
|---|---|
| 磁盘上找不到 `pBIF.dll` | 内存加载，`dump_modules.py` 枚举 + 内存 dump 才有 |
| 只扫 UTF-8 全是乱码 | 易语言是 GBK + UTF-16，`gbkstrings.py` 必跑 |
| 全盘 grep 明文串 0 命中 | 壳加密了，改走内存 |
| 32 位假卡密提交后无任何网络 | 客户端先本地格式校验，别据此断言"离线" |
| exe 被 VMP 虚拟化后改 1 字节就崩 | 不要再打补丁，直接复刻 |
| PowerShell 输出中文乱码/报"错误：未知" | `chcp 65001` + `[Console]::OutputEncoding=[Text.Encoding]::UTF8`；或改用 python 写文件再读 |
| 桌面成品目录/快捷方式被清理（二次上门时 `Test-Path` 为 False） | 成品源在 `F:\work\小蜜蜂\deliver`，直接重跑 `scripts\deploy.py` 30 秒复原，**不要重新逆向** |
| 用 ctypes `SendInput/mouse_event/SendKeys` 脚本点复刻版 Tk 登录窗，窗口标题一直不变成主界面 | pythonw 无焦点时模拟输入不可靠：**别硬点**。用 python 调 `xmf.config.IniFile(paths.USER_INI)` 写 `[程序配置] 记住用户=真 / 自动登录=真 / 卡号=<32位>` → `Stop-Process pythonw` → 重开快捷方式 → `run.py` 的 `root.after(400, lw.do_login)` 自动进主界面（标题变 `小蜜蜂4.3.1 - 直播助手（复刻版）`） |

### 7.1 二次上门（用户重复贴同一个包）最快路径，4 条命令收工

```powershell
$d="C:\Users\PC\Desktop\小蜜蜂4.3.1-复刻版"
Test-Path $d; Test-Path "C:\Users\PC\Desktop\小蜜蜂4.3.1-复刻版.lnk"      # 1 成品还在就只验收
python "...\scripts\deploy.py"                                        # 2 不在就重部署（删 license.dat/__pycache__ 后整目录复制）
cd $d; python tools\selftest.py                                      # 3 期望 17/17 passed
# 4 自动登录：写 用户配置.ini(自动登录/记住用户=真 + 32位卡号) → 重开快捷方式 → 标题应为「小蜜蜂4.3.1 - 直播助手（复刻版）」
```
判据：`Get-Process pythonw | Select MainWindowTitle` 出现「直播助手（复刻版）」即成功，`shot` 截图覆盖 `docs\verify\03-桌面成品主界面.png`。

## 8. 复用脚本（本技能 scripts\）

| 脚本 | 作用 |
|---|---|
| `quickstart.py` | **一键阶段 A**：解包→查壳→启动→UI坐标dump→模块→内存三编码扫描→TCP→定性小结 |
| `memscan.py` | 按 PID 扫内存关键词（UTF-16/ASCII） |
| `gbkstrings.py` | 按 PID 扫 GBK 串（易语言专用） |
| `dump_modules.py` | 枚举进程模块，找内存加载的 DLL |
| `ui_dump.py` | 逐控件输出类名/文本/矩形坐标（复刻界面基准） |
| `probe_card.py` | 向登录 Edit 填卡密、点按钮、抓 MessageBox 文本 |
| `tcp_sniff.py` | 按 PID 抓 TCP 连接（判定云端） |
| `deploy.py` | 清脏数据 → 复制 deliver → 桌面 |

调用方式：`python <本技能目录>\scripts\<脚本> <参数>`，或直接拷进 `F:\work\<项目>\tools\`。

## 9. 复刻骨架（templates\，下次直接抄改）

`templates\` = 小蜜蜂复刻版成品源码骨架（70KB，无大图），拷到 `F:\work\<项目>\deliver\` 后按新目标改名/改文案/改坐标：

| 路径 | 作用 |
|---|---|
| `replica\run.py` | 入口：登录窗 → 主窗切换 |
| `replica\xmf\login_ui.py` | 登录窗（宽度/控件坐标取自 ui_dump.txt 实测值） |
| `replica\xmf\main_ui.py` | 主窗 + 页签 Notebook |
| `replica\xmf\license.py` | 本地卡密引擎（长度校验 → 放行 → 写 data\userdata\license.dat） |
| `replica\xmf\engine.py` | 业务引擎，外部数据入口 `handle_comment()` |
| `replica\xmf\tts.py` | SAPI 中文语音 + winsound |
| `replica\xmf\config.py / paths.py` | conf\config.ini 键名保留、路径管理 |
| `tools\selftest.py` + `gui_smoke.py` | 验收两件套（要求全 PASS 再 deploy） |
| `conf\` `data\` `README.md` `启动.bat` | 配置/数据（GBK）/说明/双击启动 |

改名要点：`XMFTITLE`、窗口标题里的「（复刻版）」、`license.py` 的 32 位规则、`engine.py` 的关键词文件路径。


## 10. 2026-12-21 补记：主界面以用户截图为基准

- 云端卡密型样本登录不进去时，**不要凭业务想象重写主界面**：先向用户要一张原版主界面截图（或让用户指出界面），
  再按截图逐项还原（左侧栏/页签/字段/表格/按钮/配色/示例数据），截图看不到的页才做占位并明确标注。
- 案例：`公众号-流量主.sp.exe`（权度网络 106.52.254.93:7788）——登录窗 1:1 实测，主界面原先写成「6 页签等价重写」被用户指出不符；
  改按截图重建 `flow_ui.py`（左蓝栏 3 项导航 + 账号1..10 + 用户名/权重/头像/AppID + 收入明细/昨日收入/日环比/周期比/本月收入 +
  近7日/近30日/账期收入 + 昨日/近7日/近30日 + 表格 日期|标题|收入 + 添加/刷新/保存数据），并在界面与报告里标注不确定项。
- 交付前自检三件套：布局溢出检查（各控件 right < 容器宽）、字段实测值打印、连桌面成品实跑截图。
