"""Exact current source inventory and separate M2 historical identities."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import hashlib,json,sys,os,subprocess
sha=lambda b:hashlib.sha256(b).hexdigest()
TREE='45e7d01e35a79d0cba8cf9cd96a858036bb76446'
HEAD='b280f4bb11a5094195d31e117e18ffcf0873a651'
SUPPORT='eb9f7e488873fd073611fe264eaf8917f1c12eafacf341469d6a3adc02698adb'
def owner_guard():
 assert not any(k.startswith('HEPTA_HIA_') and k.endswith('_MANIFEST') for k in os.environ)
 from hepta.hia_native_helpers import native_helpers_scope_active
 from hepta.hia_producer_scope_state import COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE
 assert not native_helpers_scope_active() and all(x.get() is None for x in (COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE))
def source_guard(root):
 sys.dont_write_bytecode=True
 def git(*arg):return subprocess.check_output(['git','-C',str(root),*arg],timeout=20)
 assert git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[HEAD,TREE] and git('status','--porcelain','--untracked-files=all')==b''
 assert len(git('ls-files','-z').split(b'\0'))-1==8581
 c=(root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes();assert sha(c)==SUPPORT
 fs=json.loads(c)['source_identity']['files'];assert len(fs)==4588 and all(sha((root/k).read_bytes())==v for k,v in fs.items())
 sys.path.insert(0,str(root));owner_guard()
 return {'public_head':HEAD,'tree':TREE,'tracked':8581,'source_files':len(fs),'support_sha256':SUPPORT}
