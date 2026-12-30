"""Mutate in-memory copies only. Require the designated semantic or binding rejection."""
import json
from pathlib import Path
from struct import pack
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import verify, arguments, inputs
from decode import ENTRY, FIRST, RETURN, TABLES, Reader, extract, need
from claims import addresses, finite, guard, path, reference


def edit(data, at, change=None):
    if change is None:
        change = bytes((data[at] ^ 1,))
    return data[:at]+change+data[at+len(change):]


def controls(items):
    source,trial,confirmation,old,obj,so = items
    verify(*items)
    text, first = extract(obj,False)
    _, second = extract(so,True)
    results = {}

    def reject(name, message, call):
        try:
            call()
        except ValueError as err:
            need(message in str(err), (name,"unexpected rejection",str(err)))
            results[name] = message
            return
        raise ValueError("missed mutation "+name)

    # Change BOTH inputs so equality alone cannot reject these mutations.
    def both(at, change=None):
        return verify(source,trial,confirmation,old,
                      edit(obj,first+at,change),edit(so,second+at,change))

    reject("limit extended", "interval contract holds counterexample",
           lambda: both(ENTRY+3,b"\x10"))
    reject("store one byte too late", "write footprint n=14", lambda: both(FIRST+23))
    reject("scalar data", "scalar table", lambda: both(TABLES[0][0]))
    reject("wrong return register", "instruction at", lambda: both(RETURN+2))
    reject("fallback body", "fallback wrapper differs", lambda: both(0x848))
    reject("object relocation", "relocation in path",
           lambda: extract(edit(obj,0x11c20,pack("<Q",ENTRY)),False))
    reject("DSO relocation", "relocation in path",
           lambda: extract(edit(so,0x3a0,pack("<Q",second+ENTRY)),True))
    reject("wrong source", "source identity", lambda: verify(edit(source,1),*items[1:]))
    reject("changed receipt", "measurement identity",
           lambda: verify(source,edit(trial,1),*items[2:]))
    reject("truncated object","image length",lambda: extract(obj[:-1],False))
    reject("DSO-only change","object and linked bytes disagree",
           lambda: verify(*items[:-1],edit(so,second+ENTRY)))
    reject("outside checked regions","whole object identity",
           lambda: verify(*items[:4],edit(obj,first+0x20),so))

    # Direct model controls exercise the decoder and proof without any hashes.
    def decoded(at, value=None):
        return Reader(edit(text,at,value)).decode()

    for name,at,why in (("guard target",0x6a6,"relative target"),
                        ("carry condition",0x6cd,"instruction at"),
                        ("bad parity branch",0x6fe,"instruction at"),
                        ("RIP scalar",0x706,"relative target"),
                        ("RIP classes",0x720,"relative target"),
                        ("RIP pairs",0x727,"relative target"),
                        ("tree into operand",0x731,"invalid tree target"),
                        ("bad base register",FIRST+3,"instruction at"),
                        ("bad store width",FIRST+19,"instruction at"),
                        ("missing RET",RETURN+3,"instruction at")):
        reject(name,why,lambda: decoded(at))
    reject("seed 3 admitted","interval contract holds counterexample",
           lambda: guard(decoded(0x6b6)))
    reject("parity skipped","read footprint n=1",lambda: path(decoded(0x6fc),1))
    reject("branch threshold","read footprint n=8",lambda: path(decoded(0x72e),8))
    reject("wrong read offset","read footprint n=14",lambda: path(decoded(FIRST+4),14))
    reject("wrong row scale","row addressing counterexample",lambda: addresses(decoded(FIRST+11)))
    reject("odd successor","full return counterexample",lambda: path(decoded(0x71c),1))
    reject("pair successor","full return counterexample",lambda: path(decoded(FIRST+27),14))
    reject("invalid class","class domain",lambda: finite(edit(text,TABLES[1][0],b"\xff")))
    reject("corrupt high byte","pair table",lambda: finite(edit(text,TABLES[2][0]+3)))
    reject("unsupported length","length outside finite model",lambda: Reader(text).decode().trace(16))
    reject("unsupported scalar state","outside scalar domain",lambda: reference(0,3))
    reject("unsupported scalar byte","outside scalar domain",lambda: reference(256,0))
    return dict(rejected=len(results),designated_failures=results,native_image_executed=False)


if __name__ == "__main__":
    print(json.dumps(controls(inputs(arguments(__doc__))),indent=2,sort_keys=True))
