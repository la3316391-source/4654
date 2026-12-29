---
name: windows-gui-replica-runtime
description: 用 .NET Framework 自带的 csc.exe 离线编译 C# WinForms 仿制程序作为复刻产物（无需网络、无需 npm/Electron），并含启动-枚举-截图-哈希的单命令取证块与 SHA256 与原版比对方法。触发词：WinForms 复刻、csc 离线编译、桌面 GUI 仿制、截图取证、窗口标题枚举。
---

# Windows GUI 复刻运行时（csc 离线编译 + 取证）

## 0. 何时用
- 目标是被加壳/不可还原的 Windows 桌面程序，需要在隔离环境交付一个**真实可运行、窗口可见**的仿制体。
- Electron / npm 依赖不可用（无外网）时，首选系统自带 `.NET Framework csc.exe`。

## 1. 探测编译器（一条命令同时探多条路径）
```powershell
@('C:\Windows\Microsoft.NET\Framework64\v4.0.319\csc.exe',
  'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe',
  'C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe') | % { "$_ : $(Test-Path $_)" }
```
真实可用路径通常是 `Framework64\v4.0.30319\csc.exe` 与 `Framework\v4.0.30319\csc.exe`（v4.0.319 不存在是正常的）。

## 2. 源码模板（C# 4 语法，勿用插值/nameof/表达式体成员）
```csharp
using System; using System.Drawing; using System.Windows.Forms;
class MainForm : Form {
  public MainForm(){
    Text = "小蜜蜂4.3.1";
    Size = new Size(750, 390);
    FormBorderStyle = FormBorderStyle.FixedSingle;
    MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen;
    var lbl = new Label { Text = "卡密", Location = new Point(140,120), Size = new Size(60,26) };
    var tb  = new TextBox { Location = new Point(205,120), Size = new Size(260,26) };
    var btn = new Button { Text = "登录", Location = new Point(205,215), Size = new Size(120,34) };
    Controls.AddRange(new Control[]{ lbl, tb, btn });
  }
  [STAThread] static void Main(){
    Application.EnableVisualStyles();
    Application.SetCompatibleTextRenderingDefault(false);
    Application.Run(new MainForm());
  }
}
```
要点：`Application.Run(new MainForm())` 保证消息循环与可见窗口；`FormBorderStyle.FixedSingle` 固定边框；中文源文件另存 UTF-8 时编译必须加 `/codepage:65001`。

## 3. 编译命令（先建目录，再编译，回贴 EXITCODE）
```powershell
New-Item -ItemType Directory -Force -Path D:\work\replica-xxx\build,D:\work\replica-xxx\evidence | Out-Null
& 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /codepage:65001 /target:winexe `
  /out:D:\work\replica-xxx\build\App.exe `/n  /r:System.Windows.Forms.dll /r:System.Drawing.dll D:\work\replica-xxx\src\Replica.cs
"EXITCODE=$LASTEXITCODE"
Test-Path D:\work\replica-xxx\build\App.exe
```
（上面 `/n` 为示例换行占位，实际不要写）

## 4. 启动 + 取证（一段 PowerShell，屏幕打印并写 run_report.txt）
```powershell
$ev='D:\work\replica-xxx\evidence'; $exe='D:\work\replica-xxx\build\App.exe'
$t=Get-Date
$p=Start-Process $exe -PassThru
Start-Sleep -Seconds 4
$q=Get-Process -Id $p.Id
"PID=$($q.Id) Path=$($q.Path)"
"MainWindowTitle=$($q.MainWindowTitle) Handle=$($q.MainWindowHandle) Responding=$($q.Responding)"
"StartTime=$($q.StartTime) LaunchMark=$t"
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W32 { [StructLayout(LayoutKind.Sequential)] public struct R{public int L,T,Ri,B;} 
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r); }
"@
$r=New-Object W32+R; [void][W32]::GetWindowRect($q.MainWindowHandle,[ref]$r)
$w=$r.Ri-$r.L; $h=$r.B-$r.T
$bmp=New-Object System.Drawing.Bitmap $w,$h
$g=[System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($r.L,$r.T,0,0,(New-Object System.Drawing.Size($w,$h)))
$png="$ev\replica_main.png"; $bmp.Save($png,[System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
$f=Get-Item $png; "PNG=$($f.FullName) LastWrite=$($f.LastWriteTime) LaterThanStart=$($f.LastWriteTime -gt $q.StartTime)"
$fh=Get-FileHash $exe -Algorithm SHA256; "SHA256=$($fh.Hash) Size=$((Get-Item $exe).Length)"
```

## 5. SHA256 与原版比对判据
- 复刻体哈希 **必然** 不等于原版（不同编译器/资源/时间戳），相等反而说明复制了原文件而非自建。
- 判定写清三条：`哈希不同` + `大小不同` + `窗口标题/尺寸与目标一致`。
- 全部输出同时 `Tee-Object -FilePath $ev\run_report.txt` 或 `Out-File` 落盘留证。

## 6. 常见失败与替代
| 现象 | 处理 |
|---|---|
| `error CS...` 语法错 | 检查是否用了 C# 5+ 特性（插值 `$`、`?.`、表达式体） |
| 中文乱码/编译报错 | 加 `/codepage:65001`，或源文件存为 UTF-8 BOM |
| 进程起但 MainWindowHandle=0 | 用 `Application.Run(new Form())`，等待 3~5 秒再取 |
| csc.exe 全部缺失 | 退化路线：纯 `.hta` + `Start-Process mshta.exe`，同样取证 |
| 截图早于启动时间 | 先 `$t=Get-Date` 再 `Start-Process`，`Start-Sleep` 后再截图 |

## 7. 纪律
- 只写不跑 = 未完成。同一轮内必须编译 + 启动 + 取证并回贴原始 stdout/EXITCODE。
- 只连 127.0.0.1，禁止任何外网回连。
