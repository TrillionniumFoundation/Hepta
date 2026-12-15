"""Bind the actual selected export mapping to the checked mathematical SSA bridge.

This module prepares source data. It does not execute Core or native code, and
does not prove either Python projection or JSON parsing.
"""
from __future__ import annotations
import json
import re
from tools import hia_selected_named_binding as named

NAMESPACE = "HiaSelectedProductionBridge"
THEOREMS = (
    "actual_certificate_checked",
    "actual_source_decodes",
    "actual_export_matches_certificate",
    "actual_compiled_from_certificate",
    "actual_three_way_semantics",
)
MODEL_FILES = {
    "formal/selected/HiaSelectedSsaReflection.lean":
        (10082, "715dc98923b712cd4c7f4c9967532aa4212859186dd2982c168b3bf47606b6b9"),
    "formal/selected/HiaSsaCertificateSoundness.lean":
        (18366, "12a28d9e33997b38c0b5c61693645ca792c14791cb767e7b5a5eea008c32f988"),
    "formal/selected/HiaSelectedSsaBridgeSpec.lean":
        (5809, "9dcb749433424a1608f07a43816343a348b3de3b0b8a7d246dc0b82cbebbd3a9"),
    "formal/selected/HiaSelectedSsaBridgeProof.lean":
        (17323, "312cd92670ae2949996520213067f7f45b1160dd9424f8d6c50c93e45979e5db"),
}
MODEL_NAMESPACES = (
    "HiaSelectedSsaReflection", "HiaSsaCertificateSoundness",
    "HiaSelectedSsaBridgeSpec", "HiaSelectedSsaBridgeProof",
)
NEGATIVE_BINDINGS = frozenset({
    "HiaNamedSelectedBinding.bound_export_accepted",
    "HiaNamedSelectedBinding.bound_export_refines",
    NAMESPACE + ".actual_export_matches_certificate",
    NAMESPACE + ".actual_compiled_from_certificate",
    NAMESPACE + ".actual_three_way_semantics",
})
NEGATIVE_RFL_MARKERS = (
    "theorem bound_export_accepted :",
    "theorem actual_export_matches_certificate :",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def natural(value):
    require(type(value) is int and 0 <= value < 130,
            "selected certificate register/index is outside its finite domain")
    return str(value)


def registers(values):
    require(type(values) is list and len(values) <= 2,
            "selected certificate register vector differs")
    return "[" + ", ".join(natural(value) for value in values) + "]"


def emitted(token):
    require(type(token) is str, "selected certificate operation is not text")
    match = named.OPERATION.fullmatch(token)
    require(match is not None, "selected certificate operation is outside closed syntax")
    if match.group(1) is not None:
        require(int(match.group(1)) < 2**32, "selected certificate literal differs")
    else:
        natural(int(match.group(3)))
        natural(int(match.group(4)))
    return token


def mapping_data(document, mapping):
    """Preserve the actual map fields, including incorrect in-range positions.

    Names are supplied by the existing independent named-source projection.
    This renderer never substitutes recomputed expected positions for the map.
    Exact row-source identity is checked; Lean must check the allocation and
    relation to the actual production Program.
    """
    function = document["functions"][0]
    operations = function["blocks"][0]["ops"]
    named.fields(mapping, ("function", "input_registers", "instructions", "result_register"),
                 "model bridge mapping")
    require(mapping["function"] == function["name"], "model bridge function differs")
    rows = mapping["instructions"]
    require(type(rows) is list and 1 <= len(rows) == len(operations) <= 128,
            "model bridge instruction denominator differs")
    rendered = []
    for operation, row in zip(operations, rows, strict=True):
        named.fields(row, ("operation_index", "hia_operation", "operand_registers",
                           "result_register", "lean_operation"), "model bridge row")
        require(json.dumps(row["hia_operation"], sort_keys=True, allow_nan=False)
                == json.dumps(operation, sort_keys=True, allow_nan=False),
                "model bridge row no longer refers to the captured Core operation")
        rendered.append(
            "      ⟨" + natural(row["operation_index"]) + ", "
            + registers(row["operand_registers"]) + ", "
            + natural(row["result_register"]) + ", " + emitted(row["lean_operation"]) + "⟩")
    return (
        "def actualSsa : SsaProgram :=\n"
        "  toSsa HiaNamedSelectedBinding.actualNamedSource\n\n"
        "def actualCertificate : Certificate :=\n"
        "  { inputRegisters := " + registers(mapping["input_registers"]) + ",\n"
        "    rows := [\n" + ",\n".join(rendered) + "\n    ],\n"
        "    resultRegister := " + natural(mapping["result_register"]) + " }\n"
    )


PRODUCTION_THEOREMS = """
theorem actual_certificate_checked :
    checkCertificate actualSsa actualCertificate = true := by
  rfl

theorem actual_source_decodes :
    fromSsa actualSsa = some HiaNamedSelectedBinding.actualNamedSource := by
  exact HiaSelectedSsaBridgeProof.program_round_trip
    HiaNamedSelectedBinding.actualNamedSource

theorem actual_export_matches_certificate :
    registerProgram actualCertificate = HiaSelectedCore.selectedProgram := by
  rfl

theorem actual_compiled_from_certificate :
    compileNamed HiaNamedSelectedBinding.actualNamedSource =
      some HiaSelectedCore.selectedProgram := by
  obtain ⟨source, decoded, compiled⟩ :=
    HiaSelectedSsaBridgeProof.checked_certificate_compiles
      actualSsa actualCertificate actual_certificate_checked
  have same : source = HiaNamedSelectedBinding.actualNamedSource :=
    Option.some.inj (decoded.symm.trans actual_source_decodes)
  rw [same, actual_export_matches_certificate] at compiled
  exact compiled

theorem actual_three_way_semantics (x y : Word) :
    executeNamed HiaNamedSelectedBinding.actualNamedSource x y =
      executeSsa actualSsa [x, y] ∧
    executeSsa actualSsa [x, y] =
      execute HiaSelectedCore.selectedProgram [x, y] ∧
    ∃ value, executeSsa actualSsa [x, y] = some value := by
  obtain ⟨source, decoded, compiled, semantics⟩ :=
    HiaSelectedSsaBridgeProof.checked_certificate_three_way_agreement
      actualSsa actualCertificate actual_certificate_checked
  have same : source = HiaNamedSelectedBinding.actualNamedSource :=
    Option.some.inj (decoded.symm.trans actual_source_decodes)
  simpa [same, actual_export_matches_certificate] using semantics x y
"""


def theorem_names(legacy_names, models):
    require(len(models) == 4 and len(legacy_names) == 28,
            "model bridge source inventory differs")
    extra = []
    for namespace, model in zip(MODEL_NAMESPACES, models, strict=True):
        extra.extend(namespace + "." + name
                     for name in re.findall(r"^theorem (\w+)", model, re.M))
    require(len(extra) == 63, "model bridge fixed theorem inventory differs")
    result = tuple(legacy_names) + tuple(extra) + tuple(NAMESPACE + "." + name for name in THEOREMS)
    require(len(result) == len(set(result)) == 96
            and NEGATIVE_BINDINGS <= set(result), "model bridge complete theorem inventory differs")
    return result


def extend(legacy_input, raw, mapping, legacy_models, bridge_models, target_declaration):
    """Append checked model correspondence to one actual or explicitly derived target.

    The complete original named-binding input is retained as an exact prefix.
    The derived-negative caller changes only that target return; it uses the
    original actual mapping, so both original acceptance and new target equality
    must fail in the kernel. There is no target 'repair' or fallback.
    """
    document, projection = named.decode_projection(raw)
    expected_legacy = named.certificate(*legacy_models, projection, target_declaration)
    require(type(legacy_input) is str and legacy_input == expected_legacy,
            "model bridge requires the exact retained named-binding input")
    legacy_names = named.theorem_names(*legacy_models)
    names = theorem_names(legacy_names, bridge_models)
    data = mapping_data(document, mapping)
    body = (
        "\nnamespace " + NAMESPACE + "\n"
        "open HiaSelectedCore HiaNamedSelectedCore HiaSelectedSsaReflection "
        "HiaSelectedSsaBridgeSpec\n\n"
        + data + PRODUCTION_THEOREMS + "\nend " + NAMESPACE + "\n")
    extension_names = names[len(legacy_names):]
    prints = "".join("#print axioms " + name + "\n" for name in extension_names)
    combined = legacy_input + "\n" + "\n".join(bridge_models) + body + prints
    require(len(combined.encode("utf-8")) <= named.MAX_INPUT,
            "model bridge input exceeds the retained one-MiB bound")
    return combined, data
