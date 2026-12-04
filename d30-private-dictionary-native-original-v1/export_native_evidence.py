"""Read and archive exact completed native-author evidence; execute no artifact."""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import time
import traceback
import zipfile

BASE = Path('/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1')
SOURCE = BASE / 'source-authoring-v2/evidence'
OUT = BASE / 'source-authoring-export-v1'
REPO = 'TrillionniumFoundation/Hepta'
PARENT = '9dd89da485df0fd43dede5d007082c4fe2c61ef5'
BASE_TREE = 'c051803bf6f9e17e1b6695227d03c70490a8b186'
BRANCH = 'evidence/hia-d30-private-dictionary-native-original-20261204-a0c846c577cc-v1'
PREFIX = 'd30-private-dictionary-native-original-v1/'
INDEX_PIN = {'bytes':71987,'sha256':'b6d1dd3805859aa33cb05b172811b2e36a2e4d4c0c74769f497d7a8d52e80c79','git_blob':'6fb77f421be84f49563036b10fb41e85521ae571'}

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
        'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def wire(value):
    return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()

def physical(path):
    a=path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not path.is_symlink(),str(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        opened=os.fstat(fd)
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read()
        ended=os.fstat(fd)
    finally:os.close(fd)
    b=path.lstat()
    def stamp(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    assert stamp(a)==stamp(opened)==stamp(ended)==stamp(b) and len(raw)==a.st_size
    return raw,a

def save(name,raw):
    path=OUT/name
    if not isinstance(raw,bytes):raw=wire(raw)
    with path.open('xb') as f:
        assert f.write(raw)==len(raw);f.flush();os.fsync(f.fileno())
    assert physical(path)[0]==raw
    return pin(raw)

def api(method,path,body=None):
    argv=['/usr/bin/gh','api','--method',method,'repos/'+REPO+'/'+path]
    if body is not None:argv+=['--input','-']
    result=subprocess.run(argv,input=None if body is None else wire(body),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
    assert result.returncode==0,{'method':method,'path':path,'returncode':result.returncode,'stderr':result.stderr.decode(errors='replace')}
    return json.loads(result.stdout)

def upload(raw):
    identity=pin(raw)
    made=api('POST','git/blobs',{'encoding':'utf-8','content':raw.decode('utf-8')})
    assert made['sha']==identity['git_blob']
    fresh=api('GET','git/blobs/'+made['sha'])
    assert fresh['encoding']=='base64' and fresh['size']==len(raw)
    decoded=base64.b64decode(''.join(fresh['content'].split()),validate=True)
    assert decoded==raw and pin(decoded)==identity
    return identity

def main():
    OUT.mkdir(mode=0o700,exist_ok=False)
    started=time.monotonic_ns()
    report={'schema':'hepta.d30-private-dictionary-native-evidence-export.v1','passed':False,
        'artifact_execution':False,'qualification_claimed':False,'source':str(SOURCE),
        'script':pin(Path(__file__).read_bytes()),'carrier_bytes':524288,'files':[]}
    try:
        raw,index_info=physical(SOURCE/'evidence-index.json')
        assert pin(raw)==INDEX_PIN
        index=json.loads(raw)
        assert index['index_excludes_only_itself'] is True and index['source_authoring_report_passed'] is True
        assert index['file_count']==265 and len(index['files'])==265 and index['bytes']==53344830
        assert not index['whole_cold_qualified'] and not index['installed_package_qualified']
        rows=index['files']+[{'path':'evidence-index.json','mode':stat.S_IMODE(index_info.st_mode),**INDEX_PIN}]
        assert len({row['path'] for row in rows})==266
        original=OUT/'complete-original-native-author.zip'
        with zipfile.ZipFile(original,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for row in rows:
                name=row['path'];parts=PurePosixPath(name)
                assert not parts.is_absolute() and '..' not in parts.parts and '.' not in parts.parts
                assert name==parts.as_posix()
                data,info=physical(SOURCE/name)
                assert pin(data)=={key:row[key] for key in ('bytes','sha256','git_blob')},name
                assert stat.S_IMODE(info.st_mode)==row['mode'],name
                member=zipfile.ZipInfo(name,(1980,1,1,0,0,0));member.compress_type=zipfile.ZIP_DEFLATED
                member.create_system=3;member.external_attr=(stat.S_IFREG|row['mode'])<<16
                z.writestr(member,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
                report['files'].append(row)
        whole,_=physical(original)
        archive_pin=pin(whole)
        assert len(whole)<67108864
        with zipfile.ZipFile(original) as z:
            assert z.namelist()==[row['path'] for row in rows]
            for row in rows:
                data=z.read(row['path'])
                assert pin(data)=={key:row[key] for key in ('bytes','sha256','git_blob')}
        assert pin(physical(SOURCE/'evidence-index.json')[0])==INDEX_PIN
        parent=api('GET','git/commits/'+PARENT)
        assert parent['sha']==PARENT and parent['tree']['sha']==BASE_TREE
        carriers=[];elements=[]
        for number,offset in enumerate(range(0,len(whole),524288)):
            chunk=whole[offset:offset+524288]
            carrier=base64.b64encode(chunk)+b'\n'
            identity=upload(carrier)
            name=PREFIX+'carriers/%04d.b64'%number
            carriers.append({'path':name,'offset':offset,'decoded':pin(chunk),'carrier':identity})
            elements.append({'path':name,'type':'blob','mode':'100644','sha':identity['git_blob']})
        custody={'schema':'hepta.d30-private-dictionary-native-original-archive-custody.v1',
            'data_only':True,'native_executed_by_exporter':False,'source_author_actual_pass':True,
            'source_author_job':'1a2435f14b8-e37d-c023','original_index':INDEX_PIN,'archive':archive_pin,
            'original_raw_members':266,'original_raw_bytes':sum(row['bytes'] for row in rows),
            'all_raw_members_full_sha_git_and_zip_crc_verified':True,'carriers':carriers,
            'carrier_full_create_and_fresh_readback':True,'independent_local_readback_pending':True,
            'whole_cold_qualified':False,'parent':PARENT,'parent_tree':BASE_TREE,
            'original_index_file':index,'exporter':pin(Path(__file__).read_bytes())}
        custody_raw=wire(custody);custody_pin=upload(custody_raw)
        elements.append({'path':PREFIX+'CUSTODY.json','type':'blob','mode':'100644','sha':custody_pin['git_blob']})
        script=Path(__file__).read_bytes();script_pin=upload(script)
        elements.append({'path':PREFIX+'export_native_evidence.py','type':'blob','mode':'100644','sha':script_pin['git_blob']})
        tree=api('POST','git/trees',{'base_tree':BASE_TREE,'tree':elements})
        commit=api('POST','git/commits',{'message':'Preserve complete D30 private dictionary original native author evidence; full cold qualification remains open',
            'tree':tree['sha'],'parents':[PARENT]})
        ref=api('POST','git/refs',{'ref':'refs/heads/'+BRANCH,'sha':commit['sha']})
        assert ref['object']['sha']==commit['sha']
        fresh=api('GET','git/ref/heads/'+BRANCH)
        assert fresh['object']['sha']==commit['sha']
        report.update(passed=True,archive=archive_pin,original_raw_members=266,
            original_raw_bytes=sum(row['bytes'] for row in rows),carriers=carriers,
            custody=custody_pin,tree=tree['sha'],commit=commit['sha'],branch=BRANCH,
            source_index=INDEX_PIN,artifact_execution=False)
    except BaseException:
        report['error']=traceback.format_exc()
        raise
    finally:
        report['elapsed_ns']=time.monotonic_ns()-started
        identity=save('report.json',report)
        print(json.dumps({'passed':report['passed'],'report':identity,'path':str(OUT/'report.json'),
            'commit':report.get('commit'),'tree':report.get('tree'),'custody':report.get('custody'),
            'archive':report.get('archive'),'carrier_count':len(report.get('carriers',[])),
            'artifact_execution':False},sort_keys=True),flush=True)

if __name__=='__main__':main()
