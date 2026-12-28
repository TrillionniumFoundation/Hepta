"""Freeze the original six entries on the existing independent 74-file inventory."""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
import gzip
import json
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

HERE=Path(__file__).resolve().parent
BOUNDS=HERE.parent/"hia_decimal_bounds"
sys.path.insert(0,str(BOUNDS))
from location import env,require,digest,body
from validate import Arm,PAIR,ROW,oracle
import pack

INVENTORY="363709efbe90def3156bb7641ee3946e8a09dff93d4ee157b1ecc11ae02f9e27"
FILES=74
REPEAT=32


def corpus(repo,peers):
    source=(repo/"experiments/hia_lex_arm_new/inventory.json").read_bytes()
    require(digest(source)==INVENTORY,"different holdout inventory")
    pre=json.loads(source)
    old=pack.inventory()
    seen={r["sha256"] for r in old.values()}
    rev=pre["revision"]
    tree=subprocess.check_output(["git","ls-tree","-rz","--name-only",rev],cwd=repo)
    paths=sorted(p for p in tree.decode().split("\0") if p.endswith(".hepta") and p not in old)
    require(len(paths)==FILES and paths==[r["path"] for r in pre["sources"]],"changed new paths")
    stream=bytearray(struct.pack("<I",FILES))
    lengths=[0]*21
    maximum=digits=rows=failed=minus=values=span_crc=row_crc=nonempty=0
    docs=sha256()
    per_file=[]
    for j,record in enumerate(pre["sources"]):
        src=subprocess.check_output(["git","show",rev+":"+record["path"]],cwd=repo)
        require(digest(src)==record["sha256"] and digest(src) not in seen and len(src)==record["bytes"],"source drift")
        seen.add(digest(src))
        pos=n=0
        row_data=sha256()
        indices=bytearray()
        output=bytearray()
        before=previous=None
        while pos<len(src):
            m=pack.TOKEN.match(src,pos)
            if m:
                n+=1
                b=src[pos]
                kind=2 if 48<=b<=57 else 1 if 65<=b<=90 or 97<=b<=122 or b==95 else 3 if b==34 else 128+b
                row_data.update(struct.pack("<III",kind,pos,m.end()))
                if kind==2:
                    indices+=PAIR.pack(pos,m.end())
                    value=oracle(src,pos,m.end())
                    output+=value
                    failed+=value[0]==0
                    digits+=m.end()-pos
                    lengths[m.end()-pos]+=1
                    minus+=src[pos-1:pos]==b"-"
                    values+=previous==b":" and before==b'"value"'
                before,previous=previous,m[0]
            else:
                m=pack.SPACE.match(src,pos)
                require(m,"lexical mismatch")
            pos=m.end()
        require(n==record["tokens"] and row_data.hexdigest()==record["rows_sha256"],"lexical row drift")
        count=len(indices)//8
        require(len(output)==12*count<=env.LIMIT,"unexpected capacity")
        per_file.append(count)
        nonempty+=bool(count)
        rows+=count
        maximum=max(maximum,count)
        span_crc=zlib.crc32(indices,span_crc)
        row_crc=zlib.crc32(output,row_crc)
        docs.update(struct.pack("<I",count))
        docs.update(indices)
        docs.update(output)
        stream+=struct.pack("<II",len(src),n)+src
        for name,peer in peers.items():
            peer.check(src,bytes(indices),len(output),bytes(output),count,j%2)
            if count:
                peer.check(src,bytes(indices),len(output)-1,b"",env.SHORT,j%2)
    require(digest(stream)==pre["stream_sha256"],"different stream")
    stats=dict(bytes=pre["bytes"],files=FILES,tokens=pre["tokens"],input_checksum=pre["input_checksum"],
               stream_sha256=pre["stream_sha256"],rows=rows,output_bytes=12*rows,digit_bytes=digits,failed=failed,
               rows_crc32=f"{row_crc:08x}",spans_crc32=f"{span_crc:08x}",nonempty_files=nonempty,
               max_rows=maximum,rows_by_file=per_file,lengths=lengths,minus_adjacent=minus,value_fields=values,
               rows_sha256=docs.hexdigest(),revision=rev,inventory_sha256=INVENTORY)
    return bytes(stream),stats


def frozen(path):
    pin=json.loads((BOUNDS/"results/kit.json").read_bytes())
    require(digest(path.read_bytes())==pin["sha256"],"different original zip")
    with zipfile.ZipFile(path) as kit:
        files={key.removeprefix("android/"):kit.read(key) for key in kit.namelist()}
    require({k:digest(v) for k,v in files.items()}==pin["files"],"changed kit contents")
    return files


