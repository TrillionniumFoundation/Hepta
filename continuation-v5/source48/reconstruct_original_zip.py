"""Reconstruct the exact retained Source48 ZIP as data; never execute members."""
import argparse,base64,hashlib,json,os,tempfile,zipfile
from pathlib import Path
def digest(raw):return hashlib.sha256(raw).hexdigest()
def gitblob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--evidence-root",type=Path,required=True)
 p.add_argument("--output",type=Path,required=True)
 p.add_argument("--verify-member-crc",action="store_true")
 a=p.parse_args();root=a.evidence_root.resolve()
 index=json.loads((root/"continuation-v5/index.json").read_bytes())
 admission=index["source48_zip"]
 assert admission["artifact_id"]==15801787463
 assert admission["bytes"]==8608028
 assert admission["sha256"]=="545390a11fb675a188530a0e23c1e53b094df50072cad4095c3be2987f871efa"
 parts=admission["completed_parts"];assert len(parts)==22
 assert not a.output.exists()
 rawhash=hashlib.sha256();b64hash=hashlib.sha256();total=0;encoded=0
 fd,tmp=tempfile.mkstemp(prefix=".source48-zip-data-",dir=a.output.parent)
 try:
  with os.fdopen(fd,"wb") as stream:
   for n,row in enumerate(parts):
    path=root/row["path"]
    assert path.resolve().is_relative_to(root) and path.stat().st_nlink==1 and not path.is_symlink()
    full=path.read_bytes()
    assert len(full)==row["carrier_bytes"] and gitblob(full)==row["git_blob"]
    part=json.loads(full)
    assert part["schema"]=="hepta.hia.original-zip-carrier.v1"
    assert part["artifact_id"]==15801787463 and part["part_index"]==n
    assert part["original_zip_bytes"]==admission["bytes"] and part["original_zip_sha256"]==admission["sha256"]
    assert part["offset"]==row["zip_offset"]==total and part["artifact_executed"] is False
    wire=part["data_base64"].encode("ascii")
    raw=base64.b64decode(wire,validate=True)
    assert base64.b64encode(raw)==wire
    assert len(raw)==part["bytes"]==row["zip_bytes"]
    assert digest(raw)==part["sha256"]==row["zip_part_sha256"]
    assert digest(wire)==part["base64_sha256"]
    stream.write(raw);rawhash.update(raw);b64hash.update(wire)
    total+=len(raw);encoded+=len(wire)
   assert total==8608028 and rawhash.hexdigest()==admission["sha256"]
   assert encoded==11477372 and b64hash.hexdigest()=="3325401d51c97fe2945a75483ccb95cc9861f1b5db68aac96ad11d6f1aab383a"
   stream.flush();os.fsync(stream.fileno())
  os.link(tmp,a.output)
 finally:
  os.unlink(tmp)
 rows=[]
 with zipfile.ZipFile(a.output) as archive:
  names=archive.namelist();assert len(names)==164 and len(set(names))==164
  for info in archive.infolist():
   name=Path(info.filename)
   assert not name.is_absolute() and ".." not in name.parts
   row={"name":info.filename,"bytes":info.file_size,"crc32":format(info.CRC,"08x"),"compressed_bytes":info.compress_size}
   if a.verify_member_crc:
    h=hashlib.sha256();size=0
    with archive.open(info) as source:
     while block:=source.read(65536):h.update(block);size+=len(block)
    assert size==info.file_size
    row.update(complete_crc_verified=True,sha256=h.hexdigest())
   rows.append(row)
 print(json.dumps({"schema":"hepta.hia.source48-original-zip-data-reader.v1","artifact_executed":False,"zip_bytes":total,"zip_sha256":rawhash.hexdigest(),"members":rows,"all_member_crc_verified":a.verify_member_crc},sort_keys=True,indent=2))
if __name__=="__main__":main()
