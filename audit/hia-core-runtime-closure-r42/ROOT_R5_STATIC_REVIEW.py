import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SRC=ROOT
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def check(b,p):
 a=pin(b)
 for k in a:
  if k in p:assert a[k]==p[k]
 return a
c=json.loads((SRC/'CORE_R4_CANDIDATE.json').read_bytes());check((SRC/'CORE_R4_CANDIDATE.json').read_bytes(),{'bytes':1472914,'sha256':'f7dad89893a698d36587882b742f2c2a2e00c6bb9601d5c231035a0425975cf3','git_blob':'3d1615653435128e69f6e210fd25ff00ccdf3a43'})
prod=(SRC/'CORE_R5_PRODUCTION.py').read_bytes();test=(SRC/'CORE_R5_TEST.py').read_bytes()
check(prod,{'bytes':74192,'sha256':'8f9a6a4a6cc362d423e28e1fde7c4ccb4583a954a084fb4b72842fe9e38f9594','git_blob':'917466f830404108de0bd8feb03731d7efc2a679'})
check(test,{'bytes':99821,'sha256':'64b97722e1afbbeeb99479342cf770cf6cbcef83c650c9a9434b4a72c5e12970','git_blob':'3030bd4fbab9f87d5bf428a207b0dcb5d3e4820d'})
old_prod=next(x for x in c['leaves'] if x['path']=='hepta/hia_optimization.py')['after']['utf8']
old_test=next(x for x in c['leaves'] if x['path'].startswith('tests/'))['after']['utf8']
replacements=[('    publication_committed = False\n    withdrawal_attempted = False\n','    publication_committed = False\n    publication_native_selected = False\n    withdrawal_attempted = False\n'),('        withdrawal_attempted = True\n        try:\n            current = destination.lstat()','        withdrawal_attempted = True\n        # The native protocol has no retained-inode withdrawal after staging\n        # cleanup. Preserve its selection and the original failure; never\n        # substitute hosted deletion for a selected native operation.\n        if publication_native_selected or os.environ.get("HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST"):\n            return False\n        try:\n            current = destination.lstat()'),('        remaining()\n        publish_verified(stage, destination, data)\n','        remaining()\n        publication_native_selected = bool(os.environ.get("HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST"))\n        publish_verified(stage, destination, data)\n'),('        try:\n            recheck(native)\n            verify_published(stage, destination, data)\n','        try:\n            recheck(native)\n            publication_native_selected = (publication_native_selected\n                or bool(os.environ.get("HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST")))\n            verify_published(stage, destination, data)\n')]
current=old_prod
for a,b in replacements:assert current.count(a)==1;current=current.replace(a,b,1)
assert current.encode()==prod
for a,b in reversed(replacements):assert current.count(b)==1;current=current.replace(b,a,1)
assert current==old_prod
def methods(raw):
 result={}
 for cls in ast.parse(raw).body:
  if isinstance(cls,ast.ClassDef):
   for f in cls.body:
    if isinstance(f,ast.FunctionDef) and f.name.startswith('test_'):result[cls.name+'.'+f.name]=ast.dump(f,include_attributes=False)
 return result
old,new=methods(old_test),methods(test);assert len(old)==41 and len(new)==43 and all(new[k]==v for k,v in old.items())
ast.parse(prod)
report={'schema':'hepta.audit.direct-deadline-r5-root-static-review.v1','status':'STATIC_REVIEW_PASSED_AWAIT_ACTUAL_GATES','r4_candidate':pin((SRC/'CORE_R4_CANDIDATE.json').read_bytes()),'r5_production':pin(prod),'r5_test':pin(test),'production_reversible_spans':4,'unchanged_old_test_methods':41,'new_test_methods':sorted(set(new)-set(old)),'new_selection_control_subcases':16,'reviewed_behavior':['Successful selected-native publication and verification remain admitted.','The original publish/verify native selection is latched before each dispatch.','Post-cleanup failure refuses a hosted withdrawal when native was selected earlier or is explicitly selected at cleanup.','The original failure is propagated and a native-selected publication can remain, instead of claiming a completed native withdrawal.','The existing no-replay guard for a refused or uncertain original withdrawal remains present.'],'actual_r5_project_executions_by_root':0,'actual_r5_project_result':'pending agent original gate; AST checks are not a project test result','selected_native_executor_qualification_added':False,'source_ref_moved_by_review':False,'limits':['The new tests explicitly stub only the native dispatch boundary while delegating actual SMT/emission/linking and ordinary file checks.','No sealed descriptor, namespace, policy or blocked operation is executed by this review.','No hard real-time return or arbitrary concurrent pathname replacement theorem is claimed.'],'recovery_note':'This is a new static review after the local executor lost its tmpfs directories. R4 and R5 source bytes were restored from already sealed Git objects; old local review output is not reconstructed as an original file.'}
out=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();(ROOT/'ROOT_R5_STATIC_REVIEW.json').write_bytes(out);print(out.decode(),end='')
