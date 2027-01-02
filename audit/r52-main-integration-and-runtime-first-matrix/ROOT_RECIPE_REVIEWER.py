import ast,base64,hashlib,json,pathlib,re,sys,time
def require(c,m):
 if not c:raise AssertionError(m)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def check_text(s,p,label):
 got=pin(s.encode('utf-8'))
 require(all(got[k]==p[k] for k in got),'full original pin: '+label)
def tree(rows):
 root={};total=0;seen=set()
 for r in rows:
  path=r['path'];require(path not in seen and not path.startswith('/') and all(t not in ('','..','.') for t in path.split('/')),'source path')
  seen.add(path);total+=r['bytes'];node=root;parts=path.split('/')
  for part in parts[:-1]:node=node.setdefault(part,{})
  require(parts[-1] not in node,'duplicate tree leaf');node[parts[-1]]=(r['mode'],r['git_blob'])
 nodes=[]
 def emit(node,path):
  entries=[]
  for name,value in node.items():
   if type(value) is dict:sha=emit(value,(path+'/' if path else '')+name);mode='40000';kind='tree'
   else:mode,sha=value;kind='blob'
   entries.append((name,mode,kind,sha))
  entries.sort(key=lambda v:(v[0]+('/' if v[2]=='tree' else '')).encode('utf-8'))
  raw=b''.join(mode.encode()+b' '+name.encode('utf-8')+b'\0'+bytes.fromhex(sha) for name,mode,kind,sha in entries)
  sha=hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
  nodes.append({'path':path,'sha':sha,'bytes':len(raw),'base64':base64.b64encode(raw).decode(),'entries':[{'path':name,'mode':'040000' if kind=='tree' else mode,'type':kind,'sha':child} for name,mode,kind,child in entries]})
  return sha
 return {'tree':emit(root,''),'files':len(rows),'bytes':total,'trees':nodes}
def span_check(f):
 before=f['before_utf8'];after=f['after_utf8'];bc=ac=0;out=[];back=[]
 for s in f['spans']:
  bs,be,aa,ae=(s[k] for k in ('before_start','before_end','after_start','after_end'))
  require(bc<=bs<=be<=len(before) and ac<=aa<=ae<=len(after),'ordered span bounds')
  require(before[bs:be]==s['before_utf8'] and after[aa:ae]==s['after_utf8'],'complete positional span bytes')
  require(before[bc:bs]==after[ac:aa],'unchanged span context')
  out.extend([before[bc:bs],s['after_utf8']]);back.extend([after[ac:aa],s['before_utf8']]);bc=be;ac=ae
 out.append(before[bc:]);back.append(after[ac:])
 require(''.join(out)==after and ''.join(back)==before,'complete span roundtrip')
