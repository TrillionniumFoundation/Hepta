from pathlib import Path
import sys,os,json
d=Path('/tmp/hia-wave8-convergence');root=d/'source';installed=d/'package-wheel/installed';base=Path('/workspace/scratch/686d2b155c4e')
sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
py='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python';pinned=base/'hia-cpython3144-sqlite-local-1224/runtime/python'
for label,cmd,extra in [
 ('flat',[py,'-I','-S','-B','/tmp/hia-1925-wheel-prep/verify_flat_installed.py',str(d/'flat'),str(base/'hia-a64-native-hosted-module/REPORT.json.gz'),str(base/'hia-a64-native-hosted-module-container/REPORT.json.gz'),str(installed)],{}),
 ('flat-readback',[py,'-I','-S','-B','/tmp/hia-1925-wheel-prep/readback_flat_installed.py',str(d/'flat'),str(base/'hia-a64-native-hosted-module/REPORT.json.gz'),str(base/'hia-a64-native-hosted-module-container/REPORT.json.gz'),str(installed)],{}),
 ('ssa',[str(pinned),'-I','-S','-B','/tmp/hia-core-ssa-1888/replay_installed.py'],{'HIA_SSA_INSTALLED':str(installed),'HIA_SSA_FIXTURES':str(base/'hia-root-1788-convergence'),'HIA_DOT_MULTI_OWNER_OUTPUT':str(d/'ssa-observations')})
]:
 out=d/(label+'-owner');out.mkdir();(out/'tmp').mkdir();(out/'home').mkdir()
 env={'PATH':'','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC',**extra}
 r=run_owned(cmd,cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 print(label,r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-1200:]);print((out/'stderr.log').read_text()[-1000:]);assert r['returncode']==0 and r['cleanup']['observed_echild']
