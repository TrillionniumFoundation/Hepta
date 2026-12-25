"""Exact deterministic full source-support export; separate from developer sdist and cold execution."""
from pathlib import Path
import gzip,hashlib,io,json,os,stat,subprocess,sys,tarfile
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave53-joint-flat-native-author-package/source');scratch=Path('/tmp/hia-wave55-common-flat-full-source-support');scratch.mkdir();sha=lambda b:hashlib.sha256(b).hexdigest();tree=json.loads((ROOT/'hia-wave53-joint-flat-native-author-package-prep/FROZEN-JOINT-SOURCE-TREE.json').read_bytes());assert tree['tree']=='07445d74c6c08fa2f0f4766a092e488be4d767e8'
# Original validator runs on exact checked-in source, no cold worker is launched.
sys.path.insert(0,str(R));from tools.hia_selfhost_contract import validated_snapshot,CONTRACT_PATH
contract,manifest=validated_snapshot(R);assert len(manifest)==5558 and manifest[CONTRACT_PATH]==tree['source_support_sha256'];assert len(contract['source_identity']['files'])==5557
rawrows={}
for name,digest in sorted(manifest.items()):
 p=R/name;assert not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(R);raw=p.read_bytes();assert sha(raw)==digest;mode=stat.S_IMODE(p.stat().st_mode);assert mode in (0o644,0o755);rawrows[name]={'sha256':digest,'bytes':len(raw),'mode':oct(mode)}
def build(archive,source):
 with archive.open('xb') as f,gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=6) as gz,tarfile.open(mode='w',fileobj=gz,format=tarfile.PAX_FORMAT) as t:
  for name,row in sorted(rawrows.items()):
   data=(source/name).read_bytes();assert sha(data)==row['sha256'] and len(data)==row['bytes'];m=tarfile.TarInfo('source/'+name);m.size=len(data);m.mode=int(row['mode'],8);m.mtime=0;m.uid=m.gid=0;m.uname=m.gname='';t.addfile(m,io.BytesIO(data))
archive=W/'FULL-SOURCE-SUPPORT.tar.gz';build(archive,R);ex=scratch/'extracted';ex.mkdir()
with tarfile.open(archive,'r:gz') as t:
 ms=t.getmembers();assert len(ms)==len(rawrows) and {m.name for m in ms}=={'source/'+n for n in rawrows}
 for m in ms:assert m.isfile() and m.mode==int(rawrows[m.name.removeprefix('source/')]['mode'],8)
 t.extractall(ex,filter='data')
E=ex/'source';assert {p.relative_to(E).as_posix() for p in E.rglob('*') if p.is_file()}==set(rawrows)
for n,row in rawrows.items():
 p=E/n;assert sha(p.read_bytes())==row['sha256'] and p.stat().st_size==row['bytes'] and stat.S_IMODE(p.stat().st_mode)==int(row['mode'],8),n
replay=scratch/'second.tar.gz';build(replay,E);assert archive.read_bytes()==replay.read_bytes()
validator='import pathlib,sys,json,hashlib; r=pathlib.Path(sys.argv[1]); sys.path.insert(0,str(r)); from tools import hia_selfhost_contract as c; assert pathlib.Path(c.__file__).resolve().is_relative_to(r); actual,files=c.validated_snapshot(r); assert len(files)==5558 and len(actual["source_identity"]["files"])==5557; print(json.dumps({"status":"ORIGINAL_FULL_SOURCE_VALIDATOR_ACTUAL_PASS","source_support_sha256":hashlib.sha256((r/c.CONTRACT_PATH).read_bytes()).hexdigest(),"actual_manifest_count":len(files),"actual_validator_origin":str(pathlib.Path(c.__file__).resolve()),"actual_manifest_sha256":hashlib.sha256(json.dumps(files,sort_keys=True,separators=(",",":")).encode()).hexdigest()},sort_keys=True))'
env={'PATH':'','HOME':str(scratch),'TMPDIR':str(scratch),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'};p=subprocess.run([sys.executable,'-I','-S','-B','-c',validator,str(E)],cwd=scratch,env=env,capture_output=True,timeout=120);(W/'ORIGINAL-VALIDATOR.stdout').write_bytes(p.stdout);(W/'ORIGINAL-VALIDATOR.stderr').write_bytes(p.stderr);assert p.returncode==0,p.stderr;read=json.loads(p.stdout);assert read['source_support_sha256']==tree['source_support_sha256'];assert read['actual_manifest_sha256']==sha(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode())
report={'status':'DETERMINISTIC_FULL_SOURCE_SUPPORT_ARCHIVE_ACTUAL_ORIGINAL_VALIDATOR_PASS','source_tree':tree['tree'],'source_support_sha256':tree['source_support_sha256'],'actual_pinned_regular_members':len(rawrows),'actual_member_bytes':sum(x['bytes'] for x in rawrows.values()),'actual_archive':{'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes())},'original_validator':read,'actual_validator_exit':p.returncode,'actual_validator_stdout_sha256':sha(p.stdout),'actual_validator_stderr_sha256':sha(p.stderr),'two_independent_archives_byte_equal':True,'all_extracted_modes_bytes_exact':True,'member_rows':rawrows,'developer_sdist_changed':False,'cold_worker_launched':False,'matching_current_cold':False,'formal_qualified':False,'release_qualified':False,'default_changed':False}
(W/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='member_rows'},sort_keys=True))
