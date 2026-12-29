"""供 `idaq exec` 执行：把函数/地址范围的 Hex-Rays microcode 导出为 JSON。

用法（在系统 shell 里跑，idaq 会把它塞进 IDAPython 环境）：

    idaq -b target.bin --db /tmp/t.i64 exec "$(cat scripts/ida_microcode.py)"
    # 指定函数名 / 地址 / 范围
    idaq -b target.bin exec "$(sed 's/TARGET_FUNC/"sub_1400A1234"/' ...)"

约定：脚本内用变量 FUNC / START / END 控制范围（在 exec 字符串里前置赋值即可）：

    idaq -b t.bin exec "FUNC='main'
    $(cat scripts/ida_microcode.py)"

产物（写入 result，idaq 会序列化为 JSON）：
  { "func": {...}, "blocks": [ {"serial":0,"start":..,"end":..,"insns":[{ea,op,text}] } ] }

为什么需要它：VMP handler 上 `decompile` 会失败或给出看着合理其实错的伪代码，
但 microcode（m_* IR）通常还能出，且**每条 minsn_t 都带 ea**，
是 IDA 侧唯一可靠的「带地址的 IR」通道，可与 pypcode 的 P-code 对齐互证。
"""

import ida_hexrays
import ida_funcs
import ida_range
import idc

FUNC = globals().get("FUNC", None)      # 函数名（如 "main" / "sub_1400A1234"）
START = globals().get("START", None)    # 起始地址（int 或 "0x..."）
END = globals().get("END", None)        # 结束地址（可选）
MATURITY = globals().get("MATURITY", ida_hexrays.MMAT_PREOPTIMIZED)
MAX_INSNS = globals().get("MAX_INSNS", 20000)   # 护栏：别把 microcode 全倒进上下文


def _as_ea(v):
    if v is None:
        return None
    return int(v, 16) if isinstance(v, str) else int(v)


def _pick_func():
    if FUNC:
        ea = idc.get_name_ea_simple(FUNC)
        if ea == idc.BADADDR:
            return None, f"函数名未找到: {FUNC}"
        return ida_funcs.get_func(ea), None
    s = _as_ea(START)
    if s is None:
        return None, "需要 FUNC 或 START"
    f = ida_funcs.get_func(s)
    if f is None:
        # 地址可能落在未识别区域：临时造一个范围
        e = _as_ea(END) or (s + 0x100)
        f = ida_funcs.func_t()
        f.start_ea, f.end_ea = s, e
    return f, None


def _insn_text(ins):
    try:
        return ins.dstr()
    except Exception:
        return "<dstr失败>"


f, err = _pick_func()
if err:
    result = {"ok": False, "error": err}
else:
    rng = ida_hexrays.mba_ranges_t()
    rng.ranges.push_back(ida_range.range_t(f.start_ea, f.end_ea))
    try:
        mba = ida_hexrays.gen_microcode(rng, None, None, ida_hexrays.DECOMP_NO_WAIT)
    except Exception as e:                       # noqa: BLE001
        mba = None
        err = f"gen_microcode 失败: {e!r}（混淆函数常见；退回 IDA 反汇编 + pypcode 提升）"

    if mba is None:
        result = {"ok": False, "error": err, "fallback": "idaq disasm + pcode_lift.py"}
    else:
        blocks = []
        total = 0
        for bi in range(mba.qty):
            mb = mba.get_mblock(bi)
            insns = []
            ins = mb.head
            while ins is not None:
                insns.append({"ea": hex(ins.ea), "op": ins.opcode, "text": _insn_text(ins)})
                total += 1
                if total >= MAX_INSNS:
                    break
                ins = ins.next
            # 截断时仍把当前块收进来，否则 blocks 只剩入口空块
            blocks.append({
                "serial": mb.serial,
                "start": hex(mb.start),
                "end": hex(mb.end),
                "ninsns": len(insns),
                "nsucc": mb.nsucc(),
                "insns": insns,
            })
        result = {
            "ok": True,
            "func": {"name": idc.get_func_name(f.start_ea), "start": hex(f.start_ea),
                     "end": hex(f.end_ea)},
            "maturity": mba.maturity,
            "nblocks": mba.qty,
            "ninsns": total,
            "truncated": total >= MAX_INSNS,
            "blocks": blocks,
        }
