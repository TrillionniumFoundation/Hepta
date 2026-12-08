"""Audit-only assembly and kernel replay of the seven retained Lean sources.

This does not replace their qualified positive/negative campaigns or prove any
production implementation correspondence. All original sources are copied;
only three module-import forms are omitted when assembling one kernel input.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve(strict=True)
lean = Path(sys.argv[2]).resolve(strict=True)
out = Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(root))
from tools.qualify_hia_selected_formal import _support_identity, _run_lean

names = ("HiaSelectedCore", "HiaRegisterSafety", "HiaCapabilityRenaming",
         "HiaCapabilityLifecycle", "HiaCapabilityBorrow",
         "HiaInitializationPrefix", "HiaNduBudgetErasure")
sha = lambda data: hashlib.sha256(data).hexdigest()
lock = json.loads((root / "formal/toolchain-lock.json").read_bytes())
assert sha(lean.read_bytes()) == lock["lean_binary_sha256"]
before_support = _support_identity(lean)
identities = {}
theorems = []
pieces = ["import Lean.Elab.Tactic.Omega\n"]
allowed_imports = {"import Lean.Elab.Tactic.Omega", "import HiaCapabilityRenaming",
                   "import HiaCapabilityLifecycle"}
for name in names:
    data = (root / "formal" / (name + ".lean")).read_bytes()
    (out / (name + ".lean")).write_bytes(data)
    identities[name] = sha(data)
    source = data.decode()
    namespaces = re.findall(r"^namespace (\w+)$", source, re.M)
    assert len(namespaces) == 1
    theorems.extend(namespaces[0] + "." + theorem
                    for theorem in re.findall(r"^theorem (\w+)\b", source, re.M))
    imports = re.findall(r"^import .*$", source, re.M)
    assert set(imports) <= allowed_imports
    pieces.append("\n-- Exact source body: " + name + "\n" +
                  "\n".join(line for line in source.splitlines()
                            if line not in allowed_imports) + "\n")
assert len(theorems) == len(set(theorems)) == 114
pieces.append("\n".join("#print axioms " + name for name in theorems) + "\n")
assembled = "".join(pieces)
proof = out / "AllRetainedModels.lean"
proof.write_text(assembled)
result = _run_lean(lean, proof)
(out / "kernel.json").write_text(json.dumps(result, indent=2) + "\n")
assert result["returncode"] == 0, result
assert "sorryAx" not in result["stdout"] + result["stderr"]
assert "error:" not in result["stdout"] + result["stderr"]
# Some exact source files already print their own axiom inventories. Preserve
# those observations and compare repeated names rather than counting prints.
observations = re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]", result["stdout"], re.M)
observations += [(name, "") for name in re.findall(
    r"^'([^']+)' does not depend on any axioms$", result["stdout"], re.M)]
per_theorem = {}
for name, row in observations:
    values = sorted(value.strip() for value in row.split(",") if value.strip())
    assert name not in per_theorem or per_theorem[name] == values
    per_theorem[name] = values
assert set(per_theorem) == set(theorems)
used = sorted({value for values in per_theorem.values() for value in values})
assert set(used) <= {"propext", "Classical.choice", "Quot.sound"}, used
assert before_support == _support_identity(lean)
assert sha(lean.read_bytes()) == lock["lean_binary_sha256"]
for name, digest in identities.items():
    assert sha((root / "formal" / (name + ".lean")).read_bytes()) == digest
report = {"status": "kernel_checked_mathematical_models_only",
          "theorem_count": len(theorems), "theorems": theorems,
          "axioms": used, "per_theorem_axioms": per_theorem,
          "source_sha256": identities,
          "assembled_sha256": sha(assembled.encode()),
          "omitted_imports": sorted(allowed_imports),
          "binary_sha256": lock["lean_binary_sha256"],
          "support_identities": before_support, "kernel_output_sha256": result["output_sha256"],
          "historical_capability_campaign_replayed": False,
          "production_checker_or_ISA_refinement_proved": False}
(out / "REPORT.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({key: report[key] for key in ("status", "theorem_count", "axioms")}))
