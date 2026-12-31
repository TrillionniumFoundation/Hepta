"""Bind current six-producer MCP artifacts and explicit installed selections.

The historical selection is retained as an explicit separate branch. Current
14/12 metadata is derived from original current producer reports; it does not
qualify installation, a controller request or a recovery operation.
"""
from __future__ import annotations
import argparse
import ast
import json
from pathlib import Path
from tools import hia_current_worker_producer_prelude as c

ROOT = Path(__file__).resolve().parents[1]
AUTHOR = "tools/generate_hia_worker_install_mcp_profile.py"
PROFILE = "hia-mcp-job-control-v1.json"
EXTENSION = "HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json"
CURRENT_PROFILE_SCHEMA = "hepta.hia.current-native-mcp-release-profile.v2"
CURRENT_SELECTION_SCHEMA = "hepta.hia.current-installed-native-mcp-selection.v2"
LEGACY_SELECTION_SCHEMA = "hepta.hia.installed-native-mcp-selection.v1"
CURRENT_PROFILE = "current-Core-native-job-control-v1"
CONTRACT = "hepta.hia.job-control.v1"
CONTROLLER_SCHEMA = "hepta.hia.mcp.controller.v26"
DEFAULT_ENTRY = "hia-mcp-service"
COMPATIBILITY_ENTRY = "hia-mcp-service-legacy14"
INSTALLED_SELECTION = "native-mcp-profile.json"
INSTALLED_ARGUMENTS = ["runtime_config", "runtime_config_sha256",
                       "controller_manifest", "controller_manifest_sha256"]
RELEASE_ALIASES = (
    ("hia-mcp-service-jobs-v1", DEFAULT_ENTRY, 0o500),
    ("hia-mcp-service", COMPATIBILITY_ENTRY, 0o500),
    (PROFILE, PROFILE, 0o400),
    (EXTENSION, EXTENSION, 0o400),
)
MEMBER_MAP = {
    "base": {"bridge": "hia-mcp-job-bridge", "audit": "hia-mcp-request-audit", "service": "hia-mcp-service"},
    "current-jobs": {"bridge": "hia-mcp-job-bridge-jobs-v1", "audit": "hia-mcp-request-audit-jobs-v1", "service": "hia-mcp-service-jobs-v1"},
}
CONTROLLER_FILES = (
    "hia-job-entry", "hia-job-submit", "hia-job-observation", "hia-job-cancel", "hia-job-launch",
    "HIA_AGENT_NATIVE_TOOL_CATALOG.json", "hia-agent-job-terminal-receipt",
    "hia-agent-mcp-request", "hia-agent-mcp-reply", "hia-agent-mcp-terminal",
    "hia-agent-mcp-negotiation", "hia-agent-mcp-catalog", "hia-agent-mcp-uri",
    "hia-agent-mcp-input-schema", "hia-agent-mcp-response-schema", "hia-agent-mcp-proof-schema",
    "hia-worker-prepare", "hia-job-receipt", "hia-job-supervisor",
)
FALSE_FLAGS = {"worker_installation_qualified": False, "worker_request_qualified": False,
               "worker_recovery_qualified": False, "default_sealed_memfd_qualified": False,
               "legacy_sixteen_tool_profile_qualified": False}


def selection_fields(*, current=False):
    c.require(type(current) is bool, "explicit current or historical MCP selection required")
    fields = {"schema": CURRENT_SELECTION_SCHEMA if current else LEGACY_SELECTION_SCHEMA,
        "worker_protocol": "03", "default_profile": CONTRACT,
        "default_executable": DEFAULT_ENTRY, "default_release_member": "hia-mcp-service-jobs-v1",
        "default_public_tool_count": 14 if current else 16,
        "compatibility_executable": COMPATIBILITY_ENTRY, "compatibility_release_member": "hia-mcp-service",
        "compatibility_public_tool_count": 12 if current else 14,
        "source_profile": PROFILE, "catalog_extension": EXTENSION,
        "runtime_config": "runtime-config.json", "runtime_arguments": list(INSTALLED_ARGUMENTS),
        "controller_schema": CONTROLLER_SCHEMA, "original_catalog_replaced": False}
    if current:
        fields["source_profile_kind"] = CURRENT_PROFILE
    return fields


