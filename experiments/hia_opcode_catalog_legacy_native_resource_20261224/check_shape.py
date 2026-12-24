"""Independent complete source-level proof for the catalog-specific pure word query."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import json,sys

HERE=Path(__file__).resolve().parent
PINS_SHA="736867ac115927eea3fc4199a5d9012169739225f282e00bf56e37c509455a99"
# Separate from the author; this exact catalog input/domain is admitted here.
CATALOGS={
    1 : (18594,"2d3ced5c22eb9cd308b3772cc2592f7e6d573fd3943df4f4521301d9792b8d4e"),
    2 : (19428,"d62520550ce22dcbe0c1d2af070a5434ee187662d53f8bf83ed960a9e580e252"),
    3 : (19890,"13f5a849e1ac663c377142b4a4c48fbac9ca7667e2e4618c1fc3ec3066a27319"),
    4 : (20329,"548994dc7ca792af1c41958cc5cfc3917dbac6f5baff0f533f505dd3e4c8b140"),
    5 : (20860,"82cb79dc7d05c7151c5226a4055319a739d7d9775935ee0aaac93357bc82af78"),
    6 : (21479,"011f6f418093021c415c6f4823bf807d2bd60540df9cdde5e2cb66d528fd3228"),
    7 : (23750,"444b9f7f00fb016cd246bcbce06cc3f9f9f6bef4fa384ab16a55dc9bcba9b07f"),
}
EXPORTS=["opcode_catalog_byte_length","opcode_catalog_word_count","opcode_catalog_word"]
def sha(b):return sha256(b).hexdigest()

def check_chunk(raw,src,module):
    from hepta.hia_agent_assembly import assemble_program
    assert type(raw) is bytes and 0<len(raw)<=8192
    checked=assemble_program(src);doc=checked.as_dict()
    words=[int.from_bytes(raw[i:i+8].ljust(8,b"\0"),"little") for i in range(0,len(raw),8)]
    funcs={f["name"]:f for f in doc["functions"]}
    assert doc["schema"]=="hepta.hia.program.v8" and doc["module"]==module
    assert doc["exports"]==EXPORTS and len(funcs)==len(doc["functions"])
    assert all(f["effects"]==[] and f["returns"]==["u64"] for f in funcs.values())
    def literal(op,value):
        assert op["op"]=="const" and op["args"]==[] and op["attrs"]=={"value":value}
        assert len(op["out"])==1 and op["out"][0]["type"]=="u64"
        return op["out"][0]["name"]
    def typed(op,name,args,out_type,attrs=None):
        assert op["op"]==name and op["args"]==args and op["attrs"]==({} if attrs is None else attrs)
        assert len(op["out"])==1 and op["out"][0]["type"]==out_type
        return op["out"][0]["name"]
    def returned(block,name):
        assert block["term"]=={"op":"ret","values":[name]}
    for name,value in zip(EXPORTS[:2],(len(raw),len(words))):
        f=funcs[name];assert f["params"]==[] and len(f["blocks"])==1
        b=f["blocks"][0];assert b["id"]==f["entry"] and b["params"]==[] and len(b["ops"])==1
        returned(b,literal(b["ops"][0],value))
    f=funcs[EXPORTS[2]];assert len(f["params"])==1 and f["params"][0]["type"]=="u64"
    blocks={b["id"]:b for b in f["blocks"]};assert len(blocks)==len(f["blocks"])
    seen=set();groups=set()
    entry=blocks[f["entry"]];seen.add(entry["id"]);ix=entry["params"][0]["name"]
    assert entry["params"]==f["params"] and len(entry["ops"])==2
    count=literal(entry["ops"][0],len(words));pred=typed(entry["ops"][1],"compare.lt",[ix,count],"bool")
    t=entry["term"];assert t["op"]=="branch" and t["cond"]==pred and t["then"]["args"]==[ix] and t["else"]["args"]==[]
    invalid=blocks[t["else"]["target"]];assert invalid["id"] not in seen
    seen.add(invalid["id"]);assert invalid["params"]==[] and len(invalid["ops"])==1
    returned(invalid,literal(invalid["ops"][0],0))
    def visit(name,lo,hi):
        assert name not in seen and 0<=lo<hi<=len(words)
        seen.add(name);b=blocks[name];assert len(b["params"])==1 and b["params"][0]["type"]=="u64"
        index=b["params"][0]["name"];ops=b["ops"];term=b["term"]
        if term["op"]=="branch":
            assert len(ops)==2 and ops[0]["op"]=="const"
            mid=ops[0]["attrs"]["value"];assert type(mid)is int and lo<mid<hi
            pivot=literal(ops[0],mid);cond=typed(ops[1],"compare.lt",[index,pivot],"bool")
            assert term["cond"]==cond and term["then"]["args"]==term["else"]["args"]==[index]
            return visit(term["then"]["target"],lo,mid)+visit(term["else"]["target"],mid,hi)
        assert len(ops)==1 and ops[0]["op"]=="call"
        group=ops[0]["attrs"]["function"];assert group not in groups and group not in EXPORTS
        groups.add(group);value=typed(ops[0],"call",[index],"u64",{"function":group});returned(b,value)
        g=funcs[group];assert len(g["params"])==1 and g["params"][0]["type"]=="u64" and len(g["blocks"])==1
        gb=g["blocks"][0];assert gb["id"]==g["entry"] and gb["params"]==g["params"]
        gi=gb["params"][0]["name"];ops=gb["ops"];assert len(ops)==1+4*(hi-lo)
        acc=literal(ops[0],0)
        for j in range(lo,hi):
            a=1+4*(j-lo);k=literal(ops[a],j);w=literal(ops[a+1],words[j])
            eq=typed(ops[a+2],"compare.eq",[gi,k],"bool");acc=typed(ops[a+3],"select",[eq,w,acc],"u64")
        returned(gb,acc)
        return [(lo,hi)]
    ranges=visit(t["then"]["target"],0,len(words))
    assert seen==set(blocks) and groups|set(EXPORTS)==set(funcs)
    assert ranges[0][0]==0 and ranges[-1][1]==len(words) and all(a[1]==b[0] for a,b in zip(ranges,ranges[1:]))
    return {"source_sha256":sha(src),"core_sha256":checked.sha256,"chunk_sha256":sha(raw),
            "all_valid_u64_index_intervals":ranges,"invalid_u64_interval":[str(len(words)),str((1<<64)-1)],
            "invalid_result":0,"all_words_bound_by_exact_literals":len(words),"source_effects_empty":True,
            "functions":len(funcs),"blocks":sum(len(f["blocks"]) for f in funcs.values()),
            "operations":sum(len(b["ops"]) for f in funcs.values() for b in f["blocks"]),
            "zero_padding_bytes":len(words)*8-len(raw),"coverage_complete":True,
            "whole_machine_isa_proved":False}

def check_all(root):
    root=root.resolve(strict=True);sys.path.insert(0,str(root))
    # Source identity plus detached metadata and exact independent interval proof.
    pins=(HERE/"pins.json").read_bytes();assert sha(pins)==PINS_SHA
    pin=json.loads(pins);assert pin["schema"]=="hepta.audit.opcode-catalog-legacy-resource-pins.v1"
    assert pin["chunk_bound_bytes"]==8192 and pin["exports"]==EXPORTS
    assert pin["catalogs"]==[{"version":v,"bytes":n,"sha256":h} for v,(n,h) in CATALOGS.items()]
    # Re-execute the actual original CLI independently of the resource author.
    from hepta.cli import _reference_hia_main
    from hepta.hia_opcodes import opcode_catalog,OpcodeRejected,PRIMITIVE_PROFILES,LATEST_CORE_SCHEMA
    from contextlib import redirect_stdout,redirect_stderr
    from io import StringIO
    assert list(PRIMITIVE_PROFILES)==[f"hepta.hia.program.v{v}" for v in range(1,10)]
    assert LATEST_CORE_SCHEMA=="hepta.hia.program.v9"
    def cli(argv):
        out,err=StringIO(),StringIO()
        with redirect_stdout(out),redirect_stderr(err):
            try: rc=_reference_hia_main(argv)
            except SystemExit as e:rc=e.code
        return rc,out.getvalue().encode("utf-8"),err.getvalue()
    refused=[]
    for schema in ("hepta.hia.program.v0","hepta.hia.program.v10","v9",""):
        try:opcode_catalog(schema)
        except OpcodeRejected:pass
        else:raise AssertionError("invalid catalog schema admitted")
        rc,stdout,stderr=cli(["catalog","--schema",schema])
        assert rc==2 and stdout==b"" and "invalid choice" in stderr
        refused.append({"schema":schema,"actual_cli_exit":2,"stdout_bytes":0,"opcode_catalog_refused":True})
    default,default_raw,default_stderr=cli(["catalog"])
    assert default==0 and default_stderr=="" and sha(default_raw)=="42ae385c2ace6422a1d8615f32a4fa1858583288b124bb6b76cbf8326d9a258a"
    rows=[];inputs=[]
    for version,(size,identity) in CATALOGS.items():
        rc,raw,stderr=cli(["catalog","--schema",f"hepta.hia.program.v{version}"])
        assert rc==0 and stderr==""
        assert len(raw)==size and sha(raw)==identity
        slices=[r for r in pin["chunks"] if r["catalog_version"]==version]
        assert len(slices)==(size+8191)//8192
        for index,row in enumerate(slices):
            offset=index*8192;chunk=raw[offset:offset+8192]
            name=f"chunks/catalog-v{version}-{index}.hepta";src=(HERE/name).read_bytes()
            assert row["offset"]==offset and row["source"]==name and row["chunk_bytes"]==len(chunk)
            assert row["chunk_sha256"]==sha(chunk) and row["source_sha256"]==sha(src)
            proof=check_chunk(chunk,src,f"opcode_catalog_v{version}_chunk_{index}")
            assert proof["all_words_bound_by_exact_literals"]==row["word_count"]
            assert len(proof["all_valid_u64_index_intervals"])==row["groups"]
            rows.append({"version":version,"index":index,"offset":offset,**proof})
            inputs.append((version,index,chunk,src))
        assert b"".join(chunk for v,_,chunk,_ in inputs if v==version)==raw
    assert len(rows)==len(pin["chunks"])==21
    return {"schema":"hepta.audit.opcode-catalog-legacy-resource-source-proof.v1","pins_sha256":sha(pins),
            "rows":rows,"all_catalog_bytes_proved":sum(n for n,_ in CATALOGS.values()),
            "all_source_u64_domain_partitioned":True,"actual_cli_default_v9_sha256":sha(default_raw),"actual_invalid_schema_refusals":refused,"production_activated":False},inputs
if __name__=="__main__":
    report,_=check_all(Path(sys.argv[1]));print(json.dumps(report,sort_keys=True,indent=2))
