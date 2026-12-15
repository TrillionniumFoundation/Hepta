"""Independently read four fixed public Git chunks; execute no product."""
from pathlib import Path
from hashlib import sha1, sha256
import io, json, os, ssl, time, urllib.request, zipfile

PERSIST = Path("/workspace/scratch/38b49c2e4241/runtime-38b4/cold-data-transport/completed")
ROOT = Path("/tmp/runtime-19a-public-zip-readback-38b4-v1")
COMMIT = "8f3b722c7fe38498dcb53a973c82ba95865fde88"
PREFIX = "docs/audit/evidence/disposable-child-io-cold-19a-38b4/raw-zip/"
EXPECTED = {"bytes":61946206,"sha256":"b653676ebd21aa70c5473f40b3b084438d8f2c4fa00735018b6aade9b0753c30","git_blob":"5c1d865ef51db7f3a1233f8ad93f755eb5cc6559"}
start = time.monotonic()
report = {"schema":"hepta.audit.original-zip-public-chunk-readback.v1","status":"HOLD","source_commit":COMMIT,"native_executions":0,"parts":[]}
def require(ok, text):
    if not ok:
        raise ValueError(text)
def merkle(entries):
    root={}
    for entry in entries:
        node=root
        names=entry["path"].split("/")
        for name in names[:-1]:
            node=node.setdefault(name,{})
        require(names[-1] not in node,"duplicate tree path")
        node[names[-1]]=entry
    def walk(node):
        rows=[]
        for name,value in node.items():
            if "sha" in value:
                rows.append((name.encode(),value["mode"],value["sha"]))
            else:
                rows.append((name.encode()+b"/","40000",walk(value)))
        raw=b""
        for sortname,mode,digest in sorted(rows):
            name=sortname[:-1] if mode=="40000" else sortname
            raw+=mode.encode()+b" "+name+b"\0"+bytes.fromhex(digest)
        return sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    return walk(root)
try:
    result=json.loads((PERSIST/"result.json").read_bytes())
    require(result["status"]=="PASS" and result["archive"]==EXPECTED,"transport identity")
    tree=json.loads((PERSIST/"published-tree.json").read_bytes())
    require(not tree["truncated"] and tree["sha"]=="1457c73d820965e34a176975d8a18f2080308afc","tree header")
    entries=[e for e in tree["tree"] if e["type"]=="blob"]
    require(len(entries)==64 and merkle(entries)==tree["sha"],"complete published Merkle")
    report["published_tree"]={"sha":tree["sha"],"files":64,"bytes":sum(e["size"] for e in entries),"merkle_verified":True}
    space=os.statvfs("/tmp")
    require(space.f_bavail*space.f_frsize > EXPECTED["bytes"]+(16<<20),"insufficient disposable data cache")
    ROOT.mkdir(mode=0o700,exist_ok=False)
    output=ROOT/"original-artifact.zip"
    context=ssl.create_default_context(cafile="/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem")
    full_sha=sha256()
    full_git=sha1(b"blob "+str(EXPECTED["bytes"]).encode()+b"\0")
    with output.open("xb") as dst:
        total=0
        for i,row in enumerate(result["parts"]):
            require(row["path"]==f"original-artifact.zip.part{i:03d}" and row["offset"]==total,"part order")
            url="https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/"+COMMIT+"/"+PREFIX+row["path"]
            part_sha=sha256()
            part_git=sha1(b"blob "+str(row["bytes"]).encode()+b"\0")
            count=0
            with urllib.request.urlopen(url,context=context,timeout=60) as response:
                while True:
                    chunk=response.read(1<<20)
                    if not chunk:
                        break
                    count+=len(chunk)
                    require(count<=row["bytes"],"part exceeds fixed extent")
                    part_sha.update(chunk); part_git.update(chunk)
                    full_sha.update(chunk); full_git.update(chunk); dst.write(chunk)
            require(count==row["bytes"] and part_sha.hexdigest()==row["sha256"] and part_git.hexdigest()==row["git_blob"],"public chunk bytes differ")
            total+=count
            report["parts"].append({**row,"independent_public_readback":True})
    actual={"bytes":total,"sha256":full_sha.hexdigest(),"git_blob":full_git.hexdigest()}
    require(actual==EXPECTED,"whole original ZIP differs")
    report["archive"]=actual
    with zipfile.ZipFile(output) as z:
        infos=z.infolist()
        require(len(infos)==2002 and len({i.filename for i in infos})==2002,"ZIP member count differs")
        require(sum(i.file_size for i in infos)==275128543 and z.testzip() is None,"ZIP full CRC/extent differs")
        require(not set(result["missing_hidden_source_members"]).intersection(i.filename for i in infos),"hidden-file omission changed")
    report["all_original_member_crc_verified"]=True
    report["members"]=2002
    report["expanded_bytes"]=275128543
    report["three_hidden_source_omissions_preserved"]=True
    report["status"]="PASS"
except Exception as error:
    report["error_type"]=type(error).__name__
    report["error"]=str(error)
finally:
    report["elapsed_seconds"]=time.monotonic()-start
    raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
    with (PERSIST/"INDEPENDENT-PUBLIC-READBACK.json").open("xb") as f:
        f.write(raw)
    print(json.dumps({"status":report["status"],"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"git_blob":sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"result":str(PERSIST/"INDEPENDENT-PUBLIC-READBACK.json")},sort_keys=True),flush=True)
raise SystemExit(0 if report["status"]=="PASS" else 1)
