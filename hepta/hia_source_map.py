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
    matching = [row for row in locations if row.get("function") == context.get("function")]
    if "block" in context:
        matching = [row for row in matching if row.get("block") == context["block"]]
    kind = context.get("kind")
    if kind == "duplicate_definition":
        candidates = [row for row in matching if row["kind"] == "value_definition"
                      and row.get("value") == context.get("value")]
    elif kind == "instruction":
        suffix = "/ops/" + str(context["operation"])
        candidates = [row for row in matching if row["kind"] == kind and row["path"].endswith(suffix)]
    else:
        candidates = [row for row in matching if row["kind"] == kind]
    if not candidates:
        return {"core_location": deepcopy(context)}
    primary = candidates[-1] if kind == "duplicate_definition" else candidates[0]
    related_names = set(getattr(error, "related_values", ()))
    related = [deepcopy(row) for row in locations
               if row["kind"] == "value_definition" and row.get("value") in related_names
               and row.get("function") == context.get("function") and row != primary]
    return {"source_name": _source_name(source_name), "line": primary["line"],
            "column": primary["column"], "span": deepcopy(primary),
            "related": related, "core_location": deepcopy(context)}


def publish_source_map(store, mapping):
    """Publish all spans with the complete JSON page inside its byte budget."""
    pages, nodes = [], []
    limit = 256 * 1024

    def document(rows):
        return {"schema": "hepta.hia.assembly-source-map-page.v1",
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
    index.update(schema="hepta.hia.assembly-source-map-index.v1", pages=pages,
                 node_count=len(mapping["nodes"]), complete=True)
    if wire_size(index) > limit:
        raise ValueError("source-map index exceeds its bounded artifact size")
    return store.json(index, "source-map")
