"""Independent reference for an explicit resolution certificate kernel.

This development component checks a certificate against the complete supplied
initial CNF. It contains no search procedure and does not admit a solver verdict
as evidence. It is not yet an installed HIA role or a production proof adapter.

Literal words agree with HIAF3201: 2*v is positive, 2*v+1 is negative, v >= 1.
The initial formula digest covers its exact original ordering and duplicates.
Derived clauses may remove duplicates or reorder literals only when their full
literal set equals the explicit resolvent of the two earlier parent clauses.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import struct
from typing import Iterable


FORMULA_MAGIC = b"HIAF3201"
MAX_VARIABLES = 2_097_151
MAX_CLAUSES = 1_048_576
MAX_TOKENS = 16_777_216
MAX_PROOF_BYTES = 128 * 1024 * 1024
PROOF_MAGIC = b"HIARSL01"


class InvalidCertificate(ValueError):
    """The complete formula/certificate pair was not admitted."""


@dataclass(frozen=True)
class Resolution:
    left: int
    right: int
    pivot: int
    clause: tuple[int, ...]


@dataclass(frozen=True)
class Formula:
    variables: int
    clauses: tuple[tuple[int, ...], ...]
    raw: bytes
    digest: str


@dataclass(frozen=True)
class Acceptance:
    formula_sha256: str
    certificate_sha256: str
    variables: int
    initial_clauses: int
    checked_resolutions: int
    final_clause: int


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise InvalidCertificate(message)


def _integer(value: object, upper: int, message: str) -> int:
    _require(type(value) is int and 0 <= value <= upper, message)
    return value


def _literal(value: object, variables: int) -> int:
    token = _integer(value, (variables << 1) | 1, "literal outside the declared formula")
    _require(token >= 2, "zero/one is not a literal")
    return token


def parse_formula(raw: bytes) -> Formula:
    _require(type(raw) is bytes, "formula must be complete immutable bytes")
    _require(32 <= len(raw) <= 32 + 4 * MAX_TOKENS, "formula byte bound")
    _require(raw[:8] == FORMULA_MAGIC, "formula magic")
    variables, count, tokens = struct.unpack_from("<3Q", raw, 8)
    _require(variables <= MAX_VARIABLES and count <= MAX_CLAUSES and tokens <= MAX_TOKENS,
             "formula count bound")
    _require(len(raw) == 32 + 4 * tokens, "formula has a missing or trailing token")
    clauses: list[tuple[int, ...]] = []
    clause: list[int] = []
    for (token,) in struct.iter_unpack("<I", memoryview(raw)[32:]):
        if token == 0:
            _require(len(clauses) < count, "too many clause terminators")
            clauses.append(tuple(clause))
            clause.clear()
        else:
            clause.append(_literal(token, variables))
    _require(not clause and len(clauses) == count, "incomplete clause inventory")
    return Formula(variables, tuple(clauses), raw, sha256(raw).hexdigest())


def encode_formula(variables: int, clauses: Iterable[Iterable[int]]) -> bytes:
    variables = _integer(variables, MAX_VARIABLES, "variable count bound")
    rows: list[tuple[int, ...]] = []
    count = 0
    for clause in clauses:
        _require(len(rows) < MAX_CLAUSES, "clause count bound")
        row = tuple(_literal(token, variables) for token in clause)
        count += len(row) + 1
        _require(count <= MAX_TOKENS, "formula token bound")
        rows.append(row)
    result = bytearray(FORMULA_MAGIC + struct.pack("<3Q", variables, len(rows), count))
    for row in rows:
        for token in (*row, 0):
            result.extend(struct.pack("<I", token))
    return bytes(result)


def encode_certificate(formula: Formula, steps: Iterable[Resolution], final: int) -> bytes:
    _require(type(formula) is Formula, "admitted formula required")
    _require(parse_formula(formula.raw) == formula, "formula object differs from its complete bytes")
    rows = tuple(steps)
    _require(len(formula.clauses) + len(rows) <= MAX_CLAUSES, "proof clause count bound")
    final = _integer(final, MAX_CLAUSES - 1, "final clause index bound")
    result = bytearray(PROOF_MAGIC + bytes.fromhex(formula.digest)
                       + struct.pack("<3Q", len(rows), final, 0))
    for row in rows:
        _require(type(row) is Resolution and type(row.clause) is tuple, "explicit resolution row required")
        left = _integer(row.left, MAX_CLAUSES - 1, "left parent index bound")
        right = _integer(row.right, MAX_CLAUSES - 1, "right parent index bound")
        pivot = _integer(row.pivot, formula.variables, "pivot index bound")
        _require(pivot > 0, "pivot variable is zero")
        _require(len(row.clause) <= MAX_TOKENS, "derived clause token bound")
        result.extend(struct.pack("<4Q", left, right, pivot, len(row.clause)))
        for token in row.clause:
            result.extend(struct.pack("<I", _literal(token, formula.variables)))
        _require(len(result) <= MAX_PROOF_BYTES, "proof byte bound")
    return bytes(result)


def check(formula_bytes: bytes, certificate: bytes) -> Acceptance:
    """Accept only a complete, source-bound chain ending in an empty clause.

    Parent indices are zero based and strictly refer to clauses already admitted.
    The certificate carries the *exact initial formula digest*, not a solver's
    assertion about its formula. Every row is consumed even if an earlier empty
    clause exists. Malformed, incomplete and trailing data all raise.
    """
    formula = parse_formula(formula_bytes)
    _require(type(certificate) is bytes, "certificate must be complete immutable bytes")
    _require(64 <= len(certificate) <= MAX_PROOF_BYTES, "proof byte bound")
    _require(certificate[:8] == PROOF_MAGIC, "proof magic")
    _require(certificate[8:40] == bytes.fromhex(formula.digest), "initial formula identity differs")
    count, final, reserved = struct.unpack_from("<3Q", certificate, 40)
    _require(reserved == 0, "reserved proof header is nonzero")
    _require(count <= MAX_CLAUSES - len(formula.clauses), "proof clause count bound")
    _require(count <= (len(certificate) - 64) // 32, "missing resolution headers")
    clauses = list(formula.clauses)
    offset = 64
    for _ in range(count):
        _require(len(certificate) - offset >= 32, "truncated resolution header")
        left, right, pivot, amount = struct.unpack_from("<4Q", certificate, offset)
        offset += 32
        _require(left < len(clauses) and right < len(clauses), "parent is missing, current, or future")
        _require(0 < pivot <= formula.variables, "pivot outside the declared formula")
        _require(amount <= MAX_TOKENS and amount <= (len(certificate) - offset) // 4,
                 "truncated or oversized derived clause")
        end = offset + 4 * amount
        claim = tuple(_literal(token, formula.variables)
                      for (token,) in struct.iter_unpack("<I", memoryview(certificate)[offset:end]))
        offset = end
        positive, negative = pivot << 1, (pivot << 1) | 1
        first, second = clauses[left], clauses[right]
        _require(positive in first and negative in second, "parents lack the declared opposite pivot")
        expected = {token for token in first if token != positive}
        expected.update(token for token in second if token != negative)
        _require(set(claim) == expected, "complete resolvent differs")
        clauses.append(claim)
    _require(offset == len(certificate), "trailing certificate bytes")
    _require(final < len(clauses) and clauses[final] == (), "final clause is absent or not empty")
    return Acceptance(formula.digest, sha256(certificate).hexdigest(), formula.variables,
                      len(formula.clauses), count, final)
