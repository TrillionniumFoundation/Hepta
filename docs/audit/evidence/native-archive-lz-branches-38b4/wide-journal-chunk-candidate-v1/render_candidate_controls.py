"""Normal source authoring and bounded data controls; no native process calls."""
from pathlib import Path
import ast,difflib,gzip,hashlib,importlib.util,json,struct,sys,time
ROOT=Path(__file__).resolve().parent
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def main():
 start=time.monotonic();ref=ROOT/"reference";sys.path.insert(0,str(ref))
 from tools import generate_hia_cold_qualification_driver as a
 hp=ROOT/"candidate/tools/hia_cold_wide_journal_chunks.py"
 spec=importlib.util.spec_from_file_location("candidate_wide_chunks",hp);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 old=(ROOT/"original-policy.py.txt").read_text();new=m.widen_journal_chunks(old)
 assert new==(ROOT/"candidate-policy.py.txt").read_text() and m.original_source(new)==old
 rejected=[]
 for label,value in [("truncated",old[:-1]),("old_count_changed",old.replace("count = minimum(16384, remaining)","count = minimum(16383, remaining)",1)),("original_validator_changed",old.replace("encoded > 65536","encoded > 65535",1)),("entry_guard_changed",old.replace("length(w) != 4194304","length(w) != 4194303",1)),("repeated_application",new)]:
  try:m.widen_journal_chunks(value)
  except ValueError:rejected.append(label)
  else:raise AssertionError(label)
 ot=ast.parse(old);nt=ast.parse(new);of={n.name:ast.get_source_segment(old,n) for n in ot.body};nf={n.name:ast.get_source_segment(new,n) for n in nt.body}
 assert of.keys()==nf.keys()
 changed=[k for k in of if of[k]!=nf[k]];assert changed==["archive_count","raw_index_enabled"]
 diff="".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile="original-policy",tofile="candidate-policy"));(ROOT/"POLICY.diff").open("x").write(diff)
 doc=a.document(new,"cold_qualification_driver");hia=a.render_assembly(doc).encode()
 (ROOT/"candidate.hepta").open("xb").write(hia)
 core=(json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n").encode();(ROOT/"candidate.core.json").open("xb").write(core)
 olddoc=json.loads((ROOT/"original.core.json").read_text());changed_fields=[]
 def compare(a,b,path="$"):
  if type(a)!=type(b):raise AssertionError(path)
  if isinstance(a,dict):
   assert a.keys()==b.keys(),path
   for k in a:compare(a[k],b[k],path+"."+k)
  elif isinstance(a,list):
   assert len(a)==len(b),path
   for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+"["+str(i)+"]")
  elif a!=b:changed_fields.append({"path":path,"old":a,"new":b})
 compare(olddoc,doc);assert len(changed_fields)==2 and all(x["old"]==16384 and x["new"]==65504 for x in changed_fields)
 def word_load(w,at):
  assert 0<=at<=len(w)-8
  return struct.unpack_from("<Q",w,at)[0]
 def put(w,at,v):struct.pack_into("<Q",w,at,v);return 0
 env={"mutbuf":bytearray,"u64":int,"length":len,"minimum":min,"word_load":word_load,"put":put}
 exec(compile(ast.Module(body=[n for n in nt.body if n.name in changed],type_ignores=[]),"<two-private-size-functions>","exec"),env)
 w=bytearray(4194304)
 for size in range(64,65505):assert env["raw_index_enabled"](w,size)==0
 for size in (0,1,63,65505,65536,(1<<64)-1):assert env["raw_index_enabled"](w,size)==1
 assert env["raw_index_enabled"](bytearray(4194303),65504)==1
 w[700000+111]=1
 assert env["raw_index_enabled"](w,65504)==0
 w[700000+111]=0
 w[700000+65496]=1
 assert env["raw_index_enabled"](w,65504)==1
 w[700000+65496]=0
 partition_cases=0
 for remaining in (0,1,31,32,63,64,16383,16384,16385,32768,65503,65504,65505,(1<<64)-1):
  put(w,1501200,0);assert env["archive_count"](w,remaining)==min(remaining,65504)
  for index in range(8):
   put(w,1501200,1);put(w,1500264,50);put(w,1501208,index)
   ends=(0,1,49,50,51,20000,100000)
   for j,end in enumerate(ends):put(w,1501216+j*8,end)
   expected_index=next((j for j in range(index,7) if ends[j]>50),7)
   expected=min(remaining,65504,ends[expected_index]-50) if expected_index<7 else min(remaining,65504)
   assert env["archive_count"](w,remaining)==expected
   assert word_load(w,1501208)==expected_index;partition_cases+=1
 nfn=len(doc["functions"]);nblk=sum(len(f["blocks"]) for f in doc["functions"]);nops=sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"])
 assert nfn<=128 and nblk<=1536 and nops<=8192
 result={"schema":"hepta.audit.private-wide-chunk-source-controls.v1","source_head":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0","status":"SOURCE_CANDIDATE_CONTROLS_PASS","baseline_hia_fully_reproduced_previously":json.loads((ROOT/"BASELINE.json").read_text())["hia"],"candidate_policy":pin(new.encode()),"candidate_hia":pin(hia),"candidate_core":pin(core),"helper":pin(hp.read_bytes()),"changed_functions":changed,"unchanged_function_bytes":len(of)-len(changed),"core_changed_fields":changed_fields,"rejected_different_source_controls":rejected,"all_65441_admitted_sample_sizes_checked":True,"sample_predicate_not_content_equality_demonstrated":True,"partition_boundary_cases":partition_cases,"functions":nfn,"blocks":nblk,"ops":nops,"native_calls":0,"external_assembler_calls":0,"product_source_modified":False,"performance_claimed":False,"whole_cold_qualified":False,"seconds":time.monotonic()-start}
 (ROOT/"SOURCE_CONTROLS.json").open("x").write(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
