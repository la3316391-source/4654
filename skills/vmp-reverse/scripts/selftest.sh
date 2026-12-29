#!/usr/bin/env bash
# VMP 还原 skill 回归自检：自带 demo 数据（来自「用 P-code 做 VMP 还原」的线程化 VM handler），
# 跑通全部脚本并对关键结论做断言。改动任何脚本后跑一遍，别让流水线悄悄退化。
#
#   bash scripts/selftest.sh
#
# 断言的都是**方法论级结论**，不是脆弱的字符串：
#   1. IMARK 切边界 + unique offset 复用（帖子 §5.3 的现场）
#   2. 折叠方向正确：读列折源、写列折目标（`add w9,w9,#1` 必须得 0x1，不是 0x2）
#   3. 影子穿透：dispatch 查表算出下一个 handler 入口 0x2e8a000
#   4. 锚点判定：读 IP / 写 IP / 读虚拟寄存器 / dispatch 四类都能识别
#   5. BL 折叠：自调用被折掉、切块数收敛
#   6. roundtrip：压缩必须可逆，差一条就失败
#   7. Z3 三档：等价的 PROVEN、写反的 REFUTED
set -uo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${VMPPY:-$SKILL_DIR/.venv/bin/python}"
IDA="${IDAQ:-idaq}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

pass=0; fail=0
ok()   { echo "  PASS  $1"; pass=$((pass+1)); }
bad()  { echo "  FAIL  $1"; fail=$((fail+1)); }
need() { grep -q -- "$2" "$3" && ok "$1" || bad "$1（未匹配：$2）"; }
absent() { grep -q -- "$2" "$3" && bad "$1（不该出现：$2）" || ok "$1"; }

if [ ! -x "$PY" ]; then
  echo "缺 venv：先跑 bash scripts/mkvenv.sh（或用 VMPPY 指定 python）"; exit 1
fi

