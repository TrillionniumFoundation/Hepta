"""Stage three explicit input authorities for the unchanged native owner.

Core, authored recipes and prepared products keep their original evidence.
This tool does not install a Worker or grant native/cold qualification.
"""
from __future__ import annotations
import argparse
import ast
import contextlib
import contextvars
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from dataclasses import dataclass
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 'hepta.hia.current-release-source-view.v1'
INPUT_SCHEMA = 'hepta.hia.current-release-source-view-input.v1'
AUTHOR_SCHEMA = 'hepta.hia.current-release-recipe-author.v1'
AUTHOR_INPUT_SCHEMA = 'hepta.hia.current-release-recipe-author-input.v1'
OWNER_SCHEMA = 'hepta.hia.selfhost-process-owner.v1'
CONTEXT_SCHEMA = 'hepta.hia.current-native-worker-manifest-context.v1'
NATIVE_SCHEMA = 'hepta.hia.current-native-worker-manifest-sources.v1'
READER = 'tools/hia_current_release_source_view.py'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PROJECTOR = 'examples/hia_bootstrap/source_current_release_inventory.hepta'
BOOT = 'examples/hia_bootstrap/'
PREPARED = 'prepared_products'
GROUPS = ('store','prerequisites','mcp','nominal','safe','core','typed','service')
FIELDS = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
AUTHOR_BOOTSTRAP = ('import runpy,sys\n'
 'sys.path.insert(0,sys.argv[1])\n'
 'author=sys.argv[2]\n'
 'sys.argv=[author,*sys.argv[3:]]\n'
 "runpy.run_path(author,run_name='__main__')\n")
SCOPE = {'native_owner_executed':False,'worker_installation_qualified':False,
 'worker_request_qualified':False,'cold_qualification_inherited':False,
 'standalone_normal_source_qualified':False,'requires_outer_normal_git_admission':True,
 'requires_outer_complete_source_and_git_closure':True}

def require(condition,message):
    if not condition:raise ValueError(message)


_ACTIVE_PROCESS_BATCH = contextvars.ContextVar('hia_current_independent_batch', default=None)

@contextlib.contextmanager
def independent_processes(*, enabled=True, workers=4):
    """Bound independent original calls; every worker exits before the owner."""
    require(type(enabled) is bool and type(workers) is int and 1 <= workers <= 4,
      'bounded explicit independent process count required')
    active = _ACTIVE_PROCESS_BATCH.get()
    if not enabled or workers == 1:
        token = _ACTIVE_PROCESS_BATCH.set(None)
        try:
            yield
        finally:
            _ACTIVE_PROCESS_BATCH.reset(token)
        return
    if sys.platform != 'linux' or active is not None:
        yield
        return
    # Fork only from the single-threaded owned preparation child. The ordinary
    # serial path keeps the same checks when another caller already has threads.
    if threading.active_count() != 1:
        yield
        return
    pool = ProcessPoolExecutor(max_workers=workers,
      mp_context=multiprocessing.get_context('fork'))
    token = _ACTIVE_PROCESS_BATCH.set((os.getpid(), pool))
    try:
        yield
    finally:
        try:
            pool.shutdown(wait=True, cancel_futures=True)
        finally:
            _ACTIVE_PROCESS_BATCH.reset(token)

def independent_calls(calls, *, observe=None):
    """Keep original input-order checks and retain each successful result."""
    require(type(calls) is list and len(calls) <= 64
      and (observe is None or callable(observe)),
      'bounded explicit independent calls and observer required')
    active = _ACTIVE_PROCESS_BATCH.get()
    if active is None or active[0] != os.getpid() or len(calls) < 2:
        results = []
        for index, (function, args, kwargs) in enumerate(calls):
            value = function(*args, **kwargs)
            if observe is not None:
                observe(index, value)
            results.append(value)
        return results
    futures = []
    submission_error = None
    for function, args, kwargs in calls:
        try:
            futures.append(active[1].submit(function, *args, **kwargs))
        except BaseException as error:
            submission_error = error
            break
    results = []
    first_error = None
    for index, future in enumerate(futures):
        try:
            value = future.result()
            if observe is not None:
                observe(index, value)
            results.append(value)
        except BaseException as error:
            results.append(None)
            if first_error is None:
                first_error = error
    if first_error is not None:
        raise first_error
    if submission_error is not None:
        raise submission_error
    return results


def wire(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def same(left,right):return wire(left)==wire(right)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def hexadecimal(value,length=64):
    return type(value) is str and re.fullmatch('[0-9a-f]{%d}'%length,value) is not None

def pairs(items):
    result={}
    for key,value in items:
        require(key not in result,'duplicate JSON key');result[key]=value
    return result

def document(raw):
    require(type(raw) is bytes,'complete JSON bytes required')
    def reject(value):raise ValueError('non-finite JSON number: '+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=reject)

def relative(value):
    require(type(value) is str,'relative path must be text');raw=value.encode('ascii')
    require(1<=len(raw)<=4095 and not value.startswith('/')
      and all(p not in ('','.','..','.git') for p in value.split('/'))
      and all(33<=c<=126 and c not in (34,92) for c in raw),'canonical relative source path required')
    return value

def canonical(value,*,fresh=False):
    require(type(value) is str or isinstance(value,Path),'absolute path required');path=Path(value)
    require(path.is_absolute() and str(path)==os.path.normpath(str(path)),'canonical absolute path required')
    current=Path(path.anchor);parts=path.parts[1:]
    for i,part in enumerate(parts):
        require(part not in ('','.','..'),'noncanonical path component');current/=part
        if fresh and i==len(parts)-1:
            require(not current.exists() and not current.is_symlink(),'fresh output required');break
        info=current.lstat();require(not stat.S_ISLNK(info.st_mode),'symlink path component rejected')
        if i<len(parts)-1:require(stat.S_ISDIR(info.st_mode),'ordinary directory path required')
    return path

def physical(info):return {k:getattr(info,k) for k in FIELDS}
def pin(raw,path):return {'path':str(path),'bytes':len(raw),'sha256':digest(raw)}
def checked_pin(ref,*,maximum=64<<20,empty=True):
    require(type(ref) is dict and set(ref)=={'path','bytes','sha256'}
      and type(ref['path']) is str and Path(ref['path']).is_absolute()
      and type(ref['bytes']) is int and (0 if empty else 1)<=ref['bytes']<=maximum
      and hexadecimal(ref['sha256']),'exact bounded file pin required')
    return ref

class _VerifiedDigests:
    """Bounded digest reuse after a fresh full read with the same native9 identity.

    Stored bytes are only an equality witness. They are never returned as input.
    A full pool keeps its existing witnesses and hashes other reads normally.
    """
    def __init__(self,max_bytes=64<<20,max_entries=8192):
        self.max_bytes=max_bytes;self.max_entries=max_entries
        self._held={};self._bytes=0;self._lock=threading.Lock()
    def _key(self,path,identity):
        return str(path),tuple(identity[name] for name in FIELDS)
    def find(self,path,identity,raw):
        with self._lock:held=self._held.get(self._key(path,identity))
        return held[1] if held is not None and held[0]==raw else None
    def remember(self,path,identity,raw,value):
        key=self._key(path,identity)
        with self._lock:
            if key in self._held or len(self._held)>=self.max_entries or len(raw)>self.max_bytes-self._bytes:
                return
            self._held[key]=(raw,value);self._bytes+=len(raw)
    def after_fork(self):
        self._held={};self._bytes=0;self._lock=threading.Lock()

_verified_digests=_VerifiedDigests()
if hasattr(os,'register_at_fork'):
    os.register_at_fork(after_in_child=_verified_digests.after_fork)

# Private inputs retain the original single-link rule. Only the explicit
# executable roles below can select a root-owned system-file origin.
ROOT_SYSTEM_TOOL_PROFILE = 'hepta.hia.current-root-owned-system-tools.v1'
ROOT_SYSTEM_TOOL_PATHS = {'git': '/usr/bin/git', 'strace': '/usr/bin/strace'}
ROOT_SYSTEM_TOOL_PARENTS = ('/', '/usr', '/usr/bin')

def root_system_tool_shape(role,reference,before):
    checked_pin(reference,empty=False)
    require(type(role) is str and role in ROOT_SYSTEM_TOOL_PATHS
      and reference['path']==ROOT_SYSTEM_TOOL_PATHS[role],
      'explicit root-owned system executable role and path required')
    require(stat.S_ISREG(before['st_mode']) and before['st_uid']==before['st_gid']==0
      and stat.S_IMODE(before['st_mode'])==0o755 and before['st_nlink']==2
      and before['st_size']==reference['bytes'],
      'root-owned system executable metadata differs')

def root_system_tool_parent(path,before):
    require(str(path) in ROOT_SYSTEM_TOOL_PARENTS and stat.S_ISDIR(before['st_mode'])
      and before['st_uid']==before['st_gid']==0 and stat.S_IMODE(before['st_mode'])==0o755,
      'root-owned system executable parent differs')

@contextlib.contextmanager
def open_root_system_tool(role,reference):
    path=canonical(reference['path']);before=physical(path.lstat())
    root_system_tool_shape(role,reference,before)
    descriptors=[];parents={};file_fd=None;errors=[]
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    try:
        parent_fd=None
        for name in ROOT_SYSTEM_TOOL_PARENTS:
            parent=Path(name);original=physical(parent.lstat())
            root_system_tool_parent(parent,original)
            fd=(os.open(name,flags) if parent_fd is None
              else os.open(parent.name,flags,dir_fd=parent_fd))
            descriptors.append((fd,parent,original))
            require(physical(os.fstat(fd))==original,'opened system-tool parent differs')
            parents[name]=original;parent_fd=fd
        require(physical(os.stat(path.name,dir_fd=parent_fd,follow_symlinks=False))==before,
          'descriptor-relative system-tool identity differs')
        file_fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent_fd)
        require(physical(os.fstat(file_fd))==before,'opened system-tool identity differs')
        yield file_fd,{'profile':ROOT_SYSTEM_TOOL_PROFILE,'role':role,'path':str(path),
          'physical':before,'parents':parents}
    finally:
        if file_fd is not None:
            try:
                require(physical(os.fstat(file_fd))==physical(path.lstat())==before,
                  'system-tool identity changed during complete read')
            except BaseException as error:errors.append({'path':str(path),'error':repr(error)})
        for fd,parent,original in descriptors:
            try:
                require(physical(os.fstat(fd))==physical(parent.lstat())==original,
                  'system-tool parent changed during complete read')
            except BaseException as error:errors.append({'parent':str(parent),'error':repr(error)})
        for fd in ([file_fd] if file_fd is not None else [])+[x[0] for x in reversed(descriptors)]:
            try:os.close(fd)
            except BaseException as error:errors.append({'descriptor':fd,'error':repr(error)})
        require(not errors,{'system_tool_read_closure':errors})

