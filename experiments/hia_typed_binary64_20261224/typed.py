"""Independent, explicitly selected typed HIA-shaped finite f64 profile.

Experimental JSON/source schema only: no ordinary HIA Core/parser registry or
execution authority is changed. Physical adapter is the prior proved bitpattern
ABI, not a general native XMM calling convention.
"""
from __future__ import annotations
from dataclasses import dataclass
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import re
from pathlib import Path
import subprocess

from experiments.hia_binary64_leaf_20261224.emit import emit_object, EXPORT as PHYSICAL_EXPORT, PROFILE as MACHINE_PROFILE
from experiments.hia_binary64_leaf_20261224.verify import prove_text
from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact

SCHEMA="hepta.hia.experimental.fp-scalar-program.v1"
PROFILE="hepta.hia.experimental.fp-scalar.finite-rne-add-status.v1"
MAP_SCHEMA="hepta.hia.experimental.fp-scalar-source-map.v1"
OP="f64.add.rne.finite.status"
ATTRS={"rounding":"rne","nonfinite_input":"status-1-zero-bits",
       "overflow":"ieee-infinity","fp_environment":"private-masked-exceptions-restore-caller"}
IDENT=r"[A-Za-z_][A-Za-z_0-9]{0,31}"
MAX_SOURCE=4096
MAX_CORE=8192

class TypedRejected(ValueError):
    pass

def require(ok,why):
    if not ok:raise TypedRejected("E_HIA_EXPERIMENTAL_FP: "+why)

def wire(data):return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(data):return sha256(data).hexdigest()
def bounded_name(name):
    return type(name) is str and bool(re.fullmatch(IDENT,name))

def program(module,name,a,b,status,result,entry):
    require(all(bounded_name(x) for x in (module,name,a,b,status,result,entry)),"bounded ASCII identifiers required")
    require(len({a,b,status,result})==4,"distinct SSA argument/result names required")
    params=[{"name":a,"type":"f64"},{"name":b,"type":"f64"}]
    return {"schema":SCHEMA,"profile":PROFILE,"module":module,"exports":[name],
        "functions":[{"name":name,"params":params,"returns":["u64","f64"],"effects":[],"entry":entry,
        "blocks":[{"id":entry,"params":params,"ops":[{"op":OP,"args":[a,b],
        "out":[{"name":status,"type":"u64"},{"name":result,"type":"f64"}],"attrs":dict(ATTRS)}],
        "term":{"op":"ret","values":[status,result]}}]}]}

def _unique(pairs):
    out={}
    for key,value in pairs:
        require(key not in out,"duplicate JSON key")
        out[key]=value
    return out

@dataclass(frozen=True)
class TypedProgram:
    canonical_bytes:bytes
    sha256:str
    export:str

def verify_typed(raw,*,profile):
    require(type(profile) is str and profile==PROFILE,"explicit experimental typed profile required")
    require(type(raw) in (bytes,str),"immutable JSON bytes or text required")
    if isinstance(raw,str):
        try:raw=raw.encode("ascii")
        except UnicodeError as exc:raise TypedRejected("E_HIA_EXPERIMENTAL_FP: ASCII canonical JSON required") from exc
    require(0<len(raw)<=MAX_CORE,"bounded typed Core required")
    try:
        d=json.loads(raw.decode("ascii"),object_pairs_hook=_unique,
                     parse_constant=lambda _:require(False,"nonfinite JSON value"))
        require(type(d) is dict and d.get("schema")==SCHEMA and d.get("profile")==PROFILE,"unknown explicit typed schema/profile")
        fn=d["functions"][0]; block=fn["blocks"][0]; op=block["ops"][0]
        expected=program(d["module"],fn["name"],fn["params"][0]["name"],fn["params"][1]["name"],
                         op["out"][0]["name"],op["out"][1]["name"],fn["entry"])
        require(d==expected,"only exact single-block, single finite-RNE f64.add.status operation with typed return admitted")
    except (KeyError,IndexError,TypeError,UnicodeError,json.JSONDecodeError,RecursionError) as exc:
        raise TypedRejected("E_HIA_EXPERIMENTAL_FP: malformed typed Core") from exc
    canonical=wire(expected)
    return TypedProgram(canonical,digest(canonical),fn["name"])

