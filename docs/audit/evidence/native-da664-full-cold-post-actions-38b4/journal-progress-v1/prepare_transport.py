import hashlib,json,pathlib,zipfile,struct
R=pathlib.Path("/tmp/native1913-da664-fullcold-originals-49550659308-v3")
O=pathlib.Path("/tmp/native-da664-journal-reader-v3")
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
m=json.loads((R/"MANIFEST.json").read_text());rows={r["path"]:r for r in m["members"]}
chosen=[]
for label in ("original-scalar-casts","modified-scalar-casts"):
 chosen += ["chain/cold/qualification/"+label+"/evidence.hiaqj","chain/cold/source/examples/hia_bootstrap/cold_plans/"+label+".hiacases"]
with zipfile.ZipFile(R/"original.zip") as z:
 for n in chosen:
  b=z.read(n);assert all(pin(b)[k]==rows[n][k] for k in pin(b));p=O/"inputs"/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
d={"schema":"hepta.failed-fullcold-scalar-journal-originals.v1","run_id":49550659308,"artifact_id":16887431522,"original_archive":m["archive"],"members":[rows[n] for n in chosen],"product_execution":False}
(O/"INPUTS.json").write_text(json.dumps(d,indent=2,sort_keys=True)+"\n")
with zipfile.ZipFile(O/"scalar-casts-originals.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in chosen:z.write(O/"inputs"/n,n)
 z.write(O/"INPUTS.json","INPUTS.json")
b=(O/"scalar-casts-originals.zip").read_bytes();parts=[];P=O/"parts";P.mkdir()
for i in range(0,len(b),6291456):
 raw=b[i:i+6291456];p=P/("part-%03d.bin"%(i//6291456));p.write_bytes(raw);parts.append({"path":p.name,**pin(raw)})
manifest={"schema":"hepta.exact-original-data-transport.v1","capsule":pin(b),"parts":parts,"inputs":d}
(O/"PARTS.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
print(json.dumps({"root":str(O),"capsule":pin(b),"parts":parts,"inputs":[{"path":n,**{k:rows[n][k] for k in ("bytes","sha256","git_blob")}} for n in chosen]},sort_keys=True))
