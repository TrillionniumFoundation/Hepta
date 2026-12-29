"""Request the straight-line, register-only x86-64 HIA backend explicitly.

Only produce an object after exact comparison of its instruction trace
with the program. The driver never loads the requested object.
"""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from share import verify_program, validate, digest, need, order, invoke, UPDATED, LIMIT
from share import encode, assemble_program
from machine import check

SOURCE = "3b5901e63299c342016a1868d82960e993524bb6a5e4a63390ad9ccca696447d"
CORE = "7c3203c284225326e85696c6bd8e03d77a3ec757d7466a816708b815bb66f3dc"
IMAGE = "f940ad7be2725bed57d327cec06d93d5ad2dd401792b0d059c4017a481bade27"
WRITER = "e660b129e6ae9b558d43a14c460d33cef6b194867c8a3b731b2b3015d370c1ea"


def source():
    raw = (HERE/"registers.hia.inc").read_bytes()
    common = (HERE/"share.hepta").read_bytes()
    obj = (Path.cwd()/"experiments/hia_multi_leaf/native/object.hepta").read_bytes()
    need(digest(obj)==WRITER,"ELF writer")
    return raw+common[common.index(b"fn find("):]+obj[obj.index(b"fn clear("):]


def build(compiler, emitter):
    plan = source()
    need(digest(plan)==SOURCE and digest(compiler.read_bytes())==UPDATED,"tool inputs")
    need(assemble_program(plan).sha256==CORE,"HIA emitter Core")
    code,blob = invoke(compiler,plan)
    need(not code and digest(blob)==IMAGE,"HIA emitter")
    with emitter.open("xb") as handle:
        handle.write(blob)
    emitter.chmod(0o500)


def prepare(raw):
    need(0<len(raw)<=LIMIT,"input length")
    program = verify_program(raw)
    need(json.loads(raw)["schema"]=="hepta.hia.program.v8","v8")
    obj = program.as_dict()
    word = validate(obj)
    name, = obj["exports"]
    need(name.isascii() and name.isidentifier() and len(name)<=128,"public symbol")
    return program,word,order(obj)


def emit(emitter, raw):
    original,word,wire = prepare(raw)
    need(digest(emitter.read_bytes())==IMAGE,"emitter identity")
    code,blob = invoke(emitter,wire)
    need(code==0,"register-only emission declined")
    evidence = check(original.as_dict(),blob)
    report = dict(schema="hepta.hia.register-object.v1",source=digest(raw),
                  compiler=UPDATED,plan=SOURCE,plan_core=CORE,writer=WRITER,emitter=IMAGE,
                  core=original.sha256,wire=digest(wire),word=word,object_sha256=digest(blob),
                  object_bytes=len(blob),abi="linux-x86-64-sysv",proof=evidence,
                  executed=False,adopted=False)
    return original,blob,report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--format",required=True,choices=("receipt","object"))
    args = cli.parse_args()
    try:
        payload = sys.stdin.buffer.read(LIMIT+1)
        with TemporaryDirectory() as td:
            emitter = Path(td)/"emit"
            build(args.compiler.resolve(strict=True),emitter)
            _,blob,report = emit(emitter,payload)
        sys.stdout.buffer.write(blob if args.format=="object" else encode(report)+b"\n")
    except (OSError, ValueError, TypeError, KeyError) as err:
        print("register object refused",str(err)[:200],file=sys.stderr)
        raise SystemExit(2)


if __name__=="__main__":
    main()
