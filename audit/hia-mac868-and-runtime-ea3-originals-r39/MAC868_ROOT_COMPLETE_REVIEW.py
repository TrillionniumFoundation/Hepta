import hashlib,io,json,os,re,stat,struct,sys,time,traceback,zipfile
from pathlib import Path
START=time.monotonic();DEADLINE=START+180
RAW=sys.stdin.buffer.read(1048577)
if len(RAW)>1048576:raise ValueError("bounded input")
I=json.loads(RAW);ROOT=Path("/Users/qianqi/hia-root-mac868-original-byte-review-a79e-r1")
FIELDS=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
R={"schema":"hepta.audit.root-mac616-a787-868-originals-and-mach-o.v1","status":"FAIL","metadata_only":True,"product_executions":0,"subprocesses":0,"closure":[],"error":None,"metadata_seconds":180}
def need(v,m):
 if not v:raise ValueError(m)
def tick():need(time.monotonic()<DEADLINE,"metadata deadline")
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp(s):return [getattr(s,k)for k in FIELDS]
def wire(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def save(n,b):
 p=ROOT/n;fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,"wb")as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==b,"new file readback")
 return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
def read(p,n,h):
 tick();p=Path(p);a=p.lstat()
 need(p.is_absolute()and p.resolve(strict=True)==p and stat.S_ISREG(a.st_mode)and a.st_uid==os.geteuid()and a.st_nlink==1 and not a.st_mode&0o022 and a.st_size==n,"original identity")
 fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  need(stamp(os.fstat(fd))==stamp(a),"original open identity")
  with os.fdopen(fd,"rb",closefd=False)as f:b=f.read(n+1)
  need(len(b)==n and sha(b)==h and stamp(os.fstat(fd))==stamp(a)and stamp(p.lstat())==stamp(a),"whole original read")
 finally:os.close(fd)
 return b,stamp(a)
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
ROOT.mkdir(mode=0o700);save("INPUT.json",RAW);save("REVIEW.py",sys.orig_argv[sys.orig_argv.index("-c")+1].encode())
archive_before=None
try:
 manifest=I["manifest_utf8"].encode();need(sha(manifest)==I["manifest_sha256"],"whole original manifest")
 rows=json.loads(manifest);need(len(rows)==300 and len({x["archive"]for x in rows})==300,"300 unique members")
 zr,archive_before=read(I["zip"]["path"],I["zip"]["bytes"],I["zip"]["sha256"]);data={}
 with zipfile.ZipFile(io.BytesIO(zr))as z:
  infos=z.infolist();need(len(infos)==300 and len({x.filename for x in infos})==300,"ZIP inventory")
  known={x.filename:x for x in infos};need(set(known)=={x["archive"]for x in rows},"complete ZIP paths");total=0
  for row in rows:
   tick();n=row["archive"];info=known[n]
   need(not info.is_dir()and not n.startswith("/")and ".."not in n.split("/"),"regular member path")
   b=z.read(info);need(len(b)==row["bytes"]and sha(b)==row["sha256"]and info.CRC==row["crc32"]and info.compress_size==row["compressed_bytes"],"whole member "+n)
   need(info.external_attr>>16==row["zip_mode"]and stat.S_IMODE(row["zip_mode"])==row["source_mode"],"member modes")
   data[n]=b;total+=len(b)
 need(total==47210485,"expanded bytes")
 R["archive"]={"bytes":len(zr),"sha256":sha(zr),"members":300,"expanded_bytes":total,"all_crc_sha_size_modes":True,"manifest_sha256":sha(manifest)}
 def doc(n):return json.loads(data[n])
 request=doc("control-plane/PRODUCT_REQUEST_ORIGINAL.json")
 need(sha(data["control-plane/PRODUCT_REQUEST_ORIGINAL.json"])==I["request_sha256"],"approved product request")
 status=doc("control-plane/H_PRODUCT_STATUS_ORIGINAL.json");start=doc("control-plane/H_PRODUCT_START_ORIGINAL.json");streams=doc("control-plane/H_PRODUCT_STREAMS_ORIGINAL.json")
 need(start["job"]["id"]==status["job_id"]==I["job_id"]and not start["reused"]and start["job"]["args"]==request["args"]and start["job"]["executable"]==request["executable"]and start["job"]["idempotency_key"]==request["idempotency_key"],"actual original launch")
 need(status["state"]=="succeeded"and status["exit_code"]==0 and status["output_complete"]and status["output_durable"]and not status["timed_out"]and not status["automatic_retry"],"original terminal")
 need(streams["job_id"]==status["job_id"]and streams["stdout"]["eof"]and streams["stderr"]["eof"]and streams["stderr"]["size"]==0,"complete H streams")
 stdout=bytes.fromhex(streams["stdout"]["bytes_hex"]);need(stdout.decode()==streams["stdout"]["text"]and len(stdout)==streams["stdout"]["size"],"original stdout bytes")
 footer=json.loads(stdout);report_raw=data["qualification/REPORT.json"];report=json.loads(report_raw)
 need(footer["report"]["sha256"]==sha(report_raw)==I["report_sha256"]and footer["report"]["bytes"]==len(report_raw),"original report binding")
 need(report["status"]=="PASS"and report["closure"]==[]and report["error"]is None and report["native_consumer_started"]and report["cases"]==868 and report["objects"]==11,"complete consumer")
 need(report["held_before"]==report["held_after"]and len(report["held_before"])==244,"244 exact native9 held identities")
 need(data["qualification/RUN.py"].decode()==request["args"][-1]and data["qualification/INPUT.json"].decode()==request["stdin"],"actual caller/input bytes")
 need(report["source_pair"]==I["source_pair"]and report["native_seconds"]==90 and report["outer_seconds"]==180 and report["elapsed"]<180 and not report["whole_release_qualified"]and not report["target_objects_reemitted"],"original scope")
 terminal=report["original_external_terminal"]
 need(terminal["original_external_terminal_accepted"]and terminal["returncode"]==0 and terminal["external_timeout_seconds"]==90 and terminal["external_elapsed_seconds"]<90,"original90 terminal")
 for domain in("SOURCE","GIT","PYTHON"):
  a=data["admission/"+domain+"_BEFORE.json"]
  need(a==data["admission/"+domain+"_AFTER.json"]==data["qualification/"+domain+"_BEFORE.json"]==data["qualification/"+domain+"_AFTER.json"],"complete bookend "+domain)
 sr=data["qualification/native/summary.json"];need(sha(sr)==I["summary_sha256"]==report["native_summary"]["sha256"],"whole native summary")
 summary=json.loads(sr)
 need(summary["status"]=="PASS"and summary["source_before"]==summary["source_after"]and summary["source_files_stable"]and summary["source_before"]["git_tree"]==I["core_tree"],"complete source identity")
 need(summary["artifact_before"]==summary["artifact_after"]and summary["observer_source_before"]==summary["observer_source_after"]and summary["retained_subjects_before"]==summary["retained_subjects_after"],"original artifact closure")
 need(len(summary["commands"])==3,"three original commands")
 for c in summary["commands"]:
  need(c["status"]=="COMPLETED"and c["returncode"]==0,"original command")
  for stream in("stdout","stderr"):
   b=data["qualification/native/"+c["label"]+"."+stream]
   need(len(b)==c[stream+"_retained_bytes"]and sha(b)==c[stream+"_sha256"],"original complete command stream")
 for name,h in summary["artifact_before"].items():need(sha(data["qualification/native/"+name])==h,"whole native artifact")
 fixture=data["qualification/native/fixture.inc"].decode();need(sha(fixture.encode())==I["fixture_inc_sha256"],"same complete portable fixture")
 texts={int(n):bytes(int(x)for x in body.split(","))for n,body in re.findall(r"static const unsigned char text_(\d+)\[\] = \{([0-9,]+)\};",fixture)}
 target_part=fixture.split("static const struct target targets[] = ",1)[1].split(";\n",1)[0]
 targets=list(re.finditer(r"\{\(const unsigned char \*\)\(uintptr_t\)&([A-Za-z0-9_]+), text_(\d+),(\d+),call_(\d+)\}",target_part))
 need(len(targets)==11 and set(texts)==set(range(11)),"11 actual C targets");names=[]
 for i,m in enumerate(targets):need(int(m[2])==int(m[4])==i and int(m[3])==len(texts[i]),"target indexes");names.append(m[1])
 case_part=fixture.split("static const struct test_case cases[] = ",1)[1].strip();pat=r"\{(\d+),\{([^{}]+)\},UINT64_C\((\d+)\)\}"
 matches=list(re.finditer(pat,case_part));need(len(matches)==868 and re.fullmatch(r"[{},;\s]*",re.sub(pat,"",case_part)),"complete868 C table");c_cases=[]
 for m in matches:
  args=[int(x)for x in re.findall(r"UINT64_C\((\d+)\)",m[2])]
  need(len(args)==6 and all(0<=x<1<<64 for x in args),"six u64 C inputs");c_cases.append((int(m[1]),args,int(m[3])))
 observed=data["qualification/native/native-observer.stdout"].decode().splitlines();need(len(observed)==912,"912 complete observer lines")
 cases={};maps={};loaded={}
 for line in observed:
  p=line.split()
  if p[0]=="case":
   need(len(p)==19,"whole x0/SP/x18/x19-x29 record");idx=int(p[1]);need(idx not in cases,"unique case");cases[idx]=[int(x,16)for x in p[2:]]
  elif p[0]=="mapping":
   need(len(p)==13 and p[2]in("before","after"),"mapping fields");k=(int(p[1]),p[2]);need(k not in maps,"unique mapping");maps[k]=[int(x)for x in p[3:]]
  elif p[0]=="text":
   need(len(p)==4 and p[2]in("before","after"),"text fields");k=(int(p[1]),p[2]);need(k not in loaded,"unique text");loaded[k]=bytes.fromhex(p[3])
  else:raise ValueError("unknown observer record")
 need(set(cases)==set(range(868))and len(maps)==len(loaded)==22,"complete native record inventory")
 exe=data["qualification/native/observer"];ft,syms,preferred=macho(exe,2);need(preferred is not None,"linked image base")
 expected=[];programs=[]
 for idx,name in enumerate(names):
  tick();raw=data["admission/transfer/subjects/fixtures/"+name+".core.json"];core=json.loads(raw)
  need(core["functions"][0]["name"]==name,"fixture name")
  canonical=json.dumps(core,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode();ch=sha(canonical)
  need(data["admission/transfer/subjects/canonical/"+ch+".core.json"]==canonical,"exact unique canonical Core")
  builds=[x for x in summary["builds"]if x["core_sha256"]==ch];need(len(builds)==1,"one original build");build=builds[0]
  obj=data["qualification/native/"+name+".o"]
  need(sha(obj)==build["object_sha256"]==build["native_build"]["object_sha256"]and build["native_build"]["object_inventory"]["defined"]==[name],"original build to object")
  tx,osym,_=macho(obj,1);need(tx["nreloc"]==0 and osym["_"+name]==tx["addr"]and tx["size"]==len(texts[idx]),"whole pure object function")
  code=obj[tx["offset"]:tx["offset"]+tx["size"]];need(code==texts[idx],"C expected equals entire object text")
  sym=syms["_"+name];need(ft["addr"]<=sym and sym+len(code)<=ft["addr"]+ft["size"],"linked function range")
  off=ft["offset"]+sym-ft["addr"];need(exe[off:off+len(code)]==code,"object equals final Mach-O")
  need(loaded[(idx,"before")]==loaded[(idx,"after")]==code,"actual whole RX before/after equals object/final")
  need(maps[(idx,"before")]==maps[(idx,"after")],"actual mapping stable")
  ptr,base,region,size,prot,maxprot,shared,inherit,offset,sharemode=maps[(idx,"before")]
  need(ptr-base==sym-preferred and region<=ptr and ptr+len(code)<=region+size and prot==5 and maxprot&prot==prot and not maxprot&~7 and shared==0 and inherit==1 and 1<=sharemode<=8,"Darwin mapping and final image address")
  rc=json.loads(data["admission/transfer/subjects/fixtures/"+name+".cases.json"])
  for c in rc:
   value=eval_core(core,c["arguments"]);need(value==c["expected"],"independent exact Core arithmetic")
   expected.append((idx,c["arguments"]+[0]*(6-len(c["arguments"])),value))
  programs.append({"name":name,"canonical_core_sha256":ch,"fixture_sha256":sha(raw),"cases":len(rc),"object_sha256":sha(obj),"function_text_bytes":len(code),"function_text_sha256":sha(code),"linked_function_offset":off,"loaded_image_offset":sym-preferred})
 need(expected==c_cases and len(expected)==868,"canonical Core/cases to actual C table")
 for idx,(_,args,value)in enumerate(expected):
  row=cases[idx];need(row[0]==row[1]==value,"typed/fullx0 equals independent Core")
  need(row[2]==row[3]and row[2]%16==0 and row[15]==row[16],"SP/x18 preserved")
  for reg in range(19,30):need(row[reg-15]==(0x13579bdf24680000|reg),"callee-saved register")
 need(not summary["whole_language_qualified"]and not summary["whole_release_qualified"]and not summary["observation"]["whole_abi_formally_proved"],"original finite scope")
 R.update(status="PASS_COMPLETE_ORIGINAL_868_REVIEW",source_pair=I["source_pair"],original_product_job=I["job_id"],original_native_seconds=terminal["external_elapsed_seconds"],original_outer_seconds=report["elapsed"],original_native_budget=90,original_outer_budget=180,original_cleanup_seconds=3,original_H_seconds=210,held_exact_native9_records=244,programs=programs,cases=868,independent_exact_integer_arithmetic=True,canonical_core_count=11,whole_macho_object_to_final_to_actual_RX=True,actual_mapping_records=22,actual_SP_and_x18_checks=868,actual_x19_to_x29_checks=9548,original_commands=3,source_files=len(summary["source_before"]["files"]),observer_sha256=sha(exe),complete_bookend_domains=["source","git","python"],scope={"whole_language":False,"whole_hardware_refinement":False,"whole_ABI":False,"FP_SIMD":False,"physical_page_exclusivity":False,"Linux_private_mapping_equivalence":False,"installation_or_restoration":False,"new_Core69_pair":False})
except BaseException as e:
 R["error"]={"type":type(e).__name__,"message":str(e)};traceback.print_exc()
finally:
 if archive_before is not None:
  try:
   b,s=read(I["zip"]["path"],I["zip"]["bytes"],I["zip"]["sha256"]);need(s==archive_before,"archive native9 closure")
  except BaseException as e:R["closure"].append(str(e))
 R["elapsed_seconds"]=time.monotonic()-START
 if R["closure"]or R["elapsed_seconds"]>=180:R["status"]="FAIL"
 ref=save("REPORT.json",wire(R));print(json.dumps({"status":R["status"],"report":ref,"elapsed_seconds":R["elapsed_seconds"],"error":R["error"],"closure":R["closure"],"products":0},sort_keys=True),flush=True)
sys.exit(0 if R["status"]=="PASS_COMPLETE_ORIGINAL_868_REVIEW"and time.monotonic()<DEADLINE else 1)
