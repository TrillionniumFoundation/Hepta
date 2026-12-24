from pathlib import Path
import sys,os,json,hashlib,zipfile
d=Path('/tmp/hia-native-graph-1999');root=d/'source-projection';mode=sys.argv[1];what=sys.argv[2];out=d/(mode+'-'+what+'-owner'+(sys.argv[3] if len(sys.argv)>3 else ''));out.mkdir();(out/'home').mkdir();(out/'tmp').mkdir()
sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
pinned='/workspace/scratch/686d2b155c4e/hia-cpython3144-sqlite-local-1224/runtime/python'
w,=(d/'package-wheel/wheels').glob('*.whl')
with zipfile.ZipFile(w) as z:
 members=z.namelist();count=sum(n.startswith('hepta/') and not n.endswith('/') for n in members);crc=len(members)
product=root if mode=='source' else d/'package-wheel/installed'
env={'PATH':'' if mode=='installed' else '/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC',
'HIA_EOF_MODE':mode,'HIA_EOF_OUTPUT':str(out/'observations'),'HIA_PRETTY_PRODUCT_SOURCE':str(root),'HIA_MAP_INSTALLED':str(d/'package-wheel/installed'),
'HIA_MAP_WHEEL':str(w),'HIA_MAP_WHEEL_SHA':hashlib.sha256(w.read_bytes()).hexdigest(),'HIA_MAP_CRC_COUNT':str(crc),'HIA_MAP_HEPTA_COUNT':str(count),
'HIA_GRAPH_PRODUCT':str(product),'HIA_GRAPH_RAW_OUTPUT':str(out/'raw-report.json'),'HIA_GRAPH_SOURCE_COUNT':'5396','HIA_GRAPH_BASE_COMMIT':os.environ.get('HIA_GRAPH_BASE_COMMIT','UNPUBLISHED_EXACT_CORRECTED_TREE'),'HIA_GRAPH_BASE_TREE':'a8fab7c04fc24266816c5fe52590471bc5bfc058','HIA_GRAPH_COLD_TREE':'7810847030ded065657b5c115b4908ddfc9bd01b'}
args=[pinned,'-I','-S','-B'] if mode=='installed' else [pinned,'-B']
script='verify_graph_package.py' if what=='raw' else 'replay_graph_cli.py'
r=run_owned(args+[str(d/'local-package'/script)],cwd=root,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
print(r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-1000:]);print((out/'stderr.log').read_text()[-2000:]);raise SystemExit(0 if r['returncode']==0 and r['cleanup']['observed_echild'] else 1)
