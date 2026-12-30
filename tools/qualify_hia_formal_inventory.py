"""Replay every retained Lean model with the pinned kernel and explicit axioms.

This closes an evidence-inventory gap. It does not prove that the Python
checker, assembler, ELF decoder or processor implements these abstract models.
No historical receipt, theorem count, missing tool or skipped file can pass.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.qualify_hia_selected_formal import _run_lean, _support_identity
from tools.hia_core_source_identity import _source_state

SCHEMA = "hepta.hia.formal-inventory.v1"
# Local imports are expanded from these exact source bytes, in dependency order.
# In particular RegisterSafety is a continuation of SelectedCore, not a
# standalone file. No cached project .olean files enter the proof run.
MODELS = (
    ("HiaSelectedCore", ("Lean.Elab.Tactic.Omega",)),
    ("HiaRegisterSafety", ()),
    ("HiaCapabilityRenaming", ("Lean.Elab.Tactic.Omega",)),
    ("HiaCapabilityLifecycle", ("HiaCapabilityRenaming",)),
    ("HiaCapabilityBorrow", ("HiaCapabilityLifecycle",)),
    ("HiaCapabilityCalls", ("HiaCapabilityBorrow",)),
    ("HiaCapabilityCallCfg", ("HiaCapabilityCalls",)),
    ("HiaInitializationPrefix", ("Lean.Elab.Tactic.Omega",)),
    ("HiaNduBudgetErasure", ("Lean.Elab.Tactic.Omega",)),
    ("HiaScalarRecursivePrefix", ("Lean.Elab.Tactic.Omega",)),
)
# Lean elaboration is executable metaprogramming. A lexical reject list is
# useful diagnostics, not a sandbox for arbitrary Lean. Only this explicitly
# reviewed source profile is admitted to the replay process. Model changes
# require reviewing and updating this profile, followed by an actual replay.
MODEL_SOURCE_SHA256 = {
    "HiaCapabilityCallCfg": "d89861d9de982662eeda622bdbc8b52d32366b086c3585516364560e105a154e",
    "HiaCapabilityCalls": "868938c36dc829537cb69e1b6f40896cda74007e7591c9f9c0a43d3c56a2bdb1",
    "HiaCapabilityBorrow": "9435379c47d31f9d6c5349d2ded92bab5a5c145e0eca66a0479df55445924ae3",
    "HiaCapabilityLifecycle": "e530f7e7bfbfd759a7ac27c81290a5ad1d0b4b524417d185981d47b3fb610020",
    "HiaCapabilityRenaming": "8b427bae5f716c3a39945df652f63a75351aab12ee5f32a6b848fbec3997f4dc",
    "HiaInitializationPrefix": "167316fc09da9a871b2fbcb3667966fcc6f9288b7ac1ede2f0aac501c8636278",
    "HiaNduBudgetErasure": "6f3583caf3c3b952356485884d62d60fc99ca094c172feef153fcd60915d5107",
    "HiaRegisterSafety": "40f10041a8031f5f459d30229d42528b2f990d88c0035b5c6d31d76608f7b10a",
    "HiaSelectedCore": "6e3ead9a3b3dc54a9a0aaa1748b4efc3274bbe8a24387fdc5702cb2ef7059b4d",
    "HiaScalarRecursivePrefix": "c9cad1ca73f70021c950c5cc25e32cb042539fdb229e81ae49ffbc81758f1628",
}
ALLOWED_AXIOMS = frozenset({"propext", "Quot.sound", "Classical.choice"})
CLAIMS = {
    "all_retained_lean_models_replayed": True,
    "reviewed_model_source_profile_matched": True,
    "theorem_axiom_dependencies_checked": True,
    "changed_model_rejected_by_kernel": True,
    "python_checker_soundness_proved": False,
    "isa_elf_abi_implementation_refinement_proved": False,
    "whole_language_soundness_proved": False,
    "serialized_receipt_authorizes_execution": False,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def model_code(text):
    """Remove nested Lean comments without permitting executable string tricks.

    The retained models have no string literals or declaration metaprogramming.
    This deliberately small source profile rejects such extensions for review;
    it is not a general Lean parser or a replacement for the proof kernel.
    """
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
            require(text[position] != '"', "string literals require a reviewed proof-source profile")
            result.append(text[position])
            position += 1
    require(depth == 0, "unterminated Lean model comment")
    return "".join(result)


def assemble_models(root=ROOT):
    """Retain every theorem and reject changes to the reviewed import surface."""
    declared = {name + ".lean" for name, _ in MODELS}
    actual = {path.name for path in (root / "formal").glob("*.lean")}
    require(actual == declared, "retained Lean model inventory differs; review new or missing files")
    sources, theorems, parts = {}, [], ["import Lean.Elab.Tactic.Omega\n"]
    for name, imports in MODELS:
        path = root / "formal" / (name + ".lean")
        raw = path.read_bytes()
        require(digest(raw) == MODEL_SOURCE_SHA256[name], "Lean model source profile changed; explicit review required: " + name)
        text = raw.decode("utf-8")
        code = model_code(text)
        # InitializationPrefix already prints its own axioms. Check the targets
        # below, then emit one complete, qualified dependency inventory ourselves.
        clean = re.sub(r"(?m)^[ \t]*#print axioms [A-Za-z_][A-Za-z0-9_.']*\s*$", "", code)
        found_imports = tuple(re.findall(r"(?m)^[ \t]*import ([^\n]+)$", code))
        require(found_imports == imports and len(re.findall(r"\bimport\b", code)) == len(imports),
                "unreviewed imports in " + name)
        require(re.search(r"\b(axiom|constant|opaque|unsafe|initialize|builtin_initialize|"
                          r"run_elab|run_cmd|run_tac|run_meta|elab|elab_rules|macro|macro_rules|"
                          r"declare_syntax_cat|syntax|set_option|"
                          r"sorry|admit|native_decide|private|protected|partial|"
                          r"attribute|local|scoped|notation|infix|prefix|postfix)\b|#|@\[", clean) is None,
                "unreviewed executable declaration or proof placeholder in " + name)
        namespace = None
        local, printed = [], []
        for line in code.splitlines():
            line = line.strip()
            opened = re.fullmatch(r"namespace (\w+)", line)
            closed = re.fullmatch(r"end (\w+)", line)
            theorem = re.match(r"theorem ([A-Za-z_][A-Za-z0-9_']*)\b", line)
            printed_axiom = re.fullmatch(r"#print axioms ([A-Za-z_][A-Za-z0-9_.']*)", line)
            if opened:
                require(namespace is None, "nested theorem namespace requires review")
                namespace = opened.group(1)
            elif closed:
                require(namespace == closed.group(1), "unbalanced theorem namespace")
                namespace = None
            elif theorem:
                require(namespace is not None, "unqualified theorem requires review")
                local.append(namespace + "." + theorem.group(1))
            elif printed_axiom:
                target = printed_axiom.group(1)
                require("." in target or namespace is not None, "unqualified axiom print")
                printed.append(target if "." in target else namespace + "." + target)
        require(local and namespace is None, "empty or incomplete theorem inventory in " + name)
        require(len(re.findall(r"\btheorem\b", code)) == len(local),
                "unaccounted theorem declaration in " + name)
        require(set(printed) <= set(local), "axiom print target differs from this model")
        sources[str(path.relative_to(root))] = digest(raw)
        theorems.extend(local)
        parts.append(re.sub(r"(?m)^[ \t]*import [^\n]+\n", "", clean))
    require(len(theorems) == len(set(theorems)), "duplicate theorem identity")
    parts.extend("#print axioms " + name + "\n" for name in theorems)
    return "\n".join(parts), tuple(theorems), sources


def dependencies(log, expected, *, broken=False):
    rows = re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    rows += [(name, "") for name in re.findall(
        r"^'([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(rows) == len(expected) and {name for name, _ in rows} == set(expected),
            "kernel theorem dependency inventory differs")
    found = {name: [part.strip() for part in used.split(",") if part.strip()]
             for name, used in rows}
    permitted = ALLOWED_AXIOMS | ({"sorryAx"} if broken else set())
    require(all(set(used) <= permitted for used in found.values()), "unreviewed theorem axiom")
    if not broken:
        require("error:" not in log and "sorryAx" not in log, "positive kernel proof failed")
    return found


def prefix_mutation_documents(text):
    """Change the new model's behavior while retaining its named theorems."""
    controls = (
        ("recursive_prefix_first_trap_changed", "| some code => some code",
         "| some code => current", "HiaScalarRecursivePrefix.first_trap_cannot_be_replaced"),
        ("recursive_prefix_depth_stop_changed", "else .stop (.call calleeName arguments) .callDepth",
         "else .stop (.call calleeName arguments) .eventLimit",
         "HiaScalarRecursivePrefix.depth_stop_still_observes_call"),
    )
    result = []
    for name, site, replacement, theorem in controls:
        require(text.count(site) == 1, "recursive prefix mutation site differs: " + name)
        result.append((name, text.replace(site, replacement), theorem))
    return tuple(result)


