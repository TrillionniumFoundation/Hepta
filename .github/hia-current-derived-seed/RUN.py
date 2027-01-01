"""Official candidate refresh, four complete regression modules and one original method.
This hosted observation grants no final release, full-source, formal, ARM,
Android, or current installed-pair qualification.
"""
from __future__ import annotations
import ast,base64,ctypes,hashlib,importlib.metadata,importlib.util,json,lzma,os,shutil,sqlite3,ssl,stat,subprocess,sys,time,traceback,zipfile
from pathlib import Path
import z3,jsonschema
START=time.monotonic_ns()
ROOT=Path(sys.argv[1]).resolve(strict=True)
OUT=Path(sys.argv[2]).absolute()
CARRIER=ROOT/".github/hia-current-derived-seed"
E=OUT/"evidence";TMP=OUT/"tmp"
BASE="d311f0179b122c96494b069c2f390804e805a217"
BASE_TREE="a78668e68c6d95d1cdaf6e5d2efb58040193a55d"
SEED_PARENT="3d3ae3280cc2efbbbaef6b1ac778597fa0f889ce"
SEED_PARENT_TREE="d35a0ec6372c13a69e681e705374d00ed65893ea"
SEED_ANCESTOR="0ff8fcae3f58fa8b43083142a8df8e40b0e66d04"
SEED_ANCESTOR_TREE="5a3f2ec1174eff9aaa2ba435ecc4efeb438fd9bf"
SEED_ORIGIN="8077f158f177b886db007399ecde8c1ee369291b"
SEED_ORIGIN_TREE="12d4cd29c7eb2c56632bce554108dbfaf03af739"
OWNER180_SHA="415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea"
OWNER300_SHA="6e90eff85e3798cea3e2e366c433292ae088e9d7a68a092b8f25209d4e58c6d4"
VERSIONS={"setuptools":"78.1.1","wheel":"0.46.3","z3-solver":"4.15.4.0","jsonschema":"4.26.0"}
FIELDS=("dev","ino","mode","uid","gid","nlink","size","mtime_ns","ctime_ns")
FILE_LIMIT=8*1024*1024*1024
report={"schema":"hepta.audit.current-derived-seed-observation.v1","status":"FAIL",
 "scope":"candidate official authors, four complete modules and one original method",
 "qualification":{"final_release":False,"complete_source_gate":False,"formal":False,"installed_pair":False,"ARM":False,"Android":False},
 "budgets":{"author_seconds":300,"controls_seconds":180,"cleanup_seconds":3,"whole_seconds":570},
 "phases":{},"closure":[],"failure":None}
git_commands=[]

def require(value,message):
 if not value:raise ValueError(message)