def describe_profile():
    return {"schema":SCHEMA,"selection":PROFILE,"surface":"hia-asm.v2 (dedicated experimental parser only)",
            "types":["f64","u64"],"operations":[OP],"attrs":ATTRS,
            "map_schema":MAP_SCHEMA,"standard_registry_promoted":False,"standard_typed_native_abi":False,
            "physical_adapter":MACHINE_PROFILE,"authority":"DENY_ALL"}

def assemble_typed(source,*,profile):
    """Exact narrow HIA-asm.v2-shaped source, preserving original byte spans."""
    require(type(profile) is str and profile==PROFILE,"explicit experimental typed parser selection required")
    require(type(source) in (bytes,str),"immutable source required")
    if isinstance(source,str):
        try:source=source.encode("ascii")
        except UnicodeError as exc:raise TypedRejected("E_HIA_EXPERIMENTAL_FP: only ASCII source admitted") from exc
    require(0<len(source)<=MAX_SOURCE,"bounded typed source required")
    try:text=source.decode("ascii")
    except UnicodeError as exc:raise TypedRejected("E_HIA_EXPERIMENTAL_FP: only ASCII source admitted") from exc
    require("\r" not in text.replace("\r\n",""),"bare carriage return rejected")
    lines=source.splitlines(keepends=True)
    require(len(lines)==7,"single explicit typed function with one block/op/ret required")
    spans={};values={};offset=0
    patterns=[
        rf"hia-asm\.v2 (?P<schema>{re.escape(SCHEMA)}) (?P<module>{IDENT})",
        rf"exports\((?P<export>{IDENT})\)",
        rf"fn (?P<fn>{IDENT})\((?P<a>{IDENT}):(?P<atype>f64),(?P<b>{IDENT}):(?P<btype>f64)\) -> \((?P<retstatus>u64),(?P<retfp>f64)\) effects\(\) entry\((?P<entry>{IDENT})\)",
        rf"block (?P<block>{IDENT})\(\*\)",
        rf"  (?P<status>{IDENT}):(?P<statustype>u64),(?P<result>{IDENT}):(?P<resulttype>f64) = (?P<opcode>{re.escape(OP)})\((?P<arg0>{IDENT}),(?P<arg1>{IDENT})\)",
        rf"  ret\((?P<out0>{IDENT}),(?P<out1>{IDENT})\)",
        r"end",
    ]
    for no,(raw,pattern) in enumerate(zip(lines,patterns),1):
        ending=2 if raw.endswith(b"\r\n") else 1 if raw.endswith(b"\n") else 0
        require(no==7 or ending>0,"explicit line delimiter required")
        logical=raw[:-ending] if ending else raw
        match=re.fullmatch(pattern,logical.decode("ascii"))
        require(match is not None,f"line {no} outside closed typed HIA syntax")
        for key,value in match.groupdict().items():
            start,end=match.span(key);values[key]=value
            spans[key]={"line":no,"column":start+1,"byte_start":offset+start,"byte_end":offset+end,"lexeme":value}
        offset+=len(raw)
    require(offset==len(source),"complete source extent")
    require(values["export"]==values["fn"] and values["entry"]==values["block"] and
            (values["arg0"],values["arg1"])==(values["a"],values["b"]) and
            (values["out0"],values["out1"])==(values["status"],values["result"]),
            "export/entry/SSA/return binding differs")
    checked=verify_typed(wire(program(values["module"],values["fn"],values["a"],values["b"],
                                   values["status"],values["result"],values["entry"])),profile=profile)
    mapping={"schema":MAP_SCHEMA,"source_sha256":digest(source),"core_sha256":checked.sha256,
             "byte_coordinates":"half-open original ASCII source bytes; line/column 1-based; CRLF retained",
             "standard_source_map":False,"spans":spans}
    for mapped in spans.values():
        require(source[mapped["byte_start"]:mapped["byte_end"]].decode("ascii")==mapped["lexeme"],"exact source-map span mismatch")
    return checked,mapping

