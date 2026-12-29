---
name: replica-xitu
description: 复刻「洗图大师」类桌面工具——把它的界面做到像素接近、把核心功能用自有代码重写。用于「复刻界面 / 一模一样 / 复刻这个软件 / 照这个软件做个一样的」这类任务。产出可运行的本地 Web/桌面界面 + 去水印、批量处理、OCR 等能力，不复刻联网授权校验，不触碰对方服务器。
tags: [复刻, UI复刻, 洗图, 去水印, OpenCV, CEF, Electron, 界面还原]
---

# 复刻桌面工具（界面 + 功能）

## 什么时候用

用户说：

- 「复刻这个软件的界面，做到一模一样」
- 「照这个软件做一个，功能也要」
- 「洗图大师界面复刻 / 去水印功能复刻」

## 铁律（先看这三条）

1. **不复刻联网授权**。只做本地界面与本地图像处理；不请求、不扫描、不爆破对方服务端，不绕过在线校验。
2. **界面必须来自可见参照**。没有截图就没有「一模一样」——先拿截图，再动手。禁止凭空想象版面。
3. **先出骨架再抠细节**。一次只改一类东西（布局 → 配色 → 控件 → 间距），每步截图比对。

## 工作流

### 第 1 步：拿到参照

三种来源，按优先级：

**A. 用户给截图**（最快、最准）
让用户提供：主界面全窗、每个功能页、设置页、授权/登录弹窗。要求原图、不缩放、含窗口边框。

**B. 自己截**（目标程序能跑起来时）

```powershell
powershell -ExecutionPolicy Bypass -File scripts\capture_ui.ps1 -Exe "D:\path\app.exe" -OutDir "D:\work\shots"
```

它会：启动程序 → 等 12 秒 → 枚举该进程所有可见窗口 → 逐个 `CopyFromScreen` 截图 → 写 `index.json`（窗口标题、尺寸、坐标）。

若目标是启动器（点开只弹「在线更新」），先取消更新再看有没有主窗口；仍没有就回到 A。

**C. 录屏抽帧**（有交互流程时）
用户录 10–30 秒，`scripts\pixel_diff.py` 同目录下用 ffmpeg 抽帧比对。

### 第 2 步：拆版面（结构化描述）

对每张截图回答四个问题，写成 `references/ui-spec.md`：

```
窗口: 1280x800，圆角 8，标题栏高 32，背景 #F5F6F8
左栏: 宽 200，白底，分组标题 12px 灰 #8A8F99，项高 36
主区: 顶部工具栏 高 48，按钮间距 8，主色 #2F6BFF
右栏: 宽 260，属性分组，label 12px / value 13px
底部: 状态条 高 28，进度条 + 计数
```

不确定的数值先估，后面用 `pixel_diff.py` 收敛。

### 第 3 步：生成界面骨架

```powershell
python scripts\build_ui.py --shots "D:\work\shots" --out "D:\work\replica" --title "洗图大师"
```

产出 `D:\work\replica\index.html`：单文件、零依赖、含左栏/工具栏/画布/右栏/状态条，配色变量取自截图主色（`--accent`、`--bg`、`--panel`）。

这一步只保证**结构对**，不追求像素对。

### 第 4 步：逐轮收敛（关键）

改 → 截图 → 比对，循环：

```powershell
python scripts\pixel_diff.py --a "D:\work\shots\01.png" --b "D:\work\replica\shot.png" --report "D:\work\replica\diff.md"
```

输出：整体差异百分比、差异热区图、分区（左/中/右/顶/底）差异排名。

收敛目标：**整体差异 < 3%**，热区只剩文字抗锯齿。

每轮只改一个维度，否则分不清是哪一项起作用：

| 轮次 | 只改 |
|---|---|
| 1 | 区块尺寸与位置 |
| 2 | 背景/面板/分隔线颜色 |
| 3 | 字号、字重、行高 |
| 4 | 圆角、边框、阴影 |
| 5 | 图标与按钮状态（hover/active/禁用） |

### 第 5 步：功能复刻（去水印为主）

界面像了不等于能用。核心能力按「输入 → 处理 → 输出」实现：

**去水印（矩形/文字/半透明叠加）**

```powershell
python scripts\wm_remove.py --src "D:\work\in" --out "D:\work\out" --mode auto
```

- `--mode rect`：给 `--box x,y,w,h` 指定区域，`cv2.inpaint` 修补
- `--mode auto`：边缘检测 + 低饱和遮罩自动找水印区域
- `--mode text`：先 OCR 定位文字框，再按框修补
- `--batch`：整目录批处理，保留原图

**OCR（可选）**
目标软件用 `RapidOCR.dll`。复刻侧不强求同款，用能装上的即可：

```powershell
pip install rapidocr-onnxruntime
python -c "from rapidocr_onnxruntime import RapidOCR; print(RapidOCR()('test.png'))"
```

**批量与队列**
界面里的「添加图片 / 开始处理 / 输出目录」要真的接上处理脚本，不是摆设——按钮点了必须有文件产出。

### 第 6 步：交付

1. `index.html` 可直接双击打开，或塞进 Electron/现有客户端当页面
2. `scripts\` 里的处理脚本可独立跑
3. 写 `README.md`：界面对照表（复刻项 ✅/⚠️/❌）、功能对照表、差异百分比、已知差距

## 常见坑

| 现象 | 原因 | 处理 |
|---|---|---|
| 目标 exe 点开没界面 | 启动器先跑更新程序 | 取消更新；仍无则改用用户截图 |
| exe 里搜不到任何字符串 | 载荷加密，更新后才下载 | 不要硬啃二进制，走截图路线 |
| CEF 程序无 `app.asar` | 界面编译进原生层 | 同上，只能按可见版面复刻 |
| 截图是全黑 | 窗口用 GPU 合成 | 用 `PrintWindow` + `PW_RENDERFULLCONTENT`，或用 CDP 页内截图 |
| 截图尺寸不对 | 显示器 DPI 150% | 先 `SetProcessDpiAwareness(2)` 再截 |
| 中文乱码 | 脚本无 BOM 被按 GBK 读 | `[IO.File]::WriteAllText($f,$t,(New-Object System.Text.UTF8Encoding($true)))` |

## 反模式

- ❌ 没截图就开始写界面 —— 一定做不像
- ❌ 一次性把所有细节改完 —— 差异来源无法定位
- ❌ 复刻对方授权弹窗背后的联网校验 —— 越界且没必要
- ❌ 界面做好了但按钮不接处理 —— 交付时会被打回
