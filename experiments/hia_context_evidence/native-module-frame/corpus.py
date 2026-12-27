"""Unframed source texts plus human-readable module declarations, never a packet input."""
from pathlib import Path
import re
from struct import pack

OUT=16384
TRACE=8208
NAMES=("launch","one","spread","weighted","pricing","six")


def inputs(sources,declarations):
    rows=[]
    def add(name,a,b,d,status=0,*,base=None,out=OUT,trace=TRACE):
        rows.append(dict(name=name,args=[a,b,d,b"\xa5"*out,b"\x5a"*trace],status=status,base=base or name))
    for name,decl in zip(NAMES,declarations.splitlines(keepends=True),strict=True):
        add(name,sources[f"fixtures/{name}.app.hepta"],sources[f"fixtures/{name}.lib.hepta"],decl)
    a,b,d,_,_=rows[3]["args"]
    alias=b"reader_2"
    add("renamed_import",a.replace(b'"use"',b'"'+alias+b'"'),b,d.replace(b"use=",alias+b"="),base="weighted")
    add("tiny_source",a[:33],b,d,10)
    add("short_declaration",a,b,d[:23],10)
    add("oversized_declaration",a,b,d.ljust(577,b" "),10)
    add("image_extent",a,b,d,10,out=OUT-1)
    add("trace_extent",a,b,d,10,trace=TRACE-1)
    add("missing_lf",a,b,d[:-1],11)
    add("extra_suffix",a,b,d+b" ",11)
    add("invalid_separator",a,b,d.replace(b".entry",b".Entry"),11)
    add("bad_identifier",a,b,d.replace(b"use=",b"2se="),11)
    add("nonascii_symbol",a,b,d.replace(b"weighted",b"weighte\xff"),11)
    add("long_identifier",a,b,d.replace(b"use=",b"x"*129+b"="),11)
    add("empty_target",a,b,d.replace(b"lib.",b"."),11)
    add("truncated_long_name",a,b,b"x"*128,11)
    add("wrong_param",a,b,d.replace(b"(u64",b"(u32"),11)
    add("wrong_return",a,b,d.replace(b"->u64",b"->u32"),11)
    add("arity_seven",a,b,d.replace(b"u64)",b"u64,u64,u64,u64,u64)"),11)
    add("header_version",a.replace(b"v8 app",b"v9 app"),b,d,12)
    add("wrong_module",a,b,d.replace(b"lib.",b"other."),12)
    add("bad_header_ending",a,b.replace(b"lib\n",b"lib "),d,12)
    add("caller_frame_overflow",a.ljust(4096,b" "),b,d,13)
    add("provider_frame_overflow",a,b.ljust(4096,b" "),d,13)
    add("local_arity",a,b,d.replace(b",u64)",b")"),3)
    add("invalid_provider",a,b.replace(b"ret(r)",b"ret(unknown)"),d,4)
    # module_frame rejects a same-target import before pair can inspect two objects.
    add("self_import",a,b.replace(b"v8 lib",b"v8 app"),d.replace(b"lib.",b"app."),3)
    add("mismatched_type",a,b.replace(b"b:u64)",b"b:u32)").replace(b"int.add.wrap(p,b)",b"int.add.wrap(p,x)"),d,7)
    return rows


def expected(row,baseline,packet,wire):
    # Independent output oracle ONLY. The actual controller receives no
    # HIAMODC1, HIALNK01, ELF, lengths, extracted offsets or precomputed arity.
    a,b,declaration,out,proof=row["args"]
    if row["status"]:
        return [out,proof],{}
    match=re.fullmatch(rb"([A-Za-z_][A-Za-z0-9_]*)\.entry ([A-Za-z_][A-Za-z0-9_]*)=([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\((u64(?:,u64){0,5})\)->u64\n",declaration)
    if not match:
        raise ValueError("test declaration")
    user,alias,lib,name,signature=[v.decode("ascii") for v in match.groups()]
    params=signature.split(",")
    specs=[(user,[dict(alias=alias,module=lib,symbol=name,params=params,returns=["u64"])],
            [dict(local="entry",symbol="entry")],a),(lib,[],[dict(local=name,symbol=name)],b)]
    x,y=[packet(*values) for values in specs]
    if [x,y]!=[wire(*values) for values in specs]:
        raise ValueError("framing oracle disagreement")
    packet_bytes=pack("<QQ",len(x),len(y))+x+y
    previous=baseline[row["base"]]
    p=bytes.fromhex(previous["packet_hex"])
    image=bytes.fromhex(previous["image_hex"])
    linked=pack("<QQ",len(p),len(image))+p+image
    return [linked+out[len(linked):],packet_bytes+proof[len(packet_bytes):]],{
        "app_frame_bytes":len(x),"lib_frame_bytes":len(y),
        "link_packet_bytes":len(p),"image_bytes":len(image)}
