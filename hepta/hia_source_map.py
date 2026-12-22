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
