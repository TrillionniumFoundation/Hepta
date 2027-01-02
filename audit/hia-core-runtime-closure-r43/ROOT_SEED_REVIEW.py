"""Read-only review of the six-leaf generation seed, not product qualification."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parent

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def tree(rows):
    root = {}
    for row in rows:
        parts = row["path"].split("/")
        assert all(part not in ("", ".", "..") for part in parts)
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            assert isinstance(node, dict)
        assert parts[-1] not in node
        node[parts[-1]] = (row["mode"], row["git_blob"])
    def visit(node):
        records = []
        for name, value in node.items():
            directory = isinstance(value, dict)
            mode, digest = ("40000", visit(value)) if directory else value
            records.append((name.encode() + (b"/" if directory else b""),
                            mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(digest)))
        raw = b"".join(record for _, record in sorted(records))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return visit(root)

packet_raw = (ROOT / "SEED_PACKET.json").read_bytes()
assert pin(packet_raw) == {"bytes": 596888,
    "sha256": "e30a815ac979dae1b341997d9480cd687ec26972ea504eb8b408955622c50d77",
    "git_blob": "08dc2243c5b8f13f8c170d4d528b633ff0824fe8"}
packet = json.loads(packet_raw)
assert packet["base_runtime"] == packet["seed_parent"] == packet["runtime_parent"] == "775fe613f04bc41fe3371b70491508762ef4993c"
assert packet["core"] == "bd9bf30047abc05bb349a21d9fe914924d36a95f"
assert packet["core_tree"] == "ceb73f92ab08f97523ef63a63a79d983428d43f3"
assert packet["old_core"] == "69ba20ce81f3145cccdcd785db3cbc18cae9a64c"
assert packet["branch"] == "codex/hia-runtime-frozen-main-pair-a79e-r1"
assert packet["commit_marker"] == "[hia-cloud-generate]"
assert packet["seed_is_final_pair"] is False and packet["final_runtime"] is None
rows_raw = (ROOT / "SOURCE_ROWS.json").read_bytes()
assert pin(rows_raw) == packet["source_rows"]
rows = json.loads(rows_raw)
assert len(rows) == packet["files_count"] == 12532
assert sum(row["bytes"] for row in rows) == packet["total_bytes"] == 496522136
assert tree(rows) == packet["proposed_tree"] == "219db2b7e04593c199f161fe108134f6e7f8ed46"
after = {row["path"]: dict(row) for row in rows}
before = {name: dict(row) for name, row in after.items()}
leaves = {}
for leaf in packet["files"]:
    name = leaf["path"]
    assert name not in leaves
    leaves[name] = leaf
    for direction in ("before", "after"):
        if leaf[direction] is not None:
            assert pin(leaf[direction]["utf8"].encode()) == leaf[direction]["pin"]
    assert after[name] == {"path": name, "mode": leaf["mode"], **leaf["after"]["pin"]}
    if leaf["before"] is None:
        del before[name]
    else:
        before[name] = {"path": name, "mode": leaf["mode"], **leaf["before"]["pin"]}
assert len(leaves) == 6 and len(before) == 12530
assert sum(row["bytes"] for row in before.values()) == 496460291
assert tree(before.values()) == packet["base_tree"] == "e679f68dceeaafaeb521198e8e3fa5a966297d2f"

arm_pins = {
    ".github/workflows/hia-audited-candidate-integration.yml": "b9d6a742db2f3f6604df26e23edb0a9ef22238d5",
    "scripts/hia_audited_prerequisite_group.py": "83b3d5575bd74cb36715a23f3e127aec8a76a9ce",
    "tests/test_hia_audited_group_gate.py": "b63df47899284c15798e5f2c351bde3b1096565c",
    "tests/test_hia_audited_prerequisite_group.py": "cf5b46be0a16375f9343bca0b9baea2b5d55178e",
}
for name, digest in arm_pins.items():
    assert leaves[name]["after"]["pin"]["git_blob"] == digest

recipe_paths = (".github/scripts/hia_cloud_source_pair.py", ".github/workflows/hia-cloud-source-pair.yml")
span_counts = []
for name in recipe_paths:
    leaf = leaves[name]
    raw = leaf["before"]["utf8"].encode()
    for span in leaf["byte_spans"]:
        assert pin(raw) == span["input"]
        start = span["offset"]
        old, new = span["before_utf8"].encode(), span["after_utf8"].encode()
        assert raw[start:start + len(old)] == old
        raw = raw[:start] + new + raw[start + len(old):]
        assert pin(raw) == span["output"]
    assert raw == leaf["after"]["utf8"].encode()
    for span in reversed(leaf["byte_spans"]):
        start = span["offset"]
        old, new = span["before_utf8"].encode(), span["after_utf8"].encode()
        assert pin(raw) == span["output"] and raw[start:start + len(new)] == new
        raw = raw[:start] + old + raw[start + len(new):]
        assert pin(raw) == span["input"]
    assert raw == leaf["before"]["utf8"].encode()
    span_counts.append(len(leaf["byte_spans"]))
assert span_counts == [7, 3]

factory = leaves[recipe_paths[0]]
old_ast, new_ast = (ast.parse(factory[direction]["utf8"]) for direction in ("before", "after"))
def functions(module):
    return {node.name: ast.dump(node, include_attributes=False) for node in module.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
assert functions(old_ast) == functions(new_ast) and len(functions(old_ast)) == 27
constant_names = {"BASE", "SEED_PARENT", "CORE", "CORE_TREE", "OLD_CORE", "ARM_QUALIFICATION_PIN", "ARM_EXPORTER_PIN"}
def partition(module):
    constants, remainder = {}, []
    for node in module.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in constant_names:
            constants[node.targets[0].id] = ast.literal_eval(node.value)
        else:
            remainder.append(node)
    return constants, ast.dump(ast.Module(body=remainder, type_ignores=[]), include_attributes=False)
old_constants, old_remainder = partition(old_ast)
new_constants, new_remainder = partition(new_ast)
assert set(old_constants) == set(new_constants) == constant_names and old_remainder == new_remainder
for name, key in (("BASE", "base_runtime"), ("SEED_PARENT", "seed_parent"), ("CORE", "core"), ("CORE_TREE", "core_tree"), ("OLD_CORE", "old_core")):
    assert new_constants[name] == packet[key]
for kind, name, path in (("exporter", "ARM_EXPORTER_PIN", "tests/hia_arm64_subject_export.py"),
                         ("qualification", "ARM_QUALIFICATION_PIN", "tests/hia_arm64_github_qualification.py")):
    actual = packet["actual_current_arm_preimages"][kind]
    assert {key: before[path][key] for key in ("bytes", "sha256", "git_blob")} == actual
    assert before[path] == after[path]
    assert new_constants[name] == {key: actual[key] for key in ("bytes", "sha256")}

metadata = packet["metadata_report"]
assert metadata["original_owners_seconds"] == [180, 180, 180]
assert metadata["cleanup_seconds"] == 3 and metadata["whole_seconds"] == 570
assert metadata["actual_generation_executed"] is False and metadata["environment_controls_executed"] is False
assert len(metadata["allowed_generated_paths"]) == 36
assert not (set(metadata["allowed_generated_paths"]) & set(arm_pins))
assert len(metadata["environment_21_ids_unchanged"]) == 21
env_pin = metadata["environment_controls_original_pin"]
env_matches = [name for name, row in before.items() if all(row[key] == value for key, value in env_pin.items())]
assert len(env_matches) == 1 and before[env_matches[0]] == after[env_matches[0]]
assert set(leaves) == set(arm_pins) | set(recipe_paths)
assert set(packet["create_tree_request"]["tree"][i]["path"] for i in range(6)) == set(leaves)
for entry in packet["create_tree_request"]["tree"]:
    assert entry == {"mode": leaves[entry["path"]]["mode"], "path": entry["path"], "sha": leaves[entry["path"]]["after"]["pin"]["git_blob"], "type": "blob"}

result = {
    "schema": "hepta.audit.root-runtime-bd9-generation-seed-review.v1",
    "status": "PASS_SOURCE_REVIEW_ONLY", "packet": pin(packet_raw), "source_rows": pin(rows_raw),
    "base_runtime": packet["base_runtime"], "base_tree": packet["base_tree"],
    "seed_tree": packet["proposed_tree"], "core": packet["core"], "core_tree": packet["core_tree"],
    "source_files": len(rows), "unchanged_existing_files": len(before) - 4,
    "changed_leaves": len(leaves), "new_leaves": 2,
    "reviewed_arm_r5_leaves_identical": True, "factory_functions_unchanged": 27,
    "only_factory_ast_changes": sorted(constant_names), "reversible_recipe_byte_spans": span_counts,
    "original_21_environment_controls_source_unchanged": env_matches[0],
    "original_owner_budgets_seconds": [180, 180, 180], "cleanup_seconds": 3, "whole_seconds": 570,
    "generated_output_paths": 36, "generated_intersection_with_arm_fix": [],
    "product_execution": False, "actual_generation_executed": False,
    "final_pair": False, "public_seed_commit": None,
}
(ROOT / "ROOT_SEED_REVIEW.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
print(json.dumps(result, sort_keys=True))
