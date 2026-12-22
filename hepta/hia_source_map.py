"""Exact source spans produced by the assembly parser, separate from Core bytes."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json


def _source_name(value):
    if type(value) is not str or not value or len(value) > 4096 or any(ord(c) < 32 for c in value):
        raise ValueError("source_name must be a nonempty bounded display name without controls")
    return value


def source_map_document(raw, source_name, core_sha256, locations):
    return {"schema": "hepta.hia.assembly-source-map.v1",
        "source_name": _source_name(source_name),
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "core_sha256": core_sha256,
        "columns": "one-based Unicode code points; exclusive end",
        "byte_offsets": "zero-based UTF-8; exclusive end; original CRLF preserved",
        "nodes": deepcopy(locations), "mapping_grants_admission": False}


def locate_diagnostic(error, locations, source_name):
    """Use checker-provided structural context; never guess from error text."""
    context = getattr(error, "location", None)
    if not context:
        return {}
    function_locations = [row for row in locations if row.get("function") == context.get("function")]
    if "function_index" in context:
        function_path = "/functions/" + str(context["function_index"])
        function_locations = [row for row in function_locations
                              if row["path"] == function_path or row["path"].startswith(function_path + "/")]
    matching = function_locations
    if "block" in context:
        matching = [row for row in matching if row.get("block") == context["block"]]
    kind = context.get("kind")
    definition_prefix = None
    structural_path = context.get("path")
    previous_path = context.get("previous_path")
    if "relative_path" in context and "function_index" in context:
        prefix = "/functions/" + str(context["function_index"])
        structural_path = prefix + context["relative_path"]
        if "previous_relative_path" in context:
            previous_path = prefix + context["previous_relative_path"]
    if structural_path is not None:
        structural_kind = {"duplicate_definition": "value_definition",
                           "duplicate_function": "function", "duplicate_block": "block"}.get(kind, kind)
        kinds = {structural_kind}
        if structural_kind == "value_definition":
            kinds.add("expanded_value_definition")
        candidates = [row for row in locations if row["path"] == structural_path and row["kind"] in kinds]
    elif kind == "duplicate_definition" and "definition_list" in context and "function_index" in context:
        definition_prefix = "/functions/" + str(context["function_index"]) + context["definition_list"] + "/"
        path = definition_prefix + str(context["definition_index"])
        candidates = [row for row in matching if row["kind"] == "value_definition" and row["path"] == path]
    elif kind == "duplicate_definition":
        # The checker stops at the first repeated SSA definition. A later
        # third definition must not move that refusal forward in the source.
        # Function parameters describe the entry signature, not an additional
        # block definition; (*) does introduce the corresponding block values.
        # Use structural function paths so a repeated function spelling cannot
        # join two independent definition inventories.
        seen_functions, candidates = set(), []
        for row in function_locations:
            if (row["kind"] not in {"value_definition", "expanded_value_definition"}
                    or row.get("function") != context.get("function")
                    or row.get("value") != context.get("value")):
                continue
            function_path, separator, _ = row["path"].partition("/blocks/")
            if not separator:
                continue
            if function_path in seen_functions and row.get("block") == context.get("block"):
                candidates = [row]
                break
            seen_functions.add(function_path)
    elif kind == "instruction":
        suffix = "/ops/" + str(context["operation"])
        candidates = [row for row in matching if row["kind"] == kind and row["path"].endswith(suffix)]
    elif kind == "duplicate_function":
        candidates = [row for row in matching if row["kind"] == "function"]
    elif kind == "duplicate_block" and "function_index" in context:
        path = "/functions/" + str(context["function_index"]) + "/blocks/" + str(context["block_index"])
        candidates = [row for row in matching if row["kind"] == "block" and row["path"] == path]
    else:
        candidates = [row for row in matching if row["kind"] == kind]
    if not candidates:
        return {"core_location": deepcopy(context)}
    primary = candidates[0]
    related_names = set(getattr(error, "related_values", ()))
    related_locations = function_locations
    related_kinds = {"value_definition"}
    if kind == "duplicate_definition" and definition_prefix is None and structural_path is None:
        function_path = primary["path"].split("/blocks/", 1)[0] + "/"
        related_locations = [row for row in locations[:locations.index(primary)]
                             if row["path"].startswith(function_path)]
        related_kinds.add("expanded_value_definition")
    related = [deepcopy(row) for row in related_locations
               if row["kind"] in related_kinds and row.get("value") in related_names
               and row.get("function") == context.get("function") and row != primary]
    if previous_path is not None and structural_path is not None:
        related = [deepcopy(row) for row in locations
                   if row["path"] == previous_path and row["kind"] in kinds]
    elif structural_path is not None:
        pass
    elif definition_prefix is not None:
        previous_path = definition_prefix + str(context["previous_definition_index"])
        related = [deepcopy(row) for row in function_locations
                   if row["kind"] == "value_definition" and row["path"] == previous_path]
    elif kind == "duplicate_function":
        previous_path = "/functions/" + str(context["previous_function_index"])
        related = [deepcopy(row) for row in locations
                   if row["kind"] == "function" and row["path"] == previous_path
                   and row.get("function") == context.get("function")]
    elif kind == "duplicate_block" and "function_index" in context:
        previous_path = "/functions/" + str(context["function_index"]) + "/blocks/" + str(context["previous_block_index"])
        related = [deepcopy(row) for row in function_locations
                   if row["kind"] == "block" and row["path"] == previous_path]
    return {"source_name": _source_name(source_name), "line": primary["line"],
            "column": primary["column"], "span": deepcopy(primary),
            "related": related, "core_location": deepcopy(context)}


def publish_source_map(store, mapping):
    """Publish all spans with the complete JSON page inside its byte budget."""
    pages, nodes = [], []
    limit = 256 * 1024
    schemas = {'hepta.hia.assembly-source-map.v1': 'hepta.hia.assembly-source-map',
               'hepta.hia.core-source-map.v1': 'hepta.hia.core-source-map',
               'hepta.hia.module-source-map.v1': 'hepta.hia.module-source-map'}
    if mapping.get('schema') not in schemas:
        raise ValueError('unknown source-map schema')
    schema = schemas[mapping['schema']]

    def document(rows):
        return {"schema": schema + "-page.v1",
                "source_sha256": mapping["source_sha256"],
                "core_sha256": mapping["core_sha256"], "nodes": rows}

    def wire_size(value):
        # Source positions contain only JSON strings, integers and booleans.
        # This is the same compact UTF-8 representation as AgentStore.json.
        return len(json.dumps(value, ensure_ascii=False, sort_keys=True,
                              separators=(",", ":"), allow_nan=False).encode())

    overhead = wire_size(document([]))
    size = overhead

    def publish(rows):
        page = document(rows)
        if wire_size(page) > limit:
            raise ValueError("source-map page exceeds its bounded artifact size")
        return store.json(page, "source-map")

    for row in mapping["nodes"]:
        width = wire_size(row)
        if overhead + width > limit:
            raise ValueError("source-map row exceeds the bounded artifact page")
        if nodes and size + 1 + width > limit:
            pages.append(publish(nodes))
            nodes, size = [], overhead
        size += width + bool(nodes)
        nodes.append(row)
    if nodes:
        pages.append(publish(nodes))
    index = {key: deepcopy(value) for key, value in mapping.items() if key != "nodes"}
    index.update(schema=schema + "-index.v1", pages=pages,
                 node_count=len(mapping["nodes"]), complete=True)
    if wire_size(index) > limit:
        raise ValueError("source-map index exceeds its bounded artifact size")
    return store.json(index, "source-map")


def _normalization_node_inventory(document):
    """Semantic paths for the parser's spans; this constructs no positions."""
    expected, origins, expanded_attributes = {}, {}, set()

    def add(path, kind, context=None, value=None):
        row = {"path": path, "kind": kind, **(context or {})}
        if value is not None:
            row["value"] = value
        expected[path] = row

    def names(path, values, context, kind="value_use"):
        for index, value in enumerate(values):
            add(path + "/" + str(index), kind, context, value)

    add("/module", "module", value=document["module"])
    if "exports" in document:
        add("/exports", "exports")
    for function_index, function in enumerate(document["functions"]):
        function_path = "/functions/" + str(function_index)
        context = {"function": function["name"]}
        add(function_path, "function", context)
        names(function_path + "/params", [p["name"] for p in function["params"]],
              context, "value_definition")
        if "return_loans" in function:
            names(function_path + "/return_loans", function["return_loans"],
                  context, "returned_loan_origin")
        for block_index, block in enumerate(function["blocks"]):
            block_path = function_path + "/blocks/" + str(block_index)
            context = {"function": function["name"], "block": block["id"]}
            add(block_path, "block", context)
            names(block_path + "/params", [p["name"] for p in block["params"]],
                  context, "value_definition")
            if block["id"] == function["entry"]:
                for index, parameter in enumerate(block["params"]):
                    if (index < len(function["params"])
                            and parameter == function["params"][index]):
                        origins[block_path + "/params/" + str(index)] = (
                            function_path + "/params/" + str(index))
            for operation_index, operation in enumerate(block["ops"]):
                path = block_path + "/ops/" + str(operation_index)
                add(path, "instruction", context)
                names(path + "/out", [p["name"] for p in operation["out"]],
                      context, "value_definition")
                names(path + "/args", operation["args"], context)
                if operation["attrs"]:
                    add(path + "/attrs", "attributes", context)
                    if ((operation["op"] == "const"
                         and set(operation["attrs"]) == {"value"})
                            or (operation["op"] == "call"
                                and set(operation["attrs"]) == {"function"})):
                        expanded_attributes.add(path + "/attrs")
                if (operation["op"] == "call"
                        and type(operation["attrs"].get("function")) is str):
                    add(path + "/attrs/function", "function_reference", context,
                        operation["attrs"]["function"])
            path, term = block_path + "/term", block["term"]
            if term["op"] == "ret":
                names(path + "/values", term["values"], context)
            elif term["op"] == "jump":
                add(path + "/target", "block_reference", context, term["target"])
                names(path + "/args", term["args"], context)
            elif term["op"] == "branch":
                add(path + "/cond", "value_use", context, term["cond"])
                for arm in ("then", "else"):
                    add(path + "/" + arm + "/target", "block_reference", context,
                        term[arm]["target"])
                    names(path + "/" + arm + "/args", term[arm]["args"], context)
            add(path, "terminator", context)
    return expected, origins, expanded_attributes


