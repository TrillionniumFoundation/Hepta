"""Materialize only exact F22 source dependencies for the original codec control."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT.parent / "archive-forward-authoring-execution-v1/readback/members/source-before.json"
rows = json.loads(ORIGINAL.read_bytes())
inventory = {row["path"]: row for row in rows}
assert len(inventory) == len(rows) == 8597
pending = ["tests.test_hia_cold_codec_loops"]
seen = set()
required = {"examples/hia_bootstrap/" + name + ".hepta" for name in
            ("cold_master_archive", "cold_qualification_driver", "seed_bulk_backend", "seed_div_bulk_backend", "cold_master_archive_packer")}
required.add("tools/hia_cold_master_syscalls.S")


def resolve(name):
    relative = name.replace(".", "/")
    for path in (relative + ".py", relative + "/__init__.py"):
        if path in inventory:
            return path


missing = {}
while pending:
    module = pending.pop()
    if module in seen:
        continue
    seen.add(module)
    name = resolve(module)
    if name is None:
        continue
    required.add(name)
    for index in range(1, len(module.split("."))):
        parent = ".".join(module.split(".")[:index])
        if resolve(parent):
            pending.append(parent)
    path = ROOT / "baseline" / name
    if not path.exists():
        missing[name] = inventory[name]
        continue
    raw = path.read_bytes()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == inventory[name]["git_blob"], name
    package = module if name.endswith("/__init__.py") else module.rpartition(".")[0]
    for node in ast.walk(ast.parse(raw)):
        imports = []
        if isinstance(node, ast.Import):
            imports = [item.name for item in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                prefix = package.split(".")[:len(package.split(".")) - node.level + 1]
                name_from = ".".join(prefix + ([node.module] if node.module else []))
            else:
                name_from = node.module or ""
            imports = [name_from] + [name_from + "." + item.name for item in node.names if item.name != "*"]
        for imported in imports:
            if imported.split(".")[0] in ("hepta", "tools", "tests") and resolve(imported):
                pending.append(imported)
for name in sorted(required):
    path = ROOT / "baseline" / name
    if not path.exists():
        missing[name] = inventory[name]
    else:
        raw = path.read_bytes()
        assert len(raw) == inventory[name]["bytes"]
        assert hashlib.sha256(raw).hexdigest() == inventory[name]["sha256"]
        assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == inventory[name]["git_blob"]
print(json.dumps({"base": "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9",
                  "required": [inventory[name] for name in sorted(required)],
                  "missing": list(missing.values()), "complete": not missing}, sort_keys=True))