def _write(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def checked_checkout_identity(state, expected_head):
    require(type(expected_head) is str and re.fullmatch(r"[0-9a-f]{40}", expected_head),
            "expected source head must be a full commit identity")
    require(state["head"] == expected_head, "source head differs from the expected event or frozen commit")
    require(not state["status"], "formal source checkout must be clean")
    return {"head": state["head"], "tree": state["tree"], "status": state["status"],
            "tracked_files": len(state["files"]),
            "file_inventory_sha256": digest(json.dumps(state["files"], sort_keys=True,
                separators=(",", ":")).encode())}


def checkout_identity(expected_head):
    # Raw tree/blob/mode reads cannot be suppressed by an index hint, and a
    # same-tree synthetic merge is not the exact source commit requested.
    return checked_checkout_identity(_source_state(), expected_head)


def qualify(lean, output_directory, *, expected_head):
    executable = Path(lean).resolve(strict=True)
    lock_path = ROOT / "formal/toolchain-lock.json"
    lock = json.loads(lock_path.read_bytes())
    executable_hash = digest(executable.read_bytes())
    require(executable_hash == lock["lean_binary_sha256"], "Lean binary differs from the pinned kernel")
    text, names, sources = assemble_models()
    for name in ("tools/qualify_hia_formal_inventory.py", "tools/qualify_hia_selected_formal.py",
                 "tools/hia_core_source_identity.py", "formal/toolchain-lock.json", "formal/proof-dependencies.txt"):
        sources[name] = digest((ROOT / name).read_bytes())
    support = _support_identity(executable)
    checkout = checkout_identity(expected_head)
    output = Path(output_directory).absolute()
    output.mkdir(parents=True, exist_ok=False)
    _write(output / "lean-support-files.json", support)
    (output / "positive.lean").write_text(text, encoding="utf-8")
    report = {"schema": SCHEMA, "ok": False, "status": "running", "claims": {},
              "source_identity": sources, "source_checkout": checkout, "expected_head": expected_head,
              "lean_binary_sha256": executable_hash,
              "lean_support_manifest_sha256": digest((output / "lean-support-files.json").read_bytes()),
              "generated_lean_sha256": digest(text.encode()), "models": [name for name, _ in MODELS],
              "theorem_count": len(names), "theorems": {}, "negative_mutations": []}
    try:
        positive = _run_lean(executable, output / "positive.lean")
        _write(output / "positive.json", positive)
        report["positive"] = positive
        require(positive["returncode"] == 0, "Lean rejected the retained formal inventory")
        report["theorems"] = dependencies(positive["stdout"] + positive["stderr"], names)
        # A real semantic mutation of the capability renaming model must reach
        # the kernel and invalidate its named preservation theorem.
        site = "kind := c.kind, external := c.external"
        require(text.count(site) == 1, "capability mutation site differs")
        mutant = text.replace(site, "kind := c.kind + 1, external := c.external")
        (output / "changed-kind.lean").write_text(mutant, encoding="utf-8")
        negative = _run_lean(executable, output / "changed-kind.lean")
        _write(output / "changed-kind.json", negative)
        log = negative["stdout"] + negative["stderr"]
        require(negative["returncode"] != 0 and "error:" in log, "changed model was not rejected")
        axioms = dependencies(log, names, broken=True)
        require("sorryAx" in axioms["HiaCapabilityRenaming.kind_preserved"],
                "negative control did not invalidate the intended theorem")
        report["negative_mutations"].append({"name": "capability_kind_changed",
            "generated_lean_sha256": digest(mutant.encode()), "theorems": axioms, **negative})
        for name, changed, theorem in prefix_mutation_documents(text):
            (output / (name + ".lean")).write_text(changed, encoding="utf-8")
            observation = _run_lean(executable, output / (name + ".lean"))
            _write(output / (name + ".json"), observation)
            log = observation["stdout"] + observation["stderr"]
            require(observation["returncode"] != 0 and "error:" in log,
                    "changed recursive prefix model was not rejected: " + name)
            axioms = dependencies(log, names, broken=True)
            require("sorryAx" in axioms[theorem],
                    "recursive prefix mutation missed its intended theorem: " + name)
            require(all(axioms[key] == report["theorems"][key] for key in names
                        if not key.startswith("HiaScalarRecursivePrefix.")),
                    "recursive prefix mutation changed a retained model dependency")
            report["negative_mutations"].append({"name": name,
                "generated_lean_sha256": digest(changed.encode()), "theorems": axioms, **observation})
        require(sources == {name: digest((ROOT / name).read_bytes()) for name in sources}
                and support == _support_identity(executable)
                and executable_hash == digest(executable.read_bytes())
                and checkout == checkout_identity(expected_head),
                "formal sources or checker changed during qualification")
        report.update(ok=True, status="kernel_checked_abstract_models", claims=dict(CLAIMS))
    except Exception as error:
        report.update(status="rejected", error={"type": type(error).__name__, "message": str(error)})
    _write(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--expected-head", required=True,
                        help="exact PR head or independently frozen commit; synthetic merges do not substitute")
    parser.add_argument("--output-directory", required=True)
    args = parser.parse_args()
    report = qualify(args.lean, args.output_directory, expected_head=args.expected_head)
    print(json.dumps({key: report[key] for key in ("schema", "ok", "status", "theorem_count")}))
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
