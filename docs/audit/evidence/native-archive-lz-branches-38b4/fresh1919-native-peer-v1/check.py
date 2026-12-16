from pathlib import Path
import ast,hashlib,json,re,time
D=Path('/tmp/runtime-private-header-construct1919-001');O=Path('/tmp/hia-native-peer-fresh1919-001');start=time.monotonic_ns()
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def funcs(b):
    ls=b.splitlines(keepends=True)
    return {n.name:b''.join(ls[n.lineno-1:n.end_lineno]) for n in ast.parse(b).body if isinstance(n,ast.FunctionDef)}
def assignments(b):
    out={}
    for n in ast.parse(b).body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            try:out[n.targets[0].id]=ast.literal_eval(n.value)
            except (ValueError,TypeError):pass
    return out
def patch(src,diff,reverse=False):
    src=src.splitlines(keepends=True);lines=diff.splitlines(keepends=True);out=[];cursor=0;i=2
    while i<len(lines):
        h=re.fullmatch(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n',lines[i]);assert h,lines[i]
        a,ac,b,bc=int(h[1]),int(h[2] or b'1'),int(h[3]),int(h[4] or b'1');target=(b if reverse else a)-1
        assert target>=cursor;out+=src[cursor:target];cursor=target;i+=1;seenold=seennew=0
        while i<len(lines) and not lines[i].startswith(b'@@ '):
            ln=lines[i];tag=ln[:1];raw=ln[1:];assert tag in (b' ',b'+',b'-');seenold+=tag!=b'+';seennew+=tag!=b'-'
            if (tag in (b' ',b'+') if reverse else tag in (b' ',b'-')):assert src[cursor]==raw,(i,src[cursor],raw);cursor+=1
            if (tag in (b' ',b'-') if reverse else tag in (b' ',b'+')):out.append(raw)
            i+=1
        assert (seenold,seennew)==(ac,bc)
    out+=src[cursor:];return b''.join(out)
old=(D/'RETAINED_NORMAL1919_OBSERVER.py').read_bytes();fresh=(D/'RETAINED_FRESH_NORMAL_OBSERVER.py').read_bytes();new=(D/'fresh-normal-unbound/observe_native_prepare.py').read_bytes();diff=(D/'fresh-normal-unbound/SOURCE.diff').read_bytes()
assert pin(old)['git_blob']=='f7c4f03ba5056505bbec27d8136223263d42031d'
assert pin(fresh)['git_blob']=='59a684fa86d4f326e3806629464c4270a5bca14c'
assert pin(new)['git_blob']=='486cbd08881f14d715ac1928a123f551cef74041'
assert patch(old,diff)==new and patch(new,diff,True)==old
edits=json.loads((D/'fresh-normal-unbound/EDITS.json').read_bytes());x=old
for e in edits:
    a,b=e['before'].encode(),e['after'].encode();assert x.count(a)==1,e['label'];x=x.replace(a,b,1)
assert x==new
for e in reversed(edits):
    a,b=e['before'].encode(),e['after'].encode();assert x.count(b)==1,e['label'];x=x.replace(b,a,1)
assert x==old
of,nf,ff=funcs(old),funcs(new),funcs(fresh);common=sorted(set(of)&set(nf));assert len(common)==15 and all(of[k]==nf[k] for k in common)
added=('download_bound_zip','project_original_roots','validate_fresh_preseed','run_fresh_preseed');assert set(nf)-set(of)==set(added) and all(nf[k]==ff[k] for k in added)
a,fa=assignments(new),assignments(fresh)
for k in ('ROOT_ROWS','EXPECTED_SEED_SOURCES','EXPECTED_SEED_CALLS','EXPECTED_PRODUCTS','ROOT_RECEIPT_PIN','EXPECTED_CALL_LABELS','PREPARATION_OWNER_PIN'):assert a[k]==fa[k],k
assert len(a['ROOT_ROWS'])==7 and len(a['EXPECTED_SEED_SOURCES'])==16 and len(a['EXPECTED_SEED_CALLS'])==61 and len(a['EXPECTED_CALL_LABELS'])==11 and len(a['EXPECTED_PRODUCTS'])==6
assert set(a['BOUND_INPUTS'])=={'root_transport'} and a['BOUND_INPUTS']['root_transport']==fa['BOUND_INPUTS']['root_transport']
assert all(a[k] is None for k in ('HEAD','TREE','SOURCE_COUNT','SOURCE_BYTES'))
marker=b'    begin, timed = time.monotonic(), False\n';blocks=[new[m.start():m.start()+1347] for m in re.finditer(re.escape(marker),new)];assert len(blocks)==2 and all(pin(b)['sha256']=='70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259' for b in blocks)
oldtail=old[old.index(b"except BaseException:\n    report['status'] = 'FAIL'"):];oldexit=b"raise SystemExit(0 if report['status'] == 'PASS' else 1)\n";assert oldtail.endswith(oldexit) and oldtail[:-len(oldexit)] in new and new.endswith(oldexit)
caps=[n for n in ast.walk(ast.parse(new)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='capture'];assert sorted([(ast.literal_eval(n.args[0]),ast.literal_eval(n.args[1])) for n in caps])==[('PRESEED_SOURCE_AFTER',False),('SOURCE_AFTER',False),('SOURCE_BEFORE',True)]
for exact in (b"require(preseed_after == before and state(SOURCE) == report['state_before']",b"require({k: v for k, v in first_physical.items() if k != 'path'} ==",b"{k: v for k, v in final_physical.items() if k != 'path'},",b"require(body['changed_sources'] == [] and body['changed_development_artifacts'] == []",b"and report['prepared_tree'] == TREE and report['state_after'] == report['state_before']",b"and owner_derivation['helper_source_head'] == HEAD"):assert exact in new,exact
wo=(D/'RETAINED_FRESH_NORMAL_WORKFLOW.yml').read_bytes();wn=(D/'fresh-normal-unbound/hia-private-header-core-pipeline-fresh61-normal.yml').read_bytes();wd=(D/'fresh-normal-unbound/WORKFLOW.diff').read_bytes();assert patch(wo,wd)==wn and patch(wn,wd,True)==wo
assert b'UNBOUND_PACKAGE_OUTPUT_HEAD' in wn and b'3.12.12' in wn
physical={str(p):pin(p.read_bytes()) for p in (D/'RETAINED_NORMAL1919_OBSERVER.py',D/'RETAINED_FRESH_NORMAL_OBSERVER.py',D/'RETAINED_FRESH_NORMAL_WORKFLOW.yml',*sorted((D/'fresh-normal-unbound').glob('*'))) if p.is_file()}
result={'schema':'hepta.native.peer.fresh1919.v1','status':'SOURCE_REVIEW_GO_UNBOUND_ONLY','inputs':{'normal1919':pin(old),'original_fresh':pin(fresh),'candidate':pin(new),'diff':pin(diff),'workflow':pin(wn)},'complete_unified_diff_forward_inverse':True,'ordered_edits_forward_inverse':True,'common_functions_full_bytes_equal':common,'four_original_fresh_functions':{k:pin(nf[k]) for k in added},'two_original_owner_blocks':pin(blocks[0]),'original_exception_finally_and_exit_preserved':True,'one_original_capture_two_non_original_captures':True,'preseed_whole_source_bytes_git_and_independent_physical_equal_required':True,'same_head_helper_preparation_and_final_complete_source_gate':True,'normal_same_bytes_mtime_ctime_domain_unchanged':True,'source_slots_unbound':4,'counts':{'roots':7,'sources':16,'native_invocations':61,'products':6,'normal_steps':11},'execution':{'project_imports':0,'observers':0,'native':0},'limits':{'fresh_owner':600,'normal_owner':600,'term':3,'kill':3,'preseed_per_call':30,'normal_module':120,'producer':30},'qualification':{'same_head_actual_pass':False,'cold':False,'installed':False},'pending':['Bind actual package output HEAD/tree/count/bytes and workflow ref; compare all seed source pins with that exact source.','Read every actual result and physical inventory after the sole normal run; this static review grants no product qualification.'],'elapsed_ns':time.monotonic_ns()-start}
(O/'REVIEW.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n');(O/'INPUT_FILES.json').write_text(json.dumps(physical,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':result['status'],'review':pin((O/'REVIEW.json').read_bytes()),'checker':pin(Path(__file__).read_bytes()),'common_functions':len(common),'source_slots_unbound':4,'files':len(physical),'elapsed_ns':result['elapsed_ns']}))
