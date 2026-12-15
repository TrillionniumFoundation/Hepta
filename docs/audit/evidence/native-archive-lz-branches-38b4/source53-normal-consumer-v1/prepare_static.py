from pathlib import Path
import ast,difflib,hashlib,json,re
ROOT=Path("/workspace/scratch/38b49c2e4241/native-continuation-001")
before=(ROOT/"observe_normal_current1913.py").read_bytes()
workflow=(ROOT/"normal_workflow_unbound.yml").read_bytes()
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
assert pin(before)["git_blob"]=="06b8e30dcdf6de646dbb4982a15d4669679b66af"
assert pin(workflow)["git_blob"]=="6584d80d11a8174593412f8582cd7151b2a9f466"
changes=[
 (b"source52",b"source53"),
 (b"result['expected_tests'] == 52",b"result['expected_tests'] == 53"),
 (b"test['tests'] == 52",b"test['tests'] == 53"),
 (b"== [b'52']",b"== [b'53']"),
 (b"record 52 passing tests",b"record 53 passing tests"),
 (b"'tests': 52",b"'tests': 53"),
 (b"audit/hia-final-common-fresh-preseed-normal-actions-38b4-v1",b"audit/hia-final-common-source53-fresh-preseed-normal-actions-38b4-v1"),
]
counts=[]
after=before
for a,b in changes:
 n=after.count(a);assert n>0,(a,n)
 if a!=b"source52":assert n==1,(a,n)
 counts.append(n);after=after.replace(a,b)
inverse=after
for (a,b),n in reversed(list(zip(changes,counts))):
 assert inverse.count(b)==n,(b,n,inverse.count(b))
 inverse=inverse.replace(b,a)
assert inverse==before
assert b"source52" not in after
assert not re.search(rb"(?<![a-zA-Z0-9_])52(?![a-zA-Z0-9_])",after)
workflow_change=(b"hia-final-common-fresh-preseed-normal-actions-38b4-v1",b"hia-final-common-source53-fresh-preseed-normal-actions-38b4-v1")
assert workflow.count(workflow_change[0])==2
new_workflow=workflow.replace(*workflow_change)
assert new_workflow.replace(workflow_change[1],workflow_change[0])==workflow
a_tree,b_tree=ast.parse(before),ast.parse(after)
old_f={n.name:ast.dump(n,include_attributes=False) for n in a_tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
new_f={n.name:ast.dump(n,include_attributes=False) for n in b_tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
assert old_f.keys()==new_f.keys()
different=[n for n in old_f if old_f[n]!=new_f[n]]
assert different==["read_source_control"],different
marker=b"    begin, timed = time.monotonic(), False\n"
old_owners=[before[m.start():m.start()+1347] for m in re.finditer(re.escape(marker),before)]
new_owners=[after[m.start():m.start()+1347] for m in re.finditer(re.escape(marker),after)]
assert len(old_owners)==len(new_owners)==2 and old_owners==new_owners and old_owners[0]==old_owners[1]
assert pin(old_owners[0])["sha256"]=="70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259"
tailmark=b"except BaseException:\n    report['status'] = 'FAIL'\n"
assert before.count(tailmark)==after.count(tailmark)==1
old_tail=before[before.index(tailmark):]
new_tail=after[after.index(tailmark):]
assert old_tail==new_tail and len(old_tail)==5398
def literal(tree,name):
 rows=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(rows)==1,name
 return ast.literal_eval(rows[0].value)
unchanged_names=["SOURCE_CONTROL_FILES","SOURCE_TEST_SELECTORS","EXPECTED_SEED_SOURCES","EXPECTED_SEED_CALLS","EXPECTED_PRODUCTS","EXPECTED_CALL_LABELS","ROOT_RECEIPT_PIN","ROOT_ROWS","PREPARATION_OWNER_PIN","RUNNER_FILES","PROFILE","SOURCE_PHASE_PROFILE","FACTORY_PROFILE"]
for name in unchanged_names:assert literal(a_tree,name)==literal(b_tree,name),name
slots=("HEAD","TREE","SOURCE_COUNT","SOURCE_BYTES","SOURCE_CONTROL_HEAD","SOURCE_CONTROL_TREE","SOURCE_CONTROL_RUN","SOURCE_CONTROL_JOB")
assert all(literal(b_tree,name) is None for name in slots)
assert literal(b_tree,"BOUND_INPUTS")["source_control"] is None
observer_diff="".join(difflib.unified_diff(before.decode().splitlines(keepends=True),after.decode().splitlines(keepends=True),fromfile="source52-unbound/observe_native_prepare.py",tofile="source53-unbound/observe_native_prepare.py")).encode()
workflow_diff="".join(difflib.unified_diff(workflow.decode().splitlines(keepends=True),new_workflow.decode().splitlines(keepends=True),fromfile="source52-unbound/.github/workflows/hia-fresh-preseed-normal.yml",tofile="source53-unbound/.github/workflows/hia-fresh-preseed-normal.yml")).encode()
review={
 "schema":"hepta.audit.source53-normal-consumer-unbound-static.v1",
 "status":"UNBOUND_STATIC_REVIEW_ONLY",
 "before_observer":pin(before),"observer":pin(after),
 "before_workflow":pin(workflow),"workflow":pin(new_workflow),
 "changes":[{"before":a.decode(),"after":b.decode(),"occurrences":n} for (a,b),n in zip(changes,counts)],
 "workflow_changes":[{"before":workflow_change[0].decode(),"after":workflow_change[1].decode(),"occurrences":2}],
 "complete_reverse_binding_restores_original":True,
 "functions_total":len(old_f),"unchanged_function_asts":len(old_f)-len(different),
 "changed_function_asts":different,
 "both_original_owner_blocks_unchanged":True,"owner":pin(old_owners[0]),
 "complete_except_finally_unchanged":True,"complete_except_finally":pin(old_tail),
 "unchanged_declarations":unchanged_names,
 "source_control":{"expected_original_tests":53,"original_52_kept":True,"new_boundary_tests":1,"selectors":len(literal(b_tree,"SOURCE_TEST_SELECTORS")),"zero_skips":True,"original_seconds":180,"cleanup_seconds":[3,3],"passed_required":True,"complete_original_streams_required":True,"complete_original_maps_and_current_bytes_required":True,"old_failed_source52_accepted":False},
 "normal_stages":{"fresh_preseed_calls":61,"source_files":16,"product_inventory":6,"normal_prepare_calls":11,"outer_each_seconds":600,"cleanup_seconds":[3,3],"per_preseed_invocation_seconds":30,"per_host_module_seconds":120,"contract_producer_seconds":30},
 "unbound_slots":[*slots,"BOUND_INPUTS.source_control"],
 "original_root_transport_unchanged":True,
 "same_source_contract_requirement_preserved":True,
 "product_executed":False,"source_gate_reexecuted":False,
 "workflow_activated":False,"branch_created":False,
 "all_blockers_closed":False,
 "diffs":{"observer":pin(observer_diff),"workflow":pin(workflow_diff)}
}
for name,raw in [("observe_native_prepare_source53_unbound.py",after),("source53_normal_workflow_unbound.yml",new_workflow),("NORMAL53_SOURCE.diff",observer_diff),("NORMAL53_WORKFLOW.diff",workflow_diff),("NORMAL53_STATIC_REVIEW.json",(json.dumps(review,indent=2,sort_keys=True)+"\n").encode())]:
 (ROOT/name).write_bytes(raw)
print(json.dumps(review,sort_keys=True))
