"""Materialize four independent clean Git worktrees from exact frozen objects."""
from pathlib import Path
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pair_common import (BASE,REFERENCE,AUTHORED,AUTHOR_EVIDENCE,F26,F26_TREE,F27,F27_TREE,
                         GIT_ENV,physical,pin,object_id,write_new,save_new,git,check_files,
                         clean,trees,read_author_inputs,derived_inventory)


def main():
    assert len(sys.argv)==3
    supplied=HERE/'materialization-input.json'
    request_raw,unused=physical(supplied)
    assert len(request_raw)==int(sys.argv[1]) and hashlib.sha256(request_raw).hexdigest()==sys.argv[2]
    request=json.loads(request_raw)
    assert request['order']==['A1','B1','B2','A2']
    assert request['heads']=={'A':'4cbb60195bc18eb7c9d82d08a5813b2e6b3de64f','B':'631af998eeee403f6cb0e26c9677eb6128e68f72'}
    assert request['trees']=={'A':'58c0fd66fe006cba4925273971bec23b716a371f','B':'0e2479bbeaeec211c361165ed27c94724b4d3e71'}
    assert BASE.exists() and BASE.is_dir() and not BASE.is_symlink()
    assert HERE==BASE/'inputs'
    objects=BASE/'source-objects.git'
    assert not objects.exists() and not objects.is_symlink()
    started=time.monotonic_ns()
    before,after=read_author_inputs()
    clean(REFERENCE,F26,F26_TREE)
    reference_git,reference_git_stamp=physical(REFERENCE/'.git')
    reference_stamps=check_files(REFERENCE,before)
    authored_git,authored_git_stamp=physical(AUTHORED/'.git')
    authored_status=git(AUTHORED,'status','--porcelain','--untracked-files=all')
    variants={key:derived_inventory(rows,request['delivery'][key],request['trees'][key])
              for key,rows in (('A',before),('B',after))}
    for key,rows in variants.items():
        assert len(rows)==request['source_counts'][key]['files']
        assert sum(r['bytes'] for r in rows)==request['source_counts'][key]['bytes']
    pack_parts=[]
    for row in request['pack_parts']:
        assert row['name'].startswith('source-objects-') and '/' not in row['name']
        raw,unused=physical(HERE/row['name'])
        assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
        assert row['offset']==sum(map(len,pack_parts)) and len(raw)<=524288
        pack_parts.append(raw)
    pack=b''.join(pack_parts)
    assert pin(pack)==request['pack'] and pack[:4]==b'PACK'
    assert hashlib.sha1(pack[:-20]).digest()==pack[-20:]
    init=subprocess.run(['/usr/bin/git','init','--bare','--object-format=sha1',str(objects)],
                        env=GIT_ENV,capture_output=True,timeout=60)
    write_new(BASE/'git-init.stdout',init.stdout);write_new(BASE/'git-init.stderr',init.stderr)
    assert init.returncode==0
    def write_object(kind,raw,expected):
        assert object_id(kind,raw)==expected
        complete=kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw
        target=objects/'objects'/expected[:2]/expected[2:]
        if target.exists():assert zlib.decompress(target.read_bytes())==complete
        else:write_new(target,zlib.compress(complete,1))
    baseline_read=[]
    for row in before:
        raw,stamp=physical(REFERENCE/row['path'])
        assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
        baseline_read.append({'path':row['path'],'stamp':stamp})
        write_object('blob',raw,row['git_blob'])
    assert baseline_read==reference_stamps
    for oid,raw in trees(before)[1].items():write_object('tree',raw,oid)
    parent=git(REFERENCE,'cat-file','commit',F26)
    assert parent.startswith(('tree '+F26_TREE+'\n').encode())
    write_object('commit',parent,F26)
    write_new(objects/'shallow',(F26+'\n').encode())
    git(objects,'update-ref','refs/heads/frozen-base',F26)
    git(objects,'symbolic-ref','HEAD','refs/heads/frozen-base')
    index=git(objects,'index-pack','--strict','--stdin',data=pack,timeout=60)
    write_new(BASE/'index-pack.stdout',index)
    for row in request['commits']:
        raw=git(objects,'cat-file','commit',row['head'])
        assert object_id('commit',raw)==row['head'] and pin(raw)==row['raw']
        assert raw.startswith(('tree '+row['tree']+'\nparent '+row['parent']+'\n').encode())
        git(objects,'update-ref','refs/heads/pin-'+row['head'],row['head'])
    worktrees=[]
    for label in request['order']:
        key=label[0];source=BASE/'worktrees'/label
        assert not source.exists()
        checkout=subprocess.run(['/usr/bin/git','--git-dir='+str(objects),'worktree','add','--detach',str(source),request['heads'][key]],
                                env=GIT_ENV,capture_output=True,timeout=120,umask=0o022)
        write_new(BASE/(label+'-checkout.stdout'),checkout.stdout)
        write_new(BASE/(label+'-checkout.stderr'),checkout.stderr)
        assert checkout.returncode==0
        clean(source,request['heads'][key],request['trees'][key])
        stamps=check_files(source,variants[key])
        actual=[]
        for entry in git(source,'ls-tree','-rlz','--full-tree','HEAD').split(b'\0'):
            if not entry:continue
            meta,name=entry.split(b'\t',1);mode,kind,oid,size=meta.decode().split()
            assert kind=='blob'
            actual.append((name.decode(),mode,oid,int(size)))
        assert sorted(actual)==sorted((r['path'],r['mode'],r['git_blob'],r['bytes']) for r in variants[key])
        save_new(BASE/(label+'-source-stamps.json'),stamps)
        worktrees.append({'label':label,'path':str(source),'head':request['heads'][key],'tree':request['trees'][key],
                          'files':len(variants[key]),'bytes':sum(r['bytes'] for r in variants[key]),
                          'complete_bytes_modes_and_git_tree_verified':True})
    assert check_files(REFERENCE,before)==reference_stamps
    clean(REFERENCE,F26,F26_TREE)
    assert physical(REFERENCE/'.git')==(reference_git,reference_git_stamp)
    assert physical(AUTHORED/'.git')==(authored_git,authored_git_stamp)
    assert git(AUTHORED,'status','--porcelain','--untracked-files=all')==authored_status
    fsck=subprocess.run(['/usr/bin/git','--git-dir='+str(objects),'fsck','--full','--strict','--no-reflogs'],
                        env=GIT_ENV,capture_output=True,timeout=60)
    write_new(BASE/'git-fsck.stdout',fsck.stdout);write_new(BASE/'git-fsck.stderr',fsck.stderr)
    assert fsck.returncode==0
    assert (objects/'shallow').read_bytes()==(F26+'\n').encode()
    save_new(BASE/'source-A.json',variants['A']);save_new(BASE/'source-B.json',variants['B'])
    save_new(BASE/'reference-source-stamps.json',reference_stamps)
    report={'schema':'hepta.original-cold-abba-materialization.v1','passed':True,'native_executed':False,
            'request':pin(request_raw),'pack':pin(pack),'worktrees':worktrees,'reference_head':F26,
            'reference_full_source_bytes_and_nine_field_stamps_unchanged':True,'authored_git_identity_and_status_unchanged':True,
            'private_shallow_boundary':F26,'full_history_claimed':False,'git_fsck_strict':True,
            'elapsed_ns':time.monotonic_ns()-started}
    save_new(BASE/'materialization-result.json',report)
    print(json.dumps(report,sort_keys=True),flush=True)


if __name__=='__main__':main()
