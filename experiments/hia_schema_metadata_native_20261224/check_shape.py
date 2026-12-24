"""Independently prove the exact all-u64 closed metadata tables and composition."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import json,sys
HERE=Path(__file__).resolve().parent
PINS_SHA="c6e9666e097a4e9060a6b366cdbe99a0bf4d16c0bf4b712dc55a54b796f89f73"
SOURCE_SHA="5fcd97ac08de8ab618f047a47388e15c543c0ec7ac109cb9666eedae670e067d"
SCHEMAS=[*(f"hepta.hia.program.v{i}" for i in range(1,10)),*(f"hepta.hia.composite.v{i}" for i in range(1,5))]
FEATURES=["bulk_memory","inplace_memory","byte_swap","offset_copy","range_fill","recursive_chain","parameter_loan_returns","fixed_width_byte_memory"]
EXPORTS=["schema_code","feature_code","schema_kind","composite_core_code","feature_supported","schema_supports_feature","profile_byte_length","profile_word_count","profile_word"]
def sha(b):return sha256(b).hexdigest()
def pack(raw):
    assert 0<len(raw)<=24
    digits=[int.from_bytes(raw[i:i+8].ljust(8,b"\0"),"little") for i in range(0,24,8)]
    return [len(raw),*digits]
def words(raw):return [int.from_bytes(raw[i:i+8].ljust(8,b"\0"),"little") for i in range(0,len(raw),8)]
def reference(root):
    assert sha((root/"hepta/hia_schema.py").read_bytes())==SOURCE_SHA
    sys.path.insert(0,str(root))
    import hepta.hia_schema as original
    assert Path(original.__file__).resolve()==(root/"hepta/hia_schema.py").resolve()
    assert [*original.PRIMITIVE_PROFILES,*original.COMPOSITE_PROFILES]==SCHEMAS
    assert list(original._FEATURE_ORDER)==FEATURES
    rows=[]
    for i,s in enumerate(SCHEMAS,1):
        p=original.profile_for_schema(s).encode("ascii")
        composite=i>=10
        if composite:core=SCHEMAS.index(original.composite_core_schema(s))+1
        else:
            try:original.composite_core_schema(s)
            except KeyError:core=0
            else:raise AssertionError("primitive composite mapping")
        rows.append({"code":i,"name":s,"packed":pack(s.encode("ascii")),"kind":2 if composite else 1,
                     "profile":p.decode("ascii"),"profile_sha256":sha(p),"profile_words":words(p),
                     "composite_core_code":core,"supported_features":[j for j,f in enumerate(FEATURES,1) if original.supports_feature(s,f)]})
    feats=[{"code":i,"name":n,"packed":pack(n.encode("ascii"))} for i,n in enumerate(FEATURES,1)]
    assert [r["composite_core_code"] for r in rows[-4:]]==[6,7,7,8]
    assert [r["supported_features"] for r in rows]==[list(range(1,i)) for i in range(1,10)]+[[]]*4
    assert SCHEMAS.index(original.CANONICAL_CORE_SCHEMA)+1==6
    assert SCHEMAS.index(original.LATEST_CORE_SCHEMA)+1==9
    assert original.LEGACY_COMPOSITE_SCHEMA==SCHEMAS[1]
    return original,rows,feats

def proof(src,rows,feats):
    from hepta.hia_agent_assembly import assemble_program
    checked=assemble_program(src);doc=checked.as_dict()
    assert doc["schema"]=="hepta.hia.program.v8" and doc["module"]=="explicit_schema_metadata_v1"
    assert doc["exports"]==EXPORTS and len(doc["functions"])==len(EXPORTS)
    funcs={f["name"]:f for f in doc["functions"]};assert set(funcs)==set(EXPORTS)
    reports=[]
    def context(name,arity):
        f=funcs[name]
        assert len(f["params"])==arity and all(p["type"]=="u64" for p in f["params"])
        assert f["returns"]==["u64"] and f["effects"]==[] and len(f["blocks"])==1
        block=f["blocks"][0];assert block["id"]==f["entry"] and block["params"]==f["params"]
        return block,[p["name"] for p in f["params"]]
    def take(stream,op,args,typ,attrs):
        o=next(stream)
        assert o["op"]==op and o["args"]==args and o["attrs"]==attrs
        assert len(o["out"])==1 and o["out"][0]["type"]==typ
        return o["out"][0]["name"]
    def literal(stream,value):return take(stream,"const",[],"u64",{"value":value})
    def done(stream,block,value):
        assert next(stream,None) is None and block["term"]=={"op":"ret","values":[value]}
    def table(name,arity,rows):
        block,params=context(name,arity);stream=iter(block["ops"]);value=literal(stream,0)
        keys=set()
        for key,result in rows:
            k=tuple(key)
            assert len(k)==arity and k not in keys and all(type(v) is int and 0<=v<(1<<64) for v in k)
            keys.add(k)
            tests=[]
            for var,expected in zip(params,key):
                c=literal(stream,expected);tests.append(take(stream,"compare.eq",[var,c],"bool",{}))
            condition=tests[0]
            for term in tests[1:]:condition=take(stream,"bool.and",[condition,term],"bool",{})
            val=literal(stream,result)
            value=take(stream,"select",[condition,val,value],"u64",{})
        done(stream,block,value)
        reports.append({"export":name,"u64_arity":arity,"exact_unique_key_tuples":len(keys),
                        "all_other_tuple_result":0,"exact_predicates":"full u64 equality conjunction; disjoint literal rows",
                        "all_u64_domain_proved":True,"operations":len(block["ops"])})
    table("schema_code",4,[(r["packed"],r["code"]) for r in rows])
    table("feature_code",4,[(r["packed"],r["code"]) for r in feats])
    table("schema_kind",1,[([r["code"]],r["kind"]) for r in rows])
    table("composite_core_code",1,[([r["code"]],r["composite_core_code"]) for r in rows if r["composite_core_code"]])
    table("feature_supported",2,[([r["code"],f],1) for r in rows for f in r["supported_features"]])
    block,params=context("schema_supports_feature",8);stream=iter(block["ops"])
    x=take(stream,"call",params[:4],"u64",{"function":"schema_code"})
    y=take(stream,"call",params[4:],"u64",{"function":"feature_code"})
    v=take(stream,"call",[x,y],"u64",{"function":"feature_supported"});done(stream,block,v)
    reports.append({"export":"schema_supports_feature","u64_arity":8,
                    "composition":"exact raw schema and raw feature decoders then exact closed supported table",
                    "all_u64_domain_proved":True,"unknown_or_noncanonical_result":0,"operations":len(block["ops"])})
    table("profile_byte_length",1,[([r["code"]],len(r["profile"].encode("ascii"))) for r in rows])
    table("profile_word_count",1,[([r["code"]],len(r["profile_words"])) for r in rows])
    table("profile_word",2,[([r["code"],i],w) for r in rows for i,w in enumerate(r["profile_words"])])
    return {"schema":"hepta.audit.schema-metadata-source-proof.v1","source_sha256":sha(src),"core_sha256":checked.sha256,
            "source_effects_empty":True,"proof_rows":reports,"all_nine_export_domains_proved":True,
            "profile_bytes":sum(len(r["profile"].encode("ascii")) for r in rows),
            "whole_machine_isa_proved":False,"metadata_grants_admission_authority":False}
def check_all(root):
    original,rows,feats=reference(root.resolve(strict=True))
    raw=(HERE/"pins.json").read_bytes();assert sha(raw)==PINS_SHA
    pins=json.loads(raw);src=(HERE/"metadata.hepta").read_bytes()
    assert pins["original_schema_source_sha256"]==SOURCE_SHA and pins["hia_source_sha256"]==sha(src)
    assert pins["schemas"]==rows and pins["features"]==feats and pins["exports"]==EXPORTS
    assert pins["unknown_sentinel"]==0 and pins["canonical_primitive_code"]==6 and pins["latest_primitive_code"]==9
    assert pins["non_authorizing"] and not pins["legacy_nominal_implicit_dispatch"] and pins["wire_name_max_bytes"]==24
    return proof(src,rows,feats),original,rows,feats,src
if __name__=="__main__":
    report,*_=check_all(Path(sys.argv[1]));print(json.dumps(report,sort_keys=True,indent=2))
