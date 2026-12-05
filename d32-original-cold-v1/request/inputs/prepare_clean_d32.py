"""Materialize one clean actual D32 checkout; no artifact or native execution."""
from pathlib import Path
import hashlib,json,os,shutil,stat,subprocess,sys,time,traceback,zlib,gzip
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold_common import (BASE,REFERENCE,HEAD,TREE,REFERENCE_HEAD,REFERENCE_TREE,GIT_ENV,
    pin,object_id,write_new,save_new,physical,git,check_files,clean,trees)

def resources():
    value={'unix_ns':time.time_ns(),'monotonic_ns':time.monotonic_ns(),'python':sys.version,
           'cpu_count':os.cpu_count(),'affinity':sorted(os.sched_getaffinity(0)),
           'disk':shutil.disk_usage(BASE)._asdict()}
    for name in ('sys/kernel/random/boot_id','pressure/cpu','pressure/io','pressure/memory','meminfo','loadavg'):
        value[name]=(Path('/proc')/name).read_text()
    return value

def main():
    assert len(sys.argv)==3 and HERE==BASE/'inputs'
    raw,unused=physical(HERE/'materialization-input.json')
    assert len(raw)==int(sys.argv[1]) and pin(raw)['sha256']==sys.argv[2]
    request=json.loads(raw)
    assert request['reference']['path']==str(REFERENCE)
    assert request['reference']['head']==REFERENCE_HEAD and request['reference']['tree']==REFERENCE_TREE
    assert request['candidate']['head']==HEAD and request['candidate']['tree']==TREE
    out=BASE/'prepare-evidence';out.mkdir(mode=0o700,exist_ok=False)
    started=time.monotonic_ns();report={'schema':'hepta.d32.clean-original-cold-materialization.v1',
        'passed':False,'native_executed':False,'request':pin(raw),'reference':str(REFERENCE),
        'head':HEAD,'tree':TREE,'network_used':False,'credential_files_read_or_copied':False}
    try:
        save_new(out/'resources-before.json',resources())
        inventories={}
        for key,name in (('reference','baseline-inventory.json'),('candidate','candidate-inventory.json')):
            carrier=request['inventory_carriers'][name]
            assert carrier['name']==name+'.gz'
            packed,unused=physical(HERE/carrier['name'])
            assert len(packed)<=1048576 and pin(packed)==carrier['stored']
            decoder=zlib.decompressobj(16+zlib.MAX_WBITS)
            body=decoder.decompress(packed,request[key]['inventory']['bytes']+1)
            assert decoder.eof and not decoder.unconsumed_tail and not decoder.unused_data
            assert pin(body)==request[key]['inventory']==carrier['decoded']
            write_new(HERE/name,body)
            rows=json.loads(body);assert len(rows)==8603 and trees(rows)[0]==request[key]['tree']
            inventories[key]=rows
        before,candidate=inventories['reference'],inventories['candidate']
        clean(REFERENCE,REFERENCE_HEAD,REFERENCE_TREE)
        reference_refs=git(REFERENCE,'for-each-ref','--format=%(refname) %(objectname)')
        reference_stamps=check_files(REFERENCE,before)
        parent=git(REFERENCE,'cat-file','commit',REFERENCE_HEAD)
        assert object_id('commit',parent)==REFERENCE_HEAD and parent.startswith(('tree '+REFERENCE_TREE+'\n').encode())
        pack_parts=[]
        for row in request['pack_parts']:
            assert row['name'].startswith('source-objects-') and '/' not in row['name']
            body,unused=physical(HERE/row['name'])
            assert pin(body)=={k:row[k]for k in ('bytes','sha256','git_blob')}
            assert row['offset']==sum(map(len,pack_parts)) and len(body)<=524288
            pack_parts.append(body)
        pack=b''.join(pack_parts);assert pin(pack)==request['pack'] and pack[:4]==b'PACK'
        assert hashlib.sha1(pack[:-20]).digest()==pack[-20:]
        objects=BASE/'source-objects.git';assert not objects.exists() and not objects.is_symlink()
        init=subprocess.run(['/usr/bin/git','init','--bare','--object-format=sha1',str(objects)],
            env=GIT_ENV,capture_output=True,timeout=60)
        write_new(out/'git-init.stdout',init.stdout);write_new(out/'git-init.stderr',init.stderr);assert init.returncode==0
        def write_object(kind,body,expected):
            assert object_id(kind,body)==expected
            complete=kind.encode()+b' '+str(len(body)).encode()+b'\0'+body
            target=objects/'objects'/expected[:2]/expected[2:]
            if target.exists():assert zlib.decompress(target.read_bytes())==complete
            else:write_new(target,zlib.compress(complete,1))
        reread=[]
        for row in before:
            body,stamp=physical(REFERENCE/row['path'])
            assert pin(body)=={k:row[k]for k in ('bytes','sha256','git_blob')}
            reread.append({'path':row['path'],'stamp':stamp});write_object('blob',body,row['git_blob'])
        assert reread==reference_stamps
        for sha,body in trees(before)[1].items():write_object('tree',body,sha)
        write_object('commit',parent,REFERENCE_HEAD)
        write_new(objects/'shallow',(REFERENCE_HEAD+'\n').encode())
        git(objects,'update-ref','refs/heads/frozen-reference',REFERENCE_HEAD)
        git(objects,'symbolic-ref','HEAD','refs/heads/frozen-reference')
        index=git(objects,'index-pack','--strict','--stdin',data=pack,timeout=60)
        write_new(out/'index-pack.stdout',index)
        for row in request['commits']:
            body=git(objects,'cat-file','commit',row['head'])
            assert object_id('commit',body)==row['head'] and pin(body)==row['raw']
            assert body.startswith(('tree '+row['tree']+'\nparent '+row['parent']+'\n').encode())
            git(objects,'update-ref','refs/heads/pin-'+row['head'],row['head'])
        source=BASE/'source';assert not source.exists()
        checkout=subprocess.run(['/usr/bin/git','--git-dir='+str(objects),'worktree','add','--detach',str(source),HEAD],
            env=GIT_ENV,capture_output=True,timeout=120,umask=0o022)
        write_new(out/'checkout.stdout',checkout.stdout);write_new(out/'checkout.stderr',checkout.stderr)
        assert checkout.returncode==0;clean(source,HEAD,TREE)
        first=check_files(source,candidate);second=check_files(source,candidate);assert first==second
        actual=[]
        for entry in git(source,'ls-tree','-rlz','--full-tree','HEAD').split(b'\0'):
            if not entry:continue
            meta,name=entry.split(b'\t',1);mode,kind,sha,size=meta.decode().split();assert kind=='blob'
            actual.append((name.decode(),mode,sha,int(size)))
        assert sorted(actual)==sorted((r['path'],r['mode'],r['git_blob'],r['bytes'])for r in candidate)
        assert check_files(REFERENCE,before)==reference_stamps;clean(REFERENCE,REFERENCE_HEAD,REFERENCE_TREE)
        assert git(REFERENCE,'for-each-ref','--format=%(refname) %(objectname)')==reference_refs
        fsck=subprocess.run(['/usr/bin/git','--git-dir='+str(objects),'fsck','--full','--strict','--no-reflogs'],
            env=GIT_ENV,capture_output=True,timeout=60)
        write_new(out/'git-fsck.stdout',fsck.stdout);write_new(out/'git-fsck.stderr',fsck.stderr);assert fsck.returncode==0
        assert (objects/'shallow').read_bytes()==(REFERENCE_HEAD+'\n').encode()
        for name,value in (('reference-source-stamps.json.gz',reference_stamps),('source-stamps.json.gz',first)):
            body=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode();packed=gzip.compress(body,mtime=0)
            write_new(out/name,packed);report[name]={'stored':pin(packed),'decoded':pin(body)}
        write_new(out/'reference-refs-before-and-after.txt',reference_refs)
        report.update(passed=True,source=str(source),source_files=8603,source_bytes=sum(r['bytes']for r in candidate),
            all_original_source_bytes_and_modes_verified=True,all_candidate_source_nine_attributes_stable=True,
            reference_all_source_and_refs_unchanged=True,private_shallow_boundary=REFERENCE_HEAD,
            git_fsck_strict=True,full_history_claimed=False,pack=request['pack'])
    except BaseException:
        report['error']=traceback.format_exc();raise
    finally:
        save_new(out/'resources-after.json',resources());report['elapsed_ns']=time.monotonic_ns()-started
        save_new(BASE/'materialization-result.json',report)
        print(json.dumps({'passed':report['passed'],'head':HEAD,'tree':TREE,'elapsed_ns':report['elapsed_ns'],
                          'native_executed':False,'report':pin((BASE/'materialization-result.json').read_bytes())}),flush=True)
if __name__=='__main__':main()
