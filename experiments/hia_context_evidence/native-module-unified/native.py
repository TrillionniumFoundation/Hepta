"""Run the single checked entry in private child processes. No target execution."""
from pathlib import Path
import os
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,need,sha,pretty,compact,cli
from exercise import prepare,cases,CORE,ENTRY
from restrict import compile_private
from upper import expected

RECEIPT="1db7e5cbd750a73bd364a9e81a117ca3e5c345326752dc751c7da95225487cd9"


def run(args):
    c,verified=prepare(args)
    from hepta.hia_native_byte_runner import _runner_identity,_arguments,MAX_WIRE
    from hepta.clang_capture import run_bounded
    fn=verified.as_dict()["functions"][0]
    need(fn["name"]==ENTRY,"entry")
    records=[]
    with tempfile.TemporaryDirectory(dir=HERE) as directory:
        image,build=compile_private(args,verified,Path(directory))
        raw=(HERE/"private.json").read_bytes()
        need(sha(raw)==RECEIPT and raw==pretty(build),"private link identity")
        pin=build["image_sha256"]
        for name,inputs,status,outputs in cases(c,args):
            need(_runner_identity()==c.parent.RUNNER and sha(image.read_bytes())==pin,"child source binding")
            packet=dict(schema="hepta.hia.byte-call.v1",artifact=str(image),artifact_sha256=pin,
                core_sha256=CORE,runner_sha256=c.parent.RUNNER,function=ENTRY,
                arguments=_arguments(fn,inputs,16384),maximum_bytes=16384)
            child=run_bounded([sys.executable,"-B","-E","-s","-m","hepta.hia_native_byte_runner",
                        str(os.getpid()),str(256<<20),"5"],cwd=c.h,input_text=compact(packet).decode(),
                        timeout=5,stdin_limit=MAX_WIRE,stdout_limit=MAX_WIRE,stderr_limit=65536)
            need(child.returncode==0 and child.raw_stderr==b"" and
                 child.raw_stdout==expected(pin,c.parent.RUNNER,status,inputs[:2]+outputs) and
                 _runner_identity()==c.parent.RUNNER and sha(image.read_bytes())==pin,"observation "+name)
            records.append(dict(name=name,abi_status=0,core_status=status,returncode=child.returncode,
                            stdout_sha256=sha(child.raw_stdout),stderr_sha256=sha(child.raw_stderr)))
            if args.verbose:
                print(name,status,file=sys.stderr,flush=True)
    c.parent.checkout(c.h)
    return dict(schema="hia.unified-isolated.v1",checkout=c.parent.CHECKOUT,core_sha256=CORE,private_link=RECEIPT,
            runner_sha256=c.parent.RUNNER,records=records,generated_target_invoked=False,
            installed=False,timeout_seconds=5,memory_bytes=256<<20)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli().parse_args())))
