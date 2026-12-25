"""Offline custody check for a split HIA complete source-support archive.
Reads file bytes and the declared support JSON only. Never extracts, imports,
or runs the archive. Not an original HIA source or release validator.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import tempfile

SUPPORT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
MAX_PART = 16 * 1024 * 1024
MAX_ARCHIVE = 512 * 1024 * 1024
MAX_TAR_PAYLOAD = 2 * 1024 * 1024 * 1024
MAX_FILE = 128 * 1024 * 1024
MAX_SUPPORT = 16 * 1024 * 1024
MAX_FILES = 100_000
CHUNK = 65536

def require(condition, detail):
    if not condition:
        raise ValueError(detail)

def sha(s):
    return hashlib.sha256(s).hexdigest()

def hash_text(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None

def rel(name):
    require(isinstance(name, str) and 0 < len(name) <= 4096, "invalid path extent")
    require(not any(ord(c) < 32 or ord(c) == 127 for c in name) and "\\" not in name
            and ":" not in name and not name.startswith("/")
            and PurePosixPath(name).as_posix() == name
            and not any(p in ("", ".", "..") for p in name.split("/")), "noncanonical path")
    return name

def digest_stream(stream, count, sink=None, retain=False):
    digest=hashlib.sha256()
    size=0; buf=bytearray() if retain else None
    while True:
        raw=stream.read(CHUNK)
        if not raw: break
        size += len(raw)
        require(size<=count, "extent exceeded")
        digest.update(raw)
        if sink is not None: sink.write(raw)
        if buf is not None: buf.extend(raw)
    require(size==count, "extent mismatch")
    return digest.hexdigest(), (bytes(buf) if buf is not None else None)

def strict_json(raw):
    def pairs(items):
        out={}
        for key, value in items:
            require(key not in out, "duplicate JSON key")
            out[key]=value
        return out
    return json.loads(raw, object_pairs_hook=pairs)

def audit(parts_path, expected_archive_sha, expected_support_sha):
    require(hash_text(expected_archive_sha) and hash_text(expected_support_sha), "explicit SHA-256 pins required")
    manifest=strict_json(parts_path.read_bytes())
    require(set(manifest)=={"archive","parts"}, "manifest schema")
    meta=manifest["archive"]; rows=manifest["parts"]
    require(set(meta)=={"bytes","sha256"} and meta["sha256"]==expected_archive_sha, "archive declaration mismatch")
    require(type(meta["bytes"]) is int and 0<meta["bytes"]<=MAX_ARCHIVE and isinstance(rows,list)
            and 0<len(rows)<=4096, "archive bounds")
    stem=parts_path.name.removesuffix(".parts.json")
    require(parts_path.name==stem+".parts.json", "parts manifest suffix")
    part_prefix=stem+".part"
    with tempfile.TemporaryFile() as archive:
        expected_total=0
        for i,row in enumerate(rows):
            require(set(row)=={"path","bytes","sha256"}, "part schema")
            part_name=rel(row["path"])
            require(part_name==part_prefix+f"{i:03d}", "part ordering or path")
            count=row["bytes"]
            require(type(count) is int and 0<count<=MAX_PART and hash_text(row["sha256"]), "part bound or hash")
            part=parts_path.parent/part_name
            require(part.is_file() and not part.is_symlink(), "part not regular file")
            expected_total+=count
            require(expected_total<=meta["bytes"], "total part extent")
            with part.open("rb") as source:
                observed,_=digest_stream(source,count,archive)
            require(observed==row["sha256"], "part hash mismatch")
        require(expected_total==meta["bytes"], "archive part extent mismatch")
        archive.seek(0)
        actual,_=digest_stream(archive,expected_total)
        require(actual==expected_archive_sha, "assembled archive digest mismatch")
        archive.seek(0)
        members={}; support_bytes=None; total=0
        with tarfile.open(fileobj=archive,mode="r|gz") as tar:
            for member in tar:
                archive_name=rel(member.name)
                require(archive_name.startswith("source/"), "expected source/ archive root")
                name=rel(archive_name.removeprefix("source/"))
                require(member.isreg() and name not in members and len(members)<MAX_FILES, "nonregular or duplicate member")
                require(0<=member.size<=MAX_FILE, "member extent bounds")
                total+=member.size
                require(total<=MAX_TAR_PAYLOAD, "total tar extent")
                if name==SUPPORT:
                    require(member.size<=MAX_SUPPORT, "support extent")
                with tar.extractfile(member) as stream:
                    digest,raw=digest_stream(stream,member.size,retain=name==SUPPORT)
                members[name]={"sha256":digest,"bytes":member.size,"mode":member.mode}
                if name==SUPPORT: support_bytes=raw
        require(support_bytes is not None and sha(support_bytes)==expected_support_sha, "support identity mismatch")
        support=strict_json(support_bytes)
        declared=support["source_identity"]["files"]
        require(isinstance(declared,dict) and SUPPORT not in declared, "support roster shape")
        for p,h in declared.items():
            require(rel(p)==p and hash_text(h),"invalid source pin")
        expected=set(declared)|{SUPPORT}
        require(set(members)==expected, "archive and complete declared source roster differ")
        for p,h in declared.items():
            require(members[p]["sha256"]==h, "pinned member digest mismatch: "+p)
        # Record observed member metadata as data, without qualification or trust claims.
        identity=sha(json.dumps(members,sort_keys=True,separators=(",",":")).encode())
        return {"status":"PASS_OFFLINE_COMPLETE_SOURCE_ARCHIVE_CUSTODY","archive_sha256":actual,
                "archive_bytes":expected_total,"part_count":len(rows),"source_pin_count":len(declared),
                "regular_member_count":len(members),"total_member_bytes":total,"support_sha256":expected_support_sha,
                "observed_member_map_sha256":identity,"native_execution_qualified":False,
                "formal_qualified":False,"production_qualified":False,
                "scope":"Opaque archive/manifest data verification, not the original validator, install or release qualification."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("parts_manifest",type=Path);p.add_argument("archive_sha256");p.add_argument("support_sha256")
    a=p.parse_args()
    try:
        print(json.dumps(audit(a.parts_manifest,a.archive_sha256,a.support_sha256),sort_keys=True))
    except (ValueError,KeyError,TypeError,OSError,tarfile.TarError) as exc:
        print(json.dumps({"status":"INVALID","detail":str(exc)}))
        return 1
    return 0
if __name__=="__main__":
    raise SystemExit(main())
