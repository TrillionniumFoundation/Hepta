"""Bind the selected export's actual SSA and mapping to the reviewed checker.

This is deterministic input preparation, not proof of Python. Kernel outcomes
remain separate from these bytes. The original register program and fixed
arithmetic specification are retained by the caller.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import re

PROOF_SOURCES = {
    "formal/HiaSelectedCore.lean":
        (1968, "6e3ead9a3b3dc54a9a0aaa1748b4efc3274bbe8a24387fdc5702cb2ef7059b4d"),
    "formal/HiaRegisterSafety.lean":
        (4951, "40f10041a8031f5f459d30229d42528b2f990d88c0035b5c6d31d76608f7b10a"),
    "docs/audit/components/selected_ssa_reflection_v1/HiaSelectedSsaReflection.lean":
        (10082, "715dc98923b712cd4c7f4c9967532aa4212859186dd2982c168b3bf47606b6b9"),
    "docs/audit/components/selected_ssa_certificate_soundness_v1/HiaSsaCertificateSoundness.lean":
        (18366, "12a28d9e33997b38c0b5c61693645ca792c14791cb767e7b5a5eea008c32f988"),
}
THEOREMS = (
    "actual_certificate_checked",
    "actual_export_matches_certificate",
    "actual_export_matches_ssa",
    "actual_ssa_meets_fixed_specification",
)
NAMESPACE = "HiaSelectedProgramCertificate"
_ALLOWED_AXIOMS = frozenset({"propext", "Quot.sound", "Classical.choice"})
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,127}\Z")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)


def _name(value):
    _require(type(value) is str and _NAME.fullmatch(value) is not None
             and not value.startswith("__hia_"), "certificate identifier differs")
    return json.dumps(value, ensure_ascii=True)


def _nat(value, maximum=130):
    _require(type(value) is int and 0 <= value <= maximum,
             "certificate natural number differs")
    return str(value)


def _nats(values):
    _require(type(values) is list and len(values) <= 2,
             "certificate operand list differs")
    return "[" + ", ".join(_nat(value) for value in values) + "]"


def _emitted(value):
    """Parse the old export's closed syntax; never insert arbitrary Lean."""
    _require(type(value) is str, "certificate emitted operation differs")
    literal = re.fullmatch(r"\.literal \(BitVec\.ofNat 32 ([0-9]+)\)", value)
    if literal is not None:
        canonical = ".literal (BitVec.ofNat 32 " + _nat(int(literal[1]), 2**32 - 1) + ")"
    else:
        binary = re.fullmatch(r"\.(add|sub) ([0-9]+) ([0-9]+)", value)
        _require(binary is not None, "certificate emitted operation differs")
        canonical = "." + binary[1] + " " + _nat(int(binary[2])) + " " + _nat(int(binary[3]))
    _require(canonical == value, "certificate emitted operation is not canonical")
    return value


def _render_data(core, mapping):
    """Read names from Core and slots from the mapping independently.

    Wrong in-range slots are deliberately preserved. The Lean checker, and
    equality with the old generated Program, must discharge their obligations.
    """
    fn = core["functions"][0]
    block = fn["blocks"][0]
    _require(type(mapping) is dict and set(mapping) ==
             {"function", "input_registers", "instructions", "result_register"},
             "certificate mapping fields differ")
    _require(mapping["function"] == fn["name"], "certificate function differs")
    rows = mapping["instructions"]
    _require(type(rows) is list and len(rows) == len(block["ops"])
             and 1 <= len(rows) <= 128, "certificate instruction count differs")
    source_rows, certificate_rows = [], []
    for operation, row in zip(block["ops"], rows):
        _require(type(row) is dict and set(row) ==
                 {"operation_index", "hia_operation", "operand_registers",
                  "result_register", "lean_operation"}, "certificate row fields differ")
        _require(_canonical(row["hia_operation"]) == _canonical(operation),
                 "certificate row does not bind the actual Core operation")
        opcode, arguments = operation["op"], operation["args"]
        if opcode == "const":
            source_operation = ".literal (BitVec.ofNat 32 " + _nat(operation["attrs"]["value"], 2**32 - 1) + ")"
        else:
            _require(opcode in {"int.add.wrap", "int.sub.wrap"} and len(arguments) == 2,
                     "certificate operation is outside the selected profile")
            source_operation = ("." + ("add" if opcode == "int.add.wrap" else "sub")
                                + " " + _name(arguments[0]) + " " + _name(arguments[1]))
        source_rows.append("    { output := " + _name(operation["out"][0]["name"])
                           + ", operation := " + source_operation + " }")
        certificate_rows.append(
            "    { operationIndex := " + _nat(row["operation_index"])
            + ", operandRegisters := " + _nats(row["operand_registers"])
            + ", resultRegister := " + _nat(row["result_register"])
            + ", emitted := " + _emitted(row["lean_operation"]) + " }")
    return (
        "def actualSsa : SsaProgram := {\n  parameters := ["
        + ", ".join(_name(param["name"]) for param in fn["params"])
        + "],\n  code := [\n" + ",\n".join(source_rows)
        + "\n  ],\n  result := " + _name(block["term"]["values"][0]) + "\n}\n\n"
        + "def actualCertificate : Certificate := {\n  inputRegisters := "
        + _nats(mapping["input_registers"]) + ",\n  rows := [\n"
        + ",\n".join(certificate_rows) + "\n  ],\n  resultRegister := "
        + _nat(mapping["result_register"]) + "\n}\n"
    )


