"""Extend the fixed interpreter and two-driver comparison with scan boundary cases."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import subprocess
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/"compare_reader.py"))
BASE = C["previous"]("check_reader.py")
AGENT = BASE["AGENT"]


def controls():
    yield from BASE["controls"]()
    head, simple = BASE["HEAD"], BASE["SIMPLE"]
    for lane in range(8):
        position=simple.index(b'test')
        pad=8+((lane-position)%8)
        for ch in range(256):
            yield 'valid_context',simple.replace(b'test',b'm'*pad+bytes([ch])+b'tail')
            yield "lane", (b"#" + b"d"*(7+lane) + bytes([ch]) + b"q"*12 + b"\n" + simple)
        for suffix in (b"\r",b"\r\n",b"\rX",b"\t",b"\x7f",b"\xc2\xa0",b"\xef\xbb\xbf",b"\xf0\x9f\xa0\x80",
                       b"\xe0\x80\x80",b"\xed\xa0\x80",b"\xf4\x90\x80\x80",b"\xc2",b"\xf0\x9f"):
            yield "utf8", b"#"+b"a"*(7+lane)+suffix+b"\n"+head
    for marker in (b"test",b"v0",b"const"):
        for width in (0,1,2,7,8,9,63,64,65,126,127,128,129,130):
            yield "name",simple.replace(marker,b"a"*width)
        for ch in range(256):
            yield "tail",simple.replace(marker,b"a"+bytes([ch])+b"z")
    for suffix in (b"\n",b"\n\n",b"\t\n",b"\r\n"):
        for n in range(17):
            yield "line",b"#"+b"x"*n+suffix+simple


def limits():
    # The initial comment has a syntax refusal in this profile. The line
    # limit takes precedence. Blank lines give a matching valid control.
    head=BASE["HEAD"]
    for width in range(16375,16395):
        yield "columns", b"#"+b"x"*(width-1)+b"\n"+head, 3 if width>16384 else 2
        yield "utf8", b"#"+b"x"*(width-1)+b"\xc2\xa0\n"+head, 3 if width+2>16384 else 2
        yield "rows", b"\n"*width+head, 3 if width+2>16384 else 0
        yield "spaces", b" "*width+b"\n"+head, 3 if width>16384 else 0


def check_limits(args):
    tools=args.results/"bin"
    images=json.loads((args.output/"validation.json").read_bytes())["images"]
    paths=[]
    for key,entry in images.items():
        for role,path in (("seed",args.output/(key+"-seed")),("optimized",tools/("reader_opt" if key=="base" else key))):
            if sha256(path.read_bytes()).hexdigest()!=entry[role]:
                raise ValueError("different tool")
            paths.append(path)
    def observe(path,raw):
        p=subprocess.run([path],input=raw,capture_output=True,env={"PATH":"","LANG":"C"},cwd=args.output,timeout=8)
        return p.returncode,p.stdout,p.stderr
    status,accepted,err=observe(paths[0],BASE["HEAD"])
    if status or not accepted or err or len(paths)!=10:
        raise ValueError("reference")
    results=Counter()
    digest=sha256()
    for name,raw,code in limits():
        out=accepted if code==0 else b""
        for path in paths:
            if observe(path,raw)!=(code,out,b""):
                raise ValueError((name,len(raw),code,path.name))
        results[name+"_"+str(code)]+=1
        digest.update(sha256(raw).digest()+sha256(out).digest()+bytes([code]))
    r=dict(images=images,counts=results,transcript=digest.hexdigest(),programs=len(paths))
    path=args.output/"limits.json"
    path.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(sha256(path.read_bytes()).hexdigest(),dict(results))


def main(args):
    validate = C["bind"](BASE["validate"], HERE=HERE, __file__=__file__, COMPARE=C, controls=controls)
    validate(**vars(args))
    check_limits(args)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","flow","results","compiler","driver","agent","output"):
        p.add_argument("--"+name,type=Path,required=True)
    main(p.parse_args())
