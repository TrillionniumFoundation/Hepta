"""Build the fixed F24 authoring data packet; never execute native or the driver main."""
import ast
import base64
import difflib
import gzip
import hashlib
import json
from pathlib import Path
import textwrap

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "review-final"
BASE = "9bc700ad066756e89f02071f6796804fd7fb21d9"
TREE = "3bec677c931562458f2351f4bb98c9ef02bd0c32"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
SLOT = "tools/hia_selfhost_contract.py"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def raw_json(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def write(name, raw):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw
    return pin(raw)


def source_function(source, name, nested=False):
    tree = ast.parse(source)
    nodes = ast.walk(tree) if nested else tree.body
    found = [n for n in nodes if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(found) == 1, (name, len(found))
    node = found[0]
    return textwrap.dedent("\n".join(source.splitlines()[node.lineno - 1:node.end_lineno]))


def tree_sha(files):
    root = {}
    for row in files:
        parent = root
        parts = row["path"].split("/")
        for part in parts[:-1]:
            parent = parent.setdefault(part, {})
        assert parts[-1] not in parent
        parent[parts[-1]] = (row["mode"], row["git_blob"])
    def encode(node):
        children = []
        for name, value in node.items():
            if isinstance(value, dict):
                children.append((name.encode() + b"/", b"40000 " + name.encode() + b"\0" + bytes.fromhex(encode(value))))
            else:
                mode, oid = value
                children.append((name.encode(), mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(oid)))
        raw = b"".join(value for _, value in sorted(children))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return encode(root)


def main():
    OUT.mkdir(mode=0o700, exist_ok=False)
    original = (ROOT / "reference_archive_author.py").read_bytes()
    assert pin(original)["git_blob"] == "4e81d8601efec121a6f4b861a58f5768cb357a69"
    manifest_raw = (ROOT / "source-candidate-manifest.json").read_bytes()
    assert pin(manifest_raw)["git_blob"] == "9ce452fccf44c0b43ac3ec7a0366139991dae46b"
    manifest = json.loads(manifest_raw)
    assert manifest["base_commit"] == BASE and manifest["base_tree"] == TREE
    rows = []
    for item in manifest["files"]:
        raw = (ROOT / "fixed-candidate" / item["path"]).read_bytes()
        assert pin(raw) == item["candidate"]
        rows.append({"path": item["path"], "mode": "100644", "before": item["before"],
                     "candidate": pin(raw), "content": raw.decode("utf-8")})
    slot_before = (ROOT / "reference-inputs/hia_selfhost_contract.before.py").read_bytes()
    slot_after = (ROOT / "fixed-candidate" / SLOT).read_bytes()
    assert pin(slot_before)["git_blob"] == "8f0af78108cd60446ddc792f0386b074fbae08ed"
    assert pin(slot_after)["git_blob"] == "595bdbb13d10bbdcc4dd0637571683575fde389e"
    added = b"    'tests/test_hia_slot_vm_oracle_independence.py',\n"
    if added not in slot_after:
        added = b'    "tests/test_hia_slot_vm_oracle_independence.py",\n'
    # Exact original one-line source inventory amendment, including actual indentation.
    inserted_lines = [line for line in slot_after.splitlines(keepends=True)
                      if b"tests/test_hia_slot_vm_oracle_independence.py" in line]
    assert len(inserted_lines) == 1
    added = inserted_lines[0]
    assert len(added) == 53 and slot_after.replace(added, b"", 1) == slot_before
    rows.append({"path": SLOT, "mode": "100644", "before": pin(slot_before),
                 "candidate": pin(slot_after), "content": slot_after.decode("utf-8")})
    rows.sort(key=lambda r: r["path"])
    assert len(rows) == 9 and len({r["path"] for r in rows}) == 9
    comparison = next(row for row in rows if row["path"] == CONTRACT).copy()
    comparison["write_to_source_permitted"] = False
    overlays = [row for row in rows if row["path"] != CONTRACT]
    complete = json.loads((ROOT / "reference-f23-full-tree.json").read_bytes())
    files = [{"path": r["path"], "mode": r["mode"], "git_blob": r["sha"], "bytes": r["size"]}
             for r in complete if r["type"] == "blob"]
    assert len(files) == 8599 and sum(r["bytes"] for r in files) == 563683947
    assert tree_sha(files) == TREE
    by_path = {r["path"]: r.copy() for r in files}
    for row in rows:
        if row["before"] is None:
            assert row["path"] not in by_path
        else:
            assert by_path[row["path"]]["git_blob"] == row["before"]["git_blob"]
            assert by_path[row["path"]]["bytes"] == row["before"]["bytes"]
        by_path[row["path"]] = {"path": row["path"], "mode": row["mode"],
                                "git_blob": row["candidate"]["git_blob"], "bytes": row["candidate"]["bytes"]}
    after = list(by_path.values())
    assert len(after) == 8600
    payload = {
        "schema": "hepta.f24-nominal-source-authoring.payload.v1",
        "base_commit": BASE, "base_tree": TREE,
        "before_files": 8599, "before_bytes": 563683947,
        "after_files": 8600, "after_bytes": sum(r["bytes"] for r in after),
        "projected_after_tree": tree_sha(after),
        "original_nominal_manifest": pin(manifest_raw),
        "overlays": overlays, "expected_contract_comparison_only": comparison,
        "contract_changed_leaves": manifest["contract_changed_leaves"],
        "native_source_count": 1897, "phase_count": 60, "qualification_nodes": 479882,
        "native_execution_performed": False,
    }
    payload_raw = raw_json(payload)
    compressed = gzip.compress(payload_raw, compresslevel=9, mtime=0)
    carrier = {"schema": "hepta.f24-source-authoring.data-carrier.v1", "compression": "gzip",
               "payload": pin(payload_raw), "compressed": pin(compressed),
               "base64": base64.b64encode(compressed).decode("ascii")}
    carrier_raw = raw_json(carrier)
    assert len(carrier_raw) < 1024 * 1024
    assert gzip.decompress(compressed) == payload_raw
    write("payload.json", payload_raw)
    write("payload-carrier.json", carrier_raw)
    template = (ROOT / "native_source_author.template.py").read_text()
    source = template
    for token, value in (("__PAYLOAD_PIN__", pin(payload_raw)), ("__COMPRESSED_PIN__", pin(compressed)),
                         ("__CARRIER_PIN__", pin(carrier_raw))):
        assert source.count(token) == 1
        source = source.replace(token, repr(value))
    ast.parse(source)
    author_raw = source.encode()
    write("native_source_author.py", author_raw)
    scope = {"__name__": "f24_data_controls"}
    exec(compile(source, "native_source_author.py", "exec"), scope)
    decoded_raw, decoded = scope["decode_payload"](carrier_raw)
    assert decoded_raw == payload_raw and decoded == payload
    unchanged = {}
    for name, nested in (("pin", False), ("save", False), ("physical", False),
                         ("git", True), ("inventory", True), ("module", True)):
        left = source_function(original.decode(), name, nested)
        right = source_function(source, name, nested)
        if name == "module":
            right = right.replace("NOMINAL_SOURCE_AUTHORING_STAGE", "ARCHIVE_FORWARD_AUTHORING_STAGE")
        assert left == right, name
        unchanged[name] = {"full_body_equal": True, "progress_label_only_inverse": name == "module",
                           "original_source": pin(left.encode())}
    forward = "".join(difflib.unified_diff(original.decode().splitlines(keepends=True), source.splitlines(keepends=True),
                                         fromfile="a/native_source_author.py", tofile="b/native_source_author.py"))
    inverse = "".join(difflib.unified_diff(source.splitlines(keepends=True), original.decode().splitlines(keepends=True),
                                         fromfile="a/native_source_author.py", tofile="b/native_source_author.py"))
    write("author-forward.diff", forward.encode())
    write("author-inverse.diff", inverse.encode())
    native_paths = json.loads((ROOT / "reference-inputs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())["paths"]
    assert len(native_paths) == 1897 and len(set(native_paths)) == 1897
    assert SLOT not in native_paths
    native_changed = sorted(set(r["path"] for r in rows) & set(native_paths))
    assert native_changed == sorted([CONTRACT] + list(manifest["contract_changed_leaves"]))
    audit = {
        "schema": "hepta.f24-source-authoring.source-only-construction-audit.v1",
        "native_executed": False, "driver_main_executed": False,
        "original_author": pin(original), "candidate_author": pin(author_raw),
        "original_function_bodies": unchanged, "slot_inserted_line_hex": added.hex(),
        "slot_full_inverse_equal": True,
        "payload": pin(payload_raw), "compressed": pin(compressed), "carrier": pin(carrier_raw),
        "carrier_below_1MiB": True, "whole_decoded_payload_equal": True,
        "full_before_tree": TREE, "projected_after_tree": tree_sha(after),
        "before_files": len(files), "after_files": len(after),
        "before_bytes": sum(r["bytes"] for r in files), "after_bytes": sum(r["bytes"] for r in after),
        "changed_paths": [{k: row[k] for k in ("path", "mode", "before", "candidate")} for row in rows],
        "native_changed_paths": native_changed, "native_source_count": 1897,
        "expected_contract_written_only_as_comparison_data": True,
        "original_modules": {
            "preseed": pin((ROOT / "reference-inputs/hia_native_cold_preseed.py").read_bytes()),
            "prepare": pin((ROOT / "reference-inputs/hia_native_cold_prepare.py").read_bytes()),
            "owner": pin((ROOT / "reference-inputs/hia_selfhost_process_owner.py").read_bytes()),
        },
    }
    write("source-audit.json", raw_json(audit))
    root = "/home/qian-qi/HeptaRuntimeTasks/hia-f24-nominal-publication-a0c846c577cc-v1"
    request = {
        "schema": "hepta.f24-nominal-source-authoring.review-request.v1",
        "execution_status": "NOT_RUN", "requires_root_source_review_before_launch": True,
        "repository": "TrillionniumFoundation/Hepta", "base_commit": BASE, "base_tree": TREE,
        "original_author": pin(original), "candidate_author": pin(author_raw),
        "payload_carrier": pin(carrier_raw), "payload_decoded": pin(payload_raw),
        "payload_compressed": pin(compressed),
        "parent_source_candidate": "b11a0daf38b997fba4dbfeac58eb1b614c2ecd6b",
        "slot_source_fix": {"before": pin(slot_before), "candidate": pin(slot_after),
                            "actual_source_controls_status": "PASS_20_SOURCE_ONLY_WITH_PRIVATE_TMPDIR",
                            "actual_job": "1a240862d5e-e37d-8e74",
                            "original_method_counterexample": "One original method reproduces FileNotFoundError, 3.534s",
                            "original_controls": "12 source plus 8 fixture boundary cases, all original 20 IDs",
                            "candidate_unittest_seconds_text": "5.148",
                            "candidate_wrapper_elapsed_ns": 5253508133,
                            "original_default_tmp_edquot_0tests_retained": True,
                            "whole_original_ci_977_claimed": False},
        "reference_worktree": "/home/qian-qi/HeptaRuntimeTasks/hia-f23-core-package-a0c846c577cc-v2/frozen-source",
        "new_owned_root": root, "new_worktree": root + "/source", "evidence": root + "/source-authoring-v1/evidence",
        "transport_files": {"native_source_author.py": pin(author_raw), "payload-carrier.json": pin(carrier_raw)},
        "command": ["/usr/bin/python3", "-I", "-B", root + "/request/native_source_author.py",
                    "--source", root + "/source", "--output", root + "/source-authoring-v1/evidence",
                    "--payload-carrier", root + "/request/payload-carrier.json"],
        "worktree_create_only": True, "reference_checkout_head_tree_status_before_after_equal": True,
        "host_authoring_tmpdir": root + "/source-authoring-v1/evidence/host-tmp",
        "host_tmpdir_reason": "Actual Source33 diagnostic default /tmp EDQUOT; use one owned host-authoring temporary directory, record the environment difference.",
        "tmpdir_scope": "Only development host author/source controls. Original preseed native invocation env and prepare native producer child_env remain exact original. This is not an original cold gate run.",
        "storage_observation": "Before and after statvfs/device/uid/mode plus actual input copies and complete worktree/source writes; free space is not asserted to guarantee user quota.",
        "before_files": 8599, "after_files": 8600,
        "before_bytes": 563683947, "after_bytes": payload["after_bytes"],
        "projected_after_tree_comparison_only": payload["projected_after_tree"],
        "expected_changed_paths": sorted(row["path"] for row in rows),
        "overlay_count": 8, "generated_path_count": 1,
        "native_source_count": 1897, "native_contract_source_identity_count": 1896,
        "expected_contract_comparison_only": {"path": CONTRACT, **comparison["candidate"]},
        "expected_contract_never_prewritten_to_source": True,
        "exact_native_modules": audit["original_modules"],
        "stages": [
            {"label": "nominal-source-controls", "module": "unittest", "args": ["tests.test_hia_core_publication_policy", "-v"], "qualification_seconds": 60, "cleanup_seconds": 3},
            {"label": "native-preseed", "module": "tools.hia_native_cold_preseed", "qualification_seconds": 180, "cleanup_seconds": 3},
            {"label": "native-source-prepare", "module": "tools.hia_native_cold_prepare", "qualification_seconds": 180, "cleanup_seconds": 3},
        ],
        "original_native_invocation_seconds": 30,
        "original_prepare_host_invocation_seconds": 120,
        "original_prepare_calls": 9,
        "original_authoring_overall_job_seconds": 1200,
        "initial_root_count": 7, "qualification_phase_count": 60, "qualification_nodes": 479882,
        "development_plan_artifacts": ["examples/hia_bootstrap/cold_build_plans/build-plan.json",
                                      "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"],
        "retention": ["all original owner receipts and requests", "complete stdout/stderr for all original completed calls",
                      "all preseed input/flat/image/output files", "actual native contract producer input and output",
                      "both current development plan JSONs, original bytes", "all source before/after identities and complete nine changed files",
                      "final evidence-index.json with every artifact full byte/SHA/Git identity"],
        "qualification_claims": {"whole_cold": False, "installed": False, "whole_native_delivery": False,
                                 "original_failed_gates_relabelled": False},
    }
    write("REQUEST.json", raw_json(request))
    print(json.dumps({"author": pin(author_raw), "carrier": pin(carrier_raw),
                      "request": pin(raw_json(request)), "changed_paths": len(rows),
                      "after_bytes": payload["after_bytes"], "projected_after_tree": payload["projected_after_tree"],
                      "native_executed": False}, sort_keys=True))


if __name__ == "__main__":
    main()