def selection_document(recipe, products, *, current=False):
    c.require(type(products) is dict and set(products) == {row[1] for row in RELEASE_ALIASES},
              "all four exact installed MCP aliases required")
    fixed = json.dumps(selection_fields(current=current), sort_keys=True, separators=(",", ":")).encode("ascii")
    parts = [recipe.literal(fixed[:-1] + b',"files":{')]
    for index, (name, value) in enumerate(sorted(products.items())):
        prefix = (b"," if index else b"") + json.dumps(name).encode("ascii") + b':"'
        parts.extend((recipe.literal(prefix), recipe.hexdigest(value), recipe.literal(b'"')))
    parts.append(recipe.literal(b"}}\n"))
    return recipe.concat(*parts)


def publish_default_mcp(recipe, *, current=False):
    c.require(type(current) is bool and recipe.protocol.number == "03",
              "explicit MCP publication belongs only to Worker protocol 03")
    products = {}
    for source, name, mode in RELEASE_ALIASES:
        value = recipe.import_product(source)
        recipe.publish_release_alias(source, name, value, mode, recipe.digest(value))
        products[name] = value
    value = selection_document(recipe, products, current=current)
    # This is the Worker Recipe API, whose third argument is a mode. Prelude
    # publication is a separate three-argument API and is not used here.
    recipe.publish(INSTALLED_SELECTION, value, 0o400, recipe.digest(value))


def _current_configuration(capture, context, sources):
    _, _, _, manifest = c.modules()
    root, rows, _ = manifest.core_inputs(capture, context)
    pins = {}
    config = manifest._current_import(capture, root, rows,
        "tools.generate_hia_worker_config_json", pins)
    declarations = manifest._current_import(capture, root, rows,
        "tools.hia_worker_installation_declarations", pins)
    c.require(config.CONTROLLER_FILES == CONTROLLER_FILES
              and tuple(declarations.RELEASE_ALIASES) == RELEASE_ALIASES,
              "original v26 controller domain or release aliases changed")
    program = ast.parse(config.source_program())
    functions = [node for node in program.body if isinstance(node, ast.FunctionDef)
                 and node.name == "controller_schema"]
    c.require(len(functions) == 1 and len(functions[0].body) == 1
              and isinstance(functions[0].body[0], ast.Return), "explicit current controller schema reader required")
    call = functions[0].body[0].value
    c.require(isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
              and call.func.id == "literal_key" and len(call.args) == 9 and not call.keywords,
              "original complete controller schema comparison differs")
    count = ast.literal_eval(call.args[3])
    words = [ast.literal_eval(value) for value in call.args[4:]]
    c.require(type(count) is int and 0 < count <= 40
              and all(type(value) is int and 0 <= value < 1 << 64 for value in words),
              "current controller schema word types differ")
    actual = b"".join(value.to_bytes(8, "little") for value in words)
    c.require(actual[:count] == CONTROLLER_SCHEMA.encode() and actual[count:] == bytes(40 - count),
              "current controller must retain the complete v26 schema")
    for name in (*pins, AUTHOR):
        raw = capture.read(root / name)
        c.require(sources.get(name) == c.digest(raw), "MCP descriptor source differs from matching cold")
        pins[name] = {"bytes": len(raw), "sha256": c.digest(raw)}
    return pins


