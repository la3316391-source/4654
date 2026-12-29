# 鲸鱼娘 1.0.17 macOS 构建与验收

## 构建

在 macOS 13 或更新版本执行：

```bash
npm ci
chmod +x scripts/build-mac-voice.sh
scripts/build-mac-voice.sh universal
node release-mac.cjs --arch=universal
```

`--arch=arm64` 和 `--arch=x64` 会分别生成单架构语音辅助程序与 dmg/zip；`universal` 会通过 `lipo` 生成 universal voice-helper-mac，并让 electron-builder 输出 arm64 与 x64 产物。产物位于 `dist-mac/`，SHA256 与安全审计位于 `release-mac/`。

首次打开未签名应用时，若 Finder 阻止启动，可在应用所在目录执行：

```bash
xattr -cr "鲸鱼娘.app"
```

系统会分别请求麦克风、语音识别和屏幕录制权限；拒绝后对应功能返回中文错误，不会导致主窗口崩溃。

## Windows / macOS 1:1 对照

| 功能 | Windows | macOS |
|---|---|---|
| 用户数据 | `PORTABLE_HOME/data` | Electron `app.getPath('userData')`，日志在 `logs/` |
| deviceId | hostname + COMPUTERNAME + USERNAME + userData | hostname + USER/USERNAME + userData |
| 实时语音 | `voice-helper.ps1` + PowerShell | `voice-helper-mac` + Speech.framework/AVAudioEngine |
| 截图 | PowerShell/System.Drawing | `/usr/sbin/screencapture -x` |
| 取消进程树 | PowerShell CIM | `ps -axo pid=,ppid=` + SIGTERM/SIGKILL |
| bash 工具 | PowerShell 命令执行器 | `/bin/bash -lc`，补充 Homebrew PATH |
| 窗口生命周期 | 现有 Windows 行为 | activate 重建窗口、Cmd/Ctrl+N 新窗口、Cmd+Q 与编辑快捷键 |

## 真机验收清单

- [ ] arm64、x64、universal 的 voice-helper-mac 可执行且 `file`/`lipo -info` 架构正确。
- [ ] dmg 与 zip 均可打开，首次授权弹窗文案正确。
- [ ] 语音 start/pause/resume/stop 产生 ready/partial/final/paused/resumed/error/exit JSON 行事件。
- [ ] 截图工具在已授权和未授权屏幕录制两种状态下分别成功与返回中文错误。
- [ ] 新窗口、Dock activate、Cmd+Q/C/V/A/X/Z、最小尺寸、托盘与关闭确认均符合 Windows 现有体验。
- [ ] 实际对话、工具调用、skills-hub 与 pack 路径在大小写敏感文件系统上通过。
- [ ] 签名、公证、Gatekeeper 放行流程在 CI 或开发者证书环境完成。
- [ ] Windows 专用 `.exe` 逆向工具在 macOS 上不随包提供；使用对应的 macOS 原生或跨平台工具替代。
