"""Read the original unsigned iOS build and compare complete final-file HIA atoms.
Only ordinary files are read. No product imports, target execution or mapped memory.
"""
import argparse,hashlib,json,os,plistlib,stat,struct,time,zipfile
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
  elif tag==0x1d:
   need(False,"unsigned build contains a code signature")
  elif tag==0x1b:
   need(n==24 and any(raw[at+8:at+24]),"UUID command");uuids.append(raw[at+8:at+24].hex())
  at+=n
 need(at==end and platforms==[2] and symtab is not None,"iOS platform/symbol inventory")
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
 start=time.monotonic_ns();root=Path(args.prepared);source=Path(args.app_source);invraw=read(args.inventory);zipraw=read(args.archive)
 need(len(zipraw)==948227 and sha(zipraw)=="ccc228847ceed8c57fc0e7bc79d7f54b53c6f1dba774f3550c1c7539d81b07e6","complete original unsigned archive")
 need(len(invraw)==16700 and sha(invraw)=="b77054ae9cf0b2f4b0333badd8c609d2093d15a49d0a686166f12166b141bd4a","complete original unsigned inventory")
 inv=json.loads(invraw);rows=inv["files"];names=[r["path"] for r in rows]
 need(names==sorted(set(names)) and len(rows)==39 and inv["original_file_count"]==39,"whole unsigned member inventory")
 need(inv["candidate_commit"]=="47441a6d4ebc3f06cdc049c10afafbb0d45a59ca" and inv["original_job"]=="1a2418a4600-e37d-a0c0","original build identity")
 values={}
 with zipfile.ZipFile(args.archive) as pack:
  need(pack.testzip() is None and sorted(pack.namelist())==names,"complete original ZIP CRC/inventory")
  for row in rows:
   name=row["path"];need(str(PurePosixPath(name))==name and not name.startswith("/") and ".." not in PurePosixPath(name).parts,"safe original member")
   raw=pack.read(name);need(len(raw)==row["bytes"]==row["physical"]["st_size"] and sha(raw)==row["sha256"] and pack.getinfo(name).external_attr>>16==row["physical"]["st_mode"],"whole original member SHA/mode")
   values[name]=raw
 need(sum(map(len,values.values()))==inv["original_bytes"]==5443201,"whole original unsigned bytes")
 report_raw=values["REPORT.json"];need(len(report_raw)==4925580 and sha(report_raw)=="6960e2dd6315213d65f63fe78862a12fa1c237179798bbd381a835756adc32e8","complete original unsigned report")
 report=json.loads(report_raw)
 need(report["schema"]=="hepta.hia.ios-unsigned-finite-app-build.v1" and report["built"] is True and report["status"]=="unsigned-app-built" and report["inputs_unchanged"] is True,"actual original build state")
 for key in ("passed","native_ios_execution","native_macos_execution","native_linux_execution","signed_ios_application","physical_device_execution","lan_recovery_qualified","installed_release_qualified","mcp_qualified","loaded_machine_code_proved","whole_backend_refinement_proved"):
  need(report[key] is False,"unsigned build overstates scope")
 need(report["original_main_invocations_during_build"]==report["clang_business_compilations"]==0,"original build did not run business code")
 need(report["budgets_seconds"]=={"execute":25,"link":45,"object":30,"runtime_compile":35},"original unchanged inherited budgets")
 manifest_raw=read(root/"BUNDLE.json");manifest=json.loads(manifest_raw)
 need(sha(manifest_raw)=="2dde8938f886b8aa0b0f142a439bdf6e8ac628613027e1e26cc4d348ccdc3f3e" and report["prepared_before"]["manifest"]["sha256"]==sha(manifest_raw),"same complete original 7a6 preparation")
 prepared_rows=report["prepared_before"]["files"];declared={r["path"]:r for r in manifest["files"]}
 need(len(prepared_rows)==len(declared)==4395 and set(declared)=={r["path"] for r in prepared_rows},"complete prepared members")
 for row in prepared_rows:
  raw=read(root/row["path"]);pin=declared[row["path"]]
  need(len(raw)==pin["bytes"]==row["bytes"] and sha(raw)==pin["sha256"]==row["sha256"] and stat.S_IMODE(row["physical"]["st_mode"])==pin["mode"],"whole prepared bytes/modes")
 app_manifest_raw=read(source/"examples/hia_apple/IOS_APP_SOURCE_PINS.json")
 need(len(app_manifest_raw)==1152 and sha(app_manifest_raw)=="c380ac6c75ff88d9f0310188834a57542ad727ef1331299d20164cfa82be62db" and report["app_sources_before"]["manifest"]["sha256"]==sha(app_manifest_raw),"exact app author-source manifest")
 app_manifest=json.loads(app_manifest_raw);source_pins={}
 for row in app_manifest["files"]:
  raw=read(source/row["path"]);pin=report["app_sources_before"]["files"][row["path"]]
  need(len(raw)==row["bytes"]==pin["bytes"] and sha(raw)==row["sha256"]==pin["sha256"] and row["mode"]=="100644" and stat.S_IMODE(pin["physical"]["st_mode"])==0o644,"actual app source bytes/mode")
  need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["git_blob"],"actual app source Git blob")
  source_pins[row["path"]]=raw
 need(len(source_pins)==4,"all four app author sources")
 parent_raw=source_pins["examples/hia_apple/IOS_PARENT_SOURCE_PINS.json"]
 need(sha(parent_raw)=="3393d59d33a0f8b822b4cdabc1abc38eaa0e5f0591f848d3bcf1ca6c9558231b","original complete parent source map")
 parent=json.loads(parent_raw);observed={r["path"]:r for r in report["parent_sources_before"]["files"]}
 need(parent["commit"]==report["parent_sources_before"]["commit"]=="7a6cb89c4693261be7b1583f16c5b370b7bff7f3" and parent["tree"]==report["parent_sources_before"]["tree"]=="c11de8b263622bc842b8a327bf3a513432c6c04b","original parent Git identity")
 need(len(parent["files"])==len(observed)==3926 and sum(r["bytes"] for r in parent["files"])==53264775,"full original parent denominator")
 for row in parent["files"]:
  raw=read(root/"source"/row["path"]);pin=observed[row["path"]]
  need(len(raw)==row["bytes"]==pin["bytes"] and sha(raw)==pin["sha256"],"complete parent source bytes")
  need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["git_blob"]==pin["git_blob"] and stat.S_IMODE(pin["physical"]["st_mode"])==int(row["mode"][-3:],8),"complete parent Git/mode")
 labels=["find-iphone-clang","find-iphone-ld","find-iphone-sdk","original-caller","uikit-host","unsigned-static-link"];budgets=[30,30,30,35,35,45]
 need(len(report["commands"])==6,"six actual build commands")
 expected_names={"REPORT.json"}
 for i,(command,label,budget) in enumerate(zip(report["commands"],labels,budgets)):
  folder=f"commands/{i:04d}-{label}"
  need(command["number"]==i and command["label"]==label and command["timeout_seconds"]==budget and command["returncode"]==0 and command["terminal_echild"] is True and command["complete"] is True and command["capture_error"] is None,"original build command/budget/terminal")
  need(json.loads(values[folder+"/RESULT.json"])==command and json.loads(values[folder+"/INTENT.json"])=={k:command[k] for k in ("argv","cwd","stderr_limit","stdout_limit","timeout_seconds")},"original exact build request/result")
  for name in ("stdout","stderr"):
   data=values[folder+"/"+name];need(len(data)==command[name+"_bytes"] and sha(data)==command[name+"_sha256"],"full original build streams")
  need(command["stderr_bytes"]==0,"original build warnings/errors")
  expected_names.update(folder+"/"+name for name in ("INTENT.json","RESULT.json","stdout","stderr"))
 need("-Dmain=hia_apple_finite_cases" in report["commands"][3]["argv"] and "-c" in report["commands"][3]["argv"],"unchanged original caller compile rename")
 need("-fobjc-arc" in report["commands"][4]["argv"] and "-c" in report["commands"][4]["argv"],"actual UIKit host compile")
 link=report["commands"][5]["argv"];need("-Wl,-no_adhoc_codesign" in link and "-Wl,-no_deduplicate" in link and "-Wl,-fatal_warnings" in link and link.count("-framework")==2,"original unsigned link contract")
 app_rows=report["unsigned_app_files"];need(len(app_rows)==9,"whole unsigned app inventory")
 for row in app_rows:
  name="HIAFinite.app/"+row["path"];raw=values[name];expected_names.add(name)
  need(len(raw)==row["bytes"] and sha(raw)==row["sha256"],"whole application member")
  original=next(r for r in rows if r["path"]==name)
  need(original["physical"]==row["physical"],"actual app file complete physical readback")
 identity_raw=values["HIAFinite.app/HIAIdentity.json"];identity=json.loads(identity_raw)
 need(sha(identity_raw)==report["identity_sha256"]=="6183a741817701cca3dbd17a1ce96743804036c73e17611b4c50d8fced16a1e0","same bound application identity")
 need(identity["app_source_manifest_sha256"]==sha(app_manifest_raw) and identity["prepared_bundle_sha256"]==sha(manifest_raw) and identity["parent"]==parent["commit"],"app/source/prepared join")
 need(identity["business_export"]=="digest" and identity["caller_entry"]=="hia_apple_finite_cases" and identity["business_source_compiled_by_clang"] is False and identity["caller_source_unchanged"] is True,"business ownership")
 need(identity["request_pairs"]==[[0,0],[0,1],[165,55],[165,56],[255,63],[97,64],[97,65],[127,127],[49,128]] and identity["persistent_request_limit"]==64 and identity["request_native_calls"]==4 and identity["connection_seconds"]==25,"original finite TCP identity")
 for pin in identity["source_pins"]:need(len(source_pins[pin["path"]])==pin["bytes"] and sha(source_pins[pin["path"]])==pin["sha256"],"embedded app sources")
 for pin in identity["inputs"]:
  raw=values["HIAFinite.app/"+pin["path"]];need(len(raw)==pin["bytes"] and sha(raw)==pin["sha256"],"embedded six original inputs")
  need(raw==read(root/"cases/33-shipping-sha256-word"/Path(pin["path"]).name),"business input exact original prepared bytes")
 need(len(identity["inputs"])==6,"all original business inputs")
 case=json.loads(values["HIAFinite.app/Inputs/CASE.json"]);need(case["name"]=="shipping-sha256-word" and case["runtime"]=="multi" and len(case["rows"])==36,"original business case")
 expected_stdout=("".join(f"HIA_DIRECT_AARCH64 case {i} {int(row['expected'])&((1<<64)-1)}\n" for i,row in enumerate(case["rows"]))+"HIA_AARCH64 resources 104 104 0 0\n").encode("ascii")
 need(identity["startup"]=={"bytes":len(expected_stdout),"sha256":sha(expected_stdout),"calls":36,"counters":[104,104,0,0]},"expected startup description (not executed)")
 wrapper=b'#include "caller.c"\nvoid hia_apple_counter_snapshot(hepta_u32 out[4]) {\n    out[0] = successful_allocations;\n    out[1] = releases;\n    out[2] = outstanding;\n    out[3] = denied_allocations;\n}\n'
 need(values["host-build/caller.c"]==values["HIAFinite.app/Inputs/caller.c"] and values["host-build/caller_wrapper.c"]==wrapper and values["host-build/HIAFiniteApp.m"]==source_pins["examples/hia_apple/HIAFiniteApp.m"],"actual compiled caller/readonly wrapper/UIKit")
 expected_names.update("host-build/"+n for n in ("caller.c","caller_wrapper.c","HIAFiniteApp.m","caller.o","app.o"))
 need(expected_names==set(values),"whole original output names")
 final=values["HIAFinite.app/HIAFinite"];obj=values["HIAFinite.app/Inputs/ios.o"];binding=bind(obj,final,["digest"])
 need(len(final)==report["final_executable"]["bytes"]==170368 and sha(final)==report["final_executable"]["sha256"]=="47be07a1852fed3037999ea3f8630aa20b689d75e5cc1fa5a201fb34501ad88c","actual whole final unsigned image")
 original=report["hia_text_binding"]
 need(binding["bytes"]==original["bytes"]==40472 and binding["original_text_sha256"]==original["original_text_sha256"] and binding["final_file_atom_sha256"]==original["final_atom_sha256"] and binding["uuid"]==original["unsigned_macho_uuid"] and len(binding["external_bl_fixups"])==13,"independent whole HIA atom readback")
 plist=plistlib.loads(values["HIAFinite.app/Info.plist"])
 need(plist["CFBundleIdentifier"]=="org.trillionnium.hepta.finite" and plist["CFBundleExecutable"]=="HIAFinite" and plist["CFBundlePackageType"]=="APPL" and plist["MinimumOSVersion"]=="15.0" and plist["UIRequiredDeviceCapabilities"]==["arm64"] and plist["HIAIdentitySHA256"]==sha(identity_raw),"actual application packaging")
 need(plist["UIApplicationSceneManifest"]["UIApplicationSupportsMultipleScenes"] is False and bool(plist["NSLocalNetworkUsageDescription"]),"actual foreground scene/local network declaration")
 return {"schema":"hepta.hia.ios-original-unsigned-independent-readback.v1","candidate_commit":inv["candidate_commit"],"original_job":inv["original_job"],"original_files":39,"original_bytes":5443201,"original_archive_bytes":len(zipraw),"original_archive_sha256":sha(zipraw),"original_report_bytes":len(report_raw),"original_report_sha256":sha(report_raw),"parent_source_files":3926,"parent_source_bytes":53264775,"all_parent_source_git_bytes_modes_checked":True,"all_four_app_sources_git_bytes_modes_checked":True,"commands":6,"all_original_commands_complete_terminal_echild":True,"original_build_elapsed_ns":report["elapsed_ns"],"actual_unsigned_app_built":True,"app_files":9,"app_identity_sha256":sha(identity_raw),"app_bundle_identifier":plist["CFBundleIdentifier"],"final_image_bytes":len(final),"final_image_sha256":sha(final),"original_prepared_ios_object_sha256":sha(obj),"same_business_core_and_caller_all_bytes_checked":True,"hia_final_file_binding":binding,"reader_target_executions":0,"original_main_invocations_during_build":0,"native_ios_execution":False,"signed_ios_application":False,"physical_device_execution":False,"lan_recovery_qualified":False,"actual_mapped_bytes_proved":False,"whole_backend_qualified":False,"independent_read_elapsed_ns":time.monotonic_ns()-start}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--inventory",required=True);p.add_argument("--prepared",required=True);p.add_argument("--app-source",required=True);p.add_argument("--output",required=True);a=p.parse_args()
 result=run(a);raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode("ascii")
 with Path(a.output).open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!="hia_final_file_binding"},sort_keys=True))
