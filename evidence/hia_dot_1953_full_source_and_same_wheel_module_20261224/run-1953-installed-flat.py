from pathlib import Path
import sys,os,json,zipfile,hashlib
d=Path('/tmp/hia-wave9-convergence');root=d/'source';wdir=Path('/tmp/hia-assembly-eof-diagnostic-1943/package-wheel');installed=wdir/'installed';wheel,= (wdir/'wheels').glob('*.whl')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(wheel)=='9cec2c850d9540a49eef444516c81bba196175de0a05624b41f0c76bf9a9ae59'
with zipfile.ZipFile(wheel) as z:
 assert len(z.namelist())==587 and z.testzip() is None
 for n in ('hia_arm64_scalar_module.py','hia_arm64_scalar_module_flat_native.py','hia_arm64_scalar_module_native.py','hia_agent_assembly.py','hia_core_admission_native.py','hia_local_pure_parser_ssa_v2.py','hia_assembly_eof_diagnostic_v2.py'):
  assert z.read('hepta/'+n)==(root/'hepta'/n).read_bytes()==(installed/'hepta'/n).read_bytes()
base=Path('/workspace/scratch/686d2b155c4e');sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
py='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python'
for label,script in [('flat','/tmp/hia-1925-wheel-prep/verify_flat_installed.py'),('flat-readback','/tmp/hia-1925-wheel-prep/readback_flat_installed.py')]:
 out=d/(label+'-owner');out.mkdir();(out/'tmp').mkdir();(out/'home').mkdir()
 env={'PATH':'','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
 cmd=[py,'-I','-S','-B',script,str(d/'flat'),str(base/'hia-a64-native-hosted-module/REPORT.json.gz'),str(base/'hia-a64-native-hosted-module-container/REPORT.json.gz'),str(installed)]
 r=run_owned(cmd,cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 print(label,r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-1200:]);print((out/'stderr.log').read_text()[-1000:]);assert r['returncode']==0 and r['cleanup']['observed_echild']
assert sha(wheel)=='9cec2c850d9540a49eef444516c81bba196175de0a05624b41f0c76bf9a9ae59'
