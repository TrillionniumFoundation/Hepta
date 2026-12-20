"""Compact, deterministic spelling of checked primitive HIA Core.

This frontend supplies syntax only. Types, effects, ownership, calls, CFG edges,
integer modes and attributes stay explicit, and the existing whole-program
verifier remains the sole semantic authority. No expression synthesis, repair,
automatic cast, inferred cleanup, optimizer, or second evaluator lives here.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
import re

from .hia_json_preflight import preflight_hia_json
from .hia_program import HIAProgramRejected, VerifiedProgram, verify_program
from .hia_program_tools import HIAEditRejected, decode_json
from .hia_schema import SCHEMA_V6, SCHEMA_V7, SCHEMA_V8, SCHEMA_V9, supports_feature

ASSEMBLY_SCHEMA = "hepta.hia.agent-assembly.v1"
DIAGNOSTIC_SCHEMA_V1 = "hepta.hia.assembly-diagnostic.v1"
DIAGNOSTIC_SCHEMA_V2 = "hepta.hia.assembly-diagnostic.v2"
EDIT_SCHEMA = "hepta.hia.assembly-edit.v1"
EDIT_REQUEST_SCHEMA = "hepta.hia.assembly-edit-request.v1"
EDIT_REQUEST_FIELDS = ("schema", "expected_source_sha256", "start_byte", "end_byte", "replacement")
WIRE_HEADER = "hia-asm.v1"
CORE_SCHEMAS = frozenset({SCHEMA_V6, SCHEMA_V7, SCHEMA_V8, SCHEMA_V9})
MAX_SOURCE_BYTES = 1024 * 1024
MAX_LINES = 16384
MAX_LINE_BYTES = 16384
MAX_FUNCTIONS = 256
MAX_BLOCKS = 4096
MAX_OPERATIONS = 16384
MAX_LIST_ITEMS = 256
MAX_ATTRIBUTE_NODES = 2048
MAX_ATTRIBUTE_DEPTH = 16

_NAME = r"[A-Za-z_][A-Za-z_0-9]{0,127}"
_OPCODE = r"[A-Za-z_][A-Za-z_0-9.]{0,127}"
_HEADER = re.compile(rf"{re.escape(WIRE_HEADER)}\s+(\S+)\s+({_NAME})")
_FUNCTION = re.compile(
    rf"fn\s+({_NAME})\(([^()]*)\)\s*->\s*\(([^()]*)\)"
    rf"\s+effects\(([^()]*)\)\s+entry\(({_NAME})\)"
    rf"(?:\s+return_loans\(([^()]*)\))?")
_BLOCK = re.compile(rf"block\s+({_NAME})\(([^()]*)\)")
_INSTRUCTION = re.compile(rf"([^=]+)\s*=\s*({_OPCODE})\(([^()]*)\)(?:\s+(.*))?")
_RETURN = re.compile(r"ret\(([^()]*)\)")
_JUMP = re.compile(rf"jump\s+({_NAME})\(([^()]*)\)")
_BRANCH = re.compile(rf"branch\s+({_NAME})\s+({_NAME})\(([^()]*)\)\s+({_NAME})\(([^()]*)\)")
_TRAP = re.compile(rf"trap\s+({_NAME})")
_SOURCE_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufeff]")


class HIAAssemblyRejected(HIAProgramRejected):
    """A bounded syntax/representation refusal or the original Core refusal."""

    def __init__(self, message, code="E_HIA_ASSEMBLY", *, line=None, phase="syntax"):
        self.line = line
        self.phase = phase
        super().__init__((f"line {line}: " if line is not None else "") + message, code)


def _reject(message, *, line=None, limit=False):
    raise HIAAssemblyRejected(message, "E_HIA_ASSEMBLY_LIMIT" if limit else "E_HIA_ASSEMBLY",
                              line=line)


def _source(value):
    if type(value) not in (str, bytes):
        _reject("source must be UTF-8 text or bytes")
    if len(value) > MAX_SOURCE_BYTES:
        _reject("source exceeds byte budget", limit=True)
    try:
        raw = value.encode("utf-8") if type(value) is str else value
        if len(raw) > MAX_SOURCE_BYTES:
            _reject("source exceeds byte budget", limit=True)
        text = raw.decode("utf-8")
    except UnicodeError as exc:
        raise HIAAssemblyRejected("source is not valid UTF-8") from exc
    # LF and optional CRLF are the only line separators. Do not let Unicode
    # splitlines(), NUL, BOM or terminal controls change visible tokenization.
    # The pattern is the exact rejected set from the character-wise check:
    # ASCII controls except TAB/LF/CR, plus BOM. UTF-8 and source-size checks
    # still precede it, and the separate CRLF/line checks still follow it.
    if _SOURCE_CONTROL.search(text) is not None:
        _reject("unsupported control character or byte-order mark")
    lines = text.split("\n")
    if len(lines) > MAX_LINES:
        _reject("source exceeds line budget", limit=True)
    for number, line in enumerate(lines, 1):
        if len(line.encode("utf-8")) > MAX_LINE_BYTES:
            _reject("line exceeds byte budget", line=number, limit=True)
        if "\r" in line.removesuffix("\r"):
            _reject("carriage return must be part of CRLF", line=number)
    return raw, lines


def _items(value, line, *, _site=None):
    if not value.strip():
        return []
    parts = [part.strip() for part in value.split(",")]
    if len(parts) > MAX_LIST_ITEMS:
        _reject("list exceeds item budget", line=line, limit=True)
    if any(not part for part in parts):
        if _site is not None:
            _site.item(value, parts.index(""), "nonempty list item")
        _reject("empty list item", line=line)
    return parts


def _names(value, line, *, _site=None):
    parts = _items(value, line, _site=_site)
    for index, part in enumerate(parts):
        if re.fullmatch(_NAME, part) is None:
            if _site is not None:
                _site.item(value, index, "explicit ASCII name")
            _reject("expected explicit ASCII names", line=line)
    return parts


def _parameters(value, line, *, _site=None):
    result = []
    for index, part in enumerate(_items(value, line, _site=_site)):
        match = re.fullmatch(rf"({_NAME})\s*:\s*({_NAME})", part)
        if match is None:
            if _site is not None:
                _site.item(value, index, "name:type")
            _reject("expected name:type for every value", line=line)
        result.append({"name": match[1], "type": match[2]})
    return result


def _attrs(value, line):
    if value is None:
        return {}
    try:
        preflight_hia_json(value, max_nodes=MAX_ATTRIBUTE_NODES,
                          max_depth=MAX_ATTRIBUTE_DEPTH)
        from . import hia_native_helpers
        if (not os.environ.get("HEPTA_HIA_JSON_PREFLIGHT_MANIFEST")
                and not os.environ.get("HEPTA_HIA_JSON_DECODE_MANIFEST")
                and hia_native_helpers._CORE_ARM64_BINDING is None
                and len(value) <= MAX_LINE_BYTES
                and len(value.encode("utf-8")) <= MAX_LINE_BYTES):
            # This fresh, stricter scan already excludes duplicate keys and
            # nonfinite numbers. The same stdlib decoder constructs the value;
            # a second scan with the broader Agent budgets adds no admission.
            # Any Core binding, including non-JSON profiles, keeps the original
            # owner/check path. Probing it here would move its failures outside
            # decode_json's original wrapping.
            try:
                attrs = json.loads(value)
            except OverflowError as exc:
                raise HIAEditRejected(
                    "E_HIA_EDIT: JSON node/depth budget exceeded before decoding"
                ) from exc
            except ValueError as exc:
                raise HIAEditRejected("E_HIA_EDIT: invalid JSON: " + str(exc)) from exc
            except RecursionError as exc:
                raise HIAEditRejected("E_HIA_EDIT: invalid JSON") from exc
        else:
            # Preserve all selected/broken native owners and their checks.
            # Larger direct internal calls retain the original byte budget.
            attrs = decode_json(value)
    except (ValueError, OverflowError, HIAEditRejected) as exc:
        raise HIAAssemblyRejected("attributes require bounded strict JSON", line=line) from exc
    if type(attrs) is not dict:
        _reject("attributes must be one JSON object", line=line)
    return attrs


class _AssemblyDiagnosticSite:
    """Parser observations only; never an input to Core admission."""

    def __init__(self, raw, lines):
        self.raw = raw
        self.lines = lines
        self.offsets = []
        offset = 0
        for line in lines:
            self.offsets.append(offset)
            offset += len(line.encode("utf-8")) + 1
        self.number = None

    def at_line(self, number, function, block):
        self.number = number
        self.line = self.lines[number - 1].removesuffix("\r")
        self.indent = len(self.line) - len(self.line.lstrip(" \t"))
        self.text = self.line.strip(" \t")
        self.function = function["name"] if function is not None else None
        self.block = block["id"] if block is not None else None
        self.values = []
        self.focus(0, len(self.text), precision="line")

    def focus(self, start, end, *, field=None, expected=None, precision="field"):
        self.start, self.end = start, end
        self.field, self.expected = field, expected
        self.actual = self.text[start:end]
        self.precision = precision
        self.eof_span = None

    def group(self, match, group, field, expected=None):
        self.focus(*match.span(group), field=field, expected=expected)

    def item(self, value, index, expected):
        parts = value.split(",")
        part = parts[index]
        offset = sum(len(item) + 1 for item in parts[:index])
        start = self.start + offset + len(part) - len(part.lstrip())
        end = self.start + offset + len(part.rstrip())
        # A whitespace-only missing item is an insertion point, not a reversed
        # span. Neither surrounding whitespace nor a neighbouring name is lost.
        self.focus(start, max(start, end), field=self.field, expected=expected,
                   precision="token")

    def at_eof(self, function, block, expected):
        self.at_line(len(self.lines), function, block)
        column = len(self.lines[-1]) + 1
        self.eof_span = {"start_byte": len(self.raw), "end_byte": len(self.raw),
                         "start_line": len(self.lines), "end_line": len(self.lines),
                         "start_column": column, "end_column": column}
        self.expected, self.actual = expected, ""
        self.field, self.precision = "end_of_source", "eof"

    def fields(self):
        if self.number is None:
            return {}
        start, end = self.indent + self.start, self.indent + self.end
        span = self.eof_span or {
            "start_byte": self.offsets[self.number - 1] + len(self.line[:start].encode("utf-8")),
            "end_byte": self.offsets[self.number - 1] + len(self.line[:end].encode("utf-8")),
            "start_line": self.number, "end_line": self.number,
            "start_column": start + 1, "end_column": end + 1,
        }
        return {"line": span["start_line"], "column": span["start_column"],
                "source_span": span, "location_precision": self.precision,
                "context": {"function": self.function, "block": self.block,
                            "value": self.values[0] if len(self.values) == 1 else None,
                            "values": list(self.values), "field": self.field},
                "expected": self.expected, "actual": self.actual}


def _parse_assembly_document(source: str | bytes, *, _diagnostic_site=None) -> dict:
    """Construct a fresh syntax document without granting Core authority.

    The same source, syntax and attribute bounds apply. The returned mutable
    document is not verified; public callers use assemble_program. Internal
    fixture authors may transform it before their final independent admission.
    No parsed document, VerifiedProgram or admission result is cached.
    """
    _, lines = _source(source)
    document = None
    function = block = None
    blocks = operations = 0
    site = _diagnostic_site

    def parse_group(match, index, field, parser):
        if site is not None:
            site.group(match, index, field,
                       "name:type list" if parser is _parameters else "explicit ASCII name list")
        return parser(match[index], number, _site=site)

    for number, raw in enumerate(lines, 1):
        line = raw.removesuffix("\r").strip(" \t")
        if not line:
            continue
        if site is not None:
            site.at_line(number, function, block)
        if document is None:
            match = _HEADER.fullmatch(line)
            if match is None or match[1] not in CORE_SCHEMAS:
                if site is not None:
                    if match is not None:
                        site.group(match, 1, "schema", " | ".join(sorted(CORE_SCHEMAS)))
                    else:
                        site.expected = "hia-asm.v1 <primitive Core schema> <module>"
                _reject("expected hia-asm.v1, explicit primitive v6/v7/v8/v9 schema, and module", line=number)
            document = {"schema": match[1], "module": match[2], "functions": []}
            continue
        if function is None:
            exports = re.fullmatch(r"exports\(([^()]*)\)", line)
            if exports is not None:
                if "exports" in document or document["functions"]:
                    _reject("exports may occur once, before all functions", line=number)
                document["exports"] = parse_group(exports, 1, "exports", _names)
                continue
            match = _FUNCTION.fullmatch(line)
            if match is None:
                if site is not None:
                    site.expected = "fn name(params) -> (returns) effects(effects) entry(block)"
                _reject("expected explicit function header", line=number)
            if len(document["functions"]) >= MAX_FUNCTIONS:
                _reject("function inventory exceeds budget", line=number, limit=True)
            if site is not None:
                site.function = match[1]
            function = {"name": match[1], "params": parse_group(match, 2, "function.params", _parameters),
                        "returns": parse_group(match, 3, "function.returns", _names),
                        "effects": parse_group(match, 4, "function.effects", _names),
                        "entry": match[5], "blocks": []}
            if match[6] is not None:
                if site is not None:
                    site.group(match, 6, "function.return_loans", "JSON list of formal names or null")
                if not supports_feature(document["schema"], "parameter_loan_returns"):
                    if site is not None:
                        site.expected = "return_loans enabled by the explicit Core schema"
                    _reject("return_loans requires explicit Core v8 or later", line=number)
                try:
                    preflight_hia_json(match[6], max_nodes=MAX_LIST_ITEMS + 1, max_depth=2)
                    origins = decode_json(match[6])
                except (ValueError, OverflowError, HIAEditRejected) as exc:
                    raise HIAAssemblyRejected("return_loans requires bounded strict JSON", line=number) from exc
                if (type(origins) is not list or len(origins) > MAX_LIST_ITEMS
                        or any(x is not None and (type(x) is not str or re.fullmatch(_NAME, x) is None)
                               for x in origins)):
                    _reject("return_loans requires a list of formal names or null", line=number)
                function["return_loans"] = origins
            document["functions"].append(function)
            block = None
            continue
        if line == "end":
            if block is None or "term" not in block:
                if site is not None:
                    site.expected = "block terminator before end"
                _reject("function must end after a block terminator", line=number)
            function = block = None
            continue
        match = _BLOCK.fullmatch(line)
        if match is not None:
            if block is not None and "term" not in block:
                if site is not None:
                    site.expected = "terminator before the next block"
                _reject("previous block has no terminator", line=number)
            blocks += 1
            if blocks > MAX_BLOCKS:
                _reject("block inventory exceeds budget", line=number, limit=True)
            if site is not None:
                site.block = match[1]
            block = {"id": match[1], "params": parse_group(match, 2, "block.params", _parameters), "ops": []}
            function["blocks"].append(block)
            continue
        if block is None or "term" in block:
            if site is not None:
                site.expected = "block header or function end"
            _reject("expected block header or function end", line=number)
        if match := _RETURN.fullmatch(line):
            block["term"] = {"op": "ret", "values": parse_group(match, 1, "term.values", _names)}
        elif match := _JUMP.fullmatch(line):
            block["term"] = {"op": "jump", "target": match[1], "args": parse_group(match, 2, "term.args", _names)}
        elif match := _BRANCH.fullmatch(line):
            block["term"] = {"op": "branch", "cond": match[1],
                             "then": {"target": match[2], "args": parse_group(match, 3, "term.then.args", _names)},
                             "else": {"target": match[4], "args": parse_group(match, 5, "term.else.args", _names)}}
        elif match := _TRAP.fullmatch(line):
            block["term"] = {"op": "trap", "code": match[1]}
        elif match := _INSTRUCTION.fullmatch(line):
            operations += 1
            if operations > MAX_OPERATIONS:
                _reject("operation inventory exceeds budget", line=number, limit=True)
            if site is not None:
                outputs = [re.fullmatch(rf"({_NAME})\s*:\s*({_NAME})", part.strip())
                           for part in match[1].split(",")]
                if all(output is not None for output in outputs):
                    site.values = [output[1] for output in outputs]
            args = parse_group(match, 3, "instruction.args", _names)
            outputs = [] if match[1].strip() == "_" else parse_group(match, 1, "instruction.out", _parameters)
            if site is not None and match[4] is not None:
                site.group(match, 4, "instruction.attrs", "bounded strict JSON object")
            block["ops"].append({"op": match[2], "args": args, "out": outputs,
                                 "attrs": _attrs(match[4], number)})
        else:
            if site is not None:
                site.expected = "typed instruction or explicit terminator"
            _reject("expected typed instruction or explicit terminator", line=number)
    if document is None:
        if site is not None:
            site.at_eof(function, block, "assembly header")
        _reject("missing assembly header")
    if function is not None:
        if site is not None:
            site.at_eof(function, block, "end")
        _reject("unterminated function; explicit end required", line=len(lines))
    return document


def assemble_program(source: str | bytes) -> VerifiedProgram:
    """Translate explicit assembly to Core and reverify the entire program.

    v6/v7/v8/v9 are the text targets. Historical schemas require their existing
    explicit adapters, and nominal layouts require their existing elaborator.
    """
    document = _parse_assembly_document(source)
    try:
        return verify_program(document)
    except HIAProgramRejected as exc:
        # Core errors are kept as Core errors. An absent location is honest:
        # assigning a guessed syntax line would misidentify cross-block errors.
        raise HIAAssemblyRejected(str(exc).removeprefix(exc.code + ": "), exc.code,
                                  phase="core_verification") from exc


def _render_parameters(parameters):
    return ",".join(p["name"] + ":" + p["type"] for p in parameters)


def _render_assembly_document(data: dict) -> str:
    """Spell a construction document without claiming it is valid Core.

    The input remains owned by the caller and is only read. This helper grants
    no VerifiedProgram or execution authority and performs no admission. The
    public renderer below still fully verifies both the input and round trip.
    """
    lines = [f'{WIRE_HEADER} {data["schema"]} {data["module"]}']
    if "exports" in data:
        lines.append("exports(" + ",".join(data["exports"]) + ")")
    for function in data["functions"]:
        lines.append(f'fn {function["name"]}({_render_parameters(function["params"])}) -> '
                     f'({",".join(function["returns"])}) effects({",".join(function["effects"])}) '
                     f'entry({function["entry"]})')
        if "return_loans" in function:
            lines[-1] += " return_loans(" + json.dumps(function["return_loans"], separators=(",", ":")) + ")"
        for block in function["blocks"]:
            lines.append(f'block {block["id"]}({_render_parameters(block["params"])})')
            for instruction in block["ops"]:
                outputs = _render_parameters(instruction["out"]) or "_"
                text = f'  {outputs} = {instruction["op"]}({",".join(instruction["args"])})'
                if instruction["attrs"]:
                    text += " " + json.dumps(instruction["attrs"], sort_keys=True, separators=(",", ":"),
                                             ensure_ascii=False, allow_nan=False)
                lines.append(text)
            term = block["term"]
            if term["op"] == "ret":
                text = "ret(" + ",".join(term["values"]) + ")"
            elif term["op"] == "jump":
                text = f'jump {term["target"]}({",".join(term["args"])})'
            elif term["op"] == "branch":
                left, right = term["then"], term["else"]
                text = (f'branch {term["cond"]} {left["target"]}({",".join(left["args"])}) '
                        f'{right["target"]}({",".join(right["args"])})')
            else:
                text = "trap " + term["code"]
            lines.append("  " + text)
        lines.append("end")
    return "\n".join(lines) + "\n"


def render_assembly(document) -> str:
    """Canonical compact text whose exact primitive Core round trip is checked."""
    checked = verify_program(document)
    data = checked.as_dict()
    if checked.structured_bytes is not None or data["schema"] not in CORE_SCHEMAS:
        raise HIAAssemblyRejected("render requires explicit primitive v6/v7/v8/v9 Core; use the existing adapter first",
                                  "E_HIA_ASSEMBLY_PROFILE", phase="representation")
    rendered = _render_assembly_document(data)
    if assemble_program(rendered).canonical_bytes != checked.canonical_bytes:
        raise HIAAssemblyRejected("renderer changed canonical Core", "E_HIA_ASSEMBLY_ROUNDTRIP",
                                  phase="representation")
    return rendered


def diagnose_assembly(source: str | bytes) -> dict:
    """Stable Agent diagnostic; accepted syntax/Core grants no native authority."""
    result = {"schema": DIAGNOSTIC_SCHEMA_V1, "accepted": False,
              "deployment_authority": False, "safety_certificate": False,
              "native_artifact_created": False}
    try:
        raw, _ = _source(source)
        result.update(source_sha256=sha256(raw).hexdigest(), source_bytes=len(raw))
        checked = assemble_program(raw)
    except HIAProgramRejected as exc:
        result["diagnostic"] = {"code": exc.code, "message": str(exc),
                                "phase": getattr(exc, "phase", "core_verification"),
                                "line": getattr(exc, "line", None)}
        return result
    result.update(accepted=True, core_sha256=checked.sha256,
                  core_schema=checked.as_dict()["schema"], diagnostic=None)
    return result


def diagnose_assembly_detailed(source: str | bytes) -> dict:
    """Opt-in hosted v2 observations; the existing v1 report stays unchanged.

    Spans are half-open UTF-8 byte offsets into the exact hashed source. Lines
    and Unicode code-point columns are 1-based; a tab counts as one column.
    Syntax context comes directly from the parser. Core failures retain their
    code/message without an invented source location, type or loan origin.
    """
    result = {"schema": DIAGNOSTIC_SCHEMA_V2, "accepted": False,
              "deployment_authority": False, "safety_certificate": False,
              "native_artifact_created": False}
    site = None
    phase = "syntax"
    try:
        raw, lines = _source(source)
        result.update(source_sha256=sha256(raw).hexdigest(), source_bytes=len(raw))
        site = _AssemblyDiagnosticSite(raw, lines)
        document = _parse_assembly_document(raw, _diagnostic_site=site)
        phase = "core_verification"
        checked = verify_program(document)
    except HIAProgramRejected as exc:
        diagnostic = {"code": exc.code, "message": str(exc),
                      "phase": getattr(exc, "phase", phase),
                      "line": getattr(exc, "line", None), "column": None,
                      "source_span": None, "location_precision": None,
                      "context": None, "expected": None, "actual": None}
        if diagnostic["phase"] == "syntax" and site is not None:
            diagnostic.update(site.fields())
        result["diagnostic"] = diagnostic
        return result
    result.update(accepted=True, core_sha256=checked.sha256,
                  core_schema=checked.as_dict()["schema"], diagnostic=None)
    return result


def apply_assembly_edit(source: str | bytes, *, expected_source_sha256: str,
                        start_byte: int, end_byte: int, replacement: str | bytes) -> dict:
    """Apply one explicit source replacement and verify the complete result.

    This pure hosted API writes no files. A caller can use a v2 diagnostic's
    source hash and span to repair syntax, or provide an explicit known span.
    Source outside the selected interval is preserved byte for byte. There is
    no inferred rename, cast, schema, resource origin, cleanup or formatting.
    """
    raw, _ = _source(source)
    if (type(expected_source_sha256) is not str
            or re.fullmatch(r"[0-9a-f]{64}", expected_source_sha256) is None):
        raise HIAAssemblyRejected("expected_source_sha256 must be a lowercase SHA-256 value",
                                  "E_HIA_ASSEMBLY_EDIT", phase="editing")
    actual_hash = sha256(raw).hexdigest()
    if actual_hash != expected_source_sha256:
        raise HIAAssemblyRejected("source snapshot changed",
                                  "E_HIA_ASSEMBLY_EDIT_STALE", phase="editing")
    if (type(start_byte) is not int or type(end_byte) is not int
            or not 0 <= start_byte <= end_byte <= len(raw)):
        raise HIAAssemblyRejected("edit requires an ordered in-range byte span",
                                  "E_HIA_ASSEMBLY_EDIT", phase="editing")
    try:
        raw[:start_byte].decode("utf-8")
        raw[:end_byte].decode("utf-8")
    except UnicodeError as exc:
        raise HIAAssemblyRejected("edit span must end at UTF-8 code-point boundaries",
                                  "E_HIA_ASSEMBLY_EDIT", phase="editing") from exc
    if type(replacement) not in (str, bytes):
        raise HIAAssemblyRejected("replacement must be UTF-8 text or bytes",
                                  "E_HIA_ASSEMBLY_EDIT", phase="editing")
    if len(replacement) > MAX_SOURCE_BYTES:
        raise HIAAssemblyRejected("replacement exceeds byte budget",
                                  "E_HIA_ASSEMBLY_LIMIT", phase="editing")
    try:
        added = replacement.encode("utf-8") if type(replacement) is str else replacement
        added.decode("utf-8")
    except UnicodeError as exc:
        raise HIAAssemblyRejected("replacement is not valid UTF-8",
                                  "E_HIA_ASSEMBLY_EDIT", phase="editing") from exc
    if len(raw) - (end_byte - start_byte) + len(added) > MAX_SOURCE_BYTES:
        raise HIAAssemblyRejected("edited source exceeds byte budget",
                                  "E_HIA_ASSEMBLY_LIMIT", phase="editing")
    candidate = raw[:start_byte] + added + raw[end_byte:]
    checked = assemble_program(candidate)
    return {"schema": EDIT_SCHEMA, "accepted": True,
            "base_source_sha256": actual_hash, "source_sha256": sha256(candidate).hexdigest(),
            "source_bytes": len(candidate), "source": candidate.decode("utf-8"),
            "core_sha256": checked.sha256, "core_schema": checked.as_dict()["schema"],
            "deployment_authority": False, "safety_certificate": False,
            "native_artifact_created": False}


def apply_assembly_edit_request(source: str | bytes, request: dict) -> dict:
    """Apply the exact hosted CLI request object; source remains a separate input."""
    if (type(request) is not dict or set(request) != set(EDIT_REQUEST_FIELDS)
            or request["schema"] != EDIT_REQUEST_SCHEMA or type(request["replacement"]) is not str):
        raise HIAAssemblyRejected("source edit request requires its exact schema and fields",
                                  "E_HIA_ASSEMBLY_EDIT", phase="editing")
    return apply_assembly_edit(source, expected_source_sha256=request["expected_source_sha256"],
                               start_byte=request["start_byte"], end_byte=request["end_byte"],
                               replacement=request["replacement"])


def assembly_tool_capabilities() -> dict:
    """Discover hosted opt-ins without widening a frozen native CLI or MCP schema."""
    from .hia_program_tools import MAX_INPUT_BYTES
    return {
        "schema": "hepta.hia.assembly-tools.v1",
        "implementation": "python_host_bridge",
        "default_diagnostic": {
            "result_schema": DIAGNOSTIC_SCHEMA_V1,
            "command": ["hia", "check-assembly", "<source>"],
        },
        "detailed_diagnostic": {
            "result_schema": DIAGNOSTIC_SCHEMA_V2,
            "python_api": "hepta.hia_agent_assembly.diagnose_assembly_detailed",
            "command": ["hia", "check-assembly", "<source>", "--diagnostic-version", "v2"],
            "span_unit": "utf8-byte-offsets-half-open",
            "column_unit": "unicode-code-points-1-based",
            "hosted_only": True,
        },
        "source_edit": {
            "result_schema": EDIT_SCHEMA,
            "python_api": "hepta.hia_agent_assembly.apply_assembly_edit_request",
            "command": ["hia", "check-assembly", "<source>", "--edit-request", "<request.json>"],
            "request_schema": {
                "type": "object", "additionalProperties": False,
                "required": list(EDIT_REQUEST_FIELDS),
                "properties": {
                    "schema": {"const": EDIT_REQUEST_SCHEMA},
                    "expected_source_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$",
                                               "minLength": 64, "maxLength": 64},
                    "start_byte": {"type": "integer", "minimum": 0, "maximum": MAX_SOURCE_BYTES},
                    "end_byte": {"type": "integer", "minimum": 0, "maximum": MAX_SOURCE_BYTES},
                    "replacement": {"type": "string"},
                },
            },
            "request_bytes_limit": MAX_INPUT_BYTES,
            "source_bytes_limit": MAX_SOURCE_BYTES,
            "snapshot_bound": True, "entire_program_reverified": True,
            "writes_files": False, "hosted_only": True,
        },
        "cli_options_mutually_exclusive": ["--diagnostic-version", "--edit-request"],
        "native_cli_opt_in_options_supported": False,
        "native_cli_selection_falls_back": False,
        "mcp_tool_added": False,
        "discovery_grants_admission": False,
        "discovery_grants_execution": False,
    }
