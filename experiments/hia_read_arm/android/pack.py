"""Reconstruct the fixed token corpus using Python alone or a local Git history."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tarfile
from urllib.request import urlopen

HERE=Path(__file__).resolve().parent
REV="8476a26e6890ff57d5525af0154adc89d94c57b6"
ARCHIVE="https://codeload.github.com/TrillionniumFoundation/Hepta/tar.gz/"+REV
MANIFEST="aba775623db38cd3a0c8510f853cab20d3dcf51acfbc443ddd0fbefa87739837"
STREAM="ecd4d60b107958aeac0466a2753b3acacc83cb2a470e05f62251a736c7b1c041"
LIMIT=1<<20
INVALID=(1<<32)-1
BYTE_COUNT=50109325
TOKENS=16664705
TOKEN=re.compile(rb'[A-Za-z_][A-Za-z_.0-9]*|[0-9]+|[(){}\[\],:=>*-]|"(?:[ !#-\[\]-~]|\\["\\/bfnrt])*"')
SPACE=re.compile(rb'[ \r\t\n]+')


def require(value,reason):
    if not value:
        raise ValueError(reason)


def count(raw):
    pos=n=0
    while pos<len(raw):
        m=TOKEN.match(raw,pos)
        if m:
            n+=1
        else:
            m=SPACE.match(raw,pos)
            if not m:
                return INVALID
        pos=m.end()
    return n


def inventory():
    raw=(HERE/"sources.json").read_bytes()
    require(sha256(raw).hexdigest()==MANIFEST,"changed manifest")
    records={r["path"]:r for r in json.loads(raw)}
    require(len(records)==411 and list(records)==sorted(records),"incomplete inventory")
    return records


def archive(source,remote):
    prefix="Hepta-"+REV+"/" if remote else ""
    total=0
    with tarfile.open(fileobj=source,mode="r|*") as tar:
        for member in tar:
            total+=member.size
            require(total<=2<<30,"archive budget")
            if not member.isfile() or not member.name.endswith(".hepta"):
                continue
            require(member.name.startswith(prefix) and 0<member.size<=LIMIT,"unexpected archive member")
            # Only stream these files. Never extract a path or run archive contents.
            yield member.name[len(prefix):],tar.extractfile(member).read()


def inputs(repo,fetch):
    if fetch:
        with urlopen(ARCHIVE,timeout=120) as stream:
            require(stream.geturl()==ARCHIVE,"archive URL changed")
            yield from archive(stream,True)
    else:
        with subprocess.Popen(["git","archive","--format=tar",REV,"--","*.hepta"],
                              cwd=repo,stdout=subprocess.PIPE) as proc:
            yield from archive(proc.stdout,False)
            proc.stdout.read()
            require(proc.wait()==0,"local git archive failed")


def materialize(repo=None,fetch=False,verify=True):
    manifest=inventory()
    sources={}
    for path,data in inputs(repo,fetch):
        require(path in manifest and path not in sources,"unexpected or duplicate source "+path)
        ref=manifest[path]
        require(len(data)==ref["bytes"] and sha256(data).hexdigest()==ref["sha256"],"source drift "+path)
        if verify:
            require(count(data)==ref["tokens"],"independent oracle mismatch "+path)
        sources[path]=data
    require(set(sources)==set(manifest),"missing source")
    records=[(sources[path],r["tokens"]) for path,r in manifest.items()]
    require(sum(len(b) for b,n in records)==BYTE_COUNT and sum(n for b,n in records)==TOKENS,"changed totals")
    data=struct.pack("<I",len(records))+b"".join(struct.pack("<II",len(b),n)+b for b,n in records)
    require(sha256(data).hexdigest()==STREAM,"wrong packed stream")
    return records,data


def main():
    p=argparse.ArgumentParser()
    origin=p.add_mutually_exclusive_group(required=True)
    origin.add_argument("--hepta",type=Path)
    origin.add_argument("--fetch-pinned",action="store_true")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--gzip",action="store_true")
    args=p.parse_args()
    records,data=materialize(args.hepta,args.fetch_pinned)
    raw=gzip.compress(data,compresslevel=3,mtime=0) if args.gzip else data
    with args.output.open("xb") as f:
        f.write(raw)
    print(json.dumps(dict(revision=REV,files=len(records),bytes=BYTE_COUNT,tokens=TOKENS,stream_sha256=STREAM,
                          file_sha256=sha256(raw).hexdigest(),file_bytes=len(raw)),sort_keys=True))


if __name__=="__main__":
    main()