# Typed VM: independent rational arithmetic and quantum rounding, no host FP,
# not the prior native experiment's fixed-scale integer oracle.
SIGN=1<<63; MASK=(1<<52)-1; INF=0x7ff<<52
def pow2(exponent):
    return Fraction(1<<exponent) if exponent>=0 else Fraction(1,1<<-exponent)
def nearest_even(value):
    q,r=divmod(value.numerator,value.denominator)
    return q+int(2*r>value.denominator or 2*r==value.denominator and q&1)
def decode_finite(bits):
    exponent=(bits>>52)&0x7ff
    if exponent==0x7ff:return None
    fraction=bits&MASK
    value=Fraction(fraction)*pow2(-1074) if exponent==0 else Fraction((1<<52)|fraction)*pow2(exponent-1023-52)
    return -value if bits&SIGN else value

def vm_binary64(a,b):
    require(type(a) is int and type(b) is int and 0<=a<1<<64 and 0<=b<1<<64,"f64 VM transports exact unsigned binary64 encodings")
    x,y=decode_finite(a),decode_finite(b)
    if x is None or y is None:return {"status":1,"bits":0}
    value=x+y
    if not value:return {"status":0,"bits":SIGN if a==b==SIGN else 0}
    sign=SIGN if value<0 else 0
    value=abs(value)
    if value<pow2(-1022):
        return {"status":0,"bits":sign|nearest_even(value/pow2(-1074))}
    exponent=value.numerator.bit_length()-value.denominator.bit_length()
    if value<pow2(exponent):exponent-=1
    mantissa=nearest_even(value/pow2(exponent-52))
    if mantissa==1<<53:mantissa>>=1;exponent+=1
    if exponent>1023:return {"status":0,"bits":sign|INF}
    return {"status":0,"bits":sign|((exponent+1023)<<52)|(mantissa&MASK)}

def execute_typed(checked,export,arguments,*,profile):
    require(type(checked) is TypedProgram and type(export) is str and export==checked.export,"exact admitted typed export required")
    verified=verify_typed(checked.canonical_bytes,profile=profile)
    require(verified==checked,"typed Core identity mismatch")
    require(type(arguments) in (list,tuple) and len(arguments)==2,"two f64 bitpattern arguments required")
    return vm_binary64(*arguments)

def _adapter_receipt(checked,mapping,bound,proof,query_sha):
    return {"schema":"hepta.hia.experimental.fp-scalar-adapter-receipt.v1","profile":PROFILE,"typed_core_sha256":checked.sha256,
             "source_sha256":mapping["source_sha256"],"typed_export":checked.export,
             "machine_profile":MACHINE_PROFILE,"physical_export":PHYSICAL_EXPORT,
             "argument_mapping":[{"typed":"f64","physical":"u64 binary64 bits","register":"rdi"},
                                 {"typed":"f64","physical":"u64 binary64 bits","register":"rsi"}],
             "result_mapping":[{"typed":"u64 status","physical":"u64","register":"rax"},
                               {"typed":"f64 result","physical":"u64 binary64 bits","register":"rdx"}],
             "standard_typed_native_abi":False,"standard_core_registry_promoted":False,
             "logical_fp_environment":"private masked RNE and caller environment restored",
             "binding":bound["binding"],"machine_semantics":proof,"proof_queries_sha256":query_sha,
             "authority":"DENY_ALL","production_activation":False}


