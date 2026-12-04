"""Download and read original fixed GitHub evidence ZIPs as data only."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, stat, urllib.request, zipfile
p=argparse.ArgumentParser()
p.add_argument("requests",type=Path)
p.add_argument("output",type=Path)
args=p.parse_args()
specs=json.loads(args.requests.read_text())
base=args.output
base.mkdir(parents=True,exist_ok=True)
for spec in specs:
    out=base/str(spec["id"]); out.mkdir(exist_ok=False)
    archive=out/"original.zip"
    h=hashlib.sha256(); size=0
    with urllib.request.urlopen(spec["url"],timeout=60) as response, archive.open("xb") as target:
        while True:
            chunk=response.read(1048576)
            if not chunk: break
            target.write(chunk); h.update(chunk); size+=len(chunk)
    assert size==spec["bytes"] and h.hexdigest()==spec["sha256"],(spec["id"],size,h.hexdigest())
    rows=[]
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            if member.is_dir(): continue
            name=PurePosixPath(member.filename)
            assert not name.is_absolute() and ".." not in name.parts and name.as_posix()==member.filename,member.filename
            mode=(member.external_attr>>16)&0xffff
            assert not stat.S_ISLNK(mode),member.filename
            sha=hashlib.sha256(); git=hashlib.sha1(b"blob "+str(member.file_size).encode()+b"\0"); count=0
            target=None
            if member.file_size<=8388608:
                target_path=out/"decoded"/member.filename
                target_path.parent.mkdir(parents=True,exist_ok=True)
                target=target_path.open("xb")
            try:
                with z.open(member) as stream:
                    while True:
                        chunk=stream.read(1048576)
                        if not chunk:break
                        sha.update(chunk);git.update(chunk);count+=len(chunk)
                        if target:target.write(chunk)
            finally:
                if target:target.close()
            assert count==member.file_size
            rows.append({"path":member.filename,"bytes":count,"sha256":sha.hexdigest(),"git_blob":git.hexdigest(),"crc32":member.CRC,"extracted_data_only":target is not None})
    report={"schema":"hepta.hia.original-artifact-full-readback.v1","artifact_id":spec["id"],"name":spec["name"],"archive_bytes":size,"archive_sha256":h.hexdigest(),"all_members_crc_checked":True,"artifact_executed":False,"members":rows}
    raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode();(out/"readback.json").write_bytes(raw)
    print(json.dumps({"artifact_id":spec["id"],"zip_bytes":size,"members":len(rows),"decoded_bytes":sum(x["bytes"] for x in rows),"readback_bytes":len(raw),"readback_sha256":hashlib.sha256(raw).hexdigest()},sort_keys=True),flush=True)
