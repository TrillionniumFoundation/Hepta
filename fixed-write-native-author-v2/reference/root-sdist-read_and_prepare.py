"""Read original Source33 receipts and make the one missing sdist declaration.

This reader evaluates literal resource declarations only. It does not import or
execute product source, the original tests, or any archived executable.
"""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import time


ROOT = Path(__file__).resolve().parent
RAW = ROOT.parent / "f26-core-source33-original-v1/raw"
SELFHOST = ROOT.parent / "cold-fixed-writes-current-v1/before/tools/hia_selfhost_contract.py"
MISSING = "tools/hia_core_static_policy.py"
CONTRACT_NAMES = {
    "ARTIFACT_CAPTURE_SDIST_FILES", "CORE_EDIT_SDIST_FILES", "CORE_NORMALIZE_SDIST_FILES",
    "EXECUTION_LEDGER_SDIST_FILES", "MCP_WIRE_SDIST_FILES", "NATIVE_LINKER_SDIST_FILES",
    "SCALAR_REFERENCE_SDIST_FILES", "NATIVE_RELEASE_LIFECYCLE_FILES",
    "NATIVE_WORKER_MANIFEST_FILES", "NATIVE_CONTROLLER_INSTALL_FILES",
    "NATIVE_WORKER_INSTALL_ENTRY_FILES", "NATIVE_WORKER_INSTALL_OWNER_FILES",
    "NATIVE_JOB_LIFECYCLE_FILES", "SQLITE_SNAPSHOT_SDIST_FILES", "WORKER_REQUEST_SDIST_FILES",
}
AGENT_NAMES = {
    "DISCOVERY_FILES", "NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES", "COMPILER_BUILD_FILES",
    "PUBLICATION_BUILD_FILES", "BACKEND_BUILD_FILES", "EMITTER_BUILD_FILES",
    "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES", "EXECUTION_OBSERVATION_BUILD_FILES",
    "CONTINUATION_BUILD_FILES",
}


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def data(node, env):
    if isinstance(node, ast.Constant):
        assert isinstance(node.value, (str, int, bool)) or node.value is None
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, (ast.Tuple, ast.List)):
        values = []
        for element in node.elts:
            if isinstance(element, ast.Starred):
                values.extend(data(element.value, env))
            else:
                values.append(data(element, env))
        return tuple(values) if isinstance(node, ast.Tuple) else values
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return data(node.left, env) + data(node.right, env)
    raise ValueError("nonliteral resource expression: " + ast.dump(node))


def declarations(raw, names, initial=None):
    nodes = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            nodes.setdefault(node.targets[0].id, []).append(node.value)
    env = {} if initial is None else dict(initial)
    visiting = set()
    def get(name):
        if name in env:
            return env[name]
        assert name not in visiting and len(nodes[name]) == 1, name
        visiting.add(name)
        value = nodes[name][0]
        for dependency in sorted({n.id for n in ast.walk(value) if isinstance(n, ast.Name)}):
            get(dependency)
        env[name] = data(value, env)
        visiting.remove(name)
        return env[name]
    for name in sorted(names):
        get(name)
    return env


