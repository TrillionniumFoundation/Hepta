"""Frozen inputs and independent Python oracle for a declared value vector."""
from pathlib import Path
from struct import pack,unpack_from
from hashlib import sha256
import sys

ROOT = Path(__file__).resolve().parent
ENTRY_DIR = ROOT.parent/"native-link-entry"
PINS = {
    "binding.py":"29ec8b5b317cce69ea2f7fdcb7ef8b993adf75008045b1141daacaa484defeff",
    "handoff.py":"e5e5c4c521eeee5ea5c96f63bafd07b6bf83ad3e4434729da34bf2c63f615109",
    "entry.json":"ca384a1957d9e796c75e86939d217484e5834b16a8916ab239ef1f5fac547441",
    "review.json":"65a9a44985c240068cdade8a9440428397a4f39e54e3a9b397011006e4517bf5",
    "review.py":"ff5fc6bffa3844f6a8881aca48ad3ff223f68f0a4d4dd0deb55f090b87bfd699",
    "prove.py":"d35d4f902b48fe0fa0101e998e662b9c8537d0d207319a5e40f7a3c4a2dc05d8"}
for name,pin in PINS.items():
    file = ENTRY_DIR/name
    if file.is_symlink() or not file.is_file() or file.stat().st_size>2**20 or sha256(file.read_bytes()).hexdigest()!=pin:
        raise ValueError("frozen entry files differ")
sys.path.insert(0,str(ENTRY_DIR))
from binding import PAIR,PAIRS,bundle,capture,decode,digest,read,require
from review import review
from cases import tests as paired_cases
from audit import manual
INPUTS = {
    "one":[(1<<64)-1],"spread":[1000,123],"weighted":[7,9,13],
    "weighted_alt":[7,9,14],"pricing":[100,6,8,2],"six":[1<<63,3,0,7,11,(1<<64)-1]}
CAP = 24576


def prior():
    result = review(read(ENTRY_DIR/"entry.json",PINS["entry.json"]))
    require(bundle(result)==read(ENTRY_DIR/"review.json",PINS["review.json"]),"predecessor status review")
    names = {r["name"] for r in result["records"] if r["sysv_input_dependent"]}
    require(names==set(INPUTS)-{"weighted_alt"},"all five argument-dependent modules")
    return result


def declare(values):
    require(type(values) is list and 1<=len(values)<=6 and all(type(x) is int and 0<=x<(1<<64) for x in values),
            "one to six explicit u64 inputs")
    return pack("<8sQ",b"HSTART01",len(values))+b"".join(pack("<QQ",1,v) for v in values)+bytes(16*(6-len(values)))


def bound_packet(original,values):
    """Only a comparison oracle. The controller receives original HIAMODC1 and binary values."""
    ns, = unpack_from("<Q",original,40)
    head,source = original[:-ns],original[-ns:]
    params = b",".join(bytes([c])+b":u64" for c in b"xgbcde"[:len(values)])
    header = b"hia-asm.v1 hepta.hia.program.v8 app\nexports(entry)\nfn entry("+params+b") -> (u64) effects() entry(b0)\nblock b0("+params+b")\n"
    require(source.startswith(header),"canonical parameter prologue")
    prefix = header.replace(b"("+params+b")",b"()")
    constants = b"".join(f'  {k}:u64 = const() {{"value":{v}}}\n'.encode()
                         for k,v in zip("xgbcde",values))
    new = prefix+constants+source[len(header):]
    return head[:40]+pack("<Q",len(new))+head[48:]+new


def corpus():
    prior()
    cases = {row["name"]:row for row in paired_cases(capture())}
    results = []
    def add(name,module,values,a,b,plan,status,cap=CAP):
        results.append(dict(name=name,module=module,values=values,
                            arguments=[a,b,plan,b"\xa5"*cap],status=status))
    for name,values in INPUTS.items():
        module = "weighted" if name=="weighted_alt" else name
        a,b = cases[module]["arguments"][:2]
        require(len(values)==PAIRS[module][0],"original entry signature")
        add(name,module,values,a,b,declare(values),0)
    a,b = cases["weighted"]["arguments"][:2]
    good = declare(INPUTS["weighted"])
    def bad(name,code,*,app=a,lib=b,plan=good,cap=CAP):
        add(name,"weighted",None,app,lib,plan,code,cap)
    def edit(src,at,val):
        return src[:at]+pack("<Q",val)+src[at+8:]
    bad("missing_handoff",10,plan=b"")
    bad("truncated_handoff",10,plan=good[:-1])
    bad("out_of_range",10,app=a.ljust(3501,b"\0"))
    bad("short_output",10,cap=CAP-1)
    bad("no_marker",11,plan=edit(good,0,0))
    bad("wrong_count",11,plan=declare([7,9]))
    bad("undeclared_value",11,plan=edit(good,48,0))
    bad("wrong_slot_type",11,plan=edit(good,32,3))
    bad("nonzero_unused",11,plan=edit(good,104,13))
    bad("wrong_import_type",11,app=edit(a,107,3))
    bad("wrong_import_result",11,app=edit(a,99,3))
    bad("wrong_source_type",12,app=a.replace(b"x:u64",b"x:u32"))
    bad("wrong_return_type",12,app=a.replace(b" -> (u64)",b" -> (u32)"))
    bad("source_extent_after_packet",12,app=edit(a,40,len(a)+1))
    bad("source_extent_overflow",12,app=edit(a,40,(1<<64)-1))
    bad("failed_compilation",3,app=cases["local_arity"]["arguments"][0])
    bad("wrong_provider_type",7,lib=cases["same_arity_wrong_type"]["arguments"][1])
    old = cases["cycle"]["arguments"][1]
    bad("reverse_stale_signature",7,lib=old)
    # The new entry takes no parameters. Provide a well-typed reverse edge to that exact ABI.
    updated = old.replace(b"call(x,g,b)",b"call()")
    updated = edit(updated,40,unpack_from("<Q",old,40)[0]-5)
    for at in (91,107,115,123):
        updated = edit(updated,at,0)
    bad("reverse_zero_arg_cycle",8,lib=updated)
    require(len(results)==len({r["name"] for r in results})==25,"fixed suite")
    return results
