"""Original 180+3 owner for actual union source/installed composition and prior controls."""
from pathlib import Path
import argparse,sys,os,json,hashlib,zipfile
a=argparse.ArgumentParser()
for k in ('source','installed','wheel','output'):
    a.add_argument('--'+k,type=lambda x:Path(x).resolve(),required=True)
for k in ('support-sha256','wheel-sha256','source-tree','source-commit'):
    a.add_argument('--'+k,required=True)
a.add_argument('--mode',choices=('source','installed'),required=True)
a.add_argument('--what',choices=('joint','prior'),required=True)
args=a.parse_args()
d=Path(__file__).resolve().parent;root=args.source;out=args.output
out.mkdir();(out/'home').mkdir();(out/'tmp').mkdir()
sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
pinned='/workspace/scratch/686d2b155c4e/hia-cpython3144-sqlite-local-1224/runtime/python'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if sha(args.wheel)!=args.wheel_sha256 or sha(root/'docs/HIA_SELFHOST_CORE_SUPPORT.json')!=args.support_sha256:
    raise ValueError('same exact source and wheel required')
with zipfile.ZipFile(args.wheel) as z:
    names=z.namelist()
    if z.testzip() is not None or len(names)!=len(set(names)):raise ValueError('actual wheel CRC')
    count=sum(n.startswith('hepta/') and not n.endswith('/') for n in names);crc=len(names)
source_count=len(json.loads((root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())['source_identity']['files'])+1
product=root if args.mode=='source' else args.installed
env={'PATH':'' if args.mode=='installed' else '/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC',
      'HIA_COMPOSITION_PRODUCT':str(product),'HIA_EOF_MODE':args.mode,'HIA_EOF_OUTPUT':str(out/'observations'),
      'HIA_PRETTY_PRODUCT_SOURCE':str(root),'HIA_MAP_INSTALLED':str(args.installed),'HIA_MAP_WHEEL':str(args.wheel),
      'HIA_MAP_WHEEL_SHA':args.wheel_sha256,'HIA_MAP_CRC_COUNT':str(crc),'HIA_MAP_HEPTA_COUNT':str(count),
      'HIA_GRAPH_SOURCE_COUNT':str(source_count),'HIA_GRAPH_BASE_COMMIT':args.source_commit,'HIA_GRAPH_BASE_TREE':args.source_tree,
      'HIA_GRAPH_COLD_TREE':'7810847030ded065657b5c115b4908ddfc9bd01b'}
argv=[pinned,'-I','-S','-B'] if args.mode=='installed' else [pinned,'-B']
if args.what=='joint':
    fixture='/workspace/scratch/686d2b155c4e/hia-line-span-lane/proof'
    argv += [str(d/'qualify_graph_display.py'),'--artifacts',str(d/'artifacts-local.json'),'--fixtures',fixture,'--prior-report',fixture+'/REPORT.json',
        '--cli-prior-report','/tmp/hia1888-pure-cli-json-combo/source-rerun/observations/report.json',
        '--cli-fixtures','/tmp/hia24d-current/1888-pure-cli-pinned-assembly/observations',
        '--cli-extra-fixtures','/tmp/hia1888-pure-cli-json-combo/inputs',
        '--source-root',str(root),'--installed-root',str(args.installed),'--wheel',str(args.wheel),
        '--support-sha256',args.support_sha256,'--wheel-sha256',args.wheel_sha256,'--source-tree',args.source_tree,'--source-commit',args.source_commit,
        '--product-mode',args.mode,'--output',str(out/'observations')]
else:
    argv += [str(d/'replay_prior_graph.py')]
r=run_owned(argv,cwd=root,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
print(r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-2000:]);print((out/'stderr.log').read_text()[-2000:])
raise SystemExit(0 if r['returncode']==0 and r['cleanup']['observed_echild'] else 1)