def _artifacts(capture, context, compiler, cold_report, sources, producers,
               retained, evidence, variant, generated):
    _, base, jobs, _ = c.modules()
    c.require(jobs.PROFILE == CURRENT_PROFILE and jobs.author.CONTRACT == CONTRACT
              and len(jobs.author.PUBLIC_TOOLS) == 12 and len(set(jobs.author.PUBLIC_TOOLS)) == 12
              and jobs.author.NAMES == ("hia_job_status_v1", "hia_job_cancel_v1"),
              "explicit current fourteen/twelve public tool boundary differs")
    source_pins = _current_configuration(capture, context, sources)
    c.require(type(producers) is dict and set(producers) == set(MEMBER_MAP)
              and set(retained) == set(MEMBER_MAP) and set(evidence) == set(MEMBER_MAP),
              "both complete current producer families required")
    files, relations = {}, {}
    for family in MEMBER_MAP:
        c.require(set(producers[family]) == set(base.PRODUCTS)
                  and set(retained[family]) == set(base.PRODUCTS)
                  and set(evidence[family]) == set(base.PRODUCTS), "all six producer roles required")
        for role in base.PRODUCTS:
            ref, raw = retained[family][role]
            base.checked_pin(ref)
            c.require(capture.pinned(ref) == raw and c.same(evidence[family][role]["original_report"], producers[family][role]),
                      "current profile lost its original producer report or complete ELF")
            logical = MEMBER_MAP[family][role]
            files[logical] = {"bytes": len(raw), "sha256": c.digest(raw)}
            relations[logical] = {"family": family, "role": role,
                "actual_product": ref, "original_report": producers[family][role],
                "logical_member": logical, "byte_copy_required": True, "receipt_path_rewritten": False}
    extension = generated["docs/" + EXTENSION]
    declaration = c.document(extension)
    c.require(declaration["schema"] == "hepta.hia.job-control-catalog-extension.v1"
              and declaration["base_source"] == context["core"]["head"]
              and declaration["base_tree"] == context["core"]["tree"]
              and declaration["contract"] == CONTRACT and declaration["profile"] == CURRENT_PROFILE
              and declaration["original_hia_tools"] == list(jobs.author.PUBLIC_TOOLS)
              and [row["name"] for row in declaration["additional_tools"]] == list(jobs.author.NAMES)
              and declaration["original_catalog_replaced"] is False,
              "actual current catalog extension differs")
    profile = {"schema": CURRENT_PROFILE_SCHEMA, "profile": CURRENT_PROFILE, "contract": CONTRACT,
        "core": context["core"], "compiler": compiler, "cold_report": cold_report,
        "public_tool_count": 14, "original_public_tool_count": 12,
        "public_tools": list(jobs.author.PUBLIC_TOOLS + jobs.author.NAMES),
        "original_public_tools": list(jobs.author.PUBLIC_TOOLS),
        "controller_schema": CONTROLLER_SCHEMA, "controller_files": list(CONTROLLER_FILES),
        "files": files, "producer_reports": producers, "producer_relations": relations,
        "current_variant": variant, "descriptor_source_pins": source_pins,
        "catalog_extension": {"filename": EXTENSION, "bytes": len(extension), "sha256": c.digest(extension)},
        "release_aliases": [{"source": source, "destination": name, "mode": mode}
                            for source, name, mode in RELEASE_ALIASES],
        "installed_selection": selection_fields(current=True),
        "original_catalog_replaced": False, "requires_actual_installed_receipt": True, **FALSE_FLAGS}
    metadata = {PROFILE: c.encoded(profile), EXTENSION: extension}
    return metadata, {"schema": "hepta.hia.current-worker-mcp-profile-relation.v2",
        "source": c.pin(ROOT / AUTHOR, capture.read(ROOT / AUTHOR)),
        "profile": {"bytes": len(metadata[PROFILE]), "sha256": c.digest(metadata[PROFILE])},
        "extension": {"bytes": len(extension), "sha256": c.digest(extension)},
        "actual_to_logical_products": relations, "installed_selection": selection_fields(current=True),
        "original_receipts_rewritten": False, **FALSE_FLAGS}


def profile_artifacts(capture, context, compiler, cold_report, producers):
    """Public read-admission entry: no caller-supplied PASS or synthetic image."""
    inner, root, rows, sources, seed, cold = c.current_context(context, compiler, cold_report)
    try:
        retained, evidence, variant, generated = c.inspect_mcp_producers(inner, context,
            compiler, cold_report, sources, seed, cold, producers)
        result = _artifacts(inner, context, compiler, cold_report, sources,
                            producers, retained, evidence, variant, generated)
        # The caller's independent capture also retains every original byte.
        for name, (raw, identity) in inner.held.items():
            c.require(c.read_bounded(capture, name, inner.limits[name]) == raw
                      and c.same(capture.held[name][1], identity), "MCP caller capture differs")
        capture.close()
        return result
    finally:
        inner.close()
        c.require(c.same(c.modules()[0].compiler_api.source_manifest(), sources), "MCP source closure changed")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    cfg = c.document(args.input.read_bytes())
    c.require(type(cfg) is dict and set(cfg) == {"context", "compiler", "cold_report", "producers"},
              "all original current producer inputs required")
    selected = c.admit_mcp(**cfg)
    output = c.canonical_path(args.output, fresh=True)
    c.require(not output.is_relative_to(ROOT), "MCP metadata output overlaps Core")
    output.mkdir(mode=0o700)
    refs = {name: c.modules()[0].write_new(output / name, raw) for name, raw in selected.metadata.items()}
    selected.recheck()
    for name, ref in refs.items():
        c.require(selected.capture.pinned(ref) == selected.metadata[name], "MCP metadata writeback differs")
    selected.recheck()
    print(json.dumps({"metadata": refs, "worker_installation_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
