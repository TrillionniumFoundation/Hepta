"""Export only actual D93/F299 Git objects beyond the exact D5 boundary.

Normal Git transport supplies the three real commits. The new non-thin pack
is indexed and every object reread in an otherwise empty private repository.
No native code, source preparation or product ref is executed or modified.
"""
import base64,gzip,hashlib,io,json,os,re,signal,stat,struct,subprocess,sys,time
import urllib.request,urllib.error,zipfile
from pathlib import Path
if len(sys.argv)!=5 or not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
    raise ValueError("fixed isolated exporter arguments")
SOURCE=Path(sys.argv[1]).absolute()
OUT=Path(sys.argv[2]).absolute()
INPUTS=Path(sys.argv[3]).absolute()
start=time.monotonic();deadline=start+300;DEADLINE=deadline
GIT="/usr/bin/git"
REPO="TrillionniumFoundation/Hepta"
HEAD="93dc38752bc4300664d57aee58086a7c6d92fda8"
TREE="7b48fe7bda828f7fc28f110ce84f04d6b3afcef3"
PARENT="299fd1af52044dbd68e9710a7235744d09a159fd"
PARENT_TREE="37823d85a410062d908d28e2c9e92928deebde8a"
BASE_HEAD="5cd0aac79eb88481930ff777cbcce5a566b5ab9a"
BASE_TREE="e84738dbdf89d0f205b4f7d3e65c9572aebfd9ad"
BASE_PARENT="0a967306381807f0f8fe6c5b40f4a1d4dc9cdbf1"
CUSTODY_BRANCH="codex/evidence-D93-source-delta-custody-20261203-a0c846c577cc-v1"
MANIFEST_PIN=(987884,"93e5b193d9842fcfa4f73305a798905f20e5a24bcfb765e4b7bb728089cbe287")
TUPLE_PIN=(6549,"c9865bb58b9a10277d8a9573841d08369d4d3ce83cb098c0a73ae14a25b7f249")
os.umask(0o077)
commands=[]
created=False
ENV={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","GIT_TERMINAL_PROMPT":"0",
     "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_LAZY_FETCH":"1",
     "GIT_OPTIONAL_LOCKS":"0"}
report={"schema":"hepta.exact-D93-Git-delta-export.v1","passed":False,"commands":commands,
        "work_seconds":300,"cleanup_seconds":3,"native_executed":False,
        "source_preparation_executed":False,"old_ROG_source_recovery_restarted":False,
        "old_150_second_fetch_timeout_reclassified":False,
        "whole_cold_or_install_qualified":False,"source_checkout_modified":False}

def check(end=None):
    if time.monotonic() >= (deadline if end is None else end):
        raise TimeoutError('source authoring observation deadline exceeded')

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def object_id(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def dir_stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid)

def relative(value):
    if type(value) is not str or not value or value.startswith('/'):
        raise ValueError('relative source path required')
    parts = value.split('/')
    if any(p in ('', '.', '..', '.git') for p in parts) or '\0' in value or '\\' in value:
        raise ValueError('invalid source path')
    value.encode('ascii')
    return value

def read(path, maximum, expected=None, mode=None, timed=True):
    if timed:
        check()
    path = Path(path)
    if not path.is_absolute() or any(x in ('.', '..') for x in path.parts):
        raise ValueError('absolute ordinary path required')
    fds, parents = [], []
    try:
        fds.append(os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC))
        for name in path.parts[1:-1]:
            parent = fds[-1]
            fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
            parents.append((parent, name, fd, dir_stamp(os.fstat(fd))))
            fds.append(fd)
        parent, name = fds[-1], path.name
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=parent)
        fds.append(fd)
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid()
                or before.st_nlink != 1 or before.st_size > maximum
                or (mode is not None and stat.S_IMODE(before.st_mode) != mode)):
            raise ValueError('owned bounded regular single-link input required: ' + str(path))
        if stamp(os.stat(name, dir_fd=parent, follow_symlinks=False)) != stamp(before):
            raise ValueError('initial named file differs')
        parts, size = [], 0
        while True:
            if timed:
                check()
            chunk = os.read(fd, min(1 << 20, maximum + 1 - size))
            if not chunk:
                break
            size += len(chunk)
            if size > maximum:
                raise ValueError('file byte bound exceeded')
            parts.append(chunk)
        raw = b''.join(parts)
        if (size != before.st_size or stamp(os.fstat(fd)) != stamp(before)
                or stamp(os.stat(name, dir_fd=parent, follow_symlinks=False)) != stamp(before)):
            raise ValueError('input file changed during read')
        for parent, name, fd, original in reversed(parents):
            if (dir_stamp(os.fstat(fd)) != original
                    or dir_stamp(os.stat(name, dir_fd=parent, follow_symlinks=False)) != original):
                raise ValueError('held parent directory replaced')
        pin = {'bytes': size, 'sha256': sha(raw), 'mode': stat.S_IMODE(before.st_mode)}
        if expected is not None and (size, pin['sha256']) != expected:
            raise ValueError('complete input pin differs: ' + str(path))
        if timed:
            check()
        return raw, pin, stamp(before)
    finally:
        for fd in reversed(fds):
            os.close(fd)

