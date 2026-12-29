---
name: re-unpacking
description: 脱壳（unpacking）学习包：从查壳、分层（压缩壳 / 加密反调试壳 / 虚拟化壳 / 混淆层）到选工具、动态找 OEP、dump、修复 IAT、验证可运行，并覆盖 .NET、Java、Android、Python、JS/Electron 常见打包格式与 SMC 自修改代码的解密 dump 流程。
---

# 脱壳：检测、分层、脱壳与验证（re-unpacking）

> 自包含学习包。原则：**先检测、再分类、再选工具**；不要对未识别的/仍在加密的文件直接上 IDA。脱壳后一定要验证。

## 1. 什么时候用

- 静态看节区名/熵可疑（`.aspack`、`.themida`、`.vmp0`、`.upx`、节区熵接近 8.0），导入表极小或没有。
- 样本「有空壳」：能运行但反编译全是 stub。
- 需要先脱壳才能做反调试、VM、字符串解密等后续分析。

## 2. 第一步：查壳并分层

```text
1) 查壳：DIE(diec) / Exeinfo PE / pefile 看节区熵、Exports、同目录 DLL
   - DIE 只报 (Heur)Generic/Protection 不代表没壳：商业壳常绕过命名
   - 至少用两个特征交叉确认：节名 + 字符串 + 导出 + 驱动文件
2) 分层：
   L1 压缩壳     UPX / ASPack / MPECompact / MPRESS / NsPack / FSG / Petite
   L2 加密+反调试  Themida / Enigma / ASProtect / Safengine / Obsidium / PELock
   L3 虚拟化     VMProtect / Themida-VM / Code Virtualizer / Safengine Shielden
   混淆层        OLLVM / .NET obfuscator / Java obfuscator
3) 查版本与方法：先搜「壳体+版本+脱壳/反调试」（看雪/52pojie/GitHub），别用直觉硬刚
4) 判定：L1 可直接脱；L2 用专用工具或动态脱壳；L3 不做整壳脱，优先 devirt 或边界 hook
```

## 3. 通用动态脱壳流程（一切"壳"都能套）

```
1. 过反调试（见 re-anti-debug）
2. 在壳入口停住（入口通常是壳 stub）
3. 找 OEP（原始入口点）：常见信号——
   · pushad/pushfd 后的 popad/popfd 再 jmp
   · 代码段从不可执行/只写到恢复可执行
   · 对 OEP 处下执行断点/内存访问断点，命中即到原程序
   · 用 find-oep / 脚本辅助判定「跳回原始代码段」的那条跳转
4. 在 OEP 处 dump 整个模块内存（Scylla / x64dbg dump / PE-sieve）
5. 修 IAT：Scylla 的 IAT autotrace / 手动重建导入表
6. 校验：PE 头、节表、入口、资源；用新文件跑一遍看能否启动
7. 记录：壳名+版本+用的工具+结果（成功/失败/限制）
```

> 校验判据：入口是原始入口、IAT 完整（被调 API 能解析到真实地址）、资源可读、程序能正常运行（或可复现其查询行为）。

## 4. L1 压缩壳（最简单）

```bash
# UPX
upx -d packed -o unpacked
strings binary | grep UPX

# 其他 L1 通用
# XVolkolak / XStaticUnpacker / retdec / SimpleUnpacker / XVolkolak
```

ASPack / PECompact / MPRESS / NsPack / FSG / Petite 这些常见壳有现成 unpacker；先试工具，不行回到第 3 节动态流程。

自定义壳没有现成工具时：找 OEP → 内存 dump → 修 PE/ELF 头 → 修 IAT。

## 5. L2 加密 / 反调试壳（专用工具或动态）

| 壳 | 可用工具/思路 |
|---|---|
| Themida / WinLicense 2.x–3.x | unlicense / Magicmida（动态脱壳 + IAT 修复） |
| Themida / WinLicense / Code Virtualizer 3.x–4 | unthemidator / magicmida-rs / Unlicense_rs |
| ASProtect | ASpirin（版本受限）；通用动态；需恢复被"偷走"的 OEP 字节 |
| Safengine Shielden / SProtect | UnSafengine64（版本受限）；x64dbg+ScyllaHide 硬断点 dump（不要改壳区字节，有 CRC） |
| Enigma Protector | 无专用 FOSS 工具 → 通用动态：find-oep → dump → Scylla IAT |
| Enigma Virtual Box | 不是加密壳：evbunpack / Enigma-Virtual-Box-Unpacker 解虚拟文件系统 |
| Obsidium / Armadillo / PELock / NoobyProtect | 通用动态或边界 hook |

L2 的核心套路仍是：**过反调试 → 到 OEP → dump → 修 IAT → 验证**。失败时换思路：换工具版本、换断点方式（硬件断点代替软件断点）、关掉样本的自校验。

