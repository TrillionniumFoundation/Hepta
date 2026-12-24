"""Exact alpha-equivalent pure terminal block merging for f112/f113 only."""
import argparse,copy,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compose_candidate import bodies,diff,dependency,module,sha,require,write,SOURCE_PIN,GENERATOR_PIN,DEPS
COMPOSED_SOURCE="3fc9541e3c24e976cbdb4cde57bf3306d4138779e827ad6e368fe65b25741438"
COMPOSED_AUTHOR="a50c7561f7a4c1f0f24a411595fc80964ee1878e5f97c3aef3d436206d56b7cd"
COMPOSED_GENERATION="147ab7081267bf1a2ed4050f5444cecd6636bce515e9caecf1293dba93814246"
def shape(raw):
    return {"functions":len(re.findall(rb"(?m)^fn ",raw)),"blocks":len(re.findall(rb"(?m)^block ",raw)),
            "operations":len(re.findall(rb"(?m)^  (?:v[0-9]+:[^=]+|_) = ",raw))}
def segments(function):
    matches=list(re.finditer(rb"(?m)^block ([a-zA-Z0-9_]+)\(([^\n]*)\)\n",function))
    require(matches and function.endswith(b"end\n"),"function block segmentation")
    header=function[:matches[0].start()];result=[]
    for i,m in enumerate(matches):
        stop=matches[i+1].start() if i+1<len(matches) else len(function)-4
        params=[]
        for pair in m.group(2).split(b","):
            if not pair:continue
            v,t=pair.split(b":");params.append((v,t))
        body=function[m.end():stop]
        result.append((m.group(1),tuple(params),function[m.start():m.end()],body))
    require(header+b"".join(h+b for _,_,h,b in result)+b"end\n"==function,"exact function segmented bytes")
    return header,result
def terminal_key(params,body):
    m=re.fullmatch(rb'  (v[0-9]+):u64 = const\(\) \{"value":([01])\}\n  ret\(\1\)\n',body)
    types=tuple(t for _,t in params)
    if m:return (types,"const-u64",int(m.group(2)))
    m=re.fullmatch(rb'  ret\((v[0-9]+)\)\n',body)
    if m:
        matches=[i for i,(v,t) in enumerate(params) if v==m.group(1) and t==b"u64"]
        if len(matches)==1:return (types,"ret-param",matches[0])
    return None
def compact_body(function):
    header,blocks=segments(function);representatives={};redirect={};keys={}
    entry=re.search(rb" entry\(([A-Za-z0-9_]+)\)\n",header).group(1)
    for name,params,h,body in blocks:
        key=terminal_key(params,body)
        if key is None:continue
        require(name!=entry,"non-entry terminals only")
        keys[name]=key
        if key in representatives:redirect[name]=representatives[key]
        else:representatives[key]=name
    changes=[];out=[]
    for name,params,h,body in blocks:
        if name in redirect:
            require(keys[name]==keys[redirect[name]],"exact alpha-equivalent terminal classification")
            continue
        lines=body.splitlines(keepends=True);new=[]
        for line in lines:
            if line.startswith((b"  branch ",b"  jump ")):
                def replace(m):
                    target=m.group(1)
                    if target not in redirect:return m.group(0)
                    changes.append({"from_block":name.decode(),"old_target":target.decode(),"new_target":redirect[target].decode(),
                                    "argument_vector":m.group(2).decode()})
                    return redirect[target]+m.group(2)
                # Entire argument tuple retained literally, only target label changes.
                line=re.sub(rb"\b([A-Za-z0-9_]+)(\([^()]*\))",replace,line)
            new.append(line)
        out.append(h+b"".join(new))
    require(set(redirect).issubset({c["old_target"].encode() for c in changes}),"every removed terminal had redirected predecessor")
    result=header+b"".join(out)+b"end\n"
    return result,{"removed_blocks":{k.decode():v.decode() for k,v in redirect.items()},
        "terminal_keys":{k.decode():{"parameter_types":[t.decode() for t in key[0]],"kind":key[1],"value_or_parameter_index":key[2]} for k,key in keys.items()},
        "redirected_predecessor_edges":changes,
        "original_block_count":len(blocks),"compacted_block_count":len(blocks)-len(redirect)}
def compact_source(original_composed):
    a=bodies(original_composed);result=original_composed;reports={}
    for name,expected in (("f112",9),("f113",3)):
        new,rep=compact_body(a[name]);require(len(rep["removed_blocks"])==expected,"exact pure terminal reduction")
        require(result.count(a[name])==1,"unique function body")
        result=result.replace(a[name],new,1);reports[name]=rep
    require(diff(original_composed,result)==["f112","f113"],"only two compacted prior functions")
    require(shape(original_composed)=={"functions":126,"blocks":1547,"operations":8155},"exact precompaction shape")
    require(shape(result)=={"functions":126,"blocks":1535,"operations":8146},"exact capacity-respecting shape")
    return result,reports
