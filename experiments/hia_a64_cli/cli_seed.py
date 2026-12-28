"""Materialize four plain-text sources and validate bare native compiler streams."""
from pathlib import Path
from struct import pack,unpack_from
from types import FunctionType
import sys
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"hia_a64_awk")]
import run_awk as boot
import phone
from flow import canonical,pin,need

ASM = "83052f5315fb1c6b15fb8394a67bce5f743b729db273d7f1139ec948b7611e6d"
TEXT = "7d6a2d479ebab2b82b749d86b6f1df8a1e06b2757d795128e4ad31f25ad9e4fd"
IMAGE = "eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f"
HEADER = b"222267 19769062 327680\n"
BASE = {"seed.sh","machine.awk","lower.awk","cli.hepta"}
PRODUCTS = {"alignment.awk","invalid.hia","invalid.awk","translated.awk","exhausted","refused",
            "steps","stage0","plain","diag"} | {k+str(i) for k in ("log","before","after","stage") for i in (1,2,3)}
session = FunctionType(phone.session.__code__,{**phone.session.__globals__,"BASE":BASE,"PRODUCTS":PRODUCTS},
                       "session",phone.session.__defaults__)


def machine():
    raw = boot.sources()["machine.awk"]
    need(pin(raw)=="8767ee9e9b4eeaa8c4b4c0821d23ef052dd0e6a85a5c160d70be19ed7ddfbdda","frozen awk")
    start = raw.index(b'    header = "HIA64CF1"')
    end = raw.index(b"\n}",start)
    return (raw[:start]+b"    n = 0"+raw[end:]).replace(b"\n    mem[8] = n-40",b"").replace(
        b"extent[1]-40,steps",b"extent[1],steps").replace(b"n <= 40",b"n < 1")


def files():
    import cli
    source = cli.source()
    need(pin(source)==ASM,"fixed CLI source")
    return {"cli.hepta":source,"seed.sh":(HERE/"boot.sh").read_bytes(),
            "machine.awk":machine(),"lower.awk":boot.sources()["lower.awk"]}


def parse(raw):
    need(raw.startswith(HEADER) and len(raw)==len(HEADER)+3*873480+327680,"entire plain boot")
    pos = len(HEADER)
    plain = raw[-327680:]
    need(pin(plain)==IMAGE,"same no-option product")
    text = plain[8192:8192+272888]
    need(pin(text)==TEXT,"same HIA body")
    logs = []
    for i in (1,2,3):
        part = raw[pos:pos+873480]
        pos += len(part)
        rc,ns,same = unpack_from("<3Q",part,len(text))
        need(rc==327680 and same==0 and 0<ns<20000000000 and
             part==text+pack("<3Q",rc,ns,same)+text+plain,"native CLI emission "+str(i))
        logs.append(dict(generation=i,elapsed_ns=ns,observed=pin(part),product=pin(plain),
                         before=pin(part[:len(text)]),after=pin(part[272912:545800])))
    return plain,logs


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    out = args.output.resolve()
    need(not out.is_relative_to(root) and not out.exists(),"new output outside checkout")
    sys.path.insert(0,str(root))
    import cli
    samples = files()
    exe,text = cli.product(samples["cli.hepta"])
    need(pin(exe)==IMAGE and pin(text)==TEXT,"exact checked reference")
    out.mkdir(mode=0o700)
    for key,body in samples.items():
        (out/key).write_bytes(body)
        print(key,len(body),pin(body))
