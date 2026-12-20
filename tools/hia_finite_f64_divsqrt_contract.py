"""Separate source identity for opt-in finite-F64 div/sqrt v11.

The v10 contract and the current default predecessor remain separate. This
snapshot is source custody only, never a native qualification or activation.
"""
from __future__ import annotations

from hashlib import sha256

from tools.hia_finite_f64_contract import ROOT, read_regular, snapshot as v10_snapshot

PROFILE = "hepta.hia.selfhost-keyword-finite-f64-div-sqrt-rne.v11"
FILES = (
    "docs/HIA_FINITE_F64_DIVSQRT_V11.md",
    "docs/hia-opcode-catalog.v11.json",
    "examples/hia_bootstrap/selfhost_keyword_f64_divsqrt_v11.hepta",
    "tools/hia_finite_f64_divsqrt_contract.py",
    "tools/hia_selfhost_f64_divsqrt.py",
    "tools/generate_hia_selfhost_f64_divsqrt.py",
    "tools/build_hia_selfhost_f64_divsqrt.py",
    "tools/qualify_hia_finite_f64_divsqrt.py",
    "tests/test_hia_finite_f64_divsqrt.py",
    "tests/test_hia_finite_f64_divsqrt_native.py",
)


def snapshot():
    baseline = v10_snapshot()
    extra = {path: sha256(read_regular(ROOT / path)).hexdigest() for path in FILES}
    if any(path in baseline and baseline[path] != digest for path, digest in extra.items()):
        raise ValueError("div/sqrt profile and predecessor source observations disagree")
    second = {path: sha256(read_regular(ROOT / path)).hexdigest() for path in FILES}
    if second != extra or v10_snapshot() != baseline:
        raise ValueError("div/sqrt source changed across observations")
    return {**baseline, **extra}
