"""Build a verified primitive v8 program as disjoint selfhost ELF units.

No imported HIA functions are assumed. All call-connected functions stay in
the same unit, including recursive edges. No unexported code is discarded.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import tempfile

from hepta.hia_program import verify_program
from hepta.hia_program_selfhost import build_program_selfhost
from tools.hia_selfhost_limits import MAX_INSTRUCTIONS


def split(program, *, budget=8192):
    if type(budget) is not int or not 1 <= budget <= MAX_INSTRUCTIONS:
        raise ValueError("invalid operation budget")
    value = program.as_dict()
    if value["schema"] != "hepta.hia.program.v8" or program.structured_bytes is not None:
        raise ValueError("primitive Core v8 required")
    exports = value.get("exports", sorted(program.scalar_entrypoints))
    if not exports:
        raise ValueError("at least one scalar export required")
    bodies = {f["name"]: f for f in value["functions"]}
    graph = {name: set() for name in bodies}
    sizes = {}
    for name, body in bodies.items():
        sizes[name] = sum(len(b["ops"]) for b in body["blocks"])
        for block in body["blocks"]:
            for op in block["ops"]:
                if op["op"] == "call":
                    callee = op["attrs"]["function"]
                    graph[name].add(callee)
                    graph[callee].add(name)
    units = []
    seen = set()
    for root in [*exports, *bodies]:
        if root in seen:
            continue
        component = set()
        todo = [root]
        while todo:
            name = todo.pop()
            if name not in component:
                component.add(name)
                todo.extend(graph[name])
        seen.update(component)
        count = sum(sizes[name] for name in component)
        if count > budget or len(component) > 128:
            raise ValueError(f"indivisible call component at {root} exceeds unit limits")
        if not units or units[-1][0] + count > budget or len(units[-1][1]) + len(component) > 128:
            units.append((count, component))
        else:
            before, names = units.pop()
            units.append((before + count, names | component))
    parts = []
    for count, names in units:
        selected = [entry for entry in exports if entry in names]
        if not selected:
            raise ValueError("unexported component requires a larger unit or an explicit entry")
        part = verify_program(dict(value, exports=selected, functions=[
            body for name, body in bodies.items() if name in names]))
        parts.append((count, part))
    return parts


def build(program, output, *, manifest, manifest_sha256, budget=8192):
    """Publish the ordered export map and object hashes only after all units succeed."""
    parts = split(program, budget=budget)
    output = Path(output).absolute()
    if os.path.lexists(output):
        raise FileExistsError(output)
    listing = {"schema": "hepta.hia.closed-units.v1", "core_sha256": program.sha256,
               "compiler_manifest_sha256": manifest_sha256, "budget": budget,
               "exports": program.as_dict().get("exports", sorted(program.scalar_entrypoints)),
               "units": []}
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "bundle"
        stage.mkdir()
        for i, (count, part) in enumerate(parts):
            obj = stage / f"part{i:04}.o"
            build_program_selfhost(part, obj, manifest=manifest, manifest_sha256=manifest_sha256)
            listing["units"].append({"file": obj.name, "operations": count,
                "core_sha256": part.sha256, "exports": part.as_dict()["exports"],
                "object_sha256": sha256(obj.read_bytes()).hexdigest()})
        (stage / "units.json").write_text(json.dumps(listing, indent=2) + "\n", encoding="utf-8")
        if os.path.lexists(output):
            raise FileExistsError(output)
        stage.rename(output)
    return listing


def main():
    from hepta.cli import _admit_cli_input
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--budget", type=int, default=8192)
    args = parser.parse_args()
    with args.source.open("rb") as fh:
        data = fh.read((8 << 20) + 1)
    if len(data) > 8 << 20:
        parser.error("input exceeds 8 MiB")
    print(json.dumps(build(_admit_cli_input(data), args.output, manifest=args.manifest,
                           manifest_sha256=args.manifest_sha256, budget=args.budget)))


if __name__ == "__main__":
    main()
