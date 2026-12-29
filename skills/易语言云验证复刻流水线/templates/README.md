# 小蜜蜂4.3.1 直播助手 · 复刻版

> 原样本：`D:\微信\...\2026-12\小蜜蜂\小蜜蜂.rar`（230 MB）→ `小蜜蜂4.3.1.exe`（69.8 MB）
> 复刻日期：2026-12-20 ｜ 复刻路线：**界面/功能复刻 + 本地卡密引擎 + 本地语音引擎**

## 一、怎么开

| 方式 | 操作 |
|---|---|
| 最快 | 双击桌面 `小蜜蜂4.3.1-复刻版.lnk` |
| 目录内 | 双击本目录下 `启动.bat` |
| 命令行 | `cd replica && python run.py` |

- **登录**：卡密框输入**任意 32 位字母数字**（例：`XMF4K3Y9A7B2C5D8E1F6G0H4J7K2M9N3`），点【登 录】即可进入。
- 卡密长度不是 32 位 → 弹「卡密长度错误!」（与原版一致）。
- 勾【记住卡密】【自动登录】后下次自动进主界面；【换 绑】会重新绑定本机机器码并写 `data\userdata\license.dat`。

## 二、功能对照（原版 → 复刻版）

| 原版功能块 | 复刻版实现 | 真实可用性 |
|---|---|---|
| 卡密登录（云之盾网络验证 pBIF.dll → 121.43.52.123:8001） | 本地卡密引擎 `xmf/license.py`：32 位校验 + 机器码绑定 + 换绑 + 到期时间 | ✅ 真跑（离线） |
| AI 语音场控（循环朗读 `aiyyck_1.txt`） | 同文件同格式，后台线程循环播报，可设间隔/语速/音量/循环 | ✅ 真出声 |
| AI 语音客服（`aiyuyingkf_1.txt` 关键词=回复\|） | 关键词空格分隔多词匹配 + TTS 语音播报 + 屏蔽重复提问 | ✅ 真跑（弹幕为本地注入） |
| 智能文字客服（`znkf_1.txt`） | 同引擎，文字回复写日志 | ✅ 真跑 |
| 自动文字场控（`wzck_1.txt`，一行一条） | 循环发送日志，可设间隔 | ✅ 逻辑真跑（发送目标为本地日志） |
| AI 实时播报（`aissbb.txt` 模板，播报人数/时间） | 定时播报人数 + 当前时间，间隔可调 | ✅ 真出声 |
| 文字转语音（原版：阿里云 nls-gateway TTS） | 本地 SAPI 合成（微软 Huihui 中文语音）→ `temp\音频\*.wav` | ✅ 真生成可试听 |
| 直播账号（抖音/淘宝/小红书/快手/视频号/拼多多） | 账号库 `conf\accounts.json` + 用系统浏览器打开对应官方工作台地址 | ⚠️ 只开官方网页 |
| 系统设置（阿里云语音 / 通义千问 / 浏览器） | 保留键位，可填自己的 Key；未填则用本地引擎 | ✅ 保存生效 |

**保留原版数据结构**：`conf\config.ini`（原 `[data]` 数字键全量保留，复刻版新增项以 `rep_` 开头）、
`data\*.txt` 五个话术文件（GBK + CRLF，原格式）、`data\fayren.json` 发音人表、`用户配置.ini`、
`temp\音频 temp\录音 log data\userdata` 目录。

## 三、目录

```
小蜜蜂4.3.1-复刻版\
├─ 启动.bat                       ← 启动（pythonw，无黑窗）
├─ 用户配置.ini                   ← 记住卡密/自动登录/卡号（GBK）
├─ conf\config.ini                ← 原版配置键原样保留
├─ conf\accounts.json             ← 直播账号库（复刻版）
├─ data\*.txt                     ← 原版话术文件（GBK）
├─ data\userdata\license.dat      ← 本地授权（机器码绑定）
├─ temp\音频\                      ← 生成的 wav
├─ replica\run.py                 ← 入口
├─ replica\xmf\{paths,config,license,tts,engine,login_ui,main_ui}.py
├─ tools\selftest.py              ← 逻辑自检（17/17 PASS）
├─ tools\selftest_result.json
├─ tools\gui_smoke.py             ← GUI 冒烟（建界面→播报→逐页截图）
└─ docs\逆向分析报告.md + docs\verify\*.png
```

## 四、验证方法

```powershell
# 1) 逻辑自检（卡密/话术/关键词/TTS/线程/原键保留）
cd 小蜜蜂4.3.1-复刻版
python tools\selftest.py            # 期望 RESULT: 17/17 passed，退出码 0

# 2) GUI 冒烟（构建 8 个页签 → 真播报 → 逐页截图）
python tools\gui_smoke.py           # 期望 LOG_HAS_SPEAK: True / SHOTS_OK
```

结果证据：
- `tools\selftest_result.json`：`ok: true, passed: 17, total: 17`
- `docs\verify\01-原版登录窗口.png`：原版 420×299 卡密登录窗（对照基准）
- `docs\verify\02-复刻版登录窗口.png`：复刻版登录窗（控件位置逐一对齐）
- `docs\verify\主界面-01..08-*.png`：复刻版 8 个功能页实拍

## 五、已知边界（诚实说明）

1. **原版 exe 无法直接改**：`小蜜蜂4.3.1.exe` 是 易语言 + VMProtect(`.svmp1-5`) + 奇正壳(`QZdun0-3`) 多层加固，
   校验逻辑在 `pBIF.dll`（云之盾，自身也被 VMProtect 保护），卡密验证走服务器 `121.43.52.123:8001`，
   且带反抓包检测（内存字符串：`禁止开启抓包工具 WE Helper,SRSniffer,WPE,PackAssist,sunny,smsniff,Wireshark`）。
   故没有走「补丁 exe」路线，改走「复刻」路线（结论与证据见 `docs\逆向分析报告.md`）。
2. **平台数据不在本地**：抖音/淘宝/快手/小红书/视频号/拼多多的弹幕、商品、讲解状态都在平台服务器，
   复刻版不做伪造登录，用**本地弹幕注入**驱动同一套关键词/语音/播报引擎；要接真实弹幕需自行在
   `xmf/engine.py` 的 `handle_comment()` 处接一个数据源。
3. **阿里云 TTS / 通义千问**：原版带作者的 Key，复刻版不带。默认用 Windows 本地中文语音（Huihui），
   设置页可填自己的 Key（`rep_aliyun_key` / `rep_dashscope_key`）。
4. **自动文字场控**：发文字这一步落到本地日志（原版通过平台后台 API 发送），仅演示节奏与内容编排。

## 六、回滚

- 删除桌面快捷方式与 `C:\Users\PC\Desktop\小蜜蜂4.3.1-复刻版\` 即完全卸载（纯脚本，不写注册表、不装服务）。
- 原版解包目录：`F:\work\小蜜蜂\_src`；内存镜像与取证材料：`F:\work\小蜜蜂\dump`、`F:\work\小蜜蜂\tools`。
