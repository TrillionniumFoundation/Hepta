"""Construct a deterministic *source-only* archive from explicit existing pins.
No source execution, imports from the source checkout, installation, or native
validation. This is independent packaging data, not a release validator.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tarfile
import tempfile

from audit_full_support_archive import SUPPORT, rel, hash_text, require, strict_json

PART_BYTES = 800_000

def build(source, output, support_pin):
    source=source.resolve(strict=True)
    require(hash_text(support_pin),"explicit support SHA-256 required")
    support_path=source/SUPPORT
    raw=support_path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==support_pin,"support identity mismatch")
    rows=strict_json(raw)["source_identity"]["files"]
    require(isinstance(rows,dict) and SUPPORT not in rows,"expected complete pin map")
    pins=dict(rows);pins[SUPPORT]=support_pin
    # Output is a new directory, never part of the source checkout.
    require(not output.exists(),"output directory already exists")
    target=output.resolve()
    require(target!=source and source not in target.parents,"output must be outside source checkout")
    require(target.parent.is_dir(),"output parent must exist")
    with tempfile.TemporaryDirectory(prefix=".support-build-",dir=target.parent) as temporary:
        staging=Path(temporary)
        # Move a completed subdirectory, not TemporaryDirectory itself.
        staging=staging/"complete"
        staging.mkdir()
        archive=staging/"FULL-SOURCE-SUPPORT.tar.gz"
        count=0
        with archive.open("xb") as f:
            with gzip.GzipFile(fileobj=f,mode="wb",filename="",mtime=0,compresslevel=6) as gz:
                with tarfile.open(fileobj=gz,mode="w|",format=tarfile.PAX_FORMAT) as tar:
                    for name,h in sorted(pins.items()):
                        rel(name);require(hash_text(h),"invalid declared content pin")
                        p=source/name
                        cur=p
                        while cur!=source:
                            require(not cur.is_symlink(),"symlink outside complete source archive profile")
                            cur=cur.parent
                        with p.open("rb") as rf:
                            before=os.fstat(rf.fileno())
                            require(stat.S_ISREG(before.st_mode),"nonregular source")
                            data=rf.read()
                            after=os.fstat(rf.fileno())
                        require(before.st_size==len(data)==after.st_size and before.st_mtime_ns==after.st_mtime_ns
                                and hashlib.sha256(data).hexdigest()==h,"source pin mismatch: "+name)
                        m=tarfile.TarInfo("source/"+name)
                        m.size=len(data);m.mode=0o755 if before.st_mode & 0o111 else 0o644
                        m.uid=m.gid=m.mtime=0;m.uname=m.gname=""
                        tar.addfile(m,io.BytesIO(data));count+=len(data)
        parts=[];digest=hashlib.sha256()
        with archive.open("rb") as f:
            i=0
            while True:
                b=f.read(PART_BYTES)
                if not b:break
                digest.update(b)
                name=archive.name+f".part{i:03d}"
                (staging/name).write_bytes(b)
                parts.append({"path":name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()})
                i+=1
        manifest={"archive":{"bytes":archive.stat().st_size,"sha256":digest.hexdigest()},"parts":parts}
        (staging/(archive.name+".parts.json")).write_text(json.dumps(manifest,indent=2)+"\n")
        require(not target.exists(),"output directory appeared during construction")
        staging.rename(target)
        return {"source_pins":len(rows),"regular_files":len(pins),"source_bytes":count,
                "support_sha256":support_pin,**manifest["archive"],"part_count":len(parts),
                "scope":"deterministically archived existing pinned source files only"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("new_output",type=Path);p.add_argument("support_sha256")
    a=p.parse_args()
    print(json.dumps(build(a.source,a.new_output,a.support_sha256),sort_keys=True))
