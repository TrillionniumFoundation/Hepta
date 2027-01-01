import base64,hashlib,io,json,re,stat,struct,time,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
START=time.monotonic()
def need(v,m):
 if not v: raise ValueError(m)
def sha(b): return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"duplicate JSON key");d[k]=v
 return d
def doc(b): return json.loads(b,object_pairs_hook=unique)
def tick(): need(time.monotonic()-START<180,"metadata review deadline")
def macho(b,wanted):
 need(len(b)>=32,"Mach-O header")
 magic,cpu,sub,ft,nc,sz,flags,reserved=struct.unpack_from("<8I",b)
 need(magic==0xfeedfacf and cpu==0x100000c and ft==wanted and 0<nc<256 and 32+sz<=len(b),"Mach-O64 ARM64")
 p=32;sects=[];segments=[];symtab=None
 for _ in range(nc):
  need(p+8<=32+sz,"load command bound");cmd,n=struct.unpack_from("<II",b,p)
  need(n>=8 and p+n<=32+sz,"load command size")
  if cmd==0x19:
   need(n>=72,"segment64");name=b[p+8:p+24].split(b"\0",1)[0].decode()
   va,vs,fo,fs,mp,ip,ns,fl=struct.unpack_from("<QQQQiiII",b,p+24)
   need(72+80*ns==n and fo+fs<=len(b),"segment sections/files")
   segments.append((name,va,fo,fs))
   for i in range(ns):
    at=p+72+i*80;sn=b[at:at+16].split(b"\0",1)[0].decode();sg=b[at+16:at+32].split(b"\0",1)[0].decode()
    addr,size,off,align,rel,nrel,flags,r1,r2,r3=struct.unpack_from("<QQ8I",b,at+32)
    sects.append({"name":sn,"segment":sg,"addr":addr,"size":size,"offset":off,"nreloc":nrel,"index":len(sects)+1})
  elif cmd==2:
   need(n==24 and symtab is None,"unique symbols");symtab=struct.unpack_from("<4I",b,p+8)
  p+=n
 need(p==32+sz and symtab is not None,"complete load commands")
 tx=[x for x in sects if x["name"]=="__text"and x["segment"]=="__TEXT"];need(len(tx)==1,"unique text");tx=tx[0]
 need(tx["offset"]+tx["size"]<=len(b),"text bound")
 so,ns,stroff,strsize=symtab;need(ns<65536 and so+16*ns<=len(b)and stroff+strsize<=len(b),"symbol bounds")
 strings=b[stroff:stroff+strsize];symbols={}
 for i in range(ns):
  at,ty,sec,desc,v=struct.unpack_from("<IBBHQ",b,so+16*i);need(at<strsize,"symbol string")
  end=strings.find(b"\0",at);need(end>=at,"terminated symbol");name=strings[at:end].decode()
  if ty&0xe==0xe and sec==tx["index"]:need(name not in symbols,"unique text symbol");symbols[name]=v
 bases=[va for name,va,fo,fs in segments if name=="__TEXT"and fo==0 and fs>0]
 return tx,symbols,bases[0]if len(bases)==1 else None
def eval_core(core,args):
 need(core["schema"]=="hepta.hia.program.v8"and len(core["functions"])==1,"fixed scalar Core")
 f=core["functions"][0];need(f["effects"]==[]and len(f["blocks"])==1 and len(f["returns"])==1,"pure single block")
 b=f["blocks"][0];need(b["id"]==f["entry"]and b["params"]==f["params"]and len(args)==len(f["params"]),"entry parameters")
 values={};types={}
 for p,v in zip(f["params"],args):
  need(p["type"]in("u8","u32","u64")and type(v)is int and 0<=v<1<<int(p["type"][1:]),"typed argument")
  need(p["name"]not in values,"unique parameter");values[p["name"]]=v;types[p["name"]]=p["type"]
 for op in b["ops"]:
  need(len(op["out"])==1,"one scalar output");out=op["out"][0];t=out["type"]
  need(t in("u8","u32","u64")and out["name"]not in values,"scalar output type");mask=(1<<int(t[1:]))-1
  if op["op"]=="const":
   need(op["args"]==[]and set(op["attrs"])=={"value"}and type(op["attrs"]["value"])is int,"explicit constant")
   v=op["attrs"]["value"];need(0<=v<=mask,"unsigned constant")
  else:
   need(op["op"]in("int.add.wrap","int.sub.wrap","int.mul.wrap")and op["attrs"]=={}and len(op["args"])==2,"explicit wrapping operation")
   x,y=op["args"];need(types[x]==types[y]==t,"operand types");a,c=values[x],values[y]
   if op["op"]=="int.add.wrap":v=(a+c)&mask
   elif op["op"]=="int.sub.wrap":v=(a-c)&mask
   else:v=(a*c)&mask
  values[out["name"]]=v;types[out["name"]]=t
 need(b["term"]["op"]=="ret"and len(b["term"]["values"])==1,"explicit return")
 name=b["term"]["values"][0];need(types[name]==f["returns"][0],"return type");return values[name]
