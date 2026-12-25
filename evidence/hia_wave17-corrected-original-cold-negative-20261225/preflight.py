"""Preflight exact corrected candidate cold qualification; no owner/gate edits."""
import argparse,hashlib,json,os,pathlib,subprocess,sys
from datetime import datetime,timezone
p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--out-parent',type=pathlib.Path,required=True);p.add_argument('--evidence',type=pathlib.Path,required=True);a=p.parse_args()
s=a.source.resolve();d=a.out_parent.resolve();assert d.is_dir()
sha=lambda q:hashlib.file_digest(q.open('rb'),'sha256').hexdigest()
c=s/'docs/HIA_SELFHOST_CORE_SUPPORT.json';assert sha(c)=='1fa883a4d4c65a683ab4bece16c38b233f13afe09cca700f8ecc2f843a1d1c55'
m=json.load(c.open())['source_identity']['files'];assert len(m)==5453 and all(sha(s/n)==h for n,h in m.items())
v=os.statvfs(d);b=v.f_frsize*v.f_bavail;assert b>=1_200_000_000 and v.f_favail>=20000
j={'status':'EXACT_PREFLIGHT_PASS','source_tree':'a91e3045f3651eee6e3c2403e4f7f5e81ad521d4','support_sha256':sha(c),'source_files':len(m),'actual_free_bytes_for_unprivileged_user':b,'actual_free_inodes':v.f_favail,'minimum_free_bytes':1_200_000_000,'observation_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version,'python_binary_sha256':sha(pathlib.Path(sys.executable)),'original_owner_sha256':sha(s/'tools/hia_selfhost_process_owner.py'),'original_cold_wrapper_sha256':sha(s/'tools/replay_hia_selfhost_cold.py'),'qualification_seconds':180,'cleanup_seconds':3,'source_or_gate_modified':False}
a.evidence.write_text(json.dumps(j,sort_keys=True,indent=2)+'\n');print(json.dumps(j,sort_keys=True))
