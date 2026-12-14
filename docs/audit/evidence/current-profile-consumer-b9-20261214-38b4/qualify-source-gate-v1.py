import os,sys,json,hashlib,subprocess,time,signal,traceback,re,stat
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{31})
root=Path("/home/qq/hia-audit-38b4-20261213/current-profile-consumer-b9-38b4")
repo=root/"Hepta";out=root/"source-gate-v1"
assert not out.exists()
out.mkdir(mode=0o700)
tmp=out/"tmp";tmp.mkdir(mode=0o700);os.environ["TMPDIR"]=str(tmp)
probe=tmp/"owned-probe";probe_raw=bytes(range(256))*4096
with probe.open("xb") as stream:
 stream.write(probe_raw);stream.flush();os.fsync(stream.fileno())
assert probe.read_bytes()==probe_raw;probe.unlink()
(out/"DRIVER.py").write_bytes(Path(__file__).read_bytes())
start=time.monotonic();deadline=start+900
result={"schema":"hepta.audit.current-c6-consumer-source-gate.v1","passed":False,"native_calls":0,
 "budget_seconds":900,"cleanup_seconds":3,"commands":[],"environment":{"TMPDIR":str(tmp)},
 "private_tmp_probe_bytes":len(probe_raw),"private_tmp_probe_sha256":hashlib.sha256(probe_raw).hexdigest(),
 "ordinary_entry_qualified":False,"producer_qualification_transferred":False,
 "prior_b7_ordinary_result":{"passed":False,"sha256":"1eea75d18c1225d554cfcde3625445070a132b7bda58f327727f7fa94d4ac04a"},
 "supervision":"Original internal 900+3 source gate, durable process, supplemental outer 930-second timeout; CPU31/nice10."}
def canonical(value):return(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
def pin(raw):return{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def git(*argv):return subprocess.check_output(["git","-C",str(repo),*argv],text=True).strip()
def snap():
 rows={}
 for name in subprocess.check_output(["git","-C",str(repo),"ls-files","-z"]).split(b"\0"):
  if not name:continue
  p=repo/name.decode();s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
  rows[name.decode()]=hashlib.sha256(p.read_bytes()).hexdigest()
 return rows
def group_gone(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 return False
def run(argv,label):
 remain=deadline-time.monotonic();assert remain>0,"original source deadline exhausted"
 begun=time.monotonic();p=subprocess.Popen(argv,cwd=repo,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 timed=False
 try:stdout,stderr=p.communicate(timeout=remain)
 except subprocess.TimeoutExpired:
  timed=True;os.killpg(p.pid,signal.SIGTERM)
  try:stdout,stderr=p.communicate(timeout=3)
  except subprocess.TimeoutExpired:
   os.killpg(p.pid,signal.SIGKILL);stdout,stderr=p.communicate()
 (out/(label+".stdout")).write_bytes(stdout);(out/(label+".stderr")).write_bytes(stderr)
 row={"argv":argv,"returncode":p.returncode,"timed_out":timed,"elapsed_seconds":time.monotonic()-begun,
  "terminal":p.poll() is not None,"process_group_terminal":group_gone(p.pid),"stdout":pin(stdout),"stderr":pin(stderr)}
 result["commands"].append(row)
 (out/"PROGRESS.json").write_bytes(canonical(result))
 assert p.returncode==0 and not timed and row["process_group_terminal"],row
 return stdout,stderr
before=None
try:
 assert git("rev-parse","HEAD")=="a6f51265b222ef9491b5ef9b222d742d8ead0b91"
 assert git("write-tree")=="d4a176441f08e2c43fc72a2a1528338b941b0573"
 assert not git("diff","--name-only") and not git("ls-files","--others","--exclude-standard")
 expected=json.loads((root/"source-prepare-v1/SOURCE_SHA256.json").read_bytes())
 before=snap();assert before==expected and len(before)==11027
 assert pin(canonical(before))["sha256"]=="6234cd935934111b128b4f876d01711d1ad281d28c5a77f022cde1461f62e352"
 (out/"SOURCE_BEFORE.json").write_bytes(canonical(before))
 result.update(base_head=git("rev-parse","HEAD"),base_tree=git("rev-parse","HEAD^{tree}"),
  candidate_tree=git("write-tree"),source_files=len(before),source_map=pin(canonical(before)),
  candidate_paths=sorted(git("diff","--cached","--name-only").splitlines()))
 assert result["candidate_paths"]==sorted((
  "tools/hia_current_constructor_physical_evidence.py",
  "docs/hia_current_constructor_prepare_evidence/physical-manifest.json",
  "docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz"))
 run(["/usr/bin/python3","-I","-B","tools/generate_hia_current_prepare_c6_source_history.py",
  "--predecessors","/home/qq/hia-audit-38b4-20261213/cfa0-ordinary-prepare-38b4/source-history-preimages-v1","--check"],"1-history")
 run(["/usr/bin/python3","-I","-B","tools/generate_hia_selfhost_contract.py","--check"],"2-contract")
 stdout,stderr=run(["/usr/bin/python3","-B","tools/run_hia_unittest_gate.py",
  "tests.test_hia_current_publication_root_ordinary","tests.test_hia_current_constructor_preparation"],"3-unittest")
 text=stderr.decode();match=re.search(r"Ran (\d+) tests?",text)
 assert match and int(match.group(1))==91 and re.search(r"\nOK\s*$",text) and "skipped=" not in text
 result["unit_tests"]=91;result["skipped"]=0
 after=snap();assert after==before
 assert git("write-tree")==result["candidate_tree"] and not git("diff","--name-only") and not git("ls-files","--others","--exclude-standard")
 (out/"SOURCE_AFTER.json").write_bytes(canonical(after));assert time.monotonic()<deadline
 result.update(passed=True,all_source_unchanged=True,source=str(repo))
except BaseException:
 result["failure"]=traceback.format_exc()
 raise
finally:
 if before is not None:
  try:
   after=snap();result["all_source_unchanged"]=after==before
   (out/"SOURCE_AFTER.json").write_bytes(canonical(after))
  except BaseException:result["after_error"]=traceback.format_exc()
 result["elapsed_seconds"]=time.monotonic()-start
 (out/"RESULT.json").write_bytes(canonical(result))
 print(json.dumps(result,sort_keys=True),flush=True)
