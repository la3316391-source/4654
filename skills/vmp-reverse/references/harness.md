# 自造 VMP 样本：加壳自检、Linux 取 trace、x86-64 handler 形态

> 全部内容来自本机实测：VMProtect 3.5.1 源码编译出的 Linux 加壳器 + 自写探针
> 程序 + ptrace 单步 trace。工程目录 `VMP-unpack/vmp-lab`，细节见其 `PORT-NOTES.md`。

## 0. 为什么要自己造样本

拿别人的加壳程序练手，有三件事永远说不清：**原本的语义是什么、哪些字节是 handler
哪些是垃圾、还原对了没有**。自造样本把这三个都变成可判定的：

- 源程序在手 → 每个函数的语义已知，还原结果可以逐条对照；
- 加壳前后跑同一组输入 → **行为等价性是黄金判据**（字节级 diff 输出）；
- 想要什么 handler 形态就写什么代码 → 缺 STORE 语义就写个循环写内存的函数。

自造样本还是**回归基线**：skill 的脚本改一次，就用它验一次。

## 1. 探针程序怎么写

一个函数对准一类 handler 语义，各自带 SDK marker 标定保护级别：

| 函数 | 语义 | marker | 期望暴露的 handler 类 |
|---|---|---|---|
| `mix()` | 宽常量算术、移位、乘法 | `VMProtectBeginVirtualization` | 算术类 |
| `sbox_round()` | 运行时 256 字节表 + 索引读写 | `VMProtectBeginUltra` | 表 LOAD / 索引 STORE |
| `branchy()` | 嵌套分支 + switch + 除法 | `VMProtectBeginMutation` | 控制流、除法 |
| `fold_buf()` | 循环读内存 | `VMProtectBegin` | LOOP + LOAD |
| `key_sched()` | 循环写内存 | `VMProtectBegin` | LOOP + STORE |

两条纪律：

1. **输出必须是输入的纯函数**：固定 seed → 固定 hex 结果，加壳前后逐字节 diff。
2. **函数边界要稳**：`__attribute__((noinline))`，别让编译器把函数内联掉，否则
   marker 标不到东西。

`VMProtectIsProtected()` 是最便宜的加壳成功判据：未加壳时 SDK stub 返回 false，
加壳后 runtime 接管返回 true。

## 2. 加壳后必须做的两项自检

实测两种失败都**不报任何警告**，日志一路 `100%` + `Compilation completed`：

```bash
grep -c "startup code" pack.log      # 必须是 1
readelf -h out | grep -i entry       # 必须与输入文件的入口不同
```

- **缺 `Saving startup code` 那一步** → 入口点仍是原值，而原代码已被搬走，运行时
  在入口处执行一串 0x00（`add %al,(%rax)`）当场 SIGSEGV。
- 触发原因是 `<Protection>` 上的 **`Options="0"`**：`core/core.cc` 里
  `u = options_; QueryUnsignedAttribute("Options", &u); options_ = u;` ——
  显式给 0 会把默认保护选项全部清零。**手写 .vmp 时省掉这个属性**。
- 另一个静默杀手：**输入文件同目录若有 `*.vmp`，不给 `-pf` 也会被隐式加载**。
  工程文件请放到子目录（如 `sample/projects/`）。
- 未注册版加壳器的产物**拒绝执行**（运行时报 "protected with unregistered
  version"，退出码 `0xDEADC0DE`）。源码树自带 `core/VMProtectLicense.ini`，
  放到加壳器可执行文件同目录即可（SDK 用 `/proc/self/exe` 定位它）。

## 3. Linux x86-64 上取 trace

ARM64 用 unidbg / 真机；Linux x86-64 上 `qemu-user`、`rr`、`perf`、Intel PT
都可能没有。可用的兜底是 `ptrace(PTRACE_SINGLESTEP)`：

```bash
export VMPPY=$HOME/.dsh/skills/vmp-reverse/.venv/bin/python
$VMPPY scripts/trace_x86.py --exe packed.elf --base 0x400000 \
    --lo 0x400000 --hi 0xb00000 --max-steps 3000000 \
    --args cafebabe 16 --out run.tsv
```

要点与实测数据：

