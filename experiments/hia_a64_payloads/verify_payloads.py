"""Review the retained phone, compiler, scalar, stock and aligned observations offline."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
RESULT=HERE/"result"
PINS={
    "phone/results.json": "402ef5686c86cec6e7f24b6fa857e88b1fc859efad7d0265556f7213a5efc1e0",
    "phone/trace.json": "a256d10812b5abea1e5f8d5608786a49e631b905996ddab5a7d5ed2726cf3c84",
    "linux/cross.json": "9ce554e00674b1a9a8f6663aee90ccd32343aeb3a5756b9d8bf329f5b4b21289",
    "full/results.json": "3cbe1e81e5c57ebc03de50ae14daefdda67fc0d29e1caaf337ba3d72c32d7654",
    "full/inventory.json": "14de311c3dbb7f5643b3c2d23bc928db096a00ab5f6f0bc0f8fae33c57aedf05",
    "binding.json": "d43add83e61fba6a331a078bfa5dc824e2e2313372fd17ff2e54ad3576fa6d05",
    "roles/roles.json": "d49fb6640fddfc5cb3ecef5222b75acfcf619c18aa14d86d0328ccfd2242f848",
    "aligned/aligned.json": "d025445fd21da2e3702dbb50a5ad45e348c9ad4bcb2e336ebf90f721df39c7ef"
}
M3="763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
EMPTY=sha256(b"").hexdigest()


def need(ok,label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sha(content):
    return sha256(content).hexdigest()


def record(data):
    return sha((json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode())


def elapsed(n):
    return type(n) is int and 0<n<20000000000


def read(folder=RESULT):
    docs={}
    for name,expected in PINS.items():
        data=(folder/name).read_bytes()
        need(sha(data)==expected,"retained "+name)
        docs[name]=json.loads(data)
    return docs


def verify(docs):
    mobile=docs["phone/results.json"]
    trace=docs["phone/trace.json"]
    first=record(mobile)
    cross=docs["linux/cross.json"]
    full=docs["full/results.json"]
    inventory=docs["full/inventory.json"]
    stock=docs["roles/roles.json"]
    x=docs["aligned/aligned.json"]
    bind=docs["binding.json"]
    need(bind["changed_fields"]==["device.transport_id"] and all(bind[k] is True for k in
         ("existing_adb","previous_manifest_unchanged","profile_confirmed","same_authorized_boot",
          "shell_v2","single_authorized_device")),"same physical binding")
    need(trace["results_sha256"]==first==cross["trial"]==stock["phone"]==x["phone"] and
         trace["counts"]=={"python":1,"git":60,"adb":77} and
         trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
         trace["manifest_keys"]==["adb","device"] and cross["clean"] is True,"original phone and Linux receipts")
    need(cross["calls"]=={"host":4,"x86-m3":5,"x86-cross":79,"x86-partition":62,"edited":3} and
         len(cross["samples"])==153 and all(elapsed(n) for n in cross["samples"]),"original cross replay")
    need(mobile["exports"]==full["exports"] and mobile["exports"]["x86-m3"]==[628650,M3] and
         stock["compiler"]==x["chain"]["seed"]==cross["executables"]["x86-m3"]["sha256"]==M3,"phone M3")
    for profile,n,adb,count in ((mobile,83105185,77,234),(full,217647928,84,235)):
        info=profile["device"]
        calls=profile["host_process_requests"]
        need(info["api"]==36 and info["abi"]=="arm64-v8a" and info["pin_rechecked"] is True and
             info["cleanup_confirmed"] is True and "failure" not in info and "incomplete" not in profile and
             info["stdout_bytes"]==2948143 and len(info["sources"])==4,"verified Android")
        need(calls["adb"]==adb and sum(v for k,v in calls.items() if k.startswith("git-"))==60 and
             profile["git_sha256"]==trace["binaries"]["git"] and profile["adb_sha256"]==trace["binaries"]["adb"]
             and profile["suite"]["stream_bytes"]==n and profile["suite"]["controls"]=={"badseed":91,"badchild":92}
             and len(profile["samples"])==count,"launches and complete stream")
        need([g["generation"] for g in profile["generations"]]==[1,2,3] and
             all(elapsed(g["elapsed_ns"]) and g["before"]==g["after"] and
                 g["product"]==profile["exports"]["restored"][1] for g in profile["generations"]),"fixed point")
    need(mobile["suite"]["stream_sha256"]!=full["suite"]["stream_sha256"] and
         mobile["device"]["stdout_sha256"]!=full["device"]["stdout_sha256"] and
         mobile["device"]["sources"]==full["device"]["sources"] and mobile["plan"]["objects"]==full["plan"]["objects"]
         and full["plan"]["files"]==179 and full["plan"]["upload_bytes"]==12767172,"fresh expanded suite")
    need(record(inventory)==PINS["full/inventory.json"]==full["inventory"]==stock["inventory"]==x["inventory"]
         and record(full)==x["android"] and stock["clean"] is True and x["clean"] is True,"shared observations")
    own=full["sources"]["own"]
    need(own=={f:digest(HERE/f) for f in ("support.py","workload_cli.py","device_trial.py")}
         and x["driver"]==digest(HERE/"aligned.py") and x["observer"]==digest(HERE/"observe.c")
         and stock["driver"]==digest(HERE/"linux_roles.py"),"same observer sources")
    m=full["measurements"]
    links=inventory["links"]
    need(set(links)==set(full["plan"]["objects"]) and len(links)==len(m["links"])==11 and
         all(v["obj"]==full["plan"]["objects"][k] and v["image"]["file_bytes"]==65536
             for k,v in links.items()) and all(elapsed(t) for t,_ in m["links"]),"linked device objects")
    vectors=Counter()
    for row,ns in zip(inventory["vectors"],m["vectors"],strict=True):
        need(len(ns)==row[3] and 1<=len(ns)<=128 and all(map(elapsed,ns)),"scalar batch")
        vectors[row[0]]+=len(ns)
    need(vectors=={k:v["cases"] for k,v in links.items()} and sum(vectors.values())==868,"scalar coverage")
    need(len(stock["ns"])==588 and all(map(elapsed,stock["ns"])) and len(stock["images"])==62 and
         set(stock["images"])==set(x["links"]),"all native images")
    refused={k for k,v in stock["images"].items() if v[2]==2}
    need(refused=={"role-agent_response_schema","role-mcp_input_diagnostic","role-mcp_sdk_request",
                   "role-mcp_service_setup"},"stock limitations")
    for key,entry in stock["images"].items():
        need(entry[0]==x["links"][key][1] and
             (entry[2:]==[2,0,EMPTY] if key in refused else entry[2]==0 and entry[3]>0),"same sources")
    need({k for k,v in x["links"].items() if v[0]=="HBR1"}==refused-{"role-agent_response_schema"} and
         all(len({x["chain"][k+str(i)] for i in range(1,4)})==1 for k in ("wide","bounded")),"wide builds")
    raw=iter(stock["calls"])
    seen=set()
    status=Counter()
    changed=0
    for request,role,observed in zip(inventory["roles"],m["roles"],x["samples"],strict=True):
        key,label,n,msg,process,rc,size,h,steps=request
        need(key in x["links"] and (key,label) not in seen and label=="input"+str(len(seen)%8),"ordered requests")
        seen.add((key,label))
        need(observed[:2]==request[:2] and observed[3]==rc and observed[5:8]==[role[1],size,h],
             "Linux and Android return, output and change flag")
        if process==86:
            need(observed[2:6]==[-4,None,0,0] and role==[0,0] and size==0 and h==EMPTY,"same guard")
        else:
            need(observed[2]==0 and elapsed(observed[4]) and elapsed(role[0]) and role[1] in (0,1) and
                 (process==0 and rc==size or process==75 and rc>1048576 and size==0 and h==EMPTY),
                 "native return")
        if key not in refused:
            old=next(raw)
            need(old[:2]==[key,label] and old[3]==size and old[5]==h and
                 (process,old[2]) in ((0,0),(75,2),(75,3),(86,-4)),"stock result")
            if old[4]!=h:
                need(role[1]==1 and size>0 and old[4]==sha(bytes(size)) and h==sha(b"\xa5"*size),
                     "exact unchanged buffer")
                changed+=1
        status[process]+=1
    need(len(seen)==496 and next(raw,None) is None and len(stock["calls"])==464 and
         status=={0:304,75:136,86:56} and changed==136,"all comparisons")
    return dict(role_processes=len(seen),returns=status[0],refusals=status[75],guards=status[86],
                scalar_objects=len(links),scalar_cases=sum(vectors.values()),stock_compile_failures=len(refused),
                unchanged_fill_differences=changed,aligned_differences=0)


if __name__=="__main__":
    print(json.dumps(verify(read()),sort_keys=True))
