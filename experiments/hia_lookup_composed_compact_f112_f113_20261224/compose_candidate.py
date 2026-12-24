"""Compose exact independently verified optional f112 and f113 HIA bodies only."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
SOURCE_PIN="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
GENERATOR_PIN="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
DEPS={
 "unroll":{
    "source":("selfhost_same_identifier_unroll4_f112.hepta","aca99192705e103fb1f4c34b19f7f18a8e9950e697d5ebe7ed7a8f2a22c8e8f7"),
    "author":("author_candidate.py","00edcf798a687da1ff4a83d5d5b5e3c257d6ad61e52c8468070ca6a7d38246aa"),
    "qualifier":("qualify_identifier.py","669661f4d4202730726cf65db87416a8bc82f3931a5afbd9086c903d4a38e5fc"),
    "proof":("proof.json","5bc7d30d619adaf35fd6cdf49c7ed2eeb3a1d607c278df1322817a238ed61594"),
    "correctness":("observed_correctness.json","7fff313def03438a092f308b922cc9ba4f2e45d7afffc88e08da3f476b969ca2")},
 "prefilter":{
    "source":("selfhost_lookup_identifier_prefilter_f113.hepta","3934dac38bfa95a4f76b6fb95537dc69b1e2f51ca7cf4205d4aa94fdbc21732d"),
    "author":("author_candidate.py","fae76b47c572d5c822f0deebccaf7ce77ef10345316adb5f1403da8b9c890d27"),
    "qualifier":("qualify_lookup.py","005c6ee7ff6bb86c58d670499c46d24abce89ebf529d2d2f9752682a0b83d6d4"),
    "proof":("proof.json","0d81519b674b4ba91637ffe14f9185e08ce1f7902100778e4b52826c9a53c6e9"),
    "correctness":("observed_correctness.json","e8f60575131c35003377a182a100ed572b90be0281c409ccd20c30bb2c408204")}}
def sha(x):return hashlib.sha256(x).hexdigest()
def require(x,m):
    if not x:raise ValueError(m)
def write(p,x):
    with p.open("xb") as f:f.write(x)
def dependency(d,kind,role):
    name,pin=DEPS[kind][role];p=d/name
    require(sha(p.read_bytes())==pin,("exact prior dependency",kind,role))
    return p
def module(d,kind,role):
    p=dependency(d,kind,role);spec=importlib.util.spec_from_file_location("prior_"+kind+"_"+role,p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def bodies(raw):
    hits=list(re.finditer(rb"(?ms)^fn (f[0-9]+)\(.*?^end\n",raw))
    result={m.group(1).decode():m.group(0) for m in hits}
    require(len(hits)==len(result)==126,"exact 126 distinct function bodies")
    return result
def diff(old,new):
    a,b=bodies(old),bodies(new);require(list(a)==list(b),"exact function ordering")
    return [k for k in a if a[k]!=b[k]]
def generate(root,u,p,out):
    sys.path.insert(0,str(root))
    import tools.generate_hia_selfhost as base
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    original=(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    require(sha(original)==SOURCE_PIN and sha((root/"tools/generate_hia_selfhost.py").read_bytes())==GENERATOR_PIN,"original pins")
    require(render_assembly(base.document()[0]).encode()==original,"original default source authored exactly")
    raw_u=dependency(u,"unroll","source").read_bytes();raw_p=dependency(p,"prefilter","source").read_bytes()
    require(diff(original,raw_u)==["f112"] and diff(original,raw_p)==["f113"],"single exact prior changes only")
    a,b,c=map(bodies,(original,raw_u,raw_p))
    result=original
    for key,new in (("f112",b["f112"]),("f113",c["f113"])):
        require(result.count(a[key])==1,"unique pinned body splice")
        result=result.replace(a[key],new,1)
    require(diff(original,result)==["f112","f113"] and bodies(result)["f112"]==b["f112"] and bodies(result)["f113"]==c["f113"],"exact prior function bytes compose")
    for raw in (original,raw_u,raw_p,result):assemble_program(raw)
    for kind,d in (("unroll",u),("prefilter",p)):
        require(json.loads(dependency(d,kind,"proof").read_bytes())["status"]=="PASS","prior proof PASS")
        q=json.loads(dependency(d,kind,"correctness").read_bytes())
        require(q["status"]=="FINITE_EXPLICIT_CORRECTNESS_PASS" and q["all_full_output_workspace_bytes_equal"] and not q["default_route_changed"],"prior exact correctness PASS")
    ua=module(u,"unroll","author");pa=module(p,"prefilter","author")
    fixtures={"old_f112_fixture.hepta":ua.assemble_fixture(original),"combined_f112_fixture.hepta":ua.assemble_fixture(result),
              "old_f113_fixture.hepta":pa.assemble_fixture(original),"combined_f113_fixture.hepta":pa.assemble_fixture(result)}
    require(sha(fixtures["old_f112_fixture.hepta"])=="f106260bdc3feffdeac3f342cb315af4b126251e3e01f80c87977fe5ec1d0c93" and
            sha(fixtures["old_f113_fixture.hepta"])=="b86b9ac975487bb6e990cf8f799fe67d94a0240357b6e0e07d90592a563410d4","exact prior standalone fixture extraction")
    require(sha(fixtures["combined_f112_fixture.hepta"])=="58c666b26a356514171834319941277a63c712f35b434adefe9f4e927680050a","combined f112 exact independent prior improved fixture")
    require(render_assembly(base.document()[0]).encode()==original,"default author after composition unaffected")
    out.mkdir(mode=0o700)
    write(out/"selfhost_lookup_composed_f112_f113.hepta",result)
    for name,data in fixtures.items():write(out/name,data)
    report={"original_source_sha256":sha(original),"generator_sha256":GENERATOR_PIN,"combined_source_sha256":sha(result),"only_changed_functions":["f112","f113"],
            "prior_exact_source_pins":{k:DEPS[k]["source"][1] for k in DEPS},"prior_exact_dependencies":DEPS,"source_function_count":126,
            "fixture_sha256":{k:sha(v) for k,v in fixtures.items()},"default_author_unchanged":True,
            "composition_proof":"f112 independent proof preserves exact byte-pair effect sequence, terminal result/trap and no writes over any admitted original arguments. f113 independent proof permits every original exact-helper outcome: identical complete-hash matches reach identical f112 call with same inputs, low-byte misses can skip only proven-valid immutable full-hash reads, malformed fallback uses same original loop. Thus substituting the equivalent f112 body into both f113 paths preserves all exact helper outcome and first trap/earliest-hit invariants by induction on i. No prior gains are added or assumed; actual combined fixtures and recurrence needed.",
            "authority":"DENY_ALL"}
    write(out/"generation.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","unroll","prefilter","output"):p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--explicit-combined",action="store_true",required=True);a=p.parse_args()
    generate(a.root.resolve(),a.unroll.resolve(),a.prefilter.resolve(),a.output.resolve())
