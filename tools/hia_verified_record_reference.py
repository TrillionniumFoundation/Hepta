"""Fixed independent source for every retained VerifiedProgram record gate.

The current product module is captured separately. A source optimization outside
the record class cannot silently replace the original behavioral oracle.
"""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path

REFERENCE = "tests/fixtures/hia_verified_record_original_02230712.py.txt"
REFERENCE_COMMIT = "0223071264f8138dcb09fbdb9dbc033010c07be5"
REFERENCE_BLOB = "c9f9d4c94a15a7bba69689ce89790440bbafe461"
REFERENCE_BYTES = 46928
REFERENCE_SHA256 = "9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d"


def resolve_reference(root, supplied=None):
    """Read the exact complete original before creating qualification outputs."""
    path = Path(root) / REFERENCE if supplied is None else Path(supplied)
    if path.is_symlink() or not path.is_file():
        raise ValueError("record reference must be one physical original source file")
    raw = path.read_bytes()
    if len(raw) != REFERENCE_BYTES or sha256(raw).hexdigest() != REFERENCE_SHA256:
        raise ValueError("the independent unchanged original record source differs")
    return path.resolve(strict=True)


def record_source(raw):
    """Return the complete decorated record declaration without normalization."""
    if type(raw) is not bytes:
        raise ValueError("record source requires immutable complete bytes")
    tree = ast.parse(raw)
    records = [node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == "VerifiedProgram"]
    if len(records) != 1:
        raise ValueError("expected exactly one complete VerifiedProgram declaration")
    record = records[0]
    first = min([record.lineno, *[node.lineno for node in record.decorator_list]]) - 1
    return b"".join(raw.splitlines(keepends=True)[first:record.end_lineno])


def require_current_record(current, original):
    """Bind the actual current class to the fixed independent original class."""
    if (len(original) != REFERENCE_BYTES
            or sha256(original).hexdigest() != REFERENCE_SHA256):
        raise ValueError("the independent unchanged original record source differs")
    if record_source(current) != record_source(original):
        raise ValueError("current record declaration differs from the fixed original")
