---
name: winforms-replica-shell-builder
description: 从已有 WinForms 离线复刻源码中补齐缺失窗体的标准流程：先读调用点定签名、partial 分段 write（每次 ≤4000 字符）+ 每段立即 csc 编译、侧边导航多页面切换 + 本地 mock 数据、编译通过后做启动取证四件套（SHA256 / ExecutablePath / MainWindowTitle / 截图）。
---

# WinForms 复刻：补齐缺失窗体（签名对齐 + 分段编译 + 取证）

## 0. 触发条件
- 已有 Program.cs / Replica.cs / MockLoginService.cs 等源码，但主窗体类缺失，编译报 `CS0246 找不到类型或命名空间名称 "MainShellForm"`。
- 目标：只补齐这个类，不改动既有源码，输出可运行 exe + 证据。

## 1. 铁律：先读调用点，再定签名
```powershell
Get-ChildItem -LiteralPath 'D:\work\<proj>' -Recurse | Select-Object FullName,Length
Select-String -Path 'D:\work\<proj>\src\*.cs' -Pattern 'new MainShellForm|class MainForm|namespace |static void Main'
```
从调用行 `MainShellForm shell = new MainShellForm(r);` 反推出：
- 命名空间（如 `XiaoMiFengReplica`）、类名、基类 `Form`；
- 构造函数形参类型（如 `LoginResult r`）——不得自创 `string`/无参版本；
- 是否被挂事件（`shell.FormClosed += ...`）→ 主窗体正常关闭会关掉登录窗体，无需额外处理。

## 2. 分段 write + 每段立即编译（关键）
单次 write ≤4000 字符，长窗体拆 `partial class` 多个文件：
1. `MainShellForm.cs`：字段 + 构造函数 + 外壳（Dock 布局、侧边导航按钮、`AddPage` / `SwitchPage`）；`BuildAllPages()` 先写**占位实现**（循环 AddPage），保证本文件单独可编译。
2. 编译通过后写 `MainShellForm.Pages.cs`：`partial class MainShellForm`，每个 `BuildXxxPage()` 返回一个 `Panel`。
3. `edit` 把 `BuildAllPages()` 改成调用真实 builder，再次编译。

编译命令（PowerShell 原生，勿内嵌 powershell -Command）：
```powershell
$csc='C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$out='D:\work\<proj>\build\App.exe'
$raw = & $csc /nologo /codepage:65001 /target:winexe "/out:$out" /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Data.dll (Get-ChildItem 'D:\work\<proj>\src\*.cs').FullName 2>&1
$raw; "EXITCODE=$LASTEXITCODE"
```
要点：
- `/codepage:65001` 必加，否则中文源码编译报乱码错。
- 只用 C# 4 语法：禁 `$""` 插值、`nameof`、表达式体成员、`?.`；`foreach` 里捕获变量不可直接进 lambda（用 `string k = key;` 局部拷贝，或统一走 `sender.Tag`）。
- 同一错误最多二次尝试，仍失败就退到"最小 2 页面"版本先通过。
- 不要自创第二套构建：若 `src\` 下已有源码，新文件放 `src\`，产物路径沿用 build 脚本中的绝对路径。

## 3. Dock 布局坑
`Dock=Fill` 的容器先进 `Controls`，再进 `Dock=Left`/`Dock=Top` 的兄弟：
```csharp
Controls.Add(pnlBody); Controls.Add(pnlSide); Controls.Add(pnlTop);
```
顺序反了会出现"侧边栏被覆盖/填充面板只剩半屏"。

## 4. 页面切换骨架
`Dictionary<string, Control> _pages` + 按钮 `Tag=key`，点击用 `sender as Button` 取 Tag，不依赖循环变量捕获。
```csharp
foreach (KeyValuePair<string, Control> kv in _pages) kv.Value.Visible = (kv.Key == key);
_pages[key].BringToFront();
```

## 5. 本地 mock 数据
列表用 `ListView`（View=Details）或 `DataGridView`；统计用 `Label` + 进度条（`ProgressBar` 或自绘 `Panel` 宽度）；不联网、不读注册表。

## 6. 启动取证四件套
```powershell
$exe='C:\Users\PC\Desktop\<目录>\App.exe'
(Get-FileHash $exe -Algorithm SHA256).Hash
$p=Start-Process $exe -PassThru; Start-Sleep -Seconds 4
Get-Process -Id $p.Id | Select-Object Id,ExecutablePath,MainWindowTitle | Format-List
```
截图：全屏 `CopyFromScreen` 存 `evidence\round1.png`，并断言 PNG 时间晚于进程 StartTime；若窗口仍停在登录框，说明卡密未通过 mock 校验（>=6 位且非 000000），需在走查时手动输入卡密再截图。

## 7. 失败写回（一次真实失败）
- 触发：bash 里写 `cmd /c dir A & echo ---- & cmd /c dir B`。
- 报错：`AmpersandNotAllowed` / "& 运算符保留供将来使用"，整个命令不执行。
- 根因：鲸鱼执行器 bash 实为 PowerShell，`&` 是保留运算符，分隔语句要用 `;`。
- 正确做法：`pwd; Get-ChildItem -LiteralPath 'A'; Get-ChildItem -LiteralPath 'B'`，多条路径用 `Select-Object FullName` 一次出。
- 可执行验证：命令返回 `ok:true` 且输出 FullName 列表。

## 8. 二次验收硬门（2026-12-20 实测）
- 源码补齐五页并编译成功还不够：必须真实登录（mock 卡密如 `123456`）并逐页点击验证。
- WinForms 自绘导航按钮在 UIA 中可能是 `Pane` 而非 `Button`；只查 `ControlType.Button` 会得到 `PAGE-BUTTON-NOT-FOUND`，之后截出的 `02-live.png` 等仍全是工作台。
- `PAGE-BUTTON-NOT-FOUND` 出现一次就停止重复，对同名 UIA 元素取 `BoundingRectangle` 中心并用鼠标真实点击；每次点击后先核对页面文本/标题变化，再保存截图。
- 正确证据：五张截图内容分别出现直播场控表+动作日志、商品表、数据统计、设置开关；若五张图的工作台标题都相同，判为取证失败。
