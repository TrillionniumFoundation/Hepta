"""Actual native COW metadata controls over held original receipts.

Every query retains the original three-second deadline. This suite observes the
real daemon, complete retained rows, private inode ownership, COW old pages,
legitimate deletion recovery and immutable identity refusal.
"""
from __future__ import annotations
import argparse, json, os, struct
from hashlib import sha256
from pathlib import Path
from tests.hia_metadata_batch_native_support import MetadataAudit, NativeState
from tests.hia_request_audit_native_support import good
from tools.qualify_hia_mcp_request_archive import seed_archive
from tools.qualify_hia_mcp_request_history import record
from tools.qualify_hia_mcp_metadata_batch import page
from tools.generate_hia_mcp_request_audit_index import C as IC

ROOT=Path(__file__).resolve().parents[1]
NONE=(1<<64)-1

def qualify(build,output):
    construction=(build/'qualification.json').read_bytes()
    source_report=json.loads(construction)
    image=build/'hia-mcp-request-audit'
    image_raw=image.read_bytes()
    assert len(image_raw)==source_report['executable_bytes']
    assert sha256(image_raw).hexdigest()==source_report['executable_sha256']
    for name,pin in source_report['sources'].items():
        assert sha256((ROOT/name).read_bytes()).hexdigest()==pin,name
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    report={'schema':'hepta.hia.metadata-incremental-native.v1','passed':False,
            'query_budget_seconds':3,'construction_sha256':sha256(construction).hexdigest(),
            'audit':{'bytes':len(image_raw),'sha256':sha256(image_raw).hexdigest()},
            'observer_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),'checks':[],
            'whole_cold_qualified':False,'whole_runtime_qualified':False}
    def check(name,value,**details):
        assert value,(name,details)
        report['checks'].append({'case':name,'passed':True,**details})
        print('NATIVE_METADATA_INCREMENTAL_PASS',name,flush=True)
    try:
        with MetadataAudit(output/'root',image,output/'wire') as a:
            good(a.prepare())
            for i in range(32):a.lease(i)
            state=NativeState(a)
            def word(at):
                raw=os.pread(state.fd,8,state.base+at);assert len(raw)==8
                return struct.unpack('<Q',raw)[0]
            def snapshot():
                descriptor=word(IC['I_DISK_FD'])
                held=Path(f'/proc/{a.proc.pid}/fd/{descriptor}')
                stat=held.stat()
                raw=held.read_bytes()
                return {'fd':descriptor,'dev':stat.st_dev,'ino':stat.st_ino,
                        'mode':word(IC['I_REBUILD']),'next':word(IC['I_TREE_STATE']+16),
                        'rows':word(IC['I_TREE_STATE']+24),'observed':word(IC['I_OBSERVED'])},raw
            def query(label,rows,mode):
                before,old=snapshot()
                answer=a.query(label);page(answer,rows)
                after,new=snapshot()
                assert after['mode']==mode and after['rows']==len(rows) and after['observed']==len(rows),(label,after)
                if mode==2:
                    assert (before['dev'],before['ino'])==(after['dev'],after['ino'])
                    bound=before['next']*4096
                    assert new[4096:bound]==old[4096:bound]
                    check(label,True,before=before,after=after,immutable_page_bytes=bound-4096,
                          immutable_page_sha256=sha256(old[4096:bound]).hexdigest())
                else:check(label,True,before=before,after=after)
                return answer
            try:
                rows=[record(i+1,accepted=i+1,owner=('b' if i%4==0 else 'a')*64,
                             state=['completed','failed','unknown'][i%3],
                             elapsed=None if i%3==2 else 1) for i in range(32)]
                seed_archive(a.root,rows)
                page(a.query('initial-complete-observation'),rows)
                warm,_=snapshot()
                check('initial-complete-observation',warm['mode']==1 and warm['rows']==32 and warm['observed']==32)
                query('unchanged-still-reads-every-original',rows,0)
                ticket=good(a.begin(slot=31))
                target=a.root/'request-archive-v11'/(ticket['id']+'.json')
                original=json.loads(target.read_bytes());assert original['state']=='unknown'
                rows.append(original)
                query('real-begin-links-retained-and-unlinks-staged',rows,2)
                good(a.finish(ticket))
                completed=json.loads(target.read_bytes());assert completed['state']=='completed'
                rows[-1]=completed
                query('real-finish-renames-staged-to-terminal',rows,2)
                chosen=a.root/'request-archive-v11'/(rows[1]['request_id']+'.json')
                kept=chosen.read_bytes()
                before,old=snapshot()
                changed=json.loads(kept);changed['owner']='f'*64
                with chosen.open('wb') as f:
                    f.write((json.dumps(changed,separators=(',',':'))+'\n').encode());f.flush();os.fsync(f.fileno())
                answer=a.query('changed-retained-owner-refused')
                assert answer['status']==1 and answer['reason']==38,answer
                after,new=snapshot()
                owned=[]
                for fd in Path(f'/proc/{a.proc.pid}/fd').iterdir():
                    try:st=fd.stat()
                    except FileNotFoundError:continue
                    if (st.st_dev,st.st_ino)==(before['dev'],before['ino']):owned.append(int(fd.name))
                check('identity-refusal-closes-only-new-duplicate',
                      before['fd']==after['fd'] and before['ino']==after['ino']
                      and word(IC['I_NEW_READY'])==0 and word(IC['I_NEW_FD'])==NONE
                      and word(IC['I_FORCE_REBUILD'])==1 and owned==[before['fd']],
                      surviving_private_descriptors=owned)
                with chosen.open('wb') as f:f.write(kept);f.flush();os.fsync(f.fileno())
                query('refusal-restored-original-recovers-via-full-snapshot',rows,1)
                removed=rows.pop(0)
                gone=a.root/'request-archive-v11'/(removed['request_id']+'.json')
                data=gone.read_bytes();gone.unlink()
                query('legitimate-retained-delete-rebuilds-complete-membership',rows,1)
                gone.write_bytes(data);gone.chmod(0o600);rows.insert(0,removed)
                query('recreated-retained-original-is-observed-afresh',rows,2)
                outside=output/'held-removed-original'
                os.replace(gone,outside);rows.pop(0)
                query('retained-move-out-rebuilds-complete-membership',rows,1)
                os.replace(outside,gone);rows.insert(0,removed)
                query('retained-move-in-updates-cow-after-complete-scan',rows,2)
                old_stat=gone.stat()
                os.utime(gone,ns=(old_stat.st_atime_ns,old_stat.st_mtime_ns+1_000_000))
                query('stamp-only-change-updates-cow-with-original-content',rows,2)
                query('post-transition-unchanged-observation-still-complete',rows,0)
            finally:state.close()
        assert image.read_bytes()==image_raw
        for name,pin in source_report['sources'].items():
            assert sha256((ROOT/name).read_bytes()).hexdigest()==pin,name
        report['passed']=True
        return report
    finally:
        (output/'qualification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=qualify(a.build.resolve(),a.output.resolve())
    print(json.dumps({'passed':r['passed'],'checks':len(r['checks'])}))

if __name__=='__main__':main()