packet_raw=(ROOT/"ACTUAL.json").read_bytes()
need(len(packet_raw)==543158 and sha(packet_raw)=="5d5c83ebe67c549e314b9589de7a166427eb26484b65f0609ef7263b6080fd72","whole actual packet")
p=doc(packet_raw);originals={}
for name,x in p["complete_originals"].items():
 b=x["utf8"].encode();need(len(b)==x["bytes"] and sha(b)==x["sha256"],"whole original "+name);originals[name]=b
need(len(originals)==19,"complete19 handoff originals")
base=Path("/tmp/hia-core69-original-macos-platform-a79e-r1")
zb=(base/"HIA_Core69_Mac_HOSTED_Original_H23a7.zip").read_bytes()
need(len(zb)==3485050 and sha(zb)=="5ba23206989804ad160bd6cfab506fe0aa28dcb56ccc3833fe7fce474f1c5799","whole45 original archive")
manifest=doc(originals["archive/MEMBERS.json"]);rows={x["path"]:x for x in manifest["files"]};need(len(rows)==45,"45 unique original rows")
data={}
with zipfile.ZipFile(io.BytesIO(zb)) as z:
 need(len(z.infolist())==45 and set(z.namelist())==set(rows),"exact complete ZIP domain")
 for info in z.infolist():
  n=info.filename;b=z.read(info);v=rows[n]
  need(not info.is_dir() and not n.startswith("/") and ".." not in n.split("/"),"safe regular archive path")
  need(len(b)==v["bytes"] and sha(b)==v["sha256"] and info.CRC==v["crc32"] and stat.S_ISREG(info.external_attr>>16) and stat.S_IMODE(info.external_attr>>16)==v["zip_mode"]==v["mode"],"whole original CRC/SHA/mode "+n)
  need(v["native9_before"]==v["native9_after"],"original exact native9 archive bookend "+n);data[n]=b
need(sum(map(len,data.values()))==20451968,"full expanded original bytes")
for name,b in originals.items():
 if name in data: need(data[name]==b,"handoff equals full original archive "+name)
def d(n): return doc(data[n])
r=d("REPORT.json");q=doc(originals["ACTIVE_REQUEST.json"])
start=doc(originals["H_START.json"]);status=doc(originals["H_STATUS.json"]);streams=doc(originals["H_STREAMS.json"]);live=doc((ROOT/"LIVE_STATUS.json").read_bytes())
for x in (status,live):
 need(x["job_id"]=="1a2d326d925-5600-23a7" and x["state"]=="succeeded" and x["exit_code"]==0 and not x["timed_out"] and not x["automatic_retry"] and x["output_complete"] and x["output_durable"] and x["terminal_publication_confirmed"],"original authoritative terminal")
need(start["job"]["id"]==status["job_id"] and not start["reused"],"unique original launch")
for k in ("args","executable","cwd","idempotency_key","host"):
 need(start["job"][k]==q[k],"exact actual launch "+k)
need(q["timeout_seconds"]==630 and q["args"][:3]==["-I","-B","-c"] and q["args"][-1].encode()==data["RUN.py"],"actual reviewed source and H630")
need(doc(q["stdin"])==d("INPUT.json") and doc(q["stdin"])["ready"] is True,"actual activated input")
need(streams["stdout"]["eof"] and streams["stderr"]["eof"] and streams["stderr"]["size"]==0,"complete original H streams")
out=bytes.fromhex(streams["stdout"]["bytes_hex"]);need(len(out)==317 and out.decode()==streams["stdout"]["text"],"complete317 original stdout")
footer=doc(out);need(footer["report"]["bytes"]==len(data["REPORT.json"]) and footer["report"]["sha256"]==sha(data["REPORT.json"]),"original report footer")
need(r["status"]=="PASS" and r["closure"]==[] and r["error"] is None and r["cases"]==868 and r["objects"]==11 and r["direct_children_ECHILD"],"complete original consumer")
need(r["core"]=={"head":"69ba20ce81f3145cccdcd785db3cbc18cae9a64c","tree":"33398686d46206fbc5cc370a81c83d6d8c8acfc0"},"frozen Core69 identity")
need(r["outer_seconds"]==r["original_workflow_job_seconds"]==600 and r["original_qualifier_capture_seconds"]==180 and r["original_qualifier_command_seconds"]==[10,30,20] and r["elapsed"]<600,"original180/600 command budgets")
need(not r["Runtime_product_execution"] and not r["qualification_inherited"] and not r["CI_environment_claimed"] and not r["whole_release_qualified"],"original scope")
need(r["held_before"]==r["held_after"] and len(r["held_before"])==46,"46 whole held exact native9 identities")
for domain in ("SOURCE","GIT","PYTHON","ARTIFACTS"):
 a=data[domain+"_BEFORE.json"];need(a==data[domain+"_AFTER.json"],"whole exact bookend "+domain)
 key=domain.lower();pin=r[key+"_before"];need(pin["bytes"]==len(a) and pin["sha256"]==sha(a),"report bookend binding "+domain)
