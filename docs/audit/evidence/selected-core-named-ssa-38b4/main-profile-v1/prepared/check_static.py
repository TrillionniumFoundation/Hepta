"""Read-only AST, full-byte and source-difference checks. Imports no project code."""
from __future__ import annotations
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
prepared = json.loads((ROOT / "PREPARATION.json").read_bytes())
matrix = json.loads((ROOT / "MATRIX.json").read_bytes())

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def write(name, value):
    (ROOT / name).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")

observed = {}
for row in matrix["rows"]:
    if row["main"] is None:
        continue
    raw = (SOURCE / row["path"]).read_bytes()
    actual = pin(raw)
    assert all(actual[key] == row["main"][key] for key in actual), row["path"]
    observed[row["path"]] = actual
for row in prepared["changes"]:
    raw = (SOURCE / row["path"]).read_bytes()
    actual = pin(raw)
    assert all(actual[key] == row[key] for key in actual), row["path"]
    observed[row["path"]] = actual
assert len(observed) == 39

asts = {}
for relative in observed:
    if relative.endswith(".py"):
        asts[relative] = ast.parse((SOURCE / relative).read_text(), filename=relative)

def assignment(tree, name):
    result = [n.value for n in tree.body
              if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    assert len(result) == 1, name
    return result[0]

def literal(tree, name):
    return ast.literal_eval(assignment(tree, name))

named_path = "tools/qualify_hia_selected_main_translation.py"
bridge_path = "tools/qualify_hia_selected_main_model_bridge.py"
named = asts[named_path]
bridge = asts[bridge_path]
named_inputs = literal(named, "SOURCE_FILES")
checker_names = literal(named, "CHECKER_FILES")
model_files = literal(asts["tools/hia_selected_model_bridge.py"], "MODEL_FILES")
bridge_expr = assignment(bridge, "SOURCE_FILES")
assert isinstance(bridge_expr, ast.BinOp) and isinstance(bridge_expr.op, ast.Add)
bridge_tail = ast.literal_eval(bridge_expr.right)
bridge_inputs = named_inputs + tuple(model_files) + bridge_tail
assert len(named_inputs) == len(set(named_inputs)) == 30
assert len(bridge_inputs) == len(set(bridge_inputs)) == 36
assert set(bridge_inputs) <= set(observed)
assert len(checker_names) == len(set(checker_names)) == 13
assert all("hepta/" + name in named_inputs for name in checker_names)
assert literal(named, "TIMEOUT_SECONDS") == 60
assert literal(named, "SCHEMA") == "hepta.hia.selected-named-translation.main.v1"
assert literal(bridge, "SCHEMA") == "hepta.hia.selected-model-bridge.main.v1"

pairs = (
    ("historical/named-qualifier.py", named_path),
    ("historical/bridge-qualifier.py", bridge_path),
    ("historical/named-tests.py", "tests/test_hia_selected_main_translation.py"),
    ("historical/bridge-tests.py", "tests/test_hia_selected_main_model_bridge.py"),
)
functions = {}
adaptation = []
for old_name, new_name in pairs:
    old_raw = (ROOT / old_name).read_text()
    new_raw = (SOURCE / new_name).read_text()
    adaptation.extend(difflib.unified_diff(old_raw.splitlines(keepends=True),
                                         new_raw.splitlines(keepends=True),
                                         fromfile=old_name, tofile=new_name))
    old_ast, new_ast = ast.parse(old_raw), ast.parse(new_raw)
    def definitions(tree, raw):
        lines = raw.splitlines(keepends=True)
        return {node.name: "".join(lines[node.lineno - 1:node.end_lineno])
                for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    before, after = definitions(old_ast, old_raw), definitions(new_ast, new_raw)
    same = sorted(key for key in before.keys() & after.keys() if before[key] == after[key])
    changed = sorted(key for key in before.keys() & after.keys() if before[key] != after[key])
    functions[new_name] = {"old": len(before), "new": len(after), "unchanged": same,
                          "changed": changed, "added": sorted(after.keys() - before.keys()),
                          "removed": sorted(before.keys() - after.keys())}
    if new_name == named_path:
        assert changed == ["portable_profile", "qualify", "validate_report"]
        assert functions[new_name]["added"] == ["checker_source_observation", "source_process_conditions"]
        assert functions[new_name]["removed"] == ["executing_checker"]
        for key in ("prepare_export", "proof_sources", "run_lean", "check_kernel", "dependencies",
                    "identity", "snapshot", "support_paths", "changed_source", "mismatched_target"):
            assert before[key] == after[key], key
    if new_name == bridge_path:
        assert changed == ["imported_sources", "qualify", "validate_report"]
        assert not functions[new_name]["added"] and not functions[new_name]["removed"]
        for key in ("prepare_export", "prepare_negative", "negative_dependencies",
                    "negative_diagnostics", "check_negative", "proof_sources"):
            assert before[key] == after[key], key
(ROOT / "ADAPTATION.diff").write_text("".join(adaptation))

diff = []
for row in prepared["changes"]:
    text = (SOURCE / row["path"]).read_text()
    diff.extend(difflib.unified_diff([], text.splitlines(keepends=True),
                                   fromfile="/dev/null", tofile="b/" + row["path"]))
(ROOT / "SOURCE.diff").write_text("".join(diff))

def method_count(tree):
    return sum(isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
               for node in ast.walk(tree))
assert method_count(asts["tests/test_hia_selected_main_translation.py"]) == 11
assert method_count(asts["tests/test_hia_selected_main_model_bridge.py"]) == 8

# All top-level repository imports of the actual exporter and observed checker
# modules are present. Lazy, selector-owned entry points are not called here.
def top_level_imports(node):
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(child, (ast.Import, ast.ImportFrom)):
            yield child
        else:
            yield from top_level_imports(child)

def repo_imports(relative):
    module = relative[:-3].replace("/", ".")
    package = module.rsplit(".", 1)[0]
    for node in top_level_imports(asts[relative]):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif node.level:
            parent = ".".join(package.split(".")[:len(package.split(".")) - node.level + 1])
            if node.module:
                names = [parent + "." + node.module]
            else:
                names = [parent + "." + alias.name for alias in node.names]
        elif node.module:
            names = [node.module]
        for name in names:
            if name.startswith(("hepta.", "tools.")):
                yield name.replace(".", "/") + ".py"
            elif name == "tools":
                for alias in node.names:
                    yield "tools/" + alias.name + ".py"

roots = {"tools/qualify_hia_selected_formal.py",
         *("hepta/" + value for value in checker_names)}
seen, pending, edges = set(), sorted(roots), {}
while pending:
    relative = pending.pop()
    if relative in seen:
        continue
    assert relative in asts, relative
    seen.add(relative)
    dependencies = sorted(set(repo_imports(relative)))
    edges[relative] = dependencies
    for child in dependencies:
        assert child in named_inputs, (relative, child)
        pending.append(child)

result = {
    "schema": "hepta.selected-main-formal.source-static.v1",
    "status": "STATIC_SOURCE_CHECK_PASS",
    "base_commit": prepared["base_commit"], "base_tree": prepared["base_tree"],
    "new_source_paths": len(prepared["changes"]), "unchanged_main_paths_read": 27,
    "local_source_paths": len(observed), "python_sources_parsed_without_import": len(asts),
    "named_source_inputs": len(named_inputs), "bridge_source_inputs": len(bridge_inputs),
    "checker_source_observations": len(checker_names),
    "tests_declared": {"named": 11, "bridge": 8},
    "actual_top_level_imports_complete": edges,
    "source_function_differences": functions,
    "preserved": {
        "all_27_existing_main_input_bytes": True,
        "actual_selected_exporter": True,
        "seven_mathematical_model_bytes": True,
        "existing_top_level_models_and_fixed_spec_gate": True,
        "historical_73a75_source": True,
        "original_run_lean_and_60_seconds": True,
        "wrong_return_target_and_two_rfl_five_dependency_negative": True
    },
    "execution": {"project_modules_imported": False, "unittest": False, "lean": False,
                  "hia_native_vm_installed_or_product_workflow": False},
    "source_files": observed
}
write("STATIC.json", result)
write("SOURCE_INPUTS.json", {
    "schema": "hepta.selected-main-formal.source-inputs.v1",
    "base_commit": prepared["base_commit"],
    "named": [{"path": p, **observed[p]} for p in named_inputs],
    "bridge": [{"path": p, **observed[p]} for p in bridge_inputs],
})
print(json.dumps({key: result[key] for key in (
    "status", "new_source_paths", "unchanged_main_paths_read", "local_source_paths",
    "python_sources_parsed_without_import", "named_source_inputs",
    "bridge_source_inputs", "checker_source_observations", "tests_declared", "execution")},
    sort_keys=True))
