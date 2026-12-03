#!/usr/bin/env python3
"""Actual Mac TCP controls for the Apple transport; no native/iOS product claim."""
from __future__ import annotations
import argparse, hashlib, hmac, ipaddress, json, os, pathlib, socket, struct, subprocess, sys, time, traceback

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source",type=pathlib.Path,required=True)
parser.add_argument("--expected-source",required=True)
parser.add_argument("--output",type=pathlib.Path,required=True)
args=parser.parse_args()
ROOT=args.source.resolve()
SOURCE=ROOT/"tools"
HARNESS=ROOT/"tests/fixtures/hia_apple_lan_transport_control.m"
OUT=args.output.resolve()
if OUT==ROOT or ROOT in OUT.parents:raise ValueError("evidence output must be outside immutable source")
OUT.mkdir(mode=0o700,parents=True,exist_ok=False)
def git(*arguments):
 return subprocess.check_output(["git","-C",str(ROOT),*arguments],text=True).strip()
SOURCE_ID={"head":git("rev-parse","HEAD"),"tree":git("rev-parse","HEAD^{tree}"),
           "tracked_worktree_clean":git("status","--porcelain","--untracked-files=no")==""}
if SOURCE_ID["head"]!=args.expected_source or not SOURCE_ID["tracked_worktree_clean"]:
 raise ValueError("the exact clean source checkout is required")
SOURCE_NAMES=("tools/hia_apple_lan_transport.h","tools/hia_apple_lan_transport.m",
              "tools/hia_apple_lan_client.py","tools/qualify_hia_apple_lan_transport.py",
              "tests/fixtures/hia_apple_lan_transport_control.m")
SOURCE_PINS={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCE_NAMES}
RECORDS=[]
PROCESSES=[]
KEYS=[]
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def save(name,x):
 p=OUT/name;p.write_bytes(canonical(x));return p
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def command(label,argv,timeout=90):
 t=time.monotonic();r=subprocess.run(argv,capture_output=True,timeout=timeout)
 (OUT/(label+".stdout")).write_bytes(r.stdout);(OUT/(label+".stderr")).write_bytes(r.stderr)
 row={"label":label,"argv":argv,"returncode":r.returncode,"elapsed_seconds":time.monotonic()-t,"stdout":pin(r.stdout),"stderr":pin(r.stderr)}
 save(label+".command.json",row);RECORDS.append(row);return r
def check(label,condition,**facts):
 if not condition:raise AssertionError(label)
 RECORDS.append({"control":label,"passed":True,**facts})
def read(p):return json.loads(p.read_bytes())
def get_ip():
 r=command("interface-inventory",["/sbin/ifconfig","en0"])
 for line in r.stdout.decode().splitlines():
  w=line.split()
  if len(w)>1 and w[0]=="inet":
   ip=ipaddress.ip_address(w[1])
   if ip in ipaddress.ip_network("10.0.0.0/8") or ip in ipaddress.ip_network("172.16.0.0/12") or ip in ipaddress.ip_network("192.168.0.0/16"):return str(ip)
 raise RuntimeError("No active private IPv4")
def create(label,lifetime=180,limit=40,ip=None):
 d=OUT/(label+"-private-session")
 r=command(label+"-create",[str(OUT/"transport-control"),"create",str(d),ip or IP,str(lifetime),str(limit)])
 check(label+"-session-created",r.returncode==0)
 s=read(d/"session.json");KEYS.append(bytes.fromhex(s["key"]))
 return d,s
def start(label,d):
 root=OUT/(label+"-custody");root.mkdir(mode=0o700)
 so=(OUT/(label+"-server.stdout")).open("wb");se=(OUT/(label+"-server.stderr")).open("wb")
 p=subprocess.Popen([str(OUT/"transport-control"),"serve",str(d),str(root)],stdout=so,stderr=se)
 PROCESSES.append((p,so,se))
 until=time.monotonic()+5
 while time.monotonic()<until and not (root/"ready.json").exists() and p.poll() is None:time.sleep(.01)
 if not (root/"ready.json").exists():raise RuntimeError((label,p.poll(),(OUT/(label+"-server.stderr")).read_text()))
 return p,root,read(d/"session.json")
def stop(p):
 if p.poll() is None:p.kill()
 p.wait(timeout=3)
