"""Read-only original current cold preflight; no run or gate edits."""
import argparse,hashlib,json,os,pathlib,sys
from datetime import datetime,timezone
p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--out-parent',type=pathlib.Path,required=True);p.add_argument('--evidence',type=pathlib.Path,required=True);a=p.parse_args()
s=a.source.resolve();d=a.out_parent.resolve();assert d.is_dir()
sha=lambda q:hashlib.file_digest(q.open('rb'),'sha256').hexdigest()
c=s/'docs/HIA_SELFHOST_CORE_SUPPORT.json';assert sha(c)=='bea82e6831c3848170f0a03f6bb34b15e68e938859b5b05d16fb7f6edd2c2ddd'
m=json.load(c.open())['source_identity']['files'];assert len(m)==5496 and all(sha(s/n)==h for n,h in m.items())
manifest={**m,'docs/HIA_SELFHOST_CORE_SUPPORT.json':sha(c)};ident=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest();assert ident=='7722745aa88f7085f8af325daee8b286724925d497f2aaee9db842a1e72a7d90'
v=os.statvfs(d);b=v.f_frsize*v.f_bavail;assert b>=1_200_000_000 and v.f_favail>=20000
assert sha(pathlib.Path(sys.executable))=='ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796'
assert sha(s/'tools/hia_selfhost_process_owner.py')=='415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea'
assert sha(s/'tools/replay_hia_selfhost_cold.py')=='732e93ce69fc997e9d9cb11aed89d015045f0a2f06c1962ea1134cc9359da38b'
assert sha(s/'tools/qualify_hia_selfhost.py')=='096649b96b00ef2d67aefecde9237980e42ac4c480d9eb3a6af8f22f7d03c740'
j={'status':'EXACT_CURRENT_PREFLIGHT_PASS_NOT_STARTED','source_tree':'bd681547c4ae5c22ce911c5cc77cce1fdb72931d','support_sha256':sha(c),'source_files':len(m),'source_manifest_sha256':ident,'source_manifest_files':len(manifest),'source_bytes':sum((s/n).stat().st_size for n in m)+c.stat().st_size,'actual_free_bytes_for_unprivileged_user':b,'actual_free_inodes':v.f_favail,'minimum_free_bytes':1_200_000_000,'minimum_free_inodes':20000,'observation_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version,'python_binary_sha256':sha(pathlib.Path(sys.executable)),'original_owner_sha256':sha(s/'tools/hia_selfhost_process_owner.py'),'original_cold_wrapper_sha256':sha(s/'tools/replay_hia_selfhost_cold.py'),'original_qualification_worker_sha256':sha(s/'tools/qualify_hia_selfhost.py'),'qualification_seconds':180,'cleanup_seconds':3,'source_or_gate_modified':False,'current_matching_cold_admission':False}
with a.evidence.open('x') as f:json.dump(j,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps(j,sort_keys=True))
