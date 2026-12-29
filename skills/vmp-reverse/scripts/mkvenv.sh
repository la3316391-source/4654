#!/usr/bin/env bash
# 建 skill 专用 venv。
# 为什么必须用 venv：Arch / Debian 的系统 pip 是 externally-managed（PEP 668），
# 直接 pip install 会被拒；而 pypcode 需要与 python3 匹配的 ghidra 绑定。
#
#   bash scripts/mkvenv.sh              # 建到 <skill>/.venv
#   bash scripts/mkvenv.sh /tmp/myvenv  # 或指定路径
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${1:-$SKILL_DIR/.venv}"

python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip >/dev/null
"$VENV/bin/pip" install -q pypcode keystone-engine z3-solver

echo "venv -> $VENV"
"$VENV/bin/python" - <<'PY'
import pypcode, keystone, z3
print("pypcode ", getattr(pypcode, "__version__", "?"))
print("keystone", keystone.__version__)
print("z3      ", z3.get_version_string())
ctx = pypcode.Context("AARCH64:LE:64:v8A")
print("SLEIGH  ", "AARCH64:LE:64:v8A ok,", len(ctx.getAllRegisters()), "registers")
PY
echo
echo "用法：export VMPPY=$VENV/bin/python"
echo "      \$VMPPY scripts/pcode_lift.py --asm handler.s --arch arm64 --base 0x... --mode both"
