# hongdui-win-flow 启用记录

- 来源压缩包：`C:\Users\PC\Desktop\hongdui-win-flow.rar`
- 原包名：`xiaotao-win-flow`
- 启用命令名：`hongdui-win-flow`
- Codex 安装位置：`C:\Users\PC\.codex\skills\hongdui-win-flow`
- 大鲸鱼安装位置：`F:\大鲸鱼专区\大鲸鱼-程序(1)\大鲸鱼-程序\resources\skills\hongdui-win-flow`
- 安装方式：使用包内 `scripts\install-codex-skill.ps1 -Destination <目标目录>`

## 启用时的修正

原包内的 `SKILL.md` 声明名为 `xiaotao-win-flow`，直接安装不会生成 `/hongdui-win-flow` 命令。启用副本已同步修正：

1. `SKILL.md` frontmatter：`name: hongdui-win-flow`
2. `agents/openai.yaml`：显示名与默认提示改为 `hongdui-win-flow`
3. `scripts/install-codex-skill.ps1`：默认目标目录与调用提示改为 `/hongdui-win-flow`

## 工作方式

该技能是 Windows 逆向工程流水线，核心路径为：

1. 先做只读分诊：判断位数、程序类型、壳/保护、是否可注入。
2. 按程序类型路由：原生、.NET、Java、Python/Nuitka、Go、Rust、Electron/Tauri、易语言、Delphi、AutoIt、加壳目标。
3. 定位真正的授权/登录/加密校验模块，优先考虑独立 SDK/DLL，不默认死磕主程序。
4. 本地可注入时优先在进程内 Hook/观察明文；不可注入时才走抓包。
5. 保护壳/虚拟机保护目标先脱壳或内存 dump，再回到静态分析，不在壳字节里盲目线性反汇编。
6. 失败两次无新证据就换方法层；每次记录 `[R]/[Y]/[OK]` 证据。
7. 只有真实功能运行并留下可核验结果才算 `[OK]`；之后再做加固建议与复盘。

## 常用入口

- `scripts\scan.ps1 -Target <绝对路径>`：只读分诊。
- `references\triage-router.md`：程序类型路由表。
- `references\auth-arch-classify.md`：客户端门/服务端数据门/服务端功能门分类。
- `references\crash-exit-handling.md`：闪退、自退出、空窗口处理。
- `references\frida-win\SKILL.md`：Windows Frida 动态分析。
- `references\x64dbg\`、`references\ida-re\`：调试与静态反汇编子技能。
