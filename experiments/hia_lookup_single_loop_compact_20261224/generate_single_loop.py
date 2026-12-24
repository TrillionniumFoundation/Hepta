"""Truthful optional generator author and independent unchanged original AST controls."""
import argparse,ast,copy,hashlib,importlib.util,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ORIGINAL_SOURCE="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
ORIGINAL_GENERATOR="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
PRIOR_COMPACT_SOURCE="47051c9ea78a5b08f8d6d85fc5e425eb745da794d9869bdd20c2cb6902e021bd"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def shape(doc):
    return {"functions":len(doc["functions"]),"blocks":sum(len(f["blocks"]) for f in doc["functions"]),
            "operations":sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"]),
            "max_block_arity":max(len(b["params"]) for f in doc["functions"] for b in f["blocks"])}
def independent_delta(old,new,redirects):
    expected=copy.deepcopy(old)
    for fn in expected["functions"]:
        if fn["name"] not in redirects:continue
        m=redirects[fn["name"]]
        fn["blocks"]=[b for b in fn["blocks"] if b["id"] not in m]
        for b in fn["blocks"]:
            t=b["term"]
            if t["op"]=="jump":t["target"]=m.get(t["target"],t["target"])
            elif t["op"]=="branch":
                for k in ("then","else"):t[k]["target"]=m.get(t[k]["target"],t[k]["target"])
    need(expected==new,"entire verified Core exact pure terminal redirect delta")
def source_tests(root,base,optional):
    tests=module("original_unchanged_selfhost_tests",root/"tests/test_hia_selfhost.py")
    names=("test_private_scanner_narrowing_does_not_touch_numeric_payload_or_generic_word_ABI",
           "test_value_intern_private_reads_restore_the_complete_original_body")
    suite=unittest.TestSuite(tests.SelfhostSourceTests(n) for n in names)
    if optional:
        source_program=base.source_program
        with patch.object(base,"source_program",lambda **k:source_program(**dict(k,lookup_single_loop=True))):
            result=unittest.TextTestRunner(verbosity=2).run(suite)
    else:result=unittest.TextTestRunner(verbosity=2).run(suite)
    need(result.wasSuccessful() and result.testsRun==2 and not result.skipped,"unchanged original AST tests")
    return {"optional_author_selected":optional,"test_names":list(names),"tests":result.testsRun,"status":"PASS"}
def main(a):
    root=a.root.resolve();projection=a.projection.resolve()
    sys.path.insert(0,str(root));sys.path.insert(0,str(projection))
    import tools.generate_hia_selfhost as base
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    need(Path(base.__file__).resolve()==projection/"tools/generate_hia_selfhost.py","truthful optional generator occurrence")
    orig=(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes();need(sha(orig)==ORIGINAL_SOURCE and sha((root/"tools/generate_hia_selfhost.py").read_bytes())==ORIGINAL_GENERATOR,"exact original source/author")
    original_authored,names=base.document();need(render_assembly(original_authored).encode()==orig,"default original author bytes unaffected")
    original_text=base.source_program();candidate_text=base.source_program(lookup_single_loop=True)
    old_nodes=ast.parse(original_text).body;new_nodes=ast.parse(candidate_text).body
    need([n.name for n in old_nodes]==[n.name for n in new_nodes],"exact source names")
    changed=[n.name for o,n in zip(old_nodes,new_nodes) if ast.dump(o)!=ast.dump(n)]
    need(changed==["same_identifier","lookup_identifier"],"truthful source changes limited to f112/f113")
    # Test the original exact test body unchanged on ordinary and explicitly
    # selected real source_program text. No bypass via only testing default.
    tests=[source_tests(root,base,False),source_tests(root,base,True)]
    optional,names2=base.document(lookup_single_loop=True);raw,_=base.document(compact=False,lookup_single_loop=True)
    pre=base.fold_authoring_constants(base.compact_authoring_cfg(raw));check,redirects=base._compact_lookup_terminal_returns(pre,names2)
    need(check==optional and names2==names,"actual whole optional generator reproduces candidate")
    independent_delta(assemble_program(render_assembly(pre)).as_dict(),assemble_program(render_assembly(optional)).as_dict(),redirects)
    hia=render_assembly(optional).encode();assembled=assemble_program(hia).as_dict()
    olddoc=assemble_program(orig).as_dict()
    need([x["name"] for x,y in zip(olddoc["functions"],assembled["functions"]) if x!=y]==["f112","f113"],"only exact two native compiler functions changed")
    prior=(a.compact/"selfhost_lookup_composed_f112_f113.hepta").read_bytes()
    need(sha(prior)==PRIOR_COMPACT_SOURCE,"exact #1814 previous compact source")
    prior_doc=assemble_program(prior).as_dict()
    need(assembled["functions"][112]==prior_doc["functions"][112] and len(redirects["f112"])==9,"exact previously proved f112 compacted body")
    prev=json.loads((a.compact/"generation.json").read_bytes())
    need(redirects["f112"]==prev["compaction"]["f112"]["removed_blocks"],"exact original f112 terminal redirects")
    metrics=shape(assembled);need(metrics["functions"]==126 and metrics["blocks"]<=1536 and metrics["operations"]<=8192 and metrics["max_block_arity"]<=16 and len(hia)<=1048576,("original unchanged compiler caps",metrics))
    u=module("prior_unroll_author",a.unroll/"author_candidate.py");p=module("prior_prefilter_author",a.prefilter/"author_candidate.py")
    fixtures={"old_f112_fixture.hepta":u.assemble_fixture(orig),"combined_f112_fixture.hepta":u.assemble_fixture(hia),"old_f113_fixture.hepta":p.assemble_fixture(orig),"combined_f113_fixture.hepta":p.assemble_fixture(hia)}
    need(sha(fixtures["old_f112_fixture.hepta"])=="f106260bdc3feffdeac3f342cb315af4b126251e3e01f80c87977fe5ec1d0c93" and sha(fixtures["old_f113_fixture.hepta"])=="b86b9ac975487bb6e990cf8f799fe67d94a0240357b6e0e07d90592a563410d4","original helper fixtures exact")
    need(render_assembly(base.document()[0]).encode()==orig and base.source_program()==original_text,"default untouched after optional author")
    a.output.mkdir(mode=0o700)
    (a.output/"selfhost_lookup_composed_f112_f113.hepta").write_bytes(hia)
    for k,v in fixtures.items():(a.output/k).write_bytes(v)
    (a.output/"optional_source_program.txt").write_text(candidate_text)
    jw(a.output/"generation.json",{"original_source_sha256":sha(orig),"generator_sha256":ORIGINAL_GENERATOR,
        "optional_generator_sha256":sha(Path(base.__file__).read_bytes()),"optional_source_program_sha256":sha(candidate_text.encode()),
        "combined_source_sha256":sha(hia),"only_changed_functions":["f112","f113"],"compacted_shape":metrics,
        "precompaction_shape":shape(pre),"compaction":{"f112":{"removed_blocks":redirects["f112"]},"f113":{"removed_blocks":redirects["f113"]}},
        "default_author_unchanged":True,"source_program_AST_changes":changed,"unchanged_original_AST_test_source_sha256":sha((root/"tests/test_hia_selfhost.py").read_bytes()),
        "original_and_optional_unchanged_AST_tests":tests,"fixture_sha256":{k:sha(v) for k,v in fixtures.items()},
        "prior_compact_f112_body_exact":True,"authority":"DENY_ALL"})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","projection","unroll","prefilter","compact","output"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
