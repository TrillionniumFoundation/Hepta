"""Independent whole-byte archive review; imports no project code."""
from pathlib import Path
import ast, copy, hashlib, json, stat, time, zipfile

ROOT = Path(__file__).resolve().parent
def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
def function_text(raw, name):
    tree = ast.parse(raw)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return b"".join(raw.splitlines(keepends=True)[node.lineno-1:node.end_lineno])

started = time.monotonic_ns()
archive_raw = (ROOT / "custody/SOURCE_PROFILE_ORIGINALS.zip").read_bytes()
assert pin(archive_raw)["git_blob"] == "e2292cfefcc7e86dd9b9a560023ecc592e20d8ad"
manifest_raw = (ROOT / "custody/MANIFEST.json").read_bytes()
assert pin(manifest_raw)["git_blob"] == "77e65802c2d4cfb32228b06a3cec9fea42d916df"
manifest = json.loads(manifest_raw)
with zipfile.ZipFile(ROOT / "custody/SOURCE_PROFILE_ORIGINALS.zip") as archive:
    infos = archive.infolist()
    assert len(infos) == len(set(i.filename for i in infos)) == manifest["member_count"] == 159
    assert set(i.filename for i in infos) == {r["path"] for r in manifest["members"]}
    contents = {i.filename: archive.read(i.filename) for i in infos}
    info_by_name = {i.filename: i for i in infos}
    for row in manifest["members"]:
        info = info_by_name[row["path"]]
        assert pin(contents[row["path"]]) == row["pin"]
        assert oct(info.external_attr >> 16) == row["mode"]
    assert sum(map(len, contents.values())) == manifest["expanded_bytes"] == 23601164

def task(name):
    return contents["task/" + name]
result_raw = task("admission-attempt001/RESULT.json")
assert pin(result_raw)["git_blob"] == "94a118d2e7505197967382e1aef8fb5c26c234d3"
observed = json.loads(result_raw)
assert observed["passed"] and len(observed["controls"]) == 8
assert all(c["passed"] for c in observed["controls"])
assert sum("rejected_as" in c for c in observed["controls"]) == 6
assert observed["native_product_calls"] == observed["external_assembler_calls"] == observed["vm_calls"] == 0
assert not observed["target_mapped_or_executed"]
assert not observed["forbidden_events"] and not observed["unexpected_project_python"]
assert observed["source_before"] == observed["source_after"] and len(observed["source_before"]) == 95
frozen = json.loads(contents["FROZEN_INPUTS.json"])
assert len(frozen) == 95 and len({r["original_path"] for r in frozen}) == 95
assert {r["original_path"] for r in frozen} == set(observed["source_before"])
frozen_by_path = {}
for row in frozen:
    raw = contents[row["archive_path"]]
    record = observed["source_before"][row["original_path"]]
    assert pin(raw) == row["pin"] == record["pin"]
    assert row["observed_physical"] == record["physical"]
    frozen_by_path[row["original_path"]] = raw

bound = json.loads(task("ADMISSION_INPUTS.json"))
assert len(bound["inputs"]) == 93
for row in bound["inputs"]:
    assert row["pin"] == pin(frozen_by_path[row["path"]])
bindings = json.loads((ROOT / "ROOT_SOURCE_BINDINGS.json").read_bytes())
index = {(r["source_ref"], r["path"]): r for r in bindings["source_bindings"]}
assert len(index) == 81
for row in bound["inputs"]:
    if row.get("source_ref"):
        binding = index[row["source_ref"], row["source_path"]]
        assert binding["sha"] == row["pin"]["git_blob"] and binding["size"] == row["pin"]["bytes"]
assert len(observed["products"]) == 9
for name, expected in observed["products"].items():
    location = "task/admission-attempt001/" + name
    assert pin(contents[location]) == expected
    assert stat.S_IMODE(info_by_name[location].external_attr >> 16) == 0o600

old_source = task("original/hepta/hia_current_budgeted_core_contract.py")
new_source = task("candidate-v2/hepta/hia_private_header_core_contract.py")
assert pin(old_source)["git_blob"] == "c0a2ecb0c6b7470450d4aa48a85234cec03bfbe5"
assert pin(new_source)["git_blob"] == "15f509f9292c5e6f29ccc23a50f698fa1116d2ad"
same_functions = ["_require", "_wire", "_pin", "_calls", "_resource_positions", "_core_function"]
for name in same_functions:
    assert function_text(old_source, name) == function_text(new_source, name)
assert function_text(old_source, "_partition").replace(b"len(functions) == 127", b"len(functions) == 128") == function_text(new_source, "_partition")