def publish(path, raw, mode=0o600, replace=False, timed=True):
    if timed:
        check()
    path = Path(path)
    if not path.is_relative_to(OUT) or path == OUT:
        raise ValueError('publication outside owned output')
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    temporary = '.' + path.name + '.new-' + str(os.getpid())
    fd = None
    try:
        if not replace:
            try:
                os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise FileExistsError(path)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                     0o600, dir_fd=parent)
        at = 0
        while at < len(raw):
            if timed:
                check()
            count = os.write(fd, raw[at:])
            if count <= 0:
                raise OSError('short private write')
            at += count
        os.fchmod(fd, mode)
        os.fsync(fd)
        os.close(fd)
        fd = None
        os.replace(temporary, path.name, src_dir_fd=parent, dst_dir_fd=parent)
        os.fsync(parent)
    finally:
        if fd is not None:
            os.close(fd)
        os.close(parent)
    actual, pin, _ = read(path, len(raw), mode=mode, timed=timed)
    if actual != raw:
        raise ValueError('private whole-byte readback differs')
    return pin

def encoded(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',',':'), allow_nan=False)+'\n').encode('ascii')

def tree_files(manifest, head, tree, count, entries, total):
    if (set(manifest) != {'schema','head','tree','tree_entries','blob_entries','rows','dirs'}
            or manifest['schema'] != 'hepta.private-source-base-tree.v1'
            or manifest['head'] != head or manifest['tree'] != tree
            or manifest['blob_entries'] != count or manifest['tree_entries'] != entries
            or len(manifest['rows']) != count or len(manifest['dirs']) != 294):
        raise ValueError('full manifest identity differs')
    files, directories = {}, {'':tree}
    for path, mode, blob, size in manifest['rows']:
        relative(path)
        if (path in files or mode not in ('100644','100755') or type(size) is not int
                or not 0 <= size <= 16<<20 or type(blob) is not str
                or not re.fullmatch('[0-9a-f]{40}', blob)):
            raise ValueError('manifest blob domain differs')
        files[path] = (mode,blob,size)
    for path, oid in manifest['dirs']:
        relative(path)
        if path in directories or type(oid) is not str or not re.fullmatch('[0-9a-f]{40}',oid):
            raise ValueError('manifest directory domain differs')
        directories[path] = oid
    if sum(row[2] for row in files.values()) != total:
        raise ValueError('manifest complete byte count differs')
    contents = {path:[] for path in directories}
    for path,(mode,blob,size) in files.items():
        parent,_,leaf=path.rpartition('/')
        if parent not in contents or path in directories:
            raise ValueError('blob parent closure differs')
        contents[parent].append((leaf,mode,blob,False))
    for path,oid in directories.items():
        if not path:
            continue
        parent,_,leaf=path.rpartition('/')
        if parent not in contents:
            raise ValueError('directory parent closure differs')
        contents[parent].append((leaf,'40000',oid,True))
    for path,children in contents.items():
        children.sort(key=lambda row:(row[0]+('/' if row[3] else '')).encode('ascii'))
        raw=b''.join(mode.encode()+b' '+leaf.encode()+b'\0'+bytes.fromhex(oid)
                     for leaf,mode,oid,_ in children)
        if object_id('tree',raw) != directories[path]:
            raise ValueError('actual reconstructed tree differs: '+path)
    check()
    return files

def physical_names(root):
    result=set()
    for directory,dirs,files in os.walk(root,followlinks=False):
        check()
        for name in dirs:
            path=Path(directory)/name
            if not stat.S_ISDIR(path.lstat().st_mode) or path.is_symlink():
                raise ValueError('private source directory is not ordinary')
        for name in files:
            relative_path=(Path(directory)/name).relative_to(root).as_posix()
            relative(relative_path)
            if relative_path in result:
                raise ValueError('duplicate physical source')
            result.add(relative_path)
    return result

