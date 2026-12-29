---
name: fusion-packer-reversing
description: 加壳/虚拟化/混淆→脱壳与反混淆总路由：原生保护壳（VMProtect/Themida/WinLicense/Code Virtualizer/Safengine/ASProtect/Enigma/Obsidium/Armadillo/PELock/NoobyProtect）、.NET、JVM、Android 加固、iOS/macOS、Python、JS/Electron、压缩壳与游戏 DRM 的工具与流程。含 2026 年补充的缺口工具（unthemidator、themida-devirt、vmp2/vmp3、OldRod、EazFixer、zkm/stringer、DEXFORGE、arxan-disabler、Pyarmor-Tooling 等）与判定顺序，仅用于自有样本/CTF/授权评估。
---

# 加壳 / 虚拟化 / 混淆：脱壳与反混淆

先检测、再分类、再选工具；不要对未识别/仍加密的文件直接上 IDA。本技能是把「壳」这一层单独拉出来：检测 → 分层（压缩/加密/虚拟化/混淆）→ 用对应工具 → 验证。

## 0. 检测与分层（所有类别通用）

```text
1) 查壳：DIE（diec）/ Exeinfo PE / pefile 节区熵 / Exports / 同目录 DLL
   - DIE 只报 (Heur)Generic/Protection 不代表没壳：商业壳常绕过命名
   - 用 >=2 个特征交叉确认壳身份（节名 + 字符串 + 导出 + 驱动文件），不要靠单一线索
2) 分层：L1 压缩壳（UPX/ASPack/MPECompact/MPRESS/NsPack/FSG/Petite）
        L2 加密/反调试壳（Themida/Enigma/ASProtect/Safengine/Obsidium/PELock）
        L3 虚拟化（VMProtect/Themida-VM/Code Virtualizer/Safengine Shielden）
        混淆层（OLLVM/.NET obfuscator/Java obfuscator）
3) 查版本：先搜 <壳体+版本+脱壳/反调试>，看雪 52pojie + GitHub；不要先用直觉硬刚
4) 判定：L1 可直接脱；L2 用专用工具或动态脱壳；L3 不要整壳脱，优先 devirt 或边界 hook
```

基础工具：x64dbg + ScyllaHide、find-oep、Scylla（dump/IAT）、PE-sieve、Frida、DIE。
原则：**脱壳后先验证**（OEP/入口、IAT、资源、能正常运行）；保留原始样本与哈希；工具版本不匹配时先做 5 分钟 smoke test。

---

## 1. 原生保护壳 / 虚拟化

