# SafeNet Sentinel LDK Envelope 破解

## 识别

PE 文件出现以下特征即为 Sentinel LDK Envelope（加密狗/软锁，不是普通卡密）：

- 段名 `.adeds`（壳代码与 API 名所在段）。
- 明文字符串含 SE* API：`SECheckProtection`、`SEGetAppStatus`、`SECheckHardwareID`、`SEGetHardwareIDW`、`SECheckLicenseFileW`、`SESetNumExecUsed` 等。
- 弹窗文案含「该授权文件的机器码与本机不匹配」「运行该程序需要授权文件(xxx.key)」。
- 程序目录有授权文件（如 `wl.key`），系统无 `hasp_windows*.dll` 运行时（运行时静态打包在壳内）。

## 原理

1. 壳：Sentinel Envelope 加密业务代码段，运行时按需解密、执行后可能重加密；壳代码本身带混淆（垃圾字节+控制流混淆）。
2. 授权：SL（软锁）模式用授权文件（`.key`），文件经 RSA 签名 + 加密（运行时加载 `rsaenh.dll` 校验）。授权绑定机器码（lock code），含过期/次数/天数/时长等限制。
3. 错误分支：易语言/业务代码调 SE* API 得错误码，按错误码弹对应中文提示后退出。
4. 反调试：`int3`（如 `0x823696`）+ 单步异常（如 `0x84DDDC`）+ 调试端口检测。

## 破解要点

- 无法伪造授权文件：RSA 签名需 vendor 私钥，本地生成合法 `.key` 不可行。
- 正确路径：脱壳后 patch「验证失败→弹窗退出」分支为「直接继续」，或 hook SE* API 强制返回成功。
- 脱壳前置：必须装 ScyllaHide 绕过 int3/单步反调试，见 [debug-toolkit.md](debug-toolkit.md)。x64dbg 的 entry breakpoint 会挡住脚本，ScyllaHide 的 `RemoveEPBreak=1` 可移除。

## 已证实的关键数据（案例：GM文件编辑修改工具）

- OEP/壳入口 `0x8D077C`，ImageBase `0x400000`。
- SE* API 名明文位置：文件偏移 `0x42ACF0~0x42AF20`（`.adeds` 段）。
- 机器码 Base64 28 字节、弹窗模板含 `%s` 占位符，业务代码用 `call 0x7ff896` 等易语言运行时函数分发。
- 调用栈：主程序代码(加密) → krnln 易语言运行时(明文，约 0x2F00000+) → user32。

## 定位授权检查

1. x32dbg + ScyllaHide 启动，`bp MessageBoxW` 断下弹窗。
2. 沿 EBP 链回溯，跳过 krnln 帧，找主程序代码返回地址。
3. 在解密后的主程序代码里找「读取授权文件 + 比较机器码 + 条件跳转」。
4. patch 跳转为强制通过，保存补丁。
