"""Read the existing b0 sources and installation; execute no native product."""
from pathlib import Path
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
import traceback
import types

F = Path('/home/qq/HeptaRuntimeTasks/hia-worker-alias-final-b0dd-20261203-b1359-v1')
SOURCE = F/'page-source-v1'
INSTALL = F/'worker-install-v2/private/native-installation'
OUT = Path('/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-ordinary-ab-inputs-20261204-b1359-v3')
OLD = Path('/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-startup-profile-20261204-b1359-v1')
DRIVER = OLD.with_name(OLD.name+'-driver.py')
HEAD = 'b0dd70ffeb9faf3190257f13b1ecac966e357c10'
TREE = '8039ff62c9faa32389578313c3dedf38d4759100'
DRIVER_SHA = '3a23531afc2f76e7e56b691ac95c43b66e8e9f81fc13d13591b954341f74fed2'
CONTROLLER = 'controller/53ee019dc9ea2c78cde2ca5371e67384729cbd35a4dacfeecbbef708f70ab3d3'

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def wire(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def require(ok, why):
    if not ok:
        raise ValueError(why)

def create(path, raw):
    with path.open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno()); os.fchmod(stream.fileno(),0o400)

def load_reader():
    raw = DRIVER.read_bytes()
    require(digest(raw)==DRIVER_SHA,'complete original read-only observer source')
    module=types.ModuleType('sha_profile_original_readers');module.__file__=str(DRIVER)
    exec(compile(raw,str(DRIVER),'exec'),module.__dict__)
    require(module.read(DRIVER,DRIVER_SHA)[0]==raw,'observer physical reread')
    return module

def git(*args):
    result=subprocess.run(['git','--no-replace-objects','-C',str(SOURCE),*args],capture_output=True,
                          timeout=30,env={'PATH':'/usr/bin:/bin','GIT_OPTIONAL_LOCKS':'0','LC_ALL':'C'})
    require(result.returncode==0 and not result.stderr,'read-only Git identity failed')
    return result.stdout

def source_inventory(reader):
    require(git('rev-parse','HEAD','HEAD^{tree}')==(HEAD+'\n'+TREE+'\n').encode(),'exact source head/tree')
    entries=git('ls-tree','-rz','--full-tree',HEAD)
    result={}; total=0; directories={}
    for entry in entries.split(b'\0'):
        if not entry:
            continue
        header,name=entry.split(b'\t',1); mode,kind,blob=header.split()
        relative=name.decode('utf-8'); path=SOURCE/relative
        require(kind==b'blob' and mode in (b'100644',b'100755'),'ordinary source Git member')
        raw,pin=reader.read(path)
        require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob.decode(),
                'complete source Git blob: '+relative)
        require(bool(pin['physical'][2]&0o111)==(mode==b'100755'),'source executable Git mode')
        result[relative]={'git_blob':blob.decode(),'git_mode':mode.decode(),**pin};total+=len(raw)
        parent=path.parent
        while parent!=SOURCE.parent:
            name=str(parent.relative_to(SOURCE))
            if name not in directories:
                before=parent.lstat()
                require(stat.S_ISDIR(before.st_mode) and before.st_uid==os.geteuid(),'source directory identity')
                names=sorted(os.listdir(parent))
                if parent==SOURCE:
                    names=[x for x in names if x!='.git']
                directories[name]={'physical':reader.stamp(before),'names':names}
            parent=parent.parent
    require(git('rev-parse','HEAD','HEAD^{tree}')==(HEAD+'\n'+TREE+'\n').encode(),'source Git terminal identity')
    return {'head':HEAD,'tree':TREE,'files':result,'directories':directories,'bytes':total}

def original_package_pin(reader,path):
    expected=[66306,87855582,33024,1000,1000,3,314619862,1796326410265497844,1796326486740547544]
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        require(reader.stamp(before)==expected,'exact original nonexecutable linked archive identity')
        count=0;sha=hashlib.sha256()
        while True:
            block=os.read(fd,1<<20)
            if not block:
                break
            count+=len(block);require(count<=expected[6],'original archive full extent')
            sha.update(block)
        require(count==expected[6] and sha.hexdigest()=='6e2de272b8e64dd40e4884652ff5dfe1aab5d85a75faad6ed3bb5e4ab5a7c848',
                'complete original distribution package bytes')
        require(reader.stamp(os.fstat(fd))==reader.stamp(path.lstat())==expected,'original linked archive terminal physical identity')
        return {'bytes':count,'sha256':sha.hexdigest(),'physical':expected}
    finally:
        os.close(fd)

