"""Observe original JSON positions alongside existing module/composite object maps.

The existing emitters retain Core, graph and machine admission. This optional
companion requires original immutable text and records lexical value spans;
it neither reconstructs a source file from a dict nor resolves names again.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path

from .hia_program import MAX_BYTES, MAX_DEPTH, MAX_NODES
from .hia_source_map import MachineSourceMapRejected, _source_name
from .hia_composite_origin import (
    JSON_SOURCE_SPAN_SCHEMA as SCHEMA, TARGET, json_source_span_profile,
)



def _require(condition, message):
    if not condition:
        raise MachineSourceMapRejected(message)


def _wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _raw(value):
    _require(type(value) in (str, bytes),
             "original JSON str or bytes required; dictionary positions are unavailable")
    _require(len(value) <= MAX_BYTES, "original JSON exceeds its source byte bound")
    try:
        raw = value.encode("utf-8") if type(value) is str else value
        _require(len(raw) <= MAX_BYTES, "original JSON exceeds its source byte bound")
        raw.decode("utf-8")
        return raw
    except UnicodeError as error:
        raise MachineSourceMapRejected("original JSON must be exact valid UTF-8") from error


def _pointer_parts(path):
    _require(type(path) is str and (path == "" or path.startswith("/")),
             "source location requires an absolute JSON pointer")
    _require(path.count("/") <= MAX_DEPTH + 1, "source JSON pointer exceeds its depth bound")
    result = []
    for token in path.split("/")[1:]:
        decoded, at = [], 0
        while at < len(token):
            char = token[at]
            if char == "~":
                _require(at + 1 < len(token) and token[at + 1] in "01",
                         "source JSON pointer has an invalid escape")
                decoded.append("~" if token[at + 1] == "0" else "/")
                at += 2
            else:
                decoded.append(char)
                at += 1
        result.append("".join(decoded))
    _require(len(result) <= MAX_DEPTH + 1, "source JSON pointer exceeds its depth bound")
    return result


class _Spans:
    """One bounded lexical traversal, retaining only requested occurrences.

    A pointer trie avoids repeatedly copying large ancestor keys. Positions
    advance over the original text, so escaped strings do not shorten columns.
    JSON scalar token decoding uses the standard decoder, not name searches.
    """

    def __init__(self, raw, paths):
        self.raw, self.text = raw, raw.decode("utf-8")
        self.at, self.byte, self.line, self.column = 0, 0, 1, 1
        self.count, self.output_bytes = 0, 0
        self.spans = {}
        self.trie = [None, {}]
        _require(type(paths) in (list, tuple) and len(paths) <= MAX_NODES,
                 "a bounded explicit JSON path inventory is required")
        total = 0
        for path in paths:
            _require(type(path) is str, "source JSON path inventory requires strings")
            _require(len(path) <= MAX_BYTES - total,
                     "source JSON path inventory exceeds its byte bound")
            total += len(path.encode("utf-8"))
            _require(total <= MAX_BYTES, "source JSON path inventory exceeds its byte bound")
            parts = _pointer_parts(path)
            node = self.trie
            for part in parts:
                node = node[1].setdefault(part, [None, {}])
            _require(node[0] is None, "source JSON path inventory contains duplicates")
            node[0] = path

        def reject_constant(_value):
            raise MachineSourceMapRejected("nonfinite JSON has no accepted source map")

        self.decoder = json.JSONDecoder(parse_constant=reject_constant)

    def advance(self, end):
        _require(self.at <= end <= len(self.text), "source cursor is outside original text")
        part = self.text[self.at:end]
        self.byte += len(part.encode("utf-8"))
        lines = part.count("\n")
        if lines:
            self.line += lines
            self.column = len(part) - part.rfind("\n")
        else:
            self.column += len(part)
        self.at = end

    def space(self):
        end = self.at
        while end < len(self.text) and self.text[end] in " \t\r\n":
            end += 1
        self.advance(end)

    def token(self):
        value, end = self.decoder.raw_decode(self.text, self.at)
        _require(type(value) not in (dict, list), "unexpected container token")
        if type(value) is str:
            value.encode("utf-8")
        if type(value) is float:
            _require(math.isfinite(value), "nonfinite JSON has no accepted source map")
        self.advance(end)
        return value

    def take(self, spelling):
        _require(self.text.startswith(spelling, self.at), "incomplete JSON source punctuation")
        self.advance(self.at + len(spelling))

    def walk(self, branch, depth):
        _require(depth <= MAX_DEPTH, "JSON source exceeds its structural depth bound")
        self.count += 1
        _require(self.count <= MAX_NODES, "JSON source exceeds its structural node bound")
        self.space()
        _require(self.at < len(self.text), "JSON source value is missing")
        start = self.byte, self.line, self.column
        char = self.text[self.at]
        if char == "{":
            kind, seen = "object", set()
            self.take("{")
            self.space()
            if not self.text.startswith("}", self.at):
                while True:
                    _require(self.text.startswith('"', self.at), "JSON object field is not a string")
                    key = self.token()
                    self.count += 1
                    _require(self.count <= MAX_NODES, "JSON source exceeds its structural node bound")
                    _require(key not in seen, "duplicate JSON field has no unique source occurrence")
                    seen.add(key)
                    self.space()
                    self.take(":")
                    self.walk(branch[1].get(key) if branch is not None else None, depth + 1)
                    self.space()
                    if self.text.startswith("}", self.at):
                        break
                    self.take(",")
                    self.space()
            self.take("}")
        elif char == "[":
            kind, index = "array", 0
            self.take("[")
            self.space()
            if not self.text.startswith("]", self.at):
                while True:
                    self.walk(branch[1].get(str(index)) if branch is not None else None, depth + 1)
                    index += 1
                    self.space()
                    if self.text.startswith("]", self.at):
                        break
                    self.take(",")
                    self.space()
            self.take("]")
        else:
            value = self.token()
            kind = ("string" if type(value) is str else "boolean" if type(value) is bool
                    else "null" if value is None else "number")
        if branch is not None and branch[0] is not None:
            path = branch[0]
            row = {"path": path, "kind": kind, "byte_start": start[0], "byte_end": self.byte,
                   "line": start[1], "column": start[2],
                   "end_line": self.line, "end_column": self.column}
            self.output_bytes += len(_wire(row))
            _require(self.output_bytes <= MAX_BYTES, "source span inventory exceeds its byte bound")
            self.spans[path] = row


def json_source_map(source, paths, *, source_name="<json>"):
    """Locate explicitly requested JSON values without granting Core admission."""
    name, raw = _source_name(source_name), _raw(source)
    try:
        reader = _Spans(raw, paths)
        reader.walk(reader.trie, 0)
        reader.space()
        _require(reader.at == len(reader.text), "JSON source has trailing data")
        _require(set(reader.spans) == set(paths), "requested JSON source occurrence is absent")
        result = {"schema": "hepta.hia.json-value-source-map.v1", "source_name": name,
                  "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
                  "columns": "one-based Unicode code points; exclusive end",
                  "byte_offsets": "zero-based UTF-8; exclusive end; original CRLF preserved",
                  "span_kind": "complete original JSON value token, including container delimiters",
                  "nodes": sorted(reader.spans.values(), key=lambda row:
                                  (row["byte_start"], row["byte_end"], row["path"])),
                  "requested_inventory_complete": True, "mapping_grants_admission": False}
        _require(len(_wire(result)) <= MAX_BYTES, "complete JSON source map exceeds its byte bound")
        return result
    except MachineSourceMapRejected:
        raise
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError) as error:
        raise MachineSourceMapRejected("invalid or unsupported original JSON source") from error


def _implementation():
    root = Path(__file__).parent
    names = ("hia_json_source_spans.py", "hia_source_map.py", "hia_program.py",
             "hia_composite_origin.py", "hia_composite_source_map.py", "hia_module_source_map.py",
             "hia_composite_module_source_map.py")
    return {name: sha256((root / name).read_bytes()).hexdigest() for name in names}


def _link(pointer, source, paths, related=(), *, relation="instruction_origin", synthetic=False):
    _require(type(paths) in (list, tuple) and type(related) in (list, tuple)
             and all(type(path) is str for path in (*paths, *related)),
             "actual object origin has a malformed source path inventory")
    return {"object_map_path": pointer, "source_id": source, "source_paths": list(paths),
            "related_source_paths": list(related), "relation": relation, "synthetic": synthetic}


def _composite_links(mapping, source, prefix=""):
    links = [_link(prefix + "/nodes/" + str(index), source, row["source_paths"],
                   row["related_source_paths"], synthetic=row["synthetic"])
             for index, row in enumerate(mapping["nodes"])]
    links.extend(_link(prefix + "/source_operations/" + str(index), source, [row["source_path"]],
                       relation="source_operation")
                 for index, row in enumerate(mapping["source_operations"]))
    return links


def _module_links(mapping, source, prefix=""):
    return [_link(prefix + "/nodes/" + str(index), source, [row["source_path"]])
            for index, row in enumerate(mapping["nodes"])]


def _finish(image, mapping, inputs, links, kind, implementation):
    _require(mapping["object_sha256"] == image.sha256 == sha256(image.object_bytes).hexdigest()
             and mapping["machine_text_sha256"] == sha256(image.text_bytes).hexdigest()
             and mapping["mapping_grants_admission"] is False,
             "source span companion differs from the actual admitted object")
    source_maps, total = {}, 0
    for identifier, (raw, name, expected) in inputs.items():
        total += len(raw)
        _require(total <= 2 * MAX_BYTES, "original source selections exceed their total byte bound")
        _require(sha256(raw).hexdigest() == expected,
                 "original JSON bytes differ from the actual object-map input")
        paths = sorted({path for link in links if link["source_id"] == identifier
                        for field in ("source_paths", "related_source_paths") for path in link[field]})
        source_maps[identifier] = json_source_map(raw, paths, source_name=name)
    _require(all(link["source_id"] in source_maps for link in links),
             "an actual object origin lacks its original source document")
    result = {"schema": SCHEMA, "kind": kind, "target": image.target,
              "object_sha256": image.sha256, "machine_text_sha256": sha256(image.text_bytes).hexdigest(),
              "object_map_sha256": sha256(_wire(mapping)).hexdigest(), "object_map": deepcopy(mapping),
              "source_maps": source_maps, "links": links, "link_count": len(links),
              "source_byte_spans": True, "operation_origin_inventory_complete": True,
              "mapping_implementation_sha256": sha256(_wire(implementation)).hexdigest(),
              "original_text_required": True, "second_name_resolution": False,
              "mapping_grants_admission": False, "mapping_grants_execution": False,
              "backend_refinement_proved": False, "loaded_addresses": False}
    _require(len(_wire(result)) <= MAX_BYTES, "JSON/object source-map companion exceeds its byte bound")
    _require(_implementation() == implementation, "JSON source-span implementation changed")
    return image, result


def emit_composite_machine_with_source_spans(
        program, *, target=TARGET, machine_plan=None, source_name="<composite>"):
    """Join original JSON tokens to one actual composite object observation."""
    raw, name, implementation = _raw(program), _source_name(source_name), _implementation()
    from .hia_composite_source_map import emit_composite_machine_with_map
    image, mapping = emit_composite_machine_with_map(raw, target=target, machine_plan=machine_plan)
    return _finish(image, mapping, {"composite": (raw, name, mapping["input_sha256"])},
                   _composite_links(mapping, "composite"), "composite", implementation)


def emit_module_workspace_machine_with_source_spans(
        workspace, *, native, target, machine_plan=None, source_name="<workspace>"):
    """Join original workspace JSON to one actual native graph/object observation."""
    raw, name, implementation = _raw(workspace), _source_name(source_name), _implementation()
    from .hia_module_source_map import emit_module_workspace_machine_with_map
    image, mapping = emit_module_workspace_machine_with_map(
        raw, native=native, target=target, machine_plan=machine_plan)
    return _finish(image, mapping, {"workspace": (raw, name, mapping["workspace_input_sha256"])},
                   _module_links(mapping, "workspace"), "module", implementation)


def emit_composite_module_workspace_machine_with_source_spans(
        workspace, *, composite_sources, native, target, machine_plan=None,
        source_name="<workspace>", composite_source_names=None):
    """Retain both original text domains through one actual composite/module join."""
    raw, name, implementation = _raw(workspace), _source_name(source_name), _implementation()
    _require(type(composite_sources) is dict and 0 < len(composite_sources) <= MAX_NODES
             and all(type(index) is int and index >= 0 for index in composite_sources),
             "explicit composite inputs indexed by integer module occurrence are required")
    selected, total = {}, 0
    for index, value in composite_sources.items():
        item = _raw(value)
        total += len(item)
        _require(total <= MAX_BYTES, "original composite inputs exceed their total byte bound")
        selected[index] = item
    if composite_source_names is None:
        names = {index: "<composite-module-" + str(index) + ">" for index in selected}
    else:
        _require(type(composite_source_names) is dict and set(composite_source_names) == set(selected)
                 and all(type(index) is int for index in composite_source_names),
                 "composite display names must match the exact selected module occurrences")
        names = {index: _source_name(value) for index, value in composite_source_names.items()}
    from .hia_composite_module_source_map import emit_composite_module_workspace_machine_with_map
    image, mapping = emit_composite_module_workspace_machine_with_map(
        raw, composite_sources=selected, native=native, target=target, machine_plan=machine_plan)
    inputs = {"workspace": (raw, name, mapping["workspace_input_sha256"])}
    for item in mapping["composite_modules"]:
        index = item["module_index"]
        inputs["composite:" + str(index)] = (selected[index], names[index], item["input_sha256"])
    links = _module_links(mapping["module_object_map"], "workspace", "/module_object_map")
    links.extend(_link("/nodes/" + str(index), "composite:" + str(row["module_index"]),
                       row["source_paths"], row["related_source_paths"], synthetic=row["synthetic"])
                 for index, row in enumerate(mapping["nodes"]))
    links.extend(_link("/source_operations/" + str(index), "composite:" + str(row["module_index"]),
                       [row["source_path"]], relation="source_operation")
                 for index, row in enumerate(mapping["source_operations"]))
    return _finish(image, mapping, inputs, links, "composite-module", implementation)
