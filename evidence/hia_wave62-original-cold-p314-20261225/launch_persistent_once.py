"""Future one-shot durable launch helper; refuses without finalized exact prereg.
Outside original owner; original cold wrapper/owner/deadline untouched.
No monitoring or supplemental evidence writes while original wrapper runs.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,subprocess,sys
W=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
def durable_write(path,raw):
    with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def fsync_existing(path):
    with path.open('rb')as f:os.fsync(f.fileno())
def check():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--attempt',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);a=p.parse_args()
    frozen=W/'prereg.json';raw=frozen.read_bytes();f=json.loads(raw)
    assert f['status']=='FROZEN_NOT_STARTED' and f['all_current_original_source_author_and_source_installed_gates_pass'] is True and f['current_source_evidence_parent'] and f['current_source_original_author_report_sha256']
    assert H((W/'preflight.py').read_bytes())==f['preflight_script_sha256'] and H((W/'cold-host-sidecar.py').read_bytes())==f['protocol']['sidecar_sha256']
    source=a.source.resolve();runtime=a.runtime.resolve();attempt=a.attempt.resolve();pre=a.preflight.resolve()
    assert attempt.is_dir() and pre.parent==attempt and not attempt.is_relative_to(Path('/tmp')) and not any(q.is_symlink()for q in (a.attempt,*a.attempt.parents))
    preflight=json.loads(pre.read_bytes());assert preflight['status']=='EXACT_CURRENT_P314_PREFLIGHT_PASS_NOT_STARTED' and preflight['prereg_sha256']==H(raw) and preflight['source_tree']==f['source_tree'] and preflight['source_manifest_sha256']==f['cold_export_manifest_sha256'] and preflight['new_owner_started'] is False
    assert not any((attempt/x).exists()for x in ('classic.json','classic.cold','launch-intent.json','host-before.json','host-after.json','classic-terminal.stdout','classic-terminal.stderr','classic-terminal.exit'))
    v=os.statvfs(attempt);assert v.f_bavail*v.f_frsize>=f['protocol']['min_persistent_free_bytes_after_all_package_and_evidence'] and v.f_favail>=f['protocol']['min_free_inodes']
    assert Path(sys.executable).resolve()==(runtime/'python').resolve() and H((runtime/'python').read_bytes())==f['runtime']['binary_sha256'] and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    assert H((source/'tools/replay_hia_selfhost_cold.py').read_bytes())==f['original_wrapper_sha256'] and H((source/'tools/qualify_hia_selfhost.py').read_bytes())==f['original_qualifier_sha256'] and H((source/'tools/hia_selfhost_process_owner.py').read_bytes())==f['original_owner_sha256']
    process_env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
    sidecar=lambda label:subprocess.run([str(runtime/'python'),'-I','-S','-B',str(W/'cold-host-sidecar.py'),'--label',label,'--source-tree',f['source_tree'],'--output-parent',str(attempt),'--out',str(attempt/('host-'+label+'.json'))],env=process_env,check=True)
    sidecar('before');before=json.loads((attempt/'host-before.json').read_bytes())
    cmd=[str(runtime/'python'),'-I','-S','-B',str(source/'tools/replay_hia_selfhost_cold.py'),'--output',str(attempt/'classic.json')]
    with (attempt/'classic-terminal.stdout').open('xb')as out,(attempt/'classic-terminal.stderr').open('xb')as err:
        os.fsync(out.fileno());os.fsync(err.fileno());fsync_existing(pre);fsync_existing(attempt/'host-before.json')
        durable_write(attempt/'launch-intent.json',(json.dumps({'schema':'hepta.hia.original-cold-persistent-launch-intent.v1','prereg_sha256':H(raw),'actual_preflight_sha256':H(pre.read_bytes()),'actual_before_sidecar_sha256':H((attempt/'host-before.json').read_bytes()),'prior_boot_id':before['boot_id'],'command':cmd,'environment':process_env,'utc':datetime.now(timezone.utc).isoformat(),'status':'DURABLE_INTENT_BEFORE_SOLE_OUTER_COMMAND','not_an_owner_terminal_receipt':True,'maximum_attempts':1},sort_keys=True,indent=2)+'\n').encode())
        # Sole start. The original wrapper creates every original owner/phase
        # record directly under this persistent attempt. No extra I/O until
        # returned terminal; a missing return remains unknown.
        result=subprocess.run(cmd,cwd=attempt,env=process_env,stdout=out,stderr=err)
        out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
    durable_write(attempt/'classic-terminal.exit',(str(result.returncode)+'\n').encode());sidecar('after');fsync_existing(attempt/'host-after.json')
    print('original outer returned',result.returncode)
    return result.returncode
if __name__=='__main__':raise SystemExit(check())
