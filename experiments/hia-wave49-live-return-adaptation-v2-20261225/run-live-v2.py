"""Fixed one actual closed-source HIARET02 live qualifier; parent clearance required."""
from pathlib import Path
import hashlib,json,os,subprocess
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave41-extracted/hia_core-0.3.0')
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert H(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json')=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
archive,=(ROOT/'hia-wave41-immutable-byte-author-joint-prep/sdist-wheel/sdist').glob('*.tar.gz');assert H(archive)=='a26f7777a4caad293be05bb0eee942b216843a56e8b0b764e3314ac5396e002d'
D=W/'actual-live';D.mkdir(exist_ok=False);out=D/'output';home=Path('/tmp/hia-wave49-live-return-home-corrected1');home.mkdir(exist_ok=False);tmp=home/'tmp';tmp.mkdir()
S=ROOT/'hia-wave17-author-helper-selections';M=S/'selection-map.json';J=ROOT/'hia-author-environment-join-package-2030/helper-recovery/manifest.json';LM=ROOT/'hia-author-layout-planner-prep/selection/manifest.json';MAP5=ROOT/'hia-wave24-original-author-package-prep/selection-map.json'
SA=ROOT/'hia-wave28-native-statement-live-compose-prep/selection/manifest.json';RA=ROOT/'hia-author-residual-expression-classifier-prep/selection/manifest.json'
OPR=ROOT/'hia-author-memo-operation-materializer-prep';OPMAN=OPR/'selection/manifest.json';PRIOR16=ROOT/'hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz';PRIOR17=OPR/'live-proof/REPORT.json.gz'
ENV=ROOT/'hia-wave34-native-envelope-live-compose-prep';ENVMAN=ENV/'selection/manifest.json';ENVLEAF=ROOT/'hia-wave32-native-author-envelope-writer-prep/actual312/REPORT.json.gz'
OPJ=ROOT/'hia-author-operation-json-fragment-prep';OPJMAN=OPJ/'selection/manifest.json';OPJROWS=OPJ/'proof/ROWS.json.gz';OPJBYTES=OPJ/'proof/OP-ROWS.bin.gz'
exe='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python'
env={'PATH':'','HOME':str(home),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
args=[exe,'-I','-S','-B',W/'qualify-live-v2.py',R,R,MAP5,M,J,LM,SA,RA,OPMAN,ENVMAN,OPJMAN,PRIOR16,PRIOR17,ENVLEAF,OPJROWS,OPJBYTES,out,'19',W/'overlay']
with (D/'actual.stdout').open('wb') as stdout,(D/'actual.stderr').open('wb') as stderr:
    p=subprocess.run(list(map(str,args)),cwd=D,env=env,stdout=stdout,stderr=stderr,timeout=480)
(D/'PROCESS.json').write_text(json.dumps({'exit':p.returncode,'stdout_sha256':H(D/'actual.stdout'),'stderr_sha256':H(D/'actual.stderr'),'exact_source_sdist_sha256':H(archive)},indent=2)+'\n')
print('selected19 return adaptation v2',p.returncode,flush=True)
assert p.returncode==0,(D/'actual.stderr').read_bytes()[-4000:]
