"""Retained source/object observations; no admission or execution authority."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
from .hia_agent_store import reject
from .hia_source_map import _machine_json_bytes, _machine_elf_text

ORIGIN_SCHEMA = "hepta.hia.agent.assembly-origin.v1"
BINDING_SCHEMA = "hepta.hia.agent.object-source-binding.v1"
ARTIFACT_SCHEMA = "hepta.hia.agent.object-source-map.v1"
MAPPING_SCHEMA = "hepta.hia.assembly-object-source-map.v1"


def require(condition, message):
    if not condition:
        reject("E_HIA_RECEIPT_BINDING", message, "codegen")


def _digest(document):
    return sha256(_machine_json_bytes(document)).hexdigest()


def mapping_digest(mapping):
    """Fingerprint the exact same-emission observation, before artifact wrapping."""
    return _digest(mapping)


def issue_origin(store, source, source_format, program, mapping, source_map,
                 installation, import_context):
    raw, _ = store.get(source)
    require(source_format in {"hia-asm.v1", "hia-asm.v2"}
            and mapping.get("source_sha256") == sha256(raw).hexdigest()
            and mapping.get("source_bytes") == len(raw)
            and mapping.get("source_name") == source["uri"]
            and mapping.get("core_sha256") == program.sha256
            and mapping.get("mapping_grants_admission") is False,
            "assembly origin differs from its admitted source and Core")
    document = {"schema": ORIGIN_SCHEMA, "source": source, "format": source_format,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "core_sha256": program.sha256, "canonical_core_bytes": len(program.canonical_bytes),
        "source_map": source_map, "source_map_sha256": _digest(mapping),
        "installation": installation, "import_context": import_context,
        "mapping_grants_admission": False, "execution_authority_granted": False}
    return store.json(document, "assembly-origin",
                      {"schema": ORIGIN_SCHEMA, "installation": installation})


def _original_mapping(store, document, check):
    check()
    index, _ = store.get_json(document["source_map"], kind="source-map")
    require(type(index) is dict
            and index.get("schema") == "hepta.hia.assembly-source-map-index.v1"
            and index.get("complete") is True and type(index.get("pages")) is list
            and type(index.get("node_count")) is int, "origin source-map index differs")
    nodes = []
    for ref in index["pages"]:
        check()
        page, _ = store.get_json(ref, kind="source-map")
        require(type(page) is dict
                and set(page) == {"schema", "source_sha256", "core_sha256", "nodes"}
                and page["schema"] == "hepta.hia.assembly-source-map-page.v1"
                and page["source_sha256"] == document["source_sha256"]
                and page["core_sha256"] == document["core_sha256"]
                and type(page["nodes"]) is list, "origin source-map page differs")
        nodes.extend(page["nodes"])
    require(len(nodes) == index["node_count"], "origin source-map inventory is incomplete")
    mapping = {key: deepcopy(value) for key, value in index.items()
               if key not in {"schema", "pages", "node_count", "complete"}}
    mapping.update(schema="hepta.hia.assembly-source-map.v1", nodes=nodes)
    require(_digest(mapping) == document["source_map_sha256"], "origin parser map changed")
    check()
    return mapping


def retained_origin(store, candidate, program, installation, check):
    """Read optional issued origin without changing either context or Core."""
    check()
    core, metadata = store.get(candidate)
    origin = {"reference": metadata.get("assembly_origin"),
              "import_context": metadata.get("context"), "current_installation": False}
    if "assembly_origin" not in metadata:
        return origin
    document, issuer = store.get_json(origin["reference"], kind="assembly-origin")
    fields = {"schema", "source", "format", "source_sha256", "source_bytes",
              "core_sha256", "canonical_core_bytes", "source_map", "source_map_sha256",
              "installation", "import_context", "mapping_grants_admission",
              "execution_authority_granted"}
    require(type(document) is dict and set(document) == fields
            and document["schema"] == ORIGIN_SCHEMA
            and issuer == {"schema": ORIGIN_SCHEMA, "installation": document["installation"]}
            and document["format"] in {"hia-asm.v1", "hia-asm.v2"}
            and core == program.canonical_bytes
            and document["core_sha256"] == program.sha256 == sha256(core).hexdigest()
            and type(document["canonical_core_bytes"]) is int
            and document["canonical_core_bytes"] == len(core)
            and document["import_context"] == origin["import_context"]
            and document["mapping_grants_admission"] is False
            and document["execution_authority_granted"] is False,
            "retained assembly origin differs from candidate Core or issuer")
    raw, _ = store.get(document["source"])
    from .hia_agent_assembly import declared_assembly_header
    require(document["source_sha256"] == sha256(raw).hexdigest()
            and type(document["source_bytes"]) is int and document["source_bytes"] == len(raw)
            and document["format"] == declared_assembly_header(raw), "retained source bytes differ")
    mapping = _original_mapping(store, document, check)
    require(mapping.get("source_sha256") == document["source_sha256"]
            and mapping.get("source_name") == document["source"]["uri"]
            and mapping.get("source_bytes") == len(raw)
            and mapping.get("core_sha256") == program.sha256
            and mapping.get("mapping_grants_admission") is False,
            "retained parser source binding differs")
    origin.update(document=document, source=raw, source_map=mapping,
                  current_installation=document["installation"] == installation)
    check()
    return origin


def unavailable(origin, emit_context, reason):
    return {"schema": BINDING_SCHEMA, "status": "unavailable", "reason": reason,
            "assembly_origin": origin["reference"], "import_context": origin["import_context"],
            "emit_context": emit_context, "mapping_grants_admission": False,
            "execution_authority_granted": False}


def _validate_mapping(mapping, origin, object_bytes, built, check):
    """Validate retained custody/ranges, not a semantic refinement theorem."""
    check()
    require(type(mapping) is dict and mapping.get("schema") == MAPPING_SCHEMA,
            "Agent object map must retain default v1")
    require(_digest(mapping) == built.get("object_source_map_sha256"),
            "object source/path association differs from the retained emission observation")
    for name in ("core_sha256", "input_sha256", "implementation_sha256",
                 "machine_plan_sha256", "object_sha256", "machine_text_sha256",
                 "machine_text_bytes", "target", "profile"):
        require(mapping.get(name) == built.get(name), "object map build identity differs: " + name)
    document = origin["document"]
    require(mapping.get("source_sha256") == document["source_sha256"]
            and mapping.get("source_name") == document["source"]["uri"]
            and mapping.get("source_map_sha256") == document["source_map_sha256"]
            and mapping.get("object_sha256") == sha256(object_bytes).hexdigest()
            and mapping.get("object_bytes") == len(object_bytes)
            and mapping.get("object_kind") == "ELF64 ET_REL"
            and mapping.get("operation_inventory_complete") is True
            and all(mapping.get(name) is False for name in
                    ("all_machine_bytes_mapped", "relocations_resolved",
                     "mapping_grants_admission", "backend_refinement_proved")),
            "object map source, bytes or authority differs")
    require(mapping.get("unmapped") == ["function prologues", "terminators", "alignment padding",
                                       "ABI wrappers", "trap stubs", "non-instruction source tokens"]
            and mapping.get("unsupported") == ["composite source origins", "module source origins",
                                               "shared-library offsets", "virtual addresses", "loaded addresses"],
            "object mapping scope was expanded")
    section = mapping.get("text_section")
    require(type(section) is dict and type(section.get("file_offset")) is int
            and type(section.get("bytes")) is int
            and 0 <= section["file_offset"] <= len(object_bytes)
            and 0 < section["bytes"] <= len(object_bytes) - section["file_offset"],
            "object map text section is outside the retained object")
    text = object_bytes[section["file_offset"]:section["file_offset"] + section["bytes"]]
    require(section == _machine_elf_text(object_bytes, text)
            and len(text) == mapping["machine_text_bytes"]
            and sha256(text).hexdigest() == mapping["machine_text_sha256"],
            "object mapping differs from actual ELF text")
    expected = {row["path"]: row for row in origin["source_map"]["nodes"]
                if row.get("kind") == "instruction"}
    nodes, seen, ranges = mapping.get("nodes"), set(), []
    require(type(nodes) is list and type(mapping.get("node_count")) is int
            and len(nodes) == mapping["node_count"] == len(expected),
            "object map operation inventory differs")
    for node in nodes:
        check()
        require(type(node) is dict and type(node.get("path")) is str, "object source node is malformed")
        path = node["path"]
        require(path in expected and path not in seen and node.get("kind") == "instruction"
                and node.get("source") == expected[path] and type(node.get("locations")) is list,
                "object source node differs from the original parser identity")
        seen.add(path)
        locations = node["locations"]
        require((node.get("status") == "no_code" and not locations)
                or (node.get("status") == "mapped" and len(locations) == 1),
                "object source node has an invented or missing range")
        for loc in locations:
            names = ("section_offset_start", "section_offset_end",
                     "object_file_offset_start", "object_file_offset_end")
            require(type(loc) is dict and all(type(loc.get(k)) is int for k in names)
                    and loc.get("domain") == "elf64-et-rel-text-section-and-object-file"
                    and loc.get("section_index") == section["index"] and loc.get("section_name") == ".text",
                    "object source range domain differs")
            start, end = loc["section_offset_start"], loc["section_offset_end"]
            require(0 <= start < end <= len(text)
                    and loc["object_file_offset_start"] == section["file_offset"] + start
                    and loc["object_file_offset_end"] == section["file_offset"] + end
                    and loc.get("bytes_sha256") == sha256(text[start:end]).hexdigest(),
                    "object source range differs from retained machine bytes")
            ranges.append((start, end))
    order = mapping.get("emission_order")
    require(type(order) is list and len(order) == len(expected)
            and all(type(path) is str for path in order) and set(order) == seen,
            "object source emission inventory differs")
    ranges.sort()
    require(all(left[1] <= right[0] for left, right in zip(ranges, ranges[1:])),
            "object source operation ranges overlap")
    check()


def publish_mapping(store, origin, emit_context, mapping, object_bytes, built, installation, check):
    require(origin["reference"] is not None and origin["current_installation"],
            "object mapping has no current issued origin")
    _validate_mapping(mapping, origin, object_bytes, built, check)
    custody = {"schema": ARTIFACT_SCHEMA, "assembly_origin": origin["reference"],
               "object_artifact": built["object_artifact"], "installation": installation,
               "import_context": origin["import_context"], "emit_context": emit_context}
    document = {**custody, "mapping": mapping, "mapping_grants_admission": False,
                "execution_authority_granted": False}
    check()
    ref = store.json(document, "object-source-map", custody)
    check()
    return {"schema": BINDING_SCHEMA, "status": "mapped", "assembly_origin": origin["reference"],
            "object_map": ref, "import_context": origin["import_context"], "emit_context": emit_context,
            "mapping_grants_admission": False, "execution_authority_granted": False}


def unavailable_reason(origin, direct):
    if not direct:
        return "selected_backend_has_no_object_source_observer"
    if origin["reference"] is None:
        return "candidate_has_no_issued_assembly_origin"
    if not origin["current_installation"]:
        return "origin_installation_changed"
    return None


def validate_retained_mapping(store, candidate, program, installation, emit_context,
                              binding, built, object_bytes, direct, check):
    origin = retained_origin(store, candidate, program, installation, check)
    reason = unavailable_reason(origin, direct)
    if reason is not None:
        require(binding == unavailable(origin, emit_context, reason),
                "source mapping availability differs from this actual candidate/backend")
        check()
        return
    common = {"schema", "status", "assembly_origin", "object_map", "import_context",
              "emit_context", "mapping_grants_admission", "execution_authority_granted"}
    require(type(binding) is dict and set(binding) == common
            and binding["schema"] == BINDING_SCHEMA and binding["status"] == "mapped"
            and binding["assembly_origin"] == origin["reference"]
            and binding["import_context"] == origin["import_context"]
            and binding["emit_context"] == emit_context
            and binding["mapping_grants_admission"] is False
            and binding["execution_authority_granted"] is False,
            "build map differs from its issued origin or exact two contexts")
    document, custody = store.get_json(binding["object_map"], kind="object-source-map")
    expected = {"schema": ARTIFACT_SCHEMA, "assembly_origin": origin["reference"],
                "object_artifact": built["object_artifact"], "installation": installation,
                "import_context": origin["import_context"], "emit_context": emit_context}
    require(custody == expected and type(document) is dict
            and set(document) == set(expected) | {"mapping", "mapping_grants_admission",
                                                  "execution_authority_granted"}
            and all(document[k] == value for k, value in expected.items())
            and document["mapping_grants_admission"] is False
            and document["execution_authority_granted"] is False,
            "retained object map artifact custody differs")
    _validate_mapping(document["mapping"], origin, object_bytes, built, check)