def frame(s,seq,operation,session=None):
 payload=("\t".join([session or s["session"],str(seq),*operation])+"\n").encode("ascii")
 body=b"HIAPLAN1"+struct.pack("!I",len(payload))+payload
 return body+hmac.digest(bytes.fromhex(s["key"]),b"hepta.hia.apple-lan.request.v1\0"+body,"sha256")
def exact(sock,n):
 b=b""
 while len(b)<n:
  x=sock.recv(n-len(b))
  if not x:raise EOFError()
  b+=x
 return b
def response(sock,s,request,seq):
 head=exact(sock,12);assert head[:8]==b"HIAPLAR1"
 n=struct.unpack("!I",head[8:])[0];assert 0<n<=1048576
 b=exact(sock,n);mac=exact(sock,32)
 assert hmac.compare_digest(mac,hmac.digest(bytes.fromhex(s["key"]),b"hepta.hia.apple-lan.response.v1\0"+head+b,"sha256"))
 x=json.loads(b);assert x["schema"]=="hepta.hia.apple-lan-response.v1" and x["session"]==s["session"] and x["seq"]==seq
 assert x["request_sha256"]==hashlib.sha256(request).hexdigest()
 return x,head+b+mac
def exchange(label,s,seq,operation,raw=None,drop=False,expect_refusal=False):
 req=raw if raw is not None else frame(s,seq,operation)
 (OUT/(label+".request.bin")).write_bytes(req)
 sock=socket.create_connection((s["bind"],s["port"]),timeout=3);sock.settimeout(3)
 local=sock.getsockname();peer=sock.getpeername()
 sock.sendall(req);sock.shutdown(socket.SHUT_WR)
 rows=[];raw_responses=[]
 try:
  ack,ab=response(sock,s,req,seq);rows.append(ack);raw_responses.append(ab);assert ack["phase"]=="TRANSPORT_ACCEPTED"
  if drop:
   sock.setsockopt(socket.SOL_SOCKET,socket.SO_LINGER,struct.pack("ii",1,0));sock.close()
   row={"label":label,"status":"UNKNOWN_RESULT_BYTES_NOT_RECEIVED","request":pin(req),"responses":rows,"local":local,"peer":peer}
  else:
   result,rb=response(sock,s,req,seq);rows.append(result);raw_responses.append(rb)
   assert result["phase"] in ("RESULT","REFUSED");assert sock.recv(1)==b""
   row={"label":label,"request":pin(req),"responses":rows,"local":local,"peer":peer}
 except (EOFError,ConnectionResetError,BrokenPipeError) as e:
  if not expect_refusal:raise
  row={"label":label,"refused_before_ack":True,"exception":type(e).__name__,"request":pin(req),"responses":rows,"local":local,"peer":peer}
 finally:sock.close()
 (OUT/(label+".request.bin")).write_bytes(req)
 for i,b in enumerate(raw_responses):(OUT/(label+f".response-{i}.bin")).write_bytes(b)
 save(label+".json",row);RECORDS.append(row)
 return row
def wait_file(p):
 until=time.monotonic()+3
 while time.monotonic()<until and not p.exists():time.sleep(.01)
 assert p.exists()
