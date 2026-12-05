"""Look up locations in the exact assembly bytes behind a v1 diagnostic.

Locations are advisory. The existing checker alone decides acceptance, and
ambiguous diagnostics have no primary location. Lines and UTF-8 byte columns
are one-based; absolute byte ranges are zero-based and half-open.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta import hia_agent_assembly as assembly
from hepta.hia_program_tools import read_bounded

_NAME = re.compile(assembly._NAME)
_DECLARATION = re.compile(rf"({assembly._NAME})\s*:\s*({assembly._NAME})")


@dataclass(frozen=True, slots=True)
class _Line:
    number: int
    offset: int
    text: str

    def span(self, start: int, end: int) -> dict:
        left = len(self.text[:start].encode("utf-8"))
        right = left + len(self.text[start:end].encode("utf-8"))
        return {"line": self.number, "column": left + 1,
                "start_byte": self.offset + left, "end_byte": self.offset + right}


@dataclass(frozen=True, slots=True)
class _Token:
    name: str
    span: dict
    typ: str | None


@dataclass(slots=True)
class _Block:
    name: str
    definitions: list[_Token] = field(default_factory=list)
    uses: list[_Token] = field(default_factory=list)
    return_values: list[_Token] = field(default_factory=list)
    return_span: dict | None = None


@dataclass(slots=True)
class _Function:
    name: str
    returns: list[_Token]
    blocks: list[_Block] = field(default_factory=list)


def _lines(source):
    offset = 0
    for number, raw in enumerate(source.split(b"\n"), 1):
        yield _Line(number, offset, raw.removesuffix(b"\r").decode("utf-8"))
        offset += len(raw) + 1


def _tokens(line, pattern_match, group, *, declarations=False):
    pattern = _DECLARATION if declarations else _NAME
    base = pattern_match.start(group)
    for token in pattern.finditer(pattern_match[group]):
        part = 1 if declarations else 0
        span = line.span(base + token.start(part), base + token.end(part))
        yield _Token(token[part], span, token[2] if declarations else None)


def _source_index(source):
    """Read token ranges only after the assembly parser accepted its grammar."""
    functions = []
    for line in _lines(source):
        text = line.text
        start = len(text) - len(text.lstrip(" \t"))
        end = len(text.rstrip(" \t"))

        def match(pattern):
            return pattern.fullmatch(text, start, end)

        if m := match(assembly._FUNCTION):
            function = _Function(m[1], list(_tokens(line, m, 3)))
            functions.append(function)
        elif m := match(assembly._BLOCK):
            block = _Block(m[1], list(_tokens(line, m, 2, declarations=True)))
            function.blocks.append(block)
        elif m := match(assembly._INSTRUCTION):
            block.definitions.extend(_tokens(line, m, 1, declarations=True))
            block.uses.extend(_tokens(line, m, 3))
        elif m := match(assembly._RETURN):
            block.return_values = list(_tokens(line, m, 1))
            block.uses.extend(block.return_values)
            block.return_span = line.span(start, end)
        elif m := match(assembly._JUMP):
            block.uses.extend(_tokens(line, m, 2))
        elif m := match(assembly._BRANCH):
            for group in (1, 3, 5):
                block.uses.extend(_tokens(line, m, group))
    return functions


def _duplicates(functions, name):
    groups = []
    for fn in functions:
        definitions = [(block, d.span) for block in fn.blocks for d in block.definitions
                       if d.name == name]
        if len(definitions) > 1:
            groups.append(definitions)
    if len(groups) == 1 and len(groups[0]) == 2:
        (first_block, prior), (second_block, repeated) = groups[0]
        if first_block is second_block:
            return repeated, [prior]
    return None, [span for group in groups for _, span in group]


def _undefined(functions, function_name, block_name, name):
    sites, declarations = [], []
    for fn in functions:
        if fn.name != function_name:
            continue
        for block in fn.blocks:
            definitions = [d.span for d in block.definitions if d.name == name]
            declarations.extend(definitions)
            if block.name == block_name:
                for use in block.uses:
                    if use.name == name and not any(
                            d["line"] < use.span["line"] for d in definitions):
                        sites.append(use.span)
    if len(sites) == 1:
        return sites[0], declarations
    return None, sites + declarations


def _return_mismatch(functions):
    candidates = []
    for fn in functions:
        for block in fn.blocks:
            if block.return_span is None:
                continue
            values = block.return_values
            if len(values) != len(fn.returns):
                candidates.append((block.return_span, [t.span for t in fn.returns]))
                continue
            definitions = {token.name: token for token in block.definitions}
            if any(token.name not in definitions for token in values):
                continue
            for value, expected in zip(values, fn.returns):
                declaration = definitions[value.name]
                if declaration.typ != expected.name:
                    candidates.append((value.span, [expected.span, declaration.span]))
    if len(candidates) == 1:
        return candidates[0]
    return None, [site for site, _ in candidates]


def _locations(source, diagnostic):
    if diagnostic["phase"] == "syntax" and diagnostic["line"] is not None:
        for line in _lines(source):
            if line.number == diagnostic["line"]:
                return line.span(0, len(line.text)), []
    if diagnostic["phase"] != "core_verification":
        return None, []
    code = diagnostic["code"]
    message = diagnostic["message"].removeprefix(code + ": ")
    if code == "E_HIA_SSA":
        name = assembly._NAME
        if m := re.fullmatch(rf"SSA value ({name}) is defined more than once", message):
            return _duplicates(_source_index(source), m[1])
        if m := re.fullmatch(rf"({name})/({name}): undefined/nonlocal value ({name})", message):
            return _undefined(_source_index(source), *m.groups())
    if code == "E_HIA_TYPE" and message == "return type/arity mismatch":
        return _return_mismatch(_source_index(source))
    return None, []


def locate_assembly(source: bytes, *, expected_sha256: str) -> dict:
    """Recheck exact source, then project its first diagnostic into byte ranges."""
    if type(source) is not bytes or len(source) > assembly.MAX_SOURCE_BYTES:
        raise ValueError("source must be bounded original assembly bytes")
    if type(expected_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("expected_sha256 must be a lowercase SHA-256 digest")
    actual = sha256(source).hexdigest()
    result = {"schema": "hepta.hia.assembly-source-locations.v1", "source_sha256": actual,
              "diagnostic": None, "status": "stale", "primary": None, "related": []}
    if expected_sha256 != actual:
        return result
    report = assembly.diagnose_assembly(source)
    if report["accepted"]:
        return dict(result, status="accepted")
    diagnostic = report["diagnostic"]
    primary, related = _locations(source, diagnostic)
    return dict(result, status="located" if primary is not None else "unknown",
                diagnostic=diagnostic, primary=primary, related=related)


def format_compact(result: dict) -> str:
    """Return the SHA-bound location supplement, including its final LF."""
    lines = [f"{result['status']} {result['source_sha256']}"]

    def append_span(role, span):
        lines.append(f"{role} L{span['line']}:{span['column']} "
                     f"[{span['start_byte']},{span['end_byte']})")

    if result["primary"] is not None:
        append_span("primary", result["primary"])
    for span in result["related"]:
        append_span("related", span)
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--format", choices=("json", "compact"), default="json",
                        help="compact returns just the status, source SHA-256 and byte spans")
    args = parser.parse_args(argv)
    try:
        source = read_bounded(args.source, limit=assembly.MAX_SOURCE_BYTES)
        report = locate_assembly(source, expected_sha256=args.expected_sha256)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    if args.format == "compact":
        sys.stdout.write(format_compact(report))
    else:
        print(json.dumps(report, sort_keys=True))
    return 2 if report["status"] == "stale" else 0


if __name__ == "__main__":
    raise SystemExit(main())
