#!/usr/bin/env python3
"""VMP 还原 · trace 切块：把动态执行记录切成「handler 序列」，并统计热点。

核心洞察（来自「基于 Trace 的 VMP 还原实践文档」）：
  VMP 的 dispatch 模式是固定的 —— 从 dispatch table 加载下一个 handler 地址，
  然后间接跳转；跳转之后紧邻的地址就是 handler 入口。于是**不需要匹配 handler
  内部任何指令模式**：只要在 trace 里找到间接跳转，就能把执行流切成一块一块。

  本质上这是把「逆向虚拟机保护」降维成「填空游戏」：
  工具问「这是啥 handler？」，你答「STORE_REG」，工具说「好的继续」。

同时实现 BL 折叠（handler 自调用）：
  维护一个返回地址栈；`BL` 后压 `current_offset + 4`；当前 offset 命中栈顶则出栈；
  栈非空时只放行 handler 入口与 BR，其余折叠。基于 offset 匹配，不依赖 RET
  （trace 里可能根本看不到 RET）。这就是「回型嵌套」在 VMP 场景的实现。

用法：
  trace_slice.py --trace run.tsv [--arch arm64] [--split] [--fold-bl] [--json out.json]
                 [--dump-handlers dir]   # 把每个 handler 的指令序列落盘，便于喂 pcode_lift
"""

import argparse
import collections
import json
import os
import re
import sys

# 间接跳转（= dispatch 的落点）。直接跳转/条件跳转不算：它们不是 handler 边界。
INDIRECT_MN = {"br", "brx", "blr", "brk_", "jmp", "call", "bx", "jr"}
DIRECT_PREFIX = re.compile(r"^(#|0x[0-9a-f]+|\d+)$")


def parse_trace(path):
    """宽松解析 trace TSV。

    标准列：序号 \t 绝对地址 \t RVA \t "asm" \t {读} \t {写} \t {内存}
    容忍缺列 / 用多空格分隔 / JSON 列为空对象 / 寄存器名大小写。
    """
    rows = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            cols = line.split("\t")
            if len(cols) < 4:
                cols = re.split(r"\s{2,}", line.strip())
            if len(cols) < 3:
                continue
            addr = rva = None
            try:
                addr = int(cols[1].strip(), 16)
            except (ValueError, IndexError):
                pass
            try:
                rva = int(cols[2].strip(), 16)
            except (ValueError, IndexError):
                continue
            asm = cols[3].strip().strip('"') if len(cols) > 3 else ""
            rec = {"seq": cols[0].strip(), "abs": addr, "rva": rva, "asm": asm,
                   "read": {}, "write": {}, "mem": {}, "bytes": ""}
            for i, key in ((4, "read"), (5, "write"), (6, "mem")):
                if i < len(cols) and cols[i].strip() not in ("", "{}"):
                    try:
                        rec[key] = {k.upper(): v for k, v in json.loads(cols[i]).items()}
                    except (json.JSONDecodeError, AttributeError):
                        pass
            if not rec["asm"]:
                # asm 列丢失时用最后非 JSON 列兜底
                for c in cols[3:]:
                    if c.strip() and not c.strip().startswith("{"):
                        rec["asm"] = c.strip().strip('"')
                        break
            # 第 8 列（可选）：原始机器码。汇编文本只是一种解释，字节才是真相 ——
            # 编码器对个别合法 x86 指令会拒绝再编码（实测 `bt r9, 0xfa`）。
            if len(cols) > 7 and cols[7].strip() and not cols[7].strip().startswith("{"):
                rec["bytes"] = re.sub(r"[^0-9a-fA-F]", "", cols[7])
            rows.append(rec)
    return rows


def mnemonic(asm):
    return (asm.split(None, 1)[0].lower() if asm.strip() else "")


def operand(asm):
    parts = asm.split(None, 1)
    return parts[1].strip().lower() if len(parts) > 1 else ""


