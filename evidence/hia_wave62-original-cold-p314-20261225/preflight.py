"""Read-only exact Wave41 cold source/runtime/space check; never executes the owner."""
import argparse,hashlib,json,os,pathlib,subprocess,sys
from datetime import datetime,timezone
p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--git-object-repo',type=pathlib.Path,required=True);p.add_argument('--runtime',type=pathlib.Path,required=True);p.add_argument('--out-parent',type=pathlib.Path,required=True);p.add_argument('--durable-parent',type=pathlib.Path,required=True);p.add_argument('--evidence',type=pathlib.Path,required=True);a=p.parse_args()
s=a.source.resolve();g=a.git_object_repo.resolve();r=a.runtime.resolve();f=json.loads(pathlib.Path(__file__).with_name('prereg.json').read_bytes());h=lambda b:hashlib.sha256(b).hexdigest();sha=lambda q:h(q.read_bytes());digest=lambda v:h(json.dumps(v,separators=(',',':')).encode())
assert f['status']=='FROZEN_NOT_STARTED' and f['all_current_original_source_author_and_source_installed_gates_pass'] is True and f['current_source_evidence_parent'] and f['current_source_original_author_report_sha256']
assert sys.implementation.name=='cpython' and tuple(sys.version_info[:3])==(3,14,4) and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
rt=f['runtime'];assert pathlib.Path(sys.executable).resolve()==(r/'python').resolve() and sha(r/'python')==rt['binary_sha256'] and sha(r/'pybuilddir.txt')==rt['pybuilddir_sha256']
def roster(base,files):
 rows=[(p.relative_to(base).as_posix(),p.stat().st_size,sha(p))for p in sorted(files)if p.is_file()]
 return len(rows),sum(x[1] for x in rows),digest(rows)
lib=(r/'Lib').resolve();ext=r/'build/lib.linux-x86_64-3.14'
assert roster(lib,lib.rglob('*'))==(rt['stdlib_file_count'],rt['stdlib_bytes'],rt['stdlib_roster_sha256'])
assert roster(ext,ext.iterdir())==(rt['extension_count'],rt['extension_bytes'],rt['extension_roster_sha256'])
assert sha(ext/'_sqlite3.cpython-314-x86_64-linux-gnu.so')==rt['fresh_recovered_sqlite_extension_sha256']
rows=[x for x in subprocess.check_output(['git','-C',str(g),'ls-tree','-rz',f['source_tree']]).split(b'\0')if x]
assert len(rows)==f['source_tree_leaf_count'];checked=[];expected=set()
for x in rows:
 a0,n=x.split(b'\t',1);m,t,oid=a0.decode().split();n=os.fsdecode(n);q=s/n;expected.add(n);assert t=='blob'
 if m=='120000':assert q.is_symlink();b=os.fsencode(os.readlink(q))
 else:
  assert q.is_file() and not q.is_symlink();b=q.read_bytes();assert bool(q.stat().st_mode&0o111)==(m=='100755')
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==oid,n
 checked.append((n,m,oid,len(b),h(b)))
actual=set()
for folder,dirs,files in os.walk(s,followlinks=False):
 for n in files:actual.add(str((pathlib.Path(folder)/n).relative_to(s)))
 for n in tuple(dirs):
  q=pathlib.Path(folder)/n
  if q.is_symlink():actual.add(str(q.relative_to(s)));dirs.remove(n)
assert actual==expected
assert sum(x[3]for x in checked)==f['source_tree_leaf_bytes'] and digest(checked)==f['source_tree_leaf_roster_sha256']
c=s/'docs/HIA_SELFHOST_CORE_SUPPORT.json';support=sha(c);assert support==f['support_sha256'];pins=json.loads(c.read_bytes())['source_identity']['files'];ch={x[0]:x[4]for x in checked};assert len(pins)==f['support_pins'] and all(ch[x]==v for x,v in pins.items());manifest={**pins,'docs/HIA_SELFHOST_CORE_SUPPORT.json':support};assert len(manifest)==f['cold_export_files'] and sum((s/n).stat().st_size for n in manifest)==f['cold_export_bytes'];assert h(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode())==f['cold_export_manifest_sha256']
for path,key in [('tools/replay_hia_selfhost_cold.py','original_wrapper_sha256'),('tools/qualify_hia_selfhost.py','original_qualifier_sha256'),('tools/hia_selfhost_process_owner.py','original_owner_sha256'),('examples/hia_bootstrap/selfhost.hepta','original_selfhost_sha256')]:assert ch[path]==f[key]
out=a.out_parent.resolve();dur=a.durable_parent.resolve();assert out.is_dir() and dur.is_dir() and not (out/'classic.json').exists() and not (out/'classic.cold').exists()
def space(q):
 v=os.statvfs(q);return {'free_bytes':v.f_bavail*v.f_frsize,'free_inodes':v.f_favail}
persistent=space(out);durable=space(dur);assert out.stat().st_dev==dur.stat().st_dev and not out.is_relative_to(pathlib.Path('/tmp'));assert persistent['free_bytes']>=f['protocol']['min_persistent_free_bytes_after_all_package_and_evidence'] and persistent['free_inodes']>=f['protocol']['min_free_inodes']
j={'status':'EXACT_CURRENT_P314_PREFLIGHT_PASS_NOT_STARTED','prereg_sha256':sha(pathlib.Path(__file__).with_name('prereg.json')),'source_tree':f['source_tree'],'source_manifest_sha256':f['cold_export_manifest_sha256'],'python_version':sys.version,'python_binary_sha256':rt['binary_sha256'],'exact_all_source_leaves_support_and_runtime_rosters':True,'persistent_owner_output':persistent,'durable':durable,'utc':datetime.now(timezone.utc).isoformat(),'qualification_seconds':180,'cleanup_seconds':3,'original_phase_workers':2,'new_owner_started':False}
with a.evidence.open('x')as o:json.dump(j,o,sort_keys=True,indent=2);o.write('\n')
print(json.dumps(j,sort_keys=True))