def verify_source(root, files, identities=None, exact_names=True):
    if exact_names and physical_names(root) != set(files):
        raise ValueError('private physical source set differs')
    observed={}
    for name,(gitmode,blob,size) in sorted(files.items()):
        raw,pin,identity=read(root/name,16<<20,mode=int(gitmode[-3:],8))
        if len(raw)!=size or object_id('blob',raw)!=blob:
            raise ValueError('complete source Git bytes differ: '+name)
        value={**pin,'git_blob':blob,'identity':identity}
        if identities is not None and value != identities[name]:
            raise ValueError('complete source changed: '+name)
        observed[name]=value
    check()
    return observed

def group_absent(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    return False

def cleanup_owned(process, row, state):
    if process is None or state.get("complete"):
        return
    if state.get("deadline") is None:
        state["deadline"] = time.monotonic() + 3
    if process.poll() is None and not state.get("kill_sent"):
        try:
            if os.getpgid(process.pid) != process.pid:
                raise ValueError("owned Git leader group changed before cleanup")
            os.killpg(process.pid, signal.SIGKILL)
            state["kill_sent"] = True
        except ProcessLookupError:
            pass
    try:
        process.wait(timeout=max(0, state["deadline"] - time.monotonic()))
    except subprocess.TimeoutExpired:
        pass
    while not group_absent(process.pid) and time.monotonic() < state["deadline"]:
        time.sleep(min(0.02, max(0, state["deadline"] - time.monotonic())))
    row["exit_code"] = process.returncode
    row["leader_reaped"] = process.returncode is not None
    row["owned_group_absent"] = group_absent(process.pid)
    row["cleanup_deadline"] = state["deadline"]
    row["cleanup_seconds"] = time.monotonic() - (state["deadline"] - 3)
    row["killed"] = bool(state.get("kill_sent"))
    state["complete"] = row["leader_reaped"] and row["owned_group_absent"]
    row["cleanup_complete"] = state["complete"] and time.monotonic() <= state["deadline"]

def run(argv, *, cwd=SOURCE, seconds=60, stdin=None, process_umask=-1):
    check()
    sequence = len(commands)
    stem = OUT / ("command-%02d" % sequence)
    row = {"argv": argv, "cwd": str(cwd), "seconds": seconds, "status": "HOLD",
           "exit_code": None, "automatic_retry": False, "killed": False}
    commands.append(row)
    input_path = None
    if stdin is not None:
        input_path = stem.with_suffix(".stdin")
        row["stdin"] = publish(input_path, stdin)
    began = time.monotonic()
    end = min(deadline, began + seconds)
    process, state = None, {"deadline": None, "complete": False}
    try:
        with (input_path.open("rb") if input_path is not None else open(os.devnull, "rb")) as source, \
                stem.with_suffix(".stdout").open("xb") as stdout, \
                stem.with_suffix(".stderr").open("xb") as stderr:
            process = subprocess.Popen(argv, cwd=cwd, stdin=source, stdout=stdout, stderr=stderr,
                env=ENV, start_new_session=True, close_fds=True, umask=process_umask)
            row["pid"] = process.pid
            try:
                process.wait(timeout=max(0, end - time.monotonic()))
                check(end)
            finally:
                cleanup_owned(process, row, state)
                stdout.flush()
                stderr.flush()
                os.fsync(stdout.fileno())
                os.fsync(stderr.fileno())
        out, row["stdout"], _ = read(stem.with_suffix(".stdout"), 8 << 20)
        err, row["stderr"], _ = read(stem.with_suffix(".stderr"), 8 << 20)
        if process.returncode != 0 or not row["cleanup_complete"] or row["killed"]:
            raise ValueError("owned Git command failed; full original streams retained")
        check(end)
        row["status"] = "PASS"
        return out
    except BaseException as error:
        row["error"] = {"type": type(error).__name__, "reason": str(error)}
        raise
    finally:
        cleanup_owned(process, row, state)
        row["elapsed_seconds"] = time.monotonic() - began
        for stream in ("stdout", "stderr"):
            path = stem.with_suffix("." + stream)
            if path.exists() and stream not in row:
                try:
                    _, row[stream], _ = read(path, 8 << 20, timed=False)
                except BaseException as error:
                    row[stream + "_custody_error"] = {"type": type(error).__name__}
        publish(stem.with_suffix(".json"), encoded(row), timed=False)

def parse_ls_tree(raw, files):
    rows = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        declaration, tab, path = item.partition(b"\t")
        if tab != b"\t":
            raise ValueError("Git tree framing differs")
        mode, kind, oid = declaration.decode("ascii").split(" ")
        path = path.decode("ascii")
        relative(path)
        if kind != "blob" or path in rows:
            raise ValueError("Git tree member type or uniqueness differs")
        rows[path] = (mode, oid)
    if rows != {name: (mode, oid) for name, (mode, oid, size) in files.items()}:
        raise ValueError("actual fetched Git tree differs from complete fixed manifest")
    return {"paths": len(rows), "bytes": len(raw), "sha256": sha(raw)}

def parse_index(raw, files):
    rows = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        declaration, tab, path = item.partition(b"\t")
        if tab != b"\t":
            raise ValueError("actual index framing differs")
        mode, oid, stage = declaration.decode("ascii").split(" ")
        path = path.decode("ascii")
        relative(path)
        if stage != "0" or path in rows:
            raise ValueError("actual index has a conflict or duplicate")
        rows[path] = (mode, oid)
    if rows != {name: (mode, oid) for name, (mode, oid, size) in files.items()}:
        raise ValueError("actual index differs from the complete real Git tree")
    return {"paths": len(rows), "bytes": len(raw), "sha256": sha(raw)}

def checkout_names(root=SOURCE):
    names = set()
    for directory, dirs, leafs in os.walk(root, followlinks=False):
        check()
        if Path(directory) == root:
            if ".git" not in dirs or not (root / ".git").is_dir() or (root / ".git").is_symlink():
                raise ValueError("new actual Git metadata directory differs")
            dirs.remove(".git")
        for name in dirs:
            path = Path(directory) / name
            if not stat.S_ISDIR(path.lstat().st_mode) or path.is_symlink():
                raise ValueError("checkout source directory is not ordinary")
        for name in leafs:
            name = (Path(directory) / name).relative_to(root).as_posix()
            relative(name)
            names.add(name)
    return names

def repo_metadata(root):
    root = Path(root)
    metadata = root / ".git"
    st = metadata.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or metadata.is_symlink():
        raise ValueError("actual owned Git directory required")
    if os.path.lexists(metadata / "objects/info/alternates"):
        raise ValueError("recovery cannot depend on an alternate object store")
    values = {}
    for name in ("HEAD", "index", "config", "shallow"):
        raw, pin, identity = read(metadata / name, 16 << 20)
        values[name] = {**pin, "identity": identity}
    return values

def tree_mapping(raw):
    rows = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        declaration, tab, path = item.partition(b"\t")
        if tab != b"\t":
            raise ValueError("tree field framing differs")
        mode, kind, oid = declaration.decode("ascii").split(" ")
        name = path.decode("ascii")
        relative(name)
        if (name in rows or mode not in ("100644", "100755") or kind != "blob"
                or re.fullmatch("[0-9a-f]{40}", oid) is None):
            raise ValueError("tree entry domain differs")
        rows[name] = (mode, oid)
    return rows


def need(value,label):
    if not value:raise ValueError(label)
def pin(raw):return {"bytes":len(raw),"sha256":sha(raw)}
def exact_json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError("duplicate JSON field")
            result[key]=value
        return result
    return json.loads(raw,object_pairs_hook=pairs)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,message,headers,new_url):return None