def main():
    started = time.monotonic_ns()
    before = ROOT / "before"
    inventory = json.loads((RAW / "physical-before.json").read_bytes())
    assert (RAW / "physical-before.json").read_bytes() == (RAW / "physical-after.json").read_bytes()
    assert (RAW / "reviewed-before.json").read_bytes() == (RAW / "reviewed-after.json").read_bytes()
    assert len(inventory) == 8602
    sources = {
        "MANIFEST.in": (before / "MANIFEST.in").read_bytes(),
        "tests/test_hia_agent_installed_resources.py": (before / "tests/test_hia_agent_installed_resources.py").read_bytes(),
        "hepta/hia_agent_contract.py": (before / "hepta/hia_agent_contract.py").read_bytes(),
        "tools/hia_selfhost_contract.py": SELFHOST.read_bytes(),
    }
    for name, raw in sources.items():
        assert all(pin(raw)[k] == inventory[name][k] for k in pin(raw)), name
    contract = declarations(sources["tools/hia_selfhost_contract.py"], CONTRACT_NAMES)
    agent = declarations(sources["hepta/hia_agent_contract.py"], AGENT_NAMES)
    resources = tuple("docs/" + n for n in agent["DISCOVERY_FILES"])
    for name in ("NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES", "COMPILER_BUILD_FILES", "PUBLICATION_BUILD_FILES",
                 "BACKEND_BUILD_FILES", "EMITTER_BUILD_FILES", "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES",
                 "EXECUTION_OBSERVATION_BUILD_FILES", "CONTINUATION_BUILD_FILES"):
        resources += agent[name]
    test_ast = ast.parse(sources["tests/test_hia_agent_installed_resources.py"])
    support_nodes = [n.value for n in test_ast.body if isinstance(n, ast.Assign)
                     and any(isinstance(t, ast.Name) and t.id == "SDIST_SUPPORT_FILES" for t in n.targets)]
    assert len(support_nodes) == 2
    assert ast.unparse(support_nodes[1]) == "tuple(dict.fromkeys(SDIST_SUPPORT_FILES))"
    support = tuple(dict.fromkeys(data(support_nodes[0], contract)))
    assert set(resources).isdisjoint(support)
    original = sources["MANIFEST.in"]
    declared = [line.removeprefix("include ") for line in original.decode().splitlines() if line.startswith("include ")]
    expected = set(resources) | set(support)
    assert expected - set(declared) == {MISSING}
    assert set(declared) - expected == set()
    assert len(declared) == len(set(declared))
    assert all(name in inventory for name in expected)
    anchor = b"include tools/generate_hia_core_edit_templates.py\n"
    inserted = b"include tools/hia_core_static_policy.py\n"
    assert original.count(anchor) == 1 and inserted not in original
    candidate = original.replace(anchor, anchor + inserted)
    assert candidate.replace(anchor + inserted, anchor) == original
    after_declared = [line.removeprefix("include ") for line in candidate.decode().splitlines() if line.startswith("include ")]
    assert set(after_declared) == expected
    assert len(after_declared) == len(resources) + len(support) == len(set(after_declared))
    original_suite = json.loads((RAW / "original-reference.suite.json").read_bytes())
    observation, = original_suite["observations"]
    assert observation["actual_test_ids"] == observation["planned_test_ids"]
    assert len(observation["actual_test_ids"]) == observation["tests_run"] == 977
    assert observation["failures"] == 1 and observation["errors"] == observation["skipped"] == 0
    assert observation["expected_failures"] == observation["unexpected_successes"] == 0
    original_command = json.loads((RAW / "original-reference.command.json").read_bytes())
    assert original_command["returncode"] == 1 and not original_command["timed_out"]
    assert original_command["owned_child_reaped"] and original_command["owned_group_absent"]
    current = json.loads((RAW / "physical-current-proof.suite.json").read_bytes())
    current_observation, = current["observations"]
    assert current["passed"] and current["original_exit_code"] == 0
    assert current_observation["tests_run"] == 24 and current_observation["complete_anomaly_free"]
    stderr = (RAW / "original-reference.stderr").read_text()
    assert stderr.count("\nFAIL:") == 1 and "\nERROR:" not in stderr
    assert "Items in the second set but not the first:\n'" + MISSING + "'" in stderr
    after = ROOT / "after"
    after.mkdir(exist_ok=False)
    (after / "MANIFEST.in").write_bytes(candidate)
    for label, a, b in (("forward", original, candidate), ("inverse", candidate, original)):
        (ROOT / (label + ".diff")).write_text("".join(difflib.unified_diff(a.decode().splitlines(True), b.decode().splitlines(True), fromfile="MANIFEST.in", tofile="MANIFEST.in")))
    report = {
        "schema": "hepta.f26.sdist-static-policy-declaration-read.v1",
        "original_source_commit": "3e09c2e943706e049a8bfdc65a85aaa705ce9e6b",
        "original_run_id": 47348539922, "original_job_id": 145094544439,
        "original_artifact_id": 15855885104,
        "original_tests": {"run": 977, "passed": 976, "failed": 1, "errors": 0, "skipped": 0,
                           "elapsed_seconds": original_command["elapsed_seconds"], "timed_out": False},
        "physical_current_proof_tests_passed": 24,
        "resource_count": len(resources), "support_count": len(support),
        "original_declaration_count": len(declared), "candidate_declaration_count": len(after_declared),
        "only_missing_original_path": MISSING, "missing_file_identity": inventory[MISSING],
        "input_sources": {n: pin(b) for n, b in sources.items()},
        "candidate_manifest": pin(candidate), "exact_forward_inverse_verified": True,
        "actual_original_method_rerun_on_candidate": False,
        "candidate_all_original_tests_passed": False, "whole_native_stack_qualified": False,
        "all_expected_paths_in_original_physical_inventory": True,
        "full_original_physical_before_after_equal": True,
        "full_original_reviewed_before_after_equal": True,
        "elapsed_ns": time.monotonic_ns() - started,
    }
    (ROOT / "readback.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
