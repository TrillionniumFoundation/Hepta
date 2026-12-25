"""Remove only approved exact same-path candidate binary duplicates after verified remote custody. Stock copies retained."""
if not __debug__:raise SystemExit('active assertions required')
from pathlib import Path
import json,hashlib,stat,zipfile,os,shutil
W=Path(__file__).resolve().parents[1];P=W/'publication';H=lambda b:hashlib.sha256(b).hexdigest();plan_raw=(P/'LOCAL-ALIAS-PLAN.json').read_bytes();assert H(plan_raw)=='bc08cf7c9b309346237bd9214ea6fd8727573134b07c3351bc2a92173a641e89';plan=json.loads(plan_raw);custody=json.loads((P/'REMOTE-CUSTODY.json').read_bytes());manifest=json.loads((P/'ARCHIVE-MANIFEST.json').read_bytes());assert custody['status']=='REMOTE_ALL_EXACT_DRAFT_FILES_VERIFIED' and custody['archive_sha256']==manifest['archive']['sha256']=='eceb0ba55272e48894f81fa2ea92349cd7eef1cd2cf0351983c9d07f11f84b7e' and custody['local_alias_plan_sha256']==H(plan_raw) and custody['all_remote_sha_verified'] is True and custody['remote_head'] and custody['remote_tree'];assert H((P/'PUBLIC-RAW.zip').read_bytes())==manifest['archive']['sha256'];assert not (P/'LOCAL-DUPLICATE-RECLAIM.json').exists()
assert len(plan['aliases'])==814 and sum(r['bytes']for r in plan['aliases'])==246987742

def pair(r):
 p=W/r['duplicate_path'];q=W/r['retained_exact_local_path'];assert r['duplicate_path'].startswith('correctness/01-candidate/actual/') and r['retained_exact_local_path']==r['duplicate_path'].replace('correctness/01-candidate/actual/','correctness/00-stock/actual/',1) and p.suffix in ('.bin','.o','.elf') and not p.is_symlink() and not q.is_symlink() and stat.S_ISREG(p.stat().st_mode) and stat.S_ISREG(q.stat().st_mode) and stat.S_IMODE(p.stat().st_mode)==stat.S_IMODE(q.stat().st_mode)==r['mode'];a=p.read_bytes();b=q.read_bytes();assert a==b and H(a)==r['sha256'] and len(a)==r['bytes'];return p,q,a
with zipfile.ZipFile(P/'PUBLIC-RAW.zip')as z:
 # Full preflight first; no unlink until every explicit alias and archive member matches.
 for r in plan['aliases']:
  p,q,a=pair(r);assert z.read(r['archive_member'])==a
 before=shutil.disk_usage(W).free;removed=[]
 for r in plan['aliases']:
  p,q,a=pair(r);assert z.read(r['archive_member'])==a;p.unlink();assert not p.exists() and H(q.read_bytes())==r['sha256'];removed.append(r)
 after=shutil.disk_usage(W).free
report={'status':'PASS_EXACT_LOCAL_BINARY_DUPLICATES_ONLY_RECLAIMED','remote_head':custody['remote_head'],'remote_tree':custody['remote_tree'],'remote_pr':custody['remote_pr'],'archive_sha256':custody['archive_sha256'],'local_alias_plan_sha256':H(plan_raw),'removed_files':len(removed),'removed_bytes':sum(r['bytes']for r in removed),'before_free_bytes':before,'after_free_bytes':after,'removed':removed,'all_unique_raw_and_metadata_retained':True}
(P/'LOCAL-DUPLICATE-RECLAIM.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='removed'},sort_keys=True))