- 输出就是 `trace_slice.py` / `pcode_lift.py` 吃的那套 TSV（读列=执行前值、
  写列=执行后值、内存列按**步进前**解出的有效地址取）；
- **成本约 30 µs/步**，300 万步 ≈ 5 分钟、trace 约 60 MB。动态链接器先跑，
  所以用 `--from-addr` / `--lo` 把记录窗口压到目标镜像；
- **capstone 的 `regs_access()` 只报隐式操作数**（flags、串操作寄存器），
  `sub r9, 1` 的 r9 不在里面 —— 必须自己扫 explicit operand 的
  `CS_AC_READ/CS_AC_WRITE`，否则读列几乎全空，trace 折叠**静默失效**；
- 实测 VMP 3.5.1 的 Linux runtime **不检测 ptrace**：加壳样本在 `gdb` 和自写
  tracer 下都跑完全程，输出与未加壳版本逐字节一致。

## 4. 实测的 x86-64 handler 形态（与 arm64 的差别）

单条逻辑 handler 不是一个连续块，而是一条 **jmp 链**（mutation 切块 + 垃圾填充）：

```asm
0x5e57ce  sub r9, 1                 ; ★ 字节码指针后退（VMP 的字节码是反向读的）
0x5e57d5  not al                    ; 垃圾
0x5e57d7  cwde                      ; 垃圾
0x5e57d8  stc                       ; 假 flag
0x5e57d9  movzx eax, byte ptr [r9]  ; ★ 取一个字节码字节
0x5e57dd  xor al, r11b              ; ★ 解密（r11 = rolling key）
0x5e57e0  not r10b                  ; 垃圾
0x5e57e3  jmp 0x804889              ; ── 直接 jmp 接下一段
0x404889  inc al
0x404891  ror al, 2                 ; ★ 继续解码
0x404894  mov r10, 0x77bf709f       ; 常量
0x4048a6  xor r11b, al              ; ★ 密钥滚动
```

判读要点：

- **dispatch 点是寄存器间接跳转**（`jmp rdi` / `jmp r9` / `jmp rbp`），寄存器
  每次都不一样（mutation）。切块照旧以它为界，一个逻辑 handler = 一个块；
- **不同 VM 函数用完全不同的寄存器承载同一语义角色**：一套 handler 用
  `r9` 当字节码指针、`r11` 当密钥；另一套用 `rbx` 当字节码指针、`r8` 当密钥、
  `rsi` 当 VMContext。**锚点必须逐个 VM 函数单独标定**，跨函数复用寄存器名字
  必然翻车（比 arm64 上"同名不同值"更狠：这里名字本身都不同）；
- **hotspot 排序直接给出 dispatcher**：未折叠时 hits 最高的块，入口形如
  `mov rbx, qword ptr [r8]`（取 VMContext 字段）—— 那是每次取字节码都要走的
  公共入口；`hits` 的数量级就是该 VM 函数的字节码条数；
- **假 flags 是常态**：整条 trace 里 `stc`/`cmc`/`clc` 各有几万条，`cmp` 近 20
  万条。铁律「没有真 flags 就别造假 jcc」在这里不是理论洁癖，是数量级的现实；
- **x64 上不要用 `--fold-bl`**：实测整条 trace 只有 2 次 `call`（都在 startup），
  handler 内部没有自调用；而 `jl` 在 x86 上是**条件跳转**，当作链接跳转处理会
  把返回地址写死成一个永不出现的地址，随后所有行都被折掉（现象：200 个
  handler 每个只剩 1 行 `jmp rXX`）。

## 5. 与 arm64 的对照

| 维度 | arm64（帖子样本） | x86-64（本机实测） |
|---|---|---|
| dispatch | `ldr x8,[table]; br x8` | `jmp rdi`（寄存器随 mutation 变） |
| handler 形态 | 连续块 | jmp 链 + 垃圾指令填充 |
| 锚点寄存器 | 同一个 handler 内固定，跨调用值变 | **每个 VM 函数都不一样** |
| 自调用 | 常见（BL 嵌套，需要 `--fold-bl`） | 实测无（不要折叠） |
| 字节码方向 | 前进 | 反向（`sub r9, 1` 后取字节） |
| 反调试 | 有 | Linux runtime 实测不检测 ptrace |
