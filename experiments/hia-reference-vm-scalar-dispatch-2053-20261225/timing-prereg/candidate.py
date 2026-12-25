"""Explicit developer test candidate; does not alter the frozen original source."""
import hashlib
import inspect
import textwrap
from pathlib import Path

ORIGINAL_RUNTIME = "cca465ef3cad591fe1a41d0f51e7671b5b9417593e032273c0b2cbc87e9c94db"
OLD_ARITH = '''        kind = op.split(".")[1]
        value = a + b if kind == "add" else a - b if kind == "sub" else a * b'''
NEW_ARITH = '''        if type(op) is str:
            # The preceding exact six-op membership guard proves lengths
            # and byte 4; no operand validation or arithmetic moves.
            value = a + b if op[4] == "a" else a - b if op[4] == "s" else a * b
        else:
            kind = op.split(".")[1]
            value = a + b if kind == "add" else a - b if kind == "sub" else a * b'''
OLD_COMPARE = '''        result = [{"compare.eq": a == b, "compare.ne": a != b,
                   "compare.lt": a < b, "compare.le": a <= b,
                   "compare.gt": a > b, "compare.ge": a >= b}[op]]'''
NEW_COMPARE = '''        if (type(op) is str and type(a) in (int, bool) and type(b) in (int, bool)
                and op in ("compare.eq", "compare.ne", "compare.lt", "compare.le",
                           "compare.gt", "compare.ge")):
            # Exactly built-in int/bool comparisons are total, pure and
            # return exact bool. Do not elide a custom operand's effects.
            result = [a == b if op == "compare.eq" else
                      a != b if op == "compare.ne" else
                      a < b if op == "compare.lt" else
                      a <= b if op == "compare.le" else
                      a > b if op == "compare.gt" else a >= b]
        else:
            result = [{"compare.eq": a == b, "compare.ne": a != b,
                       "compare.lt": a < b, "compare.le": a <= b,
                       "compare.gt": a > b, "compare.ge": a >= b}[op]]'''

def source_and_method(runtime):
    path=Path(runtime.__file__)
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ORIGINAL_RUNTIME:
        raise ValueError("frozen original runtime differs")
    source=textwrap.dedent(inspect.getsource(runtime._Machine.operation))
    for old,new in ((OLD_ARITH,NEW_ARITH),(OLD_COMPARE,NEW_COMPARE)):
        if source.count(old)!=1:
            raise ValueError("original exact method anchor differs")
        source=source.replace(old,new,1)
    scope=dict(vars(runtime))
    exec(compile(source,"<explicit-reference-vm-scalar-candidate>","exec"),scope)
    return source,scope["operation"]