def is_indirect_jump(asm, arch):
    mn = mnemonic(asm)
    op = operand(asm)
    if mn == "br":                       # arm64：br xN 一定是寄存器间接
        return True
    if mn in ("brx", "bx", "jr"):
        return True
    if mn in ("jmp", "call", "blr", "jl"):
        if not op:
            return False
        if op.startswith("[") or op.startswith("qword") or op.startswith("dword"):
            return True                     # jmp qword ptr [rax*8+...]
        if arch == "x64" and DIRECT_PREFIX.match(op.split(",")[0].strip()):
            return False                    # jmp 0x401000：直接跳转
        if re.fullmatch(r"[a-z][a-z0-9]*", op.split(",")[0].strip()):
            return True                     # jmp rax
        if re.match(r"^x\d+$|^w\d+$", op.split(",")[0].strip()):
            return True
    return False


def split_handlers(rows, arch="arm64"):
    """按间接跳转切块。每块 = (handler 入口 rva, 块内行)。"""
    blocks = []
    start = 0
    for i, r in enumerate(rows):
        if is_indirect_jump(r["asm"], arch):
            if i + 1 < len(rows):
                entry = rows[i + 1]["rva"]
                blocks.append({"entry": entry, "entry_asm": rows[i + 1]["asm"],
                               "dispatch_at": r["rva"], "dispatch_asm": r["asm"],
                               "start_idx": start, "end_idx": i + 1,
                               "n": i + 1 - start})
                start = i + 1
    if start < len(rows) - 1:
        blocks.append({"entry": rows[start]["rva"], "entry_asm": rows[start]["asm"],
                       "dispatch_at": None, "dispatch_asm": "", "start_idx": start,
                       "end_idx": len(rows), "n": len(rows) - start})
    return blocks


def ip_steps(blocks):
    """IP 变化量分布。帖子实测：step=+1 连一半都不到 —— 大量指令占 3~6 个 slot；
    负数就是跳转。IP 是 slot 下标这件事，要从数据里看出来，不能猜。"""
    cnt = collections.Counter()
    for b in blocks:
        if b["dispatch_at"] is None:
            continue
        cnt[b["n"]] += 1
    return cnt


def fold_bl(rows, arch="arm64"):
    """BL 折叠（handler 自调用）：返回地址栈驱动。

    栈存储：链接跳转的返回地址；返回检测：当前 rva 命中栈顶 → 出栈；
    栈非空时：handler 入口与间接跳转放行，其余折叠。

    **arch 语义差别（实测）**：
      arm64：`bl` 是链接跳转，定长 4 字节 → 返回地址 = rva + 4。
      x64  ：只有 `call` 是链接跳转 —— `jl` 在 x86 上是**条件跳转**，当成调用
             会把一个永不出现的返回地址压栈，于是其后所有行都被折掉（实测现象：
             200 个 handler 每个只剩 1 行 `jmp rXX`）。x86 的 `call rel32` 是 5 字节。
             实测 VMP 3.5.1 的 x64 handler 内部**不使用 call**（整条 trace 只有 2
             次，都在 startup），所以 x64 上通常根本不该开 --fold-bl。
    """
    arm = arch in ("arm64", "aarch64", "arm")
    link_mn = ("bl", "jl") if arm else ("call",)
    ret_len = 4 if arm else 5
    keep, stack = [], []
    for i, r in enumerate(rows):
        mn = mnemonic(r["asm"])
        rva = r["rva"]
        was_inner = bool(stack)
        if stack and rva == stack[-1]:
            stack.pop()
            keep.append(r)
            continue
        if mn in link_mn and not is_indirect_jump(r["asm"], arch):
            stack.append(rva + ret_len)
            keep.append(r)
            continue
        if was_inner:
            if is_indirect_jump(r["asm"], arch) or (keep and keep[-1]["rva"] + ret_len == rva and
                                                    mnemonic(keep[-1]["asm"]) in link_mn):
                keep.append(r)
            continue
        keep.append(r)

    # 折叠是"静默出错"的重灾区：返回地址算错只会让结果变少，不会报错。
    if stack:
        sys.stderr.write(
            "trace_slice: 警告：折叠结束仍有 %d 个未闭合返回地址（arch=%s，按 %d "
            "字节算），折叠结果不可信 —— 检查 arch 与链接助记符是否匹配\n"
            % (len(stack), arch, ret_len))
    if len(rows) > 1000 and len(keep) < len(rows) * 0.05:
        sys.stderr.write(
            "trace_slice: 警告：折叠掉了 %.1f%% 的行，疑似把 handler 内部的 jmp 链"
            "一并折掉；x86 上 handler 用直接 jmp 串联多个基本块，先确认是否真的"
            "存在 call 自调用\n" % (100.0 * (1.0 - len(keep) / len(rows))))
    return keep


