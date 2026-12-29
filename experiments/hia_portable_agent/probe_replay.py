"""Apply a fixed frontend change privately and compare dispatch at the public API."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import types

HERE = Path(__file__).resolve().parent
FILE = "hepta/hia_agent_assembly.py"
BASE = "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7"
PATCH = "d7c5417b7a5a9146d8256ca20830ccc6da0085a991321e3e1b276e65a6dbd659"
NEW = "0ee4917b681da6b91add3dc4e3928c0a8636f8d6fa80ce89dbac053ee7890fcf"
PLAN = "49c66f375deb96beb5d33ca37244558ac6984b31540d697300b16363d3e7effc"


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return hashlib.sha256(data).hexdigest()


GUARD = "43910174465ce562a00b16f80c695a1613ac6c43826533edf300361de7afbff0"
FAST = "50bd4bb94573554e1f3c7dc85a1fbb33bc3d15309833047d62d9fdb26551ad9f"


THRESHOLD = "d8386b17c9d38408de91ad766e9e2403326e3b8163edb059e8c60efc86cf6b15"
LONG = "48e1934490553ce9c404d9cf57430e3abff59a085baacc8284249f3bebcddde5"


def variant(root,name,pin,expected):
    need(digest((root/FILE).read_bytes())==BASE,"source")
    diff = (HERE/name).read_bytes()
    need(digest(diff)==pin,"patch")
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td).resolve()
        target = folder/FILE
        target.parent.mkdir()
        shutil.copyfile(root/FILE,target)
        sp.run(["git","apply","--whitespace=error","-"],cwd=folder,input=diff,
               check=True,env={"PATH":"/usr/bin:/bin","HOME":td},timeout=30)
        patched = target.read_bytes()
        need(digest(patched)==expected,"candidate")
    sys.path.insert(0,str(root))
    from hepta import hia_agent_assembly as assembly
    need(Path(assembly.__file__).resolve()==root/FILE,"original")
    candidate = types.ModuleType("hepta._probe_candidate")
    candidate.__package__ = "hepta"
    exec(compile(patched,FILE,"exec"),vars(candidate))
    return assembly.probe_assembly_header,candidate.probe_assembly_header


def variants(root):
    original,scan = variant(root,"probe.diff",PATCH,NEW)
    other,guarded = variant(root,"probe_prefix.diff",GUARD,FAST)
    need(original is other,"baseline")
    other,long = variant(root,"probe_threshold.diff",THRESHOLD,LONG)
    need(original is other,"baseline")
    return original,scan,guarded,long


def extra():
    for prefix in (b"",b"\n\n",b"  \t\r\n",b"#\n",b" \t# text\r\n\n",b"#a\n#b\n",b"#\xff\n"):
        for header in (b"",b"hia-asm.",b"hia-asm.v1",b"hia-asm.v2",b"hia-asm.v3",
                       b"hia-asm.v10",b"hia-asm.v2.0",b"{}",b"# untouched"):
            for tail in (b"",b" ",b"\t",b"\f",b"\r",b"\r\n",b" #",b"\x00",b"\xff",b" \xef\xbb",
                         b"\xc2\xa0",b"\xe2\x80\xa8",b"\xef\xbb\xbf",b"\xe2\x80\x8b"):
                for end in (b"",b"\n",b"\n\xff",b"\n# c\nhia-asm.v2 x"):
                    yield prefix+header+tail+end
    for length in (255,256,257,2048):
        for prefix in (b"",b"\n",b"\t",b"\r",b" ",b"#"):
            for header in (b"hia-asm.v1",b"hia-asm.v2",b"hia-asm.v99",b"{}"):
                s = prefix+header+b"\n#\nhia-asm.v2\n"
                yield s.ljust(length,b"x")
    for i in range(256):
        yield b"hia-asm.v2"+bytes([i])
        yield b"# "+bytes([i])+b"\r\nhia-asm.v1"
    yield b"\n"*16384+b"hia-asm.v2"
    yield b"# abc\n"*16384+b"hia-asm.v2"
    yield b"hia-asm.v1 x\n"+b"x"*1048576
    yield b"hia-asm.v1 x\n"+b"x\n"*524288


def run(root,inputs,plan):
    baseline,candidate,guarded,long = variants(root)
    need(digest(plan.read_bytes())==PLAN,"corpus plan")
    counts = Counter()
    rows = []
    for line in plan.read_text("ascii").splitlines():
        path,source,_,_,_,row,*_ = line.split()
        if row!="0":
            continue
        raw = (inputs/path).read_bytes()
        need(digest(raw)==source,path)
        original = baseline(raw)
        need(original==candidate(raw)==guarded(raw)==long(raw),path)
        text = raw.decode("utf8")
        need(original==baseline(text)==candidate(text)==guarded(text)==long(text),"string "+path)
        counts[original["accepted_header"] or "none"] += 1
        rows.append([path,source,original])
    need(len(rows)==611,"coverage")
    edge = []
    for raw in extra():
        original = baseline(raw)
        need(original==candidate(raw)==guarded(raw)==long(raw),"edge")
        edge.append([digest(raw),original])
    unsupported = (None,True,12,bytearray(b"hia-asm.v1"),memoryview(b"hia-asm.v2"))
    for obj in unsupported:
        need(baseline(obj)==candidate(obj)==guarded(obj)==long(obj),"other types")
    # Every Unicode scalar value directly after each supported header.
    total = space = 0
    for point in range(0x110000):
        if 0xd800<=point<=0xdfff:
            continue
        char = chr(point)
        space += char.isspace()
        for h in ("hia-asm.v1","hia-asm.v2"):
            src = h+char+"payload"
            result = candidate(src)
            need(baseline(src)==result==guarded(src)==long(src) and result["assembly_marked"] and
                 result["accepted_header"]==(h if char.isspace() else None),"scalar")
            total += 1
    return dict(schema="hepta.hia.probe-fast-path.v1",base=BASE,patched=NEW,patch=PATCH,
                threshold_patched=LONG,threshold_patch=THRESHOLD,
                prefix_patched=FAST,prefix_patch=GUARD,installed=False,driver=digest(Path(__file__).read_bytes()),source_plan=PLAN,
                inputs=counts,source_forms=["bytes","str"],edge_inputs=len(edge),
                other_types=len(unsupported),unicode_suffixes=total,space_characters=space,
                trace=digest(json.dumps([rows,edge],sort_keys=True,separators=(",",":")).encode()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--hepta",type=Path,required=True)
    cli.add_argument("--inputs",type=Path)
    cli.add_argument("--plan",type=Path,default=HERE.parent/"hia_agent_audit/products.plan")
    args = cli.parse_args()
    print(json.dumps(run(args.hepta.resolve(strict=True), (args.inputs or args.hepta).resolve(strict=True),
                         args.plan.resolve(strict=True)),indent=2,sort_keys=True))
