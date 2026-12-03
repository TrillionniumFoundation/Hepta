import sys,json,hashlib,base64,io,gzip,tarfile,stat,time
from pathlib import Path
p=json.load(sys.stdin)
out=Path("/Users/qianqi/HeptaRuntimeTasks/hia-bootstrap-component-published-reader-controls-20261203-2c4ada-v1")
out.mkdir(mode=0o700,parents=True,exist_ok=False)
started=time.monotonic()
require=lambda x: None if x else (_ for _ in ()).throw(ValueError("pin mismatch"))
v=p["verifier"].encode();require(hashlib.sha256(v).hexdigest()==p["verifier_sha256"])
(out/"verify_archives.py").write_bytes(v)
ns={"__name__":"published_reader_controls"}
exec(compile(v,str(out/"verify_archives.py"),"exec"),ns)
root=Path("/Users/qianqi/HeptaRuntimeTasks/hia-bootstrap-component-Git-publication-20261203-2c4ada-v1")
d=(root/"component-originals.tar.gz").read_bytes();di=(root/"INDEX.json").read_bytes()
require(len(d)==5763267 and hashlib.sha256(d).hexdigest()=="9d2d3bc34c86fa1ce770785bcaef42bdf6cc559ee5b1d9d26f6392732b1e91ea")
require(hashlib.sha256(di).hexdigest()=="86385fc52b7f97323fcb90ad9a10fdc892cd3a0533f071af64b1769d1c2b53c6")
r=base64.b64decode(p["race_archive"]["data_base64"],validate=True);ri=p["race_index"].encode()
require(len(r)==404433 and hashlib.sha256(r).hexdigest()==p["race_archive"]["sha256"])
require(hashlib.sha256(ri).hexdigest()=="7ff0d71231ba9acdf4608353ef17046c7e0642784205aa8ad31ea3cf1a678c45")
results=[ns["archive_readback"](d,json.loads(di)),ns["archive_readback"](r,json.loads(ri))]
neg=[]
def refuses(name,fn):
 try: fn()
 except (ValueError,EOFError,OSError,tarfile.TarError):
  neg.append(name);return
 raise AssertionError("accepted corruption "+name)
idx=json.loads(ri)
bad=json.loads(ri);next(x for x in bad if x["kind"]=="file")["sha256"]="0"*64
refuses("member_content_pin",lambda:ns["archive_readback"](r,bad))
bad2=json.loads(ri);bad2.append(dict(bad2[0]))
refuses("duplicate_index",lambda:ns["archive_readback"](r,bad2))
bad3=json.loads(ri);next(x for x in bad3 if x["kind"]=="symlink")["target"]="/unrelated-target"
refuses("symlink_target",lambda:ns["archive_readback"](r,bad3))
bad4=json.loads(ri);bad4[0]["mode"]^=8
refuses("member_mode",lambda:ns["archive_readback"](r,bad4))
refuses("gzip_crc",lambda:ns["archive_readback"](r[:-8]+bytes([r[-8]^1])+r[-7:],idx))
refuses("gzip_truncated",lambda:ns["archive_readback"](r[:-5],idx))
refuses("missing_member",lambda:ns["archive_readback"](r,idx[:-1]))
refuses("path_escape",lambda:ns["archive_readback"](r,[dict(idx[0],archive_path="../escape")]+idx[1:]))
scratch=out/"ordinary";scratch.write_bytes(b"unchanged")
require(ns["regular_bytes"](out,"ordinary")==b"unchanged")
(out/"linked").symlink_to(scratch)
refuses("linked_file",lambda:ns["regular_bytes"](out,"linked"))
(out/"linked_directory").symlink_to(out,target_is_directory=True)
refuses("linked_parent",lambda:ns["regular_bytes"](out,"linked_directory/ordinary"))
report={"schema":"hepta.worker-bootstrap-published-reader-controls.v1","passed":True,"verifier_sha256":p["verifier_sha256"],"actual_archives":results,"negative_controls":neg,"elapsed_seconds":time.monotonic()-started,"native_calls":0,"archive_extracted":False,"original_remote_stat_independently_rechecked":False}
raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
(out/"REPORT.json").write_bytes(raw)
print(json.dumps({"output":str(out),"report_bytes":len(raw),"report_sha256":hashlib.sha256(raw).hexdigest(),"passed":True,"native_calls":0}))
