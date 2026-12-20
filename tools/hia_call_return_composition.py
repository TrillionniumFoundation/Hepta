"""Instantiate generic return-loan construction with unchanged actual call traces."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from tools.hia_capability_call_trace import render as render_original
from tools.hia_capability_trace import require

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "formal/calls/HiaCallReturnSafety.lean"
MODEL_SHA256 = "02fd11e9c657667a661cd166a17ea5fd12bf0394de7f172be52c2d85fa8bcb3e"
PROFILE = "reference-core-v8-call-return-composition-v1"
GENERAL_THEOREMS = (
    "map_nodup_injective", "access_borrow_guard", "batch_trace", "batch_safe",
    "shared_returns_read", "returned_batch_ready", "returned_trace",
    "caller_after_safe", "expanded_after_safe",
)
ACTUAL_THEOREMS = (
    "actual_return_construction_trace", "actual_caller_return_safety",
    "actual_expanded_return_safety",
)


def model_bytes():
    raw = MODEL_PATH.read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "return composition model identity differs")
    require(raw.count(b"import HiaCapabilityCalls\n") == 1,
            "return composition model dependency boundary differs")
    return raw


def premise_provenance(trace):
    return [
        {
            "context": "C" + str(index),
            "returns": "E" + str(index),
            "parameter_ready": "C" + str(index) + "_valid.1",
            "return_relation": "E" + str(index) + "_valid",
            "frame_safe": "W" + str(context["expanded_start"]) + "_safe",
            "callee_compatible": (
                "L" + str(index) + "_" + str(len(context["actual_callee_states"]) - 1)
                + "_safe.2.2"
            ),
            "post_state_safety_used_as_premise": False,
        }
        for index, context in enumerate(trace["contexts"])
    ]


def render(trace):
    # The original renderer recaptures and compares the complete canonical
    # source/checker trace before producing its unchanged proof.
    original = render_original(trace)
    model = model_bytes()
    lines = [
        original,
        model.decode("utf-8").replace("import HiaCapabilityCalls\n", "", 1),
        "namespace HiaActualCallReturnComposition",
        "open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow HiaCapabilityCalls",
        "open HiaActualCallBorrowTrace",
    ]
    premises = premise_provenance(trace)
    for number, row in enumerate(premises):
        selected = "E" + str(number)
        prefix = "C" + str(number)
        args = (
            row["parameter_ready"] + " " + row["return_relation"] + " "
            + row["frame_safe"] + " " + row["callee_compatible"]
        )
        lines += [
            "theorem " + prefix + "_return_trace : HiaCapabilityBorrow.Trace "
            + selected + ".context.frame",
            "    (" + selected + ".returns.map ReturnWitness.callerResult ++ "
            + selected + ".context.frame) :=",
            "  HiaCallReturnSafety.returned_trace " + row["parameter_ready"] + " "
            + row["return_relation"] + " " + row["frame_safe"] + ".2.2 "
            + row["callee_compatible"],
            "theorem " + prefix + "_caller_safe : HiaCallReturnSafety.Safe "
            + selected + ".callerAfter :=",
            "  HiaCallReturnSafety.caller_after_safe " + args,
            "theorem " + prefix + "_expanded_safe : HiaCallReturnSafety.Safe "
            + selected + ".expandedAfter :=",
            "  HiaCallReturnSafety.expanded_after_safe " + args,
        ]
    claims = (
        (
            ACTUAL_THEOREMS[0],
            "HiaCapabilityBorrow.Trace returned.context.frame "
            "(returned.returns.map ReturnWitness.callerResult ++ returned.context.frame)",
            "_return_trace",
        ),
        (ACTUAL_THEOREMS[1], "HiaCallReturnSafety.Safe returned.callerAfter", "_caller_safe"),
        (ACTUAL_THEOREMS[2], "HiaCallReturnSafety.Safe returned.expandedAfter", "_expanded_safe"),
    )
    for theorem, predicate, suffix in claims:
        lines += [
            "theorem " + theorem + " :",
            "    ∀ returned ∈ HiaActualCallBorrowTrace.returns, " + predicate + " := by",
            "  intro returned member",
            "  simp only [HiaActualCallBorrowTrace.returns, List.mem_cons, "
            "List.mem_nil_iff, or_false] at member",
            "  rcases member with " + " | ".join("rfl" for _ in premises),
        ]
        lines += ["  · exact C" + str(index) + suffix for index in range(len(premises))]
    lines.append("end HiaActualCallReturnComposition")
    lines += ["#print axioms HiaCallReturnSafety." + name for name in GENERAL_THEOREMS]
    lines += ["#print axioms HiaActualCallReturnComposition." + name for name in ACTUAL_THEOREMS]
    combined = "\n".join(lines) + "\n"
    require(len(combined.encode("utf-8")) <= 2 << 20, "combined call proof exceeds two MiB")
    return {"original": original, "model": model, "combined": combined, "premises": premises}