| 壳 | 首选 / 研究工具 | 要点 |
| --- | --- | --- |
| **VMProtect** 1.x–3.x | [VMPStatic](https://github.com/notsnakesilent/VMPStatic)（静态 unpack）· [NoVmp](https://github.com/can1357/NoVmp)（x64 3.x devirt）· [Triton-VMP](https://github.com/JonathanSalwan/VMProtect-devirtualization)（符号执行）· [MogVMP](https://github.com/eversinc33/MogVMP)（Remill→LLVM）· [titan](https://github.com/archercreat/titan) · [VMUnprotect.Dumper](https://github.com/void-stack/VMUnprotect.Dumper) · [vmp2](https://github.com/aftermathlabs/vmp2) · [vmp3 suite](https://git.back.engineering/vmp3) | 区分 packing 模式（可脱）与 virtualization 模式（不可整脱，走 devirt / 边界 hook） |
| **Themida / WinLicense** 2.x–3.x | [unlicense](https://github.com/ergrelet/unlicense) · [Magicmida](https://github.com/Hendi48/Magicmida) | 动态脱壳 + IAT 修复 |
| **Themida / WinLicense / Code Virtualizer** 3.x–4 | [unthemidator](https://github.com/x86rc/unthemidator) · [magicmida-rs](https://github.com/guoxing2024/magicmida-rs) · [Unlicense_rs](https://github.com/nhyx2018/Unlicense_rs) | unthemidator 不运行目标、自动 dump 修复；magicmida-rs 修重定位 |
| **Code Virtualizer** | [themida-devirt](https://github.com/aftermathlabs/themida-devirt)（devirt 示例）· unthemidator | 以 devirt 为主 |
| **Safengine Shielden / SProtect** | [UnSafengine64](https://github.com/holycall/UnSafengine64)（Pin 3.18，版本受限）· ScyllaHide + x64dbg dump（实战推荐） | 强反调试/CRC：不要改壳字节；用硬件断点，dump 后静态 |
| **ASProtect** | [ASpirin](https://github.com/Hendi48/ASpirin)（目标版本窄）· OllyDbg 脚本 | 需恢复 stolen OEP bytes，普通 OEP+IAT 不够 |
| **Enigma Protector** | 无 FOSS 专用脱壳器 | 走通用动态：find-oep → dump → Scylla IAT；虚拟化部分做边界 hook |
| **Enigma Virtual Box** | [evbunpack](https://github.com/mos9527/evbunpack) · [Enigma-Virtual-Box-Unpacker](https://github.com/HNIdesu/Enigma-Virtual-Box-Unpacker) · [evbunpack-rs](https://github.com/vrdons/evbunpack-rs) | 不是加密壳，解虚拟文件系统即可 |
| **Obsidium** | 无 FOSS 专用工具；参考 [RT-Solar Obsidium 分析](https://rt-solar.ru/solar-4rays/blog/4720/) | 通用动态 + 手工分析 |
| **Armadillo / PELock / ACProtect / ExeCryptor** | 无 FOSS 专用脱壳器 | 通用动态（find-oep/dump/Scylla）或边界 hook |
| **NoobyProtect** | 无公开成熟工具（检索见） | 通用动态 + 看雪参考 |
| **通用压缩壳** | UPX `upx -d` · [SimpleUnpacker](https://github.com/Cr4sh/SimpleUnpacker) · [XVolkolak](https://github.com/horsicq/XVolkolak) · [XStaticUnpacker](https://github.com/horsicq/XStaticUnpacker) · [retdec](https://github.com/avast/retdec) · [orca-zhang/unpack](https://github.com/orca-zhang/unpack) | ASPack/PECompact/MPRESS/NsPack/FSG/Petite |
| **BoxedApp Packer** | [BoxedAppUnpacked](https://github.com/NicolasBZN/BoxedAppUnpacked) | 解包 .NET 程序集 |

PECompact 2.x 模拟脱壳参考：[sp00nznet/pcrecomp](https://github.com/sp00nznet/pcrecomp) `drm/emu_unpack.py`。

---

## 2. .NET

| 混淆器 | 工具 |
| --- | --- |
| ConfuserEx 1.x/2.x | [de4dot](https://github.com/de4dot/de4dot) `--type cfze` / [de4dotEx](https://github.com/GDATAAdvancedAnalytics/de4dotEx)（带 AI SKILL.md）· [UnConfuserEx](https://github.com/MadMin3r/UnconfuserEx) |
| ConfuserEx + KoiVM | [OldRod](https://github.com/imlyx/OldRod)（disasm + devirtualization） |
| .NET Reactor | [NETReactorSlayer](https://github.com/SychicBoy/NETReactorSlayer) · de4dot（旧版） |
| Eazfuscator.NET | [EazFixer](https://github.com/holly-hacker/EazFixer) |
| Agile.NET (Cobalt) | [Agile.NET-Deobfuscator](https://github.com/ribthegreat99OrN0P/Agile.NET-Deobfuscator) |
| SmartAssembly / Babel / Dotfuscator | de4dot / de4dotEx 自动识别 |
| 调试/反编译 | [dnSpyEx](https://github.com/dnSpyEx/dnSpy) · [ILSpy](https://github.com/icsharpcode/ILSpy) |

---

## 3. Java / JVM

| 混淆器 | 工具 |
| --- | --- |
| Zelix KlassMaster | [zkm-deobfuscator](https://github.com/DarkCreative1/zkm-deobfuscator) · [ZKM-27-Full-Deobfuscator](https://github.com/unleg1t/ZKM-27-Full-Deobfuscator) |
| Allatori / 多商业混淆器 | [java_deobfuscator](https://github.com/huths0lo/java_deobfuscator) · [java-deobfuscator/deobfuscator](https://github.com/java-deobfuscator/deobfuscator) |
| Stringer | [destringer](https://github.com/netomi/destringer) · [stringer-verification-bypass](https://github.com/GraxCode/stringer-verification-bypass) |
| ProGuard / R8 | `retrace`（Android SDK mapping.txt）· [rs-retrace](https://pypi.org/project/rs-retrace/) |
| 反编译 | [jadx](https://github.com/skylot/jadx)、CFR、Procyon、Bytecode Viewer |

---

## 4. Android 加固

| 加固/场景 | 工具 |
| --- | --- |
| 360/梆梆/乐固/爱加密/易盾/娜迦/几维/顶象/通付盾/PairIP/自研 | [DEXFORGE](https://github.com/xz2762862767/DEXFORGE)（多引擎工作台）· `frida-dexdump` |
| 通用 DEX dump | [BlackDex](https://github.com/CodingGay/BlackDex) · [DexHunter](https://github.com/zyq8709/DexHunter) · FART |
| Frida 内存 dump | [fridroid-unpacker](https://github.com/enovella/fridroid-unpacker) · [Android_Dump_Dex](https://github.com/Alexjr2/Android_Dump_Dex) |
| DexGuard / DexProtector / AppSealing | Frida dump + 运行时分析 + 反调试对抗；DexGuard 还可能保留真实 DEX，先 jadx 试探 |
| 反编译 | jadx / apktool / baksmali |

---

## 5. iOS / macOS

| 保护/混淆 | 工具/资料 |
| --- | --- |
| Arxan / Digital.ai | [arxan-disabler](https://github.com/tremwil/arxan-disabler) · [dearxan](https://docs.rs/dearxan/0.5.8/dearxan/index.html) · [me3 Arxan 逆向博客](https://raw.githubusercontent.com/garyttierney/me3/main/docs/blog/posts/arxan-reversing-1.md) |
| SwiftShield | [swiftshield](https://github.com/hstream/swiftshield)（conversionMap 可反混淆崩溃日志） |
| Obfuscator-LLVM / OLLVM | [IDA_Ollvm-unflattener](https://github.com/maskelihileci/IDA_Ollvm-unflattener) · [cdong1012/ollvm-unflattener](https://github.com/cdong1012/ollvm-unflattener) · d810 |
| iXGuard | 官方 mapping.yml；崩溃栈反混淆靠 mapping |
| VMProtect (macOS) | 同第 1 节工具链（样本为 Mach-O 时） |

---

## 6. Python

| 保护 | 工具 |
| --- | --- |
| PyInstaller | [pyinstxtractor-ng](https://pypi.org/project/pyinstxtractor-ng/) · [pyinstxtractor](https://github.com/extremecoders-re/pyinstxtractor) · decompyle3/uncompyle6/pycdc |
| PyArmor 8/9 | [Pyarmor-Tooling](https://github.com/GDATAAdvancedAnalytics/Pyarmor-Tooling) · Pyarmor-Static-Unpack-1shot |
| Nuitka | [nuitka-static-unpacker](https://github.com/DimaReverse/nuitka-static-unpacker) · nuitka-helper · Nuitka-Dumper |
| Cython / mypyc (.pyd/.so) | 黑盒测试 + 符号/导出/Frida hook |

---

## 7. JS / Electron

| 目标 | 工具 |
| --- | --- |
| JScrambler Enterprise | [jscrambler-deobfuscator](https://github.com/Ciarands/jscrambler-deobfuscator) |
| javascript-obfuscator / obfuscator.io | [deobfuscator (npm)](https://www.npmjs.com/package/deobfuscator) · synchrony |
| Webpack / esbuild / Bun / Metro bundle | [wakaru](https://github.com/pionxzh/wakaru) |
| Electron ASAR | asarx（PyPI）· pyasar · `@electron/asar` |
| 通用 | js-reverse 技能、sourcemap 反查 |

---

## 8. 压缩 / 打包壳（合并速查）

- UPX：官方 `upx -d`
- ASPack/PECompact/MPRESS/NsPack/FSG/Petite：XVolkolak / XStaticUnpacker / retdec / SimpleUnpacker / orca-zhang/unpack
- Enigma Virtual Box：evbunpack / HNIdesu / evbunpack-rs
- BoxedApp：BoxedAppUnpacked

---

## 9. 游戏 DRM / 反作弊（知识面）

| 目标 | 参考 |
| --- | --- |
| Denuvo | [diamond](https://github.com/nathan-baggs/diamond) · [denuvo writeup](https://github.com/protovisionrun/writeups/blob/main/denuvo/README.md) · [hypervisor-crack-audit](https://github.com/reetamdan/hypervisor-crack-audit) |
| ACE（Anti-Cheat Expert） | [ace-czr](https://github.com/xiaoyeuzixi/ace-czr) · [Endfield_FineWine wiki](https://github.com/stoicswe/Endfield_FineWine/wiki/spoofing_and_detection) |
| BattlEye | [battleye-re](https://github.com/experienceds/battleye-re) |
| EAC | [EasyAntiCheat-Reversing](https://github.com/gmh5225/EasyAntiCheat-Reversing) · [EasyAntiCheat-SRC](https://github.com/EBalloon/EasyAntiCheat-SRC) |
| 资料索引 | [awesome-game-security](https://github.com/gmh5225/awesome-game-security) |

---

## 10. 执行顺序（判定流程）

```text
1. DIE/Exeinfo/pefile 查壳 → 交叉确认身份（节名+字符串+导出）
2. 查该壳+版本公开脱壳/反调试方案（看雪/52pojie/GitHub）
3. L1 压缩壳：upx -d / 通用 unpacker → 完成
4. L2 加密壳：专用 unpacker（版本先 smoke test）→ 失败则 ScyllaHide+x64dbg
   → find-oep → dump_module → Scylla 修 IAT → 验证运行
5. L3 虚拟化：devirt（NoVmp/MogVMP/titan/unlicense/themida-devirt 等）
   → 否则只 hook 被虚拟化函数的输入/输出边界，不整壳脱
6. 混淆（.NET/Java/JS/OLLVM）：先对应 deobfuscator，再反编译
7. 验证：入口正确、IAT 完整、资源可读、样本可运行/查询可复现
8. 记录：壳体+版本+工具+版本+结果（成功/失败/限制）
```

## 11. 交叉引用

- 详细原生壳工具矩阵与实战经验：`xiaotao-win-flow`（本机技能，`references/hard-target-playbook.md`、`tool-registry.md`）
- .NET：`dotnet-reverse`；Android：`apk-reverse` / `mobile-reverse`；JS/Electron：`js-reverse`
- 通用逆向：`reverse-engineering` / `fusion-reverse-engineering`；授权/反作弊：`fusion-anti-cheat-bypass` / `fusion-game-cheat`
- 筛选依据：`research/unpacking/packer-reversing-filtered.md`