class Capture:
    """Always reread complete bytes; observations are never a data cache."""
    def __init__(self):self.records={};self.limits={};self.system_tools={}
    def read(self,path,*,expected=None,limit=8<<20):
        path=canonical(path);before=path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1
          and 0<=before.st_size<=limit and not(stat.S_IMODE(before.st_mode)&0o7022),
          'bounded private regular file required')
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            require(physical(os.fstat(fd))==physical(before),'opened identity differs');chunks=[];total=0
            while True:
                part=os.read(fd,min(1<<20,limit+1-total))
                if not part:break
                chunks.append(part);total+=len(part);require(total<=limit,'file exceeded original bound')
            raw=b''.join(chunks)
            require(physical(os.fstat(fd))==physical(path.lstat())==physical(before)
              and len(raw)==before.st_size,'file changed during complete read')
        finally:os.close(fd)
        identity=physical(before);known=_verified_digests.find(path,identity,raw)
        ref=pin(raw,path) if known is None else {'path':str(path),'bytes':len(raw),'sha256':known}
        if expected is not None:
            checked_pin(expected,maximum=limit);require(ref==expected,'file differs from original reference')
        record={**ref,'physical':identity}
        require(self.records.setdefault(str(path),record)==record,'held identity or bytes changed')
        _verified_digests.remember(path,identity,raw,ref['sha256'])
        self.limits[str(path)]=min(self.limits.get(str(path),limit),limit);return raw
    def pinned(self,ref):
        checked_pin(ref);return self.read(ref['path'],expected=ref,limit=max(8<<20,ref['bytes']))
    def pinned_tool(self,role,reference):
        checked_pin(reference,empty=False)
        path=canonical(reference['path']);before=path.lstat()
        if before.st_nlink==1 and str(path) not in self.system_tools:
            return self.pinned(reference)
        limit=max(8<<20,reference['bytes'])
        with open_root_system_tool(role,reference) as (fd,origin):
            selected={'role':role,'reference':dict(reference),'origin':origin}
            require(self.system_tools.setdefault(str(path),selected)==selected,
              'held system-tool source changed')
            parts=[];total=0
            while True:
                part=os.read(fd,min(1<<20,limit+1-total))
                if not part:break
                parts.append(part);total+=len(part);require(total<=limit,'system tool exceeded original bound')
            raw=b''.join(parts)
            require(len(raw)==origin['physical']['st_size'] and pin(raw,path)==reference,
              'complete system-tool bytes differ from explicit pin')
            record={**reference,'physical':origin['physical'],'system_tool_origin':origin}
            require(self.records.setdefault(str(path),record)==record,'held system-tool identity or bytes changed')
            self.limits[str(path)]=min(self.limits.get(str(path),limit),limit)
        return raw
    def close(self):
        errors=[]
        for path,selected in tuple(self.system_tools.items()):
            try:self.pinned_tool(selected['role'],selected['reference'])
            except BaseException as error:errors.append({'system_tool':path,'error':repr(error)})
        for path,record in tuple(self.records.items()):
            if path in self.system_tools:continue
            try:self.read(path,expected={k:record[k] for k in ('path','bytes','sha256')},limit=self.limits[path])
            except BaseException as error:errors.append({'path':path,'error':repr(error)})
        require(not errors,{'input_closure':errors})

def inventory(rows):
    require(type(rows) is dict and 1<=len(rows)<=4096,'original inventory 1..4096 bound')
    result=bytearray(b'HIASPI01'+struct.pack('<Q',len(rows)))
    for name in sorted(rows):
        raw=relative(name).encode('ascii');row=rows[name]
        require(type(row) is dict and type(row.get('bytes')) is int and 0<=row['bytes']<1<<64
          and hexadecimal(row.get('sha256')),'complete source inventory row required')
        result+=struct.pack('<Q',len(raw))+bytes.fromhex(row['sha256'])+raw
    require(len(result)<=1<<20,'original one MiB inventory bound');return bytes(result)

def isolated_author_command(python,root,author,arguments):
    relative(author)
    require(author.startswith('tools/') and author.endswith('.py') and '/' not in author[6:],
      'explicit repository author required')
    require(type(arguments) is list and arguments and all(type(x) is str and x and '\0' not in x for x in arguments),
      'explicit shell-free author arguments required')
    return [str(python),'-I','-B','-c',AUTHOR_BOOTSTRAP,str(root),str(Path(root)/author),*arguments]

def checked_author_arguments(argv,python,root,author):
    require(type(argv) is list and all(type(x) is str and x and '\0' not in x for x in argv),'shell-free author command required')
    direct=[str(python),'-I','-B',str(Path(root)/relative(author))]
    isolated=[str(python),'-I','-B','-c',AUTHOR_BOOTSTRAP,str(root),str(Path(root)/author)]
    for prefix in (direct,isolated):
        if argv[:len(prefix)]==prefix:
            result=argv[len(prefix):];require(result,'explicit author arguments required');return result
    raise ValueError('author command is neither direct nor exact isolated bootstrap')

def tree_hash(rows):
    tree={}
    for name,row in rows.items():
        parts=relative(name).split('/');current=tree
        for part in parts[:-1]:
            current=current.setdefault(part,{})
            require(type(current) is dict,'file-directory collision')
        require(parts[-1] not in current,'duplicate Git path');current[parts[-1]]=(row['mode'],row['blob'])
    def descend(node):
        raw=bytearray()
        for name in sorted(node,key=lambda n:(n+'/' if type(node[n]) is dict else n).encode()):
            value=node[name];mode,sha=('40000',descend(value)) if type(value) is dict else value
            raw+=mode.encode()+b' '+name.encode('ascii')+b'\0'+bytes.fromhex(sha)
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return descend(tree)

def directory_map(root,capture,*,skip_git=False):
    root=canonical(root);files={};directories={}
    for directory,names,leaves in os.walk(root,followlinks=False):
        here=Path(directory);before=physical(here.lstat())
        require(stat.S_ISDIR(before['st_mode']),'ordinary tree directory required');names.sort();leaves.sort()
        if skip_git and here==root and '.git' in names:names.remove('.git')
        directories[str(here)]=before
        for name in names:
            p=here/name;require(not p.is_symlink() and p.is_dir(),'symlink or special directory rejected')
        for name in leaves:
            p=here/name
            if skip_git and here==root and name=='.git':raise ValueError('ordinary Git directory required')
            capture.read(p,limit=64<<20)
            observed=capture.records[str(p)]
            files[p.relative_to(root).as_posix()]={**{k:observed[k] for k in ('path','bytes','sha256')},
              'physical':physical(p.lstat())}
        require(physical(here.lstat())==before,'tree membership changed during read')
    return {'files':files,'directories':directories}

def git_head(root,capture):
    raw=capture.read(root/'.git/HEAD',limit=64<<20)
    if raw.startswith(b'ref: '):
        require(raw.endswith(b'\n'),'canonical symbolic HEAD required');target=raw[5:-1].decode('ascii')
        require(target.startswith('refs/heads/') and relative(target)==target,'branch HEAD required')
        path=root/'.git'/target
        if path.exists():raw=capture.read(path,limit=64<<20)
        else:
            records=capture.read(root/'.git/packed-refs',limit=64<<20).splitlines()
            matches=[line.split(b' ')[0] for line in records if line.endswith(b' '+target.encode())]
            require(len(matches)==1,'exact packed branch required');raw=matches[0]+b'\n'
    require(len(raw)==41 and raw[-1:]==b'\n' and hexadecimal(raw[:-1].decode('ascii'),40),'canonical exact HEAD required')
    return raw[:-1].decode('ascii')

@dataclass
class CoreCapture:
    root:Path
    context:dict
    capture:Capture
    rows:dict
    snapshot:dict
    git:dict
    def recheck(self):
        require(directory_map(self.root,self.capture,skip_git=True)==self.snapshot,'complete Core source changed')
        require(directory_map(self.root/'.git',self.capture)==self.git,'complete Git custody changed')
        require(git_head(self.root,self.capture)==self.context['core']['head'],'Core HEAD changed')
        self.capture.close()

def capture_core(context):
    require(type(context) is dict and set(context)=={'schema','core','native_sources'}
      and context['schema']==CONTEXT_SCHEMA,'closed current context required');identity=context['core']
    require(type(identity) is dict and set(identity)=={'root','head','tree','raw_commit','source_rows'}
      and hexadecimal(identity['head'],40) and hexadecimal(identity['tree'],40),'explicit Core identity required')
    root=canonical(identity['root']);cap=Capture()
    require(root==ROOT and (root/'.git').is_dir(),'run from selected ordinary Core')
    raw=cap.pinned(identity['raw_commit'])
    require(hashlib.sha1(b'commit '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==identity['head']
      and raw.splitlines()[0]==('tree '+identity['tree']).encode(),'raw commit identity differs')
    rows=document(cap.pinned(identity['source_rows']))
    require(type(rows) is dict and 1<=len(rows)<=16384,'complete bounded Core row map required')
    snapshot=directory_map(root,cap,skip_git=True)
    require(set(snapshot['files'])==set(rows),'complete checkout membership differs')
    for name,row in rows.items():
        relative(name)
        require(type(row) is dict and row.get('mode') in ('100644','100755')
          and type(row.get('bytes')) is int and 0<=row['bytes']<=64<<20
          and hexadecimal(row.get('sha256')) and hexadecimal(row.get('blob'),40),'canonical Core row required')
        observed=snapshot['files'][name];raw=cap.read(root/name,limit=64<<20)
        require(observed['bytes']==row['bytes'] and observed['sha256']==row['sha256'] and blob(raw)==row['blob']
          and observed['physical']['st_uid']==os.geteuid()
          and stat.S_IMODE(observed['physical']['st_mode'])==(int(row['mode'],8)&0o777),
          'actual Core row or canonical mode differs: '+name)
    require(tree_hash(rows)==identity['tree'],'complete actual Core tree differs')
    git=directory_map(root/'.git',cap);require(git_head(root,cap)==identity['head'],'actual HEAD differs')
    return CoreCapture(root,context,cap,rows,snapshot,git)

def support_paths(raw):
    support=document(raw);identity=support.get('source_identity',{});files=identity.get('files')
    require(type(files) is dict and files and all(hexadecimal(x) for x in files.values()),'complete support source map required')
    paths=tuple(sorted({relative(x) for x in files}|{CONTRACT}))
    require(len(paths)<=4096 and 16+sum(40+len(x.encode('ascii')) for x in paths)<=1<<20,
      'original cold inventory bounds exceeded')
    return paths

def actual_module(core,capture,name):
    path=name.replace('.','/')+'.py';relative(path)
    require(path in core.rows,'module absent from selected Core: '+path)
    original=capture.read(core.root/path,limit=64<<20)
    require(blob(original)==core.rows[path]['blob'],'module source differs from complete Core')
    module=importlib.import_module(name)
    require(Path(module.__file__).resolve(strict=True)==core.root/path,'module loaded from another checkout')
    require(capture.read(module.__file__,limit=64<<20)==original,'loaded module bytes changed')
    return module

def new_file(path,raw,mode=0o400):
    require(type(raw) is bytes,'new output requires complete bytes');path=canonical(path,fresh=True)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode)
    try:
        with os.fdopen(fd,'wb',closefd=False) as stream:
            require(stream.write(raw)==len(raw),'incomplete output write');stream.flush();os.fsync(fd)
        before=physical(os.fstat(fd))
        require(before==physical(path.lstat()) and before['st_nlink']==1,'new output changed')
    finally:os.close(fd)
    return pin(raw,path)

