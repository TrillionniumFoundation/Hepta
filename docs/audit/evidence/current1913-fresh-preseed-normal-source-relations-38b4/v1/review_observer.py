from pathlib import Path
import ast,difflib,hashlib,json,zipfile
r=Path(__file__).resolve().parent
pin=lambda b:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def funcs(b):
 s=b.splitlines(True)
 return {n.name:b''.join(s[n.lineno-1:n.end_lineno]) for n in ast.parse(b).body if isinstance(n,ast.FunctionDef)}
def literal(b,name):
 return ast.literal_eval(next(n.value for n in ast.parse(b).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)))
a=(r/'before/observe_native_prepare.py').read_bytes();b=(r/'after/observe_native_prepare.py').read_bytes();d=(r/'draft/observe_native_prepare.py').read_bytes()
wfa=Path('/workspace/scratch/38b49c2e4241/hia-audit-38b4/normal-df7/after/.github/workflows/hia-normal-prepare-df7.yml').read_bytes();wfb=(r/'after/.github/workflows/hia-fresh-preseed-normal.yml').read_bytes()
compile(b,'<observer-syntax-only>','exec',dont_inherit=True)
af,bf=funcs(a),funcs(b);same=sorted(n for n in set(af)&set(bf) if af[n]==bf[n])
assert same==sorted(('pin','git_at','git','save','state','stamp','ordinary','retain','require','canonical','blob','runner_snapshot','setup_runner'))
assert bf['capture'].replace(b'len(rows) == 11246',b'len(rows) == 11239').replace(b"record['source_bytes'] == 704629685",b"record['source_bytes'] == 704285344")==af['capture']
s=a.index(b'    begin, timed = time.monotonic(), False\n');e=a.index(b"    raw = (PREPARATION / 'report.json').read_bytes()\n",s);owner=a[s:e]
assert pin(owner)['bytes']==1347 and pin(owner)['sha256']=='70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259' and a.count(owner)==1 and b.count(owner)==2
s=a.index(b"    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_prepare',");e=a.index(b'except BaseException:\n',s);normal=a[s:e];failure=a[e:]
old_selector=b"json.loads(locator_raw)['products']['hia-source-contract']";new_selector=b"fresh_seed['products']['hia-source-contract']"
selected=normal.replace(old_selector,new_selector)
assert normal!=selected and b.count(selected)==1 and selected.replace(new_selector,old_selector)==normal and b.endswith(failure)
bound=literal(b,'BOUND_INPUTS');old_literal=b"BOUND_INPUTS = {'root_transport': None, 'source_control': None}\n";new_literal=('BOUND_INPUTS = '+repr(bound)+'\n').encode()
assert d.count(old_literal)==1 and b.count(new_literal)==1 and d.replace(old_literal,new_literal)==b and b.replace(new_literal,old_literal)==d
patches=[];inverse=[];relations=[]
for name,old,new in [('observe_native_prepare.py',a,b),('.github/workflows/hia-fresh-preseed-normal.yml',wfa,wfb)]:
 old_lines=old.splitlines(True);new_lines=new.splitlines(True);ops=difflib.SequenceMatcher(None,old_lines,new_lines,autojunk=False).get_opcodes()
 forward=[];reverse=[]
 for tag,x,y,u,v in ops:
  if tag=='equal':assert old_lines[x:y]==new_lines[u:v]
  forward.extend(new_lines[u:v]);reverse.extend(old_lines[x:y])
 assert b''.join(forward)==new and b''.join(reverse)==old
 relations.append({'path':name,'before':pin(old),'after':pin(new),'full_forward_inverse':True,'opcodes':[list(row) for row in ops]})
 patches.append(''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='a/'+name,tofile='b/'+name)))
 inverse.append(''.join(difflib.unified_diff(new.decode().splitlines(True),old.decode().splitlines(True),fromfile='b/'+name,tofile='a/'+name)))
(r/'SOURCE.diff').write_text(''.join(patches));(r/'SOURCE.inverse.diff').write_text(''.join(inverse))
(r/'LITERAL_BINDING.diff').write_text(''.join(difflib.unified_diff(d.decode().splitlines(True),b.decode().splitlines(True),fromfile='draft/observe_native_prepare.py',tofile='bound/observe_native_prepare.py')))
with zipfile.ZipFile('/workspace/scratch/38b49c2e4241/hia-audit-38b4/normal-df7/original-normal-prepare.zip') as z:
 old_result=json.loads(z.read('RESULT.json'));inner=json.loads(z.read('preparation/report.json'))
seed=set(literal(b,'EXPECTED_SEED_SOURCES'));changed={v['path'] for v in old_result['changed_sources']}
assert len(seed)==16 and len(changed)==15 and not seed&changed and not seed&set(inner['changed_sources'])
assert old_result['normal_preparation_calls']==11 and old_result['status']=='PASS'
assert b'retain(SOURCE / name, expected, identity=False)' in bf['validate_fresh_preseed'] and b"assert not expected['physical_identity_required'] or actual['stamp'] == expected['stamp']" in failure
result={'schema':'hepta.audit.fresh-preseed-normal-observer-relations.v1','observer_source_relations_passed':True,'before':pin(a),'after':pin(b),'root_read_draft':pin(d),'relations':relations,'bound_inputs':bound,'literal_binding_only_since_draft':True,'same_complete_helpers':{n:pin(af[n]) for n in same},'capture_only_exact_denominator_change':True,'original_owner':{'pin':pin(owner),'copies':2,'budget_each':[600,3,3],'scope':'Process-group absence and direct ECHILD; no escaped-descendant enumeration claim'},'normal_complete_body':{'before':pin(normal),'selected':pin(selected),'only_change':'Bind freshly produced source-contract product'},'complete_failure_finally':pin(failure),'original_eleven_labels_equal':literal(a,'EXPECTED_CALL_LABELS')==literal(b,'EXPECTED_CALL_LABELS'),'seed16_retention':{'paths':sorted(seed),'prior_actual_normal_changed_paths':sorted(changed),'intersection':[],'same_bytes_rewrites_allowed_at_final_postflight':True},'native_runner_not_started_known_authority_blocker':True,'blocker_successor_source':'37a199ad68948ed996592e737a69dcf61f225937','source_or_native_execution':False}
(r/'SOURCE_REVIEW.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({'passed':True,'after':pin(b),'diff':pin((r/'SOURCE.diff').read_bytes()),'review':pin((r/'SOURCE_REVIEW.json').read_bytes()),'same_helpers':same,'owner':pin(owner),'normal':pin(normal),'failure_finally':pin(failure),'seed16_and_15_actual_outputs_intersection':[]},sort_keys=True))