def run():
 global IP
 IP=get_ip()
 base=["/usr/bin/xcrun","clang","-fobjc-arc","-fblocks","-std=gnu11","-Wall","-Wextra","-Werror","-Wno-deprecated-declarations","-Wno-incompatible-pointer-types","-I",str(SOURCE)]
 r=command("mac-compile",base+[str(SOURCE/"hia_apple_lan_transport.m"),str(HARNESS),"-framework","Foundation","-o",str(OUT/"transport-control")])
 check("mac-compile",r.returncode==0)
 sdk=command("ios-sdk-path",["/usr/bin/xcrun","--sdk","iphoneos","--show-sdk-path"]).stdout.decode().strip()
 r=command("ios-sdk-compile",["/usr/bin/xcrun","--sdk","iphoneos","clang","-target","arm64-apple-ios16.0","-isysroot",sdk,"-fobjc-arc","-fblocks","-std=gnu11","-Wall","-Wextra","-Werror","-Wno-deprecated-declarations","-I",str(SOURCE),"-c",str(SOURCE/"hia_apple_lan_transport.m"),"-o",str(OUT/"transport-ios.o")])
 check("ios-arm64-sdk-compile-only",r.returncode==0)
 d,s=create("primary")
 p,custody,s=start("initial",d)
 original={k:s[k] for k in ("session","key","created_ns","deadline_ns","boot")}
 row=exchange("status",s,1,["status"]);check("status-authenticated",row["responses"][-1]["result"]["status"]=="CONTROL_STATUS")
 r=command("duplicate-owner",[str(OUT/"transport-control"),"serve",str(d),str(OUT/"duplicate-owner-custody")])
 check("concurrent-owner-refused",r.returncode==125)
 invalid=[
  ("bad-mac",lambda b:b[:-1]+bytes([b[-1]^1])),
  ("wrong-session",lambda b:frame(s,2,["status"],session="0"*32)),
  ("trailing-byte",lambda b:b+b"x"),
  ("oversized",lambda b:b"HIAPLAN1"+struct.pack("!I",1025)),
  ("wrong-magic",lambda b:b"BADMAGIC"+b[8:]),
  ("unsupported-select",lambda b:frame(s,2,["select","9","0"])),
  ("noncanonical-number",lambda b:frame(s,"02",["status"])),
  ("oversized-native-domain",lambda b:frame(s,2,["run","oversize","sha-big","8","0","1025","a"*64,"b"*64])),
 ]
 for label,mutate in invalid:
  row=exchange(label,s,2,["status"],raw=mutate(frame(s,2,["status"])),expect_refusal=True)
  check(label+"-unaccepted",row.get("refused_before_ack") and not row["responses"] and read(d/"session.json")["last_seq"]==1)
 row=exchange("old-sequence",s,1,["status"],expect_refusal=True);check("old-sequence-refused",row.get("refused_before_ack"))
 core="a"*64;manifest="b"*64
 row=exchange("run-ack-reset",s,2,["run","case-1","sha-64","8","65","64",core,manifest],drop=True)
 check("reset-retains-unknown",row["status"]=="UNKNOWN_RESULT_BYTES_NOT_RECEIVED" and len(row["responses"])==1)
 wait_file(custody/"case-1.json")
 receipt_raw=(custody/"case-1.json").read_bytes()
 check("one-callback-after-reset",read(custody/"calls.json")["total"]==1)
 check("key-distinct-from-business-id",json.loads(receipt_raw)["identity"]["id"]=="sha-64")
 row=exchange("receipt-after-reset",s,3,["receipt","case-1"])
 check("original-receipt-after-reset",row["responses"][-1]["result"]==json.loads(receipt_raw) and read(custody/"calls.json")["total"]==1)
 before=read(d/"session.json");stop(p)
 # Preserve callback custody when cold-restarting the same server process.
 (custody/"ready.json").unlink()
 so=(OUT/"restart-server.stdout").open("wb");se=(OUT/"restart-server.stderr").open("wb")
 p=subprocess.Popen([str(OUT/"transport-control"),"serve",str(d),str(custody)],stdout=so,stderr=se);PROCESSES.append((p,so,se))
 wait_file(custody/"ready.json")
 s=read(d/"session.json")
 check("cold-restart-original-session-deadline",all(s[k]==v for k,v in original.items()) and s["last_seq"]==before["last_seq"] and s["connections"]==before["connections"])
 row=exchange("receipt-after-cold-restart",s,4,["receipt","case-1"])
 check("cold-restart-original-receipt-no-dispatch",row["responses"][-1]["result"]==json.loads(receipt_raw) and read(custody/"calls.json")["total"]==1)
 row=exchange("missing-receipt",s,5,["receipt","missing-key"])
 check("missing-receipt-hold-no-dispatch",row["responses"][-1]["phase"]=="REFUSED" and read(custody/"calls.json")["total"]==1)
 r=command("formal-client-status",[sys.executable,"-I","-B",str(SOURCE/"hia_apple_lan_client.py"),
    "--session-file",str(d/"session.json"),"--sequence","6","--operation","status",
    "--output",str(OUT/"formal-client-status")])
 formal=read(OUT/"formal-client-status/REPORT.json")
 check("formal-client-actual-authenticated-status",r.returncode==0 and formal["status"]=="AUTHENTICATED_STATUS_RECEIVED"
       and formal["transport_ack_received"] is True and formal["ios_device_qualification"] is False)
 stop(p)
 sd,ss=create("short",lifetime=3,limit=2)
 sp,sc,ss=start("short",sd)
 sp.wait(timeout=5)
 r=command("expired-restart",[str(OUT/"transport-control"),"serve",str(sd),str(OUT/"expired-custody")])
 check("deadline-never-renewed",sp.returncode==0 and r.returncode==125 and read(sd/"session.json")["deadline_ns"]==ss["deadline_ns"])
 cd,cs=create("cap",lifetime=10,limit=2)
 cp,cc,cs=start("cap",cd)
 exchange("cap-first",cs,1,["status"]);exchange("cap-second",cs,2,["status"]);cp.wait(timeout=3)
 r=command("cap-restart",[str(OUT/"transport-control"),"serve",str(cd),str(OUT/"cap-restart-custody")])
 check("connection-cap-survives-restart",cp.returncode==0 and r.returncode==125 and read(cd/"session.json")["connections"]==2)
 for label,addr in [("loopback","127.0.0.1"),("any","0.0.0.0"),("public","8.8.8.8")]:
  r=command(label+"-bind",[str(OUT/"transport-control"),"create",str(OUT/(label+"-private")),addr,"10","2"])
  check(label+"-bind-refused",r.returncode==125)
 # Refuse a symlink or a hard link to the private session state before any listen.
 for label,kind in [("symlink","symlink"),("hardlink","link")]:
  xd,xs=create(label,lifetime=10,limit=2)
  raw=xd/"session.json";other=xd/"original.json";raw.rename(other)
  if kind=="symlink":raw.symlink_to(other)
  else:os.link(other,raw)
  r=command(label+"-state",[str(OUT/"transport-control"),"serve",str(xd),str(OUT/(label+"-custody"))])
  check(label+"-state-refused",r.returncode==125)
 for field,value in [("last_seq",1.0),("connections",0.0),("deadline_ns",float(1)),("last_seq",True)]:
  label="invalid-number-"+field+"-"+str(value)
  xd,xs=create(label,lifetime=10,limit=2)
  xs[field]=value;(xd/"session.json").write_bytes(canonical(xs))
  r=command(label+"-state",[str(OUT/"transport-control"),"serve",str(xd),str(OUT/(label+"-custody"))])
  check(label+"-state-refused",r.returncode==125)
 return {"schema":"hepta.hia.apple-lan-mac-transport-controls.v1","status":"PASS_TRANSPORT_COMPONENT",
  "controls":sum(x.get("passed",False) for x in RECORDS),"records":RECORDS,
  "claims":{"actual_tcp":True,"actual_reset_after_ack":True,"actual_process_cold_restart":True,
    "original_deadline_and_connection_cap":True,"hmac_negative_controls":True,"native_business_execution":False,
    "ios_device_execution":False,"ios_device_network_recovery_qualified":False,"hard_native_cpu_wall_as_qualified":False}}
