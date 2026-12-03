from pathlib import Path
import hashlib,json,os,stat,struct,subprocess,sys,time
source=Path("/home/qian-qi/HeptaRuntimeTasks/hia-remote-agent-product-D6-R6-20261203-2c4ada-v1/hepta")
out=Path("/home/qian-qi/HeptaRuntimeTasks/hia-bootstrap-retained-DAG-pin-audit-20261203-2c4ada-desktop-v2")
out.mkdir(mode=0o700,parents=True,exist_ok=False)
p=json.load(sys.stdin)
def git(*args):
 r=subprocess.run(["git","-C",str(source),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30);assert r.returncode==0,r.stderr.decode();return r.stdout
assert git("rev-parse","HEAD").decode().strip()=="c981ee2e9a51406803735c230177321c5cdf59b4"
assert git("status","--porcelain","--untracked-files=no")==b""
rows=[];hits=[];captures=[]
for spec in p["files"]:
 path=source/spec["path"];a=path.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
 raw=path.read_bytes();b=path.lstat()
 assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns)
 blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest();assert blob==spec["sha"],spec["path"]
 row={"path":spec["path"],"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":blob,"actual_git_mode":"100755" if a.st_mode&0o100 else "100644","magic_hex":raw[:8].hex()}
 assert row["actual_git_mode"]==spec["mode"]
 if raw[:8]==b"HIASTD01":
  magic,count,pubcount=struct.unpack_from("<8s2Q",raw);assert 1<=count<=8192 and pubcount<=512
  at=24;pubs=0
  for i in range(count):
   assert at+32<=len(raw);op,ident,argc,extent=struct.unpack_from("<4Q",raw,at);at+=32
   assert 1<=op<=22 and argc<=132 and extent<=1048576 and at+8*argc+extent<=len(raw)
   args=struct.unpack_from("<"+"Q"*argc,raw,at);at+=8*argc
   value=raw[at:at+extent];at+=extent
   if op in (7,20,21):pubs+=1
   if op==1:
    assert len(value)>=8
    number=struct.unpack_from("<Q",value)[0];cursor=8
    for j in range(number):
     assert cursor+16<=len(value);nl,pl=struct.unpack_from("<2Q",value,cursor);cursor+=16
     assert cursor+nl+pl<=len(value);name=value[cursor:cursor+nl];cursor+=nl
     item=value[cursor:cursor+pl].decode("ascii");cursor+=pl
     if item in p["paths"]:captures.append({"recipe":spec["path"],"node":i,"capture_tag":args[0].to_bytes(8,"little").decode("ascii"),"path":item,"alias":name.decode("ascii")})
    assert cursor==len(value)
   for label,digest in p["old_pins"].items():
    for encoding,needle in (("raw_sha256",bytes.fromhex(digest)),("ascii_sha256",digest.encode())):
     if needle in value:hits.append({"recipe":spec["path"],"node":i,"operation":op,"identity":ident,"args":list(args),"label":label,"encoding":encoding,"payload_offset":value.index(needle)})
  assert at==len(raw) and pubs==pubcount,(spec["path"],at,len(raw),pubs,pubcount)
  row.update({"fully_decoded":True,"nodes":count,"publications":pubcount})
 else:row["fully_decoded"]=False
 rows.append(row)
assert git("status","--porcelain","--untracked-files=no")==b""
r={"schema":"hepta.hia.bootstrap-retained-recipe-pin-audit.v1","status":"READ_ONLY_ALL_SELECTED_BYTES_DECODED","prior_observer_failure":{"job":"1a23bc3bf86-e37d-4a05","reason":"v1 counted release op7 publications but omitted actual WorkerRecipe publish op20 / retain op21; original source and failed output retained"},"physical_donor_head":"c981ee2e9a51406803735c230177321c5cdf59b4","compared_tree_head":"d9281812e0ca54155df3bccea0c9674f73ce81b2","files":rows,"path_captures":captures,"old_source_flat_carrier_pin_hits":hits,"whole_delivery_qualified":False,"scope":"All 89 retained .hiastd files, including historical worker variants; every physical byte/mode compared with exact D7 Git blob before parsing. Pure data decoding only; no native execution, no runtime/import value evaluation."}
raw=(json.dumps(r,sort_keys=True,indent=2)+"\n").encode();(out/"REPORT.json").write_bytes(raw)
print(json.dumps({"report":str(out/"REPORT.json"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"files":len(rows),"decoded_dags":sum(x["fully_decoded"] for x in rows),"captures":captures,"old_pin_hits":hits},sort_keys=True),flush=True)
