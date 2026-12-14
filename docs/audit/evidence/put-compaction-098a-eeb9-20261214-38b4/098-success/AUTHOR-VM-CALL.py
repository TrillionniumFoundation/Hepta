from __future__ import annotations
import ast, hashlib, json, os, pathlib, sys, time, traceback, unittest
from copy import deepcopy

ROOT=pathlib.Path.cwd().resolve()
OUT=pathlib.Path(sys.argv[1]).resolve()
BASE=pathlib.Path(sys.argv[2]).resolve()
MASK=(1<<64)-1
MAX_STEPS=4_000_000
MAX_HEAP=16<<20
MAX_DEPTH=128
def rawpin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def canonical(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def save(name,v):
 raw=canonical(v);(OUT/name).write_bytes(raw);return dict(path=str(OUT/name),**rawpin(raw))
R={"schema":"hepta.audit.selfhost-put-compaction-core-vm.v1","status":"HOLD",
   "source_commit":"098aade8bc17e7a953576919fcf088e0116ed3a0",
   "baseline_commit":"acac3d05dead7fa667df9afe1fadc14b51b3112a",
   "native_executed":False,"worker_executed":False,"generated_assets_written":False,
   "arbitrary_step_budget_equivalence_claimed":False,"vm_limits":{"max_steps":MAX_STEPS,"max_heap_bytes":MAX_HEAP,"max_call_depth":MAX_DEPTH},
   "started_ns":time.monotonic_ns()}
OBS=[]
try:
 selectors=sorted(k for k in os.environ if k.startswith("HEPTA_HIA_") and (k.endswith("_MANIFEST") or k.endswith("_BUNDLE")))
 R["inherited_native_selector_keys"]=selectors
 assert not selectors,"explicit native selection is outside this source/VM gate"
 from hepta import hia_default_native_pin, hia_default_native
 assert hia_default_native_pin.RELEASE_PIN is None
 assert hia_default_native._capture_package() is None
 from tools import generate_hia_selfhost as g
 from tools import hia_selfhost_limits as limits
 from hepta.hia_program import verify_program
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View, _underlying
 from hepta.hia_program_runtime_prepared import prepare_runtime_program
 for mod,rel in ((g,"tools/generate_hia_selfhost.py"),(limits,"tools/hia_selfhost_limits.py")):
  assert pathlib.Path(mod.__file__).resolve()==ROOT/rel
 t=time.monotonic_ns()
 doc,names=g.document()
 per=[{"name":f["name"],"author_name":next(k for k,v in names.items() if v==f["name"]),"blocks":len(f["blocks"]),"ops":sum(len(b["ops"]) for b in f["blocks"])} for f in doc["functions"]]
 counts={"functions":len(doc["functions"]),"blocks":sum(x["blocks"] for x in per),"ops":sum(x["ops"] for x in per)}
 cap={"functions":limits.MAX_FUNCTIONS,"blocks":limits.MAX_BLOCKS,"ops":limits.MAX_INSTRUCTIONS}
 assert cap=={"functions":128,"blocks":1536,"ops":8192}
 document=canonical(doc);(OUT/"NORMAL-DOCUMENT.json").write_bytes(document)
 rendered=g.render_assembly(doc).encode();(OUT/"NORMAL-AUTHORED.hepta").write_bytes(rendered)
 checked=verify_program(doc)
 assert assemble_program(rendered).canonical_bytes==checked.canonical_bytes
 R["normal_author"]={"counts":counts,"original_limits":cap,"all_counts_within_limits":all(counts[k]<=cap[k] for k in cap),
   "document":rawpin(document),"rendered":rawpin(rendered),"per_function":per,"normal_verify_and_roundtrip":True,"elapsed_ns":time.monotonic_ns()-t}
 if not R["normal_author"]["all_counts_within_limits"]:raise ValueError("normal authored compiler exceeds original limits")
 oldraw=(BASE/"NORMAL-DOCUMENT.json").read_bytes()
 assert rawpin(oldraw)=={"bytes":1192120,"sha256":"114d0848ba69fc948a2da2b32a430eb20ea74abb058049d42f0c1448fc86c7bb"}
 oldreport_raw=(BASE/"AUTHOR-RESULT.json").read_bytes()
 assert rawpin(oldreport_raw)=={"bytes":9446,"sha256":"9a75a6e809f9d7d85f3ccd96b111971c9d59bab89b1e5861961dcb901fb216cd"}
 oldreport=json.loads(oldreport_raw)
 assert oldreport["source_commit"]==R["baseline_commit"] and oldreport["status"]=="HOLD"
 old=json.loads(oldraw)
 original_names={f["author_name"]:f["name"] for f in oldreport["per_function"]}
 assert names==original_names
 assert [f["name"] for f in doc["functions"]]==[f["name"] for f in old["functions"]]
 oldchecked=verify_program(old)
 programs=(prepare_runtime_program(oldchecked),prepare_runtime_program(checked))
 R["baseline"]={"path":str(BASE/"NORMAL-DOCUMENT.json"),**rawpin(oldraw),"original_status":"HOLD_OVER_SOURCE_OP_LIMIT",
    "original_verified_core_only":True,"regenerated":False,"function_order_unchanged":True}

 class TracingMachine(_Machine):
  def __init__(self,*args):
   super().__init__(*args);self.memory_events=[]
   assert self.scalar_reference is None
   assert self.package_scalar_reference() is None
  def operation(self,ins,env,depth):
   opcode=ins["op"]
   if opcode not in ("buffer.store","buffer.store.u64.le"):
    return super().operation(ins,env,depth)
   args=[env[n] for n in ins["args"]]
   owner=_underlying(args[0]);index=args[1];value=args[2]
   row={"owner":owner.ident,"opcode":opcode,"index":index,"value":value,"before":bytes(owner.data).hex()}
   try:
    result=super().operation(ins,env,depth);row["status"]="stored";return result
   except HIAProgramTrap as exc:
    row.update(status="trapped",code=exc.code,message=str(exc));raise
   finally:
    row["after"]=bytes(owner.data).hex();self.memory_events.append(row)
 def invoke(program,name,buffers,scalars):
  owners=[_Owner(i+1,bytearray(b)) for i,b in enumerate(buffers)]
  args=[_View(o,True) for o in owners]+list(scalars)
  machine=TracingMachine(program,MAX_STEPS,MAX_HEAP,None,MAX_DEPTH)
  try:outcome={"status":"returned","values":machine.invoke(machine.functions[names[name]],args)}
  except HIAProgramTrap as exc:outcome={"status":"trapped","type":type(exc).__name__,"code":exc.code,"message":str(exc)}
  raw_events=machine.memory_events
  writes=[];fault=None
  for row in raw_events:
   if row["status"]=="trapped":
    assert fault is None
    fault={k:row[k] for k in ("owner","opcode","index","value","code","message")}
   elif row["opcode"]=="buffer.store":
    writes.append([row["owner"],row["index"],row["value"]])
   else:
    writes.extend([row["owner"],row["index"]+i,(row["value"]>>(8*i))&255] for i in range(8))
  return {"outcome":outcome,"buffers":[bytes(o.data).hex() for o in owners],
    "resources":machine.resources(),"writes":writes,"first_fault":fault,"raw_memory_events":raw_events,"steps":machine.steps}
 def semantic(row):return {k:row[k] for k in ("outcome","buffers","resources","writes","first_fault")}
 def compare(label,oldname,newname,buffers,oldscalars,newscalars):
  before=invoke(programs[0],oldname,buffers,oldscalars);after=invoke(programs[1],newname,buffers,newscalars)
  row={"case":label,"inputs":{"buffers":[b.hex() for b in buffers],"old_scalars":list(oldscalars),"new_scalars":list(newscalars)},
       "old":before,"new":after}
  OBS.append(row)
  assert semantic(before)==semantic(after),label
  return after
 values=(0,1,0x0123456789ABCDEF,0x0102030405060708,0x8000000000000000,0xFFFFFFFF,0x100000003,MASK)
 put_count=0;tails=set();fit_count=0;fault_count=0
 for n in (*range(18),24,32,65):
  raw=bytes((i*29+17)&255 for i in range(n))
  offsets=sorted({*range(min(n+2,20)),max(0,n-8),max(0,n-7),n,n+1,1<<32,(1<<32)+1,(1<<63)+1,MASK})
  for at in offsets:
   for value in values:
    label={"family":"put","length":n,"offset":at,"value":value}
    result=compare(label,"put","put",(raw,),(at,value),(at,value))
    available=min(8,max(0,n-at))
    expected=bytearray(raw)
    if available:expected[at:at+available]=value.to_bytes(8,"little")[:available]
    assert result["buffers"]==[expected.hex()]
    assert result["writes"]==[[1,at+i,(value>>(8*i))&255] for i in range(available)]
    if available==8:
     assert result["outcome"]=={"status":"returned","values":[0]} and result["first_fault"] is None
     fit_count+=1
    else:
     assert result["outcome"]["status"]=="trapped" and result["outcome"]["code"]=="bounds"
     assert result["first_fault"]["opcode"]=="buffer.store" and result["first_fault"]["index"]==at+available
     assert result["first_fault"]["value"]==(value>>(available*8))&255
     fault_count+=1
     if at<=n:tails.add(n-at)
    put_count+=1
 assert set(range(8))<=tails
 R["put_controls"]={"cases":put_count,"full_words":fit_count,"traps":fault_count,"partial_tail_sizes":sorted(x for x in tails if x<8),
  "full_buffer_and_ordered_prefix_equal":True,"first_fault_equal":True,"full_u64_offsets":True,
  "steps_equal_claimed":False,"steps_old_range":[min(x["old"]["steps"] for x in OBS),max(x["old"]["steps"] for x in OBS)],
  "steps_new_range":[min(x["new"]["steps"] for x in OBS),max(x["new"]["steps"] for x in OBS)]}

 callsites=json.loads((OUT/"PUBLIC-INPUT.json").read_bytes())["inverse"]["existing_wrapper_replacements"]
 assert len(callsites)==13
 emit_count=0
 for site in callsites:
  import re
  match=re.search(r"emit_bytes\(o, w, (\d+), ([48])\)",site["old"]);assert match
  value,width=map(int,match.groups())
  for phase in (0,1,2):
   for n in (0,width-1,width,width+1):
    for cursor in sorted({0,1,n,n+1,0xFFFFFFFF}):
     output=bytes((i*13+71)&255 for i in range(n))
     workspace=bytearray(128);workspace[48:56]=phase.to_bytes(8,"little");workspace[56:64]=cursor.to_bytes(8,"little")
     label={"family":"emit-wrapper","source":site["source"],"width":width,"value":value,"phase":phase,"length":n,"cursor":cursor}
     result=compare(label,"emit_bytes","emit"+str(width),(output,bytes(workspace)),(value,width),(value,))
     expected_output=bytearray(output);expected_workspace=bytearray(workspace)
     successful=min(width,max(0,n-cursor)) if phase==2 else 0
     if successful:expected_output[cursor:cursor+successful]=value.to_bytes(8,"little")[:successful]
     delta=width if phase==1 else successful if phase==2 else 0
     if delta:expected_workspace[56:60]=((cursor+delta)&0xFFFFFFFF).to_bytes(4,"little")
     assert result["buffers"]==[expected_output.hex(),expected_workspace.hex()]
     if phase!=2 or successful==width:
      assert result["outcome"]=={"status":"returned","values":[0]}
     else:
      assert result["outcome"]["status"]=="trapped" and result["outcome"]["code"]=="bounds"
      assert result["first_fault"]["owner"]==1 and result["first_fault"]["index"]==cursor+successful
     emit_count+=1
 R["emit_controls"]={"literal_callsites":13,"cases":emit_count,"widths":[4,8],"phases":[0,1,2],
   "complete_output_and_workspace_equal":True,"ordered_memory_effects_and_first_fault_equal":True,"steps_equal_claimed":False}
 R["observations"]=save("CORE-VM-OBSERVATIONS.json",OBS)
 suite_names=[
 "tests.test_hia_word_memory.WordMemoryTests.test_exact_bytes_orders_alignment_and_full_u64_values",
 "tests.test_hia_word_memory.WordMemoryTests.test_bounds_keep_all_offset_bits_and_trap_before_return",
 "tests.test_hia_word_memory.WordMemoryTests.test_failing_vm_store_retains_every_byte_and_load_accepts_readonly",
 "tests.test_hia_word_memory.WordMemoryTests.test_version_types_effects_attributes_and_loan_guards",
 ]
 suite=unittest.TestLoader().loadTestsFromNames(suite_names)
 assert suite.countTestCases()==4
 with (OUT/"word-memory-unittest.stderr").open("w") as stream:
  started=time.monotonic_ns();testresult=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 R["existing_word_controls"]={"methods":suite_names,"tests_run":testresult.testsRun,"failures":len(testresult.failures),
   "errors":len(testresult.errors),"skips":len(testresult.skipped),"elapsed_ns":time.monotonic_ns()-started,
   "stderr":dict(path=str(OUT/"word-memory-unittest.stderr"),**rawpin((OUT/"word-memory-unittest.stderr").read_bytes()))}
 assert testresult.wasSuccessful() and testresult.testsRun==4 and not testresult.skipped
 assert hia_default_native._capture_package() is None
 R["status"]="NORMAL_AUTHOR_AND_FINITE_CORE_VM_PASS"
except BaseException as exc:
 R["error"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
 if OBS:R["observations"]=save("CORE-VM-OBSERVATIONS.json",OBS)
finally:
 R["elapsed_ns"]=time.monotonic_ns()-R["started_ns"]
 resultpin=save("AUTHOR-VM-RESULT.json",R)
 print(json.dumps({"status":R["status"],"normal_author":R.get("normal_author",{}).get("counts"),
    "put_cases":R.get("put_controls",{}).get("cases"),"emit_cases":R.get("emit_controls",{}).get("cases"),"result":resultpin},sort_keys=True),flush=True)
raise SystemExit(0 if R["status"]=="NORMAL_AUTHOR_AND_FINITE_CORE_VM_PASS" else 1)
