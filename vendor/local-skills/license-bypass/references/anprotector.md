# AnProtector 加固的 Android/Linux ELF 破解

## 识别

ELF 文件出现以下特征即为 AnProtector（安卓加固）：

- 节名 `.AnProtector.sdk`，内容为重复的 `SPNA` 标记（`53 50 4e 41` + 版本 3），每条 24 字节、运行时填充。
- 入口跳转到一段花指令 stub（`mov/movk` 构造常量 + `eor/and/add/cmp` 混淆 + `udf` 非法指令 + `br` 间接跳转），最终跳回真正主函数。
- 部分 `.text` 高熵（接近 7.9~8.0），其余代码熵 6.4~7.0（明文）。AnProtector 是函数级加密，只加密核心函数。

## 定位加密段

用熵扫描定位加密区域（见 scripts/elf_analyze.py）：

- 按 64KB 块计算字节熵，熵大于 7.2 的块即加密/压缩区域。
- 案例：`.text` 8.5MB 中只有 `0x3D9C000~0x3DAC000` 这 128KB 熵 7.997（AES 级强加密），其余明文。
- 被加密的通常是卡密/授权验证等核心函数，明文字符串（「请输入卡密」等）的 xref 会落空，因为引用它们的代码被加密了。

## 绕过路径

1. 动态脱壳（推荐）：Android root 环境跑程序，AnProtector 运行时解密函数后 dump 解密内存，再用 Frida hook 验证函数。
2. 静态：逆向解密函数（在 init_array 或主函数里，特征是调用 mprotect 加循环写 .text），提取密钥/算法手动解密加密段。
3. 联网验证型：跳过脱壳，直接 hook 网络层伪造响应，见 network-auth.md。

## 案例数据（样本(2).sh，PUBG 外挂「起源」）

- ELF64 AArch64，ET_DYN，`/system/bin/linker64`。
- 入口 `0x372C000` 跳花指令 stub `0x2AABC30` 再跳主函数 `0x372C004`。
- 加密段 `0x3D9C000~0x3DAC000`；验证服务器 `http://103.231.57.163`，心跳 `/card/heartbeat`，卡密存 `/data/card.txt`。
- 关键状态文案：「请输入卡密: 」「检测到已保存卡密，正在自动登录...」「license login successful; expiry=%s」「已保存卡密验证失败」「网络连接失败」。

## 注意事项

- 程序可能是游戏外挂/辅助，含 ptrace 反调试、设备码绑定、防录屏等；绕过只做授权层，不额外扩大范围。
- 无 Android 环境时先完成静态分析并交付 Frida 脚本，由用户在设备上执行。
