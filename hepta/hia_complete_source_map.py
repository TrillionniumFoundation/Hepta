"""Complete source provenance beside admitted Core, never an execution authority.

The actual parser and elaborator supply positions and value bindings. This
module indexes those observations after whole-program admission. It does not
infer types, effects, cleanup, machine locations or the meaning of source text.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json

from .hia_composite_origin import (
    _ElaborationOriginCapture, _verify_composite_with_capture,
)
from .hia_program import HIAProgramRejected, MAX_BYTES, MAX_NODES, _decode
from .hia_schema import PRIMITIVE_SCHEMAS, COMPOSITE_SCHEMAS
from .hia_source_map import _source_name

SCHEMA = "hepta.hia.complete-source-map.v1"
MAX_MAP_BYTES = 64 * 1024 * 1024
MAX_MAP_RECORDS = 8 * MAX_NODES
SOURCE_FORMATS = ("core-json", "hia-asm.v1", "hia-asm.v2")
_COORDINATES = ("byte_start", "byte_end", "line", "column", "end_line", "end_column")


class CompleteSourceMapUnavailable(ValueError):
    """The explicit position owner or finite metadata budget is unavailable."""


def complete_source_map_profile():
    """One declaration for SDK, hosted CLI, registry and ordinary Agent imports."""
    from .hia_context_source_map import context_source_map_profile
    contexts = context_source_map_profile()
    return {
        "schema": "hepta.hia.complete-source-map-profile.v1",
        "map_schema": SCHEMA,
        "page_schema": "hepta.hia.complete-source-map-page.v1",
        "index_schema": "hepta.hia.complete-source-map-index.v1",
        "source_formats": list(SOURCE_FORMATS),
        "primitive_schemas": sorted(PRIMITIVE_SCHEMAS),
        "composite_schemas": sorted(COMPOSITE_SCHEMAS),
        "owner": "explicit hosted reference parser and actual elaborator",
        "native_owner_supported": False,
        "explicit_context_maps": contexts,
        "fallback_after_selection": False,
        "sdk": {
            "verify": "hepta.hia_core_api.verify_source_with_map",
            "validate": "hepta.hia_core_api.validate_complete_source_map",
        },
        "cli": {
            "action": "source-map", "owner": "hosted",
            "description": (
                "Map original UTF-8 tokens, functions, blocks, value definitions and uses, "
                "borrow origins and actual surface expansion beside admitted Core. "
                "The explicit Mac context produces primitive JSON metadata only. "
                "No target is compiled or executed; selected native CLI or other producer owners never fall back."
            ),
            "required_options": ["--format"],
            "optional_options": ["--output", "--context", "--macos-clang", "--macos-sdk"],
            "default_context": "hosted",
            "contexts": ["hosted", contexts["macos_execution_context"]["cli_context"]],
        },
        "mcp": {
            "tool": "hia_candidate", "change_kind": "import",
            "artifact": "candidate diagnostics.complete_source_map",
            "selection": "ordinary unselected hosted import, including its owned empty helper scope",
            "bounded_metadata_failure": "explicit unavailable diagnostic; original Core admission retained",
            "new_tool": False,
        },
        "positions": {
            "bytes": "zero-based original UTF-8 offsets; exclusive end",
            "columns": "one-based Unicode code points; exclusive end; CRLF is one newline",
            "ids": "domain plus structural JSON pointer, scoped by exact source and Core SHA256",
            "expanded_nodes": "actual observed origin edges; no invented lexical token",
        },
        "relations": [
            "definition_use", "signature_parameter", "function_reference", "block_reference",
            "edge_argument", "match_payload", "call_argument", "function_result",
            "returned_loan_origin", "loan_parent", "loan_end", "call_returned_loan",
            "elaborated_component", "expanded_loan_contract", "expansion_origin", "surface_expansion",
            "source_operation_expansion",
        ],
        "max_source_bytes": MAX_BYTES,
        "max_map_records": MAX_MAP_RECORDS,
        "max_map_bytes": MAX_MAP_BYTES,
        "semantic_authority": "hepta.hia_program.verify_program",
        "canonical_core_changed": False,
        "source_bytes_preserved": True,
        "mapping_grants_admission": False,
        "mapping_grants_execution": False,
        "machine_locations": False,
    }


def _require_reference_source_map(*, macos_selection=None):
    """Admit only the actual reference route, including an owned empty Worker scope.

    An empty request scope fences routing but does not select a native parser.
    Every active/construction binding and producer selection still refuses
    before input reads. No scope is reset or temporarily suspended here.
    """
    from . import hia_native_helpers as helpers
    from .hia_program import _reference_json_wire_unselected
    from .hia_producer_scope_state import (
        COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE,
    )
    from .hia_compiler_producer import selected_compiler_producer
    from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
    from .hia_typed_workspace_producer import selected_typed_workspace_producer
    from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
    from .hia_scalar_call_execution_scope import selected_scalar_call_execution
    from .hia_macos_scalar_scope import _SELECTED as MACOS_SCALAR_EXECUTION
    # The public Mac selector validates its owner and reads the compiler.
    # An unsupported map route must refuse before either operation.
    actual_macos_selection = MACOS_SCALAR_EXECUTION.get()
    if (actual_macos_selection is not None
            and actual_macos_selection is not macos_selection):
        raise CompleteSourceMapUnavailable(
            "complete source maps require the unselected hosted reference entry"
        )
    if macos_selection is not None:
        from .hia_macos_scalar_scope import MacOSScalarSelection, MODE
        import os
        import threading
        if (type(macos_selection) is not MacOSScalarSelection
                or macos_selection.mode != MODE
                or actual_macos_selection is not macos_selection
                or macos_selection.pid != os.getpid()
                or macos_selection.thread != threading.get_ident()):
            raise CompleteSourceMapUnavailable("explicit Mac metadata scope is not current")
    try:
        helpers._check_scope_owner()
        if (helpers._SCOPE_LOCK.locked() != (helpers._SCOPE_OWNER is not None)
                or any(value is not None for value in (
                    helpers._ACTIVE, helpers._SCHEDULER_BUILD,
                    helpers._ARM64_OBJECT_BINDING, helpers._ARM64_OBJECT_BUILD,
                    helpers._CORE_ARM64_BINDING, helpers._CORE_ARM64_BUILD,
                    helpers._TYPED_WORKSPACE_BINDING, helpers._TYPED_WORKSPACE_BUILD))
                or any(state.get() is not None for state in (
                    COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE))
                or not _reference_json_wire_unselected()):
            raise ValueError("native helper or JSON intake selected")
        if any(selected() is not None for selected in (
                selected_compiler_producer, selected_hosted_scalar_producer,
                selected_typed_workspace_producer, selected_complete_pipeline_producer,
                selected_scalar_call_execution)):
            raise ValueError("producer or execution owner selected")
    except ValueError as error:
        raise CompleteSourceMapUnavailable(
            "complete source maps require the unselected hosted reference entry"
        ) from error


def require_hosted_source_map():
    """Keep the original unselected API; explicit contexts have separate entries."""
    return _require_reference_source_map()


def complete_source_map_available():
    try:
        require_hosted_source_map()
    except CompleteSourceMapUnavailable:
        return False
    return True


def _source_positions(raw):
    """Recheck the declared owner before any optional position implementation."""
    require_hosted_source_map()
    from .hia_json_source_positions import source_positions, SourcePositionsUnavailable
    try:
        return source_positions(raw)
    except SourcePositionsUnavailable as error:
        raise CompleteSourceMapUnavailable(str(error)) from error


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _need(condition, message):
    if not condition:
        raise CompleteSourceMapUnavailable(message)


def _escape(value):
    return str(value).replace("~", "~0").replace("/", "~1")


def _walk(value, path=""):
    """Enumerate admitted JSON fields, including actual keys and empty containers."""
    yield path, value
    if type(value) is dict:
        for key in sorted(value):
            yield from _walk(value[key], path + "/" + _escape(key))
    elif type(value) is list:
        for index, item in enumerate(value):
            yield from _walk(item, path + "/" + str(index))


def _json_kind(value):
    return {dict: "object", list: "array", str: "string",
            int: "number", float: "number", bool: "boolean", type(None): "null"}[type(value)]


def _span(row):
    return {key: row[key] for key in _COORDINATES}


def _semantic_id(domain, path):
    return domain + ":" + path


def _token_id(path, *, key=False):
    return ("source-key:" if key else "source-token:") + path


class _Graph:
    def __init__(self):
        self.nodes = []
        self.by_id = {}
        self.bytes = 0
        self.edges = 0

    def add(self, row):
        _need(type(row) is dict and type(row.get("id")) is str,
              "a source-map record needs an explicit identity")
        _need(row["id"] not in self.by_id, "repeated source-map identity")
        size = len(_wire(row))
        _need(len(self.nodes) < MAX_MAP_RECORDS and self.bytes + size + 1 <= MAX_MAP_BYTES,
              "complete source map exceeds its finite metadata budget")
        self.by_id[row["id"]] = row
        self.nodes.append(row)
        self.bytes += size + 1
        return row["id"]

    def relation(self, name, source, target, **details):
        identifier = "relation:" + str(self.edges)
        self.edges += 1
        return self.add({"id": identifier, "kind": "relation", "domain": "relation",
                         "relation": name, "from": source, "to": target, **details})

    def close(self):
        for row in self.nodes:
            if row["kind"] == "relation":
                _need(row["from"] in self.by_id and row["to"] in self.by_id,
                      "source-map relation has a foreign endpoint")
            for field in ("at", "edge", "call", "contract_id", "argument_id", "loan_contract_id",
                          "use_id", "source_id", "origin_id", "token_id", "function_id", "block_id", "interface_id",
                          "instruction_id", "source_token_id"):
                if field in row:
                    _need(row[field] in self.by_id, "source-map reference has a foreign endpoint")
            for field in ("operand_definition_ids", "result_definition_ids"):
                _need(all(value in self.by_id for value in row.get(field, ())),
                      "source-map resource step has a foreign definition")


class _CompleteCapture(_ElaborationOriginCapture):
    """Frozen value bindings from actual append sites, including zero-op aliases."""

    def __init__(self, document, canonical, original):
        super().__init__(document, canonical, original)
        self.value_bindings = {}
        self.actual_functions = {}
        self.result_bindings = {}

    def values(self, source, field, declared, environment):
        path = self._path(source)
        for index, (name, typ) in enumerate(declared):
            value = environment.get(name)
            # Do not replace a later original semantic refusal with optional
            # metadata checking. Complete-map closure checks these observations
            # only after the original full primitive admission has succeeded.
            self.value_bindings[path + "/" + field + "/" + str(index)] = {
                "name": name,
                "flat_types": tuple(typ.flat),
                "flat_names": None if value is None else tuple(value.names),
            }

    def signature(self, source, parameters, returns):
        self.result_bindings[self._path(source)] = tuple(tuple(typ.flat) for typ in returns)

    def function(self, source, lowered):
        super().function(source, lowered)
        self.actual_functions[self._path(source)] = {
            "name": lowered["name"], "entry": lowered["entry"],
        }

    def document(self, checked, lowered, implementation):
        from .hia_composite_origin import CompositeOriginRejected, _implementation, _require
        try:
            return super().document(checked, lowered, implementation)
        except CompositeOriginRejected as error:
            if (type(error) is not CompositeOriginRejected
                    or error.code != "E_HIA_COMPOSITE_ORIGIN" or error.phase != "source_origin"
                    or str(error) != (
                        "E_HIA_COMPOSITE_ORIGIN: composite origin exceeds its finite byte budget")):
                raise
            # Only this optional origin inventory budget is unavailable.
            # Preserve the original source and implementation closure checks
            # which would otherwise follow the successful document return.
            self.unchanged()
            _require(_implementation() == implementation,
                     "origin implementation changed during generation")
            raise CompleteSourceMapUnavailable(str(error)) from error

    def _locate_refusal(self, error):
        """Attach only actual source paths/observed related values to a refusal."""
        try:
            positions = _source_positions(self.original)
            context = error.location if type(error.location) is dict else {}
            origin = context.get("composite_origin", {})
            primary = list(origin.get("source_paths", ()))
            related = list(origin.get("related_source_paths", ()))
            selected_function = context.get("function")
            function_paths = {
                path for path, row in self.actual_functions.items()
                if row["name"] == selected_function
            }
            if not function_paths and self.current is not None:
                path = self.current[0]
                if path.startswith("/functions/"):
                    function_paths = {"/".join(path.split("/")[:3])}
            for path, row in self.value_bindings.items():
                function_path = "/".join(path.split("/")[:3])
                names = row["flat_names"] or ()
                if function_path in function_paths and (
                        row["name"] in error.related_values
                        or any(name in error.related_values for name in names)):
                    related.append(path + "/name")
            primary = list(dict.fromkeys(primary))
            related = list(dict.fromkeys(related))
            primary_spans = positions.spans(primary)
            related_spans = positions.spans(related)
            if len(primary_spans) == 1:
                error.source_span = _span(primary_spans[0])
                error.line = error.source_span["line"]
                error.column = error.source_span["column"]
            else:
                error.source_span = error.line = error.column = None
            error.related_locations = [
                {"path": row["path"], "span": _span(row)}
                for row in (primary_spans if len(primary_spans) != 1 else []) + related_spans
            ]
            error.source_mapping = {
                "status": "partial", "complete": False, "raw_diagnostic": True,
                "whole_core_admission_checked": False,
                "location_status": "located" if primary_spans or related_spans else "unlocated",
                "source_format": "core-json", "origin": "actual composite elaboration",
                "mapping_grants_admission": False,
            }
        except (ValueError, KeyError, TypeError, OverflowError, UnicodeError, RecursionError, OSError, RuntimeError):
            # The original error and its original structural origin survive.
            pass

    def elaboration_refusal(self, error):
        super().elaboration_refusal(error)
        self._locate_refusal(error)

    def primitive_refusal(self, error, lowered):
        super().primitive_refusal(error, lowered)
        self._locate_refusal(error)


def _json_tokens(graph, raw, document):
    return _positioned_json_tokens(graph, raw, document, _source_positions(raw))


def _positioned_json_tokens(graph, raw, document, positioned):
    """Index an owner-provided arena; this private helper grants no admission."""
    _need(positioned.wire == raw and _wire(positioned.value) == _wire(document),
          "source-position graph differs from the original admitted input")
    items = list(_walk(document))
    spans = positioned.spans([path for path, _ in items])
    _need(len(spans) == len(items)
          and all(row["path"] == path for (path, _), row in zip(items, spans)),
          "source-position value inventory is incomplete")
    for (path, value), row in zip(items, spans):
        graph.add({"id": _token_id(path), "kind": "token", "domain": "source",
                   "path": path, "role": "json_value", "value_kind": _json_kind(value),
                   "span": _span(row), "generated": False})
    keys = [path + "/" + _escape(key)
            for path, value in items if type(value) is dict for key in sorted(value)]
    key_spans = positioned.spans(keys, keys=True)
    _need(len(key_spans) == len(keys)
          and all(row["path"] == path for path, row in zip(keys, key_spans)),
          "source-position key inventory is incomplete")
    for row in key_spans:
        graph.add({"id": _token_id(row["path"], key=True), "kind": "token", "domain": "source",
                   "path": row["path"], "role": "json_key",
                   "span": _span(row), "generated": False})
    return positioned


class _SemanticIndex:
    """Index already-admitted structural identities, without checking semantics."""

    def __init__(self, graph, document, domain, locations=None):
        self.graph, self.document, self.domain = graph, document, domain
        self.locations = {} if locations is None else {row["path"]: row for row in locations}
        self.functions = {}
        self.blocks = {}
        self.definitions = {}
        self.parameters = {}
        self.formals = {}
        self.operations = []
        self.terminators = []
        self.uses = {}
        self._inventory()
        self._relations()

    def identifier(self, path):
        return _semantic_id(self.domain, path)

    def node(self, path, kind, *, token=None, **fields):
        row = {"id": self.identifier(path), "kind": kind, "domain": self.domain,
               "path": path, **fields}
        if self.domain == "source":
            location = self.locations.get(path)
            if location is not None:
                row["span"] = _span(location)
                row["coordinate_kind"] = (
                    "expansion_trigger" if location["kind"].startswith("expanded_") else "source"
                )
                if "origin_path" in location:
                    row["origin_id"] = self.identifier(location["origin_path"])
            token = path if token is None else token
            if _token_id(token) in self.graph.by_id:
                row["token_id"] = _token_id(token)
                if "span" not in row:
                    row["span"] = deepcopy(self.graph.by_id[row["token_id"]]["span"])
                    row["coordinate_kind"] = "source"
        return self.graph.add(row)

    def _inventory(self):
        self.node("", "program")
        self.node("/module", "module", name=self.document["module"])
        for fi, fn in enumerate(self.document["functions"]):
            fp = f"/functions/{fi}"
            self.functions[fn["name"]] = (fp, fn)
            self.node(fp, "function", token=fp + "/name", name=fn["name"])
            formals = []
            for pi, parameter in enumerate(fn["params"]):
                path = f"{fp}/params/{pi}"
                formals.append(self.node(
                    path, "parameter_declaration", token=path + "/name",
                    name=parameter["name"], declared_type=deepcopy(parameter["type"]),
                    function_id=self.identifier(fp), index=pi,
                ))
                self.formals[(fp, parameter["name"])] = self.identifier(path)
            for ri, typ in enumerate(fn["returns"]):
                self.node(f"{fp}/returns/{ri}", "result_declaration",
                          declared_type=deepcopy(typ), function_id=self.identifier(fp), index=ri)
            for ei, effect in enumerate(fn["effects"]):
                self.node(f"{fp}/effects/{ei}", "effect_declaration",
                          effect=effect, function_id=self.identifier(fp))
            for ri, origin in enumerate(fn.get("return_loans", ())):
                self.node(f"{fp}/return_loans/{ri}", "returned_loan_origin",
                          origin=deepcopy(origin), function_id=self.identifier(fp), index=ri)
            for bi, block in enumerate(fn["blocks"]):
                bp = f"{fp}/blocks/{bi}"
                self.blocks[(fp, block["id"])] = (bp, block)
                self.node(bp, "block", token=bp + "/id", name=block["id"],
                          function_id=self.identifier(fp))
                parameters = []
                for pi, parameter in enumerate(block["params"]):
                    path = f"{bp}/params/{pi}"
                    parameters.append(self._definition(path, parameter, fp, bp))
                self.parameters[bp] = parameters
                for oi, operation in enumerate(block["ops"]):
                    path = f"{bp}/ops/{oi}"
                    self.node(path, "instruction", token=path + "/op",
                              opcode=operation["op"], function_id=self.identifier(fp),
                              block_id=self.identifier(bp))
                    for vi, parameter in enumerate(operation["out"]):
                        self._definition(f"{path}/out/{vi}", parameter, fp, bp)
                    self.operations.append((path, operation, fp, bp))
                path = bp + "/term"
                self.node(path, "terminator", token=path + "/op", opcode=block["term"]["op"],
                          function_id=self.identifier(fp), block_id=self.identifier(bp))
                self.terminators.append((path, block["term"], fp, bp))
        for ti, definition in enumerate(self.document.get("types", ())):
            path = f"/types/{ti}"
            if type(definition) is dict and type(definition.get("name")) is str:
                self.node(path, "type_declaration", token=path + "/name", name=definition["name"])

    def _definition(self, path, parameter, fp, bp):
        identifier = self.node(
            path, "value_definition", token=path + "/name", name=parameter["name"],
            declared_type=deepcopy(parameter["type"]), function_id=self.identifier(fp),
            block_id=self.identifier(bp),
        )
        key = (fp, bp, parameter["name"])
        _need(key not in self.definitions, "admitted value has repeated identity")
        self.definitions[key] = identifier
        return identifier

    def use(self, path, name, fp, bp):
        key = (fp, bp, name)
        _need(key in self.definitions, "admitted use has no local definition")
        identifier = self.node(path, "value_use", name=name,
                               function_id=self.identifier(fp), block_id=self.identifier(bp))
        self.uses[path] = self.definitions[key]
        self.graph.relation("definition_use", identifier, self.definitions[key])
        return identifier

    def function_reference(self, path, name, *, at=None):
        _need(name in self.functions, "admitted function reference has no definition")
        target = self.functions[name][0]
        identifier = self.node(path, "function_reference", name=name)
        self.graph.relation("function_reference", identifier, self.identifier(target),
                            **({"at": at} if at is not None else {}))
        return identifier

    def block_reference(self, path, name, fp, *, at=None):
        _need((fp, name) in self.blocks, "admitted block reference has no definition")
        target = self.blocks[(fp, name)][0]
        identifier = self.node(path, "block_reference", name=name,
                               function_id=self.identifier(fp))
        self.graph.relation("block_reference", identifier, self.identifier(target),
                            **({"at": at} if at is not None else {}))
        return target

    def _edge(self, path, edge, fp, bp, *, match_value=None):
        target = self.block_reference(path + "/target", edge["target"], fp,
                                      at=self.identifier(bp + "/term"))
        arguments = [
            self.use(path + "/args/" + str(ai), name, fp, bp)
            for ai, name in enumerate(edge["args"])
        ]
        parameters = self.parameters[target]
        offset = len(parameters) - len(arguments)
        _need(offset >= 0 and (match_value is not None or offset == 0),
              "admitted edge parameters differ from their source arguments")
        for ai, value in enumerate(arguments):
            self.graph.relation("edge_argument", value, parameters[offset + ai],
                                edge=self.identifier(path + "/target"), parameter_index=offset + ai)
        for pi in range(offset):
            self.graph.relation("match_payload", match_value, parameters[pi],
                                edge=self.identifier(path + "/target"), parameter_index=pi)

    def _relations(self):
        for fp, fn in self.functions.values():
            target = self.block_reference(fp + "/entry", fn["entry"], fp)
            for pi, parameter in enumerate(fn["params"]):
                self.graph.relation("signature_parameter",
                    self.identifier(f"{fp}/params/{pi}"), self.parameters[target][pi])
            for ri, origin in enumerate(fn.get("return_loans", ())):
                formal = origin if type(origin) is str else origin.get("param") if type(origin) is dict else None
                if formal is not None:
                    _need((fp, formal) in self.formals, "admitted returned loan has no formal origin")
                    self.graph.relation("returned_loan_origin",
                        self.identifier(f"{fp}/return_loans/{ri}"), self.formals[(fp, formal)],
                        field_path=deepcopy(origin.get("fields", [])) if type(origin) is dict else [])
        for ei, name in enumerate(self.document.get("exports", ())):
            self.function_reference(f"/exports/{ei}", name)
        for ti, definition in enumerate(self.document.get("types", ())):
            if type(definition) is dict and definition.get("kind") == "task":
                for field in ("poll", "cancel"):
                    self.function_reference(f"/types/{ti}/{field}", definition[field])
        for path, operation, fp, bp in self.operations:
            arguments = [self.use(path + "/args/" + str(ai), name, fp, bp)
                         for ai, name in enumerate(operation["args"])]
            outputs = [self.identifier(path + "/out/" + str(oi))
                       for oi in range(len(operation["out"]))]
            if operation["op"] == "call":
                callee_name = operation["attrs"]["function"]
                self.function_reference(path + "/attrs/function", callee_name, at=self.identifier(path))
                callee_path, callee = self.functions[callee_name]
                for ai, argument in enumerate(arguments):
                    self.graph.relation("call_argument", argument,
                        self.identifier(f"{callee_path}/params/{ai}"), call=self.identifier(path))
                # Primitive returned-loan declarations name an exact argument.
                # Composite aggregate field projections are instead joined
                # through observed flattened components and the admitted Core.
                if self.domain == "core":
                    for oi, origin in enumerate(callee.get("return_loans", ())):
                        if origin is None:
                            continue
                        ai = next(i for i, p in enumerate(callee["params"]) if p["name"] == origin)
                        self.graph.relation("call_returned_loan", outputs[oi],
                            self.uses[path + "/args/" + str(ai)], call=self.identifier(path),
                            argument_id=arguments[ai],
                            contract_id=self.identifier(f"{callee_path}/return_loans/{oi}"))
            if self.domain == "core":
                from .hia_opcodes import OPCODES
                spec = OPCODES[operation["op"]]
                transition = spec.resource_transition
                if transition != "none":
                    self.graph.add({
                        "id": "core-resource:" + path, "domain": "core", "kind": "resource_transition",
                        "path": path, "instruction_id": self.identifier(path),
                        "transition": transition, "declared_effects": list(spec.effects),
                        "operand_definition_ids": [self.uses[path + "/args/" + str(i)]
                                                   for i in range(len(arguments))],
                        "result_definition_ids": outputs,
                    })
                if transition in {"borrow", "chain_borrow"}:
                    self.graph.relation("loan_parent", outputs[0], self.uses[path + "/args/0"],
                                        at=self.identifier(path), use_id=arguments[0])
                elif transition == "end_loan":
                    self.graph.relation("loan_end", arguments[0], self.uses[path + "/args/0"],
                                        at=self.identifier(path))
        for path, term, fp, bp in self.terminators:
            if term["op"] == "ret":
                fn = self.document["functions"][int(fp.rsplit("/", 1)[1])]
                for ri, name in enumerate(term["values"]):
                    use = self.use(path + "/values/" + str(ri), name, fp, bp)
                    self.graph.relation("function_result", use, self.identifier(f"{fp}/returns/{ri}"),
                                        at=self.identifier(path),
                                        **({"loan_contract_id": self.identifier(f"{fp}/return_loans/{ri}")}
                                           if "return_loans" in fn else {}))
            elif term["op"] == "jump":
                self._edge(path, term, fp, bp)
            elif term["op"] == "branch":
                self.use(path + "/cond", term["cond"], fp, bp)
                for arm in ("then", "else"):
                    self._edge(path + "/" + arm, term[arm], fp, bp)
            elif term["op"] == "match":
                value = self.use(path + "/value", term["value"], fp, bp)
                for ci, case in enumerate(term["cases"]):
                    case_path = path + "/cases/" + str(ci)
                    self.node(case_path, "match_case", token=case_path + "/variant",
                              variant=case["variant"])
                    self._edge(case_path, case, fp, bp, match_value=value)
            else:
                _need(term["op"] == "trap", "unknown admitted terminator")
        if self.domain == "source":
            for row in tuple(self.graph.nodes):
                if row.get("domain") == "source" and "origin_id" in row:
                    self.graph.relation("surface_expansion", row["id"], row["origin_id"],
                                        reason="explicit_entry_parameter_shorthand")


def _lookup(document, path):
    value = document
    if path:
        for part in path[1:].split("/"):
            part = part.replace("~1", "/").replace("~0", "~")
            value = value[int(part)] if type(value) is list else value[part]
    return value


def _assembly_tokens(graph, raw, document, locations, token_locations):
    from .hia_json_source_positions_native import add_source_coordinates
    tokens = {}
    for row in token_locations:
        key = (row["path"], False)
        _need(key not in tokens, "parser repeated an assembly token identity")
        tokens[key] = {
            "path": row["path"], "role": row["role"], **_span(row), "generated": False,
        }
    expansions = []
    attribute_rows = {row["path"]: row for row in locations if row["kind"] == "attributes"}
    for row in token_locations:
        if row["role"] == "attribute_json":
            previous = attribute_rows.get(row["path"])
            _need(previous is None or _span(previous) == _span(row),
                  "parser attribute spans disagree")
            attribute_rows[row["path"]] = {**row, "kind": "attributes"}
    for row in list(attribute_rows.values()) + [
            row for row in locations if row["kind"] == "expanded_attributes"]:
        if row["kind"] == "attributes":
            fragment = raw[row["byte_start"]:row["byte_end"]]
            positioned = _source_positions(fragment)
            expected = _lookup(document, row["path"])
            _need(positioned.wire == fragment and _wire(positioned.value) == _wire(expected),
                  "attribute token bytes differ from the parser's admitted attributes")
            items = list(_walk(positioned.value))
            for (path, value), point in zip(items, positioned.spans([p for p, _ in items])):
                full_path = row["path"] + path
                tokens[(full_path, False)] = {
                    "path": full_path, "role": "json_value", "value_kind": _json_kind(value),
                    "byte_start": row["byte_start"] + point["byte_start"],
                    "byte_end": row["byte_start"] + point["byte_end"], "generated": False,
                }
            keys = [path + "/" + _escape(key)
                    for path, value in items if type(value) is dict for key in sorted(value)]
            for point in positioned.spans(keys, keys=True):
                full_path = row["path"] + point["path"]
                tokens[(full_path, True)] = {
                    "path": full_path, "role": "json_key",
                    "byte_start": row["byte_start"] + point["byte_start"],
                    "byte_end": row["byte_start"] + point["byte_end"], "generated": False,
                }
        elif row["kind"] == "expanded_attributes":
            operation_path = row["path"].rsplit("/attrs", 1)[0]
            operation = _lookup(document, operation_path)
            field = "value" if operation["op"] == "const" else "function"
            _need(operation["op"] in {"const", "call"} and set(operation["attrs"]) == {field},
                  "unknown parser attribute expansion")
            path = row["path"] + "/" + field
            if field == "value":
                fragment = raw[row["byte_start"]:row["byte_end"]]
                positioned = _source_positions(fragment)
                _need(_wire(positioned.value) == _wire(operation["attrs"][field]),
                      "typed constant token differs from its actual parser expansion")
                tokens[(path, False)] = {
                    "path": path, "role": "literal", **_span(row), "generated": False,
                }
            _need((path, False) in tokens, "surface expansion lacks its actual source token")
            expansions.append((operation_path, row, path, operation["op"]))
    rows = list(tokens.values())
    for row in rows:
        _need(type(row["byte_start"]) is int and type(row["byte_end"]) is int
              and 0 <= row["byte_start"] <= row["byte_end"] <= len(raw),
              "parser token is outside original source bytes")
        raw[row["byte_start"]:row["byte_end"]].decode("utf-8", "strict")
    before = [{key: row.get(key) for key in _COORDINATES} for row in rows]
    add_source_coordinates(raw, rows)
    for old, row in zip(before, rows):
        _need(all(old[key] is None or old[key] == row[key] for key in _COORDINATES),
              "parser coordinates differ from original UTF-8/CRLF coordinates")
    for (path, key), row in tokens.items():
        graph.add({"id": _token_id(path, key=key), "kind": "token", "domain": "source",
                   "path": path, "role": row["role"], "span": _span(row), "generated": False,
                   **({"value_kind": row["value_kind"]} if "value_kind" in row else {})})
    for operation_path, row, field_path, opcode in expansions:
        identifier = "source-expansion:" + row["path"]
        graph.add({
            "id": identifier, "kind": "surface_expansion", "domain": "source",
            "path": row["path"], "span": _span(row),
            "rule": "typed_" + opcode, "generated_fields": ["attrs"],
            "source_token_id": _token_id(field_path),
        })
        graph.relation("surface_expansion", _semantic_id("core", operation_path), identifier,
                       reason="actual_parser_attribute_construction")


def _join_direct(graph):
    for row in tuple(graph.nodes):
        if row["domain"] == "core":
            target = _semantic_id("source", row["path"])
            _need(target in graph.by_id, "primitive Core node has no original semantic identity")
            graph.relation("expansion_origin", row["id"], target,
                           synthetic=False, reason="same_admitted_primitive_identity")


def _join_composite(graph, source, core, origin, capture):
    structural = {row["primitive_path"]: row for row in origin["nodes"]}
    for row in origin["source_operations"]:
        path = row["source_path"]
        graph.add({
            "id": "operation-expansion:" + path, "kind": "operation_expansion", "domain": "source",
            "path": path, "source_id": source.identifier(path), "status": row["status"],
            "primitive_operation_count": len(row["primitive_paths"]), "complete": True,
        })
        for primitive_path in row["primitive_paths"]:
            graph.relation("source_operation_expansion",
                           source.identifier(path), core.identifier(primitive_path))
    functions_by_name = {row["name"]: path for path, row in capture.actual_functions.items()}
    for row in tuple(graph.nodes):
        if row["domain"] != "core":
            continue
        path = row["path"]
        if path in {"", "/module"}:
            graph.relation("expansion_origin", row["id"], source.identifier(path),
                           synthetic=False, reason="unchanged_composite_module")
            continue
        if path.startswith("/exports/"):
            name = core.document["exports"][int(path.rsplit("/", 1)[1])]
            _need(name in functions_by_name, "generated export has no observed source function")
            graph.relation("expansion_origin", row["id"], source.identifier(functions_by_name[name]),
                           synthetic=True, reason="actual_scalar_export_selection")
            continue
        parent = path
        while parent not in structural and parent:
            parent = parent.rpartition("/")[0]
        _need(parent in structural, "primitive node has no actual structural expansion event")
        event = structural[parent]
        for field, role in (("source_paths", "source"), ("related_source_paths", "trigger")):
            for target in event[field]:
                _need(source.identifier(target) in graph.by_id, "expansion event names a foreign source")
                graph.relation("expansion_origin", row["id"], source.identifier(target),
                               synthetic=event["synthetic"], reason=event["reason"],
                               origin_role=role, observed_primitive_path=event["primitive_path"])
    by_value = {}
    for (fp, bp, name), identifier in core.definitions.items():
        _need((fp, name) not in by_value, "admitted primitive SSA identity is repeated")
        by_value[(fp, name)] = identifier
    for path, binding in capture.value_bindings.items():
        fp = "/".join(path.split("/")[:3])
        _need(fp in capture.actual_functions and source.identifier(path) in graph.by_id,
              "observed value has no original semantic definition")
        name = capture.actual_functions[fp]["name"]
        _need(name in core.functions, "observed function is missing from admitted Core")
        core_fp = core.functions[name][0]
        names, types = binding["flat_names"], binding["flat_types"]
        _need(names is not None and len(names) == len(types), "observed flattened value is incomplete")
        graph.add({"id": "components:" + path, "kind": "elaborated_value", "domain": "source",
                   "path": path, "source_id": source.identifier(path),
                   "component_count": len(names), "complete": True})
        for index, (value, typ) in enumerate(zip(names, types)):
            _need((core_fp, value) in by_value, "observed component has no admitted primitive definition")
            target = by_value[(core_fp, value)]
            _need(graph.by_id[target]["declared_type"] == typ,
                  "observed component type differs from admitted primitive type")
            graph.relation("elaborated_component", source.identifier(path), target,
                           component_index=index, component_type=typ)
    for fp, observed in capture.actual_functions.items():
        core_fp, lowered = core.functions[observed["name"]]
        source_fn = _lookup(capture.source, fp)
        entry_path = source.blocks[(fp, source_fn["entry"])][0]
        for pi, parameter in enumerate(source_fn["params"]):
            binding = capture.value_bindings[f"{entry_path}/params/{pi}"]
            for index, (name, typ) in enumerate(zip(binding["flat_names"], binding["flat_types"])):
                _need((core_fp, name) in core.formals,
                      "observed signature component has no admitted primitive formal")
                graph.relation("elaborated_component", source.identifier(f"{fp}/params/{pi}"),
                               core.formals[(core_fp, name)], component_index=index, component_type=typ)
        offset = 0
        for ri, types in enumerate(capture.result_bindings[fp]):
            _need(list(types) == lowered["returns"][offset:offset + len(types)],
                  "observed result components differ from admitted primitive results")
            for index, typ in enumerate(types):
                ci = offset + index
                graph.relation("elaborated_component", source.identifier(f"{fp}/returns/{ri}"),
                               core.identifier(f"{core_fp}/returns/{ci}"),
                               component_index=index, component_type=typ)
                if "return_loans" in source_fn:
                    graph.relation("expanded_loan_contract",
                        core.identifier(f"{core_fp}/return_loans/{ci}"),
                        source.identifier(f"{fp}/return_loans/{ri}"),
                        component_index=index)
            offset += len(types)
        _need(offset == len(lowered["returns"]), "observed result inventory is incomplete")


def verify_source_with_map(raw, *, source_format="core-json", source_name="<memory>"):
    """Admit original bytes and return a complete, separate provenance graph."""
    require_hosted_source_map()
    if type(raw) is not bytes:
        raise TypeError("original immutable UTF-8 bytes are required for a complete source map")
    if source_format not in SOURCE_FORMATS:
        raise ValueError("unknown explicit complete source-map format")
    source_name = _source_name(source_name)
    graph = _Graph()
    capture = origin = None
    locations = None
    if source_format == "core-json":
        try:
            document, canonical = _decode(raw)
        except HIAProgramRejected as error:
            from .hia_diagnostics import bind_core_diagnostic
            bind_core_diagnostic(error, raw, source_name)
            raise
        if (type(document) is dict and type(document.get("schema")) is str
                and document["schema"] in COMPOSITE_SCHEMAS):
            try:
                checked, origin, capture = _verify_composite_with_capture(raw, _CompleteCapture)
            except HIAProgramRejected as error:
                error.source_name = source_name
                raise
            document = capture.source
        else:
            from .hia_core_api import verify_core
            checked = verify_core(raw, source_name=source_name)
            _need(checked.structured_bytes is None and checked.canonical_bytes == canonical,
                  "primitive source differs from its whole-program admission")
        _json_tokens(graph, raw, document)
    else:
        from .hia_agent_assembly import (
            _source, _parse_assembly_document, _admit_assembly_document, declared_assembly_header,
            HIAAssemblyRejected,
        )
        from .hia_diagnostics import bind_assembly_diagnostic
        locations, tokens = [], []
        try:
            original, _ = _source(raw)
            if declared_assembly_header(original) != source_format:
                raise HIAAssemblyRejected("declared source-map format differs from the original header",
                                          "E_HIA_ASSEMBLY_FORMAT")
            document = _parse_assembly_document(original, locations=locations, token_locations=tokens)
            checked = _admit_assembly_document(document, original, locations, source_name=source_name)
        except HIAAssemblyRejected as error:
            if getattr(error, "source_name", None) is None:
                bind_assembly_diagnostic(error, raw, source_name, locations=locations)
            raise
        _need(checked.structured_bytes is None and checked.canonical_bytes == _wire(document),
              "assembly parser output differs from its whole-program admission")
        _assembly_tokens(graph, raw, document, locations, tokens)
        from .hia_json_source_positions_native import add_source_coordinates
        root = {"path": "", "kind": "program", "byte_start": 0, "byte_end": len(raw)}
        add_source_coordinates(raw, [root])
        locations.append(root)
    source = _SemanticIndex(graph, document, "source", locations)
    core = _SemanticIndex(graph, checked.as_dict(), "core")
    if capture is None:
        _join_direct(graph)
    else:
        _join_composite(graph, source, core, origin, capture)
    graph.close()
    require_hosted_source_map()
    counts = {}
    for row in graph.nodes:
        key = row["domain"] + ":" + row["kind"]
        counts[key] = counts.get(key, 0) + 1
    result = {
        "schema": SCHEMA, "source_format": source_format, "source_name": source_name,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "input_schema": document["schema"], "core_schema": core.document["schema"],
        "canonical_input_sha256": checked.input_sha256, "core_sha256": checked.sha256,
        "columns": "one-based Unicode code points; exclusive end; CRLF is one newline",
        "byte_offsets": "zero-based original UTF-8; exclusive end",
        "identity_scope": "source_sha256 and core_sha256; paths never identify another input",
        "token_inventory": (
            "all JSON value and object-key tokens" if source_format == "core-json"
            else "all parser semantic tokens and explicit attribute JSON tokens; trivia retained in source bytes"
        ),
        "inventory": counts, "complete": True,
        "whole_core_admission_checked": True, "canonical_core_changed": False,
        "source_bytes_preserved": True, "mapping_grants_admission": False,
        "mapping_grants_execution": False, "machine_locations": False,
        "nodes": graph.nodes,
    }
    if origin is not None:
        result["elaboration_origin"] = {
            "schema": origin["schema"],
            "implementation_sha256": origin["elaboration_implementation_sha256"],
            "complete_structural_inventory": origin["complete_structural_inventory"],
        }
    _need(len(_wire(result)) <= MAX_MAP_BYTES, "complete source map exceeds its finite byte budget")
    return checked, result


def validate_complete_source_map(raw, mapping, *, source_format="core-json", source_name="<memory>"):
    """Rebuild from original source and actual admission; never trust a sidecar."""
    checked, actual = verify_source_with_map(raw, source_format=source_format, source_name=source_name)
    if type(mapping) is not dict:
        raise TypeError("a complete source-map object is required")
    _need(_wire(mapping) == _wire(actual), "complete source map differs from actual source/admission")
    return checked, deepcopy(actual)
