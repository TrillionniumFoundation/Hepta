# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check a two-step native upgrade and the direct CLI output against independent layouts."""
from itertools import accumulate
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import forge


def inspect(h,kit,tmp):
    start,parts = forge.load(h)
    import verify as cold
    import bridge,seed
    exp = h/"experiments"
    b = exp/"hia_arm64_entry_binding"
    sys.path[:0] = [str(exp/"hia_arm64_toolkit"),str(b)]
    import assemble,binding,check
    from start import need,digest,pin
    cli = kit/"hia-target"
    binder = kit/"hia-bind"
    image = pin(cli,forge.IMAGE)
    trusted = pin(binder,forge.TOOL)
    old = start.pieces(h)
    stream = b"".join(parts)
    initial,_ = start.build(old)
    g0 = forge.save(start,tmp/"g0",initial,start.IMAGE)
    mid = cold.guest(g0,stream)
    reference,bodies = start.build(parts)
    need(reference == image,"cold bootstrap")
    # The old writer emits the startup for this first transitional image.
    baseline = seed.link(bodies,seed.parse(old[7]),seed.parse(old[8]))
    need(mid == baseline and mid[8192:9056] == bridge.reference(h,bodies),"old-to-new")
    g1 = forge.save(start,tmp/"g1",mid,forge.MID)
    need(cold.guest(g1,stream) == image and cold.guest(cli,stream) == image,"final bootstrap")
    # The common bridge and all body bytes move by exactly 48.
    layout = list(accumulate((len(body) for body in bodies),initial=9104))
    end = layout[-1]
    need(end == unpack_from("<Q",image,96)[0] == 3140420 and not any(image[end:]),"used bytes")
    need(image[8248:end] == mid[8200:end-48] and image[9104:end] == b"".join(bodies),"moved bytes")
    obj = tmp/"choice.o"
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-c",HERE/"choice.S","-o",obj],
                   check=True,timeout=15)
    subprocess.run(["llvm-objcopy-21","-O","binary","--only-section",".text",obj,tmp/"raw"],
                   check=True,timeout=15)
    expected = (tmp/"raw").read_bytes()
    need(len(expected) == layout[7]-8192+4 and image[8192:8248] == expected[:56],"selector")
    opcode, = unpack_from("<I",image,8244)
    need(opcode == 0x1409cf07 and 8244+4*(opcode % (1<<26)) == layout[7] == 2579536,"tail")
    need("tail 8244 0x1409cf07 lr = (2579536, lr)" in (HERE/"Choice.lean").read_text(),"tail table")
    tools = {}
    names = tuple(cold.LABELS)+("driver","windows","bind")
    sources = parts+[pin(b/"bind.hepta.inc",forge.BIND)]
    for key,src in zip(names,sources,strict=True):
        actual = cold.guest(cli,b"cli\n"+src)
        text = seed.encode(seed.parse(src))
        need(actual == assemble.place(cold,parts[7],text),key)
        if key == "bind":
            need(actual == trusted,"deployed tool")
        tools[key] = dict(source=digest(src),image=digest(actual),bytes=len(actual),text=len(text))
    failures = {"empty":b"","prefix":b"cli","no_source":b"cli\n","syntax":b"cli\nbad\n",
                "newline":b"cli\n"+parts[0][:-1],
                "operation":b"cli\n"+parts[0].replace(b"buffer.len(",b"buffer.non(",1),
                "two":b"cli\n"+parts[1]*2,"too_long":b"cli\n"+parts[1].ljust((1<<20)-3)}
    for src in failures.values():
        cold.guest(cli,src,75)
    source = pin(b/"probe.hepta.inc",binding.PROBE)
    private = cold.guest(cli,b"aarch64-unknown-linux-gnu\n"+source)
    need(digest(private) == binding.TEST_OBJECT,"object")
    approved = binding.trusted(cold,h,None)
    alias = b"hia_probe"
    bound,stack = binding.bind(cold,binder,approved,source,private,alias,"f0",binding.STACK)
    need(digest(bound) == check.BOUND,"published symbol")
    controls = check.controls(cold,binder,approved,source,private,alias,bound)
    return dict(transition=[digest(initial),digest(mid),digest(image)],modules=tools,
                bridge=digest(image[8192:9104]),tail=dict(pc=8244,target=layout[7],word=hex(opcode)),
                cli_controls=sorted(failures),controls=controls,object=digest(private),bound=digest(bound),
                stack=stack,used=end,remaining=len(image)-end,application_execution=False)


if __name__ == "__main__":
    with TemporaryDirectory() as scratch:
        result = inspect(*(Path(p).resolve(strict=True) for p in sys.argv[1:]),Path(scratch))
        print(json.dumps(result,sort_keys=True,indent=2))