def request_json(method,path,value=None):
    check()
    if method=="POST":
        if path not in ("git/blobs","git/trees","git/commits","git/refs"):raise ValueError("fixed Git publication endpoints only")
        if path=="git/refs" and value.get("ref")!="refs/heads/"+CUSTODY_BRANCH:raise ValueError("one create-only evidence ref")
    token=os.environ["GITHUB_TOKEN"]
    if not token or "\r" in token or "\n" in token:raise ValueError("one Git credential")
    data=None if value is None else json.dumps(value,separators=(",",":")).encode()
    if data is not None and len(data)>2<<20:raise ValueError("bounded Git request")
    req=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,data=data,method=method,headers={
        "Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28",
        "Content-Type":"application/json","User-Agent":"hepta-fixed-opcode-custody-export"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=min(30,max(.001,DEADLINE-time.monotonic()))) as response:
            if response.status not in ((201,) if method=="POST" else (200,)):raise ValueError("unexpected Git response")
            raw=response.read((4<<20)+1);check()
            if len(raw)>4<<20:raise ValueError("bounded Git metadata")
            return exact_json(raw)
    except urllib.error.HTTPError as error:
        if method=="GET" and path=="git/ref/heads/"+CUSTODY_BRANCH and error.code==404:return None
        raise RuntimeError("fixed Git endpoint HTTP "+str(error.code)) from None

def api(path):return request_json("GET",path)

def publish_blob(raw):
    need(type(raw) is bytes and len(raw)<=700*1024,"bounded ASCII custody blob")
    text=raw.decode("ascii")
    expected=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    value=request_json("POST","git/blobs",{"content":text,"encoding":"utf-8"})
    need(value["sha"]==expected,"actual Git blob identity")
    fetched=api("git/blobs/"+expected)
    need(fetched["sha"]==expected and fetched["size"]==len(raw) and fetched["encoding"]=="base64","actual complete Git blob metadata")
    actual=base64.b64decode(fetched["content"],validate=False)
    need(actual==raw and hashlib.sha1(b"blob "+str(len(actual)).encode()+b"\0"+actual).hexdigest()==expected,"fresh complete Git blob bytes")
    return expected