def admit_typed_artifact(source,output,*,profile,adapter):
    """Read exact retained experimental artifacts and freshly verify before use."""
    require(type(adapter) is str and adapter==MACHINE_PROFILE,"explicit physical adapter required")
    checked,mapping=assemble_typed(source,profile=profile)
    root=Path(output)
    def read(name):
        path=root/name
        require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=1024*1024,
                "bounded regular typed artifact required")
        data=path.read_bytes()
        require(len(data)==path.stat().st_size,"partial typed artifact read")
        return data
    require(read("canonical-core.json")==checked.canonical_bytes and read("source-map.json")==wire(mapping),
            "typed source/Core/map custody mismatch")
    raw=read("adapter-receipt.json")
    try: receipt=json.loads(raw,object_pairs_hook=_unique)
    except (ValueError,UnicodeError) as exc:raise TypedRejected("E_HIA_EXPERIMENTAL_FP: invalid adapter receipt") from exc
    require(type(receipt) is dict and wire(receipt)==raw,"canonical adapter receipt required")
    obj,image=read("typed.o"),read("typed.so")
    bound=bind_scalar_leaf_artifact(obj,image,PHYSICAL_EXPORT)
    # Fresh independent decoding and proof over actual loaded text; query
    # internal solver names need not be byte-identical across processes.
    fresh=prove_text(bound["text"])
    claimed=receipt.get("machine_semantics")
    def proof_shape(value):
        require(type(value) is dict and type(value.get("paths")) is list and len(value["paths"])==3 and
                type(value.get("return_partition")) is dict,"invalid retained proof shape")
        copy=deepcopy(value)
        for row in [*copy["paths"],copy["return_partition"]]:
            require(type(row) is dict and type(row.get("query_sha256")) is str and
                    bool(re.fullmatch("[0-9a-f]{64}",row["query_sha256"])),"invalid proof query identity")
            del row["query_sha256"]
        return copy
    require(proof_shape(claimed)==proof_shape(fresh),"retained machine proof scope disagrees with fresh actual proof")
    queries=read("proof-queries.json")
    try: archived=json.loads(queries,object_pairs_hook=_unique)
    except (ValueError,UnicodeError) as exc:raise TypedRejected("E_HIA_EXPERIMENTAL_FP: invalid retained proof queries") from exc
    require(type(archived) is list and len(archived)==4 and wire(archived)==queries,
            "complete canonical proof query custody required")
    for index,(row,query) in enumerate(zip([*claimed["paths"],claimed["return_partition"]],archived)):
        require(type(query) is dict and type(query.get("smt2")) is str and
                digest(query["smt2"].encode())==row["query_sha256"],"retained actual proof query digest differs")
        if index<3:
            require(set(query)=={"ret_offset","adds","smt2"} and query["ret_offset"]==row["ret_offset"] and
                    query["adds"]==row["adds"],"retained proof path identity differs")
        else:
            require(set(query)=={"kind","smt2"} and query["kind"]=="return_partition_completeness",
                    "retained return partition identity differs")
    require(receipt==_adapter_receipt(checked,mapping,bound,claimed,digest(queries)),
            "exact typed source/receipt/physical adapter binding differs")
    return checked,mapping,image,fresh


def compile_typed(source,output,*,profile,adapter):
    """Explicit typed source -> checked physical bitpattern leaf (not default)."""
    require(type(adapter) is str and adapter==MACHINE_PROFILE,"explicit reviewed physical bitpattern adapter required")
    checked,mapping=assemble_typed(source,profile=profile)
    out=Path(output);require(not out.exists(),"fresh output directory required")
    out.mkdir(parents=True)
    obj=emit_object();(out/"typed.o").write_bytes(obj)
    subprocess.run(["ld","-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now",
                    "--build-id=none","--hash-style=both",str(out/"typed.o"),"-o",str(out/"typed.so")],
                   check=True,timeout=20,capture_output=True)
    image=(out/"typed.so").read_bytes()
    bound=bind_scalar_leaf_artifact(obj,image,PHYSICAL_EXPORT)
    query_records=[]
    proof=prove_text(bound["text"],query_records=query_records)
    queries=wire(query_records)
    receipt=_adapter_receipt(checked,mapping,bound,proof,digest(queries))
    (out/"proof-queries.json").write_bytes(queries)
    (out/"canonical-core.json").write_bytes(checked.canonical_bytes)
    (out/"source-map.json").write_bytes(wire(mapping))
    (out/"adapter-receipt.json").write_bytes(wire(receipt))
    return checked,mapping,receipt
