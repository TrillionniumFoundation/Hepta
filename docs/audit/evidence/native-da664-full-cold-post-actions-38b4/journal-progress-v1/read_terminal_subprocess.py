import ast,base64,hashlib,json,pathlib,struct
R=pathlib.Path("/tmp/native-da664-journal-reader-v3")
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
src=(R/"subprocess.py").read_bytes();assert pin(src)["git_blob"]=="0a62c83f75cd09333f9bb6ff453811253786df85"
t=ast.parse(src);s=ast.literal_eval(next(n.value for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="SOURCE" for x in n.targets)))
fs={n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body}
owner=pathlib.Path("/tmp/native1913-da664-fullcold-originals-49550659308-v3/members/chain/cold/process-owner.receipt").read_bytes();oh=struct.unpack_from("<32Q",owner)
r=json.loads((R/"RESULT-diagnostic-v4.json").read_text());rows=[]
for p in r["phases"]:
 last=p["tail"][-1];b=base64.b64decode(last["result_prefix_base64"]);h=struct.unpack_from("<8Q",b);assert len(b)==439 and h[1:7]==(0,0,128,8,0,239)
 receipt=b[64:192];rh=struct.unpack("<16Q",receipt);request=b[200:];qh=struct.unpack_from("<16Q",request)
 assert rh[1]==(1<<64)-256 and rh[2]==1 and rh[4]==0 and rh[15]==0 and qh[2]==oh[5]
 rows.append({"phase":p["label"],"node_index":last["index"],"op":last["op"],"journal_status":last["status"],"whole_result":pin(b),"whole_result_base64":base64.b64encode(b).decode(),"receipt":pin(receipt),"receipt_qwords":rh,"request":pin(request),"request_qwords":qh,"root_owner_deadline_ns":oh[5],"same_absolute_deadline":True,"source_interpretation":{"subprocess_return_sentinel":-256,"stop_reason":1,"target_child_pid":0,"target_child_reaped":0,"capture_complete":rh[12],"stream_fsync_complete":rh[13],"subprocess_owner_elapsed_ns":rh[14],"target_child_was_not_forked":True,"pre_fork_deadline_branch":"prepare_owner phase14 now >= uint(s,16)"}})
out={"schema":"hepta.original-failed-cold-terminal-subprocess-readback.v1","run_id":49550659308,"original_owner":pin(owner),"subprocess_author":pin(src),"phase14_and_encoder_full_sources":{"prepare_owner":fs["prepare_owner"],"encode_receipt":fs["encode_receipt"]},"rows":rows,"product_execution":False,"failure_classification":"Both terminal native executions use the full-cold absolute deadline and record the existing pre-fork deadline branch; not a leaf compiler result mismatch.","all_original_failure_results_preserved":True}
raw=(json.dumps(out,indent=2,sort_keys=True)+"\n").encode();(R/"TERMINAL_SUBPROCESS_READBACK.json").write_bytes(raw);print(json.dumps({"pin":pin(raw),"deadlines":[x["request_qwords"][2] for x in rows],"root_deadline":oh[5],"rows":[{"phase":x["phase"],**x["source_interpretation"]} for x in rows]}))
