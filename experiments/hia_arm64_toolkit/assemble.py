# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild three Linux ARM64 tools without prior HIA images."""
import json
import os
from pathlib import Path
from struct import pack_into, unpack_from
import sys
from tempfile import TemporaryDirectory

BUILD = "62964d788ab6c6590e70c10f3316791905ab1f8517ae3b72476336f6d66c7abb"
TARGET = "af9922f5edd48a6bab1f73a0a390e6fa376b0183c5963633a68a01dc44ee5d1e"
LAYOUT = "20a1f3d8352ec1eb4f8c9525e9b737af3df0284e10e4c8373ab88cf5e113252e"
OBJECTS = {
    "combine":"eceba67e5f77bd011ed93e4110ea20ad2cf0392a3f7f00052c71a096e5056c66",
    "driver":"2bf2a91531da8f2b20d38c7970cbf36dde960d84af4694445e9f25552218bbad",
    "windows":"516748777b4d8d6793dacea10666b6bb70e6e905e051a27290be6e2899dfa48e",
}


def cli(cold,exp):
    from source import apply
    raw = (exp/"hia_a64_cli/cli.hepta").read_bytes()
    for module,diff in [("expanded_host","cli"),("regions","extend"),("core_json","entry")]:
        raw = apply(raw,(exp/("hia_arm64_"+module)/(diff+".patch")).read_bytes())
    cold.need(cold.digest(raw) == LAYOUT,"object layout")
    return raw


def place(cold,layout,text):
    emit = cold.seed.evaluator(cold.seed.parse(layout))
    scratch = bytearray(1<<20)
    pack_into("<Q",scratch,858112,240)
    used = 8192+len(text)
    out = bytearray((used+65535)&-65536)
    emit("f50",[out,scratch])
    cold.need(unpack_from("<QQ",scratch,858112) == (3384,0)
              and emit("f34",[out,scratch]) == 1,"startup")
    emit("f1",[out,used,len(out)])
    out[8192:used] = text
    return bytes(out)


def materialize(cold,path,data,stamp):
    cold.need(cold.digest(data) == stamp,"image")
    with path.open("xb") as file:
        file.write(data)
    cold.pin(path,stamp)
    path.chmod(0o500)


def build(root,dest):
    exp = root/"experiments"
    sys.path[:0] = [str(exp/"hia_arm64_cold_start"),str(exp/"hia_arm64_entry_binding")]
    import verify as cold
    import build as binder
    import binding
    d = exp/"hia_arm64_runtime_targets"
    pins = json.loads(cold.pin(d/"build.json",BUILD))
    stream = cold.assemble(root)
    compact = cli(cold,exp)
    wide = cold.pin(exp/"hia_arm64_inprocess_boot/wide.hepta.inc",
                    pins["components"]["wide"]["source"])
    with TemporaryDirectory(dir=dest.parent) as private:
        tmp = Path(private)
        g3,original,receipt = cold.cold(stream,tmp)
        components = {}
        for name,expected in OBJECTS.items():
            facts = pins["components"][name]
            raw = cold.pin(d/(name+".hepta.inc"),facts["source"])
            actual = cold.guest(g3,raw)
            reference = cold.seed.encode(cold.seed.parse(raw))
            n = len(reference)
            cold.need(cold.digest(actual) == expected and n == facts["text"]
                      and cold.digest(reference) == facts["body"] and actual[64:64+n] == reference,
                      (name,"object"))
            components[name] = place(cold,wide if name == "combine" else compact,actual[64:64+n])
            cold.need(cold.digest(components[name]) == facts["image"],name)
        packer = tmp/"combine"
        materialize(cold,packer,components["combine"],pins["components"]["combine"]["image"])
        joined = cold.guest(packer,original+components["driver"]+components["windows"])
        cold.need(len(joined) == pins["bytes"] and cold.digest(joined) == TARGET == pins["image"],"target")
        binder.build(cold,g3,stream,tmp/"hia-bind")
        materialize(cold,tmp/"hia-target",joined,TARGET)
        targets = cold.guest(tmp/"hia-target",b"targets\n").decode().splitlines()
        cold.need(targets == ["aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
                              "arm64-apple-ios16.0","aarch64-pc-windows-msvc"],"target list")
        cold.guest(tmp/"hia-target",b"unknown\n",75)
        cold.guest(tmp/"hia-bind",b"",75)
        probe = cold.pin(exp/"hia_arm64_entry_binding/probe.hepta.inc",binding.PROBE)
        sample = {t:cold.digest(cold.guest(tmp/"hia-target",t.encode()+b"\n"+probe)) for t in targets}
        cold.need(sample[targets[0]] == cold.digest(cold.guest(g3,probe)) == binding.TEST_OBJECT,"probe")
        deliver = {"hia-as":(original,cold.IMAGE),"hia-target":(joined,TARGET),
                   "hia-bind":(cold.pin(tmp/"hia-bind",binder.TOOL),binder.TOOL)}
        report = dict(tools={name:dict(bytes=len(raw),sha256=stamp)
                             for name,(raw,stamp) in deliver.items()},
                      bootstrap=receipt,sample=sample,components=OBJECTS,prior_hia=False,
                      native_guest="Linux AArch64 via QEMU",program_execution=False)
        dest.mkdir(mode=0o700)
        for name,(raw,stamp) in deliver.items():
            materialize(cold,dest/name,raw,stamp)
        with (dest/"SHA256SUMS").open("x") as out:
            for name,(_,stamp) in sorted(deliver.items()):
                out.write(f"{stamp}  {name}\n")
        print(json.dumps(report,sort_keys=True,indent=2))


if __name__ == "__main__":
    os.umask(0o077)
    build(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).absolute())
