"""Complete original normal native-map to current Git-tree comparison; data only."""
import gzip,hashlib,json,stat,struct,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
OLD=Path("/workspace/scratch/38b49c2e4241/hia-audit-38b4/normal-df7/original")
PINS={
"preparation/report.json":(40458,"2a917654a41fb84ede9d7c8621d1b93e481bf80811aee9c4c471c736f5436fdb"),
"preparation/source-manifest.json":(241181,"7e68e25fa52442b35521895d4876669336b22d34d227f3c2bca0d42646017638"),
"preparation/source-manifest.hiasxm":(191472,"00377d76e5dcade00d729a89978f9229181670550fde9487819d3e2f69de4e78"),
"SOURCE_AFTER.json.gz":(884365,"046e0c10360a5026a9836e86c7ddf5206ad095e253ddecbc591a66c80c09cc6d")}
CHANGES={
"tools/hia_current_composition_ordinary_binding.py":(56359,"fa5822a61c61e52df43679df2b989c42c7aafbab"),
"tests/test_hia_current_composition_ordinary_profile.py":(226260,"80f7fb02f2f02a3a7cc0e8fee192ae3295402735")}
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
held={}
def require(value,reason):
 if not value:raise ValueError(reason)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def blob(raw,kind="blob"):return hashlib.sha1(kind.encode()+b" "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
def read(path):
 require(path.is_absolute() and not any(p.is_symlink() for p in (path,*path.parents)),"noncanonical input")
 before=path.lstat();raw=path.read_bytes();after=path.lstat()
 stamp=lambda s:tuple(getattr(s,n)for n in FIELDS)
 require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and stamp(before)==stamp(after),"input identity changed")
 held[str(path)]=(stamp(before),pin(raw))
 return raw
def tree(rows):
 root={}
 for row in rows:
  parts=row["path"].split("/");node=root
  require(all(p not in ("",".","..") for p in parts),"unsafe tree path")
  for part in parts[:-1]:node=node.setdefault(part,{})
  require(parts[-1] not in node and row["mode"] in ("100644","100755"),"duplicate or unsupported tree entry")
  node[parts[-1]]=(row["mode"],row["sha"])
 def encode(node):
  entries=[]
  for name,value in node.items():
   directory=type(value)is dict
   mode,digest=("40000",encode(value)) if directory else value
   entries.append(((name+("/" if directory else "")).encode(),mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(digest)))
  return blob(b"".join(value for _,value in sorted(entries)),"tree")
 return encode(root)
