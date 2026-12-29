"""Opt into a stack budget for the checked HIA straight-line object backend."""
import argparse
from collections import Counter
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import registers
from registers import (prepare, check, encode, digest, need, invoke, assemble_program,
                       UPDATED, LIMIT, WRITER)
from certificate import trace

SOURCE = "4d17c3949795d7c27e685f2b5cd7e5472228f5b2580c0a76799186d66ab5dd53"
CORE = "36b5fb01415d5d0d199b4b4aa8727f4c6d0d02c674fe63f34a68b0b372a1d3cb"
IMAGE = "0f70e1b6af8a2f2c9cc119fe3c279839c5a2e532891e73e56877746085938222"


def source():
    base = registers.source()
    need(digest(base)==registers.SOURCE,"register program")
    prefix = base[:base.index(b"# The destination reuses")]
    prefix = prefix.replace(b"  limit:usize = const 104", b"  limit:usize = const 102")
    prefix = prefix.replace(b"  extended:usize = call return_value(fs,fo,source,ft)",
                            b"  restored:usize = call unwind(fo,fw,ft,source)\n"
                            b"  accumulator:usize = const 0\n"
                            b"  extended:usize = call return_value(fs,fo,accumulator,restored)")
    return prefix+(HERE/"spill.hia.inc").read_bytes()+base[base.index(b"fn move("):]


def build(compiler, path):
    raw = source()
    need(digest(raw)==SOURCE and digest(compiler.read_bytes())==UPDATED,"spill tool inputs")
    need(assemble_program(raw).sha256==CORE,"spill Core")
    code,blob = invoke(compiler,raw)
    need(not code and digest(blob)==IMAGE,"spill tool")
    with path.open("xb") as handle:
        handle.write(blob)
    path.chmod(0o500)


def pressure(program):
    """Count occupied registers independent of their concrete assignments."""
    _,nodes,ret = trace(program)
    last = {}
    for i,(_,_,a,b) in enumerate(nodes):
        last[a] = last[b] = i
    last[ret] = len(nodes)
    dying = Counter(last.values())
    live = sum(k<0 for k in last)
    peak = live
    for i,(_,_,a,b) in enumerate(nodes):
        # A dying first operand can hold the result. Even a dead
        # result otherwise needs a destination during this instruction.
        peak = max(peak,live+int(last[a]!=i))
        live += int(i in last)-dying[i]
    need(live==1,"return liveness")
    return peak


def emit(compiler, directory, raw, limit):
    need(type(limit) is int and 0<=limit<=65536,"stack budget")
    original,word,wire = prepare(raw)
    peak = pressure(original.as_dict())
    spills = peak>9
    if spills:
        need(limit>0,"register pressure, no stack permitted")
    tool = directory/("spill" if spills else "register")
    builder = build if spills else registers.build
    image = IMAGE if spills else registers.IMAGE
    if not tool.exists():
        builder(compiler,tool)
    need(digest(compiler.read_bytes())==UPDATED and digest(tool.read_bytes())==image,"tool identity")
    code,blob = invoke(tool,wire)
    need(not code,"emission refused")
    proof = check(original.as_dict(),blob,stack_limit=limit if spills else 0)
    need(bool(proof.get("frame_bytes"))==spills,"route and actual frame")
    report = dict(schema="hepta.hia.pressure-object.v1",source=digest(raw),
                  compiler=UPDATED,plan=SOURCE if spills else registers.SOURCE,
                  plan_core=CORE if spills else registers.CORE,writer=WRITER,emitter=image,
                  core=original.sha256,wire=digest(wire),word=word,object_sha256=digest(blob),
                  object_bytes=len(blob),abi="linux-x86-64-sysv",proof=proof,
                  register_demand=peak,stack_limit=limit,route="spill" if spills else "register",
                  executed=False,adopted=False)
    return original,blob,report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--max-stack",required=True,type=int,help="private writable bytes below entry RSP")
    cli.add_argument("--format",required=True,choices=("receipt","object"))
    args = cli.parse_args()
    try:
        payload = sys.stdin.buffer.read(LIMIT+1)
        with TemporaryDirectory() as td:
            _,out,r = emit(args.compiler.resolve(strict=True),Path(td),payload,args.max_stack)
        sys.stdout.buffer.write(out if args.format=="object" else encode(r)+b"\n")
    except (OSError, ValueError, TypeError, KeyError) as err:
        print("pressure object refused",str(err)[:200],file=sys.stderr)
        raise SystemExit(2)


if __name__=="__main__":
    main()
