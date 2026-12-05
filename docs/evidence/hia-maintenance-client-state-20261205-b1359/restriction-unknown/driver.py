"""Read normal client configuration only; never create a thread or submit a turn."""
from hashlib import sha256
import importlib.util,json,os,selectors,stat,subprocess,sys,time,traceback
from pathlib import Path
request_path,owner_request_path=sys.argv[1:]
cfg=json.loads(Path(request_path).read_bytes())
owner_raw=Path(owner_request_path).read_bytes();owner=json.loads(owner_raw)
deadline=owner["deadline_ns"]
record={"schema":"hepta.actual-client-configuration-read.v1","passed":False,"model_requests":0,
 "thread_starts":0,"turn_starts":0,"credential_copies":0,"raw_client_config_retained":False,
 "raw_client_stderr_retained":False,"notifications":[],"response_pins":[],"sent":[]}
process=None
selector=selectors.DefaultSelector()
active={}
hashes={name:sha256() for name in ("stdout","stderr")}
sizes={"stdout":0,"stderr":0}
pending=b""
def need(v,m):
 if not v:raise ValueError(m)
def wire(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def send(row):
 need(time.monotonic_ns()<deadline,"original config deadline exhausted")
 need(row["method"] in ("initialize","initialized","config/read","configRequirements/read"),"configuration-only method")
 raw=wire(row);process.stdin.write(raw);process.stdin.flush()
 record["sent"].append({"method":row["method"],"id":row.get("id"),"pin":pin(raw)})
def read_chunks(until_eof=False):
 global pending
 remaining=(deadline-time.monotonic_ns())/1e9
 need(remaining>0,"original config deadline exhausted")
 for key,_ in selector.select(min(.1,remaining)):
  name=key.data;chunk=os.read(key.fileobj.fileno(),65536)
  if not chunk:
   selector.unregister(key.fileobj);active.pop(name,None);continue
  hashes[name].update(chunk);sizes[name]+=len(chunk)
  need(sizes[name]<=(16<<20 if name=="stdout" else 4<<20),"bounded configuration stream exceeded")
  if name=="stdout":
   pending+=chunk
   need(len(pending)<=2<<20,"bounded protocol buffer exceeded")
def observe_notification(row,line):
 # rust-v0.159.2 wraps notifications with the optional emittedAtMs timestamp.
 need(type(row)is dict and set(row) in ({"method","params"},{"method","params","emittedAtMs"})
  and type(row["params"])is dict
  and row["method"] in ("account/updated","configWarning","remoteControl/status/changed","account/gatewayOAuth/changed")
  and ("emittedAtMs" not in row or type(row["emittedAtMs"])is int and row["emittedAtMs"]>=0),
  "unexpected configuration notification or server request")
 record["notifications"].append({"method":row["method"],"pin":pin(line+b"\n")})
 need(len(record["notifications"])<=64,"bounded configuration notifications exceeded")
def response(expected):
 global pending
 while True:
  while b"\n" in pending:
   line,pending=pending.split(b"\n",1)
   need(0<len(line)<=1<<20,"complete bounded configuration line")
   row=profile.strict_json(line)
   need(type(row)is dict,"RPC object required")
   if "id" in row:
    need(set(row)=={"id","result"} and type(row["id"])is int and row["id"]==expected
     and type(row["result"])is dict,"expected original configuration result absent")
    record["response_pins"].append({"id":expected,**pin(line+b"\n")})
    return row["result"]
   observe_notification(row,line)
  need("stdout" in active,"client exited before complete configuration")
  read_chunks()
try:
 need(owner["schema"]=="hepta.hia.selfhost-process-owner.v1" and
  owner["implementation_sha256"]=="36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
  and owner["qualification_seconds"]==180 and owner["cleanup_seconds"]==3
  and owner["started_ns"]<=time.monotonic_ns()<deadline,"original owner interval differs")
 parent=Path("/proc/"+str(os.getppid())+"/cmdline").read_bytes().rstrip(b"\0").split(b"\0")
 need(parent[-4:]==[b"--request",os.fsencode(owner_request_path),b"--request-sha256",sha256(owner_raw).hexdigest().encode()],
  "configuration child lacks original live owner")
 source=Path(cfg["profile"]).read_bytes()
 need(pin(source)["sha256"]=="d9dab264dd18a6c88462cc8f632fc24f9cff562a33e752eb7f570357870b6083","captured configuration helper differs")
 import types
 profile=types.ModuleType("_actual_client_configuration");profile.__file__=cfg["profile"]
 sys.modules[profile.__name__]=profile
 exec(compile(source,cfg["profile"],"exec"),profile.__dict__)
 argv=profile.configuration_command(cfg["binary"],cfg["model"],Path(cfg["output"]))
 need("--ignore-user-config" not in argv,"normal app-server config cannot claim ignored user config")
 record["argv"]=argv
 process=subprocess.Popen(argv,cwd=cfg["cwd"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
 record["client_pid"]=process.pid
 for name in ("stdout","stderr"):
  pipe=getattr(process,name);os.set_blocking(pipe.fileno(),False);selector.register(pipe,selectors.EVENT_READ,name);active[name]=pipe
 requests=profile.configuration_requests(cfg["cwd"])
 requests[0]["params"]["capabilities"]["explicitGatewayOauth"]=True
 record["explicit_gateway_oauth_requires_separate_login"]=True
 record["phase"]="CONFIGURATION_RESTRICTION_DIAGNOSIS_NOT_MAINTENANCE_CELL"
 send(requests[0]);initial=response(0)
 need(type(initial.get("userAgent"))is str,"ordinary initialization response missing")
 record["initialization"]={"user_agent_sha256":sha256(initial["userAgent"].encode()).hexdigest()}
 send(requests[1])
 send(requests[3]);requirements=response(2)
 send(requests[2]);configuration=response(1)
 effective=configuration.get("config",{})
 expected_restrictions={"approval_policy":"never","sandbox_mode":"read-only","web_search":"disabled",
  "mcp_servers":{},"project_doc_max_bytes":0}
 record["capability_restriction_observation"]={
  key:{"observed_type":type(effective.get(key)).__name__,"equal_expected":effective.get(key)==expected,
       "exact_integer_if_required":type(effective.get(key))is int if key=="project_doc_max_bytes" else None}
  for key,expected in expected_restrictions.items()}
 servers=effective.get("mcp_servers")
 if type(servers)is dict:
  names=sorted(servers)
  record["mcp_configuration_observation"]={"entries":len(names),
   "enabled_true":sum(type(v)is dict and v.get("enabled")is True for v in servers.values()),
   "enabled_false":sum(type(v)is dict and v.get("enabled")is False for v in servers.values()),
   "enabled_unspecified":sum(type(v)is dict and "enabled" not in v for v in servers.values()),
   "name_list_pin":pin(profile.encoded(names)),"credentials_or_server_values_recorded":False}
  import re
  if all(type(name)is str and re.fullmatch(r"[A-Za-z0-9_-]{1,128}",name) for name in names):
   path=Path(cfg["output"])/"mcp-configuration-names.json"
   fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
   with os.fdopen(fd,"wb") as stream:
    stream.write(profile.encoded(names));stream.flush();os.fsync(stream.fileno())
   record["private_server_name_list"]={"path":str(path),**pin(profile.encoded(names))}
 record["projection"]=profile.validate_configuration(configuration,requirements,model=cfg["model"])
 record["managed_requirements_canonical_pin"]=pin(profile.encoded(requirements))
 record["effective_configuration_canonical_pin"]=pin(profile.encoded(configuration))
 record["normal_user_and_project_configuration_active"]=True
 record["same_process_inference_executed"]=False
 process.stdin.close()
 while active:
  read_chunks(until_eof=True)
  while b"\n" in pending:
   line,pending=pending.split(b"\n",1)
   observe_notification(profile.strict_json(line),line)
 need(not pending,"configuration output incomplete after EOF")
 remaining=(deadline-time.monotonic_ns())/1e9
 need(remaining>0,"original deadline before client wait")
 process.wait(timeout=remaining)
 record["client_returncode"]=process.returncode
 need(process.returncode==0,"ordinary client configuration process did not exit normally")
 record["passed"]=True
except BaseException as exc:
 record["error"]={"type":type(exc).__name__,"frames":[{"file":Path(x.filename).name,"line":x.lineno,"function":x.name}
  for x in traceback.extract_tb(exc.__traceback__)]}
 if type(exc)is ValueError:record["validation_error"]=str(exc)
finally:
 if process is not None:
  if process.stdin and not process.stdin.closed:
   try:process.stdin.close()
   except BrokenPipeError:pass
  record["client_returncode_observed"]=process.poll()
  for name in ("stdout","stderr"):
   pipe=getattr(process,name)
   if pipe:pipe.close()
 selector.close()
 record["original_stream_pins"]={name:{"bytes":sizes[name],"sha256":hashes[name].hexdigest()} for name in hashes}
 record["streams_complete"]=bool(process is not None and not active)
 record["remaining_stream_names"]=sorted(active)
 print(json.dumps(record,sort_keys=True,indent=2),flush=True)
raise SystemExit(0 if record["passed"] else 1)