source=d("SOURCE_BEFORE.json")["files"]
known=doc(Path("/tmp/hia-core69-582306-generation-success-a79e-r1/originals/source-pair-generation/CORE_BEFORE.json").read_bytes())
need(len(source)==len(known)==7453 and set(source)==set(known),"full exact Core domain")
for n,v in source.items():
 w=known[n];need((v["bytes"],v["sha256"],v["git_blob"])==(w["bytes"],w["sha256"],w["actual_git_blob"]),"whole original Core file "+n)
 need(v["native9"]["st_size"]==v["bytes"] and v["native9"]["st_nlink"]==1 and stat.S_IMODE(v["native9"]["st_mode"])==int(w["mode"],8)&0o7777,"original source exact identity "+n)
sraw=data["platform-evidence/qualification/summary.json"];s=doc(sraw)
need(len(sraw)==1855212 and sha(sraw)=="9f5af8bf687af6572161f31e285fa7354b669ee55c2acf1e281d95361cc62c5c" and sraw==(ROOT/"NATIVE_SUMMARY.json").read_bytes(),"complete original summary")
need(s["status"]=="PASS" and s["mode"]=="macos-arm64-scalar-object-hosted" and not s["self_hosted"],"actual hosted object path")
need(s["source_before"]==s["source_after"] and s["source_files_stable"] and s["artifact_before"]==s["artifact_after"] and s["observer_source_before"]==s["observer_source_after"],"all original source/artifact bookends")
manifest_raw=data["platform-evidence/source-manifest.json"];source_hashes={n:v["sha256"] for n,v in source.items()}
need(doc(manifest_raw)==s["source_before"]["files"]==source_hashes and sha(manifest_raw)==s["source_before"]["sha256"],"full7453 source manifest and summary")
terminal=d("platform-evidence/TERMINAL.json")
need(terminal["status"]=="PASS" and terminal["source_before"]==terminal["source_after"] and terminal["source_before"]["commit"]==r["core"]["head"] and terminal["source_before"]["tree"]==r["core"]["tree"] and terminal["qualification_sha256"]==sha(sraw),"original driver terminal bindings")
for c in terminal["commands"]:
 need(c["status"]=="COMPLETED" and c["returncode"]==0,"original driver command")
 for stream in ("stdout","stderr"):
  need(sha(data["platform-evidence/"+c["label"]+"."+stream])==c[stream+"_sha256"],"full original driver stream")
need([c["timeout_seconds"] for c in terminal["commands"]]==[10,10,180],"unchanged driver limits")
need(len(s["commands"])==3 and [c["timeout_seconds"] for c in s["commands"]]==[10,30,20],"unchanged original qualifier commands")
for c in s["commands"]:
 need(c["status"]=="COMPLETED" and c["returncode"]==0,"qualifier original command terminal")
 for stream in ("stdout","stderr"):
  b=data["platform-evidence/qualification/"+c["label"]+"."+stream];need(len(b)==c[stream+"_retained_bytes"] and sha(b)==c[stream+"_sha256"],"complete qualifier stream")
for n,h in s["artifact_before"].items():
 need(sha(data["platform-evidence/qualification/"+n])==h,"complete actual artifact "+n)
fz=(base/"HIA_Core69_Same_Run_Fixtures_18423086268.zip").read_bytes()
need(len(fz)==11733 and sha(fz)=="7dff555e56928816eefa0aaf14ea22263b2fb25e34bc750245d6d12b2d806af1" and fz==base64.b64decode(p["original_fixtures"]["data_base64"],validate=True),"same original run fixture ZIP")
fixtures={}
with zipfile.ZipFile(io.BytesIO(fz)) as z:
 need(len(z.infolist())==22 and len(set(z.namelist()))==22,"22 original fixture paths")
 for i in z.infolist():
  need(not i.is_dir() and "/" not in i.filename and ".." not in i.filename,"regular fixture")
  fixtures[i.filename]=z.read(i)
