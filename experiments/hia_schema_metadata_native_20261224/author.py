"""Author source-bound, nonauthorizing pure scalar HIA schema metadata."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,json,sys

HERE=Path(__file__).resolve().parent
SCHEMA_SOURCE_SHA="5fcd97ac08de8ab618f047a47388e15c543c0ec7ac109cb9666eedae670e067d"
EXPORTS=["schema_code","feature_code","schema_kind","composite_core_code","feature_supported",
         "schema_supports_feature","profile_byte_length","profile_word_count","profile_word"]
def sha(raw):return sha256(raw).hexdigest()
def require(v,msg):
    if not v:raise ValueError(msg)
def packed(text):
    raw=text.encode("ascii");require(0<len(raw)<=24,"bounded exact ASCII metadata name")
    raw24=raw.ljust(24,b"\0")
    return [len(raw)]+[int.from_bytes(raw24[i:i+8],"little") for i in range(0,24,8)]
def words(raw):return [int.from_bytes(raw[i:i+8].ljust(8,b"\0"),"little") for i in range(0,len(raw),8)]
def metadata(root):
    source=(root/"hepta/hia_schema.py").read_bytes()
    require(sha(source)==SCHEMA_SOURCE_SHA,"exact original schema module required")
    sys.path.insert(0,str(root))
    import hepta.hia_schema as original
    require(Path(original.__file__).resolve()==(root/"hepta/hia_schema.py").resolve(),"original schema import location differs")
    names=[*original.PRIMITIVE_PROFILES,*original.COMPOSITE_PROFILES]
    features=list(original._FEATURE_ORDER)
    require(len(names)==13 and len(features)==8 and len(set(names))==13 and len(set(features))==8,"exact original metadata extent")
    schemas=[]
    for code,name in enumerate(names,1):
        p=original.profile_for_schema(name)
        primitive=name in original.PRIMITIVE_PROFILES
        core=0 if primitive else names.index(original.composite_core_schema(name))+1
        schemas.append({"code":code,"name":name,"packed":packed(name),"kind":1 if primitive else 2,
            "profile":p,"profile_sha256":sha(p.encode("ascii")),"profile_words":words(p.encode("ascii")),
            "composite_core_code":core,"supported_features":[i for i,f in enumerate(features,1) if original.supports_feature(name,f)]})
    return {"schema":"hepta.audit.native-schema-metadata-pins.v1","original_schema_source_sha256":sha(source),
            "schemas":schemas,"features":[{"code":i,"name":n,"packed":packed(n)} for i,n in enumerate(features,1)],
            "unknown_sentinel":0,"canonical_primitive_code":names.index(original.CANONICAL_CORE_SCHEMA)+1,
            "latest_primitive_code":names.index(original.LATEST_CORE_SCHEMA)+1,
            "legacy_nominal_implicit_dispatch":False,"wire_name_max_bytes":24,"wire_padding":"zero to three little-endian u64 words",
            "non_authorizing":True,"exports":EXPORTS}
class Builder:
    def __init__(self,name,args):
        self.args=args;self.lines=[f"fn {name}("+",".join(x+":u64" for x in args)+") -> (u64) effects() entry(entry)",
                                  "block entry("+",".join(x+":u64" for x in args)+")"]
        self.serial=0
    def op(self,typ,op,args=(),attrs=None):
        self.serial+=1;x=f"x{self.serial}"
        self.lines.append(f"  {x}:{typ} = {op}("+",".join(args)+")"+(" "+json.dumps(attrs,separators=(",",":")) if attrs is not None else ""))
        return x
    def literal(self,v):return self.op("u64","const",attrs={"value":v})
    def call(self,name,args):return self.op("u64","call",args,{"function":name})
    def table(self,rows):
        value=self.literal(0)
        for key,result in rows:
            require(len(key)==len(self.args),"table key width")
            tests=[self.op("bool","compare.eq",[var,self.literal(k)]) for var,k in zip(self.args,key)]
            cond=tests[0]
            for step in tests[1:]:cond=self.op("bool","bool.and",[cond,step])
            value=self.op("u64","select",[cond,self.literal(result),value])
        return value
    def finish(self,value):
        return self.lines+[f"  ret({value})","end"]
def generate(meta):
    out=["hia-asm.v1 hepta.hia.program.v8 explicit_schema_metadata_v1","exports("+",".join(EXPORTS)+")"]
    schemas=meta["schemas"];features=meta["features"]
    def table(name,args,rows):
        b=Builder(name,args);out.extend(b.finish(b.table(rows)))
    wire=["n","w0","w1","w2"]
    table("schema_code",wire,[(r["packed"],r["code"]) for r in schemas])
    table("feature_code",wire,[(r["packed"],r["code"]) for r in features])
    table("schema_kind",["code"],[([r["code"]],r["kind"]) for r in schemas])
    table("composite_core_code",["code"],[([r["code"]],r["composite_core_code"]) for r in schemas if r["composite_core_code"]])
    table("feature_supported",["code","fcode"],[([r["code"],f],1) for r in schemas for f in r["supported_features"]])
    b=Builder("schema_supports_feature",wire+["fnlen","fw0","fw1","fw2"])
    x=b.call("schema_code",wire);y=b.call("feature_code",["fnlen","fw0","fw1","fw2"])
    out.extend(b.finish(b.call("feature_supported",[x,y])))
    table("profile_byte_length",["code"],[([r["code"]],len(r["profile"].encode("ascii"))) for r in schemas])
    table("profile_word_count",["code"],[([r["code"]],len(r["profile_words"])) for r in schemas])
    table("profile_word",["code","index"],[([r["code"],i],w) for r in schemas for i,w in enumerate(r["profile_words"])])
    return ("\n".join(out)+"\n").encode()
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--source-root",type=Path,required=True);a.add_argument("--check",action="store_true");n=a.parse_args()
    meta=metadata(n.source_root.resolve(strict=True));src=generate(meta);meta["hia_source_sha256"]=sha(src)
    files={"metadata.hepta":src,"pins.json":(json.dumps(meta,indent=2,sort_keys=True)+"\n").encode()}
    for name,raw in files.items():
        p=HERE/name
        if n.check:require(p.read_bytes()==raw,"metadata author output drift")
        else:
            with p.open("xb") as out:out.write(raw)
    print(json.dumps({"source_sha256":sha(src),"pins_sha256":sha(files["pins.json"]),"source_bytes":len(src)},sort_keys=True))
if __name__=="__main__":main()
