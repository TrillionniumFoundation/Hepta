"""Read original macOS results and compare complete final-file HIA atoms.
Only ordinary files are read. No product imports, target execution or mapped memory.
"""
import argparse,hashlib,json,os,stat,struct,time,zipfile
from pathlib import Path,PurePosixPath
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):
 path=Path(path);fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  before=os.fstat(fd);need(stat.S_ISREG(before.st_mode) and before.st_size<=256<<20,"bounded ordinary file required")
  parts=[];left=before.st_size+1
  while left:
   part=os.read(fd,min(left,65536))
   if not part:break
   parts.append(part);left-=len(part)
  raw=b"".join(parts);fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
  need(len(raw)==before.st_size and all(getattr(before,k)==getattr(os.fstat(fd),k)==getattr(path.lstat(),k) for k in fields),"file changed")
  return raw
 finally:os.close(fd)
def macho(raw,kind):
 need(32<=len(raw)<=64<<20,"Mach-O extent");h=struct.unpack_from("<8I",raw)
 need(h[:4]==(0xfeedfacf,0x100000c,0,kind) and h[7]==0,"ordinary arm64 Mach-O header")
 need(1<=h[4]<=512 and 32+h[5]<=len(raw),"load command bound")
 at,end=32,32+h[5];segments=[];sections=[];symtab=None;platforms=[];uuids=[]
 for _ in range(h[4]):
  need(at+8<=end,"load command header");tag,n=struct.unpack_from("<II",raw,at)
  need(n>=8 and n%8==0 and at+n<=end,"load command extent")
  if tag==0x19:
   need(n>=72,"segment header");s=struct.unpack_from("<II16sQQQQiiII",raw,at)
   need(n==72+80*s[9] and s[5]+s[6]<=len(raw) and s[6]<=s[4] and not(s[8]&2 and s[8]&4),"segment extent/protection")
   segments.append({"name":s[2].rstrip(b"\0").decode("ascii"),"address":s[3],"memory_bytes":s[4],"file_offset":s[5],"file_bytes":s[6],"maxprot":s[7],"initprot":s[8]})
   for i in range(s[9]):
    q=struct.unpack_from("<16s16sQQIIIIIIII",raw,at+72+80*i)
    sections.append({"section":q[0].rstrip(b"\0").decode("ascii"),"segment":q[1].rstrip(b"\0").decode("ascii"),"address":q[2],"bytes":q[3],"offset":q[4],"reloc_offset":q[6],"reloc_count":q[7]})
  elif tag==2:
   need(n==24 and symtab is None,"symbol table inventory");_,_,a,c,b,d=struct.unpack_from("<6I",raw,at)
   need(c<=65536 and a+16*c<=len(raw) and b+d<=len(raw),"symbol table extent");symtab=(a,c,b,d)
  elif tag==0x32:
   need(n>=24,"platform command");platforms.append(struct.unpack_from("<I",raw,at+8)[0])
  elif tag==0x1b:
   need(n==24 and any(raw[at+8:at+24]),"UUID command");uuids.append(raw[at+8:at+24].hex())
  at+=n
 need(at==end and platforms==[1] and symtab is not None,"macOS platform/symbol inventory")
 if kind==1:need(h[6]==0 and len(sections)==1,"original indivisible HIA atom")
 else:need(h[6]&0x200000 and not h[6]&0x20000 and len(uuids)==1,"PIE/nonexecuting stack/UUID")
 a,c,b,d=symtab;strings=raw[b:b+d];symbols=[]
 for i in range(c):
  offset,t,section,desc,value=struct.unpack_from("<IBBHQ",raw,a+16*i)
  need(offset<len(strings) and b"\0" in strings[offset:],"symbol name extent")
  symbols.append({"name":strings[offset:strings.index(b"\0",offset)].decode("ascii"),"type":t,"section":section,"address":value})
 texts=[s for s in sections if s["section"]=="__text" and s["segment"]=="__TEXT"];need(len(texts)==1,"single text section")
 text=texts[0];need(text["bytes"]>0 and text["offset"]+text["bytes"]<=len(raw),"text file extent")
 return {"segments":segments,"symbols":symbols,"text":text,"uuid":uuids[0] if uuids else None}
