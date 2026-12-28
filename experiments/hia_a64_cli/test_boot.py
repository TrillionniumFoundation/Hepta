"""Run the text-only interpreter without executing any of the emitted machine code."""
from pathlib import Path
import sys
import tempfile
import subprocess
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_cli import inputs
from cli_seed import pin,need,boot,IMAGE,HEADER,TEXT


def check():
    base = inputs()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for key in ("cli.hepta","machine.awk","lower.awk"):
            src = (HERE/key).read_bytes() if key!="lower.awk" else boot.sources()[key]
            need(pin(src)==base[key],"original source "+key)
            (folder/key).write_bytes(src)

        def call(args,rc=0):
            p = subprocess.run(["awk",*args],cwd=folder,capture_output=True,stdin=subprocess.DEVNULL,
                               timeout=240,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"})
            need(p.returncode==rc and not p.stderr,"exact awk result")
            return p.stdout

        translated = call(["-f","lower.awk","cli.hepta"])
        need(pin(translated)=="0d6e25b3ca6ddbfa589b19f922e58710e5141eb0c9ccfea91b894664ee4e158f",
             "verified translation")
        (folder/"translated.awk").write_bytes(translated)
        machine = ["-f","machine.awk","-f","translated.awk"]
        need(not call(["-v","budget=1",*machine,"cli.hepta"],62),"budget refusal")
        (folder/"broken").write_bytes(b"invalid assembly\n")
        need(not call([*machine,"broken"],63),"refusal without product")
        elf = call(["-v","proof=steps",*machine,"cli.hepta"])
        need(pin(elf)==IMAGE and pin(elf[8192:8192+272888])==TEXT and (folder/"steps").read_bytes()==HEADER,
             "entire ARM64 compiler")
    print("PASS direct text bootstrap, assembly and execution-budget controls")


if __name__=="__main__":
    check()