def validate_owner(returned,request_raw,receipt_raw,*,argv,cwd,env,seconds,cleanup,implementation,paths):
    request=document(request_raw);receipt=document(receipt_raw)
    fields={'schema','command','cwd','env','stdout_path','stderr_path','receipt_path','parent_pid',
      'started_ns','deadline_ns','qualification_seconds','cleanup_seconds','implementation_sha256'}
    require(type(request) is dict and set(request)==fields and request['schema']==OWNER_SCHEMA,
      'exact original owner request required')
    require(type(seconds) in (int,float) and math.isfinite(seconds) and 0<seconds<=180 and cleanup==3,
      'original 180/+3 metadata limit required')
    require(request['command']==argv and request['cwd']==str(cwd) and same(request['env'],env)
      and request['qualification_seconds']==seconds and request['cleanup_seconds']==cleanup
      and request['implementation_sha256']==implementation
      and all(request[k]==paths[k] for k in ('stdout_path','stderr_path','receipt_path')),
      'owner argv/environment/path/implementation/budget differs')
    require(type(request['parent_pid']) is int and request['parent_pid']>0
      and type(request['started_ns']) is int and request['started_ns']>0
      and request['deadline_ns']==request['started_ns']+int(seconds*1e9),'original owner deadline differs')
    require(type(receipt) is dict and type(returned) is dict
      and set(returned)==set(receipt)|{'supervisor_returncode','receipt_sha256'}
      and all(same(returned[k],v) for k,v in receipt.items())
      and returned['receipt_sha256']==digest(receipt_raw),
      'full persisted receipt and exact two returned fields required')
    require(receipt.get('schema')==OWNER_SCHEMA and receipt.get('request_sha256')==digest(request_raw)
      and receipt.get('implementation_sha256')==implementation
      and receipt.get('parent_pid')==request['parent_pid'] and receipt.get('qualification_seconds')==seconds
      and receipt.get('cleanup_seconds')==cleanup,'persisted owner receipt binding differs')
    require(returned['supervisor_returncode']==0
      and receipt['schema']==OWNER_SCHEMA and receipt['status']=='OWNED_PROCESS_COMPLETED'
      and receipt['request_sha256']==digest(request_raw) and receipt['implementation_sha256']==implementation
      and receipt['parent_pid']==request['parent_pid'] and receipt['qualification_seconds']==seconds
      and receipt['cleanup_seconds']==cleanup and receipt['returncode']==0
      and receipt['timed_out'] is False and receipt['exit_observed_before_deadline'] is True
      and receipt['qualification_started'] is True and receipt['subreaper_enabled'] is True
      and receipt['event_overflow'] is False and receipt['interrupted_signals']==[] and 'owner_error' not in receipt,
      {'actual completed owner required': {'status':receipt.get('status'),
       'returncode':receipt.get('returncode'),'timed_out':receipt.get('timed_out'),
       'supervisor_returncode':returned['supervisor_returncode'],
       'qualification_seconds':seconds,'cleanup_seconds':cleanup,
       'request_sha256':digest(request_raw),'receipt_sha256':digest(receipt_raw)}})
    closed=receipt['cleanup']
    require(type(closed) is dict and closed['attempted'] is True and closed['complete'] is True
      and closed['observed_echild'] is True and closed['leader_reaped'] is True
      and closed['deadline_exceeded'] is False and closed['errors']==[] and closed['remaining_direct_children']==[],
      'original cleanup/ECHILD closure required')
    require(type(closed['elapsed_ns']) is int and 0<=closed['elapsed_ns']<int(cleanup*1e9),
      'cleanup completed after original deadline')
    return {'request_sha256':digest(request_raw),'receipt_sha256':digest(receipt_raw),
      'qualification_seconds':seconds,'cleanup_seconds':cleanup,'returned_extra_fields':['receipt_sha256','supervisor_returncode']}

def author_spec(spec,root,output):
    fields={'schema','context','author','argv','env','cwd','qualification_seconds','cleanup_seconds','inputs','outputs','tools'}
    require(type(spec) is dict and set(spec)==fields and spec['schema']==AUTHOR_INPUT_SCHEMA,
      'closed source author input required')
    author=relative(spec['author'])
    require(author.startswith('tools/generate_hia_') and author.endswith('.py') and '/' not in author[6:],
      'explicit source-bound HIA author required')
    require(type(spec['tools']) is dict and 'python' in spec['tools'],'explicit Python role required')
    for role,ref in spec['tools'].items():
        require(type(role) is str and re.fullmatch('[a-zA-Z0-9_.-]+',role),'plain tool role required');checked_pin(ref)
    checked_author_arguments(spec['argv'],spec['tools']['python']['path'],root,author)
    require(spec['cwd']==str(root) and type(spec['env']) is dict
      and all(type(k) is str and type(v) is str and k and '=' not in k and '\0' not in k+v for k,v in spec['env'].items())
      and spec['env'].get('GIT_OPTIONAL_LOCKS')=='0' and spec['env'].get('PYTHONDONTWRITEBYTECODE')=='1'
      and not any(k in spec['env'] for k in ('PYTHONPATH','PYTHONHOME')),'explicit source author environment required')
    seconds=spec['qualification_seconds']
    require(type(seconds) in (int,float) and math.isfinite(seconds) and 0<seconds<=180
      and spec['cleanup_seconds']==3,'original source-author limits required')
    require(type(spec['inputs']) is dict and type(spec['outputs']) is dict and spec['outputs'],
      'complete explicit input/output maps required')
    for name,ref in spec['inputs'].items():relative(name);checked_pin(ref)
    destinations=set()
    for name,destination in spec['outputs'].items():
        relative(name);require(type(destination) is str,'output path must be text');path=Path(destination)
        require(path.is_absolute() and path.is_relative_to(output/'products') and destination not in destinations
          and not path.is_relative_to(root),'distinct external source outputs required');destinations.add(destination)
    return author

def author_inputs(spec,core,capture):
    paths=support_paths(capture.read(core.root/CONTRACT,limit=64<<20))
    needed={READER,'tools/hia_selfhost_process_owner.py',spec['author']}
    require(needed<=set(paths) and needed<=set(core.rows),'author infrastructure outside current cold source')
    for name in needed:
        raw=capture.read(core.root/name,limit=64<<20)
        require(blob(raw)==core.rows[name]['blob'],'source-author infrastructure changed')
    for ref in spec['inputs'].values():capture.pinned(ref)
    for role,ref in spec['tools'].items():capture.pinned_tool(role,ref)
    return {'inputs':{name:capture.records[ref['path']] for name,ref in spec['inputs'].items()},
      'tools':{name:capture.records[ref['path']] for name,ref in spec['tools'].items()}}

def run_recipe_author(spec,output):
    """One actual source author; never discard the original failure receipts."""
    core=capture_core(spec['context']);output=canonical(output,fresh=True)
    require(not output.is_relative_to(core.root) and not core.root.is_relative_to(output),'author output overlaps Core')
    author=author_spec(spec,core.root,output);cap=Capture();before=author_inputs(spec,core,cap)
    require(canonical(spec['tools']['python']['path'])==Path(sys.executable).resolve(strict=True),
      'owner must use selected Python role')
    owner=actual_module(core,cap,'tools.hia_selfhost_process_owner')
    implementation=digest(cap.read(core.root/'tools/hia_selfhost_process_owner.py',limit=64<<20))
    output.mkdir(mode=0o700);(output/'products').mkdir(mode=0o700)
    for destination in spec['outputs'].values():
        path=Path(destination);path.parent.mkdir(parents=True,exist_ok=True);canonical(path,fresh=True)
    paths={k:str(output/name) for k,name in (('stdout_path','stdout.bin'),('stderr_path','stderr.bin'),('receipt_path','owner.json'))}
    result=None;primary=None;closure=[];outputs={};relation=None;originals={};actual=None
    try:
        result=owner.run_owned(spec['argv'],cwd=core.root,env=spec['env'],**paths,
          qualification_seconds=spec['qualification_seconds'],cleanup_seconds=spec['cleanup_seconds'])
        for key,path in {**paths,'request':paths['receipt_path']+'.request.json',
          'owner_stdout':paths['receipt_path']+'.stdout.log','owner_stderr':paths['receipt_path']+'.stderr.log'}.items():
            raw=cap.read(path,limit=64<<20);originals[key]=pin(raw,path)
        relation=validate_owner(result,cap.pinned(originals['request']),cap.pinned(originals['receipt_path']),
          argv=spec['argv'],cwd=core.root,env=spec['env'],seconds=spec['qualification_seconds'],
          cleanup=spec['cleanup_seconds'],implementation=implementation,paths=paths)
        actual=directory_map(output/'products',cap)
        require({row['path'] for row in actual['files'].values()}==set(spec['outputs'].values()),
          'source-author product membership differs')
        for name,path in spec['outputs'].items():outputs[name]=pin(cap.read(path,limit=64<<20),path)
    except BaseException as error:primary=error
    finally:
        for label,action in (('Core/Git',core.recheck),('author inputs',cap.close)):
            try:action()
            except BaseException as error:closure.append({'domain':label,'error':repr(error)})
    report={'schema':AUTHOR_SCHEMA,'status':'SOURCE_AUTHOR_COMPLETED' if primary is None and not closure else 'SOURCE_AUTHOR_FAILED',
      'input':spec,'core_source_before':core.snapshot,'core_source_after':core.snapshot if not closure else None,
      'git_before':core.git,'git_after':core.git if not closure else None,'inputs_before':before['inputs'],
      'inputs_after':before['inputs'] if not closure else None,'tools_before':before['tools'],
      'tools_after':before['tools'] if not closure else None,'owner_returned':result,'owner_files':originals,
      'owner_relation':relation,'outputs':outputs,'output_tree':actual,
      'output_physical':{n:cap.records[p['path']] for n,p in outputs.items()},
      'closure_errors':closure,'failure':repr(primary) if primary else None,**SCOPE}
    reference=new_file(output/'AUTHOR_REPORT.json',wire(report))
    if primary is not None or closure:
        raise ValueError({'author_failed':reference,'failure':report['failure'],'closure_errors':closure}) from primary
    return report,reference

@dataclass
class RecipeAuthor:
    reference:dict
    capture:Capture
    core:CoreCapture
    report:dict
    def recheck(self):
        self.core.recheck();self.capture.close()
        observed=directory_map(Path(self.reference['path']).parent/'products',self.capture)
        require(observed==self.report['output_tree'],'original author product tree changed')