requests, projections, canonicals, metrics = {}, {}, {}, []
for variant in ("original", "candidate"):
    request = json.loads(task("admission-attempt001/" + variant + ".requests.json"))
    projection = json.loads(task("admission-attempt001/" + variant + ".projection.json"))
    canonical_path = next(p for p in frozen_by_path if p.endswith("/" + variant + ".canonical.core.json"))
    raw = frozen_by_path[canonical_path]
    canonical = json.loads(raw)
    assert pin(raw) == request["core"]
    functions = {f["name"]: f for f in canonical["functions"]}
    reconstructed = copy.deepcopy(canonical)
    projected = [f for m in projection["modules"] for f in m["projected_core"]["functions"]]
    assert len(projected) == len(functions) == (127 if variant == "original" else 128)
    projected_by_name = {f["name"]: f for f in projected}
    reconstructed["functions"] = [projected_by_name[f["name"]] for f in canonical["functions"]]
    assert wire(reconstructed) == raw and not projection["omitted_function_indices"]
    assert len(request["module_requests"]) == 2
    assert [r["public_roots"] for r in request["module_requests"]] == [["f0"], []]
    assignment = {f["name"]: i for i, m in enumerate(projection["modules"]) for f in m["projected_core"]["functions"]}
    edges = set()
    for row in request["module_requests"]:
        bp = row["json_input"]
        raw_bp = wire(bp)
        name = variant + "." + row["module"]
        assert raw_bp == task("admission-attempt001/" + name + ".bp.json") == task(name + ".request-data.json")
        assert pin(raw_bp) == row["json_input_pin"]
        defs = bp["core"]["functions"]
        local_names = {f["name"] for f in defs}
        calls = [(f["name"], op["attrs"]["function"]) for f in defs for b in f["blocks"] for op in b["ops"] if op["op"] == "call"]
        external = [(caller, target) for caller, target in calls if target not in local_names]
        assert {target for _, target in external} == {d["symbol"] for d in bp["imports"]}
        for declaration in bp["imports"]:
            target = functions[declaration["symbol"]]
            assert declaration["params"] == [p["type"] for p in target["params"]]
            assert declaration["returns"] == target["returns"] and declaration["effects"] == target["effects"]
            assert declaration["module"] == projection["modules"][assignment[target["name"]]]["name"]
        for caller, target in external:
            edges.add((assignment[caller], assignment[target]))
        metric = {"variant": variant, "module": row["module"], "definitions": len(defs), "imports": len(bp["imports"]),
                  "blocks": sum(len(f["blocks"]) for f in defs), "operations": sum(len(b["ops"]) for f in defs for b in f["blocks"]),
                  "source_external_call_sites": len(external)}
        assert metric["definitions"] + metric["imports"] <= 128 and metric["blocks"] <= 1536 and metric["operations"] <= 8192
        metrics.append(metric)
    assert edges == {(0, 1)}
    requests[variant], projections[variant], canonicals[variant] = request, projection, canonical

contract = copy.deepcopy(requests["candidate"]["call_contract"])
assert contract["frame_formula"] == "(maximum_dense_ssa_index + 2) * 16 + 640"
contract["frame_formula"] = "(local_slots + 2) * 16 + 640"
assert contract == requests["original"]["call_contract"]
inverse = copy.deepcopy(canonicals["candidate"])
helper = inverse["functions"].pop()
assert helper["name"] == "f127" and pin(wire(helper))["git_blob"] == "2dc8f8a348cfd5ec1569e8aa113124458ae68df2"
offsets, count = {}, 0
for function in inverse["functions"]:
    for block in function["blocks"]:
        constants = {op["out"][0]["name"]: op["attrs"]["value"] for op in block["ops"] if op["op"] == "const"}
        for op in block["ops"]:
            if op["op"] == "call" and op["attrs"]["function"] == "f127":
                at = constants[op["args"][1]]
                assert type(at) is int and 0 <= at <= 248
                offsets[at] = offsets.get(at, 0) + 1
                op["attrs"]["function"] = "f39"
                count += 1
assert count == 179 and wire(inverse) == wire(canonicals["original"])
assert offsets == {0:6,8:49,24:8,40:39,56:41,80:5,88:11,96:5,112:3,120:4,224:4,240:2,248:2}
for name in ("HEADER_INITIALIZATION_V1_TOOL.json", "CANDIDATE_BUILDER_V1_TOOL.json"):
    assert json.loads(task(name))["exit_code"] == 1
report = {"schema": "hepta.audit.root-core128-source-peer.v1", "status": "COMPLETE_ARCHIVE_SOURCE_RELATION_PASS",
          "evidence_commit": "23be93db40873195f903075afeebde31fe508c37", "archive": pin(archive_raw),
          "manifest": pin(manifest_raw), "members": 159, "expanded_bytes": 23601164,
          "whole_member_crc_pin_mode_checked": True, "original_result": pin(result_raw),
          "observed_controls": 8, "refusals": 6, "observed_elapsed_ns": observed["elapsed_ns"],
          "frozen_files": 95, "recorded_before_after_physical_and_full_bytes_equal": True,
          "source_ref_bindings": 81, "source_refs": sorted({r["source_ref"] for r in bindings["source_bindings"]}),
          "complete_source_diff_inverses": bindings["complete_source_inverse"],
          "unchanged_typed_check_functions": same_functions, "partition_only_inventory_count_changed": True,
          "products_full_bytes_checked": 9, "module_metrics": metrics, "canonical_inverse_calls": count,
          "full_canonical_inverse_equal": True, "ordinary_abi_and_budgets_equal": True,
          "failed_preparation_records_preserved": 2,
          "reader_project_imports": 0, "reader_native_calls": 0, "new_module_execution_qualified": False,
          "whole_backend_or_cold_qualified": False, "executed_python_code_attested": False,
          "elapsed_ns": time.monotonic_ns() - started}
(ROOT / "ROOT_CORE128_SOURCE_READBACK.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
print(json.dumps(report, ensure_ascii=False, sort_keys=True))
