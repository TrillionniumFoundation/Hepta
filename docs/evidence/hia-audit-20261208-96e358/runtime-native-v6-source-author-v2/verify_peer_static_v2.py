"""Independent data/AST review. Never imports or executes repository code."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import stat

ROOT = Path(__file__).resolve().parent


def raw(side, name):
    return (ROOT / side / name).read_bytes()


def pin(body, mode="100644"):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest(),
            "mode": mode}


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def definitions(body):
    text = body.decode()
    tree = ast.parse(text)
    return {node.name: ast.get_source_segment(text, node) for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def constants(body):
    result = {}
    for node in ast.parse(body).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                result[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                pass
    return result


def method_records(body):
    text = body.decode()
    return {cls.name + "." + fn.name: ast.get_source_segment(text, fn)
            for cls in ast.parse(text).body if isinstance(cls, ast.ClassDef)
            for fn in cls.body if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")}


def inverse(body, relation):
    assert pin(body) == relation["current"]
    output = bytearray()
    cursor = delta = 0
    for edit in relation["edits"]:
        assert set(edit) == {"offset", "prior", "current"}
        assert type(edit["offset"]) is int and edit["offset"] >= 0
        old, new = edit["prior"].encode(), edit["current"].encode()
        offset = edit["offset"] + delta
        assert cursor <= offset <= len(body) and body[offset:offset + len(new)] == new
        output += body[cursor:offset] + old
        cursor = offset + len(new)
        delta += len(new) - len(old)
    output += body[cursor:]
    previous = bytes(output)
    assert pin(previous) == relation["prior"]
    output = bytearray()
    cursor = 0
    for edit in relation["edits"]:
        old, new = edit["prior"].encode(), edit["current"].encode()
        offset = edit["offset"]
        assert cursor <= offset <= len(previous) and previous[offset:offset + len(old)] == old
        output += previous[cursor:offset] + new
        cursor = offset + len(old)
    output += previous[cursor:]
    assert bytes(output) == body
    return previous


snapshot = json.loads((ROOT / "SNAPSHOT.json").read_bytes())
initial = {}
for name, expected in snapshot["pins"].items():
    body = (ROOT / name).read_bytes()
    observed = pin(body)
    assert observed["bytes"] == expected["bytes"] and observed["sha256"] == expected["sha256"]
    assert oct(stat.S_IMODE((ROOT / name).stat().st_mode)) == expected["mode"]
    initial[name] = body
assert len(initial) == 58 and sum(map(len, initial.values())) == 6285583
author_body = initial["AUTHOR-RESULT.json"]
assert len(author_body) == 15209 and pin(author_body)["sha256"] == "8c0f413ffced2bfa4d020994b7c6a27c5aacbf78e47b0cf4dc18928981304684"
author = json.loads(author_body)
assert author["base_commit"] == "90431713506d19b98409f6874b7ae09941a08b3d"
assert len(author["changes"]) == 28 and author["changed_file_count"] == 28
change_pins = {}
for name, row in author["changes"].items():
    assert pin(raw("after", name)) == row["after"]
    if row["before"] is not None:
        assert pin(raw("before", name)) == row["before"]
    change_pins[name] = row
new_paths = set(author["metadata"]["new_source_paths"])
assert len(new_paths) == 14
assert new_paths == {name for name, row in change_pins.items() if row["before"] is None}

unchanged = []
for name in (".github/scripts/hia_runtime_typed_catalog_history.py",
             "scripts/hia_native_typed_catalog_v3.py",
             "native/config_validation_span_native_jobs_current_catalog_v3.hepta",
             "native/config_validation_span_native_jobs_current_catalog_v3_composition.json",
             "native/hia_typed_workspace_v3_catalog_relation.json",
             ".github/workflows/ci.yml", ".agents/architecture.md"):
    assert raw("before", name) == raw("after", name)
    unchanged.append({"path": name, **pin(raw("after", name))})
retained = []
prefix = "authoring/typed_workspace_catalog_v6/public_base/"
for name in sorted(new_paths):
    if name.startswith(prefix):
        predecessor = name[len(prefix):]
        assert raw("after", name) == raw("before", predecessor)
        retained.append({"path": name, "exact_predecessor": predecessor, **pin(raw("after", name))})
assert len(retained) == 9

relation_name = "native/hia_typed_workspace_v6_catalog_relation.json"
relation = json.loads(raw("after", relation_name))
file_names = set(relation["files"])
assert file_names == {"src/mcp/hia_tool_catalog.json", "src/mcp/server.rs",
                      "src/mcp/hia_contract_tests.rs", "deploy/contracts/hepta-hia-agent-native-v1.json"}
for name, row in relation["files"].items():
    assert inverse(raw("after", name), row) == raw("before", name)
builder_name = "scripts/public_nine_build.py"
assert inverse(raw("after", builder_name), relation["builder"]) == raw("before", builder_name)
builder_before = raw("before", builder_name)
old_select = b"('validation', 'config_validation_span_native_jobs_current_catalog_v3', 'history.v1')"
new_select = b"('validation', 'config_validation_span_native_jobs_current_catalog_v6', 'history.v1')"
assert builder_before.count(old_select) == 1
assert builder_before.replace(old_select, new_select, 1) == raw("after", builder_name)

catalog_name = "src/mcp/hia_tool_catalog.json"
prior_catalog = json.loads(raw("before", catalog_name))
current_catalog = json.loads(raw("after", catalog_name))
wanted = copy.deepcopy(prior_catalog)
assert len(wanted["tools"]) == 11 and len({t["name"] for t in wanted["tools"]}) == 11
semantic = relation["catalog_semantic_changes"]
assert len(semantic) == 3
for change in semantic:
    target = wanted
    for part in change["path"][:-1]:
        target = target[part]
    key = change["path"][-1]
    assert target[key] == change["prior"]
    target[key] = change["current"]
assert wanted == current_catalog
assert semantic[2]["prior"] == ["hia-asm.v1", "core-json", "typed-workspace-json.v3"]
assert semantic[2]["current"] == ["hia-asm.v1", "core-json", "typed-workspace-json.v3", "typed-workspace-json.v6"]
digests = {}
for side in ("before", "after"):
    tools = copy.deepcopy(json.loads(raw(side, catalog_name))["tools"])
    for tool in tools:
        assert "title" not in tool
        tool["title"] = tool["name"].replace("_", " ").upper()
    tools.sort(key=lambda row: row["name"])
    digest = hashlib.sha256(json.dumps(tools, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    contract = json.loads(raw(side, "deploy/contracts/hepta-hia-agent-native-v1.json"))
    assert contract["schema"] == "hepta-native-tool-contract-v1"
    assert contract["tool_count"] == 11 and contract["tools"] == tools and contract["catalog_sha256"] == digest
    digests[side] = digest
server = raw("before", "src/mcp/server.rs")
for change in semantic[:2]:
    old = ('description = "' + change["prior"] + '"').encode()
    new = ('description = "' + change["current"] + '"').encode()
    assert server.count(old) == 1
    server = server.replace(old, new, 1)
assert server == raw("after", "src/mcp/server.rs")

composition = json.loads(raw("after", "native/config_validation_span_native_jobs_current_catalog_v6_composition.json"))
assert raw("after", "native/config_validation_span_native_jobs_current_catalog_v6_composition.json") == encoded(composition)
native_before = raw("before", "native/config_validation_span_native_jobs_current_catalog_v3.hepta")
native = native_before
assert len(composition["catalog_constant_changes"]) == 9
wire_before = b"o" + hashlib.sha256(raw("before", catalog_name)).hexdigest().encode() + b'{\n  "ho'
wire_after = b"o" + hashlib.sha256(raw("after", catalog_name)).hexdigest().encode() + b'{\n  "ho'
assert len(wire_before) == len(wire_after) == 72
for i, change in enumerate(composition["catalog_constant_changes"]):
    assert change["address"] == 24864 + i * 8 and change["function"] == "f57"
    assert change["before"] == int.from_bytes(wire_before[i * 8:(i + 1) * 8], "little")
    assert change["after"] == int.from_bytes(wire_after[i * 8:(i + 1) * 8], "little")
    old, new = change["old_line"].encode(), change["new_line"].encode()
    assert native.count(old) == 1
    native = native.replace(old, new, 1)
assert native == raw("after", "native/config_validation_span_native_jobs_current_catalog_v6.hepta")
for change in reversed(composition["catalog_constant_changes"]):
    assert native.count(change["new_line"].encode()) == 1
    native = native.replace(change["new_line"].encode(), change["old_line"].encode(), 1)
assert native == native_before

before_binding = json.loads(raw("before", "native/runtime_mcp_sources.json"))
binding = json.loads(raw("after", "native/runtime_mcp_sources.json"))
assert len(before_binding["sources"]) == 2099 and len(binding["sources"]) == 2113
assert set(before_binding["sources"]) <= set(binding["sources"])
assert set(binding["sources"]) - set(before_binding["sources"]) == new_paths
binding_changes = {name for name in before_binding["sources"] if before_binding["sources"][name] != binding["sources"][name]}
assert binding_changes == set(change_pins) - new_paths - {".github/scripts/hia_native_prepare.py", "native/runtime_mcp_sources.json"}
for name in binding_changes | new_paths:
    body_pin = pin(raw("after", name))
    assert binding["sources"][name] == {key: body_pin[key] for key in ("bytes", "sha256")}
assert {key for key in binding if before_binding[key] != binding[key]} == {"sources", "current_catalog_validator", "public_hia_service_extension"}
assert binding["current_catalog_validator"] == author["source_derivation"]
old_map = json.loads(raw("before", ".github/scripts/hia_runtime_public_source_relation.json"))
new_map = json.loads(raw("after", ".github/scripts/hia_runtime_public_source_relation.json"))
assert set(old_map["additions"]) <= set(new_map["additions"])
assert set(new_map["additions"]) - set(old_map["additions"]) == new_paths
assert len(old_map["additions"]) == 543 and len(new_map["additions"]) == 557

def_equivalence = {}
for name in ("scripts/hia_native_public_source.py", "scripts/hia_native_route_registry.py", ".github/scripts/hia_native_prepare.py"):
    before = definitions(raw("before", name))
    after = definitions(raw("after", name))
    def_equivalence[name] = {
        "before_definition_count": len(before), "after_definition_count": len(after),
        "unchanged_definitions": sorted(n for n in before if n in after and before[n] == after[n]),
        "changed_definitions": sorted(n for n in before if n in after and before[n] != after[n]),
        "added_definitions": sorted(set(after) - set(before)),
        "removed_definitions": sorted(set(before) - set(after))}
assert len(def_equivalence["scripts/hia_native_public_source.py"]["unchanged_definitions"]) == 19
prepare_before = definitions(raw("before", ".github/scripts/hia_native_prepare.py"))
prepare_after = definitions(raw("after", ".github/scripts/hia_native_prepare.py"))
assert prepare_before["_typed_catalog_history"].replace("def _typed_catalog_history(", "def _typed_catalog_history_v3(", 1) == prepare_after["_typed_catalog_history_v3"]
for name in ("_historical_native_graph_before_typed", "_historical_native_graph",
             "_historical_runtime_main_convergence_before_typed", "_historical_catalog_before_typed"):
    assert prepare_before[name] == prepare_after[name]

history_before = definitions(raw("before", ".github/scripts/hia_runtime_typed_catalog_history.py"))
history_after = definitions(raw("after", ".github/scripts/hia_runtime_typed_catalog_history_v6.py"))
physical_helpers = ("require", "identity", "pin", "stamp", "take", "capture", "recheck", "project")
assert all(history_before[n] == history_after[n] for n in physical_helpers)
history_constants = constants(raw("after", ".github/scripts/hia_runtime_typed_catalog_history_v6.py"))
for path_key, pin_key in (("CATALOG_HELPER", "CATALOG_HELPER_PIN"), ("CATALOG", "CATALOG_PIN"),
                          ("PRIOR_HISTORY", "PRIOR_HISTORY_PIN"), ("PRIOR_CATALOG_HELPER", "PRIOR_CATALOG_HELPER_PIN")):
    p = pin(raw("after", history_constants[path_key]))
    assert history_constants[pin_key] == {k: p[k] for k in ("bytes", "sha256")}

tests = {}
for name, before_count, after_count, unchanged_count in (
        (".github/scripts/test_hia_runtime_typed_catalog_history.py", 17, 20, 15),
        ("scripts/test_hia_native_route_registry.py", 15, 15, 13),
        (".github/scripts/test_hia_native_prepare.py", 70, 70, 68)):
    before, after = method_records(raw("before", name)), method_records(raw("after", name))
    assert len(before) == before_count and len(after) == after_count
    assert set(before) <= set(after)
    unchanged_methods = sorted(k for k in before if before[k] == after[k])
    assert len(unchanged_methods) == unchanged_count
    tests[name] = {"before_methods": before_count, "after_methods": after_count,
                   "unchanged_methods": unchanged_methods,
                   "changed_methods": sorted(k for k in before if before[k] != after[k]),
                   "new_methods": sorted(set(after) - set(before)), "removed_methods": [],
                   "executed_by_this_review": False}

for name, body in initial.items():
    assert (ROOT / name).read_bytes() == body

result = {
    "schema": "hia.independent-runtime-catalog-history-v6-static-review.v1",
    "status": "PASS_STATIC", "candidate_version": "root-v2",
    "author_result": pin(author_body), "base_commit": author["base_commit"],
    "snapshot": {"files": 58, "bytes": 6285583, "full_body_pins_verified": True,
                 "terminal_full_byte_readback_equal": True,
                 "physical_carrier_is_new_private_snapshot": True},
    "source_changes": change_pins, "unchanged_prior_inputs": unchanged,
    "exact_retained_904_bodies": retained,
    "data_reconstruction": {
        "complete_current_and_prior_four_source_relation": True,
        "whole_builder_inverse_and_forward_exact": True,
        "catalog_only_declared_two_descriptions_and_format_extension": True,
        "tool_count": 11, "formats": semantic[2],
        "both_full_titled_sorted_contracts_equal": True, "contract_digests": digests,
        "whole_server_only_two_description_changes": True,
        "native_whole_body_nine_f57_constants_roundtrip": True,
        "native_bytes": len(native_before), "native_source_executed": False,
        "old_and_new_binding_source_counts": [2099, 2113],
        "binding_added_paths": sorted(new_paths), "binding_existing_changed_paths": sorted(binding_changes),
        "binding_unchanged_existing_rows": len(before_binding["sources"]) - len(binding_changes),
        "whole_bind_sources_generator_executed": False,
        "public_relation_additions_counts": [543, 557]},
    "definition_equivalence": def_equivalence,
    "history_physical_helpers_all_byte_equal_to_original": list(physical_helpers),
    "old_typed_v3_selector_body_preserved_with_function_rename_only": True,
    "original_deep_reader_bodies_preserved": ["_historical_native_graph_before_typed", "_historical_native_graph",
                                              "_historical_runtime_main_convergence_before_typed", "_historical_catalog_before_typed"],
    "method_source_comparison": tests,
    "manual_findings": [
        {"id": "H1", "result": "No new blocker found", "evidence": "New history component captures the pinned complete v6 helper, catalog, four-source tuple, builder, old/new native bodies and compositions. It verifies inverse endpoints before creating a private data view."},
        {"id": "H2", "result": "No new blocker found", "evidence": "preceding() admits only two exact reader bodies. The outer v6 projection restores all four 904 source bodies plus the exact v3 builder; it invokes the unchanged v3 history reader and then the original deep reader. Retained Rust and test inputs are data, not executed code."},
        {"id": "H3", "result": "No new blocker found", "evidence": "The original take/capture/recheck/project bodies are byte-identical. Descriptor and pathname identity, mode 0644, regular/nlink1, one-MiB extent, root/ancestor observations and private-view exact file domain remain. try/finally performs source and private-view terminal checks on reader failure as well as success."},
        {"id": "H4", "result": "Metadata-only v2 correction accepted", "evidence": "main removes current_physical_files/source_relation_physical/typed_current_physical_files only from the nested temporary report. catalog removes only the nested current_physical_files. Current real-source observations remain; neither change removes the actual physical checks."},
        {"id": "H5", "result": "No new blocker found", "evidence": "Registry selects v6 only for the exact current catalog bytes, pins the exact new helper before executing it, and preserves the old v3 and v2 fallbacks. Preparation adds one exact binding/helper/map profile and the 2113 metadata preflight; all surviving inputs still reach the unchanged complete-byte historical reader."},
        {"id": "H6", "result": "No negative test removal", "evidence": "Same-byte source/private inode replacement, mode/symlink/hardlink refusal, unexpected private file, source mutation while a retained reader raises, stale native member, mixed four-source tuple and unknown format tests remain. Three new methods bind both old readers, old native source/composition and two distinct history scopes."}
    ],
    "limits": [
        "No repository module, test suite, HIA image, Rust source, native product or whole bind_sources generator was executed by this review.",
        "The 2113-source binding was checked as authored metadata against all available changed bodies and preservation of the 2099 predecessor rows. This is not an independent read of every unchanged repository source.",
        "Registry read() retains its existing ordinary read contract. This review does not claim the standalone registry dynamically loaded helper has a whole-call physical identity seal. The nested historical wrapper explicitly captures and terminally rereads its selected readers and data; the full source workflow owns its separate complete-source seal.",
        "Each recheck loop may stop at its first mismatch. This is fail-closed, not a claim that every later member is still reread after an earlier rejection.",
        "Removing temporary inode metadata makes repeatable logical reports; it does not claim that historical temporary physical identities were the same or that original sources were newly executed.",
        "New source registration, historical admission and static peer approval do not transfer old native/cold/installation/whole-runtime qualifications."
    ],
    "reviewer_read_attempts_retained": [
        {"kind": "pure_local_introspection_failure", "reason": "Initial inspection attempted a list slice on AUTHOR-RESULT.changes, which is a dict; it raised KeyError(slice(None,2,None)) before any candidate execution. Reinspection used dict.items().", "product_failure": False},
        {"kind": "tool_output_truncation", "reason": "An earlier combined source/diff read exceeded output budget. Full relevant bodies were reread in bounded segments before this result.", "product_failure": False}
    ],
    "native_executed": False, "rust_executed": False, "tests_executed": False,
    "production_activated": False, "current_product_qualified": False,
    "reviewer_script": pin(Path(__file__).read_bytes())}
(ROOT / "PEER-STATIC-REVIEW-v2.json").write_bytes(encoded(result))
print(json.dumps({"status": result["status"], "output": str(ROOT / "PEER-STATIC-REVIEW-v2.json"),
                  "report_pin": pin(encoded(result)), "snapshot_files": 58,
                  "data_source_changes": 28, "new_paths": 14,
                  "tests_source_counts": [20, 15, 70], "executed_products": 0}, sort_keys=True))