def _normalization_parser_index(raw, mapping, core_sha256, expected, origins,
                                expanded_attributes, *, authoring):
    """Check complete parser-node identities and their original UTF-8 bounds."""
    fields = {"schema", "source_name", "source_sha256", "source_bytes",
              "core_sha256", "columns", "byte_offsets", "nodes",
              "mapping_grants_admission"}
    if (type(raw) is not bytes or type(mapping) is not dict or set(mapping) != fields
            or mapping["schema"] != "hepta.hia.assembly-source-map.v1"
            or mapping["source_sha256"] != sha256(raw).hexdigest()
            or type(mapping["source_bytes"]) is not int
            or mapping["source_bytes"] != len(raw)
            or mapping["core_sha256"] != core_sha256
            or mapping["mapping_grants_admission"] is not False
            or mapping["columns"] != "one-based Unicode code points; exclusive end"
            or mapping["byte_offsets"] != "zero-based UTF-8; exclusive end; original CRLF preserved"
            or type(mapping["nodes"]) is not list):
        raise ValueError("normalization parser map source/Core binding differs")
    _source_name(mapping["source_name"])
    lines, offsets, offset = raw.decode("utf-8").split("\n"), [], 0
    for line in lines:
        offsets.append(offset)
        offset += len(line.encode("utf-8")) + 1
    positions = {"line", "column", "end_line", "end_column", "byte_start", "byte_end"}
    rows = {}
    for row in mapping["nodes"]:
        if type(row) is not dict or type(row.get("path")) is not str:
            raise ValueError("normalization parser node is malformed")
        path = row["path"]
        if path in rows or path not in expected:
            raise ValueError("normalization parser path is duplicate or unexpected")
        semantic = expected[path]
        kind, extras = row.get("kind"), set()
        if kind == "expanded_value_definition":
            if not authoring or path not in origins or row.get("origin_path") != origins[path]:
                raise ValueError("normalization expanded formal origin differs")
            kind, extras = "value_definition", {"origin_path"}
        elif kind == "expanded_attributes":
            if not authoring or path not in expanded_attributes:
                raise ValueError("normalization attribute expansion differs")
            kind = "attributes"
        if (kind != semantic["kind"] or set(row) != set(semantic) | positions | extras
                or any(row[key] != value for key, value in semantic.items() if key != "kind")):
            raise ValueError("normalization parser node semantic identity differs")
        if any(type(row[key]) is not int for key in positions):
            raise ValueError("normalization parser span requires integer positions")
        number, begin, end = row["line"], row["column"] - 1, row["end_column"] - 1
        if number < 1 or number > len(lines) or row["end_line"] != number:
            raise ValueError("normalization parser line differs")
        line = lines[number - 1].removesuffix("\r")
        if not 0 <= begin < end <= len(line):
            raise ValueError("normalization parser columns differ")
        if (row["byte_start"] != offsets[number - 1] + len(line[:begin].encode("utf-8"))
                or row["byte_end"] != offsets[number - 1] + len(line[:end].encode("utf-8"))):
            raise ValueError("normalization parser UTF-8 byte positions differ")
        rows[path] = row
    if rows.keys() != expected.keys():
        raise ValueError("normalization parser is missing an admitted Core path")
    return rows


