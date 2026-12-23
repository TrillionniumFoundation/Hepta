"""Fixed real finite-word64 module and import-representation controls."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json

REAL_SHA256 = "3f43d170a57243d65aa2147b4352a17151e1a88a8e9d72b8f929b9a5490a1c0e"
ERROR = 0xfffffffb
EFFECTS = (("read", 2), ("write", 4), ("trap", 8))


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def actual_module():
    from experiments.hia_word64_behavior import behavior_cases
    from .word64_partition_binding import partition
    raw, _core, facts = behavior_cases.document("word64")
    workspace, _partition = partition(raw, "behavior_word64", facts["parts"])
    value = json.loads(workspace)
    module = next(row for row in value["modules"] if row["core"]["module"] == value["entry"])
    by_module = {row["core"]["module"]: row for row in value["modules"]}
    imports = []
    for item in module["imports"]:
        target = next(fn for fn in by_module[item["module"]]["core"]["functions"]
                      if fn["name"] == item["symbol"])
        imports.append(dict(item, params=[p["type"] for p in target["params"]],
            returns=list(target["returns"]), effects=list(target["effects"])))
    core = deepcopy(module["core"])
    core["exports"] = ["f0"]
    result = wire({"schema": "hepta.hia.comp-json.v5", "core": core, "imports": imports,
        "exports": [{"local": name, "symbol": name} for name in module["exports"]]})
    if len(result) != 8157 or sha256(result).hexdigest() != REAL_SHA256:
        raise ValueError("original complete 8157-byte finite subject changed")
    return result


def cases():
    original = actual_module()
    value = json.loads(original)
    rows = [{"name": "actual-word64-module", "wire": original, "accepted": True, "legacy": False}]
    for mask in range(0, 16, 2):
        new = deepcopy(value)
        for item in new["imports"]:
            item["effects"] = [name for name, bit in EFFECTS if mask & bit]
        rows.append({"name": "effects-" + str(mask), "wire": wire(new), "accepted": True, "legacy": mask == 14})
    invalid = [
        ("unknown-effect", ["unknown"]), ("alloc-effect", ["alloc"]),
        ("duplicate-effect", ["read", "read"]), ("duplicate-full", ["read", "write", "trap", "read"]),
        ("nonarray-effect", "read"), ("null-effect", None), ("bool-effect", True),
        ("integer-effect", 14), ("nonstr-effect", ["read", 4]),
    ]
    for name, effects in invalid:
        new = deepcopy(value)
        new["imports"][0]["effects"] = effects
        rows.append({"name": name, "wire": wire(new), "accepted": False, "legacy": False})
    for name, field, replacement in [
        ("unknown-param", "params", ["u16"]), ("resource-return", "returns", ["readbuf"]),
        ("two-returns", "returns", ["u64", "u64"]), ("two-reads", "params", ["readbuf", "readbuf"]),
        ("three-writes", "params", ["mutbuf", "mutbuf", "mutbuf"]),
    ]:
        new = deepcopy(value)
        new["imports"][0][field] = replacement
        rows.append({"name": name, "wire": wire(new), "accepted": False, "legacy": False})
    if len(rows) != 23 or len({row["name"] for row in rows}) != len(rows):
        raise ValueError("closed complete frontend representation matrix changed")
    return rows
