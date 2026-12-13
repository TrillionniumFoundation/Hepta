"""Active acyclic slot-ABI support for borrowed and helper module owners.

The current general selfhost compiler has a separate recursive-budget ABI.
These owners keep the retained two-pointer call layout and its call-graph
checker. Effect and select bodies are the original 33bc definitions; only the
separate generated HIA owners execute in the delivered pipeline.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import re

from tools.hia_scalar_module_support import SUPPORT, CONSTANTS, WORDS
from tools.hia_selfhost_effects import SOURCE as EFFECTS

SELECT = "def select_scalar(o:mutbuf, w:mutbuf, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:\n    if n != 3 or at != 5 or scalar_type(bt) != 1 or t != bt or variable(w, get(w, ARGS + 16)) != bt:\n        fail(w, 60)\n    # Core select(cond, true_value, false_value). Full-width moves preserve\n    # the already-normalized scalar slots, including u64/usize high bits.\n    load_var(o, w, 2, a, 0)\n    load_var(o, w, 1, b, 0)\n    load_var(o, w, 0, get(w, ARGS + 16), 0)\n    # test rdx, rdx; cmovne rax, rcx\n    emit(o, w, 72)\n    emit(o, w, 133)\n    emit(o, w, 210)\n    emit(o, w, 72)\n    emit(o, w, 15)\n    emit(o, w, 69)\n    emit(o, w, 193)\n    return 0\n\n# These HIA helpers emit complete machine instructions, never host/library calls.\n"

def support():
    if sha256(EFFECTS.encode()).hexdigest() != '74acd3cdc7f012ffc35308d5bdc9d88028c1a0b6665986813585a6af1468f87f':
        raise ValueError('retained effect declarations differ')
    raw = SUPPORT + '\n' + EFFECTS + '\n' + SELECT
    for name, value in CONSTANTS.items():
        raw = re.sub(r'\b' + re.escape(name) + r'\b', str(value), raw)
    for name, value in WORDS.items():
        raw = raw.replace('@' + name + '@', str(value))
    nodes = ast.parse(raw).body
    if not all(isinstance(node, ast.FunctionDef) for node in nodes) or len({node.name for node in nodes}) != len(nodes):
        raise ValueError('borrowed slot support definitions differ')
    return raw