need(sum(map(len,fixtures.values()))==41050 and {n:sha(b) for n,b in fixtures.items()}==s["fixture_sha256"],"same full original fixture bytes")
prefix="platform-evidence/qualification/"
fixture=data[prefix+"fixture.inc"].decode()
texts={int(n):bytes(int(x) for x in body.split(",")) for n,body in re.findall(r"static const unsigned char text_(\d+)\[\] = \{([0-9,]+)\};",fixture)}
target_part=fixture.split("static const struct target targets[] = ",1)[1].split(";\n",1)[0]
targets=list(re.finditer(r"\{\(const unsigned char \*\)\(uintptr_t\)&([A-Za-z0-9_]+), text_(\d+),(\d+),call_(\d+)\}",target_part))
need(len(targets)==11 and set(texts)==set(range(11)),"11 actual C targets");names=[]
for idx,m in enumerate(targets):
 need(int(m[2])==int(m[4])==idx and int(m[3])==len(texts[idx]),"actual target indexes");names.append(m[1])
case_part=fixture.split("static const struct test_case cases[] = ",1)[1].strip();pat=r"\{(\d+),\{([^{}]+)\},UINT64_C\((\d+)\)\}"
matches=list(re.finditer(pat,case_part));need(len(matches)==868 and re.fullmatch(r"[{},;\s]*",re.sub(pat,"",case_part)),"complete868 C table");c_cases=[]
for m in matches:
 args=[int(x) for x in re.findall(r"UINT64_C\((\d+)\)",m[2])]
 need(len(args)==6 and all(0<=x<1<<64 for x in args),"six exact u64 C inputs");c_cases.append((int(m[1]),args,int(m[3])))
observed=data[prefix+"native-observer.stdout"].decode().splitlines();need(len(observed)==912,"complete912 actual observer lines")
cases={};maps={};loaded={}
for line in observed:
 cells=line.split()
 if cells[0]=="case":
  need(len(cells)==19,"whole x0/SP/x18/x19-x29 record");idx=int(cells[1]);need(idx not in cases,"unique case");cases[idx]=[int(x,16) for x in cells[2:]]
 elif cells[0]=="mapping":
  need(len(cells)==13 and cells[2] in ("before","after"),"mapping fields");k=(int(cells[1]),cells[2]);need(k not in maps,"unique mapping");maps[k]=[int(x) for x in cells[3:]]
 elif cells[0]=="text":
  need(len(cells)==4 and cells[2] in ("before","after"),"text fields");k=(int(cells[1]),cells[2]);need(k not in loaded,"unique text");loaded[k]=bytes.fromhex(cells[3])
 else: raise ValueError("unknown observer record")