def input_files(x):return {f['path']:f for f in x['files']}
def main():
 started=time.monotonic();path=pathlib.Path(sys.argv[1]);raw=path.read_bytes();p=pin(raw)
 require(p=={'bytes':int(sys.argv[2]),'sha256':sys.argv[3],'git_blob':sys.argv[4]},'complete carrier original')
 x=json.loads(raw);by=input_files(x);parent={r['path']:r for r in x['parent_source_rows']};after={r['path']:r for r in x['candidate_source_rows']}
 require(x['source_parent']=='fcc0d859c77d15e91659aade167aee2d026e58aa' and x['source_parent_tree']=='23ffb02fbb4a623ebee1eb13a41ba0fd9e231da0','actual integration parent')
 actual_parent=json.loads(x['source_parent_original']);require(actual_parent['sha']==x['source_parent'] and actual_parent['tree']['sha']==x['source_parent_tree'],'original Git parent response')
 require([p['sha'] for p in actual_parent['parents']]==['3d38a84b182ff83cc84b3385e6878b2311c7984a','cc5541adf0df073aec3aee7b365f927320466792'],'actual merge parents')
 require(x['proposed_commit_parents']==[x['source_parent']],'one actual seed parent')
 require(len(by)==9 and len(set(x['changed_files']))==6,'nine recipe / six changed')
 expected=dict(parent)
 for f in x['files']:
  for which in ('before','after'):check_text(f[which+'_utf8'],f[which],f['path']+' '+which)
  r=parent[f['path']];require(all(r[k]==f['before'][k] for k in ('bytes','sha256','git_blob')) and r['mode']==f['mode'],'actual parent recipe leaf')
  span_check(f);require((f['before_utf8']!=f['after_utf8'])==(f['path'] in x['changed_files']),'changed recipe set')
  expected[f['path']]={**r,**f['after']}
 require(set(expected)==set(after) and all(all(expected[p][k]==after[p][k] for k in ('mode','bytes','sha256','git_blob')) for p in expected),'all final source rows')
 for f in x['unchanged_project_references']:
  check_text(f['after_utf8'],f['after'],f['path']);require(f['before_utf8']==f['after_utf8'],'project reference changed')
  require(all(parent[f['path']][k]==f['after'][k] for k in ('bytes','sha256','git_blob')),'actual unchanged project reference')
 pt=tree(x['parent_source_rows']);ct=tree(x['candidate_source_rows'])
 require(pt['tree']==x['source_parent_tree'] and ct['tree']==x['candidate_tree'] and ct['files']==7511 and ct['bytes']==x['source_bytes'],'complete source trees')
 inp=json.loads(by['.github/hia-cloud143/INPUT.json']['after_utf8'])
 require(inp['source_parent']==x['source_parent'] and inp['source_parent_tree']==pt['tree'] and inp['expected_parents']==[x['source_parent']],'INPUT actual parent')
 require(set(inp['automation_paths'])==set(by),'closed automation set')
 project=tree([r for r in x['candidate_source_rows'] if r['path'] not in by])
 require(project['tree']==inp['project_pre_author_tree']=='88d85f1dc369379bc57acb6cb5c7a12b39329f59' and project['files']==inp['project_source_files']==7502 and project['bytes']==inp['project_source_bytes']==303634728,'unchanged complete project')
 for r in inp['reviewed_source_pins']:require(all(after[r['path']][k]==r[k] for k in ('mode','bytes','sha256','git_blob')),'reviewed actual source pin')
 branch='codex/hia-main-source-map-json-spans-cloud143-generation-a79e-r1'
 run=ast.parse(by['.github/hia-cloud143/RUN.py']['after_utf8'])
 branch_values=[ast.literal_eval(n.value) for n in run.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='BRANCH' for t in n.targets)]
 require(branch_values==[branch] and inp['branch']==x['proposed_branch']==branch,'actual RUN / INPUT / proposed branch')
 flow=by['.github/workflows/hia-cloud143-source-generation.yml']['after_utf8']
 require(re.findall(r'(?m)^      - (codex/[^\s]+)$',flow)==[branch],'actual workflow branch')
 require("[hia-cloud-143-generate]" in x['proposed_message'] and "contains(github.event.head_commit.message, '[hia-cloud-143-generate]')" in flow,'actual trigger marker')
 require('timeout-minutes: 60' in flow and 'cancel-in-progress: false' in flow and 'ref: ${{ github.sha }}' in flow,'original exact-checkout and workflow bounds')
 for k,v in {'prepare_seconds':180,'maintenance_seconds':1800,'whole_seconds':2040,'cleanup_seconds':3,'git_object_publication_seconds':600,'github_job_minutes':60,'related_controls_seconds':180,'cli_controls_seconds':180,'proof_controls_seconds':180,'source_map_controls_seconds':180,'json_spans_controls_seconds':180}.items():require(type(inp[k]) is int and inp[k]==v,'unchanged original budget '+k)
 for prefix,n in [('cli',28),('proof',24),('source_map',69),('json_spans',11)]:
  ids=inp[prefix+'_expected_source_ids'];require(len(ids)==n and len(set(ids))==n,'complete source IDs '+prefix)
 require(len(inp['cli_expected_module_ids'])==69 and len(inp['cli_expected_native_ids'])==41 and len(inp['source_map_expected_module_ids'])==91 and len(inp['source_map_expected_native_ids'])==22 and len(inp['json_spans_expected_module_ids'])==14 and len(inp['json_spans_expected_native_ids'])==3,'unchanged complete discovery domains')
 require(inp['json_spans_native_execution_qualified'] is False and inp['source_map_native_execution_qualified'] is False and inp['native_execution_qualified'] is False and inp['formal_qualified'] is False and inp['release_qualified'] is False,'qualification boundaries')
 originals={f['path']:f for f in x['metadata_originals']}
 for f in originals.values():check_text(f['utf8'],f,f['path'])
 md=x['metadata_result'];require(md['status']=='PASS' and md['methods']>=5 and md['ECHILD'] is True and md['owner_seconds']==180 and md['cleanup_seconds']==3 and md['outer_seconds']==210,'new entry-binding metadata gate')
 final_file=next(f for f in originals.values() if f['git_blob']==md['final']['git_blob']);prefix=final_file['path'].rsplit('/',1)[0]+'/'
 def original(name):return originals[prefix+name]['utf8']
 final=json.loads(final_file['utf8']);report=json.loads(original('REPORT.json'));owner=json.loads(original('owner.json'))
 require(final['status']=='PASS' and not final['closure_failures'] and final['qualification_seconds']==180 and final['cleanup_seconds']==3 and final['outer_observation_seconds']==210,'actual original metadata final')
 require(report['status']=='PASS' and report['tests_run']==md['methods'] and report['natural_ids']==md['natural_ids'],'actual metadata method IDs')
 for k in ('errors','failures','skips','expected_failures','unexpected_successes','closure_failures'):require(not report[k],'metadata failed '+k)
 require(owner['returncode']==0 and owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True,'original owner completion')
 for a,b in [('FILES_BEFORE.json','FILES_AFTER.json'),('TOOLS_BEFORE.json','TOOLS_AFTER.json'),('OUTER_FILES_BEFORE.json','OUTER_FILES_AFTER.json')]:require(original(a)==original(b),'complete raw metadata bookends')
 for k in ('project_executions','SMT_executions','native_executions','network_operations','tree_commit_ref_writes'):require(final[k]==0 and report[k]==0,'metadata execution boundary')
 parent_nodes={v['path']:v for v in pt['trees']};changed=[v for v in ct['trees'] if parent_nodes.get(v['path'],{}).get('sha')!=v['sha']]
 out={'schema':'hia.fcc0-seed.root-independent-complete-review.v1','status':'PASS_STATIC_AND_ORIGINAL_METADATA_ONLY','carrier':p,'parent':x['source_parent'],'parent_tree':pt['tree'],'candidate_tree':ct['tree'],'source_files':ct['files'],'source_bytes':ct['bytes'],'project_tree':project['tree'],'project_source_files':project['files'],'project_source_bytes':project['bytes'],'branch':branch,'full_recipe_files':9,'changed_recipe_files':6,'unchanged_project_references':len(x['unchanged_project_references']),'full_metadata_originals':len(originals),'original_metadata_methods':md['methods'],'original_metadata_seconds':md['seconds'],'entry_binding_verified':True,'project_executions':0,'native_executions':0,'SMT_executions':0,'source_gate_reruns':0,'original_metadata_gate_reruns':0,'changed_tree_objects':changed,'elapsed_seconds':time.monotonic()-started,'python':sys.version}
 target=path.parent/'ROOT_REVIEW.json';target.write_bytes((json.dumps(out,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode('utf-8'));print(json.dumps({k:v for k,v in out.items() if k!='changed_tree_objects'},sort_keys=True));print(json.dumps({'report_path':str(target),'report_pin':pin(target.read_bytes()),'changed_tree_count':len(changed)},sort_keys=True))
if __name__=='__main__':main()
