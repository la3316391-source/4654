# 来源、六步法则与文献位置

## 1. 本 skill 的四个来源

| # | 标题 | 看雪 | 作者 | 贡献 |
|---|---|---|---|---|
| ① | 用 P-code 做 VMP 还原：一份实战向的 IR 入门 | [292911](https://bbs.kanxue.com/thread-292911.htm) | 一只鸭子 | IR 底座、varnode 三元组、折叠、影子轨道、**锚点必须在 varnode 层找** |
| ② | 基于 Trace 的 VMP 还原实践文档 | [293002](https://bbs.kanxue.com/thread-293002.htm) | 人生导师 / 一只鸭子 | dispatch 固定模式、解释器式切块、四类 handler、BL 折叠自调用、输出分层 |
| ③ | 如何给 LLM 解混淆提一提效率和准确度（理论向） | [292120](https://bbs.kanxue.com/thread-292120.htm) | Catmeow | 五层无损编码 + roundtrip、LLM 提议 / Z3 判定、CEGIS、教练模块、能力边界 |
| ④ | 代码虚拟化面对 AI 时代的冲击即将彻底被击溃 | [292370](https://bbs.kanxue.com/thread-292370.htm) | KimoHex | 工程化流水线、full/hybrid/O3、IAT 静动对照、假 cmp/jcc 等踩坑实录 |

四篇的定位互补：①给 IR 与追值方法，②给动态切块与 handler 分类，③给"喂得起 LLM + 判得准"的机制，④给工程化落地与自我欺骗的防范。

## 2. 传统六步法则（Unpacking Virtualization Obfuscators, WOOT 2009）

1. 逆向 VM 解释器（找 dispatcher / handler）
2. 找虚拟化代码的控制流入口
3. 写一个字节码反汇编器
4. 反汇编出 VM 字节码（得到 IR）
5. 做编译器式优化（去掉 VM 的样板开销）
6. 重新生成可执行代码

**它仍然是坚实的后盾**，但单靠它是一场和厂家的时间竞赛：版本一换,handler 全变，重来一遍。本 skill 的路子是"古法 + trace 降维"：把执行拍平成文本，再用 IR 把语义钉死，用求解器判对错。

## 3. 各模块的理论位置与代表工作

| 本工作流模块 | 理论位置 | 代表工作 |
|---|---|---|
| dispatch 定位 / VM 结构分析 | 虚拟化混淆逆向（十余年积累） | Coogan (CCS'11) [3]、Kinder (WCRE'12) [4]、Yadegari (S&P'15 / CCS'15) [5][6]、VMHunt (CCS'18) [7]、Salwan (DIMVA'18) [8]、SoK 综述 (ARES'21) [9] |
| handler 语义识别与折叠 | 语义级反混淆 | Coogan [3]、Yadegari [5] |
| MBA / 混淆表达式化简 | 程序合成 + 项重写 | Syntia (USENIX Sec'17) [15]、QSynth (BAR'20) [16]、MBA-Blast (USENIX Sec'21) [17]、MBA-Solver (PLDI'21) [18]、Eyrolles 系列 [13][14] |
| claim → Z3 等价判定 | 超优化 / 翻译验证 | STOKE (ASPLOS'13) [19]、Souper [20]、Z3 (TACAS'08) [12] |
| 反例驱动 repair 循环 | CEGIS（反例引导归纳合成） | Syntia [15] 同款范式，提议器换成 LLM |
| 符号执行真值通道 | 符号执行（经典） | KLEE (OSDI'08) [10]、Baldoni 综述 (CSUR'18) [11]、Triton [8] |
| 教材 / 模式卡片（instructor） | 检索增强 + 神经反混淆的经验与教训 | NeuReduce (EMNLP'20) [23]、DOBF (NeurIPS'21) [24]、LLM 反混淆实测 (DIMVA'25) [25] |
| 诚实边界声明 | 抗符号执行的混淆（对手也在进步） | Banescu (ACSAC'16) [21]、Loki (USENIX Sec'22) [22] |

### 与已有轮子的差别

- **Yadegari / VMHunt / Salwan 那条路** [5][7][8]：全自动符号执行去虚拟化，严谨但重 —— 路径爆炸、对强混淆样本收敛慢，且输出是"代码"而不是"给 LLM 的上下文"。本工作流的符号执行只做到 **block 级**，重活交给契约拼接，目的就是给 LLM 喂得起。
- **Syntia / MBA-Blast 那条路** [15][17]：表达式级化简极强，但不管 VM 结构、不管上下文工程。本工作流把它们的技术收编为"压缩层的提议通道"，产出统一过 Z3。
- **纯 LLM 反混淆** [25]：实测表明微调后的小模型在源码级混淆（Tigress）上确实能取得不错的化简效果 —— 但它做的是 C 源码级，不管二进制、不管 VM 结构，且产出没有求解器背书，对了错了没人判。本工作流补的正是"机器生成的真值 IR"和"求解器判定"这两根柱子。
- **VTIL** [26]：开源界的 VMP 去虚拟化实现，IR 设计参考价值高。
- **VmpHelper / DisassembleVmp 这条线** [27][28]：与本文同一套骨架（Sleigh PCode + 模拟执行 + 段内 def-use 链），
  handler 判别力更强（7 类操作码级分类 + `storeCount`/`loadCount` 计数门卫，且逐段探测 vmCode 寄存器 offset），
  出口走 LLVM O2 化简易读；但**停在「化简后给人看」，没有求解器裁决**，平台也锁在 Windows + IDA / x64dbg。
  本工作流补的正是判定那一环（claim → Z3 → 反例回灌），并把整条链挪到 Linux 原生 CLI、跨 arm64/x86-64。
  逐项对照与可借鉴清单见 `related-tools.md`。

## 4. 参考文献

[1] Collberg C, Thomborson C, Low D. *A Taxonomy of Obfuscating Transformations*. 1997.
[2] Collberg C, Nagra J. *Surreptitious Software: Obfuscation, Watermarking, and Tamperproofing for Software Protection*. Addison-Wesley, 2009.
[3] Coogan K, Lu G, Debray S. *Deobfuscation of Virtualization-Obfuscated Software: A Semantics-Based Approach*. ACM CCS, 2011.
[4] Kinder J. *Towards Static Analysis of Virtualization-Obfuscated Binaries*. WCRE, 2012.
[5] Yadegari B, Johannesmeyer B, Whitely B, Debray S. *A Generic Approach to Automatic Deobfuscation of Executable Code*. IEEE S&P, 2015.
[6] Yadegari B, Debray S. *Symbolic Execution of Obfuscated Code*. ACM CCS, 2015.
[7] Xu D, Ming J, Fu Y, Wu D. *VMHunt: A Verifiable Approach to Partially-Virtualized Binary Code Simplification*. ACM CCS, 2018.
[8] Salwan J, Bardin S, Potet M-L. *Symbolic Deobfuscation: From Virtualized Code Back to the Original*. DIMVA, 2018.（配套工具 Triton，SSTIC 2015）
[9] Kochberger P, Schrittwieser S, Schweighofer S, Kieseberg P, Weippl E. *SoK: Automatic Deobfuscation of Virtualization-Protected Applications*. ARES, 2021.
[10] Cadar C, Dunbar D, Engler D. *KLEE: Unassisted and Automatic Generation of High-Coverage Tests for Complex Systems Programs*. OSDI, 2008.
[11] Baldoni R, Coppa E, D'Elia D C, Demetrescu C, Finocchi I. *A Survey of Symbolic Execution Techniques*. ACM Computing Surveys, 2018.
[12] de Moura L, Bjørner N. *Z3: An Efficient SMT Solver*. TACAS, 2008.
[13] Eyrolles N, Goubin L, Videau M. *Defeating MBA-Based Obfuscation*. ACM SPRO, 2016.
[14] Eyrolles N. *Obfuscation with Mixed Boolean-Arithmetic Expressions*. PhD Thesis, Université Paris-Saclay, 2017.
[15] Blazytko T, Contag M, Aschermann C, Holz T. *Syntia: Synthesizing the Semantics of Obfuscated Code*. USENIX Security, 2017.
[16] David R, Coniglio L, Ceccato M. *QSynth: A Program Synthesis Based Approach for Binary Code Deobfuscation*. BAR Workshop (NDSS), 2020.
[17] Liu B, Shen J, Ming J, Zheng Q, Li J, Xu D. *MBA-Blast: Unveiling and Simplifying Mixed Boolean-Arithmetic Obfuscation*. USENIX Security, 2021.
[18] Xu D, Liu B, Feng W, Ming J, Zheng Q, Li J, Yu Q. *Boosting SMT Solver Performance on Mixed-Bitwise-Arithmetic Expressions*. PLDI, 2021.
[19] Schkufza E, Sharma R, Aiken A. *Stochastic Superoptimization*. ASPLOS, 2013.
[20] Sasnauskas R, Chen Y, Collingbourne P, et al. *Souper: A Synthesizing Superoptimizer*. 2017.
[21] Banescu S, Collberg C, Ganesh V, Newsham Z, Pretschner A. *Code Obfuscation Against Symbolic Execution Attacks*. ACSAC, 2016.
[22] Schloegel M, Blazytko T, Contag M, et al. *Loki: Hardening Code Obfuscation Against Automated Attacks*. USENIX Security, 2022.
[23] Feng W, Liu B, Xu D, Zheng Q, Xu Y. *NeuReduce: Reducing Mixed Boolean-Arithmetic Expressions by Recurrent Neural Network*. EMNLP (Findings), 2020.
[24] Lachaux M-A, Rozière B, Szafraniec M, Lample G. *DOBF: A Deobfuscation Pre-Training Objective for Programming Languages*. NeurIPS, 2021.
[25] Beste D, Menguy G, Hajipour H, et al. *Exploring the Potential of LLMs for Code Deobfuscation*. DIMVA, 2025.
[26] can1357. *VTIL: Virtual-machine Translation Intermediate Language*. GitHub.
[27] fjqisba. *VmpHelper — an IDA plugin used to decompile VMP*. GitHub.（VMP 3.5 x86；Ghidra decompiler 全量内嵌 + Unicorn 模拟 + `VmpBlockBuilder` 模式匹配）
[28] 1034063174. *DisassembleVmp — VMProtect 虚拟化分析引擎*. GitHub, 2026.（x86-64；libsla/Sleigh + Unicorn + `vmp_classifier` 7 类 handler + 死代码消除 + LLVM O2 出口 + Lua API）
[29] KuNgia09. *vmp3-import-fix — Fix VMProtect3 IAT*. GitHub, 2022.（动态 IAT 修复与导入表重建；基于 Scylla / Zydis / Unicorn）