def admit_recipe_author(reference,context,*,core=None):
    cap=Capture();report=document(cap.pinned(reference))
    require(type(report) is dict and report.get('schema')==AUTHOR_SCHEMA and report.get('status')=='SOURCE_AUTHOR_COMPLETED'
      and report.get('closure_errors')==[] and report.get('failure') is None
      and all(report.get(k) is v for k,v in SCOPE.items()),'completed original source author required')
    spec=report['input'];require(same(spec['context'],context),'recipe author belongs to another current context')
    core=capture_core(context) if core is None else core
    require(same(core.context,context),'original Core capture context differs')
    output=canonical(Path(reference['path']).parent)
    require(Path(reference['path']).name=='AUTHOR_REPORT.json','fixed original author report required')
    author_spec(spec,core.root,output);current=author_inputs(spec,core,cap)
    require(same(report['core_source_before'],core.snapshot) and same(report['core_source_after'],core.snapshot)
      and same(report['git_before'],core.git) and same(report['git_after'],core.git),'original Core/Git authority changed')
    require(same(report['inputs_before'],current['inputs']) and same(report['inputs_after'],current['inputs'])
      and same(report['tools_before'],current['tools']) and same(report['tools_after'],current['tools']),
      'complete original author inputs/tools differ')
    paths={k:str(output/name) for k,name in (('stdout_path','stdout.bin'),('stderr_path','stderr.bin'),('receipt_path','owner.json'))}
    expected={**paths,'request':paths['receipt_path']+'.request.json',
      'owner_stdout':paths['receipt_path']+'.stdout.log','owner_stderr':paths['receipt_path']+'.stderr.log'}
    require(set(report['owner_files'])==set(expected),'complete original request/receipt/dual streams required')
    raw={}
    for key,path in expected.items():
        ref=report['owner_files'][key];require(ref['path']==path,'original owner file path differs');raw[key]=cap.pinned(ref)
    relation=validate_owner(report['owner_returned'],raw['request'],raw['receipt_path'],argv=spec['argv'],cwd=core.root,
      env=spec['env'],seconds=spec['qualification_seconds'],cleanup=spec['cleanup_seconds'],
      implementation=digest(cap.read(core.root/'tools/hia_selfhost_process_owner.py',limit=64<<20)),paths=paths)
    require(same(relation,report['owner_relation']),'original owner relation differs')
    require(set(report['outputs'])==set(spec['outputs'])==set(report['output_physical']),'complete authored output set differs')
    for name,ref in report['outputs'].items():
        require(ref['path']==spec['outputs'][name],'authored output path differs');cap.pinned(ref)
        require(same(cap.records[ref['path']],report['output_physical'][name]),'authored output physical identity differs')
    result=RecipeAuthor(reference,cap,core,report);result.recheck();return result

def decode_plan(raw,*,core=None,capture=None):
    if core is None:
        from tools import hia_release_source_plan as parser
    else:
        require(capture is not None,'captured Core source plan requires its file observer')
        parser=actual_module(core,capture,'tools.hia_release_source_plan')
    require(parser.SCHEMA=='hepta.hia.release-source-plan.v1'
      and parser.MAX_PLAN_BYTES==16384 and parser.MAX_STAGES==31,'unchanged SourcePlan v1 limits required')
    return parser.parse(raw).document()

def flag_arguments(arguments):
    require(type(arguments) is list,'argument list required');result={};i=0
    while i<len(arguments):
        key=arguments[i];require(key.startswith('--') and key not in result,'duplicate or positional author argument')
        if key=='--current-core-inventory':result[key]=True;i+=1
        else:
            require(i+1<len(arguments) and not arguments[i+1].startswith('--'),'complete author argument value required')
            result[key]=arguments[i+1];i+=2
    return result

def owner_table_chain(authors,plan_reference,plan):
    required=('tools/generate_hia_release_owner.py','tools/generate_hia_worker_install_owner.py',
      'tools/generate_hia_current_selected_release_members.py')
    chosen={name:[x for x in authors if x.report['input']['author']==name] for name in required}
    require(all(len(x)==1 for x in chosen.values()),'one actual release/worker/table author required')
    release,worker,table=(chosen[name][0] for name in required);six={};directories={}
    for role,author,stem in (('release',release,'current_release'),('worker',worker,'current_worker_install')):
        report=author.report;spec=report['input'];args=flag_arguments(checked_author_arguments(spec['argv'],
          spec['tools']['python']['path'],spec['context']['core']['root'],spec['author']))
        expected={BOOT+stem+'_'+part+'.hepta' for part in ('owner','dag','owner_packer')}
        require(set(report['outputs'])==expected,'complete three current owner outputs required')
        parents={str(Path(ref['path']).parent) for ref in report['outputs'].values()}
        require(len(parents)==1,'one ordinary current owner products directory required');directory=parents.pop()
        require(args=={'--source-plan':plan_reference['path'],'--current-core-inventory':True,
          '--output-stem':stem,'--output-directory':directory},'current owner arguments differ')
        require(any(ref==plan_reference for ref in spec['inputs'].values()),'owner did not capture same source plan')
        for name,ref in report['outputs'].items():
            require(Path(ref['path']).name==Path(name).name,'current owner filename differs');six[name]=ref
        directories[role]=directory
    spec=table.report['input'];outputs=table.report['outputs']
    require(set(outputs)=={plan['member_recipe']} and plan['member_recipe']==BOOT+'current_selected_release_member_sources.tsv',
      'one explicit current selected table required')
    args=flag_arguments(checked_author_arguments(spec['argv'],spec['tools']['python']['path'],
      spec['context']['core']['root'],spec['author']))
    require(args=={'--core-root':spec['context']['core']['root'],'--release-output-directory':directories['release'],
      '--worker-output-directory':directories['worker'],'--source-plan':plan_reference['path'],
      '--output':outputs[plan['member_recipe']]['path']},'selected member author arguments differ')
    captured=list(spec['inputs'].values())
    require(all(ref in captured for ref in (plan_reference,release.reference,worker.reference,*six.values())),
      'selected table lost actual two producer reports or six owner outputs')
    return {'release_author':release.reference,'worker_author':worker.reference,'table_author':table.reference,
      'source_plan':plan_reference,'dynamic_owner_sources':six,'member_table':outputs[plan['member_recipe']]}

def _read_original_prepared(reference,context,old_schema,new_schema,old_reader,new_reader):
    """Run one complete original reader after its own original manifest read."""
    capture=Capture();raw=capture.pinned(reference);report=document(raw)
    require(type(report) is dict and report.get('schema') in (old_schema,new_schema),
      'prepared manifest is outside both original readers')
    reader=old_reader if report['schema']==old_schema else new_reader
    admission=reader(reference,context)
    capture.close()
    return admission,report,capture.records[reference['path']]

def prepared_admissions(references,context,compiler,cold_report,plan,core,capture):
    require(type(references) is list and len(references)==8,'exact eight prepared groups required')
    old=actual_module(core,capture,'tools.hia_current_worker_prepared_inputs')
    new=actual_module(core,capture,'tools.hia_current_worker_remaining_inputs')
    require(old.SCHEMA=='hepta.hia.current-worker-prepared-inputs.v2'
      and new.SCHEMA=='hepta.hia.current-worker-remaining-inputs.v1',
      'distinct closed prepared manifest schemas required')
    selected=[];kinds=set();used=set();pairs=[]
    def retain(index,original):
        reference=references[index];admission,observed_report,observed_identity=original
        raw=capture.pinned(reference);report=document(raw)
        require(same(report,observed_report)
          and same(capture.records[reference['path']],observed_identity),
          'original prepared manifest changed during independent read')
        module=old if report['schema']==old.SCHEMA else new
        require(same(admission.report,report) and same(admission.reference,reference),
          'actual prepared reader returned different original evidence')
        kind=report['kind'];domain=GROUPS[:3] if module is old else GROUPS[3:]
        require(kind in domain and kind not in kinds,'prepared group repeated or crossed schema')
        require(same(report['context'],context),'prepared source context differs')
        configuration=report if module is old else report['producer_config']
        require(same(configuration['compiler'],compiler) and same(configuration['cold_report'],cold_report),
          'prepared compiler/cold input differs')
        stages=report['stage_paths']
        require(type(stages) is list and len(stages)==2 and stages[0]!=stages[1]
          and type(report['stages']) is dict and set(report['stages'])==set(stages),
          'exact prepared first and consumer pair required')
        require(all(p in plan['stage_paths'] and p not in used for p in stages)
          and plan['stage_paths'].index(stages[1])==plan['stage_paths'].index(stages[0])+1,
          'prepared capture must immediately precede its original consumer')
        kinds.add(kind);used.update(stages);selected.append(admission);pairs.append({'kind':kind,'stage_paths':stages,'manifest':reference})
    independent_calls([(_read_original_prepared,(reference,context,old.SCHEMA,new.SCHEMA,
      old.admit_prepared,new.admit_prepared),{}) for reference in references],observe=retain)
    require(kinds==set(GROUPS) and len(used)==16,'complete original three plus current five groups required')
    return selected,pairs

def owner_imports(compiler,cold_report,capture):
    """Bind only the two original external owner inputs already cold-admitted."""
    checked_pin(compiler,empty=False);checked_pin(cold_report,empty=False)
    require(compiler['path']!=cold_report['path'],'compiler and cold report require distinct original files')
    result={}
    for name,reference in (('selfhost.image.bin',compiler),('hia-release-cold-report.json',cold_report)):
        checked_pin(reference,empty=False);capture.pinned(reference)
        result[name]={**reference,'physical':capture.records[reference['path']]['physical'],
          'authority_domain':'native-owner-input'}
    return result

def stage_graph(plan,stages,initial,materials,decoder,*,owner_inputs=None):
    products=set(initial);graph=[];owner_inputs={} if owner_inputs is None else owner_inputs
    reserved={'selfhost.image.bin','hia-release-cold-report.json','hia-source-build'}
    require(len(initial)==201 and len(products)==201 and not(products&reserved),
      'current member product domain differs')
    require(type(owner_inputs) is dict and (not owner_inputs or
      set(owner_inputs)=={'selfhost.image.bin','hia-release-cold-report.json'}),
      'only the complete original compiler and cold inputs may enter the owner graph')
    for row in owner_inputs.values():
        require(type(row) is dict and set(row)=={'path','bytes','sha256','physical','authority_domain'}
          and row['authority_domain']=='native-owner-input','original owner input authority differs')
        checked_pin({k:row[k] for k in ('path','bytes','sha256')},empty=False)
        require(type(row['physical']) is dict and set(row['physical'])==set(FIELDS)
          and all(type(row['physical'][k]) is int for k in FIELDS)
          and row['physical']['st_size']==row['bytes'] and row['physical']['st_nlink']==1
          and stat.S_ISREG(row['physical']['st_mode'])
          and not(stat.S_IMODE(row['physical']['st_mode'])&0o7022),
          'complete bounded private owner input physical identity required')
    if owner_inputs:
        require(len({row['path'] for row in owner_inputs.values()})==2,'original owner inputs alias one file')
    for path in plan['stage_paths']:
        require(path in stages,'selected stage bytes absent');decoded=decoder(stages[path])
        require(type(decoded) is dict and all(k in decoded for k in ('imports','outputs','captures')),
          'complete native DAG decoder relation required')
        imports=tuple(decoded['imports']);outputs=tuple(decoded['outputs']);captures=tuple(decoded['captures'])
        require(set(imports)<=products|set(owner_inputs),'stage imports a missing or future product')
        require(outputs and len(outputs)==len(set(outputs)) and not(set(outputs)&(products|reserved)),
          'stage publication duplicates an existing or reserved owner product')
        for alias,name in captures:
            relative(alias);relative(name);require(name in materials,'native capture lacks three-domain source pin')
        products.update(outputs);require(len(products)<=512,'original release publication budget exceeded')
        graph.append({'stage':path,'imports':list(imports),'outputs':list(outputs),
          'captures':[{'alias':a,'source':n} for a,n in captures],'sha256':digest(stages[path])})
    return {'initial_products':list(initial),'owner_inputs':owner_inputs,
      'stages':graph,'all_products':sorted(products)}

