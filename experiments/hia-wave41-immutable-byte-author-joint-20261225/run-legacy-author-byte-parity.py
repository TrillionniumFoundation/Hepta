"""Run the prior explicit selected18/19 qualifier on the actual extracted sdist and its installed wheel."""
import hashlib,json,os,sys,subprocess
from pathlib import Path
W=Path(__file__).resolve().parent;ROOT=W.parent
R=Path('/tmp/hia-wave41-extracted/hia_core-0.3.0')
JOINT=W
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
archive,=(W/'sdist-wheel/sdist').glob('*.tar.gz');assert h(archive)=='a26f7777a4caad293be05bb0eee942b216843a56e8b0b764e3314ac5396e002d'
assert h(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json')=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
assert (R/'tools/qualify_hia_original_author_source_envelope_native.py').read_bytes()==(Path('/tmp/hia-wave41-immutable-byte-author-joint/source')/'tools/qualify_hia_original_author_source_envelope_native.py').read_bytes()
mode=sys.argv[1];version=sys.argv[2];assert mode in ('source','installed') and version in ('18','19')
P=R if mode=='source' else JOINT/'sdist-wheel/installed'
dest=Path('/tmp/hia-wave41-immutable-byte-author-joint')/('legacy-selected'+version+'-'+mode);dest.mkdir(exist_ok=False)
home=dest/'home';home.mkdir();tmp=dest/'tmp';tmp.mkdir();out=dest/'output'
S=ROOT/'hia-wave17-author-helper-selections';M=S/'selection-map.json';J=ROOT/'hia-author-environment-join-package-2030/helper-recovery/manifest.json';LM=ROOT/'hia-author-layout-planner-prep/selection/manifest.json';MAP5=ROOT/'hia-wave24-original-author-package-prep/selection-map.json'
SA=ROOT/'hia-wave28-native-statement-live-compose-prep/selection/manifest.json';RA=ROOT/'hia-author-residual-expression-classifier-prep/selection/manifest.json'
OPR=ROOT/'hia-author-memo-operation-materializer-prep';OPMAN=OPR/'selection/manifest.json';PRIOR16=ROOT/'hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz';PRIOR17=OPR/'live-proof/REPORT.json.gz'
ENV=ROOT/'hia-wave34-native-envelope-live-compose-prep';ENVMAN=ENV/'selection/manifest.json';ENVLEAF=ROOT/'hia-wave32-native-author-envelope-writer-prep/actual312/REPORT.json.gz'
OPJ=ROOT/'hia-author-operation-json-fragment-prep';OPJMAN=OPJ/'selection/manifest.json';OPJROWS=OPJ/'proof/ROWS.json.gz';OPJBYTES=OPJ/'proof/OP-ROWS.bin.gz'
exe='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python'
env={'PATH':'','HOME':str(home),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
args=[exe,'-I','-S','-B',R/'tools/qualify_hia_original_author_source_envelope_native.py',R,P,MAP5,M,J,LM,SA,RA,OPMAN,ENVMAN,OPJMAN,PRIOR16,PRIOR17,ENVLEAF,OPJROWS,OPJBYTES,out,version]
with (dest/'actual.stdout').open('wb') as stdout,(dest/'actual.stderr').open('wb') as stderr:
 p=subprocess.run(list(map(str,args)),cwd=dest,env=env,stdout=stdout,stderr=stderr,timeout=480)
print(mode,version,p.returncode,flush=True)
assert p.returncode==0,(dest/'actual.stderr').read_bytes()[-2000:]
