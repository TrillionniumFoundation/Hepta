"""Only two text buffers and two empty output extents enter the controller."""
NAMES=("launch","one","spread","weighted","pricing","six")


def samples(data):
    rows=[]
    def add(name,a,b,status=0,*,base=None,out=16384,trace=8208):
        rows.append(dict(name=name,base=base or name,args=[a,b,b"\xa5"*out,b"\x5a"*trace],status=status))
    for name in NAMES:
        add(name,data[f"fixtures/{name}.app.hepta"],data[f"fixtures/{name}.lib.hepta"])
    a,b=rows[0]["args"][:2]
    first,body=a.split(b"\n",1)
    add("comments",first+b"\n"+body.replace(b"const 30",b"const 30 # fee").replace(b"\n",b"\r\n"),
        b.replace(b"const 5",b"const 5 # "+"数字".encode()).rstrip(b"\n"),base="launch")
    add("alias",a.replace(b"use=",b"reader_2=").replace(b"call use(",b"call reader_2("),b,base="launch")
    add("tiny",a[:15],b,20)
    add("oversize",a.ljust(4097),b,20)
    add("proof_extent",a,b,20,trace=8207)
    add("declaration_missing",body,b,21)
    add("declaration_too_long",b"#module "+b"a"*576+b"\n"+body,b,21)
    add("v1_caller",a.replace(b"asm.v2",b"asm.v1"),b,21)
    add("v1_provider",a,b.replace(b"asm.v2",b"asm.v1"),21)
    add("bad_literal",a.replace(b"const 30",b"const 030"),b,22)
    add("expansion_overflow",a.replace(b"  ret(r)",b"  x:u64 = const 0\n"*195+b"  ret(r)"),b,22)
    add("bad_utf8",a,b.replace(b"const 5",b"const 5 # \xff"),23)
    add("wrong_entry_block",a,b.replace(b"block b0(*)",b"block wrong(*)"),23)
    add("wrong_decl_type",a.replace(b"(u64)->u64",b"(u32)->u64"),b,11)
    add("module_binding",a,b.replace(b"v8 lib",b"v8 LIB"),12)
    add("different_core",a,b.replace(b"program.v8",b"program.v9"),12)
    add("wrong_call_arity",a.replace(b"call use(x)",b"call use(x,x)"),b,3)
    add("invalid_provider",a,b.replace(b"ret(r)",b"ret(unknown)"),4)
    add("signature_mismatch",a,b.replace(b"x:u64)",b"x:u32)").replace(b"int.add.wrap(v,x)",b"int.add.wrap(v,v)"),7)
    return rows


def unframed_reference(case,pair_sources,declarations):
    # Oracle only, based on the previously published v1 examples. Never
    # construct frontend inputs from this data. Do not synthesize an import body.
    key=case["base"]
    def read(side):
        raw=pair_sources[f"fixtures/{key}.{side}.hepta"]
        return b"\n".join(line.lstrip() for line in raw.splitlines())+b"\n"
    a,b=read("app"),read("lib")
    d=declarations.splitlines(keepends=True)[NAMES.index(key)]
    if case["name"]=="alias":
        a=a.replace(b'"use"',b'"reader_2"')
        d=d.replace(b"use=",b"reader_2=")
    return [a,b,d,*case["args"][2:]]
