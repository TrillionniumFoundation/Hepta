"""Only approved exact binary timing duplicates after verified remote archive, keep exact local stock originals."""
if not __debug__:raise SystemExit('active assertions required')
from pathlib import Path
import json,hashlib,gzip,zipfile,stat,shutil
W=Path(__file__).resolve().parents[1];P=W/'timing-publication';H=lambda b:hashlib.sha256(b).hexdigest();custody=json.loads((P/'REMOTE-CUSTODY.json').read_bytes());assert custody['status']=='REMOTE_ALL_EXACT_TIMING_APPEND_FILES_VERIFIED' and custody['all_remote_bytes_verified'] is True and custody['archive_sha256']=='eff6f431a4dde6f5f8ca68c7279e0e3521dbd5c28a18dd7ef11f4ea6a9e325ae' and custody['prior_correctness_archive_sha256']=='eceb0ba55272e48894f81fa2ea92349cd7eef1cd2cf0351983c9d07f11f84b7e' and not(P/'LOCAL-DUPLICATE-RECLAIM.json').exists()
new=P/'PUBLIC-TIMING.zip';old=W/'publication/PUBLIC-RAW.zip';assert H(new.read_bytes())==custody['archive_sha256'] and H(old.read_bytes())==custody['prior_correctness_archive_sha256']
with zipfile.ZipFile(new)as z:
 raw=gzip.decompress(z.read('ACTUAL-TIMING-PATH-MAPPING.json.gz'));assert H(raw)=='3507448a5b338ccbcf4abb0305777ca904cda47cfaa16192a7797501d9d568eb';m=json.loads(raw);rows=[x['immutable_prior_payload']for x in m['all_named_files'].values()if 'immutable_prior_payload'in x]
assert len(rows)==384 and sum(x['bytes']for x in rows)==198885616

def pair(row):
 p=W/row['path'];q=W/row['prior_exact_local_path'];assert row['path'].startswith('timing/')and '/actual/'in row['path']and p.suffix in ('.bin','.o','.elf') and row['prior_exact_local_path']=='correctness/00-stock/actual/'+row['path'].split('/actual/',1)[1] and not p.is_symlink()and not q.is_symlink()and stat.S_ISREG(p.stat().st_mode)and stat.S_ISREG(q.stat().st_mode)and stat.S_IMODE(p.stat().st_mode)==stat.S_IMODE(q.stat().st_mode)==row['mode'];a=p.read_bytes();assert q.read_bytes()==a and len(a)==row['bytes'] and H(a)==row['sha256'];return p,q,a
with zipfile.ZipFile(old)as z:
 for row in rows:
  p,q,a=pair(row);assert z.read(row['prior_archive_member'])==a
 before=shutil.disk_usage(W).free;removed=[]
 for row in rows:
  p,q,a=pair(row);assert z.read(row['prior_archive_member'])==a;p.unlink();assert not p.exists()and H(q.read_bytes())==row['sha256'];removed.append(row)
 after=shutil.disk_usage(W).free
r={'status':'PASS_EXACT_TIMING_BINARY_DUPLICATES_ONLY_RECLAIMED','remote_head':custody['remote_head'],'remote_tree':custody['remote_tree'],'remote_pr':custody['remote_pr'],'timing_archive_sha256':custody['archive_sha256'],'prior_correctness_archive_sha256':custody['prior_correctness_archive_sha256'],'mapping_raw_sha256':H(raw),'removed_files':len(removed),'removed_bytes':sum(x['bytes']for x in removed),'before_free_bytes':before,'after_free_bytes':after,'removed':removed,'all_unique_logs_receipts_and_raw_preserved':True};(P/'LOCAL-DUPLICATE-RECLAIM.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items()if k!='removed'},sort_keys=True))