need(set(cases)==set(range(868)) and len(maps)==len(loaded)==22,"complete native observation domain")
exe=data[prefix+"observer"];ft,syms,preferred=macho(exe,2);need(preferred is not None,"linked image base")
expected=[];programs=[];need(len(s["builds"])==11,"11 newly emitted build records")
for idx,name in enumerate(names):
 tick();core_raw=fixtures[name+".core.json"];core=doc(core_raw)
 need(core["functions"][0]["name"]==name,"fixture function")
 canonical=json.dumps(core,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode();ch=sha(canonical)
 builds=[x for x in s["builds"] if x["core_sha256"]==ch];need(len(builds)==1,"one current original build for unique canonical Core");build=builds[0]
 need(build["producer"]=="hosted-python" and not build["self_hosted"] and build["source_files_stable"] and not build["fallback_used"] and not build["external_assembler_used"] and not build["llvm_ir_used"],"current direct hosted object path")
 obj=data[prefix+name+".o"];need(len(obj)==build["artifact_bytes"] and sha(obj)==build["artifact_sha256"]==build["publication_receipt"]["sha256"] and build["exports"]==[name],"new actual build bound to object")
 tx,osym,_=macho(obj,1);need(tx["nreloc"]==0 and osym["_"+name]==tx["addr"] and tx["size"]==len(texts[idx]),"whole pure object function")
 code=obj[tx["offset"]:tx["offset"]+tx["size"]]
 need(code==texts[idx] and len(code)==build["text_bytes"] and sha(code)==build["text_sha256"],"C expected equals whole actual object text")
 sym=syms["_"+name];need(ft["addr"]<=sym and sym+len(code)<=ft["addr"]+ft["size"],"linked function range")
 off=ft["offset"]+sym-ft["addr"];need(exe[off:off+len(code)]==code,"new object equals final Mach-O")
 need(loaded[(idx,"before")]==loaded[(idx,"after")]==code,"actual whole RX before/after equals object and final image")
 need(maps[(idx,"before")]==maps[(idx,"after")],"actual mapping stable")
 ptr,image_base,region,size,prot,maxprot,shared,inherit,offset,sharemode=maps[(idx,"before")]
 need(ptr-image_base==sym-preferred and region<=ptr and ptr+len(code)<=region+size and prot==5 and maxprot&prot==prot and not maxprot&~7 and shared==0 and inherit==1 and 1<=sharemode<=8,"actual Darwin RX mapping bound to final symbol")
 rc=doc(fixtures[name+".cases.json"])
 for c in rc:
  value=eval_core(core,c["arguments"]);need(value==c["expected"],"independent exact Core arithmetic")
  expected.append((idx,c["arguments"]+[0]*(6-len(c["arguments"])),value))
 programs.append({"name":name,"canonical_core_sha256":ch,"fixture_sha256":sha(core_raw),"cases":len(rc),"object_sha256":sha(obj),"function_text_bytes":len(code),"function_text_sha256":sha(code),"linked_function_offset":off,"loaded_image_offset":sym-preferred})
need(expected==c_cases and len(expected)==868,"canonical Core and cases to actual C table")
for idx,(_,args,value) in enumerate(expected):
 row=cases[idx];need(row[0]==row[1]==value,"typed and full x0 equal independent exact Core")
 need(row[2]==row[3] and row[2]%16==0 and row[15]==row[16],"actual SP/x18 preserved")
 for reg in range(19,30): need(row[reg-15]==(0x13579bdf24680000|reg),"actual callee-saved register")
need(not s["whole_language_qualified"] and not s["whole_release_qualified"] and not s["observation"]["whole_abi_formally_proved"],"original finite scope")
result={"schema":"hepta.audit.root-Core69-original-Mac-hosted-whole-bytes-and-cases.v1","status":"PASS_COMPLETE_ORIGINAL_CORE69_MAC_REVIEW","reader_product_executions":0,"reader_subprocesses":0,"original_job":status["job_id"],"Core":r["core"],"mode":"macos-arm64-scalar-object-hosted","self_hosted":False,"archive":{"bytes":len(zb),"sha256":sha(zb),"members":45,"expanded_bytes":sum(map(len,data.values())),"all_CRC_SHA_size_regular_modes_native9":True},"original_fixtures":{"run":53191469400,"attempt":1,"artifact":18423086268,"bytes":len(fz),"sha256":sha(fz),"members":22,"expanded_bytes":sum(map(len,fixtures.values()))},"original_handshake":{"exact_reviewed_source":True,"actual_ready_input":True,"full_direct_live_terminal":True,"full_original_H_footer":True,"held_exact_native9_records":46},"original_limits":{"driver_seconds":600,"qualifier_seconds":180,"native_commands_seconds":[10,30,20],"cleanup_seconds":3,"H_seconds":630},"original_outer_elapsed_seconds":r["elapsed"],"whole_source":{"files":7453,"bytes":sum(v["bytes"] for v in source.values()),"source_Git_Python_artifact_bookends_equal":True,"all_content_matches_independently_rebuilt_Core69_Git_tree":True},"programs":programs,"cases":868,"complete_observer_lines":912,"independent_exact_unsigned_arithmetic":True,"canonical_Core_to_new_object_to_final_MachO_to_actual_RX":True,"actual_mapping_records":22,"actual_SP_and_x18_checks":868,"actual_x19_through_x29_checks":9548,"observer_sha256":sha(exe),"original_source_summary_sha256":sha(sraw),"scope":{"Runtime_consumer_qualified":False,"self_hosted":False,"whole_language":False,"whole_ABI":False,"whole_hardware_refinement":False,"FP_SIMD":False,"physical_page_exclusivity":False,"Linux_private_mapping_equivalence":False,"installation_or_recovery":False},"integer_handling":"Complete raw UTF-8 parsed with exact Python integers; no JS native9/u64 reserialization","reader_seconds":time.monotonic()-START}
(ROOT/"ROOT_NATIVE_REVIEW.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":result["status"],"archive_members":45,"source_files":7453,"new_objects":11,"cases":868,"observer_lines":912,"full_MachO_to_RX":True,"reader_seconds":result["reader_seconds"]},sort_keys=True))
