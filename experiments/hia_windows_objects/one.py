# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Release one pinned Windows object to stdout. No DLL loading or program invocation."""
from pathlib import Path
import json
import platform
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_win import checked, digest, need, shell


def main(target, root, assembler, writer, label):
    if target != "aarch64-pc-windows-msvc":
        raise SystemExit("only aarch64-pc-windows-msvc")
    raw = checked(HERE/"cases.jsonl", "ccc5382a13e52f7830b61e727f3f48d69278e44741750025e3eff627485f42b3")
    rows = {r["path"]: r for r in map(json.loads, raw.splitlines())}
    if label not in rows:
        raise SystemExit("unknown case")
    row = rows[label]
    source = checked(Path(root)/label, row["source"])
    tools = Path(assembler).resolve(strict=True), Path(writer).resolve(strict=True)
    checked(tools[0], "5ce7df1ee6fa3586d3857f80e777c75cb3aa5e6c47a3738d886338c08f037bcf")
    checked(tools[1], "c0fe0c813664677b9196d4708e46d2b7028b8e0eccacd5b1c4404009be5d6480")
    host = {"x86_64": ["qemu-aarch64"], "aarch64": []}[platform.machine()]
    elf = shell(host+[tools[0]], source)
    need(digest(elf) == row["old"], "Linux intermediate")
    obj = shell(host+[tools[1]], elf)
    need(digest(obj) == row["coff"], "Windows object")
    sys.stdout.buffer.write(obj)


if __name__ == "__main__":
    main(*sys.argv[1:])
