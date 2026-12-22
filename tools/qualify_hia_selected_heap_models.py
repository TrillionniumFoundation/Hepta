"""Cold replay of the selected physical heap, prefix and determinism models.

All reviewed dependencies are expanded into one source file. No project .olean
cache is imported. Every declared theorem is audited, with three real semantic
mutations and the original kernel limits. Finite observation gates are separate.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

SCHEMA = "hepta.hia.selected-heap-models.v1"
MAX_SOURCE_BYTES = 2 * 1024 * 1024
ALLOWED_AXIOMS = frozenset({"propext", "Quot.sound", "Classical.choice"})
# Name, repository path, exact imports, reviewed source SHA256.
MODELS = (
    ("HiaCapabilityRenaming", "formal/HiaCapabilityRenaming.lean", ("Lean.Elab.Tactic.Omega",),
     "8b427bae5f716c3a39945df652f63a75351aab12ee5f32a6b848fbec3997f4dc"),
    ("HiaCapabilityLifecycle", "formal/HiaCapabilityLifecycle.lean", ("HiaCapabilityRenaming",),
     "e530f7e7bfbfd759a7ac27c81290a5ad1d0b4b524417d185981d47b3fb610020"),
    ("HiaCapabilityBorrow", "formal/HiaCapabilityBorrow.lean", ("HiaCapabilityLifecycle",),
     "9435379c47d31f9d6c5349d2ded92bab5a5c145e0eca66a0479df55445924ae3"),
    ("HiaCapabilityCalls", "formal/HiaCapabilityCalls.lean", ("HiaCapabilityBorrow",),
     "868938c36dc829537cb69e1b6f40896cda74007e7591c9f9c0a43d3c56a2bdb1"),
    ("HiaCapabilityCallCfg", "formal/HiaCapabilityCallCfg.lean", ("HiaCapabilityCalls",),
     "d89861d9de982662eeda622bdbc8b52d32366b086c3585516364560e105a154e"),
    ("HiaObservedResourceHeap", "formal/selected/HiaObservedResourceHeap.lean",
     ("Lean.Elab.Tactic.Omega", "HiaCapabilityCallCfg"),
     "d9ac02ff3f36ae8f5c1d228f6819c16bbd48486ba63e1e2e9c0b70d95f2a3ce4"),
    ("HiaCountedLoopControl", "formal/selected/HiaCountedLoopControl.lean",
     ("Lean.Elab.Tactic.Omega", "HiaCapabilityCallCfg"),
     "0132ea66ec3fad30717f4f1d87b0c82dabf6ec4ccb105ca7b4ce6d1d7d9ffeeb"),
    ("HiaCountedControlBindings", "formal/selected/HiaCountedControlBindings.lean",
     ("Lean.Elab.Tactic.Omega", "HiaCountedLoopControl"),
     "a48da5a34b71bbb1657adc79a28463a2a442c093daf93444a89206b9b37242a7"),
    ("HiaObservedMemoryEvents", "formal/selected/HiaObservedMemoryEvents.lean",
     ("HiaObservedResourceHeap", "HiaCountedControlBindings"),
     "9b5a17452881d37cce2c498c72389ec98ca696472df92dd4649c3f0644f61aaa"),
    ("HiaObservedMemoryWalk", "formal/selected/HiaObservedMemoryWalk.lean", ("HiaObservedMemoryEvents",),
     "711715fcc0bfb322f04855d3b82ef8c87684db113285f03faa786ba4d3c1c065"),
    ("HiaObservedHeapDeterminism", "formal/selected/HiaObservedHeapDeterminism.lean", ("HiaObservedMemoryWalk",),
     "f086f438eb8909bc529da3d8b6ba91be51e8e9c6dcae1c001f13f50e073d1838"),
    ("HiaObservedMemoryEndpoints", "formal/selected/HiaObservedMemoryEndpoints.lean", ("HiaObservedHeapDeterminism",),
     "97ad9cfa7a5547528b608b015196061ee7def7d684bb4b58691ea93efd489f22"),
)
DRIVERS = (
    "tools/qualify_hia_selected_heap_models.py", "tools/qualify_hia_formal_inventory.py",
    "tools/qualify_hia_selected_formal.py", "tools/hia_core_source_identity.py",
    "formal/toolchain-lock.json", "formal/proof-dependencies.txt", ".github/workflows/hia-formal.yml",
)
CLAIMS = {
    "all_selected_heap_dependency_models_cold_replayed": True,
    "every_declared_theorem_axiom_inventory_checked": True,
    "physical_prefix_and_determinism_models_checked": True,
    "all_anchored_endpoint_uniqueness_theorems_checked": True,
    "guard_and_prefix_semantic_mutations_rejected": True,
    "original_finite_observation_gate_qualified": False,
    "all_repository_formal_models_qualified": False,
    "python_checker_general_refinement_proved": False,
    "machine_or_hardware_refinement_proved": False,
    "report_authorizes_execution": False,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def reviewed_code(text):
    """Mask nested comments for the inventory of the exact pinned source files."""
    result, depth, position = [], 0, 0
    while position < len(text):
        pair = text[position:position + 2]
        if pair == "/-":
            depth += 1
            result.append("  ")
            position += 2
        elif depth and pair == "-/":
            depth -= 1
            result.append("  ")
            position += 2
        elif depth:
            result.append("\n" if text[position] == "\n" else " ")
            position += 1
        elif pair == "--":
            end = text.find("\n", position)
            end = len(text) if end < 0 else end
            result.append(" " * (end - position))
            position = end
        else:
            require(text[position] != '"', "unreviewed model string literal")
            result.append(text[position])
            position += 1
    require(depth == 0, "unterminated reviewed model comment")
    return "".join(result)


def assemble_models(root=ROOT):
    sources, names = {}, []
    parts = ["import Lean.Elab.Tactic.Omega\n"]
    available = {"Lean.Elab.Tactic.Omega"}
    for name, relative, imports, expected in MODELS:
        raw = (root / relative).read_bytes()
        require(digest(raw) == expected, "selected heap model source changed: " + relative)
        code = reviewed_code(raw.decode("utf-8"))
        found = tuple(re.findall(r"(?m)^[ \t]*import ([^\n]+)$", code))
        require(found == imports and set(imports) <= available, "model import closure changed: " + name)
        require(len(re.findall(r"\bimport\b", code)) == len(imports), "unaccounted import")
        require(re.search(r"\b(axiom|constant|opaque|unsafe|initialize|builtin_initialize|"
                          r"run_elab|run_cmd|run_tac|run_meta|elab|elab_rules|macro|macro_rules|"
                          r"declare_syntax_cat|syntax|set_option|sorry|admit|native_decide|"
                          r"private|protected|partial|attribute|local|scoped|notation|"
                          r"infix|prefix|postfix)\b|#|@\[", code) is None,
                "unreviewed executable model declaration: " + name)
        namespace, local = None, []
        for line in code.splitlines():
            line = line.strip()
            opened = re.fullmatch(r"namespace (\w+)", line)
            closed = re.fullmatch(r"end (\w+)", line)
            theorem = re.match(r"theorem ([A-Za-z_][A-Za-z0-9_']*)\b", line)
            if opened:
                require(namespace is None, "nested model namespace needs review")
                namespace = opened.group(1)
            elif closed:
                require(namespace == closed.group(1), "unbalanced model namespace")
                namespace = None
            elif theorem:
                require(namespace is not None, "unqualified model theorem")
                local.append(namespace + "." + theorem.group(1))
        require(local and namespace is None, "empty or incomplete theorem inventory: " + name)
        require(len(re.findall(r"\btheorem\b", code)) == len(local), "unaccounted theorem declaration")
        names.extend(local)
        sources[relative] = expected
        parts.append(re.sub(r"(?m)^[ \t]*import [^\n]+\n", "", code))
        available.add(name)
    require(len(names) == len(set(names)), "duplicate model theorem identity")
    parts.extend("#print axioms " + name + "\n" for name in names)
    text = "\n".join(parts)
    require(len(text.encode("utf-8")) <= MAX_SOURCE_BYTES, "selected heap source budget exceeded")
    return text, tuple(names), sources


def dependencies(log, expected, *, broken=False):
    rows = re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    rows += [(name, "") for name in re.findall(r"^'([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(rows) == len(expected) and {name for name, _ in rows} == set(expected),
            "selected heap theorem dependency inventory differs")
    found = {name: [part.strip() for part in used.split(",") if part.strip()] for name, used in rows}
    allowed = ALLOWED_AXIOMS | ({"sorryAx"} if broken else set())
    require(all(set(used) <= allowed for used in found.values()), "unreviewed theorem axiom")
    if not broken:
        require("error:" not in log and "sorryAx" not in log, "positive heap proof failed")
    return found


def mutations(text):
    guard = "caps.all (fun child => decide (child.parent ≠ some c.name))"
    prefix = "before_prefix : HiaObservedResourceHeap.Walk initial (actions.take occurrence.effect)"
    shifted = "before_prefix : HiaObservedResourceHeap.Walk initial (actions.take (occurrence.effect + 1))"
    unique_before = "Walk initial (actions.take occurrence.effect) observed → observed = occurrence.before.physical"
    unique_after = "Walk initial (actions.take (occurrence.effect + 1)) observed → observed = occurrence.before.physical"
    require(text.count(guard) == 1 and text.count(prefix) == 1 and text.count(unique_before) == 1,
            "heap model mutation site changed")
    return (
        ("suspended_parent_guard_removed", text.replace(guard, "true"),
         "HiaObservedResourceHeap.access_of_check"),
        ("before_prefix_shifted_one_step", text.replace(prefix, shifted),
         "HiaObservedMemoryWalk.anchored_of_coupled"),
        ("unique_before_endpoint_shifted_one_step", text.replace(unique_before, unique_after),
         "HiaObservedMemoryEndpoints.endpoint_uniqueness_of_anchored"),
    )


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run_kernel(executable, path, runner):
    """Retain bounded partial output if the original kernel runner times out."""
    try:
        result = runner(executable, path)
        require(len(result["stdout"].encode()) + len(result["stderr"].encode()) <= 1048576,
                "selected heap kernel byte output budget exceeded")
        return result
    except subprocess.TimeoutExpired as error:
        remaining, streams = 1048576, {}
        for name in ("stdout", "stderr"):
            original = getattr(error, name) or b""
            original = original.encode() if isinstance(original, str) else original
            retained = original[:remaining]
            remaining -= len(retained)
            target = path.with_suffix(".timeout." + name)
            target.write_bytes(retained)
            streams[name] = {"file": target.name, "seen_bytes": len(original),
                             "retained_bytes": len(retained), "sha256": digest(retained),
                             "truncated": len(retained) != len(original)}
        write_json(path.with_suffix(".timeout.json"), {"status": "rejected", "timed_out": True,
            "timeout_seconds": 60, "returncode": None, "source_file": path.name,
            "output_budget_bytes": 1048576, "streams": streams})
        raise


def qualify(lean, output_directory, *, expected_head):
    output = Path(output_directory).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "ok": False, "status": "rejected", "claims": {},
              "expected_head": expected_head, "phase": "preflight",
              "models": [name for name, _, _, _ in MODELS], "theorem_count": 0,
              "kernel_timeout_seconds": 60, "kernel_output_bytes": 1048576,
              "project_olean_imports": [], "theorems": {}, "negative_mutations": []}
    write_json(output / "report.json", report)
    try:
        executable = Path(lean).resolve(strict=True)
        executable_hash = digest(executable.read_bytes())
        lock = json.loads((ROOT / "formal/toolchain-lock.json").read_bytes())
        require(executable_hash == lock["lean_binary_sha256"], "Lean differs from pinned kernel")
        text, names, sources = assemble_models()
        sources.update({name: digest((ROOT / name).read_bytes()) for name in DRIVERS})
        # Original helpers retain exact Git blobs/modes, pinned support and
        # 60-second kernel runs. They discard LEAN_PATH/LEAN_SRC_PATH.
        from tools.qualify_hia_selected_formal import _run_lean, _support_identity
        from tools.qualify_hia_formal_inventory import checked_checkout_identity
        from tools.hia_core_source_identity import _source_state
        support = _support_identity(executable)
        checkout = checked_checkout_identity(_source_state(), expected_head)
        write_json(output / "lean-support-files.json", support)
        (output / "positive.lean").write_text(text, encoding="utf-8")
        report.update(source_checkout=checkout, source_identity=sources,
            lean_binary_sha256=executable_hash, theorem_count=len(names),
            lean_support_manifest_sha256=digest((output / "lean-support-files.json").read_bytes()),
            generated_lean_sha256=digest(text.encode()), generated_lean_bytes=len(text.encode()),
            phase="positive")
        write_json(output / "report.json", report)
        positive = run_kernel(executable, output / "positive.lean", _run_lean)
        write_json(output / "positive.json", positive)
        report["positive"] = positive
        require(positive["returncode"] == 0, "Lean rejected selected heap models")
        report["theorems"] = dependencies(positive["stdout"] + positive["stderr"], names)
        for name, mutant, intended in mutations(text):
            report["phase"] = name
            write_json(output / "report.json", report)
            (output / (name + ".lean")).write_text(mutant, encoding="utf-8")
            negative = run_kernel(executable, output / (name + ".lean"), _run_lean)
            write_json(output / (name + ".json"), negative)
            log = negative["stdout"] + negative["stderr"]
            require(negative["returncode"] == 1 and "error:" in log,
                    "semantic mutation was not rejected by kernel: " + name)
            axioms = dependencies(log, names, broken=True)
            require("sorryAx" in axioms[intended], "mutation missed its intended theorem")
            report["negative_mutations"].append({"name": name, "intended_theorem": intended,
                "generated_lean_sha256": digest(mutant.encode()), "theorems": axioms, **negative})
        require(sources == {name: digest((ROOT / name).read_bytes()) for name in sources}
                and support == _support_identity(executable)
                and executable_hash == digest(executable.read_bytes())
                and checkout == checked_checkout_identity(_source_state(), expected_head),
                "heap-model source, checkout or checker changed during replay")
        report.update(ok=True, status="kernel_checked_selected_heap_models", phase="complete", claims=dict(CLAIMS))
    except Exception as error:
        report.update(status="rejected", error={"type": type(error).__name__, "message": str(error)})
    write_json(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output-directory", required=True)
    args = parser.parse_args()
    report = qualify(args.lean, args.output_directory, expected_head=args.expected_head)
    print(json.dumps({name: report[name] for name in ("schema", "ok", "status", "theorem_count")}))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