def verify_program_delta(a,b,reports):
    # Independently compare the full verified Core dictionaries, not just
    # text replacements: exact original ops/params and terms except target.
    expected=copy.deepcopy(a)
    for fn in expected["functions"]:
        name=fn["name"]
        if name not in reports:continue
        redirect=reports[name]["removed_blocks"]
        fn["blocks"]=[x for x in fn["blocks"] if x["id"] not in redirect]
        for block in fn["blocks"]:
            t=block["term"]
            if t["op"]=="jump":
                t["target"]=redirect.get(t["target"],t["target"])
            elif t["op"]=="branch":
                for arm in ("then","else"):t[arm]["target"]=redirect.get(t[arm]["target"],t[arm]["target"])
            else:require(t["op"] in ("ret","trap"),("unexpected original term",t["op"]))
    require(expected==b,"independent entire verified Core dictionary differs only by pure terminal removal/edge target redirects")
def generate(root,u,p,prior,out):
    sys.path.insert(0,str(root))
    import tools.generate_hia_selfhost as base
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    original=(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    require(sha(original)==SOURCE_PIN and sha((root/"tools/generate_hia_selfhost.py").read_bytes())==GENERATOR_PIN,"original source pins")
    require(sha((prior/"compose_candidate.py").read_bytes())==COMPOSED_AUTHOR and sha((prior/"generation.json").read_bytes())==COMPOSED_GENERATION,"exact #1802 composer evidence")
    old=(prior/"selfhost_lookup_composed_f112_f113.hepta").read_bytes()
    require(sha(old)==COMPOSED_SOURCE,"exact #1802 overcap candidate source")
    su=dependency(u,"unroll","source").read_bytes();sp=dependency(p,"prefilter","source").read_bytes()
    require(diff(original,old)==["f112","f113"] and bodies(old)["f112"]==bodies(su)["f112"] and bodies(old)["f113"]==bodies(sp)["f113"],"exact independent prior bodies")
    for kind,d in (("unroll",u),("prefilter",p)):
        for role in ("source","author","qualifier","proof","correctness"):dependency(d,kind,role)
    require(render_assembly(base.document()[0]).encode()==original,"original default author exact render")
    result,rep=compact_source(old)
    verify_program_delta(assemble_program(old).as_dict(),assemble_program(result).as_dict(),rep)
    require(diff(original,result)==["f112","f113"],"only original f112/f113 changed")
    ua=module(u,"unroll","author");pa=module(p,"prefilter","author")
    fixtures={"old_f112_fixture.hepta":ua.assemble_fixture(original),"combined_f112_fixture.hepta":ua.assemble_fixture(result),
              "old_f113_fixture.hepta":pa.assemble_fixture(original),"combined_f113_fixture.hepta":pa.assemble_fixture(result)}
    require(sha(fixtures["old_f112_fixture.hepta"])=="f106260bdc3feffdeac3f342cb315af4b126251e3e01f80c87977fe5ec1d0c93" and
            sha(fixtures["old_f113_fixture.hepta"])=="b86b9ac975487bb6e990cf8f799fe67d94a0240357b6e0e07d90592a563410d4","original standalone helper bytes unchanged")
    require(render_assembly(base.document()[0]).encode()==original,"original default author remains exact")
    out.mkdir(mode=0o700)
    write(out/"selfhost_lookup_composed_f112_f113.hepta",result)
    for name,data in fixtures.items():write(out/name,data)
    report={"original_source_sha256":sha(original),"generator_sha256":GENERATOR_PIN,"combined_source_sha256":sha(result),"overcap_original_composed_sha256":sha(old),
        "only_changed_functions":["f112","f113"],"prior_exact_dependencies":DEPS,"source_function_count":126,"original_composed_shape":shape(old),"compacted_shape":shape(result),
        "fixture_sha256":{k:sha(v) for k,v in fixtures.items()},"default_author_unchanged":True,"compaction":rep,
        "proof":"Each removed terminal has the identical ordered parameter types and identical alpha-normalized const-u64 return or returned parameter index as its retained representative, no calls/memory effects/traps or outgoing edges. Every preceding branch/jump condition, incoming argument tuple and effectful op is unchanged; only terminal target labels redirect. Therefore equal actual argument bindings return identical scalar and leave all buffers and trap behavior unchanged. Paths not reaching removed terminal remain exact. The independent complete verified Core dictionary comparison proves no other transformations. Original f112/f113 prior behavioral proofs compose unchanged; native fixed-point/cap/full equality remain separate actual checks.","authority":"DENY_ALL"}
    write(out/"generation.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","unroll","prefilter","prior","output"):p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--explicit-compact",action="store_true",required=True);a=p.parse_args()
    generate(a.root.resolve(),a.unroll.resolve(),a.prefilter.resolve(),a.prior.resolve(),a.output.resolve())