# Complete capture-helper/table-reader semantic model; paths and table extents remain dynamic.
_CAPTURE_FUNCTION_AST_SHA256 = {'capture_row': '249eaf0c914f5695ef9be09b2251e44eda7ddbf3cc1937ee6c951fd82e4df669', 'capture_relative': '2b6321111ea24c82dec9550c5ab97cddf295bcb02659a1907250909ab0ae587e', 'capture_one': '305137a800a08136ee97fbebe96babe49c53f9c0d56375fa75328119d8ba2b33', 'capture_kit': 'a028fd081881721322656bd04808180aa4c53394c73c61894d413d12317b445f', 'member_capture': '07406d21cf6deb31e826d13e1e5dce16c0421a660ca03fe461a7705033c04f55', 'dag_capture': 'a8023d28740b3d1e3d8ca39b5a92ecc5d1abb9185f144556e8b85ba41aa7aac2', 'business': '5cf4471b3305e35262ecd5670a5f8581c3c8e29e364ba8daf627a56018696950', 'member_loop': '1d4d86da08936869627ad0152e7eba6abdc37d918c664e56577a154c32748494', 'binding_check': '1a8ebcb4cf470727db05c038ad4e8cf08434f721e801999d88d6f1c0b4297bd7', 'dag': '72460e90cb116ba35e7659e0f215e19483bd5e5168ecbb23e76fdf34d755fd07', 'source_audit': '1794ef8883f4bc792b84f3548b421638b27e6befe6373bbc0312d88d0410c193'}

def _capture_ast(value):
    """Stable full AST fields, including the pre-3.12 empty type-parameter spelling."""
    if isinstance(value, ast.AST):
        fields = {}
        for name in value._fields:
            item = getattr(value, name)
            if isinstance(value, ast.FunctionDef) and name == 'type_params' and item == []:
                continue
            fields[name] = _capture_ast(item)
        return {'node': type(value).__name__, 'fields': fields}
    if isinstance(value, list):
        return [_capture_ast(item) for item in value]
    if type(value) is bytes:
        return {'bytes_hex': value.hex()}
    require(value is None or type(value) in (str, int, bool), 'unmodelled capture AST field')
    return value



# Full raw helper bodies and ordered caller records are separate from path discovery.
_RAW_CAPTURE_FUNCTION_AST_SHA256 = {'capture_begin': '07456a6c79ed8fc6c57b09789cfe4e676a8b58fd8954626f259ae4b3b7fc3177', 'capture_request': 'b3d869c4b7c8c4ed3f97ed6f82c96b42dda1fa759f2aae4f5ea82fc022d661a9'}
_RAW_CAPTURE_CALLS = {'binding_check': ['capture_request(o, w, capture_one(s, w, get(w, row + 16), get(w, row + 24), '
                   'C_DATA_ALIAS, L_DATA_ALIAS, MAGIC_RAW), 1216)'],
 'business': ['capture_request(o, w, capture_kit(s, w, C_POLICY_ROLE, L_POLICY_ROLE, C_PACKER_ROLE, '
              'L_PACKER_ROLE, MAGIC_NAMED), 1003)',
              'capture_request(o, w, capture_kit(s, w, C_COMPOSER_POLICY, L_COMPOSER_POLICY, C_PACKER_ROLE, '
              'L_PACKER_ROLE, MAGIC_NAMED), 1011)',
              'capture_request(o, w, capture_kit(s, w, C_PLAN_POLICY, L_PLAN_POLICY, C_PACKER_ROLE, '
              'L_PACKER_ROLE, MAGIC_KIT), 1015)',
              'capture_request(o, w, capture_one(s, w, C_RECIPE_PATH, L_RECIPE_PATH, C_DATA_ALIAS, '
              'L_DATA_ALIAS, MAGIC_RAW), 1018)',
              'capture_request(o, w, capture_kit(s, w, C_STAGE_POLICY, L_STAGE_POLICY, C_PACKER_ROLE, '
              'L_PACKER_ROLE, MAGIC_KIT), 1024)',
              'capture_request(o, w, capture_one(s, w, get(w, row), get(w, row + 8), get(w, row + 16), '
              'get(w, row + 24), MAGIC_RAW), 1302)'],
 'capture_kit': ['capture_begin(s, w, tag, 3)'],
 'capture_one': ['capture_begin(s, w, tag, 1)'],
 'cold_admission': ['capture_request(o, w, capture_kit(s, w, C_COLD_POLICY, L_COLD_POLICY, C_PACKER_ROLE, '
                    'L_PACKER_ROLE, MAGIC_KIT), 4301)',
                    'capture_request(o, w, capture_one(s, w, C_CONTRACT_PATH, L_CONTRACT_PATH, C_DATA_ALIAS, '
                    'L_DATA_ALIAS, MAGIC_RAW), 4304)'],
 'compiler_manifest': ['capture_request(o, w, capture_kit(s, w, C_MANIFEST_POLICY, L_MANIFEST_POLICY, '
                       'C_CORE_PACKER, L_CORE_PACKER, MAGIC_KIT), 2001)'],
 'dag': ['capture_request(o, w, capture_one(s, w, get(w, path), get(w, path + 8), C_DATA_ALIAS, '
         'L_DATA_ALIAS, MAGIC_RAW), 5001)'],
 'dag_capture': ['capture_begin(s, w, dag_arg(w, 0), count)'],
 'dag_execute': ['capture_request(o, w, dag_capture(s, w), 5004)'],
 'frontend': ['capture_request(o, w, capture_kit(s, w, C_FILTER_POLICY, L_FILTER_POLICY, C_ENTRY_PACKER, '
              'L_ENTRY_PACKER, MAGIC_KIT), 6001)',
              'capture_begin(s, w, MAGIC_MULTI, 2)',
              'capture_request(o, w, choose(at == 0, 0, at - 393216), 6004)',
              'capture_request(o, w, capture_kit(s, w, C_ENTRY_BINDER, L_ENTRY_BINDER, C_PACKER_ROLE, '
              'L_PACKER_ROLE, MAGIC_KIT), 6011)'],
 'member_capture': ['capture_begin(s, w, choose(get(w, 1000) == 1, MAGIC_IMAGE, MAGIC_MULTI), get(w, 1000))'],
 'member_loop': ['capture_request(o, w, capture_kit(s, w, C_FILTER_POLICY, L_FILTER_POLICY, get(w, record + '
                 '24), get(w, record + 32), MAGIC_KIT), 1201)',
                 'capture_request(o, w, member_capture(s, w), 1206)',
                 'capture_request(o, w, capture_one(s, w, 530000, L_CORE_PREFIX + get(w, row + 32), '
                 'C_DATA_ALIAS, L_DATA_ALIAS, MAGIC_RAW), 1215)'],
 'source_audit': ['capture_begin(s, w, MAGIC_AUDIT, count)', 'capture_request(o, w, at - 393216, 4501)'],
 'worker_frontend': ['capture_request(o, w, capture_kit(s, w, C_FILTER_POLICY, L_FILTER_POLICY, '
                     'C_WORKER_ENTRY_PACKER, L_WORKER_ENTRY_PACKER, MAGIC_KIT), 6101)',
                     'capture_begin(s, w, MAGIC_MULTI, 2)',
                     'capture_request(o, w, choose(at == 0, 0, at - 393216), 6104)',
                     'capture_request(o, w, capture_kit(s, w, C_WORKER_ENTRY_BINDER, L_WORKER_ENTRY_BINDER, '
                     'C_PACKER_ROLE, L_PACKER_ROLE, MAGIC_KIT), 6111)']}
_WORKER_RAW_CAPTURE_CALLS = {'worker_configuration': ['capture_request(o, w, capture_kit(s, w, C_FILTER_POLICY, L_FILTER_POLICY, '
                          'W_C_CONFIG_PACKER, W_L_CONFIG_PACKER, MAGIC_KIT), 7102)',
                          'capture_begin(s, w, MAGIC_MULTI, 3)',
                          'capture_request(o, w, choose(at == 0, 0, at - 393216), 7105)'],
 'worker_result': ['capture_request(o, w, capture_kit(s, w, W_C_RESULT_POLICY, W_L_RESULT_POLICY, '
                   'C_PACKER_ROLE, L_PACKER_ROLE, MAGIC_KIT), 7812)']}
_WORKER_CAPTURE_FUNCTION_AST_SHA256 = {'worker_configuration': '1b8e105160797007771935767c993464d50d00737aa71ec832c16c1ba1f085e5', 'worker_result': '9af97fcf7ce06e7d87fc078b86e949cf6a02f6788c129e90e080ebeffae721ec'}
_WORKER_AUTHOR_AST_SHA256 = {'raw_policies': '52f18c3f9c404a6a27f511ed069f10377d49e49d4cd14019c46970b7a5e36c78', 'constant_source': 'd73af56908f32a9e509b2dc73708ba45a763b7ba0f00f332290e535be4f59518', '_policy_source': '6772b3cb8faf2d7284e56844e6077bf8f882b65178b39b022b552b61bb7b4a3c', 'policy_source': '3dd1badbe0cbfb7c6a774eecc577b4771eadd28d3dbedc938162892cf184f9fe', 'replace_once': '2337e54cccd1246905f994513511048bbc5390464d6b795cf9a4f1cd2d6e0c9c', 'compact_owner_constants': 'b8021a936b442b6a3169b6b967d620402413d4576a7ee331075287778a8910ef', 'compact_artifact_header': '59f812e9a7f9da97341dd3eff8818dcedb202147a621865415b237d225d2abb0', 'release_alias_source': '5fa2f8ffba9cb45acd7183ddbf74965bce864131e9104f0655eec9f03cb5cd72'}

def _capture_functions(*sources):
    functions = {}
    for label, source in sources:
        require(type(source) is str, 'complete native capture source required')
        tree = ast.parse(source)
        require(all(isinstance(node, ast.FunctionDef) for node in tree.body),
          'native capture source must contain only complete functions')
        for node in tree.body:
            require(node.name not in functions, 'duplicate native capture function')
            functions[node.name] = (label, node)
    return functions


def _raw_capture_calls(function):
    calls = []
    class OrderedCalls(ast.NodeVisitor):
        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id in ('capture_begin', 'capture_request'):
                calls.append(_capture_ast(node))
            self.generic_visit(node)
    OrderedCalls().visit(function)
    return calls