def installation_inventory(reader):
    files={};directories={};total=0
    require(INSTALL.resolve(strict=True)==INSTALL,'unaliased installation')
    for current,dirs,names in os.walk(INSTALL,followlinks=False):
        current=Path(current);before=current.lstat()
        require(stat.S_ISDIR(before.st_mode) and before.st_uid==os.geteuid(),'installed directory identity')
        dirs.sort();names.sort()
        directories[str(current.relative_to(INSTALL))]={'physical':reader.stamp(before),'names':sorted(dirs+names)}
        for name in dirs:
            require(stat.S_ISDIR((current/name).lstat().st_mode),'installed symlink directory')
        for name in names:
            path=current/name
            if path==INSTALL/'store.hiapack':
                pin=original_package_pin(reader,path)
            else:
                _,pin=reader.read(path,retain=False)
            total+=pin['bytes'];require(total<=2<<30,'complete installed diagnostic bound')
            files[str(path.relative_to(INSTALL))]=pin
        require(reader.stamp(current.lstat())==reader.stamp(before),'installed directory changed')
    return {'files':files,'directories':directories,'bytes':total}

def main():
    os.umask(0o077); OUT.mkdir(mode=0o700)
    started=time.monotonic_ns()
    report={'schema':'hepta.worker-sha-ordinary-ab-input-readback.v1','passed':False,
            'native_products_executed':0,'existing_installation_modified':False,
            'qualified_parent':False,'source':str(SOURCE),'installation':str(INSTALL)}
    try:
        reader=load_reader()
        source=source_inventory(reader)
        installed=installation_inventory(reader)
        original,original_pin=reader.read(OLD/'REPORT.json','9abdbaad79d19a653acca5df956b13241cdd5363056f364e02891ff8a192df4f')
        previous=json.loads(original)
        full_raw,_=reader.read(INSTALL/'evaluate-full-worker.json','2123197ee3dc191e99369efdd2fd82868b35181fbf5843d2f29fdee1299b4fec')
        full=json.loads(full_raw)
        require(installed['files']['hia-agent-worker']['sha256']=='4d94c7fd924ef0113a49264660cf84c4d4885713f742ac4cc531f730f46bfa62','original installed entry')
        controller_raw,_=reader.read(INSTALL/CONTROLLER/'hia-controller.json','6d5d04b5281f7c9bb51126dd22665a65b93fc8fab6ee9ab01482086ba74d4150')
        controller=json.loads(controller_raw)
        require(controller['schema']=='hepta.hia.mcp.controller.v26' and len(controller['files'])==19,'complete controller inventory')
        for name,sha in controller['files'].items():
            pin=installed['files'][CONTROLLER+'/'+name]
            require(pin['sha256']==sha,'complete controller member: '+name)
            require(stat.S_IMODE(pin['physical'][2])==(0o400 if name.endswith('.json') else 0o500),'original controller mode')
        require(len(previous['roles'])==168,'all original authority roles')
        for role in previous['roles']:
            pin=installed['files'][full['release']+'/'+role['matching_paths'][0]]
            require(pin['sha256']==role['sha256'] and pin['bytes']==role['bytes'],'whole original role')
        prior_release_raw,_=reader.read(OLD/'release-before.json')
        prior_release=json.loads(prior_release_raw)
        require(prior_release==reader.full_tree(INSTALL/full['release']),'release still exact original full physical inventory')
        source_after=source_inventory(reader)
        installed_after=installation_inventory(reader)
        require(source==source_after and installed==installed_after,'complete source/install before-after custody')
        source_raw=wire(source);installed_raw=wire(installed)
        create(OUT/'SOURCE-INVENTORY.json',source_raw); create(OUT/'INSTALL-INVENTORY.json',installed_raw)
        report.update(passed=True,source_files=len(source['files']),source_bytes=source['bytes'],
            source_inventory={'bytes':len(source_raw),'sha256':digest(source_raw)},
            installed_files=len(installed['files']),installed_bytes=installed['bytes'],
            installed_inventory={'bytes':len(installed_raw),'sha256':digest(installed_raw)},
            controller_members=19,authority_roles=168,authority_role_bytes=sum(x['bytes'] for x in previous['roles']),
            original_profile_report=original_pin,complete_before_after_physical_equal=True)
    except BaseException:
        report['error']=traceback.format_exc()
    report['elapsed_ns']=time.monotonic_ns()-started
    raw=wire(report);create(OUT/'REPORT.json',raw)
    print(raw.decode(),end='')
    return 0 if report['passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