started=time.monotonic()
try:report=run()
except BaseException as e:
 report={"status":"FAIL","error":repr(e),"traceback":traceback.format_exc(),"records":RECORDS,"server_returncodes_before_cleanup":[p.poll() for p,so,se in PROCESSES]}
finally:
 for p,so,se in PROCESSES:
  stop(p);so.close();se.close()
report["elapsed_seconds"]=time.monotonic()-started
report["source"]=SOURCE_ID
report["source_files_sha256"]=SOURCE_PINS
report["source_retained_unchanged"]=(git("rev-parse","HEAD")==SOURCE_ID["head"] and
 git("status","--porcelain","--untracked-files=no")=="" and
 {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCE_NAMES}==SOURCE_PINS)
if not report["source_retained_unchanged"]:
 report["status"]="FAIL";report["error"]="exact source changed during controls"
save("REPORT.json",report)
# Public report deliberately contains no session HMAC key.
raw=(OUT/"REPORT.json").read_bytes()
assert all(k.hex().encode() not in raw for k in KEYS)
print(json.dumps({"status":report["status"],"report":str(OUT/"REPORT.json"),"report_pin":pin(raw),"controls":report.get("controls"),"error":report.get("error")}))
sys.exit(0 if report["status"]=="PASS_TRANSPORT_COMPONENT" else 1)