def bind(objraw,finalraw,exports):
 obj,final=macho(objraw,1),macho(finalraw,2);t=obj["text"]
 body=objraw[t["offset"]:t["offset"]+t["bytes"]]
 definitions=[s for s in obj["symbols"] if s["type"]&0xe==0xe and not s["type"]&0xe0]
 exported=[s for s in definitions if s["type"]&1]
 need(sorted(s["name"] for s in exported)==sorted("_"+x for x in exports),"exact original export inventory")
 allowed={"_hia_apple_rt_"+x for x in ("abort","calloc","malloc","free","memset","memcpy","memmove")}
 names={s["name"] for s in definitions}|allowed;finaldefs={}
 for s in final["symbols"]:
  if s["type"]&0xe==0xe and not s["type"]&0xe0 and s["name"] in names:
   need(s["name"] not in finaldefs,"duplicate final definition");finaldefs[s["name"]]=s
 first=exported[0];need(first["name"] in finaldefs,"original export absent")
 base=finaldefs[first["name"]]["address"]-first["address"]
 need(all(s["name"] in finaldefs and finaldefs[s["name"]]["address"]==base+s["address"] for s in definitions),"original whole atom symbols changed")
 mappings=[s for s in final["segments"] if s["initprot"]&4 and s["address"]<=base and base+len(body)<=s["address"]+s["file_bytes"]]
 need(len(mappings)==1,"original atom not in one executable file segment");seg=mappings[0]
 start=seg["file_offset"]+base-seg["address"];expected=bytearray(body);fixups=[];seen=set()
 need(t["reloc_count"]<=len(body)//4 and t["reloc_offset"]+8*t["reloc_count"]<=len(objraw),"relocation extent")
 for i in range(t["reloc_count"]):
  offset,attr=struct.unpack_from("<II",objraw,t["reloc_offset"]+8*i);index=attr&0xffffff
  need(attr>>24==0x2d and index<len(obj["symbols"]) and offset%4==0 and offset+4<=len(body) and offset not in seen and body[offset:offset+4]==b"\0\0\0\x94","exact zero-addend ARM64_RELOC_BRANCH26")
  seen.add(offset);symbol=obj["symbols"][index];name=symbol["name"]
  need(symbol["type"]==1 and symbol["section"]==0 and symbol["address"]==0 and name in allowed and name in finaldefs,"closed runtime relocation")
  delta=finaldefs[name]["address"]-(base+offset)
  need(delta%4==0 and -(1<<27)<=delta<(1<<27),"original BL range")
  struct.pack_into("<I",expected,offset,0x94000000|((delta>>2)&0x3ffffff));fixups.append({"offset":offset,"symbol":name,"target":finaldefs[name]["address"]})
 actual=finalraw[start:start+len(body)]
 need(actual==expected,"final-file HIA atom differs outside exact external BL relocations")
 return {"bytes":len(body),"original_text_sha256":sha(body),"final_file_atom_sha256":sha(actual),"final_file_offset":start,"original_defined_symbols":len(definitions),"external_bl_fixups":fixups,"uuid":final["uuid"],"segments":final["segments"],"whole_original_atom_bytes_compared":True,"actual_mapped_bytes_proved":False}
def run(args):
 started=time.monotonic_ns();archive=Path(args.archive);invraw=read(args.inventory)
 need(len(invraw)==207174 and sha(invraw)=="5273acc89aec4e09b6501a855d9175762055c4d59a82d32ec653ad6b05b70573","original inventory full identity")
 inv=json.loads(invraw);raw=read(archive)
 need(len(raw)==1187253 and sha(raw)=="62641bd4717317043a41755d995eecd6649113f19dcd73d3de2f6fa7329c346b","original archive full identity")
 captured={};rows=inv["files"];names=[r["path"] for r in rows]
 need(names==sorted(set(names)) and len(rows)==517 and inv["original_file_count"]==517,"original finite archive inventory")
 need(inv["original_job"]=="1a24179ec38-e37d-9f67" and inv["candidate_commit"]=="e6d538f82ad201d3dd432435c3053c69f732eb84","original job/source")
 with zipfile.ZipFile(archive) as pack:
  need(pack.testzip() is None and sorted(pack.namelist())==names,"original ZIP CRC/member inventory")
  for row in rows:
   name=row["path"];need(str(PurePosixPath(name))==name and not name.startswith("/") and ".." not in PurePosixPath(name).parts,"safe original member")
   data=pack.read(name);entry=pack.getinfo(name)
   need(len(data)==row["bytes"]==row["physical"]["st_size"] and sha(data)==row["sha256"] and entry.external_attr>>16==row["physical"]["st_mode"],"original member complete SHA/bytes/mode")
   captured[name]=data
 need(sum(len(x) for x in captured.values())==inv["original_bytes"]==7753772,"original total")
 need(len(captured["REPORT.json"])==5184886 and sha(captured["REPORT.json"])=="cd99390a769b5f8740c372cbe0706cd9ea6b5bf91c60612649b9949d0e48403c","original native report full identity")
 report=json.loads(captured["REPORT.json"]);prepared=Path(args.prepared)
 manifest_raw=read(prepared/"BUNDLE.json");manifest=json.loads(manifest_raw)
 need(len(manifest_raw)==890602 and sha(manifest_raw)==report["prepared_bundle_sha256"]=="f25d17b0579a397b39f8cc225331b49f422f22b283bd814488b4290edb57e48a","same original prepared bundle")
 need(report["input_before"]==report["input_after"] and report["tool_before"]==report["tool_after"] and report["inputs_unchanged"] is True,"original source/tool physical identities")
 need(report["input_before"]["manifest"]["sha256"]==sha(manifest_raw),"native original manifest")
 input_rows=report["input_before"]["files"];need(len(input_rows)==len(manifest["files"])==4396,"complete original prepared inventory")
 indexed={r["path"]:r for r in manifest["files"]};source_map=json.loads(read(args.source_map));source_count=source_bytes=0
 for row in input_rows:
  name=row["path"];data=read(prepared/name);decl=indexed[name]
  need(len(data)==row["bytes"]==decl["bytes"] and sha(data)==row["sha256"]==decl["sha256"],"full original prepared bytes")
  need(stat.S_IMODE(row["physical"]["st_mode"])==decl["mode"],"native prepared mode")
  if name.startswith("source/"):
   p=name[len("source/"):];git=source_map[p]
   need(hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()==git["sha"],"complete candidate Git blob")
   need(decl["mode"]==int(git["mode"][-3:],8),"candidate Git mode")
   source_count+=1;source_bytes+=len(data)
 need(source_count==3927 and source_bytes==53271340,"complete candidate source denominator")
 prepare=json.loads(read(prepared/"REPORT.json"));need(sha(read(prepared/"REPORT.json"))==manifest["report_sha256"],"original preparation report")
 need(report["passed"] is True and report["native_macos_execution"] is True and report["status"]=="finite-native-macos-pass","original finite native status")
 for field in ("native_ios_execution","physical_device_execution","signed_ios_application","installed_release_qualified","mcp_qualified","loaded_machine_code_proved","whole_backend_refinement_proved"):
  need(report[field] is False,"qualification scope overstated")
 need(report["budgets_seconds"]=={"execute":25,"link":45,"object":30,"runtime_compile":35},"original unchanged child budgets")
 need(len(report["results"])==len(prepare["results"])==36 and len(report["commands"])==111,"complete native denominators")
 expected_names={"REPORT.json"};commands=report["commands"]
 for i,command in enumerate(commands):
  label=command["label"];folder=f"commands/{i:04d}-{label}"
  need(command["number"]==i and command["terminal_echild"] is True and command["complete"] is True and command["capture_error"] is None,"actual command complete/ECHILD")
  intent=json.loads(captured[folder+"/INTENT.json"]);receipt=json.loads(captured[folder+"/RESULT.json"])
  need(receipt==command and intent=={k:command[k] for k in ("argv","cwd","stderr_limit","stdout_limit","timeout_seconds")},"original command intent/result bound")
  for stream in ("stdout","stderr"):
   data=captured[folder+"/"+stream];need(len(data)==command[stream+"_bytes"] and sha(data)==command[stream+"_sha256"],"original full command stream")
  need(command["stderr_bytes"]==0,"unexpected original stderr")
  expected_names.update(folder+"/"+name for name in ("INTENT.json","RESULT.json","stdout","stderr"))
 images=[];positives=traps=negatives=0
 for i,(result,spec) in enumerate(zip(report["results"],prepare["results"])):
  folder=f"{i:02d}-"+spec["name"];expected_names.update([folder+"/program",folder+"/caller.o"])
  need(result["name"]==spec["name"] and result["native_macos_execution"] is True,"original scenario order")
  c,l,x=commands[3+3*i:6+3*i]
  need([c["label"],l["label"],x["label"]]==[f"caller-{i}",f"link-{i}",f"execute-{i}"] and [c["timeout_seconds"],l["timeout_seconds"],x["timeout_seconds"]]==[35,45,25],"original per-scenario budget/order")
  need(c["returncode"]==l["returncode"]==0 and x["returncode"]==result["returncode"]==spec["expected_returncode"],"actual original command exits")
  expected_program=report["output_directory"]+"/"+folder+"/program"
  need(x["argv"]==[expected_program] and l["argv"][-2:]==["-o",expected_program] and "-Wl,-no_uuid" not in l["argv"],"original final executable argv")
  file_raw=captured[folder+"/program"];pin=result["final_executable"]
  need(len(file_raw)==pin["bytes"] and sha(file_raw)==pin["sha256"],"actual final complete executable bytes")
  objraw=read(prepared/spec["relative_directory"]/"macos.o");identity=json.loads(read(prepared/spec["relative_directory"]/"macos.object.json"))
  need(len(objraw)==result["object"]["bytes"]==identity["object_bytes"] and sha(objraw)==result["object"]["sha256"]==identity["object_sha256"],"original object full bytes")
  need(identity["supplied_core_sha256"]==spec["core_sha256"] and identity["core_sha256"]==result["core_sha256"],"original Core/source relation")
  binding=bind(objraw,file_raw,spec["exports"])
  need(binding["segments"]==result["final_structure"]["segments"] and binding["uuid"]==result["final_structure"]["uuid"],"independent final Mach-O parser agrees")
  code=spec["expected_returncode"];cases=[];counters=[]
  if code==134:traps+=1
  elif code==11:cases=[[0,113]];negatives+=1
  else:
   cases=[[j,int(r["expected"])&((1<<64)-1)] for j,r in enumerate(spec["rows"])]
   counters=[[4,0,4,1] if code==38 else spec["counters"]]
   if code==38:negatives+=1
   else:need(code==0,"unregistered exit");positives+=len(cases)
  output=("".join(f"HIA_DIRECT_AARCH64 case {j} {v}\n" for j,v in cases)+"".join("HIA_AARCH64 resources "+" ".join(str(v) for v in r)+"\n" for r in counters)).encode("ascii")
  need(captured[f"commands/{3+3*i+2:04d}-execute-{i}/stdout"]==output and result["case_observations"]==cases and result["resource_observations"]==counters,"all actual original results/resources match independently")
  images.append({"name":spec["name"],"file_bytes":len(file_raw),"file_sha256":sha(file_raw),**binding})
 need(expected_names==set(captured),"complete original file denominator")
 need((positives,traps,negatives)==(447,25,2),"complete independent result counts")
 return {"schema":"hepta.hia.apple-native-original-independent-readback.v1","candidate_commit":inv["candidate_commit"],"original_job":inv["original_job"],"archive_bytes":len(raw),"archive_sha256":sha(raw),"inventory_bytes":len(invraw),"inventory_sha256":sha(invraw),"original_report_bytes":len(captured["REPORT.json"]),"original_report_sha256":sha(captured["REPORT.json"]),"original_files":517,"original_bytes":7753772,"source_files":source_count,"source_bytes":source_bytes,"source_git_blobs_and_modes_all_checked":True,"original_commands":111,"all_original_commands_terminal_echild":True,"scenarios":36,"positive_calls":positives,"expected_traps":traps,"observer_negatives":negatives,"native_original_elapsed_ns":report["elapsed_ns"],"native_macos_execution":True,"native_ios_execution":False,"installed_release_qualified":False,"mcp_qualified":False,"actual_mapped_bytes_proved":False,"physical_device_execution":False,"whole_backend_refinement_proved":False,"reader_target_executions":0,"images":images,"independent_read_elapsed_ns":time.monotonic_ns()-started}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--inventory",required=True);p.add_argument("--prepared",required=True);p.add_argument("--source-map",required=True);p.add_argument("--output",required=True);a=p.parse_args()
 result=run(a);raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode("ascii")
 with Path(a.output).open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!="images"},sort_keys=True))