def _validate_raw_capture_model(functions, *, worker=False):
    known = {'capture_begin', 'capture_request', 'capture_row', 'capture_relative', 'capture_one', 'capture_kit'}
    observed = {}
    for name, (_, function) in functions.items():
        require(not name.startswith('capture_') or name in known, 'unknown native capture helper')
        parents = {id(child):node for node in ast.walk(function) for child in ast.iter_child_nodes(node)}
        for node in ast.walk(function):
            if isinstance(node, ast.Name) and node.id.startswith('capture_'):
                parent = parents.get(id(node))
                require(node.id in known and isinstance(parent, ast.Call) and parent.func is node,
                  'capture helper aliases and indirect references are not modelled')
            if isinstance(node, ast.Attribute) and node.attr.startswith('capture_'):
                raise ValueError('attribute-based capture helper indirection is not modelled')
        calls = _raw_capture_calls(function)
        if calls:
            observed[name] = calls
    for name, expected in _RAW_CAPTURE_FUNCTION_AST_SHA256.items():
        require(name in functions and digest(wire(_capture_ast(functions[name][1]))) == expected,
          'complete raw native capture helper changed: ' + name)
    def expected(current_cold):
        rows = {name:list(calls) for name, calls in _RAW_CAPTURE_CALLS.items()}
        if current_cold:
            rows['cold_admission'].append(
              'capture_request(o, w, capture_kit(s, w, C_CURRENT_INVENTORY_POLICY, '
              'L_CURRENT_INVENTORY_POLICY, C_PACKER_ROLE, L_PACKER_ROLE, MAGIC_KIT), 4314)')
        if worker:
            require(not set(rows).intersection(_WORKER_RAW_CAPTURE_CALLS), 'Worker raw caller names collide')
            rows.update(_WORKER_RAW_CAPTURE_CALLS)
        return {name:[_capture_ast(ast.parse(call, mode='eval').body) for call in calls]
          for name, calls in rows.items()}
    require(same(observed, expected(False)) or same(observed, expected(True)),
      'complete ordered raw native capture caller relation changed')


def native_capture_requirements(owner, plan, member_paths, graph):
    """Derive capture names from the actual configured owner and complete tables.

    Indexed capture helpers retain their complete reviewed ASTs; unknown
    indirection is refused. Names and counts come from the actual text, member,
    stage and adapter maps. This condition does not authorize owner execution.
    """
    require(type(owner.TEXT) is dict and type(owner.POLICY) is str
      and type(owner.DAG_POLICY) is str, 'complete configured owner source required')
    require(type(plan) is dict and set(plan) == {'schema', 'member_recipe', 'stage_paths'}
      and plan['schema'] == 'hepta.hia.release-source-plan.v1', 'actual source plan required')
    stages = plan['stage_paths']
    require(type(stages) is list and 1 <= len(stages) <= 31 and len(set(stages)) == len(stages),
      'original ordered stage domain required')
    require(tuple(BOOT + 'release_stage_' + name + '.hiastd' for name in owner.RELEASE_DAGS)
      == tuple(stages), 'configured owner stages differ from actual source plan')
    require(owner.TEXT.get('RECIPE_PATH') == relative(plan['member_recipe']).encode('ascii')
      and owner.TEXT.get('CORE_PREFIX') == BOOT.encode('ascii'), 'configured capture prefixes differ')
    require(type(member_paths) in (tuple, list, set) and member_paths,
      'complete actual member source paths required')
    require(type(graph) is dict and type(graph.get('stages')) is list
      and [row['stage'] for row in graph['stages']] == stages, 'complete ordered native stage graph required')
    domains = {name: set() for name in ('fixed', 'resources', 'members', 'stages', 'stage_captures', 'bindings')}
    def add(domain, name):
        domains[domain].add(relative(name))
    def text(name):
        raw = owner.TEXT.get(name)
        require(type(raw) is bytes and raw and b'\0' not in raw, 'complete capture text required: ' + name)
        return raw.decode('ascii')
    def constant(path, length):
        if isinstance(path, ast.Name) and path.id.startswith('C_'):
            name = path.id[2:]
            require(isinstance(length, ast.Name) and length.id == 'L_' + name,
              'capture path and declared byte extent differ')
            return text(name)
        return None
    functions = {}
    for label, source in (('POLICY', owner.POLICY), ('DAG_POLICY', owner.DAG_POLICY)):
        tree = ast.parse(source)
        require(all(isinstance(node, ast.FunctionDef) for node in tree.body),
          'owner capture source must contain complete function declarations')
        for node in tree.body:
            require(node.name not in functions, 'duplicate owner function name')
            functions[node.name] = (label, node)
    _validate_raw_capture_model(functions)
    for name, expected in _CAPTURE_FUNCTION_AST_SHA256.items():
        require(name in functions and digest(wire(_capture_ast(functions[name][1]))) == expected,
          'native capture implementation changed outside the declared model: ' + name)
    generic = {'capture_row', 'capture_relative', 'capture_one', 'capture_kit', 'member_capture', 'dag_capture'}
    dynamic = {
        ('business', 'capture_one(s, w, get(w, row), get(w, row + 8), get(w, row + 16), get(w, row + 24), MAGIC_RAW)'): 'resources',
        ('member_loop', 'capture_kit(s, w, C_FILTER_POLICY, L_FILTER_POLICY, get(w, record + 24), get(w, record + 32), MAGIC_KIT)'): 'members',
        ('member_loop', 'capture_one(s, w, 530000, L_CORE_PREFIX + get(w, row + 32), C_DATA_ALIAS, L_DATA_ALIAS, MAGIC_RAW)'): 'members',
        ('binding_check', 'capture_one(s, w, get(w, row + 16), get(w, row + 24), C_DATA_ALIAS, L_DATA_ALIAS, MAGIC_RAW)'): 'bindings',
        ('dag', 'capture_one(s, w, get(w, path), get(w, path + 8), C_DATA_ALIAS, L_DATA_ALIAS, MAGIC_RAW)'): 'stages',
    }
    dynamic_nodes = {(name, ast.dump(ast.parse(call, mode='eval').body, include_attributes=False)): domain
      for (name, call), domain in dynamic.items()}
    seen_dynamic = set()
    for name, (_, function) in functions.items():
        for call in ast.walk(function):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
                continue
            kind = call.func.id
            if kind.startswith('capture_'):
                require(kind in {'capture_row', 'capture_relative', 'capture_one', 'capture_kit',
                                  'capture_begin', 'capture_request'}, 'unknown native capture operation')
            if kind not in {'capture_row', 'capture_relative', 'capture_one', 'capture_kit'}:
                continue
            require(not call.keywords and len(call.args) == 7, 'native capture argument shape changed')
            if name in generic:
                continue
            key = (name, ast.dump(call, include_attributes=False))
            if key in dynamic_nodes:
                seen_dynamic.add(key)
                if kind == 'capture_kit':
                    add('fixed', BOOT + text('SELFHOST'))
                    add('fixed', BOOT + text('FILTER_POLICY'))
                continue
            require(kind != 'capture_row', 'unresolved direct native capture row')
            indices = ((2, 3), (4, 5)) if kind == 'capture_kit' else ((2, 3),) if kind == 'capture_one' else ((3, 4),)
            for path_at, length_at in indices:
                value = constant(call.args[path_at], call.args[length_at])
                require(value is not None, 'unresolved native capture path: ' + name)
                add('fixed', value if kind == 'capture_one' else BOOT + value)
            if kind == 'capture_kit':
                add('fixed', BOOT + text('SELFHOST'))
    require(seen_dynamic == set(dynamic_nodes), 'complete original indexed capture domain changed')
    require(type(owner.RESOURCES) in (tuple, list) and owner.RESOURCES, 'complete owner resource table required')
    for path in owner.RESOURCES:
        add('resources', path)
    for path in member_paths:
        add('members', path)
    for path in stages:
        add('stages', path)
    for stage in graph['stages']:
        require(type(stage['captures']) is list, 'complete stage capture list required')
        for capture in stage['captures']:
            require(type(capture) is dict and set(capture) == {'alias', 'source'}, 'complete stage capture row required')
            relative(capture['alias']); add('stage_captures', capture['source'])
    require(type(owner.ROLES) is dict and owner.ROLES and type(owner.VARIANTS) is dict and owner.VARIANTS,
      'complete current binding declarations required')
    for role, info in owner.ROLES.items():
        require(type(role) is str and type(info) in (tuple, list) and len(info) == 5, 'complete direct-call binding row required')
        add('bindings', str(info[2]))
    add('bindings', str(owner.REFERENCE_CLI_ADAPTER))
    for info in owner.VARIANTS.values():
        require(type(info) in (tuple, list) and len(info) == 5, 'complete agent binding row required')
        add('bindings', str(info[3]))
    required = set().union(*domains.values())
    require(1 <= len(required) <= 4096, 'original source inventory count bound')
    nonproduct = set().union(*(paths for domain, paths in domains.items() if domain != 'stage_captures'))
    return {'required_paths': sorted(required), 'nonproduct_paths': sorted(nonproduct),
      'domains': {name: sorted(paths) for name, paths in domains.items()},
      'indexed_capture_sites': len(seen_dynamic), 'execution_authorized': False}


def _worker_author_model(source):
    require(type(source) is bytes, 'complete current Worker author bytes required')
    nodes = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)]
    functions = {node.name:node for node in nodes}
    require(len(functions) == len(nodes), 'duplicate Worker author function')
    observed = {}
    for name, expected in _WORKER_AUTHOR_AST_SHA256.items():
        require(name in functions, 'Worker author function absent: ' + name)
        observed[name] = digest(wire(_capture_ast(functions[name])))
        require(observed[name] == expected, 'Worker capture composition changed outside the declared model: ' + name)
    return observed


def _worker_stage_paths(worker, protocol):
    require(protocol.number == '03' and protocol.options_magic == b'HIAWOP03'
      and protocol.install_stem == 'worker_install', 'actual current Worker transport required')
    require(type(worker.STAGES) is tuple and len(worker.STAGES) == 17
      and len(set(worker.STAGES)) == len(worker.STAGES)
      and all(type(kind) is str and re.fullmatch('[a-z][a-z0-9_]*', kind) for kind in worker.STAGES),
      'complete original ordered Worker stage declarations required')
    return tuple(relative(BOOT + protocol.install_stem + '_' + kind + '.hiastd') for kind in worker.STAGES)


def _worker_constant_relation(worker, protocol, stage_paths):
    words, source = worker.constant_source(protocol.number)
    require(type(words) is dict and type(source) is str
      and all(type(name) is str and type(value) is int and 0 <= value < 1 << 64 for name, value in words.items()),
      'complete current Worker constant mapping required')
    nodes = ast.parse(source).body
    require(len(nodes) == 1 and isinstance(nodes[0], ast.FunctionDef)
      and nodes[0].name == 'worker_constants', 'current Worker constants function differs')
    writes = {}
    for statement in nodes[0].body[:-1]:
        require(isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call),
          'Worker constants contain an unmodelled statement')
        call = statement.value
        require(isinstance(call.func, ast.Name) and call.func.id == 'put' and not call.keywords
          and len(call.args) == 3 and isinstance(call.args[0], ast.Name) and call.args[0].id == 'w'
          and all(isinstance(node, ast.Constant) and type(node.value) is int for node in call.args[1:]),
          'Worker constant write is not an exact scalar row')
        at, value = (node.value for node in call.args[1:])
        require(0 <= at < (1 << 64) - 7 and 0 <= value < 1 << 64 and at not in writes,
          'Worker constant writes overlap or exceed their scalar domain')
        writes[at] = value
    offsets = sorted(writes)
    require(all(a + 8 <= b for a, b in zip(offsets, offsets[1:])),
      'Worker constant scalar byte ranges overlap')
    final = nodes[0].body[-1]
    require(isinstance(final, ast.Return) and isinstance(final.value, ast.Constant)
      and type(final.value.value) is int and final.value.value == 0, 'Worker constants return differs')
    for i, path in enumerate(stage_paths):
        name = 'STAGE_' + str(i); raw = path.encode('ascii')
        position = words.get('W_C_' + name); size = words.get('W_L_' + name)
        require(type(position) is int and size == len(raw)
          and writes.get(1812000 + i * 16) == position
          and writes.get(1812008 + i * 16) == size,
          'Worker stage table does not bind its exact ordered source path')
        for at in range(0, len(raw) + 1, 8):
            part = (raw + b'\0')[at:at + 8].ljust(8, b'\0')
            require(writes.get(position + at) == int.from_bytes(part, 'little'),
              'Worker stage source bytes differ from its constant table')
    return {'source_bytes':len(source.encode()), 'source_sha256':digest(source.encode()),
      'stage_table_offset':1812000, 'stage_count':len(stage_paths)}


