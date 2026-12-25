from pathlib import Path
import os,sys
d=Path(__file__).resolve().parent
recovered=Path('/workspace/scratch/686d2b155c4e/hia-wave17-recovered')
root=recovered/'historical-source'
mode=sys.argv[1];out=d/(mode+'-owner'+(sys.argv[2] if len(sys.argv)>2 else ''));out.mkdir();(out/'tmp').mkdir();(out/'home').mkdir()
sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
py='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python'
env={'PATH':'/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONPATH':str(root),
     'HIA_ARENA_PROOF_ROOT':str(d),'HIA_ARENA_COLD_RECEIPT':str(recovered/'2017-cold.json'),'HIA_ARENA_B3':str(recovered/'recovered-historical-B3.image.bin')}
for k in ('HIA_ARENA_DECODER_MANIFEST','HIA_ARENA_HISTORICAL_DECODER_MANIFEST','HIA_ARENA_PRIOR_CLI_FIXTURES'):
    if k in os.environ:env[k]=os.environ[k]
r=run_owned([py,'-B',str(d/({'build':'arena_author.py','decoder':'decoder_rebuild.py','test':'verify_arena.py'}[mode]))],cwd=root,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
print(r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-2000:]);print((out/'stderr.log').read_text()[-2000:]);raise SystemExit(0 if r['returncode']==0 and r['cleanup']['observed_echild'] else 1)