def _normalization_provenance_document(raw, canonical_raw, checked,
                                       source_mapping, canonical_mapping, *, authoring):
    """Join actual admitted parser maps; retained data grants no Core authority.

    Callers obtain both maps from assemble_program_with_map and compare both
    admitted Core byte strings before reaching this construction helper. This
    function checks their complete semantic node inventories and byte bounds;
    it never recovers positions by searching for a repeated value spelling.
    """
    expected, origins, expanded_attributes = _normalization_node_inventory(checked.as_dict())
    original = _normalization_parser_index(
        raw, source_mapping, checked.sha256, expected, origins, expanded_attributes,
        authoring=authoring)
    canonical = _normalization_parser_index(
        canonical_raw, canonical_mapping, checked.sha256, expected, origins,
        expanded_attributes, authoring=False)
    nodes = []
    for path, row in original.items():
        pair = {"path": path, "kind": expected[path]["kind"],
                "source": deepcopy(row), "canonical": deepcopy(canonical[path])}
        if row["kind"] == "expanded_value_definition":
            pair["source_origin"] = deepcopy(original[row["origin_path"]])
        nodes.append(pair)

    def digest(value):
        return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                 separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()

    return {"schema": "hepta.hia.assembly-normalization-provenance.v1",
            "source_name": source_mapping["source_name"],
            "canonical_source_name": canonical_mapping["source_name"],
            "source_sha256": source_mapping["source_sha256"], "source_bytes": len(raw),
            "canonical_source_sha256": canonical_mapping["source_sha256"],
            "canonical_source_bytes": len(canonical_raw), "core_sha256": checked.sha256,
            "source_map_sha256": digest(source_mapping),
            "canonical_source_map_sha256": digest(canonical_mapping),
            "columns": source_mapping["columns"], "byte_offsets": source_mapping["byte_offsets"],
            "basis": "exact structural paths from original and canonical parser maps",
            "nodes": nodes, "node_count": len(nodes), "complete": True,
            "mapping_grants_admission": False}