def native_worker_capture_requirements(owner, worker, author_source, protocol):
    """Bind the full Worker composition before deriving its capture paths.

    The release and Worker stage sequences keep their separate original bounds.
    The generated constant table is checked against every declared Worker path.
    This model only admits inputs; it does not execute or qualify either owner.
    """
    require(worker.base is owner and type(worker.TEXT) is dict, 'Worker must compose the same configured release owner')
    author = _worker_author_model(author_source)
    stages = _worker_stage_paths(worker, protocol)
    constants = _worker_constant_relation(worker, protocol, stages)
    policy, dag = worker.raw_policies(protocol.number)
    functions = _capture_functions(('WORKER_POLICY', policy), ('WORKER_DAG_POLICY', dag))
    _validate_raw_capture_model(functions, worker=True)
    for name, expected in _WORKER_CAPTURE_FUNCTION_AST_SHA256.items():
        require(name in functions and digest(wire(_capture_ast(functions[name][1]))) == expected,
          'complete Worker capture implementation changed: ' + name)
    base_functions = _capture_functions(('POLICY', owner.POLICY), ('DAG_POLICY', owner.DAG_POLICY))
    for name in set(_CAPTURE_FUNCTION_AST_SHA256) - {'business', 'dag'}:
        require(name in functions and name in base_functions
          and same(_capture_ast(functions[name][1]), _capture_ast(base_functions[name][1])),
          'Worker changed a common release capture helper: ' + name)
    fixed = set()
    def constant(path, length):
        require(isinstance(path, ast.Name), 'Worker capture path is indirect')
        if path.id.startswith('W_C_'):
            key = path.id[4:]; lengths = 'W_L_'; table = worker.TEXT
        else:
            require(path.id.startswith('C_'), 'unknown Worker capture constant namespace')
            key = path.id[2:]; lengths = 'L_'; table = owner.TEXT
        require(isinstance(length, ast.Name) and length.id == lengths + key,
          'Worker capture path and declared byte extent differ')
        raw = table.get(key)
        require(type(raw) is bytes and raw and b'\0' not in raw, 'complete Worker capture text required')
        return relative(raw.decode('ascii'))
    for name in functions.keys() - base_functions.keys():
        for call in ast.walk(functions[name][1]):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
                continue
            kind = call.func.id
            if kind not in {'capture_row', 'capture_relative', 'capture_one', 'capture_kit'}:
                continue
            require(not call.keywords and len(call.args) == 7 and kind != 'capture_row',
              'unresolved Worker native capture row')
            indices = ((2, 3), (4, 5)) if kind == 'capture_kit' else ((2, 3),) if kind == 'capture_one' else ((3, 4),)
            for path_at, length_at in indices:
                path = constant(call.args[path_at], call.args[length_at])
                fixed.add(relative(path if kind == 'capture_one' else BOOT + path))
            if kind == 'capture_kit':
                raw = owner.TEXT.get('SELFHOST')
                require(type(raw) is bytes and raw and b'\0' not in raw, 'complete Worker selfhost capture required')
                fixed.add(relative(BOOT + raw.decode('ascii')))
    return {'fixed_paths':sorted(fixed), 'stage_paths':list(stages), 'stage_captures':[], 'stage_graph':[],
      'protocol':{'number':protocol.number,'options_magic':protocol.options_magic.decode('ascii'),
        'install_stem':protocol.install_stem},
      'author_functions':author, 'constant_relation':constants,
      'composed_policy_sha256':digest(policy.encode()), 'composed_dag_sha256':digest(dag.encode()),
      'execution_authorized':False}


def worker_stage_capture_requirements(requirements, stages, decoder):
    """Read every actual Worker DAG through its original extension decoder."""
    paths = requirements['stage_paths']
    require(type(stages) is dict and set(stages) == set(paths)
      and all(type(raw) is bytes for raw in stages.values()), 'complete actual Worker stage bytes required')
    captured = set(); graph = []
    for path in paths:
        raw = stages[path]; decoded = decoder(raw)
        require(type(decoded) is dict and all(key in decoded for key in ('nodes','captures','imports','outputs','remaining_handles'))
          and not decoded['remaining_handles'], 'complete closed Worker DAG decoder relation required')
        rows = []
        for alias, name in decoded['captures']:
            relative(alias); relative(name); captured.add(name)
            rows.append({'alias':alias,'source':name})
        graph.append({'stage':path,'bytes':len(raw),'sha256':digest(raw), 'nodes':len(decoded['nodes']),
          'captures':rows,'imports':list(decoded['imports']),'outputs':list(decoded['outputs'])})
    return {**requirements, 'stage_captures':sorted(captured), 'stage_graph':graph}


def complete_native_capture_requirements(release, worker):
    require(release['execution_authorized'] is False and worker['execution_authorized'] is False,
      'source capture admission does not authorize execution')
    domains = {name:set(paths) for name, paths in release['domains'].items()}
    extra = {'worker_fixed':set(worker['fixed_paths']), 'worker_stages':set(worker['stage_paths']),
      'worker_stage_captures':set(worker['stage_captures'])}
    require(not set(extra).intersection(domains), 'Worker capture domains collide')
    domains.update(extra)
    required = set().union(*domains.values())
    require(1 <= len(required) <= 4096, 'original complete source inventory count bound')
    nonproduct = set(release['nonproduct_paths']).union(*extra.values())
    return {'required_paths':sorted(required),'nonproduct_paths':sorted(nonproduct),
      'domains':{name:sorted(paths) for name, paths in domains.items()},
      'indexed_capture_sites':release['indexed_capture_sites'],'worker':worker,'execution_authorized':False}


def require_native_capture_materials(requirements, materials):
    missing = sorted(set(requirements['required_paths']) - set(materials))
    require(not missing, {'missing_native_owner_capture_sources': missing})
    wrong = sorted(name for name in requirements['nonproduct_paths']
      if materials[name]['authority_domain'] not in ('core-source', 'generated-native-recipe'))
    require(not wrong, {'native_owner_capture_wrong_authority': wrong})


def admit_native_capture_closure(core, capture, plan_reference, plan, member_paths, graph, materials):
    owner = actual_module(core, capture, 'tools.generate_hia_release_owner')
    declarations = actual_module(core, capture, 'tools.hia_worker_installation_declarations')
    agent = actual_module(core, capture, 'tools.build_hia_agent_batch_commit')
    require(owner.ROLES is declarations.DIRECT_CALL_ROLES and owner.VARIANTS is agent.VARIANTS
      and owner.REFERENCE_CLI_ADAPTER == declarations.REFERENCE_CLI_ADAPTER,
      'owner adapter tables do not use the actual current declarations')
    planner = actual_module(core, capture, 'tools.hia_release_source_plan')
    actual_module(core, capture, 'tools.hia_release_current_cold')
    original = capture.pinned(plan_reference)
    with planner.configured_owner(owner, core.root, Path(plan_reference['path']), current_core_inventory=True) as selected:
        require(same(selected.document(), plan), 'configured owner read another source plan')
        requirements = native_capture_requirements(owner, plan, member_paths, graph)
        worker = actual_module(core, capture, 'tools.generate_hia_worker_install_owner')
        installation = actual_module(core, capture, 'tools.generate_hia_worker_install_recipes')
        admission = actual_module(core, capture, 'tools.hia_worker_install_recipe_admission')
        require(worker.base is owner and installation.STAGES == worker.STAGES
          and installation.decode_installation_recipe is admission.decode_installation_recipe,
          'actual Worker author and decoder declarations differ')
        source = capture.read(core.root/'tools/generate_hia_worker_install_owner.py', limit=64<<20)
        worker_requirements = native_worker_capture_requirements(owner, worker, source, declarations.protocol('03'))
        require(not set(worker_requirements['stage_paths']).intersection(plan['stage_paths']),
          'Worker installation and release stages overlap')
        requirements = complete_native_capture_requirements(requirements, worker_requirements)
        require_native_capture_materials(requirements, materials)
        stages = {name:capture.pinned({k:materials[name][k] for k in ('path','bytes','sha256')})
          for name in worker_requirements['stage_paths']}
        worker_requirements = worker_stage_capture_requirements(worker_requirements, stages,
          admission.decode_installation_recipe)
        requirements = complete_native_capture_requirements(
          native_capture_requirements(owner, plan, member_paths, graph), worker_requirements)
        require_native_capture_materials(requirements, materials)
    require(capture.pinned(plan_reference) == original, 'source plan changed across capture admission')
    return requirements


def add_material(materials,name,reference,domain,core,capture,*,expected_physical=None):
    relative(name);checked_pin(reference)
    require(name not in materials,'source-view logical input repeated')
    require(domain in ('core-source','generated-native-recipe','prepared-product'),'closed source authority required')
    if domain=='core-source':require(name in core.rows and reference['path']==str(core.root/name),'Core input remapped')
    else:require(name not in core.rows,'non-Core input shadows an actual Core source')
    if domain=='prepared-product':require(name.startswith(PREPARED+'/'),'prepared product domain differs')
    else:require(not(name==PREPARED or name.startswith(PREPARED+'/')),'nonproduct input enters prepared namespace')
    capture.pinned(reference);record=capture.records[reference['path']]
    if expected_physical is not None:require(same(record['physical'],expected_physical),'original producer physical identity differs')
    materials[name]={**reference,'physical':record['physical'],'authority_domain':domain}

@dataclass
class CollectedInputs:
    spec:dict
    core:CoreCapture
    capture:Capture
    authors:list
    prepared:list
    materials:dict
    plan:dict
    relation:dict
    def recheck(self):
        independent_calls([(author.recheck,(),{}) for author in self.authors])
        for selected in self.prepared:selected.recheck()
        self.core.recheck();self.capture.close()

