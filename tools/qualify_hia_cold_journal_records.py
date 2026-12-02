"""Finite native differential qualification of one-record journal packing.

Run against the retained 9a source fixture. Rebuild both policies and the SHA
companion with the four admitted original native seeds; do not use the target
compiler. Every actual plan node executes independently. Compare the complete
logical journal, original refusal controls, new range/callback controls, and
record both orders of timings. This is not whole-cold qualification.
"""
from pathlib import Path
from hashlib import sha256
import argparse, ast, ctypes, fcntl, json, os, platform, random, statistics, struct, subprocess, sys, time, traceback
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
p.add_argument("--sha-flat",type=Path)
p.add_argument("--candidate-source",type=Path)
args=p.parse_args();root=args.source.resolve(strict=True);OUT=args.output.resolve()
OUT.mkdir(mode=0o700,parents=True,exist_ok=False);sys.path.insert(0,str(root))
from tools.hia_native_seed_test_support import NativeSeeds
from tools.generate_hia_cold_qualification_plan import Plan
from tools.generate_hia_cold_document import bulk_word_document
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.qualify_hia_cold_qualification_codec_lz import decode
from tools.hia_cold_qualification_journal import journal_records
import tools.generate_hia_cold_qualification_driver as author
BEFORE="        return archive_memory(s, o, w, 62000, 64, 1001)\n    if p == 1001:"
AFTER="        n = get(w, 1500032) * 8 + get(w, 1500040)\n        size = get(w, 1500208)\n        if n <= 16320:\n            copyw(w, 3162112, 62000, 64)\n            copyw(w, 3162176, 2097152, n)\n            if get(w, 1500016) != 5 and size <= 16320 - n:\n                if size == 0:\n                    return archive_memory(s, o, w, 3162112, 64 + n, 1004)\n                return reading(o, w, get(w, 1500200), 3162176 + n, size, 0, 1060)\n            return archive_memory(s, o, w, 3162112, 64 + n, 1002)\n        return archive_memory(s, o, w, 62000, 64, 1001)\n    if p == 1060:\n        n = get(w, 1500032) * 8 + get(w, 1500040)\n        return archive_memory(s, o, w, 3162112, 64 + n + get(w, 1500208), 1004)\n    if p == 1001:"
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
report={"schema":"hepta.hia.cold-journal-record-component-experiment.v1","passed":False,"whole_cold_qualified":False,"original_budgets_changed":False,"scope":"Independent native old/new driver construction and finite actual execution; logical journal bytes are exact; physical chunk boundaries may differ.","products":{},"groups":[]}
def save():
 (OUT/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
 print("JOURNAL_RECORD_PROGRESS",json.dumps({k:v for k,v in report.items() if k in ("passed","products","group_summary","error","native_callback_controls","merged_callback_controls")}),flush=True)
before_status=subprocess.check_output(["git","status","--porcelain"],cwd=root);assert before_status==b""
head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip()
assert head=="9a6f72e9eae278e6f04793a0cb772c1c375ee8e1"
report["source_head"]=head;report["host"]={"node":platform.node(),"machine":platform.machine(),"python":platform.python_version(),"loadavg":Path("/proc/loadavg").read_text()}
original_author=(root/"tools/generate_hia_cold_qualification_driver.py").read_text()
assert original_author.count(BEFORE)==1 and author.SOURCE.count(BEFORE)==1
report["original_author"]=pin(original_author.encode())
(OUT/"candidate-author.py").write_text(original_author.replace(BEFORE,AFTER))
seeds=NativeSeeds(root,root/"native/bootstrap/linux-x86_64/bin",OUT/"native-seeds")
def native_pack(image,raw):
 src=ctypes.create_string_buffer(raw);dst=ctypes.create_string_buffer(1<<20);work=ctypes.create_string_buffer(64)
 n=image._entry(src,len(raw),dst,len(dst),work,len(work));assert 0<n<len(dst),(n,len(raw))
 return dst.raw[:n]
def logical_journal(raw):
 at=0;logical=bytearray();chunks={};count=0;refs=0
 while at<len(raw):
  assert len(raw)-at>=32
  magic,size,payload,mode=struct.unpack_from("<8s3Q",raw,at);end=at+32+payload
  assert 0<size<=65504 and end<=len(raw)
  if magic==b"HIAQAZ03":
   assert payload==8 and mode==3
   target,=struct.unpack_from("<Q",raw,at+32);assert target in chunks and target<at
   value=chunks[target];assert len(value)==size;refs+=1
  else:
   assert magic in (b"HIAQAZ01",b"HIAQAZ02")
   value=decode(raw[at:end]);assert len(value)==size;chunks[at]=value
  logical+=value;at=end;count+=1
 assert at==len(raw)
 return bytes(logical),{"physical_chunks":count,"backrefs":refs}
def memfd(name,raw):
 fd=os.memfd_create(name,os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC)
 assert os.write(fd,raw)==len(raw);os.lseek(fd,0,0);fcntl.fcntl(fd,1033,15);return fd
roots={name:root/"native/bootstrap/linux-x86_64/bin"/name for name in ("hia-independent-subprocess","hia-cold-process-owner")}
def run(name,executable,plan,sample,expected_status=0):
 folder=OUT/name;folder.mkdir(mode=0o700);fds=[]
 try:
  directory=os.open(folder,os.O_RDONLY|os.O_DIRECTORY);fds.append(directory);imports=[]
  for alias,raw in [("fast",roots["hia-independent-subprocess"].read_bytes()),("cold",roots["hia-cold-process-owner"].read_bytes()),("sample",sample)]:
   fd=memfd(alias,raw);fds.append(fd);imports.append((alias,fd,raw))
  planraw=plan.pack();planfd=memfd("plan",planraw);fds.append(planfd)
  journal=folder/"evidence.hiaqj";jfd=os.open(journal,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);fds.append(jfd)
  request=struct.pack("<11Q",int.from_bytes(b"HIAQDR01","little"),os.getpid(),time.monotonic_ns()+180_000_000_000,directory,imports[0][1],imports[1][1],planfd,jfd,len(imports),len(planraw),len(plan.nodes))+sha256(planraw).digest()+bytes(8)
  for alias,fd,raw in imports:request+=struct.pack("<4Q",fd,len(raw),len(alias),0)+sha256(raw).digest()+alias.encode().ljust(128,b"\0")
  reqfd=memfd("request",request);fds.append(reqfd)
  began=time.perf_counter_ns()
  child=subprocess.run([str(executable)],stdin=reqfd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=fds,timeout=183,env={"PATH":"","LANG":"C","LC_ALL":"C"})
  elapsed=time.perf_counter_ns()-began
  (folder/"stdout.bin").write_bytes(child.stdout);(folder/"stderr.bin").write_bytes(child.stderr)
  physical=journal.read_bytes();logical,chunkrows=logical_journal(physical);records=journal_records(logical)
  row={"name":name,"executable":pin(executable.read_bytes()),"plan":pin(planraw),"nodes":len(plan.nodes),"record_count":len(records),"sample":pin(sample),"elapsed_ns":elapsed,"status":child.returncode,"physical":pin(physical),"logical":pin(logical),**chunkrows}
  assert child.returncode==expected_status and not child.stderr,(row,child.stderr.hex())
  if expected_status==0:
   assert len(child.stdout)==64 and child.stdout[:8]==b"HIAQOK01" and child.stdout[32:]==sha256(physical).digest()
   assert len(records)==len(plan.nodes) and all(r["failure"]==0 for r in records)
  else:assert child.stdout==b"" and len(records)==len(plan.nodes)-1 and all(r["failure"]==0 for r in records)
  print("NATIVE_DRIVER_RESULT",json.dumps(row),flush=True)
  return row,logical
 finally:
  for fd in reversed(fds):os.close(fd)
MASK=(1<<64)-1;PRIME=1099511628211;GUARD=bytes.fromhex("91d34a68")*8
try:
 if args.sha_flat is None:
  fallback=seeds.compile((root/"examples/hia_bootstrap/cold_sha256_stream.hepta").read_bytes(),"word")
  fast=seeds.compile((root/"examples/hia_bootstrap/cold_sha256_nonalias.hepta").read_bytes(),"cold-endian-shift")
  sha_packer=seeds.compile((root/"examples/hia_bootstrap/cold_sha256_alias_packer.hepta").read_bytes(),"word")
  sha_pack_image=NativeHiaJsonImage(sha_packer,sha256(sha_packer).hexdigest())
  sha_raw=native_pack(sha_pack_image,b"HIASHA01"+struct.pack("<2Q",len(fallback),len(fast))+fallback+fast)
 else:
  sha_raw=args.sha_flat.read_bytes()
 assert sha256(sha_raw).hexdigest()=="00fe20f3a3a23b619d4107c780e17e7c6fbfdbb499f4c76fccbbf4c8817a7991"
 report["sha_companion"]=pin(sha_raw);(OUT/"sha.flat").write_bytes(sha_raw)
 packer=seeds.compile((root/"examples/hia_bootstrap/cold_qualification_driver_packer.hepta").read_bytes(),"v1")
 packer_image=NativeHiaJsonImage(packer,sha256(packer).hexdigest());(OUT/"packer.flat").write_bytes(packer)
 policy_original=author.SOURCE;policies={};executables={}
 for tag in ("old","new"):
  author.SOURCE=policy_original if tag=="old" else policy_original.replace(BEFORE,AFTER)
  text=author.policy_source();raw=render_assembly(bulk_word_document(text,"cold_qualification_driver")).encode()
  if tag=="old":assert raw==(root/"examples/hia_bootstrap/cold_qualification_driver.hepta").read_bytes()
  elif args.candidate_source is not None:assert raw==(args.candidate_source/"examples/hia_bootstrap/cold_qualification_driver.hepta").read_bytes()
  (OUT/(tag+".hepta")).write_bytes(raw);(OUT/(tag+"-policy.py")).write_text(text)
  flat=seeds.compile(raw,"cold-bulk-word");policies[tag]=flat;(OUT/(tag+".flat")).write_bytes(flat)
  wire=b"HIAQDP01"+struct.pack("<2Q",len(flat),len(sha_raw))+flat+sha_raw
  image=native_pack(packer_image,wire);assert image[:4]==b"\x7fELF"
  executable=OUT/(tag+"-driver");executable.write_bytes(image);executable.chmod(0o500);executables[tag]=executable
  report["products"][tag]={"source":pin(raw),"policy":pin(flat),"executable":pin(image)}
  save()
 author.SOURCE=policy_original
 # Preserve all existing 13 native pre-encode integrity/refusal controls unchanged.
 NEW=OUT
 (OUT/"products").mkdir()
 (OUT/"products/cold_qualification_driver-bulk.flat").write_bytes(policies["new"])
 (OUT/"products/tmp-cold-sha256-flat").write_bytes(sha_raw)
 new_build={"current_root_derivations":{"hia-cold-qualification-driver":{"policy":pin(policies["new"]),"sha256_flat":pin(sha_raw)}}}
 original_control=(root/"tools/qualify_hia_cold_journal_preencode.py").read_text()
 report["retained_control_author"]=pin(original_control.encode())
 functions=[node for node in ast.parse(original_control).body if isinstance(node,ast.FunctionDef) and node.name in ("fingerprint","collide","uncompressed","native_policy_controls")]
 assert len(functions)==4
 exec(compile(ast.fix_missing_locations(ast.Module(body=functions,type_ignores=[])),"retained-native-preencode-controls","exec"),globals())
 report["native_callback_controls"]=native_policy_controls();assert len(report["native_callback_controls"])==13;save()
 # Exercise the new journal staging branch directly through real native callbacks.
 native_policy=NativeHiaJsonImage(policies["new"],sha256(policies["new"]).hexdigest())
 native_sha=NativeHiaJsonImage(sha_raw,sha256(sha_raw).hexdigest())
 callback_rows=[]
 for case,payload_size,result_size,opcode in [("zero",0,0,2),("small",31,63,2),("max-fit",8152,8168,2),("one-over",8153,8168,2),("payload-max",16320,0,2),("payload-over",16321,0,2),("short-read",31,63,2),("read-eintr",31,63,2),("read-error",31,63,2),("read-eof",31,63,2),("read-overflow",31,63,2),("process-unchanged",31,64,5)]:
  # nargs=0 is allowed for these direct callback states; 64+payload+result is explicit.
  payload=random.Random(301+payload_size).randbytes(payload_size);result=random.Random(719+result_size).randbytes(result_size)
  source_bytes=bytearray(320);struct.pack_into("<Q",source_bytes,56,9)
  source=ctypes.create_string_buffer(GUARD+source_bytes+GUARD);output=ctypes.create_string_buffer(GUARD+bytes(128)+GUARD)
  work=ctypes.create_string_buffer(GUARD+bytes(4194304)+GUARD);address=ctypes.addressof(work)+32
  def put(at,value):ctypes.memmove(address+at,struct.pack("<Q",value),8)
  def get(at):return struct.unpack("<Q",ctypes.string_at(address+at,8))[0]
  def store(at,value):ctypes.memmove(address+at,bytes(value),len(value))
  for at,value in [(0,1000),(144,7),(152,result_size),(1500008,0),(1500016,opcode),(1500024,1),(1500032,0),(1500040,payload_size),(1500048,4096)]:put(at,value)
  store(2097152,payload);store(3162080,GUARD);store(3178496,GUARD);reads=0;sha_calls=0;outcome=None
  expected=struct.pack("<8Q",int.from_bytes(b"HIAQJL01","little"),0,opcode,1,0,payload_size,result_size,0)+payload+result
  for step in range(2000):
   action=native_policy._entry(ctypes.byref(source,32),320,ctypes.byref(output,32),128,address,4194304)
   commands=struct.unpack("<16Q",output.raw[32:160])
   if action==4:continue
   if action==3:
    sha_calls+=1
    got=native_sha._entry(address+65536,commands[0],address+4096,32,address+4160,1184);put(8,got);continue
   assert action==1,(case,action,commands)
   op,fd,buffer,count,offset=commands[:5]
   if op==60:outcome={"exit_code":fd};break
   assert commands[7]==12
   if op==17:
    reads+=1;assert fd==7
    if case=="read-eintr" and reads==1:put(8,MASK-3);continue
    if case=="read-error":put(8,MASK-4);continue
    if case=="read-eof":put(8,0);continue
    if case=="read-overflow":put(8,count+1);continue
    value=result[offset:offset+count]
    if case=="short-read":value=value[:7]
    store(buffer,value);put(8,len(value));continue
   assert op==18 and fd==9 and offset==0,(case,commands)
   physical=ctypes.string_at(address+buffer,count);actual=decode(physical)
   merge=opcode!=5 and 64+payload_size+result_size<=16384
   assert actual==(expected if merge else expected[:64+payload_size] if payload_size<=16320 else expected[:64]),(case,len(actual),len(expected),merge)
   outcome={"merged":merge,"raw_bytes":len(actual),"physical_bytes":len(physical)};break
  assert outcome is not None,case
  if case in ("read-error","read-eof","read-overflow"):assert outcome=={"exit_code":74},(case,outcome)
  assert source.raw[:-1]==GUARD+source_bytes+GUARD
  assert work.raw[:32]==GUARD and work.raw[32+4194304:-1]==GUARD
  assert output.raw[:32]==GUARD and output.raw[160:-1]==GUARD
  assert ctypes.string_at(address+2097152,len(payload))==payload
  assert ctypes.string_at(address+3162080,32)==GUARD and ctypes.string_at(address+3178496,32)==GUARD
  callback_rows.append({"case":case,"reads":reads,"native_sha_calls":sha_calls,**outcome})
 report["merged_callback_controls"]=callback_rows;save()
 rng=random.Random(921771);sample=rng.randbytes(65536)
 plans={}
 plan=Plan();original=plan.imported("sample")
 for size in (0,1,7,8,15,31,32,63,64,65,127,128,255,256,511,512,1023,1024,4096,8135,8136,8137,8159,8160,8161,16231,16232,16233,16319,16320,16321,16383,16384,16385,32768,65504,65536):
  h=plan.slice(original,0,size);l=plan.length(h);plan.word(l,0,size);plan.drop(h,l)
 plan.drop(original);plans["boundaries"]=plan
 plan=Plan()
 for i in range(1024):
  h=plan.literal(struct.pack("<4Q",i,i*3,i^17,0));l=plan.length(h);plan.word(l,0,32);plan.drop(h,l)
 plans["small-unique"]=plan
 plan=Plan();original=plan.imported("sample")
 for i in range(1024):
  h=plan.slice(original,i%257,64);l=plan.length(h);plan.word(l,0,64);plan.drop(h,l)
 plan.drop(original);plans["small-repeat"]=plan
 plan=Plan();original=plan.imported("sample")
 for i in range(128):
  h=plan.slice(original,0,16320 if i%2 else 64);plan.drop(h)
 plan.drop(original);plans["mixed-large"]=plan
 plan=Plan();hs=[plan.literal(struct.pack("<Q",i)) for i in range(128)];h=plan.concat(*hs);l=plan.length(h);plan.word(l,0,1024);plan.drop(*hs);plan.drop(h,l);plans["maximum-argument-count"]=plan
 plan=Plan();a=plan.literal(b"same");b=plan.literal(b"diff");plan.compare(a,b);plans["expected-refusal"]=plan
 for group,plan in plans.items():
  repeats=3 if group in ("small-unique","small-repeat","mixed-large") else 1
  rows=[]
  for trial in range(repeats):
   pair={}
   for tag in (("old","new") if trial%2==0 else ("new","old")):
    row,logical=run(group+"-"+str(trial)+"-"+tag,executables[tag],plan,sample,expected_status=1 if group=="expected-refusal" else 0)
    rows.append(row);pair[tag]=logical
   assert pair["old"]==pair["new"],group
  report["groups"].append({"group":group,"rows":rows,"logical_bytes_identical":True})
  report["group_summary"]=[{"group":g["group"],"old_median_ns":statistics.median(r["elapsed_ns"] for r in g["rows"] if r["name"].endswith("-old")),"new_median_ns":statistics.median(r["elapsed_ns"] for r in g["rows"] if r["name"].endswith("-new")),"old_physical_bytes":g["rows"][0]["physical"]["bytes"],"new_physical_bytes":next(r["physical"]["bytes"] for r in g["rows"] if r["name"].endswith("-new"))} for g in report["groups"]];save()
 assert subprocess.check_output(["git","status","--porcelain"],cwd=root)==before_status
 seeds.save();report["source_unchanged"]=True;report["passed"]=True;save()
except BaseException:
 author.SOURCE=policy_original if "policy_original" in globals() else author.SOURCE
 report["error"]=traceback.format_exc();seeds.save();save();raise