def tree_set(raw,root_oid):
    oids={root_oid};paths={};types={root_oid:"tree"}
    for part in raw.split(b"\0"):
        if not part:continue
        left,tab,path=part.partition(b"\t");need(tab==b"\t","full tree frame")
        mode,kind,oid=left.decode("ascii").split(" ");name=path.decode("ascii");relative(name)
        need(name not in paths and re.fullmatch("[0-9a-f]{40}",oid),"unique exact tree entry")
        need((kind=="tree" and mode=="040000") or (kind=="blob" and mode in ("100644","100755")),
             "ordinary complete source tree kinds")
        need(oid not in types or types[oid]==kind,"same object kind")
        types[oid]=kind;paths[name]=(mode,kind,oid);oids.add(oid)
    return oids,paths,types

def decode_batch(raw,oids):
    at=0;rows={}
    for oid in sorted(oids):
        end=raw.find(b"\n",at);need(end>=at,"complete object header")
        header=raw[at:end].decode("ascii").split(" ");need(len(header)==3 and header[0]==oid,"object identity header")
        kind=header[1];need(kind in ("blob","tree","commit"),"actual source object kind")
        size=int(header[2]);need(str(size)==header[2] and 0<=size<=8<<20,"canonical bounded object length")
        at=end+1;body=raw[at:at+size];need(len(body)==size and raw[at+size:at+size+1]==b"\n","full object body and delimiter")
        at+=size+1;need(object_id(kind,body)==oid,"complete actual object SHA1/header")
        rows[oid]={"type":kind,**pin(body),"body":body}
    need(at==len(raw),"no trailing missing or extra object")
    return rows

def parser_controls():
    body=b"actual-complete-object\0bytes";oid=object_id("blob",body)
    raw=(oid+" blob "+str(len(body))+"\n").encode()+body+b"\n"
    need(decode_batch(raw,{oid})[oid]["body"]==body,"positive complete batch")
    bad=(raw[:-1],raw+b"x",raw.replace(b"blob ",b"tree ",1),raw.replace(body,body[:-1]+b"x",1))
    for item in bad:
        try:decode_batch(item,{oid})
        except (ValueError,UnicodeError):pass
        else:raise ValueError("malformed batch was accepted")
    return {"positive":1,"negative":4,"passed":True}

def raw_commit(oid,tree,parent,label):
    raw=run([GIT,"--no-replace-objects","cat-file","commit",oid],seconds=30)
    need(object_id("commit",raw)==oid,"real complete commit "+label)
    header=raw.split(b"\n\n",1)[0].splitlines()
    need([v for v in header if v.startswith(b"tree ")]==[("tree "+tree).encode()]
         and [v for v in header if v.startswith(b"parent ")]==[("parent "+parent).encode()],"real sole-parent "+label)
    fresh=api("git/commits/"+oid)
    need(fresh["sha"]==oid and fresh["tree"]["sha"]==tree and [v["sha"] for v in fresh["parents"]]==[parent],
         "independent fresh API commit "+label)
    publish(OUT/(label+"-commit.raw"),raw)
    return raw