## 6. L3 虚拟化（不要整壳脱）

- 优先用 devirt 工具：
  - VMProtect：VMPStatic（静态 unpack）、NoVmp、Triton 符号执行、MogVMP、titan、vmp2/vmp3
  - Themida / Code Virtualizer：themida-devirt、unlicense
- 不行就**只 hook 被虚拟化函数的输入/输出边界**（在函数入口/出口观察参数与返回值），不去还原 VM 内部。
- 区分 packing 模式和 virtualization 模式：packing 可以脱；virtualization 不行。

## 7. 按语言/平台的打包（速查）

| 平台/语言 | 保护 | 工具 |
|---|---|---|
| .NET | ConfuserEx / KoiVM | de4dot / de4dotEx / UnConfuserEx；KoiVM 用 OldRod |
| .NET | .NET Reactor | NETReactorSlayer |
| .NET | Eazfuscator | EazFixer |
| .NET | Agile.NET / SmartAssembly / Babel / Dotfuscator | Agile.NET-Deobfuscator / de4dot；调试 dnSpyEx、ILSpy |
| Java | Zelix KlassMaster / Allatori / Stringer | zkm-deobfuscator / java-deobfuscator / destringer；ProGuard 用 retrace |
| Android | 360/梆梆/乐固/爱加密/易盾/娜迦/顶象… | frida-dexdump / BlackDex / FART / DEXFORGE；反编译 jadx / apktool |
| Python | PyInstaller | pyinstxtractor-ng / pyinstxtractor；反编译 pycdc/uncompyle6 |
| Python | PyArmor 8/9 / Nuitka | Pyarmor-Tooling / Pyarmor-Static-Unpack-1shot；nuitka-static-unpacker |
| JS / Electron | javascript-obfuscator / JScrambler / webpack bundle / ASAR | npm deobfuscator / jscrambler-deobfuscator / wakaru / asarx / @electron/asar |
| macOS / iOS | Arxan / OLLVM / SwiftShield | arxan-disabler / deaxan / IDA_Ollvm-unflattener / swiftshield mapping |

## 8. SMC 自修改代码（"运行时才解密"）

最典型的是 XOR 循环把加密块写回 `.text`：

```asm
lea esi, [encrypted_code]
mov ecx, code_length
mov al,  xor_key
decrypt_loop:
    xor byte [esi], al
    inc esi
    loop decrypt_loop
    jmp encrypted_code
```

处理步骤：
1. 找到解密例程（在 `.text` 上做 XOR/ADD/SUB 的循环）。
2. 在循环结束之后下断点，dump 已解密的内存。
3. 把 dump 的代码重新丢进 IDA/Ghidra 分析。
4. 多层就重复上述步骤。

也可以用 Unicorn 模拟解密循环：

```python
from unicorn import *
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0x400000, 0x10000)
mu.mem_write(0x400000, binary_code)
mu.emu_start(decrypt_entry, decrypt_end)
decrypted = mu.mem_read(code_start, code_length)
```

## 9. 常见坑

- DIE 的启发式提示不等于识别到了壳，必须交叉确认。
- 脱壳后不验证是最大坑：入口对、IAT 全、能跑，三者缺一不可。
- 工具版本和目标壳版本不匹配（先做 5 分钟 smoke test）。
- 加密壳带反调试/自校验：先过反调试，或者改校验逻辑要小心 CRC。
- VM 壳（L3）别想着"整壳脱"；走 devirt 或函数边界 hook。
- 保留原始样本与哈希，所有 patch/dump 都在副本上做。

## 10. 与其他专题的关系

- 脱壳前先看 `re-anti-debug`（L2/L3 壳几乎都带反调试）。
- VM 壳内部见 `re-vm-bytecode`。
- 字符串加密见 `re-string-encrypt`。
- 符号执行可用来跳过解密循环或找 OEP：`re-symbolic-exec`。

## 11. 自检清单

- [ ] 壳的身份已用 ≥2 个特征交叉确认
- [ ] 分层明确（L1/L2/L3/混淆）
- [ ] 在副本上操作，原样本与哈希已保存
- [ ] 找到 OEP 且 dump 正确
- [ ] IAT 修复完成，导入解析正常
- [ ] 脱壳后的文件能运行/可复现
- [ ] 记录了壳+版本+工具+结果

## 12. 原始资料出处

- `原始资料/unpacking/fusion-packer-reversing_SKILL.md`（本机 fusion 技能，脱壳总路由与工具矩阵）
- `原始资料/string/code-obfuscation-deobfuscation/SKILL.md`（自修改代码 SMC、VM 壳、字符串加密章节）
- `原始资料/anti-debug/anti-analysis.md`（反分析/反调试，脱壳前置）