def main():
    ap = argparse.ArgumentParser(description="trace 切块 + handler 热点统计")
    ap.add_argument("--trace", required=True)
    ap.add_argument("--arch", default="arm64", choices=["arm64", "x64", "x86"])
    ap.add_argument("--split", action="store_true", help="输出切块结果")
    ap.add_argument("--fold-bl", action="store_true", help="折叠 handler 自调用（BL 嵌套）")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--json", help="输出 JSON 路径")
    ap.add_argument("--dump-handlers", help="把每个 handler 的指令序列落到该目录")
    ap.add_argument("--max-dump", type=int, default=200, help="最多 dump 多少个 handler")
    args = ap.parse_args()

    rows = parse_trace(args.trace)
    if not rows:
        raise SystemExit("trace 解析为空：检查分隔符（tab）与列顺序")
    work = fold_bl(rows, args.arch) if args.fold_bl else rows
    blocks = split_handlers(work, args.arch)

    hot = collections.Counter(b["entry"] for b in blocks)
    report = {
        "rows": len(rows), "rows_after_fold": len(work), "blocks": len(blocks),
        "hot_handlers": [{"entry": hex(a), "hits": c, "entry_asm": next(
            (b["entry_asm"] for b in blocks if b["entry"] == a), "")}
            for a, c in hot.most_common(args.top)],
        "block_len_hist": dict(sorted(ip_steps(blocks).items())),
    }
    print(f"# trace 行 {len(rows)}，折叠后 {len(work)}，切出 {len(blocks)} 个 handler 执行块")
    print(f"# 不同 handler 入口 {len(hot)} 个")
    print("\n# 热点 handler（分发有多勤 —— 选「最大 VM 函数」就靠这个，别只看 IDA 方块）")
    for a, c in hot.most_common(args.top):
        e = next((b["entry_asm"] for b in blocks if b["entry"] == a), "")
        print(f"  {hex(a):<14} hits={c:<6} {e}")
    print("\n# 块长分布（= IP 步进分布；负数/大值是跳转）")
    for n, c in sorted(ip_steps(blocks).items())[:20]:
        print(f"  len={n:<5} {c}")

    if args.split:
        print("\n# 前 20 块")
        for b in blocks[:20]:
            print(f"  entry={hex(b['entry']):<14} n={b['n']:<4} dispatch@{b['dispatch_at'] and hex(b['dispatch_at'])}"
                  f"  {b['dispatch_asm']}")

    if args.dump_handlers:
        os.makedirs(args.dump_handlers, exist_ok=True)
        dumped = set()
        for b in blocks:
            if len(dumped) >= args.max_dump:
                break
            if b["entry"] in dumped:
                continue
            dumped.add(b["entry"])
            seg = work[b["start_idx"]:b["end_idx"]]
            path = os.path.join(args.dump_handlers, f"handler_{b['entry']:x}.s")
            with open(path, "w", encoding="utf-8") as f:
                for r in seg:
                    f.write(f"{hex(r['rva'])}  {r['asm']}\n")
        print(f"\n# 已落盘 {len(dumped)} 个 handler -> {args.dump_handlers}")

    if args.json:
        report["blocks_preview"] = [
            {"entry": hex(b["entry"]), "n": b["n"],
             "dispatch_at": hex(b["dispatch_at"]) if b["dispatch_at"] else None}
            for b in blocks[:500]]
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
        print(f"\nJSON -> {args.json}", file=sys.stderr)


if __name__ == "__main__":
    main()
