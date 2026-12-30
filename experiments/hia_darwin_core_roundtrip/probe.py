# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read just the fixed old HIA route classifier's return tag. Separate from normal boot."""
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold import digest,read,need,invoke,SIGNED,seed_build,STREAM,split
from compare import checked

ROUTE = "3c1d34205d528620731005d0a4c807bee5c436bdec0111970c8455820478a2ee"
TEXT = "1ddd79346c3a19a922e4ea193c83d0e39b1a7a6e5fa9cf01ba6c64fd050f2452"
IMAGE = "39ee305303c8f41670227f62e84a674e56ccf9532475dffe78950a9463f5accd"
PROBE = "fe7494bf31182a5803900cf8831ca882c5c04ebd8bb9eac858212b2114118fbd"


def build(src,prior,driver):
    sys.path.insert(0,str(driver))
    import model
    raw = read(src/"round.stream",STREAM)
    need(digest(split(raw)[0]) == ROUTE,"route source")
    image,parts = seed_build(src,raw)
    body = parts[0]
    need(digest(body) == TEXT and image[18032:133396] == body,"same classifier")
    words = json.loads((HERE/"probe.json").read_bytes())
    if platform.system() == "Linux":
        with TemporaryDirectory() as tmp:
            model.HERE = Path(tmp)
            (model.HERE/"entry.S").write_bytes((HERE/"probe.S").read_bytes())
            need(model.bridge() == words,"assembly reference")
    mach = model.layout(prior)
    mach.WORK = 10 << 20
    command = mach.image(words,[body]+[b""]*10)
    need(digest(command) == IMAGE,"diagnostic image")
    return command


def measure(path,host,examples):
    checked(host,SIGNED)
    def tag(data):
        result = invoke(path,data)
        need(len(result) == 4,"u32 tag")
        return int.from_bytes(result,"little")
    table = {}
    registered = json.loads((HERE/"compare.json").read_bytes())["cases"]
    for name,src in examples.items():
        need(registered[name]["source"] == digest(src),"registered source")
        core = invoke(host,b"to-core\n"+src)
        need(registered[name]["core"] == digest(core),
             "fixture pair")
        table[name] = dict(original=tag(src),json=tag(core),bytes=len(core))
    smallest = invoke(host,b"to-core\n"+examples["bind"])
    limits = {k:tag(smallest.ljust(k,b" ")) for k in (262143,262144,262145)}
    return dict(cases=table,limits=limits,source=ROUTE,code=TEXT,unsigned=IMAGE,
                signed=digest(path.read_bytes()))


def diagnose(src,prior,driver,host,base,renderer):
    command = build(src,prior,driver)
    need(platform.system() == "Darwin" and platform.machine() == "arm64","Apple Silicon")
    parts = split(read(base/"maker.stream","e6406e83629a6302402968ba1edead77ff4345d7636876112c85bb6ac723e30b"))
    cases = dict(frontend=parts[6],driver=parts[9],renderer=renderer.read_bytes())
    for name in ("bind","coff","check"):
        cases[name] = (base/(name+".inc")).read_bytes()
    with TemporaryDirectory(dir=host.parent) as root:
        path = Path(root)/"hia-route-test"
        with path.open("xb") as f:
            f.write(command)
        path.chmod(0o700)
        subprocess.run(["/usr/bin/codesign","--sign","-","--identifier",
                        "foundation.hepta.hia-route-test",path],check=True,timeout=30)
        checked(path,PROBE)
        output = measure(path,host,cases)
    need(output["limits"] == {262143:1,262144:1,262145:0},"JSON route threshold")
    need(all(v["original"] == 5 and v["json"] == int(v["bytes"] <= 262144)
             for v in output["cases"].values()),"same shapes")
    print(json.dumps(output,sort_keys=True,indent=2))


if __name__ == "__main__":
    args = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
    if len(args) == 3 and platform.system() == "Linux":
        print(digest(build(*args)))
    else:
        diagnose(*args)
