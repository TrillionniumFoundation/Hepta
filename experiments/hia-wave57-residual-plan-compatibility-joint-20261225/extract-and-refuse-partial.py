"""Independently extract all actual sdist members and observe unchanged full-source validator refusal."""
import hashlib,json,os,stat,subprocess,sys,tarfile
from pathlib import Path
W=Path(__file__).resolve().parent;P=W/'sdist-wheel';S=Path('/tmp/hia-wave57-residual-plan-compatibility-joint/source');dest=Path('/tmp/hia-wave57-extracted');dest.mkdir(exist_ok=False)
h=lambda b:hashlib.sha256(b).hexdigest()
report=json.loads((P/'SDIST-READBACK.json').read_bytes());members=report['member_details'];archive,= (P/'sdist').glob('*.tar.gz');assert h(archive.read_bytes())==report['archive']['sha256'];expected=json.loads((W/'EXPECTED-PACKAGE-DELTA.json').read_bytes());assert len(members)==expected['expected_sdist_members'] and report['source_support_present_count']==expected['expected_sdist_support_present'] and report['source_support_missing_count']==expected['expected_sdist_support_missing']
with tarfile.open(archive,'r:gz') as t:
 seen=set();root=None
 for m in t.getmembers():
  path=Path(m.name);assert not path.is_absolute() and '..' not in path.parts
  if root is None:root=path.parts[0]
  assert path.parts[0]==root
  if m.isdir():continue
  assert m.isfile() and len(path.parts)>1;relative=Path(*path.parts[1:]).as_posix();assert relative not in seen;seen.add(relative)
  rec=members[relative];b=t.extractfile(m).read();assert len(b)==rec['bytes'] and h(b)==rec['sha256'] and m.mode==int(rec['mode'],8)
  out=dest/path;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(b);out.chmod(m.mode)
 assert seen==set(members)
R=dest/root
actual={p.relative_to(R).as_posix() for p in R.rglob('*') if p.is_file()};assert actual==set(members)
for n,rec in members.items():
 p=R/n;assert not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==int(rec['mode'],8) and h(p.read_bytes())==rec['sha256']
res={'status':'ACTUAL_ALL_FROZEN_SDIST_EXTRACTED_MEMBERS_EXACT','archive_sha256':report['archive']['sha256'],'actual_regular_files':len(actual),'bytes_modes_exact':True,'actual_extracted_root':str(R),'source_support_present_count':expected['expected_sdist_support_present'],'source_support_missing_count':expected['expected_sdist_support_missing']}
(P/'EXTRACTED-READBACK.json').write_text(json.dumps(res,indent=2)+'\n')
# Original full validator is loaded from the exact full source, not replaced in the incomplete sdist.
cmd="import json,pathlib,sys; sys.path.insert(0,sys.argv[1]); from tools.hia_selfhost_contract import validated_snapshot; r=pathlib.Path(sys.argv[2]);\ntry: validated_snapshot(r)\nexcept FileNotFoundError as e: print(json.dumps({'type':type(e).__name__,'message':str(e)}))\nelse: raise AssertionError('bounded sdist unexpectedly admitted as full source')"
env={'PATH':'','HOME':str(dest),'TMPDIR':str(dest),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
p=subprocess.run([sys.executable,'-I','-S','-B','-c',cmd,str(S),str(R)],cwd=dest,env=env,capture_output=True,timeout=120);assert p.returncode==0,p.stderr
ref=json.loads(p.stdout);assert ref['type']=='FileNotFoundError' and '.github/workflows/hia-formal.yml' in ref['message']
out={'status':'ORIGINAL_FULL_SOURCE_VALIDATOR_REFUSED_PARTIAL_SDIST','actual_refusal':ref,'actual_declared_support_sha256':h((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'partial_source_admitted':False,'validator_source_sha256':h((S/'tools/hia_selfhost_contract.py').read_bytes())};(P/'FULL-VALIDATOR-REFUSAL.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'extract':res,'refusal':out}))
