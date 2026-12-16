"""Normal source authors only; fixed private checkout, unchanged 180+3 owners."""
from __future__ import annotations
import gzip, json, os, stat, sys, time
from pathlib import Path
from materialize_role_source_v3 import git, git_state, pin, snapshot

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'mcp-role-consumers-v3/checkout/source'
PLAN_FILE=HERE/'normal-catalog-derivatives-v3.PLAN.json'
OUT=HERE/'normal-catalog-derivatives-v3'

def encoded(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()

def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    path.write_bytes(raw)
    if path.read_bytes()!=raw:raise ValueError('receipt writeback differs')
    return pin(raw)

def retain(raw):
    item=pin(raw); path=OUT/'objects'/(item['git_blob']+'.gz')
    if not path.exists():path.write_bytes(gzip.compress(raw,mtime=0))
    if gzip.decompress(path.read_bytes())!=raw:raise ValueError('retained bytes differ')
    return dict(**item,retained=str(path.relative_to(OUT)))

def record(relative,mode):
    path=SOURCE/relative; a=path.lstat()
    if not stat.S_ISREG(a.st_mode) or a.st_nlink!=1:raise ValueError('not private regular file: '+relative)
    raw=path.read_bytes();b=path.lstat()
    fields=('st_dev','st_ino','st_size','st_mode','st_nlink','st_mtime_ns','st_ctime_ns')
    if any(getattr(a,k)!=getattr(b,k) for k in fields):raise ValueError('file changed during read: '+relative)
    if bool(b.st_mode&0o111)!=(mode=='100755'):raise ValueError('mode differs: '+relative)
    return dict(path=relative,mode=mode,**pin(raw),physical=[getattr(b,k) for k in fields])

def save_map(label,rows):
    raw=encoded(rows);(OUT/(label+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
    return dict(files=len(rows),source_bytes=sum(x['bytes'] for x in rows),**pin(raw))

def inputs():
    paths=[Path(__file__).resolve(),PLAN_FILE,HERE/'materialize_role_source_v3.py',
           HERE/'journal-resource-role-v1/PUBLIC_SOURCE.json',
           HERE/'normal-catalog-derivatives-v1/RESULT.json',
           HERE/'input-diagnostic-paired-seed-v1/controls-v1/RESULT.json',
           HERE/'journal-resource-role-v1/controls-v1/RESULT.json',
           HERE/'journal-resource-role-v1/controls-v1/finite-vm/current.hepta.gz',
           HERE/'input-diagnostic-paired-seed-v1/controls-v1/finite-vm/slot-c703.hepta.gz']
    paths+=sorted((HERE/'mcp-role-consumers-v3/controls-v2/finite-vm/programs').glob('*.hepta.gz'))
    return [dict(path=str(p),**pin(p.read_bytes())) for p in paths]

def compare_finite():
    rows=[]
    paths=sorted((HERE/'mcp-role-consumers-v3/controls-v2/finite-vm/programs').glob('*.hepta.gz'))
    entries=[('examples/hia_bootstrap/'+p.name[:-3],gzip.decompress(p.read_bytes())) for p in paths]
    entries.append(('examples/hia_bootstrap/agent_journal_transport.hepta',gzip.decompress(
        (HERE/'journal-resource-role-v1/controls-v1/finite-vm/current.hepta.gz').read_bytes())))
    entries.append(('examples/hia_bootstrap/mcp_input_diagnostic.hepta',gzip.decompress(
        (HERE/'input-diagnostic-paired-seed-v1/controls-v1/finite-vm/slot-c703.hepta.gz').read_bytes())))
    if len(entries)!=7:raise ValueError('finite input inventory differs')
    for name,raw in entries:
        actual=(SOURCE/name).read_bytes()
        rows.append(dict(path=name,expected=pin(raw),actual=pin(actual),equal=actual==raw))
    return rows

def main():
    os.environ['GIT_OPTIONAL_LOCKS']='0'
    p=json.loads(PLAN_FILE.read_bytes());writers=p['writers'];checks=p['checks']
    expected=[n for step in writers for n in step['outputs']];allowed=set(expected)
    if len(writers)!=21 or len(expected)!=74 or len(allowed)!=74:raise ValueError('writer inventory differs')
    if (p['qualification_seconds'],p['cleanup_seconds'],p['aggregate_seconds'])!=(180,3,2700):raise ValueError('budget differs')
    OUT.mkdir(exist_ok=False);(OUT/'objects').mkdir();started=time.monotonic_ns()
    free=os.statvfs(OUT).f_bavail*os.statvfs(OUT).f_frsize
    if free<(128<<20):raise ValueError('128 MiB normal-source evidence space required')
    previous=json.loads((HERE/'normal-catalog-derivatives-v1/RESULT.json').read_bytes())
    assert previous['status']=='NORMAL_CATALOG_DERIVATIVES_FAILED'
    assert len(previous['calls'])==14 and all(c['owner']['returncode']==0 for c in previous['calls'][:13])
    assert previous['calls'][13]['owner']['returncode']==1
    assert pin((HERE/'normal-catalog-derivatives-v1/RESULT.json').read_bytes())['git_blob']==p['prior_original_result']['git_blob']
    assert json.loads((HERE/'input-diagnostic-paired-seed-v1/controls-v1/RESULT.json').read_bytes())['status']=='INPUT_DIAGNOSTIC_PAIRED_SEED_CONTROLS_PASS'
    assert pin((HERE/'input-diagnostic-paired-seed-v1/controls-v1/RESULT.json').read_bytes())['git_blob']==p['input_diagnostic_successor']['finite_result_git']
    before=snapshot(SOURCE,p['source_head'],p['source_tree'],p['source_bytes'])
    state=git_state(SOURCE);external=inputs()
    if state['status'] or not allowed<={x['path'] for x in before}:raise ValueError('initial checkout or output paths differ')
    before_pin=save_map('BEFORE',before)
    save(OUT/'PREIMAGES.json',[dict(path=n,**retain((SOURCE/n).read_bytes())) for n in sorted(allowed)])
    save(OUT/'PLAN.json',p)
    sys.path.insert(0,str(SOURCE))
    from tools.hia_selfhost_process_owner import run_owned
    env={k:v for k,v in os.environ.items() if k in ('PATH','HOME','LANG','LC_ALL','TMPDIR','SYSTEMROOT')}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONHASHSEED='0')
    calls=[];error=None;final_errors=[];comparisons=[];generated=[];changed=[];passed=False
    try:
        commands=[(x['module'],['-m',x['module'],*x['args']],x['outputs']) for x in writers]
        commands.extend(('check-'+str(i+1),argv,[]) for i,argv in enumerate(checks))
        for i,(label,args,names) in enumerate(commands,1):
            if time.monotonic_ns()-started+183*10**9>2700*10**9:raise ValueError('unchanged aggregate budget exhausted')
            target=OUT/('call-%03d'%i);target.mkdir()
            argv=[sys.executable,'-B',*args]
            save(target/'REQUEST.json',dict(argv=argv,cwd=str(SOURCE),env=env,qualification_seconds=180,cleanup_seconds=3))
            owner=run_owned(argv,cwd=SOURCE,env=env,stdout_path=target/'stdout',stderr_path=target/'stderr',
                            receipt_path=target/'OWNER.json',qualification_seconds=180,cleanup_seconds=3)
            save(target/'OWNER_RETURNED.json',owner)
            products=[dict(path=n,**retain((SOURCE/n).read_bytes())) for n in names]
            call=dict(index=i,label=label,argv=argv,owner=owner,outputs=products,
                      stdout=pin((target/'stdout').read_bytes()),stderr=pin((target/'stderr').read_bytes()))
            calls.append(call);save(target/'RESULT.json',call)
            print(json.dumps(dict(index=i,label=label,returncode=owner.get('returncode'),
                                  status=owner.get('status'),output_count=len(products)),sort_keys=True),flush=True)
            if owner.get('returncode')!=0 or owner.get('status')!='OWNED_PROCESS_COMPLETED' or owner.get('cleanup',{}).get('complete') is not True:
                raise ValueError('ordinary command failed: '+label)
        comparisons=compare_finite()
        if not all(x['equal'] for x in comparisons):raise ValueError('normal output differs from actual finite input')
    except BaseException as failure:
        error=repr(failure)
    finally:
        try:
            after=[record(x['path'],x['mode']) for x in before];after_pin=save_map('AFTER',after)
            old={x['path']:x for x in before}
            for x in after:
                base=old[x['path']]
                if x!=base and x['path'] not in allowed:final_errors.append('non-output source changed: '+x['path'])
                if (x['git_blob'],x['mode'])!=(base['git_blob'],base['mode']):
                    changed.append(dict(path=x['path'],before=base,after=x,retained=retain((SOURCE/x['path']).read_bytes())))
            generated=[dict(path=n,**retain((SOURCE/n).read_bytes())) for n in sorted(allowed)]
            extras=[x for x in git(SOURCE,'ls-files','--others','--exclude-standard','-z').decode().split('\0') if x]
            if extras:
                final_errors.append('unexpected untracked source files: '+repr(extras))
                for n in extras:
                    if (SOURCE/n).is_file() and not (SOURCE/n).is_symlink():retain((SOURCE/n).read_bytes())
            state_after=git_state(SOURCE)
            if any(state_after[k]!=state[k] for k in ('head','tree','index')):final_errors.append('HEAD/tree/index changed')
            if inputs()!=external:final_errors.append('external observation inputs changed')
        except BaseException as failure:final_errors.append(repr(failure))
        passed=error is None and not final_errors and len(calls)==len(writers)+len(checks)
        result=dict(status='NORMAL_CATALOG_DERIVATIVES_PASS' if passed else 'NORMAL_CATALOG_DERIVATIVES_FAILED',
                    source_head=p['source_head'],source_tree=p['source_tree'],initial_files=p['source_files'],initial_bytes=p['source_bytes'],
                    free_bytes_preflight=free,before=before_pin,after=locals().get('after_pin'),inputs=external,
                    initial_git=state,final_git=locals().get('state_after'),writer_count=len(writers),
                    writer_calls_completed=min(len(calls),len(writers)),output_inventory_count=len(allowed),
                    original_transitive_output_count=53,calls=calls,generated=generated,changed=changed,
                    finite_input_byte_comparisons=comparisons,error=error,final_errors=final_errors,
                    duration_ns=time.monotonic_ns()-started,python=sys.version,
                    non_output_byte_physical_identity_equal=not final_errors,normal_author_execution=True,
                    development_assembler_may_run=True,native_product_execution=False,installed_worker_qualification=False,
                    hosted_contract_generation_deferred_to_combined_source=True)
        save(OUT/'RESULT.json',result)
        print(json.dumps({k:result[k] for k in ('status','duration_ns','writer_calls_completed','error','final_errors')},sort_keys=True),flush=True)
    raise SystemExit(0 if passed else 1)

if __name__=='__main__':main()
