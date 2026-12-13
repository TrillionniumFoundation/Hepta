"""Publish the existing native workspace compiler in a protocol-03 installation.

The ordinary release already derives this four-stage executable. Installation
uses its retained complete product and the same no-replace digest-bound native
alias operation as the installed MCP entry. No new MCP tool or host launcher
is introduced; admitted Core JSON enters the original hia_candidate contract.
"""
from __future__ import annotations

import json


WORKSPACE_ALIASES = (("hia-workspace-compile", "hia-workspace-compile", 0o500),)
DESCRIPTOR = "workspace-toolchain.json"
SCHEMA = "hepta.hia.installed-workspace-toolchain.v1"
SOURCES = (
    "examples/hia_bootstrap/core_workspace_json.hepta",
    "examples/hia_bootstrap/core_admission.hepta",
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/core_workspace_pipeline_packer.hepta",
    "examples/hia_bootstrap/selfhost.hepta",
)


def publish_workspace(recipe):
    if recipe.protocol.number != "03":
        raise ValueError("native workspace installation requires Worker protocol 03")
    source, destination, mode = WORKSPACE_ALIASES[0]
    program = recipe.import_product(source)
    program_digest = recipe.digest(program)
    recipe.publish_release_alias(source, destination, program, mode, program_digest)
    fixed = {"schema": SCHEMA, "executable": destination,
        "target": "x86_64-unknown-linux-gnu", "workspace_schema": "hepta.hia.core-workspace.v1",
        "input": "stdin", "default_output": "ELF relocatable object",
        "core_json_arguments": ["--core-json"], "core_json_output": "stdout",
        "mandatory_native_core_admission": True,
        "agent_import": {"tool": "hia_candidate", "change_kind": "import", "format": "core-json"},
        "agent_catalog_changed": False, "adoption_authority": False}
    prefix = json.dumps(fixed, sort_keys=True, separators=(",", ":")).encode("ascii")
    parts = [recipe.literal(prefix[:-1] + b',"executable_sha256":"'), recipe.hex(program_digest),
        recipe.literal(b'","package_sha256":"'), recipe.hex(recipe.package()),
        recipe.literal(b'","sources":{')]
    for index, name in enumerate(SOURCES):
        key = (b"," if index else b"") + json.dumps(name).encode("ascii") + b':"'
        parts.extend((recipe.literal(key), recipe.hexdigest(recipe.source(name)), recipe.literal(b'"')))
    parts.append(recipe.literal(b"}}\n"))
    descriptor = recipe.concat(*parts)
    recipe.publish(DESCRIPTOR, descriptor, 0o400, recipe.digest(descriptor))


SCALAR_WORKSPACE_ALIASES = (("hia-workspace-scalar-link", "hia-workspace-scalar-link", 0o500),)
ALL_WORKSPACE_ALIASES = (*WORKSPACE_ALIASES, *SCALAR_WORKSPACE_ALIASES)
SCALAR_DESCRIPTOR = "scalar-workspace-toolchain.json"
SCALAR_SCHEMA = "hepta.hia.installed-scalar-workspace-toolchain.v1"
SCALAR_SOURCES = (
    "examples/hia_bootstrap/core_workspace_json.hepta",
    "examples/hia_bootstrap/core_admission.hepta",
    "examples/hia_bootstrap/scalar_workspace_projector.hepta",
    "examples/hia_bootstrap/scalar_module_object.hepta",
    "examples/hia_bootstrap/elf_static_linker.hepta",
    "examples/hia_bootstrap/scalar_workspace_pipeline_packer.hepta",
    "examples/hia_bootstrap/selfhost.hepta",
    "tools/hia_scalar_workspace_pipeline.S",
)


def publish_scalar_workspace(recipe):
    if recipe.protocol.number != "03":
        raise ValueError("native typed-module workspace installation requires Worker protocol 03")
    source, destination, mode = SCALAR_WORKSPACE_ALIASES[0]
    program = recipe.import_product(source)
    program_digest = recipe.digest(program)
    recipe.publish_release_alias(source, destination, program, mode, program_digest)
    fixed = {"schema": SCALAR_SCHEMA, "executable": destination,
        "target": "x86_64-unknown-linux-gnu", "workspace_schema": "hepta.hia.core-workspace.v1",
        "module_abi": "hia.scalar-module-slots.v1-linux-x86_64",
        "input": "stdin", "arguments": ["public-entry-name"], "output": "ELF executable on stdout",
        "mandatory_native_core_admission": True, "general_module_ABI": False,
        "profile": {"core_version": 8, "effects": [], "blocks_per_function": 1,
            "scalar_types": ["u8", "u16", "u32", "u64", "usize", "bool"],
            "parameters_per_function": 16, "definitions_plus_used_imports_per_image": 128,
            "module_images": 64, "workspace_definitions": 1024,
            "image_bytes": 1048576, "wire_bytes": 8388608,
            "recursive_calls": False, "public_entry_parameters": 0},
        "automatic_execution": False, "agent_catalog_changed": False, "adoption_authority": False}
    prefix = json.dumps(fixed, sort_keys=True, separators=(",", ":")).encode("ascii")
    parts = [recipe.literal(prefix[:-1] + b',"executable_sha256":"'), recipe.hex(program_digest),
        recipe.literal(b'","package_sha256":"'), recipe.hex(recipe.package()),
        recipe.literal(b'","sources":{')]
    for index, name in enumerate(SCALAR_SOURCES):
        key = (b"," if index else b"") + json.dumps(name).encode("ascii") + b':"'
        parts.extend((recipe.literal(key), recipe.hexdigest(recipe.source(name)), recipe.literal(b'"')))
    parts.append(recipe.literal(b"}}\n"))
    descriptor = recipe.concat(*parts)
    recipe.publish(SCALAR_DESCRIPTOR, descriptor, 0o400, recipe.digest(descriptor))
