# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the Linux AArch64 assembly, WinARM64 object and PE comparisons."""
from pathlib import Path
import json
import os
import platform
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_win import Verifier, corpus, replay, shell, digest, checked, need


def main(root, expanded, region, layout, typed, objects, builder, assembler, out):
    out.mkdir(mode=0o700)
    os.environ["TMPDIR"] = str(out)
    sys.path[:0] = [str(root), str(expanded), str(layout), str(typed)]
    import layout4
    checked(typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    import a64
    from hepta.hia_agent_assembly import assemble_program
    checked(builder, "b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5")
    checked(assembler, "5ce7df1ee6fa3586d3857f80e777c75cb3aa5e6c47a3738d886338c08f037bcf")
    raw = checked(HERE/"windows.hepta.inc", "c0f3eed8bb3f3d36e7261c5ef474b7d0f9ccf2325991d24a0ad2871e483e5378")
    core = assemble_program(raw).sha256
    need(core == "1e49d9a2949e27d6113fcef6c7405ff60062d44b1e14ae5a539bb01c346002c4", "writer Core")
    _, model, cli = layout4.setup(root, region)
    _, body = model(raw)
    host = {"x86_64": ["qemu-aarch64"], "aarch64": []}[platform.machine()]
    image = shell(host+[builder], raw)
    need(image == layout4.image4(cli, body) and
         digest(image) == "c0fe0c813664677b9196d4708e46d2b7028b8e0eccacd5b1c4404009be5d6480", "writer image")
    writer = out/"win-coff"
    writer.write_bytes(image)
    writer.chmod(0o500)
    tools = ["clang-21", "llvm-readobj-21", "llvm-objdump-21", "ld.lld-21"]
    verifier = Verifier(a64, tools, out, host+[writer])
    verifier.anchor()
    normalization = dict(new="frontend", cross="frontend", exports="direct", private="direct",
                         task="lower", enum="enum")
    routes = {k: normalization[v["route"]] for k, v in json.loads((typed/"results.json").read_text())["cases"].items()}
    cases = corpus(region/"result.jsonl", root)
    record, stats = replay(verifier, cases, objects/"results.json", routes,
                           lambda row, src: shell(host+[assembler], src))
    stats.update(core=core, tool=digest(image), source=digest(raw),
                 tools=[shell([cmd, "--version"]).decode().splitlines()[0] for cmd in tools])
    (out/"cases.jsonl").write_bytes(record)
    (out/"facts.json").write_text(json.dumps(stats, sort_keys=True, indent=2)+"\n")
    print(json.dumps(stats, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
