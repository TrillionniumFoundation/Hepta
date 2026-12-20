"""Separate source identity for opt-in finite-F64 v10.

The existing v95/default contract keeps its meaning. Its current source
snapshot is a required predecessor; these additional leaves bind the new
explicit compiler and its finite qualification. This is identity, not a
successful execution receipt, authentication, or an atomic snapshot.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import stat

from tools.hia_selfhost_contract import ROOT, validated_snapshot

PROFILE = "hepta.hia.selfhost-keyword-finite-f64-rne.v10"
FILES = (
    "docs/HIA_FINITE_F64_V10.md",
    "docs/hia-opcode-catalog.v10.json",
    "examples/hia_bootstrap/selfhost_keyword_f64_v10.hepta",
    "examples/hia_f64/hcsn_readout_v1.hepta",
    "tools/hia_finite_f64_contract.py",
    "tools/hia_selfhost_f64.py",
    "tools/generate_hia_catalog.py",
    "tools/generate_hia_selfhost_f64.py",
    "tools/generate_hia_f64_readout.py",
    "tools/build_hia_selfhost_f64.py",
    "tools/qualify_hia_finite_f64.py",
    "tests/test_hia_finite_f64.py",
    "tests/test_hia_finite_f64_native.py",
    "tests/test_hia_program.py",
)


def read_regular(path):
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("finite profile requires regular source files")
    raw = path.read_bytes()
    after = path.lstat()
    identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    if identity(before) != identity(after) or len(raw) != before.st_size:
        raise ValueError("finite profile source changed during read")
    return raw


def snapshot():
    _, baseline = validated_snapshot(ROOT)
    extra = {path: sha256(read_regular(ROOT / path)).hexdigest() for path in FILES}
    if any(path in baseline and baseline[path] != digest for path, digest in extra.items()):
        raise ValueError("finite profile and predecessor source observations disagree")
    second = {path: sha256(read_regular(ROOT / path)).hexdigest() for path in FILES}
    if second != extra:
        raise ValueError("finite profile source changed across observations")
    return {**baseline, **extra}
