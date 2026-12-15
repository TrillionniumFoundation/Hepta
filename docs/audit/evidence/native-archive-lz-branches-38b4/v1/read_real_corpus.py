"""Read exact full LZ chunks from original journals; no product execution."""
from pathlib import Path
import base64,collections,hashlib,json,struct,zipfile
ROOT=Path(__file__).resolve().parent
ZIP=Path("/tmp/native1913-da664-fullcold-originals-49550659308-v3/original.zip")
COUNTS=Path("/tmp/native-da664-resource-read-v1/CODEC_COUNTS.json")
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
expected=json.loads(COUNTS.read_bytes());assert expected["passed"]
rows={r["phase"]:r for r in expected["rows"]}
phases=("original-signed","modified-signed","original-scalar-casts","modified-scalar-casts")
out={"schema":"native.archive-lz-branches.real-corpus.v1","scope":"complete selected encoded chunks only; no phase qualification","original_archive":{"bytes":212372123,"sha256":"4fb961040678fbca6622ca893dce5b29f84443601d53fa491aa8aa556f9d3455","git_blob":"bcf5534505ea02a13b777db70e33ca9413df7cf9"},"codec_counts":pin(COUNTS.read_bytes()),"journals":{},"samples":[]}
with zipfile.ZipFile(ZIP) as z:
 for phase in phases:
  name="chain/cold/qualification/"+phase+"/evidence.hiaqj"
  raw=z.read(name);assert pin(raw)==rows[phase]["journal"],phase
  out["journals"][name]=pin(raw)
  first=[];last=collections.deque(maxlen=4);at=0;ordinal=0
  while at<len(raw):
   assert len(raw)-at>=33
   magic=raw[at:at+8];size,payload,mode=struct.unpack_from("<3Q",raw,at+8)
   assert magic in (b"HIAQAZ01",b"HIAQAZ02",b"HIAQAZ03")
   advance=40 if magic==b"HIAQAZ03" else payload+32
   assert 33<=advance<=65536 and advance<=len(raw)-at
   if magic==b"HIAQAZ02" and mode==2:
    selected=(at,advance,ordinal,size)
    if len(first)<4:first.append(selected)
    last.append(selected);ordinal+=1
   at+=advance
  assert at==len(raw)
  selected={row[0]:row for row in first+list(last)}
  for offset,length,index,size in sorted(selected.values()):
   body=raw[offset:offset+length]
   out["samples"].append({"journal":name,"physical_offset":offset,"direct_lz_ordinal":index,"decoded_size":size,"encoded":pin(body),"base64":base64.b64encode(body).decode()})
assert len(out["samples"])==32
text=json.dumps(out,sort_keys=True,indent=2)+"\n"
(ROOT/"REAL_CORPUS.json").write_text(text)
print(json.dumps({"corpus":pin(text.encode()),"samples":len(out["samples"]),"encoded_bytes":sum(r["encoded"]["bytes"] for r in out["samples"]),"native_executed":False}))