def wire(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def digest(raw):return hashlib.sha256(raw).hexdigest()
def object_sha(kind,raw):
 h=hashlib.sha1();h.update(kind.encode()+b" "+str(len(raw)).encode()+b"\0");h.update(raw);return h.hexdigest()
def budget():
 remaining=570-(time.monotonic_ns()-START)/1e9
 require(remaining>0,"fixed whole570 elapsed")
 return remaining
def native(st):return {k:int(getattr(st,"st_"+k)) for k in FIELDS}
def relative_name(name):
 require(type(name) is str and name and "\0" not in name and not name.startswith("/") and
         all(x not in ("",".","..") for x in name.split("/")),"canonical relative path required")
 return name
def create(path,raw):
 path=Path(path);require(path.parent.resolve(strict=True)==path.parent,"canonical evidence parent")
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 with os.fdopen(fd,"wb") as f:
  require(f.write(raw)==len(raw),"incomplete evidence write");f.flush();os.fsync(f.fileno())
 return {"path":str(path),"bytes":len(raw),"sha256":digest(raw),"git_blob":object_sha("blob",raw)}
def exact_file(path,*,retain=False,source=False):
 path=Path(path);a=path.lstat()
 require(stat.S_ISREG(a.st_mode) and 0<=a.st_size<=FILE_LIMIT,"bounded regular file required: "+str(path))
 if source:require(a.st_nlink==1 and a.st_uid==os.geteuid() and not a.st_mode&0o022,"ordinary single-link owned source: "+str(path))
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 size=0;parts=[];sha=hashlib.sha256();git_hash=hashlib.sha1()
 git_hash.update(b"blob "+str(a.st_size).encode()+b"\0")
 try:
  require(native(os.fstat(fd))==native(a),"open identity changed: "+str(path))
  while True:
   raw=os.read(fd,1<<20)
   if not raw:break
   size+=len(raw);require(size<=FILE_LIMIT and size<=a.st_size,"captured file grew: "+str(path))
   sha.update(raw);git_hash.update(raw)
   if retain:parts.append(raw)
  require(size==a.st_size and native(os.fstat(fd))==native(a)==native(path.lstat()),"complete file or physical identity changed: "+str(path))
 finally:os.close(fd)
 return {"path":str(path),"kind":"file","bytes":size,"sha256":sha.hexdigest(),"git_blob":git_hash.hexdigest(),"native9":native(a)},b"".join(parts) if retain else None
def exact_read(path):return exact_file(path,retain=True)[1]
def pin(path,raw=None):
 raw=exact_read(path) if raw is None else raw
 return {"path":str(path),"bytes":len(raw),"sha256":digest(raw)}
def tree_snapshot(root):
 root=Path(root);require(root.is_dir() and root.resolve(strict=True)==root,"canonical snapshot root")
 found={".":{"kind":"directory","native9":native(root.lstat())}}
 for current,dirs,files in os.walk(root,followlinks=False):
  dirs.sort();files.sort()
  for leaf in list(dirs)+files:
   path=Path(current)/leaf;name=path.relative_to(root).as_posix();st=path.lstat()
   if stat.S_ISLNK(st.st_mode):
    target=os.readlink(path);require(native(path.lstat())==native(st),"symlink changed during capture")
    found[name]={"kind":"symlink","target":target,"native9":native(st)}
    if leaf in dirs:dirs.remove(leaf)
   elif stat.S_ISDIR(st.st_mode):found[name]={"kind":"directory","native9":native(st)}
   else:
    row,_=exact_file(path);found[name]={k:v for k,v in row.items() if k!="path"}
 return found
def source_snapshot(head_rows,*,initial=False,retain=False):
 found=set()
 for current,dirs,files in os.walk(ROOT,followlinks=False):
  dirs.sort();files.sort()
  if Path(current)==ROOT:dirs[:]=[name for name in dirs if name!=".git"]
  for name in dirs:require(not (Path(current)/name).is_symlink(),"source directory alias")
  for name in files:found.add((Path(current)/name).relative_to(ROOT).as_posix())
 require(found==set(head_rows),"complete tracked source domain changed")
 rows=[];physical={};raws={}
 for name in sorted(head_rows):
  expected=head_rows[name];row,raw=exact_file(ROOT/name,source=True,retain=retain)
  require(stat.S_IMODE(row["native9"]["mode"])==(0o755 if expected["mode"]=="100755" else 0o644),"source mode differs: "+name)
  if initial:require(row["git_blob"]==expected["git_blob"],"source bytes differ from commit: "+name)
  rows.append({"path":name,"mode":expected["mode"],"bytes":row["bytes"],"sha256":row["sha256"],"git_blob":row["git_blob"]})
  physical[name]=row["native9"]
  if retain:raws[name]=raw
 return rows,physical,raws
def safe_environment():
 return {"HOME":os.environ["HOME"],"PATH":os.environ["PATH"],"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC",
         "PYTHONDONTWRITEBYTECODE":"1","PYTHONHASHSEED":"0","TMPDIR":str(TMP),
         **{k:os.environ[k] for k in ("CLANG","HEPTA_CLANG","HEPTA_TEST_CLANG")}}
def git(*args,seconds=30):
 env={"HOME":os.environ["HOME"],"PATH":os.environ["PATH"],"LANG":"C.UTF-8","LC_ALL":"C.UTF-8",
      "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_TERMINAL_PROMPT":"0","GIT_OPTIONAL_LOCKS":"0"}
 started=time.monotonic_ns()
 result=subprocess.run(["git",*args],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=min(seconds,budget()),check=False)
 i=len(git_commands);out=create(E/f"git-{i:02d}.stdout",result.stdout);err=create(E/f"git-{i:02d}.stderr",result.stderr)
 git_commands.append({"argv":["git",*args],"returncode":result.returncode,"elapsed_seconds":(time.monotonic_ns()-started)/1e9,"stdout":out,"stderr":err})
 require(result.returncode==0,"Git command failed: "+repr(args)+" "+result.stderr.decode(errors="replace"))
 return result.stdout
def parse_tree(raw):
 rows={}
 for entry in raw.split(b"\0"):
  if not entry:continue
  meta,name=entry.split(b"\t",1);mode,kind,oid=meta.decode().split();name=relative_name(name.decode())
  require(kind=="blob" and mode in ("100644","100755") and name not in rows,"ordinary unique tracked blob")
  rows[name]={"path":name,"mode":mode,"git_blob":oid}
 return rows
def logical_tree(rows):
 root={}
 for row in rows:
  parts=row["path"].split("/");node=root
  for part in parts[:-1]:node=node.setdefault(part,{});require(type(node) is dict,"Git path collision")
  require(parts[-1] not in node,"duplicate Git path");node[parts[-1]]=(row["mode"],row["git_blob"])
 objects=[]
 def build(node):
  entries=[]
  for name,value in node.items():
   if type(value) is dict:oid=build(value);mode="40000";key=name.encode()+b"/"
   else:mode,oid=value;key=name.encode()
   entries.append((key,mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(oid)))
  raw=b"".join(value for _,value in sorted(entries));oid=object_sha("tree",raw)
  objects.append({"tree":oid,"bytes":len(raw),"sha256":digest(raw),"raw_base64":base64.b64encode(raw).decode()})
  return oid
 return {"tree":build(root),"objects":objects}

def mapped_snapshot():
 values={}
 for line in Path("/proc/self/maps").read_text().splitlines():
  fields=line.split(None,5)
  if len(fields)<6 or not fields[5].startswith("/"):continue
  name=fields[5];require(not name.endswith(" (deleted)"),"deleted mapped file")
  values[name]=exact_file(Path(name))[0]
 return values
def tool_snapshot():
 tools={}
 for name in ("git","as","ld","readelf","nm","objcopy","gcc","cc","ar","ranlib","strip","strace","CLANG","HEPTA_CLANG","HEPTA_TEST_CLANG"):
  selected=os.environ[name] if name in ("CLANG","HEPTA_CLANG","HEPTA_TEST_CLANG") else shutil.which(name)
  require(selected is not None,"hosted prerequisite absent: "+name)
  path=Path(selected).absolute()
  tools[name]={"invocation":str(path),"alias_native9":native(path.lstat()),
               "alias_target":os.readlink(path) if path.is_symlink() else None,"resolved":exact_file(path.resolve(strict=True))[0]}
 tools["python"]=exact_file(Path(sys.executable).resolve(strict=True))[0]
 return {"executables":tools,"python_version":sys.version,"prefix":sys.prefix,"base_prefix":sys.base_prefix,
         "packages":{name:importlib.metadata.version(name) for name in VERSIONS},
         "profile":"fresh hosted content and physical identity observation","private_H_tool_fence_claimed":False}
def load_owner(path,seconds):
 raw=exact_read(path)
 if seconds==300:
  require(len(raw)==21475 and digest(raw)==OWNER300_SHA,"complete original source-author300 owner")
  original=exact_read(ROOT/"tools/hia_selfhost_process_owner.py").decode()
  require(digest(original.encode())==OWNER180_SHA,"unchanged original Core180 owner")
  for old,new in (
   ('"""Linux-only owner for one cold qualification and its ordinary descendants.','"""Linux-only owner for one explicit 300-second source-author replay.'),
   ('SCHEMA = "hepta.hia.selfhost-process-owner.v1"','SCHEMA = "hepta.audit.source-author-replay-owner.v1"'),
   ('QUALIFICATION_SECONDS = 180','QUALIFICATION_SECONDS = 300')):
   require(original.count(old)==1,"unique original owner projection");original=original.replace(old,new)
  require(original.encode()==raw,"undeclared source-author lifecycle change");schema="hepta.audit.source-author-replay-owner.v1"
 else:
  require(seconds==180 and len(raw)==21476 and digest(raw)==OWNER180_SHA,"unchanged original component owner")
  schema="hepta.hia.selfhost-process-owner.v1"
 name="_hia_candidate_owner_"+str(seconds);require(name not in sys.modules,"fresh owner module")
 module=importlib.util.module_from_spec(importlib.util.spec_from_file_location(name,path));sys.modules[name]=module
 exec(compile(raw,str(path),"exec",dont_inherit=True),module.__dict__)
 require(module.SCHEMA==schema and module.QUALIFICATION_SECONDS==seconds and module.CLEANUP_SECONDS==3,"original owner constants")
 return module,schema

def admit_owner(folder, returned, command=None, environment=None, qualification=None, parent=None, receipt_name="owner.json", *, implementation=None, owner_schema="hepta.hia.selfhost-process-owner.v1"):
    receipt_path = folder / receipt_name
    request_path = folder / (receipt_name + ".request.json")
    receipt_raw = receipt_path.read_bytes()
    request_raw = request_path.read_bytes()
    receipt = json.loads(receipt_raw)
    request = json.loads(request_raw)
    require(set(returned) == set(receipt) | {"supervisor_returncode","receipt_sha256"}
            and all(returned[key] == value for key,value in receipt.items()),
            "full owner receipt and exact two returned fields required")
    require(returned["receipt_sha256"] == digest(receipt_raw)
            and receipt["request_sha256"] == digest(request_raw), "owner complete byte pins differ")
    if command is not None:
        require(request["command"] == command and request["cwd"] == str(ROOT)
                and request["env"] == environment and request["parent_pid"] == parent,
                "actual owner command, HOME, cwd or parent differs")
    if qualification is not None:
        require(request["qualification_seconds"] == qualification and request["cleanup_seconds"] == 3
                and request["deadline_ns"]-request["started_ns"] == qualification*1_000_000_000,
                "original owner deadline or cleanup budget differs")
    implementation = ROOT/"tools/hia_selfhost_process_owner.py" if implementation is None else implementation
    require(request["schema"] == receipt["schema"] == owner_schema
            and request["implementation_sha256"] == receipt["implementation_sha256"]
            == digest(exact_read(implementation)),
            "complete selected owner schema or implementation differs")
    require(receipt["status"] == "OWNED_PROCESS_COMPLETED"
            and type(receipt["returncode"]) is int and receipt["returncode"] == 0
            and type(returned["supervisor_returncode"]) is int and returned["supervisor_returncode"] == 0
            and receipt["timed_out"] is False and receipt["exit_observed_before_deadline"] is True
            and receipt["interrupted_signals"] == [] and receipt["event_overflow"] is False,
            "original owner did not complete inside its fixed deadline")
    cleanup = receipt["cleanup"]
    require(cleanup["complete"] is True and cleanup["observed_echild"] is True
            and cleanup["leader_reaped"] is True and cleanup["deadline_exceeded"] is False
            and cleanup["errors"] == [] and cleanup["remaining_direct_children"] == []
            and cleanup["elapsed_ns"] <= 3_000_000_000, "original cleanup/ECHILD incomplete")
    return {"receipt":pin(receipt_path),"request":pin(request_path),
            "qualification_seconds":request["qualification_seconds"],
            "cleanup_seconds":request["cleanup_seconds"],"status":receipt["status"],
            "returncode":receipt["returncode"],"timed_out":receipt["timed_out"],
            "cleanup":cleanup}

def run_phase(label,command,seconds,implementation):
 require(budget()>seconds+3,"whole570 cannot cover the complete next original owner")
 folder=E/label;folder.mkdir(mode=0o700)
 module,schema=load_owner(implementation,seconds);env=safe_environment()
 returned=module.run_owned(command,cwd=ROOT,env=env,stdout_path=folder/"stdout.bin",
  stderr_path=folder/"stderr.bin",receipt_path=folder/"owner.json",qualification_seconds=seconds,cleanup_seconds=3)
 create(folder/"RETURNED.json",wire(returned))
 report["phases"][label]={"command":command,"returned":returned,"owner_schema":schema,"owner_implementation":pin(implementation)}
 report["phases"][label]["admission"]=admit_owner(folder,returned,command,env,seconds,os.getpid(),implementation=implementation,owner_schema=schema)
 return returned
def snapshot_inputs():
 return {name:exact_file(ROOT/name,source=True)[0] for name in sorted(INPUT["carrier_paths"])}
def changed_payload(before,after,before_raw):
 old={r["path"]:r for r in before};new={r["path"]:r for r in after}
 require(set(old)==set(new),"source path domain changed")
 delta=[];directory=E/"changed";directory.mkdir(mode=0o700)
 for i,name in enumerate(sorted(k for k in old if old[k]!=new[k])):
  after_row,raw=exact_file(ROOT/name,retain=True,source=True)
  require(after_row["sha256"]==new[name]["sha256"],"changed source moved during publication capture")
  old_pin=create(directory/f"{i:04d}.before.bin",before_raw[name]);new_pin=create(directory/f"{i:04d}.after.bin",raw)
  delta.append({"path":name,"before":old[name],"after":new[name],"before_original":old_pin,"after_original":new_pin})
 create(E/"SOURCE_DELTA.json",wire(delta));return delta

def main():
 global INPUT
 require(OUT.is_absolute() and OUT.parent.resolve(strict=True)==OUT.parent and not OUT.exists(),"new canonical output directory")
 OUT.mkdir(mode=0o700);E.mkdir(mode=0o700);TMP.mkdir(mode=0o700)
 old_umask=os.umask(0o022)
 before=physical_before=raw_before=git_before=prefix_before=tools_before=maps_before=inputs_before=None
 frozen=frozen_physical=None;head_rows=None;refresh=None;passed=False
 report["started_ns"]=START
 try:
  input_raw=exact_read(CARRIER/"INPUT.json");INPUT=json.loads(input_raw);create(E/"INPUT.json",input_raw)
  require(INPUT["schema"]=="hepta.audit.current-derived-seed-input.v1" and INPUT["ready"] is True,"ready source input required")
  require(INPUT["base_commit"]==BASE and INPUT["base_tree"]==BASE_TREE and
          INPUT["seed_parent"]==SEED_PARENT and INPUT["seed_parent_tree"]==SEED_PARENT_TREE and
          INPUT["seed_ancestor"]==SEED_ANCESTOR and INPUT["seed_ancestor_tree"]==SEED_ANCESTOR_TREE and
          INPUT["seed_origin"]==SEED_ORIGIN and INPUT["seed_origin_tree"]==SEED_ORIGIN_TREE and
          INPUT["versions"]==VERSIONS,"fixed product baseline, complete seed lineage and dependencies")
  require(os.environ.get("GITHUB_REPOSITORY")=="TrillionniumFoundation/Hepta" and
          os.environ.get("GITHUB_REF")=="refs/heads/codex/hia-current-derived-seed-a79e-r1" and
          os.environ.get("GITHUB_EVENT_NAME")=="push","explicit unique source-only carrier push")
  head=os.environ["GITHUB_SHA"]
  require(len(head)==40 and all(c in "0123456789abcdef" for c in head),"actual GitHub commit")
  require(sys.version_info[:3]==(3,14,10) and sys.prefix==sys.base_prefix,"exact hosted CPython3.14.10")
  require({n:importlib.metadata.version(n) for n in VERSIONS}==VERSIONS,"four fixed packages")
  require(ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True),"actual checked-out workspace")
  raw=git("cat-file","commit",head);create(E/"RAW_COMMIT.bin",raw)
  require(object_sha("commit",raw)==head,"complete actual source commit")
  headers=raw.split(b"\n\n",1)[0].splitlines()
  parents=[line[7:].decode() for line in headers if line.startswith(b"parent ")]
  trees=[line[5:].decode() for line in headers if line.startswith(b"tree ")]
  require(parents==[SEED_PARENT] and len(trees)==1,"fixed sole seed parent and actual tree")
  seed_raw=git("cat-file","commit",SEED_PARENT);create(E/"SEED_PARENT_COMMIT.bin",seed_raw)
  require(object_sha("commit",seed_raw)==SEED_PARENT,"complete previous seed commit")
  seed_headers=seed_raw.split(b"\n\n",1)[0].splitlines()
  require([line[7:].decode() for line in seed_headers if line.startswith(b"parent ")]==[SEED_ANCESTOR] and
          [line[5:].decode() for line in seed_headers if line.startswith(b"tree ")]==[SEED_PARENT_TREE],
          "previous fixed15 remains bound to exact seed100")
  ancestor_raw=git("cat-file","commit",SEED_ANCESTOR);create(E/"SEED_ANCESTOR_COMMIT.bin",ancestor_raw)
  require(object_sha("commit",ancestor_raw)==SEED_ANCESTOR,"complete original seed100 commit")
  ancestor_headers=ancestor_raw.split(b"\n\n",1)[0].splitlines()
  require([line[7:].decode() for line in ancestor_headers if line.startswith(b"parent ")]==[SEED_ORIGIN] and
          [line[5:].decode() for line in ancestor_headers if line.startswith(b"tree ")]==[SEED_ANCESTOR_TREE],
          "original seed100 remains bound to exact seed99")
  origin_raw=git("cat-file","commit",SEED_ORIGIN);create(E/"SEED_ORIGIN_COMMIT.bin",origin_raw)
  require(object_sha("commit",origin_raw)==SEED_ORIGIN,"complete original seed99 commit")
  origin_headers=origin_raw.split(b"\n\n",1)[0].splitlines()
  require([line[7:].decode() for line in origin_headers if line.startswith(b"parent ")]==[BASE] and
          [line[5:].decode() for line in origin_headers if line.startswith(b"tree ")]==[SEED_ORIGIN_TREE],
          "original seed99 remains bound to exact C3 product baseline")
  require(git("rev-parse","HEAD").strip().decode()==head and git("rev-parse","HEAD^{tree}").strip().decode()==trees[0],"actual head/tree checkout")
  require(git("rev-parse",BASE+"^{tree}").strip().decode()==BASE_TREE,"exact C3 product baseline tree")
  require(git("status","--porcelain=v1","--untracked-files=all")==b"","initial clean ordinary source")
  git("fsck","--full","--strict",seconds=90)
  head_raw=git("ls-tree","-r","-z",head);base_raw=git("ls-tree","-r","-z",BASE)
  create(E/"HEAD_TREE.z",head_raw);create(E/"BASE_TREE.z",base_raw)
  head_rows=parse_tree(head_raw);base_rows=parse_tree(base_raw)
  require(len(base_rows)==7303,"complete C3 product baseline")
  carrier=set(INPUT["carrier_paths"])
  require(len(carrier)==len(INPUT["carrier_paths"]) and carrier.isdisjoint(base_rows),"create-only carrier domain")
  primary={x["path"]:x for x in INPUT["primary"]}
  require(len(primary)==15 and len(primary)==len(INPUT["primary"]) and set(primary)<=set(base_rows),"fifteen closed reviewed primary leaves")
  require(set(head_rows)==set(base_rows)|carrier,"only complete product source and explicit carrier")
  for name,old in base_rows.items():
   if name in primary:
    p=primary[name]
    require(p["before"]["git_blob"]==old["git_blob"] and p["mode"]==old["mode"] and
            p["after"]["git_blob"]==head_rows[name]["git_blob"] and head_rows[name]["mode"]==old["mode"],
            "exact primary pre/post image: "+name)
   else:require(head_rows[name]==old,"unrelated source differs from C3: "+name)
  before,physical_before,raw_before=source_snapshot(head_rows,initial=True,retain=True)
  require(logical_tree(before)["tree"]==trees[0],"full source rows reproduce actual seed tree")
  for row in before:
   if row["path"] in primary:
    p=primary[row["path"]]["after"]
    require(all(row[k]==p[k] for k in ("bytes","sha256","git_blob")),"complete primary after bytes")
  product_before=[r for r in before if r["path"] not in carrier]
  create(E/"SOURCE_BEFORE.json",wire(before));create(E/"SOURCE_BEFORE_PHYSICAL.json",wire(physical_before))
  create(E/"PRODUCT_BEFORE.json",wire(product_before));create(E/"PRODUCT_BEFORE_TREES.json",wire(logical_tree(product_before)))
  git_before=tree_snapshot(ROOT/".git");create(E/"GIT_BEFORE.json",wire(git_before))
  inputs_before=snapshot_inputs();create(E/"INPUTS_BEFORE.json",wire(inputs_before))
  prefix=Path(sys.prefix).resolve(strict=True);prefix_before=tree_snapshot(prefix);create(E/"PYTHON_BEFORE.json",wire(prefix_before))
  tools_before=tool_snapshot();create(E/"TOOLS_BEFORE.json",wire(tools_before))
  maps_before=mapped_snapshot();create(E/"MAPPED_BEFORE.json",wire(maps_before))
  report.update({"head":head,"tree":trees[0],"ordered_parents":parents,
                 "base_commit":BASE,"base_tree":BASE_TREE,"seed_parent":SEED_PARENT,"seed_parent_tree":SEED_PARENT_TREE,
                 "seed_ancestor":SEED_ANCESTOR,"seed_ancestor_tree":SEED_ANCESTOR_TREE,
                 "seed_origin":SEED_ORIGIN,"seed_origin_tree":SEED_ORIGIN_TREE,
                 "product_before":logical_tree(product_before)["tree"],
                 "source_files":len(before),"product_files":len(product_before),"python":sys.version,
                 "tool_scope":"fresh hosted full prefix and selected tools"})
  sys.path.insert(0,str(ROOT))
  from tools import refresh_hia_derived as refresh_module
  refresh=refresh_module
  require(carrier.isdisjoint(refresh.input_paths(ROOT)),"carrier entered official author input domain")
  from tools import hia_selfhost_contract as contract
  require(carrier.isdisjoint(contract._source_paths(ROOT)),"carrier entered complete support source domain")
  expected=[{"stage":label,"arguments":list(args)} for label,args in refresh.maintenance_commands()]
  require(expected==INPUT["maintenance_commands"] and len(expected)==111 and len(refresh.CORE_AUTHORS)==95,"complete current official author command domain")
  create(E/"EXPECTED_COMMANDS.json",wire(expected))
  run_phase("authors",[sys.executable,"-I","-B",str(ROOT/"tools/refresh_hia_derived.py"),"--write","--report",str(E/"DERIVED.json")],
            300,CARRIER/"AUTHOR_OWNER.py")
  derived_raw=exact_read(E/"DERIVED.json");derived=json.loads(derived_raw)
  require(derived["schema"]=="hepta.hia.derived-source-refresh.v1" and derived["mode"]=="write" and
          derived["status"]=="CURRENT" and derived["core_authors"]==95,"official successful refresh report")
  records=derived["author_records"]
  require([{"stage":x["stage"],"arguments":x["arguments"]} for x in records]==expected and
          all(type(x["returncode"]) is int and x["returncode"]==0 for x in records),"complete 111 natural author stages")
  require(all(type(x["stdout"]) is str and type(x["stderr"]) is str for x in records),"complete original author streams")
  frozen,frozen_physical,_=source_snapshot(head_rows)
  old={r["path"]:r for r in before};new={r["path"]:r for r in frozen}
  changed=sorted(name for name in old if old[name]!=new[name])
  require(changed==sorted(derived["changed"]) and all(refresh.generated(name) for name in changed),"actual outputs match official declared publication")
  require(not set(changed).intersection(primary) and not set(changed).intersection(carrier),"primary or carrier changed during official generation")
  for name in old:
   if name not in changed:require(physical_before[name]==frozen_physical[name],"unchanged source physical identity moved: "+name)
  create(E/"SOURCE_FROZEN.json",wire(frozen));create(E/"SOURCE_FROZEN_PHYSICAL.json",wire(frozen_physical))
  report["authors"]={"report":pin(E/"DERIVED.json",derived_raw),"stages":len(records),
                     "generated_outputs_replayed":derived["generated_outputs_replayed"],"changed":changed}
  control_input={"schema":"hepta.audit.current-derived-candidate-controls.v1","ready":True,"source":str(ROOT),
    "head":head,"output":str(E/"controls-evidence"),"expected_rows":pin(E/"SOURCE_FROZEN.json"),
    "modules":INPUT["control_modules"],"expected_ids":INPUT["control_ids"],"gate_sha256":INPUT["strict_gate_sha256"],
    "qualification_seconds":180,"cleanup_seconds":3}
  create(E/"CONTROLS_INPUT.json",wire(control_input))
  run_phase("controls",[sys.executable,"-I","-B",str(CARRIER/"CHILD.py"),str(E/"CONTROLS_INPUT.json")],
            180,ROOT/"tools/hia_selfhost_process_owner.py")
  control=json.loads(exact_read(E/"controls-evidence"/"REPORT.json"))
  require(control["status"]=="PASS" and control["discovered"]==INPUT["control_ids"] and
          control["started"]==control["completed"]==control["discovered"] and control["closure"]==[],
          "complete candidate controls and source closure")
  report["controls"]=control;passed=True
 except BaseException:report["failure"]=traceback.format_exc()
 finally:
  def close(label,fn):
   try:fn()
   except BaseException:report["closure"].append({"scope":label,"error":traceback.format_exc()})
  def final_source():
   if before is None:return
   after,physical_after,_=source_snapshot(head_rows)
   create(E/"SOURCE_AFTER.json",wire(after));create(E/"SOURCE_AFTER_PHYSICAL.json",wire(physical_after))
   report["delta"]=changed_payload(before,after,raw_before)
   product=[r for r in after if r["path"] not in set(INPUT["carrier_paths"])]
   create(E/"PRODUCT_AFTER.json",wire(product));tree=logical_tree(product);create(E/"PRODUCT_AFTER_TREES.json",wire(tree))
   report["product_after"]={"tree":tree["tree"],"files":len(product),"bytes":sum(r["bytes"] for r in product)}
   if frozen is not None:require(after==frozen and physical_after==frozen_physical,"generated source changed in candidate controls")
  def final_tree(label,path,previous,filename):
   if previous is None:return
   actual=tree_snapshot(path);create(E/filename,wire(actual));require(actual==previous,label+" complete physical snapshot changed")
  def final_tools():
   if tools_before is not None:
    actual=tool_snapshot();create(E/"TOOLS_AFTER.json",wire(actual));require(actual==tools_before,"selected complete tool identity changed")
   if inputs_before is not None:
    actual=snapshot_inputs();create(E/"INPUTS_AFTER.json",wire(actual));require(actual==inputs_before,"carrier input bytes or identity changed")
  def final_maps():
   if maps_before is None:return
   actual=mapped_snapshot();create(E/"MAPPED_AFTER.json",wire(actual))
   for name,row in maps_before.items():require(actual.get(name)==row,"mapped file changed: "+name)
   additions={};prefix=Path(sys.prefix).resolve(strict=True)
   for name,row in actual.items():
    if name in maps_before:continue
    path=Path(name);require(path.is_relative_to(prefix),"new mapping outside complete captured prefix")
    old=prefix_before.get(path.relative_to(prefix).as_posix())
    require(old is not None and old["kind"]=="file" and all(old[k]==row[k] for k in ("bytes","sha256","git_blob","native9")),
            "new prefix mapping lacks complete original bytes/identity")
    additions[name]=row
   report["fully_bound_prefix_mapping_additions"]=additions
  close("source",final_source)
  close("Git",lambda:final_tree("Git",ROOT/".git",git_before,"GIT_AFTER.json"))
  close("Python",lambda:final_tree("Python",Path(sys.prefix).resolve(strict=True),prefix_before,"PYTHON_AFTER.json"))
  close("tools and inputs",final_tools);close("mapped files",final_maps)
  os.umask(old_umask);report["git_commands"]=git_commands
  report["elapsed_seconds_before_report"]=(time.monotonic_ns()-START)/1e9
  if report["elapsed_seconds_before_report"]>=570:report["closure"].append({"scope":"whole570","error":"deadline exceeded before report"})
  report["status"]="PASS" if passed and not report["closure"] and report["failure"] is None else "FAIL"
  create(E/"REPORT.json",wire(report))
  members=[];archive=OUT/"COMPLETE_ORIGINALS.zip";archive_pin=None
  try:
   with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in sorted(E.rglob("*")):
     if not path.is_file():continue
     row,raw=exact_file(path,retain=True);name=path.relative_to(E).as_posix();z.writestr(name,raw)
     members.append({"path":name,"bytes":len(raw),"sha256":digest(raw),"git_blob":object_sha("blob",raw)})
   with zipfile.ZipFile(archive) as z:
    require(z.namelist()==[x["path"] for x in members],"complete archive member closure")
    for row in members:
     raw=z.read(row["path"]);require(len(raw)==row["bytes"] and digest(raw)==row["sha256"],"archive full CRC/SHA readback")
   archive_pin=pin(archive);create(OUT/"ARCHIVE_INDEX.json",wire({"members":members,"archive":archive_pin}))
  except BaseException:report["closure"].append({"scope":"original archive","error":traceback.format_exc()})
  elapsed=(time.monotonic_ns()-START)/1e9
  ok=report["status"]=="PASS" and not report["closure"] and elapsed<570
  final={"schema":"hepta.audit.current-derived-final.v1","status":"PASS" if ok else "FAIL",
    "report":pin(E/"REPORT.json"),"archive":archive_pin,"closure":report["closure"],
    "elapsed_seconds_after_complete_archive_readback":elapsed,"whole_seconds":570,
    "deadline_clock_observation":"sampled after archive readback and before this final serialization",
    "qualification_scope":report["scope"],"product_after":report.get("product_after")}
  create(OUT/"FINAL.json",wire(final));print(json.dumps(final,sort_keys=True),flush=True)
  return 0 if ok and time.monotonic_ns()-START<570_000_000_000 else 1

if __name__=="__main__":raise SystemExit(main())
