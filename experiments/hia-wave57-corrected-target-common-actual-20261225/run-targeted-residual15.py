"""Unchanged exact W53 residual15 command on parent-approved W57 sdist + wheel."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path('<WORKSPACE>');R,P,out=map(lambda x:Path(x).resolve(),sys.argv[1:4])
mode='source' if R==P else 'installed';p312=Path('<PINNED-PYTHON>')
H=lambda b:hashlib.sha256(b).hexdigest()
assert H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
tool=R/'tools/qualify_hia_author_residual_expression_live.py'
# Original test unchanged; pin byte SHA independently observed in W53 extraction and W57 full source.
assert H(tool.read_bytes())=='183138990c4e34df10ef4f4052c2d7aa726d8904b6f9fcba0d9b0325157c542c'
assert H((P/'hepta/hia_author_residual_expression_native.py').read_bytes())=='8de81b49513945d71231b2b53fbb02fe3380272de1c37f6f673dc31d0c6f4fca'
S=ROOT/'hia-wave17-author-helper-selections';M=S/'selection-map.json';J=ROOT/'hia-author-environment-join-package-2030/helper-recovery/manifest.json';LM=ROOT/'hia-author-layout-planner-prep/selection/manifest.json';A=ROOT/'hia-wave24-original-author-package-prep';MAP5=A/'selection-map.json';B=ROOT/'hia-author-inline-branch-prep';RC=ROOT/'hia-author-residual-expression-classifier-prep';RA=RC/'selection/manifest.json';PRIOR14=B/'compose14-proof/REPORT.json.gz';ORACLE=ROOT/'hia-wave26-original-statement-action-capture-prep/actual312/REPORT.json.gz';RESCAP=ROOT/'hia-author-residual-expression-capture-prep/actual312/REPORT.json.gz';V2=RC/'proof-v2/ROWS.json.gz';LEX=ROOT/'hia-wave20-native-author-lexer-prep/actual312/actual-original-token-ledger.bin.gz';HDR=ROOT/'hia-wave21-native-author-module-structure-prep/actual312/actual-module-plan.bin.gz'
out.mkdir(parents=True,exist_ok=False);home=out/'home';home.mkdir();tmp=out/'tmp';tmp.mkdir()
env={'PATH':'','HOME':str(home),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
args=['--root',R,'--package',P,'--map5',MAP5,'--map6',M,'--join',J,'--layout',LM,'--lex',LEX,'--module-header',HDR,'--prior14',PRIOR14,'--prior-statement',ORACLE,'--prior-capture',RESCAP,'--v2-rows',V2,'--residual-manifest',RA,'--output',out/'residual15']
argv=[str(p312),'-I','-S','-B',str(tool),*map(str,args)]
p=subprocess.run(argv,cwd=out,env=env,capture_output=True,timeout=480)
logs={}
for k,b in [('stdout',p.stdout),('stderr',p.stderr)]:
 (out/f'residual15.{k}').write_bytes(b);logs[k]={'bytes':len(b),'sha256':H(b)}
(out/'processes.json').write_text(json.dumps([{'label':'residual15','exit':p.returncode,'logs':logs}],indent=2)+'\n')
(out/'EXACT-COMMAND.json').write_text(json.dumps({'argv':argv,'mode':mode,'env':env,'original_qualifier_sha256':H(tool.read_bytes()),'same_original_timeout_seconds':480},sort_keys=True,indent=2)+'\n')
print(mode,'residual15',p.returncode,flush=True)
assert p.returncode==0,p.stderr[-2500:]