report={"schema":"hepta.audit.current1913-normal-native-data.v1","passed":False,
"native_executed":False,"source_tests_executed":False,"registry_activated":False,
"current_physical_checkout_captured":False,"whole_cold_qualified":False,
"whole_native_delivery_qualified":False,"historical_qualification_transferred":False}
try:
 inputs={}
 for name,(size,digest)in PINS.items():
  raw=read(OLD/name);require(pin(raw)=={"bytes":size,"sha256":digest},"original byte pin: "+name);inputs[name]=raw
 native=json.loads(inputs["preparation/source-manifest.json"])
 normal=json.loads(inputs["preparation/report.json"])
 wire=inputs["preparation/source-manifest.hiasxm"]
 require(wire[:8]==b"HIASXM01" and struct.unpack_from("<3Q",wire,8)==(1913,1,0),"HIASXM header")
 files={};order=[];at=32
 for _ in range(1913):
  length,size=struct.unpack_from("<2Q",wire,at);at+=16
  digest=wire[at:at+32].hex();at+=32
  name=wire[at:at+length].decode("ascii");at+=length
  require(name not in files and name and all(p not in ("",".","..")for p in name.split("/")),"native path")
  files[name]={"bytes":size,"sha256":digest};order.append(name)
 require(at==len(wire) and order==sorted(order) and len(native)==1913
  and {n:p["sha256"]for n,p in files.items()}==native
  and canonical(native)==inputs["preparation/source-manifest.json"],"whole manifests differ")
 require(normal["source_manifest"]==pin(wire) and normal["source_count"]==1913
  and normal["source_bytes"]==sum(p["bytes"]for p in files.values())==350589660,"original binary/report relation")
 rows=json.loads(gzip.decompress(inputs["SOURCE_AFTER.json.gz"]))
 observed={r["path"]:r for r in rows}
 original_tree=tree({"path":r["path"],"mode":r["mode"],"sha":r["git_blob"]}for r in rows)
 require(len(rows)==len(observed)==11239 and sum(r["bytes"]for r in rows)==704286500
  and original_tree=="4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b","complete original prepared tree")
 old=json.loads(read(BASE/"bound-v7-ordered-restore/SOURCE_MANIFEST.json"))
 require(old["commit"]=="e6b15bd24a2ba2b39a778ab4417c83c8142a0188"
  and tree(old["entries"])=="424d584a6f5ae0bbe8d791f48902da3b5236bee0","exact predecessor tree")
 current={r["path"]:dict(r)for r in old["entries"]}
 for name,(size,digest)in CHANGES.items():
  raw=read(BASE/"bound-v8-normal-manifest/after"/name)
  require(len(raw)==size and blob(raw)==digest,"current changed source bytes")
  current[name]={"path":name,"mode":"100644","bytes":size,"sha":digest}
 require(len(current)==11244 and sum(r["bytes"]for r in current.values())==704615744
  and tree(current.values())=="b0e9e921387c6ee612286a8bc518955ce2d656e0","complete current tree")
 for name,expected in files.items():
  a,b=observed[name],current[name]
  require({k:a[k]for k in ("bytes","sha256")}==expected
   and (b["sha"],b["mode"],b["bytes"])==(a["git_blob"],a["mode"],a["bytes"]),"current native differs: "+name)
 changes=[]
 for name in sorted(set(observed)|set(current)):
  a,b=observed.get(name),current.get(name)
  if a is None or b is None or (a["git_blob"],a["mode"],a["bytes"])!=(b["sha"],b["mode"],b["bytes"]):
   require(name not in files,"changed native")
   changes.append({"path":name,"normal":a,"current":b})
 authority="docs/HIA_NATIVE_SOURCE_AUTHORITY.json";contract="docs/HIA_SELFHOST_CORE_SUPPORT.json"
 require(normal["source_authority"]==files[authority] and normal["native_contract"]==files[contract],"authority/contract relation")
 data={"schema":"hepta.audit.current1913-native-registry-partial-data.v1",
  "source_commit":"9029e1172bee41697bb856a20b7b763e3b18bd82",
  "source_tree":"b0e9e921387c6ee612286a8bc518955ce2d656e0",
  "normal_prepared_commit":"aa91273099b1b7e4b358d7e4e19bb2b3263753d3",
  "normal_prepared_tree":original_tree,"normal_report":pin(inputs["preparation/report.json"]),
  "manifest":pin(inputs["preparation/source-manifest.json"]),"binary_manifest":pin(wire),
  "normal_base_commit":normal["base_commit"],"authority":files[authority],
  "contract":files[contract],"native_files":files,"registry_active":False}
 data_raw=canonical(data);(ROOT/"NORMAL_NATIVE_DATA.json").write_bytes(data_raw)
 report.update(passed=True,source_commit=data["source_commit"],source_tree=data["source_tree"],
  normal_prepared_tree=original_tree,original_evidence_commit="89e53c08b0a8d448737a577cafcaa64cec15943d",
  native_files=1913,native_bytes=350589660,all_native_git_blobs_modes_sizes_equal_original=True,
  normal_registry_partial_data=pin(data_raw),changed_host_entries=changes,
  changed_host_entry_count=len(changes),source_count=11244,source_bytes=704615744,
  remaining_inputs=["matching successful cold/post/canonical five original supplier buffers",
    "all thirteen newly produced portable assets","fresh actual current C6 physical record"],
  scope="Complete fixed original data plus current Git object membership only; no physical current checkout or native qualification.")
except BaseException as error:
 report.update(passed=False,error=type(error).__name__+": "+str(error),traceback=traceback.format_exc())
finally:
 stable=True
 for name,(stamp,expected)in held.items():
  try:
   p=Path(name);s=p.lstat()
   stable=stable and tuple(getattr(s,n)for n in FIELDS)==stamp and pin(p.read_bytes())==expected
  except BaseException:stable=False
 report["inputs"]={n:{"physical":stamp,"pin":p}for n,(stamp,p)in held.items()}
 report["all_inputs_unchanged"]=stable;report["passed"]=report["passed"]and stable
 (ROOT/"RESULT.json").write_bytes(canonical(report))
print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if report["passed"]else 1)
