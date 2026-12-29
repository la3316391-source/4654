#!/usr/bin/env python3
"""VMP 还原 · 环境自检。先跑这个，别在缺依赖的路径上猜。

    python3 scripts/doctor.py            # 人读
    python3 scripts/doctor.py --json     # 机器读

检查项：
  1. python3 / venv / pypcode / keystone / z3 / capstone 是否可用及版本
  2. idaq 是否在 PATH，IDA 版本与 idalib 是否可用（静态底座）
  3. 本 skill 的脚本是否齐全
  4. 各脚本在缺哪个依赖时会退化（明确告诉你哪条路走不通）
"""

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)

SCRIPTS = ["pcode_lift.py", "varnode_anchor.py", "trace_slice.py", "trace_x86.py",
           "vmp_classify.py", "compact.py", "z3_verify.py", "ida_microcode.py",
           "mkvenv.sh"]


def probe_python(exe):
    code = (
        "import json\n"
        "d={}\n"
        "for m in ('pypcode','keystone','z3','capstone','unicorn','angr','lief','elftools'):\n"
        "    try:\n"
        "        mod=__import__(m); d[m]=getattr(mod,'__version__',None) or 'ok'\n"
        "    except Exception: d[m]=None\n"
        "print(json.dumps(d))\n"
    )
    try:
        out = subprocess.run([exe, "-c", code], capture_output=True, text=True, timeout=60)
        return json.loads(out.stdout.strip().splitlines()[-1])
    except Exception as e:                                   # noqa: BLE001
        return {"_error": repr(e)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rep = {"skill_dir": SKILL, "python": {}, "idaq": {}, "scripts": {}, "verdict": {}}

    venv = os.path.join(SKILL, ".venv", "bin", "python")
    rep["python"]["system"] = {"exe": sys.executable, "version": sys.version.split()[0],
                               "modules": probe_python(sys.executable)}
    if os.path.exists(venv):
        rep["python"]["venv"] = {"exe": venv, "modules": probe_python(venv)}
    else:
        rep["python"]["venv"] = {"exe": venv, "exists": False,
                                 "fix": "bash scripts/mkvenv.sh"}

    idaq = shutil.which("idaq") or os.path.expanduser("~/Projects/ida-reversing-kit/bin/idaq")
    if os.path.exists(idaq) or shutil.which("idaq"):
        try:
            out = subprocess.run([idaq, "--help"], capture_output=True, text=True, timeout=90)
            rep["idaq"] = {"path": idaq, "ok": out.returncode == 0,
                           "has": [c for c in ("analyze", "disasm", "semz", "exec")
                                   if c in out.stdout]}
        except Exception as e:                                # noqa: BLE001
            rep["idaq"] = {"path": idaq, "ok": False, "error": repr(e)}
    else:
        rep["idaq"] = {"path": None, "ok": False, "fix": "把 idaq 放进 PATH（见 ida-reversing skill）"}

    for s in SCRIPTS:
        rep["scripts"][s] = os.path.exists(os.path.join(HERE, s))

    mods = rep["python"]["venv"].get("modules", {})
    have = lambda m: bool(mods.get(m))                        # noqa: E731
    rep["verdict"] = {
        "IR 提升（pcode_lift）": "可用" if have("pypcode") and have("keystone")
        else "缺 pypcode/keystone → bash scripts/mkvenv.sh",
        "锚点追踪（varnode_anchor）": "可用" if have("pypcode") and have("keystone")
        else "缺 pypcode/keystone",
        "trace 切块（trace_slice）": "可用（纯 stdlib）",
        "Linux x86-64 取 trace（trace_x86）": "可用" if have("capstone")
        else "缺 capstone → pip install capstone",
        "handler 分类（vmp_classify）": "可用" if have("pypcode") and have("keystone")
        else "缺 pypcode/keystone",
        "LLM 压缩（compact）": "可用（纯 stdlib）",
        "等价判定（z3_verify）": "可用" if have("z3") and have("pypcode") else "缺 z3/pypcode",
        "IDA 静态底座（idaq）": "可用" if rep["idaq"].get("ok") else "不可用 → 先修 idaq",
        "IDA microcode 通道": "可用（需 idaq exec）" if rep["idaq"].get("ok") else "不可用",
    }

    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return
    print("== Python ==")
    print(f"  系统 {rep['python']['system']['version']}  {rep['python']['system']['exe']}")
    for k, v in rep["python"]["system"]["modules"].items():
        print(f"    {k:<10} {v or '—'}")
    v = rep["python"]["venv"]
    print(f"  venv {v['exe']}")
    if v.get("exists") is False:
        print(f"    未建 → {v['fix']}")
    else:
        for k, m in v.get("modules", {}).items():
            print(f"    {k:<10} {m or '—'}")
    print("\n== IDA ==")
    print(f"  idaq: {rep['idaq'].get('path')}  ok={rep['idaq'].get('ok')}  "
          f"子命令={rep['idaq'].get('has', [])}")
    print("\n== 脚本 ==")
    for s, ok in rep["scripts"].items():
        print(f"  {'OK ' if ok else 'MISS'} {s}")
    print("\n== 结论 ==")
    for k, v in rep["verdict"].items():
        print(f"  {k:<28} {v}")


if __name__ == "__main__":
    main()