# ---------------------------------------------------------------- demo 数据
# RVA 从 0x2e87e8 起，每条 4 字节；值为帖子 §7 走读给出的 trace 值
cat > "$TMP/handler.s" <<'ASM'
ldr w9, [x23]
mov w12, #0x30
ldr x11, [x20]
ldrb w10, [x8, #0x8]
add w9, w9, #0x1
ldrb w13, [x8, #0x9]
ldrsh x14, [x8, #0xa]
nop
smaddl x8, w9, w12, x11
ldr x10, [x24, x10, lsl #3]
str w9, [x23]
ldrh w11, [x8]
add x10, x10, x14
str x10, [x24, x13, lsl #3]
ldr x11, [x25, x11, lsl #3]
br x11
ASM

cat > "$TMP/run.tsv" <<'TSV'
1	0x7769b02368	0x2e87e8	"ldr w9, [x23]"	{"X23":"0x7853c7e1dc"}	{"W9":"0x0"}	{}
2	0x7769b0236c	0x2e87ec	"mov w12, #0x30"	{}	{"X12":"0x30"}	{}
3	0x7769b02370	0x2e87f0	"ldr x11, [x20]"	{"X20":"0x7c4f75c190"}	{"X11":"0x7c4f75c1d0"}	{}
4	0x7769b02374	0x2e87f4	"ldrb w10, [x8, #0x8]"	{"X8":"0x7c4f75c1d0"}	{"W10":"0x1"}	{}
5	0x7769b02378	0x2e87f8	"add w9, w9, #0x1"	{"W9":"0x0"}	{"W9":"0x1"}	{}
6	0x7769b0237c	0x2e87fc	"ldrb w13, [x8, #0x9]"	{"X8":"0x7c4f75c1d0"}	{"W13":"0x1"}	{}
7	0x7769b02380	0x2e8800	"ldrsh x14, [x8, #0xa]"	{"X8":"0x7c4f75c1d0"}	{"X14":"0xfffffffffffffb60"}	{}
8	0x7769b02384	0x2e8804	"nop"	{}	{}	{}
9	0x7769b02388	0x2e8808	"smaddl x8, w9, w12, x11"	{"W9":"0x1","X12":"0x30","X11":"0x7c4f75c1d0"}	{"X8":"0x7c4f75c200"}	{}
10	0x7769b0238c	0x2e880c	"ldr x10, [x24, x10, lsl #3]"	{"X24":"0x7853c84240","X10":"0x1"}	{"X10":"0x7853c84200"}	{}
11	0x7769b02390	0x2e8810	"str w9, [x23]"	{"X23":"0x7853c7e1dc","W9":"0x1"}	{}	{}
12	0x7769b02394	0x2e8814	"ldrh w11, [x8]"	{"X8":"0x7c4f75c200"}	{"W11":"0x8d"}	{}
13	0x7769b02398	0x2e8818	"add x10, x10, x14"	{"X10":"0x7853c84200","X14":"0xfffffffffffffb60"}	{"X10":"0x7853c83d60"}	{}
14	0x7769b0239c	0x2e881c	"str x10, [x24, x13, lsl #3]"	{"X24":"0x7853c84240","X13":"0x1"}	{}	{}
15	0x7769b023a0	0x2e8820	"ldr x11, [x25, x11, lsl #3]"	{"X25":"0x7853c70000","X11":"0x8d"}	{"X11":"0x2e8a000"}	{}
16	0x7769b023a4	0x2e8824	"br x11"	{"X11":"0x2e8a000"}	{}	{}
TSV

# 自调用 trace（BL 折叠用）
cat > "$TMP/fold.tsv" <<'TSV'
1	0x7769b01000	0x1000	"ldr w9, [x23]"	{}	{}	{}
2	0x7769b01004	0x1004	"add w9, w9, #0x1"	{}	{}	{}
3	0x7769b01008	0x1008	"ldr x11, [x25, x11, lsl #3]"	{}	{}	{}
4	0x7769b0100c	0x100c	"br x11"	{}	{}	{}
5	0x7769b03000	0x3000	"cmp w9, #0x0"	{}	{}	{}
6	0x7769b03004	0x3004	"csel w12, w12, w13, eq"	{}	{}	{}
7	0x7769b03008	0x3008	"bl 0x4000"	{}	{}	{}
8	0x7769b04000	0x4000	"ldr x15, [x24, x15, lsl #3]"	{}	{}	{}
9	0x7769b04004	0x4004	"sub x15, x15, #0x4"	{}	{}	{}
10	0x7769b04008	0x4008	"str x15, [x24, x15, lsl #3]"	{}	{}	{}
11	0x7769b0400c	0x400c	"ret"	{}	{}	{}
12	0x7769b0300c	0x300c	"mov w12, #0x1"	{}	{}	{}
13	0x7769b03010	0x3010	"ldr x11, [x25, x11, lsl #3]"	{}	{}	{}
14	0x7769b03014	0x3014	"br x11"	{}	{}	{}
15	0x7769b02000	0x2000	"ldr x10, [x24, x10, lsl #3]"	{}	{}	{}
16	0x7769b02004	0x2004	"ldr x11, [x25, x11, lsl #3]"	{}	{}	{}
17	0x7769b02008	0x2008	"br x11"	{}	{}	{}
TSV

# 玩具 VM：两个 handler 共用同一段 dispatch 骨架 + 一条副作用指令（验 L4 / EF）
cat > "$TMP/toy.s" <<'ASM'
h_vpush:
    ldrb w10, [x19], #1
    str  w10, [x20, #-4]!
    ldrb w8, [x19], #1
    adrp x9, handler_table
    add  x9, x9, :lo12:handler_table
    ldr  x9, [x9, x8, lsl #3]
    br   x9
h_vadd:
    ldr  w10, [x20], #4
    ldr  w11, [x20], #4
    add  w10, w10, w11
    str  w10, [x20, #-4]!
    ldrb w8, [x19], #1
    adrp x9, handler_table
    add  x9, x9, :lo12:handler_table
    ldr  x9, [x9, x8, lsl #3]
    br   x9
h_vout:
    ldr  w10, [x20], #4
    add  w10, w10, #0x30
    mov  x8, #64
    svc  #0
ASM

echo "== 1. pcode_lift 第一代（IR 骨架）=="
"$PY" "$SKILL_DIR/scripts/pcode_lift.py" --asm "$TMP/handler.s" --arch arm64 \
  --base 0x2e87e8 --mode gen1 > "$TMP/gen1.txt" 2>&1
need "IMARK 切边界（16 条指令）" "0x2e8824  br x11" "$TMP/gen1.txt"
need "unique offset 被复用（0xbc00 出现两次）" "unique\[0xbc00:8\]" "$TMP/gen1.txt"
n=$(grep -c 'unique\[0xbc00:8\]' "$TMP/gen1.txt")
[ "$n" -ge 2 ] && ok "0xbc00 复用计数 = $n" || bad "0xbc00 复用计数 = $n（应 >=2）"
need "add 炸出 7 条 P-code（flags 显式化）" "INT_SCARRY" "$TMP/gen1.txt"
need "LOAD 空间标记已归一为 (ram)" "(ram)" "$TMP/gen1.txt"

echo "== 2. pcode_lift 第二代（trace 折叠影子）=="
"$PY" "$SKILL_DIR/scripts/pcode_lift.py" --asm "$TMP/handler.s" --arch arm64 \
  --base 0x2e87e8 --trace "$TMP/run.tsv" --mode gen2 > "$TMP/gen2.txt" 2>&1
need "折源用读列：add w9,w9,#1 → 0x1（不是 0x2）" "const\[0x1:4\] = \[const\[0x0:4\], const\[0x1:4\]\]" "$TMP/gen2.txt"
absent "读列没被写列污染（不该出现 0x1 + 0x1）" "const\[0x2:4\] = \[const\[0x1:4\], const\[0x1:4\]\]" "$TMP/gen2.txt"
need "写列反折目标寄存器" "折目标 x9=0x1" "$TMP/gen2.txt"
need "smaddl 算出下一条 VM 指令地址" "const\[0x7c4f75c200:8\]" "$TMP/gen2.txt"
need "ldrsh 折出负数偏移" "const\[0xfffffffffffffb60:8\]" "$TMP/gen2.txt"
need "影子穿透：dispatch 算出下一个 handler 入口" "const\[0x2e8a000:8\]" "$TMP/gen2.txt"
need "地址根归一（regs[idx] → 0x7853c84248）" "const\[0x7853c84248:8\]" "$TMP/gen2.txt"

echo "== 3. varnode_anchor（锚点追踪）=="
"$PY" "$SKILL_DIR/scripts/varnode_anchor.py" --asm "$TMP/handler.s" --arch arm64 \
  --base 0x2e87e8 --seed x23=ip --seed x24=regf --seed x25=table > "$TMP/anchor.txt" 2>&1
need "识别读 IP" "读 IP" "$TMP/anchor.txt"
need "识别写 IP" "写 IP" "$TMP/anchor.txt"
need "识别读虚拟寄存器" "读虚拟寄存器" "$TMP/anchor.txt"
need "识别写虚拟寄存器" "写虚拟寄存器" "$TMP/anchor.txt"
need "识别 dispatch 查表" "dispatch 查表" "$TMP/anchor.txt"
need "候选基址表按 offset 列出" "x23    offset=0x40b8" "$TMP/anchor.txt"

echo "== 4. trace_slice（切块 + 自调用折叠）=="
"$PY" "$SKILL_DIR/scripts/trace_slice.py" --trace "$TMP/fold.tsv" > "$TMP/slice_raw.txt" 2>&1
"$PY" "$SKILL_DIR/scripts/trace_slice.py" --trace "$TMP/fold.tsv" --fold-bl --split > "$TMP/slice_fold.txt" 2>&1
r=$(grep -o '折叠后 [0-9]*' "$TMP/slice_fold.txt" | head -1 | grep -o '[0-9]*')
[ "$r" -lt 17 ] && ok "BL 折叠生效（17 行 → $r 行）" || bad "BL 折叠未生效（仍 $r 行）"
need "切块收敛（3 个 handler 执行块）" "切出 3 个 handler 执行块" "$TMP/slice_fold.txt"
absent "被调函数 0x4000 内部指令被折掉" "x15" "$TMP/slice_fold.txt"

echo "== 5. compact（五层无损压缩 + roundtrip）=="
"$PY" "$SKILL_DIR/scripts/compact.py" enc --asm "$TMP/toy.s" --arch arm64 \
  --out "$TMP/c.txt" --out-consts "$TMP/consts.json" --emit-dict "$TMP/dict.md" \
  --verify > "$TMP/compact.txt" 2>&1
need "roundtrip 通过" "ROUNDTRIP OK" "$TMP/compact.txt"
need "序列字典抽中重复的 dispatch 骨架" "DCT 1:" "$TMP/c.txt"
need "副作用指令被 EF 封装" "EF svc #0" "$TMP/c.txt"
need "符号池吃掉重复标识符（handler_table → \$0）" "[$]0" "$TMP/c.txt"
"$PY" "$SKILL_DIR/scripts/compact.py" dec --asm "$TMP/c.txt" --arch arm64 \
  --consts "$TMP/consts.json" --out "$TMP/back.s" > /dev/null 2>&1
need "解码可还原（roundtrip 走 CLI 也能回来）" "svc #0" "$TMP/back.s"

echo "== 6. z3_verify（等价判定三档）=="
printf 'eor x10, x0, x1\n' > "$TMP/eq.s"
printf 'eor x10, x0, x1\nror x10, x10, #13\n' > "$TMP/ror.s"
"$PY" "$SKILL_DIR/scripts/z3_verify.py" --asm "$TMP/eq.s" --arch arm64 --base 0x1000 \
  --claim 'x10 == XOR(x0, x1)' > "$TMP/z3a.txt" 2>&1
need "等价 → PROVEN" "PROVEN" "$TMP/z3a.txt"
"$PY" "$SKILL_DIR/scripts/z3_verify.py" --asm "$TMP/ror.s" --arch arm64 --base 0x1000 \
  --claim 'x10 == ROL(XOR(x0, x1), 13)' --target x10 > "$TMP/z3b.txt" 2>&1
need "写反 → REFUTED + 反例" "REFUTED" "$TMP/z3b.txt"
need "REFUTED 带具体反例" "x0 = 0x" "$TMP/z3b.txt"
"$PY" "$SKILL_DIR/scripts/z3_verify.py" --asm "$TMP/ror.s" --arch arm64 --base 0x1000 \
  --claim 'x10 == ROR(XOR(x0, x1), 13)' --target x10 > "$TMP/z3c.txt" 2>&1
need "正确 claim → PROVEN" "PROVEN" "$TMP/z3c.txt"

echo "== 7. IDA 通道（可选，缺 idaq 则跳过）=="
if command -v "$IDA" >/dev/null 2>&1; then
  cp /bin/ls "$TMP/bin_ls" 2>/dev/null
  if "$IDA" -b "$TMP/bin_ls" analyze >/dev/null 2>&1; then
    "$IDA" -b "$TMP/bin_ls" exec "FUNC='main'
MAX_INSNS=20
$(cat "$SKILL_DIR/scripts/ida_microcode.py")" > "$TMP/mc.txt" 2>&1
    need "microcode 导出成功（带 ea 的 m_* IR）" '"ok": true' "$TMP/mc.txt"
  else
    echo "  SKIP  IDA analyze 失败（跳过）"
  fi
else
  echo "  SKIP  未找到 idaq"
fi

echo "== 8. x86-64 通道（变长指令 / 寄存器名大小写 / trace 折叠 / 折叠自检）=="
cat > "$TMP/x64.s" <<'ASM'
mov rax, rbx
mov r9, r11
sub r9, 1
movzx eax, byte ptr [r9]
ASM

cat > "$TMP/x64.tsv" <<'TSV'
1	0x1000	0x1000	"mov rax, rbx"	{"RBX":"0x1122334455667788"}	{"RAX":"0x1122334455667788"}	{}
2	0x1003	0x1003	"mov r9, r11"	{"R11":"0x9dac0f"}	{"R9":"0x9dac0f"}	{}
3	0x1006	0x1006	"sub r9, 1"	{"R9":"0x9dac0f"}	{"R9":"0x9dac0e","RFLAGS":"0x302"}	{}
4	0x100a	0x100a	"movzx eax, byte ptr [r9]"	{"R9":"0x9dac0e"}	{"RAX":"0xbf"}	{"0x9dac0e":"0xbf"}	{}
TSV

"$PY" "$SKILL_DIR/scripts/pcode_lift.py" --asm "$TMP/x64.s" --arch x64 \
  --base 0x1000 --mode gen1 > "$TMP/x64_gen1.txt" 2>&1
need "x86 变长指令逐条对齐（不是整段喂 SLEIGH）" "register\[0x0:8\] = \[register\[0x18:8\]\]" "$TMP/x64_gen1.txt"
need "x86 高位寄存器 offset 正确（r9/r11）" "register\[0x88:8\] = \[register\[0x98:8\]\]" "$TMP/x64_gen1.txt"

"$PY" "$SKILL_DIR/scripts/pcode_lift.py" --asm "$TMP/x64.s" --arch x64 \
  --base 0x1000 --trace "$TMP/x64.tsv" --mode gen2 > "$TMP/x64_gen2.txt" 2>&1
need "x64 trace 折叠生效（SLEIGH 大写名 vs trace 小写名的别名）" "折源 R9=0x9dac0f" "$TMP/x64_gen2.txt"
need "x64 算术折中间值" "register\[0x88:8\] -> const\[0x9dac0e\]" "$TMP/x64_gen2.txt"
need "x64 影子穿透：LOAD 地址折成常量" "const\[0x9dac0e:8\]\]" "$TMP/x64_gen2.txt"

cat > "$TMP/x64call.tsv" <<'TSV'
1	0x1000	0x1000	"call 0x2000"	{}	{}	{}
2	0x2000	0x2000	"nop"	{}	{}	{}
TSV
"$PY" "$SKILL_DIR/scripts/trace_slice.py" --trace "$TMP/x64call.tsv" --arch x64 --fold-bl \
  > "$TMP/x64_fold.txt" 2>&1
need "x64 上未闭合返回地址会报警（折叠不静默出错）" "未闭合返回地址" "$TMP/x64_fold.txt"

echo "== 9. handler 分类器（七类判据 + 槽位 + profile）=="
cat > "$TMP/cls.tsv" <<'TSV'
1	0x900	0x900	"push rbp"	{}	{}	{}	55
2	0x901	0x901	"jmp rdi"	{}	{}	{}	ffe7
3	0x1000	0x1000	"mov rax, [rbx]"	{"RBX":"0x600000","RSP":"0x7fff0000"}	{"RAX":"0x1122"}	{"0x600000":"0x1122"}	488b03
4	0x1003	0x1003	"add rax, 1"	{"RAX":"0x1122"}	{"RAX":"0x1123"}	{}	4883c001
5	0x1006	0x1006	"mov [rsi], rax"	{"RSI":"0x7ffe0000","RAX":"0x1123"}	{}	{}	488906
6	0x1009	0x1009	"jmp rdi"	{}	{}	{}	ffe7
TSV
"$PY" "$SKILL_DIR/scripts/vmp_classify.py" --trace "$TMP/cls.tsv" --arch x64 \
  --vmreg-base 0x600000 --vmstack rsi --profile > "$TMP/cls.txt" 2>&1
need "vmStack STORE + vmRegFile LOAD → vPushReg" "vPushReg" "$TMP/cls.txt"
need "槽位定位到 vmRegFile slot 0" "slot=  0" "$TMP/cls.txt"
need "vmRegFile 读槽位被记录（分类之外的通用语义）" "R\[0 " "$TMP/cls.txt"
need "profile 直方图可输出" "unknown 段的形状" "$TMP/cls.txt"

echo
echo "== 汇总：PASS=$pass FAIL=$fail =="
[ "$fail" -eq 0 ] || exit 1