def collect_inputs(spec):
    fields={'schema','context','compiler','cold_report','source_plan','core_view_paths','recipe_producers','prepared_inputs'}
    require(type(spec) is dict and set(spec)==fields and spec['schema']==INPUT_SCHEMA,'closed source-view request required')
    core=capture_core(spec['context']);cap=Capture();paths=support_paths(cap.read(core.root/CONTRACT,limit=64<<20))
    mandatory={READER,'tools/hia_selfhost_process_owner.py','tools/hia_release_source_plan.py',
      'tools/hia_release_prelude_recipe.py','tools/hia_current_worker_prepared_inputs.py',
      'tools/hia_current_worker_remaining_inputs.py','tools/generate_hia_current_release_inventory.py',
      'tools/generate_hia_current_release_member_sources.py','tools/generate_hia_current_selected_release_members.py',PROJECTOR}
    require(mandatory<=set(paths),'complete source-view construction inputs must be in current cold domain')
    contract=actual_module(core,cap,'tools.hia_selfhost_contract')
    support=document(cap.read(core.root/CONTRACT,limit=64<<20))
    require(same(support,contract.support_contract(core.root)),'actual final support contract differs')
    require(tuple(sorted(set(contract._source_paths(core.root))|{CONTRACT}))==paths,'actual final Core path domain differs')
    projector=actual_module(core,cap,'tools.generate_hia_current_release_inventory')
    generated=projector.generate(paths);generated=generated.encode() if type(generated) is str else generated
    require(type(generated) is bytes and cap.read(core.root/PROJECTOR,limit=64<<20)==generated,
      'complete final source projector differs from its official author')
    products=actual_module(core,cap,'tools.hia_current_worker_products')
    manifest=actual_module(core,cap,'tools.hia_current_worker_manifest')
    manifest_root,manifest_rows,_=manifest.core_inputs(cap,spec['context'])
    require(manifest_root==core.root and same(manifest_rows,core.rows),'complete producer Core context differs')
    compiler=cap.pinned(spec['compiler']);cold=cap.pinned(spec['cold_report'])
    require(products.compiler_api.ROOT==core.root,'cold producer loaded from another Core')
    products.admit_cold_build(compiler,cold)
    selected=spec['core_view_paths']
    require(type(selected) is list and selected==sorted(set(selected)) and set(paths)<=set(selected)<=set(core.rows),
      'complete cold Core domain and explicit additional sources required')
    materials={}
    for name in selected:
        row=core.rows[name];ref={'path':str(core.root/name),'bytes':row['bytes'],'sha256':row['sha256']}
        add_material(materials,name,ref,'core-source',core,cap)
    raw_plan=cap.pinned(spec['source_plan']);plan=decode_plan(raw_plan,core=core,capture=cap)
    require(type(spec['recipe_producers']) is list and 1<=len(spec['recipe_producers'])<=64,
      'complete bounded original recipe producer list required')
    authors=[];seen_reports=set()
    for ref in spec['recipe_producers']:
        require(ref['path'] not in seen_reports,'recipe producer report duplicated');seen_reports.add(ref['path'])
        author=admit_recipe_author(ref,spec['context'],core=core);authors.append(author)
        for name,output in author.report['outputs'].items():
            add_material(materials,name,output,'generated-native-recipe',core,cap,
              expected_physical=author.report['output_physical'][name]['physical'])
    chain=owner_table_chain(authors,spec['source_plan'],plan)
    prepared,pair_records=prepared_admissions(spec['prepared_inputs'],spec['context'],spec['compiler'],
      spec['cold_report'],plan,core,cap)
    for selected in prepared:
        report=selected.report
        for name,reference in report['stages'].items():
            add_material(materials,name,reference,'generated-native-recipe',core,cap)
        view=report['source_view_inputs'];require(type(view) is dict and view,'complete prepared input map required')
        for name,row in view.items():
            require(type(row) is dict and set(row)=={'path','bytes','sha256','physical','authority_domain'}
              and row['authority_domain']=='prepared-product','prepared original source-view row differs')
            add_material(materials,name,{k:row[k] for k in ('path','bytes','sha256')},'prepared-product',core,cap,
              expected_physical=row['physical'])
    member=actual_module(core,cap,'tools.generate_hia_current_release_member_sources')
    historical=cap.read(core.root/member.HISTORICAL_TABLE,limit=64<<20)
    current=cap.read(core.root/member.CURRENT_TABLE,limit=64<<20)
    expected_rows=member.selected_rows(historical,current)
    require(plan['member_recipe'] in materials,'actual selected member output is absent')
    table=cap.pinned({k:materials[plan['member_recipe']][k] for k in ('path','bytes','sha256')})
    require(table==member.encode_table(expected_rows),'full selected member table or preserved 199 rows differ')
    for name in member.source_paths(expected_rows):
        require(name in materials and materials[name]['authority_domain']!='prepared-product',
          'member packer or alias source absent from Core/author authority: '+name)
    native=document(cap.pinned(spec['context']['native_sources']))
    require(type(native) is dict and set(native)=={'schema','source_inputs'} and native['schema']==NATIVE_SCHEMA,
      'original native authority map required')
    for name,ref in native['source_inputs'].items():
        require(name in materials and materials[name]['authority_domain']!='prepared-product'
          and same(ref,{k:materials[name][k] for k in ('path','bytes','sha256')}),'native authority source differs')
    prelude=actual_module(core,cap,'tools.hia_release_prelude_recipe')
    stages={name:cap.pinned({k:materials[name][k] for k in ('path','bytes','sha256')}) for name in plan['stage_paths']}
    graph=stage_graph(plan,stages,tuple(row[0] for row in expected_rows),materials,prelude.decode_prelude,
      owner_inputs=owner_imports(spec['compiler'],spec['cold_report'],cap))
    capture_closure=admit_native_capture_closure(core,cap,spec['source_plan'],plan,
      member.source_paths(expected_rows),graph,materials)
    inventory(materials)
    relation={'native_capture_closure':capture_closure,'owner_member_chain':chain,'prepared_stage_pairs':pair_records,'producer_graph':graph,
      'cold_core_paths':list(paths),'source_plan':plan,'support':pin(cap.read(core.root/CONTRACT,limit=64<<20),core.root/CONTRACT)}
    result=CollectedInputs(spec,core,cap,authors,prepared,materials,plan,relation);result.recheck();return result

def prepare(spec,output):
    selected=collect_inputs(spec);output=canonical(output,fresh=True)
    require(not output.is_relative_to(selected.core.root) and not selected.core.root.is_relative_to(output),
      'source view output overlaps Core')
    for row in selected.materials.values():
        path=Path(row['path']);require(not path.is_relative_to(output) and not output.is_relative_to(path),
          'source view output overlaps an original input')
    output.mkdir(mode=0o700);view=output/'source';view.mkdir(mode=0o700);copies={};failure=None
    try:
        for name,row in sorted(selected.materials.items()):
            ref={k:row[k] for k in ('path','bytes','sha256')};raw=selected.capture.pinned(ref)
            target=view/name;target.parent.mkdir(parents=True,exist_ok=True);created=new_file(target,raw)
            require(selected.capture.pinned(created)==raw,'complete source copy differs')
            copies[name]={**created,'physical':selected.capture.records[str(target)]['physical'],
              'authority_domain':row['authority_domain'],'original':row}
        encoded=inventory(selected.materials);inventory_ref=new_file(output/'source-inventory.bin',encoded)
        selected.capture.pinned(inventory_ref)
        selected.recheck();observed=directory_map(view,selected.capture)
        require(set(observed['files'])==set(copies),'complete source view membership differs')
        selected.capture.close()
    except BaseException as error:
        failure=error
        diagnostic={'schema':SCHEMA,'status':'SOURCE_VIEW_FAILED','input':spec,'failure':repr(error),**SCOPE}
        reference=new_file(output/'SOURCE_VIEW_FAILURE.json',wire(diagnostic))
        raise ValueError({'source_view_failed':reference}) from error
    report={'schema':SCHEMA,'status':'SOURCE_VIEW_PREPARED','input':spec,'source_view':str(view),
      'core_source_before':selected.core.snapshot,'core_source_after':selected.core.snapshot,
      'git_before':selected.core.git,'git_after':selected.core.git,'original_materials':selected.materials,
      'source_view_files':copies,'source_view_snapshot':observed,'source_inventory':inventory_ref,
      'relations':selected.relation,'closure_errors':[],
      'disabled_invocation':{'ready':False,'owner_input_magic':'HIAWIN01','worker_options_magic':'HIAWOP03',
        'worker_config_magic':'HIAWCF01','owner_block_bytes':1536,'source_capture_root':str(view),
        'source_inventory':inventory_ref,'source_plan':spec['source_plan'],'whole_seconds':3600,'cleanup_seconds':3,
        'owner_elf':None,'controller_package':None,'configuration':None,'argument_vector':None},**SCOPE}
    reference=new_file(output/'SOURCE_VIEW.json',wire(report));return report,reference

@dataclass
class AdmittedSourceView:
    reference:dict
    report:dict
    inputs:CollectedInputs
    capture:Capture
    def recheck(self):
        self.inputs.recheck();self.capture.close()
        require(directory_map(Path(self.report['source_view']),self.capture)==self.report['source_view_snapshot'],
          'full source-view copy identity changed')

def admit_source_view(reference,context):
    cap=Capture();report=document(cap.pinned(reference))
    require(type(report) is dict and report.get('schema')==SCHEMA and report.get('status')=='SOURCE_VIEW_PREPARED'
      and report.get('closure_errors')==[] and all(report.get(k) is v for k,v in SCOPE.items()),
      'closed source-view observation required')
    require(same(report['input']['context'],context),'source view belongs to another Core context')
    selected=collect_inputs(report['input']);root=canonical(Path(reference['path']).parent)
    require(Path(reference['path']).name=='SOURCE_VIEW.json' and report['source_view']==str(root/'source'),
      'fixed original source-view path required')
    require(same(report['original_materials'],selected.materials) and same(report['relations'],selected.relation)
      and same(report['core_source_before'],selected.core.snapshot) and same(report['core_source_after'],selected.core.snapshot)
      and same(report['git_before'],selected.core.git) and same(report['git_after'],selected.core.git),
      'original complete authority relation changed')
    require(set(report['source_view_files'])==set(selected.materials),'complete source-view file set differs')
    for name,row in report['source_view_files'].items():
        require(set(row)=={'path','bytes','sha256','physical','authority_domain','original'}
          and row['path']==str(root/'source'/name) and same(row['original'],selected.materials[name])
          and row['authority_domain']==selected.materials[name]['authority_domain'],'source-view copy relation differs')
        raw=cap.pinned({k:row[k] for k in ('path','bytes','sha256')})
        original=selected.materials[name];require(raw==selected.capture.pinned({k:original[k] for k in ('path','bytes','sha256')}),
          'source view is not a complete byte-for-byte copy')
        require(same(cap.records[row['path']]['physical'],row['physical'])
          and stat.S_IMODE(row['physical']['st_mode'])==0o400,'source-view copy physical identity or mode differs')
    require(report['source_inventory']['path']==str(root/'source-inventory.bin')
      and cap.pinned(report['source_inventory'])==inventory(selected.materials),'complete original inventory differs')
    require(report['disabled_invocation']['ready'] is False,'prepared source view cannot grant execution readiness')
    result=AdmittedSourceView(reference,report,selected,cap);result.recheck();return result

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--action',choices=('author','prepare','admit'),required=True)
    parser.add_argument('--input',type=Path,required=True);parser.add_argument('--output',type=Path)
    args=parser.parse_args(argv);cap=Capture();spec=document(cap.read(args.input,limit=64<<20))
    if args.action=='admit':
        require(type(spec) is dict and set(spec)=={'context','source_view'} and args.output is None,
          'read-only source-view admission input required')
        ref=admit_source_view(spec['source_view'],spec['context']).reference
    else:
        require(args.output is not None,'explicit fresh output required')
        _,ref=(run_recipe_author if args.action=='author' else prepare)(spec,args.output)
    cap.close();print(json.dumps({'report':ref,**SCOPE},sort_keys=True))

if __name__=='__main__':main()