_BRIDGE = """
theorem actual_certificate_checked :
    checkCertificate actualSsa actualCertificate = true := by
  decide

theorem actual_export_matches_certificate :
    HiaSelectedCore.selectedProgram = registerProgram actualCertificate := by
  rfl

theorem actual_export_matches_ssa (x y : Word) :
    execute HiaSelectedCore.selectedProgram [x, y] = executeSsa actualSsa [x, y] := by
  rw [actual_export_matches_certificate]
  exact ((HiaSsaCertificateSoundness.checked_certificate_soundness
    actualSsa actualCertificate actual_certificate_checked).2 x y).1

theorem actual_ssa_meets_fixed_specification (x y : Word) :
    executeSsa actualSsa [x, y] = some (specification x y) := by
  rw [← actual_export_matches_ssa x y]
  exact HiaSelectedCore.selected_program_correct x y
"""


def extend_export(root, core, generated, mapping):
    """Append proof obligations to an already verified original export."""
    sources, identities = [], {}
    for path, (size, expected_sha) in PROOF_SOURCES.items():
        with (root / path).open("rb") as stream:
            body = stream.read(size + 1)
        observed_sha = sha256(body).hexdigest()
        _require(len(body) == size and observed_sha == expected_sha,
                 "selected certificate proof source identity differs: " + path)
        sources.append(body.decode("utf-8"))
        identities[path] = {"bytes": size, "sha256": observed_sha}
    _require(type(generated) is str
             and generated.startswith(sources[0] + "\nnamespace HiaSelectedCore\n")
             and generated.endswith(
                 "#print axioms HiaSelectedCore.run_append\n"
                 "#print axioms HiaSelectedCore.selected_program_correct\n"),
             "selected certificate requires the unchanged original export")
    data = _render_data(core, mapping)
    extension = ("\nnamespace " + NAMESPACE
                 + "\nopen HiaSelectedCore HiaSelectedSsaReflection\n\n" + data + _BRIDGE
                 + "\nend " + NAMESPACE + "\n"
                 + "".join("#print axioms " + NAMESPACE + "." + name + "\n"
                           for name in THEOREMS))
    combined = generated + "\n" + "\n".join(sources[1:]) + extension
    _require(len(combined.encode("utf-8")) <= 1_048_576,
             "selected certificate Lean input exceeds the existing one-MiB bound")
    result = deepcopy(mapping)
    result["ssa_certificate"] = {
        "schema": "hepta.hia.selected-ssa-certificate.v1",
        "preparation_only": True,
        "data_sha256": sha256(data.encode("utf-8")).hexdigest(),
        "original_export_sha256": sha256(generated.encode("utf-8")).hexdigest(),
        "combined_lean_sha256": sha256(combined.encode("utf-8")).hexdigest(),
        "proof_sources": identities,
        "certificate_theorems": list(THEOREMS),
        "generic_theorem": "HiaSsaCertificateSoundness.checked_certificate_soundness",
        "python_exporter_refinement_proved": False,
        "llvm_or_native_refinement_proved": False,
    }
    return combined, result


def dependencies(log, *, positive=None):
    """Keep four new dependencies separate from the two original theorems.

    Actual-Core mutations still reach the old fixed-specification failure.
    Their first three certificate proofs must remain exactly positive; only
    the final bridge to that deliberately failing specification may inherit
    sorryAx. A global broken=True allowance would not establish this boundary.
    """
    _require(type(log) is str, "certificate dependency output differs")
    prefix = re.escape(NAMESPACE)
    found = re.findall(r"^'" + prefix + r"\.([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    found += [(name, "") for name in re.findall(
        r"^'" + prefix + r"\.([^']+)' does not depend on any axioms$", log, re.M)]
    _require(len(found) == len(THEOREMS) and {name for name, _ in found} == set(THEOREMS),
             "certificate dependency inventory differs")
    result = {name: [part.strip() for part in text.split(",") if part.strip()]
              for name, text in found}
    if positive is None:
        _require(all(set(used) <= _ALLOWED_AXIOMS for used in result.values())
                 and "error:" not in log and "sorryAx" not in log,
                 "positive certificate contains an error or unexpected axiom")
    else:
        _require(type(positive) is dict and set(positive) == set(THEOREMS)
                 and all(type(used) is list and all(type(item) is str for item in used)
                         and set(used) <= _ALLOWED_AXIOMS for used in positive.values()),
                 "positive certificate dependency reference differs")
        _require(all(result[name] == positive[name] for name in THEOREMS[:3]),
                 "negative Core changed a certificate proof dependency")
        _require(set(result[THEOREMS[3]]) <= _ALLOWED_AXIOMS | {"sorryAx"}
                 and "sorryAx" in result[THEOREMS[3]],
                 "negative Core did not retain only the expected specification failure")
    return result
