"""Read completed component evidence only; execute no project artifacts."""
import base64,hashlib,json,sys,time,zipfile
from pathlib import Path
started=time.monotonic();root=Path(sys.argv[1]).resolve(strict=True);evidence=root/"evidence"
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def emit(name,raw):
    encoded=base64.b64encode(raw).decode();parts=[encoded[i:i+4096] for i in range(0,len(encoded),4096)]
    print("HIA_READBACK_FILE "+json.dumps({"path":name,**pin(raw),"parts":len(parts)},sort_keys=True),flush=True)
    for n,part in enumerate(parts):
        print("HIA_READBACK_PART "+json.dumps({"path":name,"index":n,"data":part},sort_keys=True),flush=True)
selected={};total=0
for folder in (root/"preparation",evidence):
    if not folder.exists():continue
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or "tmp" in path.relative_to(root).parts:continue
        rel=str(path.relative_to(root))
        name=path.name
        take=(name in {"REPORT.json","FINAL.json","ERROR.txt","PUBLICATION_ERROR.txt",
                       "FINAL_SOURCE_ROWS.json","PUBLICATION_FILES.json","PUBLICATION_PAYLOAD.zip",
                       "DISCOVERED.json","SOURCE_COMMIT.raw","SLOTS_write.json","SLOTS_check.json"}
              or name.startswith("OWNER") or name=="RETURNED.json"
              or name.endswith((".REQUEST.json",".RETURNED.json",".stdout",".stderr")))
        if not take:continue
        raw=path.read_bytes();total+=len(raw)
        if total>16777216 or time.monotonic()-started>=120:
            raise ValueError("bounded readback domain exceeded")
        selected[rel]=raw
with zipfile.ZipFile(root/"SELECTED_ORIGINALS.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
    for name,raw in selected.items():archive.writestr(name,raw)
    archive.writestr("INDEX.json",(json.dumps({name:pin(raw) for name,raw in selected.items()},sort_keys=True,indent=2)+"\n").encode())
raw=(root/"SELECTED_ORIGINALS.zip").read_bytes()
with zipfile.ZipFile(root/"SELECTED_ORIGINALS.zip") as archive:
    if archive.testzip() is not None:raise ValueError("readback CRC failed")
    for name,expected in selected.items():
        if archive.read(name)!=expected:raise ValueError("readback complete member differs")
emit("SELECTED_ORIGINALS.zip",raw)
print("HIA_READBACK_SUMMARY "+json.dumps({"project_executions":0,"files":len(selected),"selected_bytes":total,
      "archive":pin(raw),"seconds":time.monotonic()-started},sort_keys=True),flush=True)
