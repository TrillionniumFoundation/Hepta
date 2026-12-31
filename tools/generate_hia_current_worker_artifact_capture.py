"""Author the exact current artifact-capture policy and single-image ELF packer.

The restored HIACAP01 policy is compiled by the current ordinary author. Its
original two syscall sources are independently assembled only to capture the
template. The eventual product is emitted by the HIA packer from a fresh B3
application image; this author neither compiles nor executes that product.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_elf_linker import SOURCE as LINK_SOURCE
from tools.generate_hia_agent_artifact_capture import document as policy_document
from tools.hia_current_worker_artifact_capture import (
    FRAME, HOLE, MAX_IMAGE, POLICY, PACKER, START, READ, adapter_source, require,
)
from tools.hia_native_adapter_binding import bind_adapter, elf_header

ROOT = Path(__file__).resolve().parents[1]
AUTHOR = "tools/generate_hia_current_worker_artifact_capture.py"


def document(source, module):
    nodes = ast.parse(source).body
    names = {node.name: "f" + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(p) for p in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8", "module": module,
                                  "functions": functions})


def packer_program(prefix, hole):
    require(type(prefix) is bytes and 176 < len(prefix) < MAX_IMAGE
            and type(hole) is int and 177 <= hole <= len(prefix) - 4
            and prefix[hole - 1:hole + 4] == b"\xe8\0\0\0\0",
            "one exact CALL displacement in a complete ELF template required")
    body = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 17 or length(s) > {MAX_IMAGE}:
        return 4294967295
    if uint(s, 0, 8) != {int.from_bytes(FRAME, 'little')}:
        return 4294967295
    image = uint(s, 8, 8)
    if image != length(s) - 16:
        return 4294967295
    size = {len(prefix)} + image
    if size > {MAX_IMAGE} or length(o) < size:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        chunk = prefix[at:at + 8]
        body += f"    write(o, {at}, {int.from_bytes(chunk, 'little')}, {len(chunk)})\n"
    body += f'''    write(o, 96, size, 8)
    write(o, 104, size, 8)
    write(o, {hole}, {len(prefix) - hole - 4}, 4)
    copy_bytes(s, o, 16, {len(prefix)}, image)
    return size
'''
    return body + LINK_SOURCE[LINK_SOURCE.index("\ndef uint("):]


def render(start, reader):
    from tools.build_hia_agent_batch_commit import adapter_layout

    selected = adapter_source(start, reader)
    with TemporaryDirectory(prefix="hia-current-artifact-capture-") as folder:
        stub, holes, object_sha = adapter_layout(Path(folder), "capture.S", selected, {"policy": HOLE})
    require(tuple(holes) == ("policy",), "capture transport has an extra application role")
    header = elf_header()
    packer = document(packer_program(header + stub, len(header) + holes["policy"]),
                      Path(PACKER).stem)
    packer = bind_adapter(packer, selected, stub, (holes["policy"],))
    products = {POLICY: render_assembly(policy_document()).encode("utf-8"),
                PACKER: render_assembly(packer).encode("utf-8")}
    return products, {"adapter_bytes": len(stub), "adapter_sha256": sha256(stub).hexdigest(),
        "adapter_object_sha256": object_sha, "application_call_hole": holes["policy"],
        "projected_source_sha256": sha256(selected).hexdigest(), "native_product_calls": 0}


def author(output):
    from tools.hia_current_worker_products import Inputs, write_new

    output = Path(output)
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not (output == ROOT or output in ROOT.parents or ROOT in output.parents),
            "explicit output must be independent of Core")
    if not os.path.lexists(output):
        output.mkdir(mode=0o700)
    value = output.lstat()
    require(output.resolve(strict=True) == output and stat.S_ISDIR(value.st_mode)
            and value.st_uid == os.geteuid() and not value.st_mode & 0o022
            and not any(output.iterdir()), "owned ordinary empty output directory required")
    inputs = Inputs()
    try:
        start, reader = (inputs.read(ROOT / name) for name in (START, READ))
        products, report = render(start, reader)
        refs = {name: write_new(output / Path(name).name, raw, 0o600)
                for name, raw in products.items()}
        require(all(inputs.read(row["path"], expected=row) == products[name]
                    for name, row in refs.items()), "generated capture source changed")
        return {"schema": "hepta.hia.current-artifact-capture-source.v1",
                "inputs": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                           for name, raw in ((START, start), (READ, reader))},
                "outputs": refs, **report}
    finally:
        inputs.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", required=True, type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(author(args.output_directory), sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