def main():
    global created
    OUT.mkdir(mode=0o700,exist_ok=False)
    created=True
    own,own_pin,own_stamp=read(Path(__file__).absolute(),65536)
    need(re.fullmatch("[0-9a-f]{64}",sys.argv[4]) and sha(own)==sys.argv[4],"complete expected exporter")
    manifest_raw,manifest_pin,_=read(INPUTS/"manifest.json",1<<20,expected=MANIFEST_PIN)
    tuple_raw,tuple_pin,_=read(INPUTS/"tuple.json",1<<20,expected=TUPLE_PIN)
    manifest=exact_json(manifest_raw);selected=exact_json(tuple_raw)
    files=tree_files(manifest,HEAD,TREE,8591,8885,562972600)
    need(selected["source"]["commit"]==PARENT and selected["source"]["sole_parent"]==BASE_HEAD
         and selected["distribution"]=={"commit":HEAD,"tree":TREE,"sole_parent":PARENT},
         "published actual F/D tuple")
    need(request_json("GET","git/ref/heads/"+CUSTODY_BRANCH) is None,"new data-only custody ref")
    control_head=os.environ.get("GITHUB_SHA","")
    need(re.fullmatch("[0-9a-f]{40}",control_head),"actual observer commit")
    own_commit=api("git/commits/"+control_head)
    need(own_commit["sha"]==control_head,"actual observer Git commit")
    report.update(reader=own_pin,manifest=manifest_pin,tuple=tuple_pin,observer_commit=control_head,
                  format_controls=parser_controls())
    metadata_before=repo_metadata(SOURCE)
    need(run([GIT,"rev-parse","HEAD"],seconds=30).strip().decode()==HEAD,"normal checkout exact HEAD")
    need(run([GIT,"status","--porcelain=v1","--untracked-files=all"],seconds=30)==b"","normal exact checkout clean")
    need(checkout_names(SOURCE)==set(files),"complete physical source set")
    before=verify_source(SOURCE,files,exact_names=False)
    source_inventory=gzip.compress(encoded(before),mtime=0)
    need(gzip.decompress(source_inventory)==encoded(before),"complete source inventory roundtrip")
    publish(OUT/"source-files.json.gz",source_inventory)
    report["actual_source"]={"head":HEAD,"tree":TREE,"paths":8591,"bytes":562972600,
                            "inventory":pin(source_inventory),"complete_fd_Git_mode":True}
    report["index"]=parse_index(run([GIT,"ls-files","--stage","-z"],seconds=30),files)
    report["tree"]=parse_ls_tree(run([GIT,"--no-replace-objects","ls-tree","-r","-z","--full-tree","HEAD"],seconds=30),files)
    commits={
        HEAD:raw_commit(HEAD,TREE,PARENT,"delivery"),
        PARENT:raw_commit(PARENT,PARENT_TREE,BASE_HEAD,"source"),
        BASE_HEAD:raw_commit(BASE_HEAD,BASE_TREE,BASE_PARENT,"base")}
    sets={};paths={};kinds={}
    for oid,root in ((BASE_HEAD,BASE_TREE),(PARENT,PARENT_TREE),(HEAD,TREE)):
        raw=run([GIT,"--no-replace-objects","ls-tree","-r","-t","-z","--full-tree",oid],seconds=30)
        sets[oid],paths[oid],types=tree_set(raw,root);kinds.update(types)
    base_files={n:(m,k,o) for n,(m,k,o) in paths[BASE_HEAD].items() if k=="blob"}
    current={n:(m,k,o) for n,(m,k,o) in paths[HEAD].items() if k=="blob"}
    middle={n:(m,k,o) for n,(m,k,o) in paths[PARENT].items() if k=="blob"}
    changed=sorted(n for n in current if current[n]!=base_files.get(n));added=sorted(set(current)-set(base_files))
    need(len(changed)==13 and len(added)==1 and not set(base_files)-set(current),"entire actual D5-to-D93 delta")
    final_changed=sorted(n for n in current if middle.get(n)!=current[n])
    need(set(middle)==set(current) and final_changed==selected["D_changed_paths"]==[
        "native/bootstrap/linux-x86_64/manifest.json","native/frontend/linux-x86_64/manifest.json"],
        "complete actual middle source tree and exact two delivery manifests")
    expected=({HEAD,PARENT}|sets[HEAD]|sets[PARENT])-sets[BASE_HEAD]
    need(2<len(expected)<=256 and HEAD in expected and PARENT in expected and BASE_HEAD not in expected,
         "bounded exact D93 and F299 object union beyond complete D5 tree")
    revision_rows=run([GIT,"--no-replace-objects","rev-list","--objects",HEAD,"^"+BASE_HEAD],seconds=30).decode("ascii").splitlines()
    actual=[row.split(" ",1)[0] for row in revision_rows]
    need(len(actual)==len(set(actual)) and set(actual)==expected,"normal Git complete two-commit reachability delta")
    requests=b"".join((oid+"\n").encode() for oid in sorted(expected))
    origin_batch=run([GIT,"--no-replace-objects","cat-file","--batch"],stdin=requests,seconds=30)
    originals=decode_batch(origin_batch,expected)
    need(sum(r["bytes"] for r in originals.values())<=8<<20,"bounded complete exported object bytes")
    need({oid for oid,r in originals.items() if r["type"]=="commit"}=={HEAD,PARENT},"exact two new raw commits")
    for oid in expected:
        need(originals[oid]["type"]==("commit" if oid in (HEAD,PARENT) else kinds[oid]),"tree-object type binding")
    for name in changed:
        oid=current[name][2]
        if oid in originals:
            raw,p,identity=read(SOURCE/name,16<<20,mode=int(current[name][0][-3:],8))
            need(raw==originals[oid]["body"] and p["sha256"]==before[name]["sha256"],"changed physical source exact object")
    pack=run([GIT,"--no-replace-objects","pack-objects","--stdout","--window=0","--depth=0","--no-reuse-delta"],
             stdin=requests,seconds=60)
    need(32<=len(pack)<=8<<20 and pack[:4]==b"PACK" and struct.unpack(">I",pack[4:8])[0] in (2,3)
         and struct.unpack(">I",pack[8:12])[0]==len(expected) and hashlib.sha1(pack[:-20]).digest()==pack[-20:],
         "complete standalone pack header count and trailer")
    publish(OUT/"delta.pack",pack)
    empty=OUT/"empty-repository";empty.mkdir(mode=0o700)
    template=OUT/"empty-template";template.mkdir(mode=0o700)
    run([GIT,"init","--bare","--template="+str(template),str(empty)],cwd=OUT,seconds=30)
    need(not os.path.lexists(empty/"objects/info/alternates"),"empty import has no external object store")
    indexed=run([GIT,"--no-replace-objects","index-pack","--stdin"],cwd=empty,stdin=pack,seconds=60)
    need(indexed.strip()==b"pack\t"+pack[-20:].hex().encode(),"empty repository real complete index-pack")
    imported_batch=run([GIT,"--no-replace-objects","cat-file","--batch"],cwd=empty,stdin=requests,seconds=30)
    imported=decode_batch(imported_batch,expected)
    need(imported==originals,"every standalone imported object complete bytes equal actual source")
    all_imported=run([GIT,"--no-replace-objects","cat-file","--batch-all-objects","--batch-check"],cwd=empty,seconds=30).decode().splitlines()
    actual_imported={}
    for line in all_imported:
        oid,kind,size=line.split(" ");need(oid not in actual_imported,"unique actual imported object")
        actual_imported[oid]=(kind,int(size))
    need(actual_imported=={oid:(r["type"],r["bytes"]) for oid,r in originals.items()},"entire otherwise-empty object store")
    need(run([GIT,"status","--porcelain=v1","--untracked-files=all"],seconds=30)==b"","source still actually clean")
    verify_source(SOURCE,files,identities=before,exact_names=False)
    need(checkout_names(SOURCE)==set(files) and repo_metadata(SOURCE)==metadata_before,"all source and Git metadata unchanged")
    need(read(INPUTS/"manifest.json",1<<20,expected=MANIFEST_PIN)[0]==manifest_raw
         and read(INPUTS/"tuple.json",1<<20,expected=TUPLE_PIN)[0]==tuple_raw,"complete metadata inputs unchanged")
    need(read(Path(__file__).absolute(),65536)==(own,own_pin,own_stamp),"entire exporter before and after")
    rows={oid:{k:v for k,v in row.items() if k!="body"} for oid,row in sorted(originals.items())}
    report.update(actual_commits={oid:pin(raw) for oid,raw in commits.items()},base=BASE_HEAD,source=PARENT,target=HEAD,
        changed_paths=changed,added_paths=added,F_to_D_changed_paths=final_changed,objects=rows,object_count=len(rows),
        raw_object_bytes=sum(r["bytes"] for r in rows.values()),standalone_pack=pin(pack),
        non_thin_empty_repository_full_byte_roundtrip=True,source_and_git_metadata_before_after_equal=True)
    source_report=encoded(report);publish(OUT/"source-report-before-publication.json",source_report)
    journal=io.BytesIO()
    with zipfile.ZipFile(journal,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as archive:
        for path in sorted(OUT.glob("command-*")):
            check();raw,p,_=read(path,8<<20)
            info=zipfile.ZipInfo(path.name);info.external_attr=0o100600<<16;info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,raw)
        for name,raw in (("source-report-before-publication.json",source_report),
                         ("delivery-commit.raw",commits[HEAD]),("source-commit.raw",commits[PARENT]),
                         ("base-commit.raw",commits[BASE_HEAD])):
            info=zipfile.ZipInfo(name);info.external_attr=0o100600<<16;info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,raw)
    journal_bytes=journal.getvalue();need(len(journal_bytes)<=16<<20,"bounded complete command evidence")
    with zipfile.ZipFile(io.BytesIO(journal_bytes)) as archive:
        need(archive.testzip() is None,"complete command evidence CRC")
        for info in archive.infolist():
            raw=archive.read(info)
            if info.filename.startswith("command-"):need(raw==read(OUT/info.filename,8<<20)[0],"complete command byte readback")
    publish(OUT/"git-commands.zip",journal_bytes)
    item_map={"delta.pack":pack,"source-files.json.gz":source_inventory,"git-commands.zip":journal_bytes}
    chunks=[];tree_entries=[]
    for name,raw in item_map.items():
        for offset in range(0,len(raw),524288):
            body=raw[offset:offset+524288];carrier=base64.b64encode(body)
            oid=publish_blob(carrier);path="raw/part-"+str(len(chunks)).zfill(3)+".base64"
            tree_entries.append({"path":path,"mode":"100644","type":"blob","sha":oid})
            chunks.append({"ordinal":len(chunks),"item":name,"offset":offset,"pin":pin(body),
                           "carrier":pin(carrier),"path":path,"git_blob":oid})
    need(0<len(chunks)<=64,"bounded complete custody")
    index={"schema":"hepta.actual-D93-source-delta-Git-custody.v1","base_commit":BASE_HEAD,"base_tree":BASE_TREE,
           "source_commit":PARENT,"source_tree":PARENT_TREE,"target_commit":HEAD,"target_tree":TREE,
           "source_files":8591,"source_bytes":562972600,"manifest":manifest_pin,"tuple":tuple_pin,
           "changed_paths":changed,"added_paths":added,"F_to_D_changed_paths":final_changed,
           "objects":rows,"object_count":len(rows),"actual_raw_commits":report["actual_commits"],
           "items":{name:pin(raw) for name,raw in item_map.items()},"chunks":chunks,
           "exporter":own_pin,"observer_commit":control_head,
           "normal_source_git_and_complete_FD_before_after_verified":True,
           "non_thin_empty_repository_every_object_full_bytes_equal":True,
           "all_custody_chunks_fresh_fully_read_back":True,
           "scope":"Actual source object transport only. Requires successful observer terminal and complete new ROG restore; no native, cold, preparation or installation qualification."}
    index_raw=encoded(index);index_blob=publish_blob(index_raw);tree_entries.append({"path":"index.json","mode":"100644","type":"blob","sha":index_blob})
    tree=request_json("POST","git/trees",{"tree":tree_entries});fresh=api("git/trees/"+tree["sha"]+"?recursive=1")
    need(fresh["sha"]==tree["sha"] and fresh["truncated"] is False
         and {r["path"]:(r["mode"],r["type"],r["sha"]) for r in fresh["tree"] if r["type"]!="tree"}==
             {r["path"]:(r["mode"],r["type"],r["sha"]) for r in tree_entries},"complete data-only tree")
    commit=request_json("POST","git/commits",{"tree":tree["sha"],"parents":[control_head],
                "message":"evidence: exact D93 and F299 standalone Git delta beyond D5"})
    fresh_commit=api("git/commits/"+commit["sha"])
    need(fresh_commit["sha"]==commit["sha"] and fresh_commit["tree"]["sha"]==tree["sha"]
         and [r["sha"] for r in fresh_commit["parents"]]==[control_head],"actual data-only commit")
    report.update(custody_commit=commit["sha"],custody_tree=tree["sha"],index_blob=index_blob,index=pin(index_raw))
    publish(OUT/"publication-before-ref.json",encoded(report))
    newref=request_json("POST","git/refs",{"ref":"refs/heads/"+CUSTODY_BRANCH,"sha":commit["sha"]})
    fresh_ref=request_json("GET","git/ref/heads/"+CUSTODY_BRANCH)
    need(newref["ref"]=="refs/heads/"+CUSTODY_BRANCH and newref["object"]["sha"]==commit["sha"]
         and fresh_ref["object"]["sha"]==commit["sha"],"unique new custody ref")
    need(read(Path(__file__).absolute(),65536)==(own,own_pin,own_stamp),"exporter unchanged after full custody")
    report.update(passed=True,custody_branch=CUSTODY_BRANCH,elapsed_seconds=time.monotonic()-start)
    saved=publish(OUT/"report.json",encoded(report));check()
    print("D93_GIT_DELTA_INDEX "+base64.b64encode(index_raw).decode(),flush=True);check()
    print("D93_GIT_DELTA_TERMINAL "+json.dumps({"passed":True,"report":saved,
          "elapsed_seconds":time.monotonic()-start,"custody_commit":commit["sha"],"index_blob":index_blob},sort_keys=True),flush=True);check()

def deadline_signal(signum,frame):
    signal.signal(signal.SIGTERM,signal.SIG_IGN)
    raise TimeoutError("same independent 300-second export deadline")
signal.signal(signal.SIGTERM,deadline_signal)
try:
    main()
except BaseException as error:
    report.update(passed=False,error_type=type(error).__name__,error=str(error),
                  elapsed_seconds=time.monotonic()-start)
    if "http://" in report["error"] or "https://" in report["error"]:report["error"]="fixed endpoint network failure"
    if created:
        raw=encoded(report);need(len(raw)<=2<<20,"bounded independent failure report")
        publish(OUT/"HOLD.json",raw,timed=False)
    print("D93_GIT_DELTA_HOLD "+json.dumps({"error_type":type(error).__name__,"error":report["error"]}),flush=True)
    raise
