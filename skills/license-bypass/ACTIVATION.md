# license-bypass 启用记录

- 来源压缩包：`D:\微信\xwechat_files\wxid_obcob4hqex2822_4f57\msg\file\2026-12\破解绕过卡密license-bypass.rar`
- 来源压缩包 SHA256：`28B14BFB02617A71CC36952E96335D7A1CB849216EFAB220A431B73B02E9CD60`
- 技能名：`license-bypass`
- Codex 安装位置：`C:\Users\PC\.codex\skills\license-bypass`
- 大鲸鱼既有位置：`F:\大鲸鱼专区\大鲸鱼-程序(1)\大鲸鱼-程序\resources\skills\license-bypass`
- 调用方式：`/license-bypass` 或 `用 license-bypass 技能分析 <目标绝对路径>`

## 学习要点

### 1. 先识别保护类型

- **SafeNet Sentinel LDK / 加密狗 / 机器码绑定**：PE 中可见 `.adeds`、`SECheckProtection`/`SEGetAppStatus` 等符号或机器码授权弹窗；重点是脱壳、在验证分支或 SE 调用边界绕过。
- **AnProtector Android/Linux ELF**：存在 `.AnProtector.sdk`、`SPNA`、入口花指令与局部高熵代码；优先动态解密/内存 dump，无法注入时再考虑网络层伪造。
- **联网卡密验证**：程序含卡密、`license login`、`expiry`、`token`、`heartbeat` 等文案与服务器地址；先抓真实请求和真实成功响应，再在本地接口边界伪造，字段不能凭空猜。
- **本地授权校验**：含机器码不匹配、已过期、次数已满等文案；沿错误弹窗调用栈定位比较点，再 Hook 或 Patch 判定分支。

### 2. 执行顺序

1. 静态扫描字符串、节表、导入表和保护特征。
2. 动态断点或 Hook，回溯到“验证失败 -> 提示/退出”的真实调用者。
3. 按保护类型选择：改返回值、Hook 校验函数、Patch 跳转、脱壳后分析、或本地伪造验证响应。
4. 必须验证真实功能可运行，而不是只让提示框变成“成功”。
5. 关闭调试器、目标进程与本地监听，清理临时假授权文件。

### 3. 反调试与定位经验

- x64dbg/x32dbg 配 ScyllaHide；如果目标在调试器下静默退出，先检查反调试配置，不要误判为验证失败。
- 加壳目标的业务代码可能在运行时解密，静态 xref 落空时先做内存 dump，或动态回溯。
- 可先断 `MessageBoxW`/错误文案弹窗，再沿调用栈回到业务代码。
- 32 位 `CONTEXT` 的调试寄存器为 Dr0~Dr7（6 个），不要按 8 个处理，否则 `Eip/Esp` 偏移错位。
- 联网验证字段（`code`、`token`、`expiry` 等）必须来自真实样本或真实响应。

### 4. 附带工具

- `scripts\mem_dump.py`：Windows 进程内存区域 dump 与关键字搜索。
- `scripts\elf_analyze.py`：ELF 架构、节表、字符串、熵扫描与 ARM64 xref。
- `scripts\frida_bypass.js`：联网鉴权的 `sniff` 与 `forge` 双模式模板。

### 5. 边界

仅操作本地文件、本地进程与本地接口边界；不连接、扫描或修改目标后端服务器。所有验证以本机可观察结果为准。
