"""Generate the alternative native HIA emitter from the frozen authoring model."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

PINS = (
    "498d430f4883e0f04805900400004889e24829c27230488d4c24084885f6740e4839cf7309488d0c374839ca72184d85db741d488d4c24084939ca73134b8d0c1a4839ca730ab80400000048c1e020c34889e1483d0010000072134881ec00100000c6042400482d00100000ebe54889d4c60424004c8994248004000048898c24880400004c89d24c8d9424900400004d85db741131c08a0c0241880c0248ffc04c39d872f1",
    "4889c148c1e920751f4d85db741a488b94248004000031c9458a040a4488040a48ffc14c39d972f0488ba42488040000c3",
    "693c009129ed7c9229411291ea0300914b0109eba3010054c10000b41f000aeb820000540c00018b7f010cebe3000054030100b45f000aebc20000544c00038b7f010ceb620000548000c0d2c0035fd63f0540f1a3000054ff0740d1ff030039290540d1fbffff177f010091ff030039e24302f9ea4702f9ed0302aae2431291e30000b4e9031faaaa6969384a682938290500913f0103eb83ffff54",
    "09fc60d3290100b5030100b4ed4342f9e9031faa4a686938aa692938290500913f0103eb83ffff54ea4742f95f010091c0035fd6",
)


def replace_once(s, before, after):
    if s.count(before)!=1:
        raise ValueError("unexpected emitter source")
    return s.replace(before,after)


def generate(mutable):
    path=mutable/"author.py"
    if sha256(path.read_bytes()).hexdigest()!="ba31e7885f526d9a0036921771b94d31dc604de81334fc778432ec488f7a0d5b":
        raise ValueError("authoring input changed")
    model=runpy.run_path(str(path))
    body=model["BODY"]
    chunks=model["chunks"]
    old_x,old_a=[bytes.fromhex(x) for x in model["SEQUENCES"]["guard"]]
    if old_x[-7:]!=bytes.fromhex("4881ec80040000") or old_a[-4:]!=bytes.fromhex("ff0312d1"):
        raise ValueError("unexpected stack allocation")
    sx,cx,sa,ca=PINS
    for original,stage in ((old_x,old_x[:-7].hex()+sx),(old_a,old_a[:-4].hex()+sa)):
        body=replace_once(body,chunks(original.hex()),chunks(stage))
    old = """        if x != 0:
            ins(o, 3, 0xc48148)
            ins(o, 4, 1152)
            ins(o, 1, 0xc3)
        else:
            ins(o, 4, 0x910003ff | (1152 << 10))
            ins(o, 4, 0xd65f03c0)
"""
    def indent(fragment):
        return "".join("    "+line for line in chunks(fragment).splitlines(True))
    body=replace_once(body,old,"        if x != 0:\n"+indent(cx)+"        else:\n"+indent(ca))
    author=model["author"]
    author.__globals__["BODY"]=body
    return author()


if __name__=="__main__":
    sys.stdout.write(generate(Path(sys.argv[2])))
