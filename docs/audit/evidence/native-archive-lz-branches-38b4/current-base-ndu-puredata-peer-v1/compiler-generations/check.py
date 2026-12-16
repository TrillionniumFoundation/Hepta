import hashlib,json,os,pathlib,stat,time,zipfile,zlib
started=time.monotonic()
zip_path=pathlib.Path("/home/qq/hepta-audit-38b4/ndu-49727016006-readback2/original.zip")
out=pathlib.Path("/home/qq/hepta-audit-38b4/ndu-49727016006-compiler-generation-peer-native-v1")
ci="/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/product/"
def pairs(items):
 d={}
 for k,v in items:
  assert k not in d
  d[k]=v
 return d
def doc(raw):return json.loads(raw,object_pairs_hook=pairs)
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())
def short(raw):return {k:v for k,v in pin(raw).items() if k!="git_blob"}
def stamp(s):return tuple(getattr(s,k) for k in ("st_dev","st_ino","st_mode","st_nlink","st_size","st_mtime_ns","st_ctime_ns"))
fd=os.open(zip_path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
with os.fdopen(fd,"rb") as f:
 before=os.fstat(f.fileno());assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
 digest=hashlib.sha256()
 while True:
  b=f.read(1048576)
  if not b:break
  digest.update(b)
 assert before.st_size==71519110 and digest.hexdigest()=="fc45ee2aa9d3fb29ff7c8551124747a9b4a58b71310d4e22d3701bc54eb4c760"
 f.seek(0)
 with zipfile.ZipFile(f) as z:
  names=z.namelist();assert len(names)==len(set(names))==267
  members={}
  def read(name):
   info=z.getinfo(name);raw=z.read(name)
   assert len(raw)==info.file_size and (zlib.crc32(raw)&0xffffffff)==info.CRC
   members[name]=dict(path=name,**pin(raw),crc32=info.CRC,archive_mode=info.external_attr>>16)
   return raw
  rr=read("product/report.json");r=doc(rr)
  assert pin(rr)["git_blob"]=="42d618d1c076059d7e7837a33970c6497668b1b5" and len(rr)==219917
  assert r["passed"] is True and r["source_head"]=="47e6609d0df60ba7862f833e6908a290274ee57e" and r["source_tree"]=="281f06ed0551e0798d785901596a020c6d308e5c"
  mb=read("product/SOURCE_BEFORE.json");ma=read("product/SOURCE_AFTER.json")
  assert mb==ma and short(mb)=={k:r["source_before"][k] for k in ("bytes","sha256")}
  sm=doc(mb);sr={x["path"]:x for x in sm["files"]}
  assert len(sr)==len(sm["files"])==11348 and not sm["errors"]
  ss=sr["examples/hia_bootstrap/selfhost.hepta"]
  assert ss["bytes"]==477114 and ss["sha256"]=="07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f"
  assert ss["git_blob"]==ss["expected_git_blob"]=="939ff2b759465793faab3d48725ef51a84fb9028"
  assert sr["tools/build_hia_current_base_ndu.py"]["git_blob"]=="e70f47ac2a257fb8febb27ee6c9640bc1ff6de4e"
  br=read("product/compiler-bootstrap/report.json");boot=doc(br)
  assert short(br)==r["independent_seed_report"] and len(boot["invocations"])==r["independent_seed_invocations"]==11
  prev_name="product/compiler-bootstrap/products/B0.flat";prev=read(prev_name)
  assert len(prev)==586454 and pin(prev)["sha256"]=="48c10f53f1fe0dacf1e75920f72bf1af95f3bbd25e38a56507337b315815644c"
  receipts={x["label"]:x["receipt"] for x in r["compile_receipts"]}
  assert len(receipts)==len(r["compile_receipts"])==5
  rows=[];images=[];inputs=[];outputs=[]
  for i,fill in ((1,0),(2,90),(3,0)):
   label="B"+str(i);stem="product/"+label
   image=read(stem+".image.bin");source=read(stem+".input.bin");output=read(stem+".output.bin")
   qr=read(stem+".request.json");q=doc(qr)
   cr=read(stem+".receipt.json");c=doc(cr)
   stdout=read(stem+".stdout.log");stderr=read(stem+".stderr.log");n=doc(stdout)
   assert stderr==b"" and c==receipts[label]
   expected={"format":"flat-x86-64","image":ci+prev_name.removeprefix("product/"),"image_sha256":pin(prev)["sha256"],
    "source":ci+label+".input.bin","source_sha256":pin(source)["sha256"],"capacity":1048576,
    "workspace_size":1048576,"workspace_fill":fill,"output":ci+label+".output.bin"}
   assert q==expected and qr==(json.dumps(q,sort_keys=True)+"\n").encode()
   assert cr==(json.dumps(c,sort_keys=True,indent=2)+"\n").encode()
   augmented=dict(n,case=label,input_sha256=pin(source)["sha256"],input_bytes=len(source),
    artifact_sha256=pin(prev)["sha256"],format="flat-x86-64",
    runner_sha256="6d13ae6885f6bb3f6197b319083f86ecc9018e71a998ebfa23eef3d97ded3f9f",
    wall_elapsed_ns=c["wall_elapsed_ns"],produced_image=ci+label+".image.bin",
    produced_bytes=len(image),produced_sha256=pin(image)["sha256"])
   assert augmented==c and n["status"]=="returned" and n["abi_status"]==0 and n["source_unchanged"] is True
   assert n["forbidden_compiler_modules_loaded"]==[]
   assert n["image_sha256"]==pin(prev)["sha256"] and n["source_sha256"]==pin(source)["sha256"]
   assert n["output_sha256"]==pin(output)["sha256"]
   assert n["core_u32"]==n["result_u64"]==len(image)==650214 and n["return_encoding"]=="zero-extended-u32"
   assert len(output)==1048576 and output[:len(image)]==image
   assert n["limits"]==dict(address_bytes=268435456,core_dumpable=False,cpu_seconds=10,
    output_capacity=1048576,stack_bytes=8388608,workspace_bytes=1048576)
   assert 0<=n["native_elapsed_ns"]<=c["wall_elapsed_ns"]<20000000000
   assert [n["workspace_header"][k] for k in ("56","64","80","112")]==[650214,127,1526,8183]
   assert pin(source)["git_blob"]==ss["git_blob"] and short(source)=={k:ss[k] for k in ("bytes","sha256")}
   assert short(image)==r["compiler_generations"][i-1]==r["compiler"]
   rows.append(dict(ordinal=i,image_member=stem+".image.bin",image=pin(image),producer_member=prev_name,
    producer=pin(prev),source_member=stem+".input.bin",source=pin(source),full_output_member=stem+".output.bin",
    full_output=pin(output),workspace_fill=fill,actual_receipt_file_equals_report_row=True,
    actual_stdout_plus_original_metadata_equals_receipt=True,output_prefix_exactly_image=True,
    native_elapsed_ns=n["native_elapsed_ns"],wall_elapsed_ns=c["wall_elapsed_ns"]))
   images.append(image);inputs.append(source);outputs.append(output);prev_name,prev=stem+".image.bin",image
  assert len(r["compiler_generations"])==3 and images[0]==images[1]==images[2]
  assert inputs[0]==inputs[1]==inputs[2] and outputs[0]==outputs[1]==outputs[2]
  calls_raw=read("product/native-calls.json");rank_raw=read("product/successor-contract.json")
  assert len(doc(calls_raw))==205 and short(rank_raw)==r["successor_contract"]
 after=os.fstat(f.fileno());assert stamp(before)==stamp(after)==stamp(zip_path.lstat())
result=dict(schema="hia-current-base-ndu-three-generation-original-readback-v1",
 status="THREE_ACTUAL_COMPILER_GENERATIONS_FULL_BYTES_PASS",run_id=49727016006,job_id=153183875840,
 artifact_id=16965663178,zip=dict(bytes=71519110,sha256=digest.hexdigest()),
 original_report=pin(rr),independent_seed_report=pin(br),independent_seed_calls=11,
 source_head=r["source_head"],source_tree=r["source_tree"],source_map=pin(mb),generations=rows,
 three_complete_images_equal=True,three_complete_inputs_equal=True,three_complete_full_outputs_equal=True,
 current_source_pin=ss,all_selected_original_members=list(members.values()),
 selector_binding_inputs=dict(report_expanded=short(rr),calls_expanded=short(calls_raw),rank=short(rank_raw),
  source_head=r["source_head"],source_tree=r["source_tree"],source_base=r["source_base"],
  source_map=short(mb),source_files=len(sr),captured_inputs=len(r["captured_inputs"]),root_receipt=r["root_receipt"]),
 original_zip_unchanged_during_this_read=True,
 scope="Read-only original CI files and receipts; no project import or target image execution.",
 native_executed=False,project_imported=False,seconds=time.monotonic()-started)
out.mkdir(mode=0o700,parents=False,exist_ok=False)
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
fd=os.open(out/"READBACK.json",os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,"wb") as f:f.write(raw)
print(json.dumps(dict(status=result["status"],result=str(out/"READBACK.json"),result_pin=pin(raw),
 generations=[{k:g[k] for k in ("ordinal","image_member","image","producer_member","workspace_fill")} for g in rows],
 members_read=len(members),seconds=result["seconds"],native_executed=False,project_imported=False),sort_keys=True))
