"""Read one immutable source72 original artifact, with original source/runner facts."""
from pathlib import Path,PurePosixPath
import ast,binascii,gzip,hashlib,io,json,re,stat,zipfile,zlib
H=Path(__file__).resolve().parent
I=H.parent/"normal11-attempt004-original-peer-001/BINDING_INVENTORY.json"
B=H.parent/"final-source-controls-001/bound"
NORMAL=H.parent/"final-source-normal61-001/unbound/observe_native_prepare.py"
HEAD="1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0";TREE="d505ded60ec6f80c10c2bd14a02e9a897db3c640"
RUNNER="2f882ba5a741d298079880c5495940ed1a1d2b58";RTREE="50bb7ceed37bf0f0c857738dc04e3f81d9f3e18e"
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def objhash(kind,b):return hashlib.sha1(kind.encode()+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def checkpin(b,e):assert all(pin(b)[k]==v for k,v in e.items())
def lit(t,name):
 return ast.literal_eval(next(n.value for n in ast.parse(t).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name))
def merkle(rows):
 root={}
 for p,r in rows.items():
  n=root;ps=p.split("/")
  for a in ps[:-1]:n=n.setdefault(a,{})
  assert ps[-1] not in n;n[ps[-1]]=(r["git_mode"],r["git_blob"])
 def walk(n):
  es=[]
  for k,v in n.items():
   m,s=("40000",walk(v)) if isinstance(v,dict) else v
   es.append((k.encode()+(b"/" if m=="40000" else b""),m.encode()+b" "+k.encode()+b"\0"+bytes.fromhex(s)))
  return objhash("tree",b"".join(x[1] for x in sorted(es)))
 return walk(root)
def unzip_gzip(b):
 d=zlib.decompressobj(31);raw=d.decompress(b)+d.flush();assert d.eof and not d.unused_data and not d.unconsumed_tail;return raw
archive=(H/"ORIGINAL.zip").read_bytes()
assert len(archive)==2076134 and pin(archive)["sha256"]=="fc16a13d33d14ceff1e3b804ede0d9f6033f022b53ccfe6cfec2bd9287c599d5"
run=json.loads((H/"RUN.json").read_bytes());jobs=json.loads((H/"JOBS.json").read_bytes());arts=json.loads((H/"ARTIFACTS.json").read_bytes())
assert run["id"]==49739069073 and run["head_sha"]==RUNNER and run["status"]=="completed" and run["conclusion"]=="success" and run["run_attempt"]==1
assert len(jobs["jobs"])==1;job=jobs["jobs"][0]
assert job["id"]==153223130199 and job["run_id"]==run["id"] and job["status"]=="completed" and job["conclusion"]=="success"
assert len(job["steps"])==11 and all(s["conclusion"]=="success" for s in job["steps"])
assert len(arts["artifacts"])==1;a=arts["artifacts"][0]
assert a["id"]==16970953789 and a["size_in_bytes"]==len(archive) and a["digest"]=="sha256:"+pin(archive)["sha256"]
assert a["workflow_run"]["id"]==run["id"] and a["workflow_run"]["head_sha"]==RUNNER and not a["expired"]
expected=lit(NORMAL.read_text(),"SOURCE_CONTROL_FILES");data={};members=[]
with zipfile.ZipFile(io.BytesIO(archive)) as z:
 infos=z.infolist();assert len(infos)==12 and len({x.filename for x in infos})==12 and {x.filename for x in infos}==set(expected)
 for info in infos:
  p=PurePosixPath(info.filename);assert not p.is_absolute() and ".." not in p.parts and str(p)==info.filename
  assert not info.is_dir() and not info.flag_bits&1 and ((info.external_attr>>16)&0o170000) in (0,stat.S_IFREG)
  b=z.read(info);assert len(b)==info.file_size and binascii.crc32(b)&0xffffffff==info.CRC
  data[info.filename]=b;members.append(dict(path=info.filename,**pin(b),crc32=info.CRC,zip_mode=info.external_attr>>16))
r=json.loads(data["RESULT.json"]);t=r["test"];inv=json.loads(I.read_bytes())
assert r["passed"] is True and r["source_only"] and r["source_unchanged"] and r["runner_unchanged"]
assert r["source_head"]==HEAD and r["source_tree"]==TREE and r["source_count"]==11353 and r["source_bytes"]==722521819
assert r["expected_tests"]==t["tests"]==72 and r["test_seconds"]==180 and r["cleanup_seconds"]==r["cleanup_escalation_seconds"]==3
assert t["returncode"]==0 and not t["timeout"] and t["group_terminal"] and t["echild"] and t["waitpid"] is None and t["skipped"]==0
assert all(r[k] is False for k in ("native_executed","native_construct_qualified","whole_cold_qualified","whole_native_delivery_qualified"))
assert r["all_test_selectors"]==[x["selector"] for x in inv["selectors"]]
for kind in ("stdout","stderr"):checkpin(data[kind+".bin"],t[kind])
stderr=data["stderr.bin"].decode()
assert re.findall(r"Ran (\d+) tests? in",stderr)==["72"] and re.search(r"\nOK\n?$",stderr)
passed=re.findall(r"^test_[^\n]* \(([^()\n]+)\) \.\.\. ok$",stderr,re.M)
wanted=[m["name"] for s in inv["selectors"] for m in s["methods"]]
assert len(passed)==len(set(passed))==72 and set(passed)==set(wanted)
assert r["source_before"]==r["source_after"] and r["runner_before"]==r["runner_after"]
rawmaps=[]
for label in ("SOURCE_BEFORE","SOURCE_AFTER"):
 comp=data[label+".json.gz"];raw=unzip_gzip(comp)
 checkpin(comp,r["source_before"]["map_gzip"]);checkpin(raw,r["source_before"]["map"])
 rows=json.loads(raw);assert len(rows)==11353 and sum(x["bytes"] for x in rows.values())==722521819
 for path,row in rows.items():
  assert row["nlink"]==1 and row["git_mode"] in ("100644","100755")
  assert row["mode"]==(0o755 if row["git_mode"]=="100755" else 0o644)
  assert isinstance(row["physical"],list) and len(row["physical"])==9
 assert merkle(rows)==TREE
 cr=data[label+".commit"];checkpin(cr,r["source_before"]["commit"])
 assert objhash("commit",cr)==HEAD and cr.startswith(("tree "+TREE+"\nparent ae7d172e194509b1a5e2dfe5dc20de14db4c236d\n").encode())
 rawmaps.append(raw)
assert rawmaps[0]==rawmaps[1] and data["SOURCE_BEFORE.commit"]==data["SOURCE_AFTER.commit"]
for label in ("RUNNER_BEFORE","RUNNER_AFTER"):
 rr=json.loads(data[label+".json"]);assert rr==r[label.lower()] and rr["head"]==RUNNER and rr["tree"]==RTREE
 for path,expected_pin in rr["files"].items():
  b=data["runner/"+path];checkpin(b,{k:expected_pin[k] for k in ("bytes","sha256","git_blob")})
  assert b==(B/("hia-current1913-source.yml" if path.startswith(".github/") else path)).read_bytes()
assert r["environment"]["trigger_head"]==RUNNER and str(r["environment"]["run_id"])==str(run["id"]) and r["environment"]["run_attempt"]=="1"
checkpin(data["HIA_NATIVE_SOURCE_AUTHORITY.json"],inv["native_authority"])
authority=json.loads(data["HIA_NATIVE_SOURCE_AUTHORITY.json"])["paths"];assert len(authority)==1914
current=json.loads(Path("/tmp/root-current-base-normal11-38b4-attempt004/SOURCE_AFTER.json").read_bytes())["files"]
prefix="/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source/"
assert {p:{k:x[k] for k in ("bytes","sha256","git_blob")} for p,x in rows.items()}=={
 p.removeprefix(prefix):{k:x[k] for k in ("bytes","sha256","git_blob")} for p,x in current.items()}
pending=r["pending_native_contract"]
assert pending["source_inputs"]==1913 and pending["changed_actual_inputs"]==[] and pending["old_contract"]=={k:inv["native_contract"][k] for k in ("bytes","sha256")}
logs=(H/"JOB.log").read_text();json_lines=[]
for line in logs.splitlines():
 body=line.partition(" ")[2].strip()
 if body.startswith('{"all_test_selectors":'):json_lines.append(json.loads(body))
assert len(json_lines)==1 and json_lines[0]==r
dest=H/"members";assert not dest.exists();dest.mkdir(mode=0o700)
for path,b in data.items():
 target=dest/path;target.parent.mkdir(parents=True,exist_ok=True)
 target.write_bytes(b);target.chmod(0o400);assert target.read_bytes()==b
result=dict(schema="hepta.audit.source72-original-data-readback.v1",status="DATA_READBACK_AND_ORIGINAL_SOURCE_GATE_PASS",
 passed=True,source_gate_passed=True,source_head=HEAD,source_tree=TREE,runner=RUNNER,runner_tree=RTREE,
 run_id=run["id"],job_id=job["id"],artifact_id=a["id"],archive=pin(archive),members=members,
 source_files=len(rows),source_bytes=722521819,complete_original_maps_same=True,complete_git_merkle_equal=True,
 original_commit_hash_equal=True,complete_current_content_map_equal=True,method_count=72,skipped=0,
 test_seconds=t["seconds"],original_inner_budget=180,cleanup_seconds=3,kill_wait_seconds=3,
 actual_log_json_equals_result=True,log_and_result_are_distinct_serializations=True,
 source_gate_grants_native_qualification=False,project_imports=0,product_executions=0,whole_cold_qualified=False,
 reader=pin(Path(__file__).read_bytes()))
(H/"READBACK.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k!="members"},sort_keys=True))