def adapt(files,stats,repo):
    # Only the scanner fixture, measurement loop and metadata change.
    # All six function definitions and all five closed Arm objects stay frozen.
    pins=json.loads((BOUNDS/"results/kit.json").read_bytes())["files"]
    def change(key,pairs):
        text=files[key].decode()
        for old,new in pairs:
            require(old in text,"fixture drift in "+old)
            text=text.replace(old,str(new))
        files[key]=text.encode()
    common=[("d7720d9830abf5e7",stats["input_checksum"]),("0c137a88",stats["rows_crc32"]),
            ("5c386788",stats["spans_crc32"]),("389270",stats["rows"]),("1488384",stats["digit_bytes"]),
            ("3992",stats["max_rows"]),("404",stats["nonempty_files"])]
    require(stats["failed"]==0,"expected valid conversions")
    change("runner.c",common+[
        ("FILES=411","FILES=74"),("SIZE=50109325","SIZE="+str(stats["bytes"])),
        ("TOKENS=16664705","TOKENS="+str(stats["tokens"])),
        ("SLOTS=6,","SLOTS=6, REPEAT=32,"),
        ("struct timing *t,unsigned id,int cpu)","struct timing *t,unsigned id,int cpu,unsigned repeat)"),
        ("const uint64_t n=pass(id);","uint64_t n=0;\n    for (unsigned i=0;i<repeat;++i) n+=pass(id);"),
        ("CHECK(n==DECIMALS &&","CHECK(n==DECIMALS*repeat &&"),
        ("samples[7][SLOTS]","samples[13][SLOTS]"),
        ("(order[j]+rotation)%SLOTS,cpu);","(order[j]+rotation)%SLOTS,cpu,1);"),
        ("(order[j]+rotation+b)%SLOTS,cpu);","""(order[j]+rotation+b)%SLOTS,cpu,1);
    for (unsigned b=0;b<SLOTS;++b)
        for (int j=0;j<SLOTS;++j)
            measured(&samples[b+1+SLOTS][j],(order[j]+rotation+b)%SLOTS,cpu,REPEAT);"""),
        ("b<=SLOTS;","b<=2*SLOTS;"),
        (r'\"guards\":20,',r'\"guards\":20,\"repeat\":32,')])
    change("analyze.py",common+[
        ("files=411","files=74,repeat=32"),("4671240",stats["output_bytes"]),
        ("len(raw)==42","len(raw)==78"),("for i in range(7):","for i in range(13):"),
        ("        rows={}","        scale=1 if i<7 else META['repeat']\n        rows={}"),
        ('n==META["decimal_rows"]','n==META["decimal_rows"]*scale'),
        ("rows[name]=(ns,thread)","rows[name]=(ns/scale,thread/scale)"),
        ('("warm",1,7)','("warm",1,7),("repeat",7,13)')])
    change("build.py",[(pins["runner.c"],digest(files["runner.c"]))])
    inventory=json.loads((repo/"experiments/hia_lex_arm_new/inventory.json").read_bytes())
    files["sources.json"]=(json.dumps(inventory["sources"],sort_keys=True,indent=2)+"\n").encode()
    change("pack.py",[("compresslevel=3","compresslevel=6"),(pack.REV,stats["revision"]),(pack.MANIFEST,digest(files["sources.json"])),
                      (pack.STREAM,stats["stream_sha256"]),("50109325",stats["bytes"]),("16664705",stats["tokens"]),
                      ("len(records)==411","len(records)==74"),("        require(path in manifest",
                      "        if path not in manifest:\n            continue\n        require(path in manifest")])
    files["README.md"]=b"""# Frozen decimal conversion on the 74-source transfer set

Build with python3 -I -B build.py --output /temporary/path/probe.
Use the original 74-file lexing stream or regenerate it with
python3 -I -B pack.py --fetch-pinned --gzip --output /temporary/path/corpus.gz.
A local git history may replace --fetch-pinned with --hepta /path/to/Hepta.
The archive is only read as input. No HIA or compiler control code is
selected using the new data.

For a previously authorized temporary Android run, pass the decompressed
stream on stdin to probe auto ROTATION. Use all six rotations and
retain each JSON output separately. The first 42 records use a single
sweep each. The next 36 use 32 consecutive complete sweeps for the same
symbol in each timed window. The analyzer divides these times by 32
and reports repeat separately from first and warm. Ratios use hia_cursor
as the numerator. Use python3 -I -B analyze.py --image /temporary/path/probe
--stdout /temporary/path/run-*.json in process launch order.
"""
    for name in ("objects.json","controls.cc","rust_decimal.rs","rust_common.rs","images.py",
                 "decimal_batch.hia","stream.hia","cursor.hia"):
        require(digest(files[name])==pins[name],"frozen code changed")
    return files


def recipe(path,repo,tmp):
    env.snapshot(tmp)
    files=frozen(path)
    peers={k:Arm(body(b64decode(v["elf"],validate=True),k)) for k,v in json.loads(files["objects.json"])["objects"].items()}
    guards={name:peer.guards() for name,peer in peers.items()}
    stream,stats=corpus(repo,peers)
    data=gzip.compress(stream,compresslevel=6,mtime=0)
    adapted=adapt(files,stats,repo)
    record=dict(corpus=stats,compressed_sha256=digest(data),compressed_bytes=len(data),guards=guards,
                repeat_sweeps=REPEAT,files={k:digest(v) for k,v in adapted.items()})
    return adapted,data,record


def main():
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--kit",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        parts,data,result=recipe(args.kit,args.hepta,Path(tmp))
    out=args.output
    out.mkdir(mode=0o700)
    with zipfile.ZipFile(out/"android.zip","x") as z:
        for key,raw in sorted(parts.items()):
            info=zipfile.ZipInfo("android/"+key)
            info.external_attr=0o100644<<16
            z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    (out/"corpus.gz").write_bytes(data)
    result.update(bytes=(out/"android.zip").stat().st_size,sha256=digest((out/"android.zip").read_bytes()))
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
