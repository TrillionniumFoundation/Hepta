"""Detached discovery assembled from the language and producer contracts.

This inventory describes available interfaces. It does not admit a program,
select a native owner, run a proof, or qualify execution on a device. Compiler
source measurements live in the generated source inventory, not in installed
discovery: source measurements require parsing the actual compiler sources.
"""
from __future__ import annotations

from copy import deepcopy
import json


SCHEMA = "hepta.hia.capability-registry.v1"


def _proof_inventory():
    from . import hia_proof_contract as contract
    from .hia_safe_core import UNPROVED_OBLIGATIONS

    # These are the same domains consumed by the Agent proof contract. A
    # descriptor is not a retained result and cannot satisfy a proof request.
    description = contract.proof_contract_description()
    profiles = []
    for name, row in sorted(description.items()):
        if type(row) is not dict or not {"method", "profile", "domain"} <= row.keys():
            continue
        method = row["method"]
        profiles.append({
            "contract_entry": name, **row,
            "checker": contract._CHECKERS[method],
            "property": contract._PROPERTIES[method],
        })
    return {
        "agent_contract": description,
        "result_schema": contract.PROOF_SCHEMA,
        "required_scope_fields": list(contract.PROOF_FIELDS),
        "proved_meaning": contract.PROVED_MEANING,
        "service_profiles": profiles,
        "methods": [{"method": method, "checker": checker,
                     "property": contract._PROPERTIES[method]}
                    for method, checker in contract._CHECKERS.items()],
        "safe_core_unproved_obligations": deepcopy(UNPROVED_OBLIGATIONS),
        "proof_performed": False,
        "execution_authority": False,
    }


def capability_registry():
    """Return JSON data derived from the current package's real declarations.

    There is deliberately no optional backend fallback, manifest selection or
    source-tree scan. This function also works from an installed Python wheel.
    The assembly grammar, Core feature versions, module framing, machine plans,
    build selections and proof domains remain separate named contracts.
    """
    from . import hia_agent_assembly as assembly
    from . import hia_machine_plan as plans
    from .hia_agent_contract import PLAN_SCHEMA, catalog
    from .hia_core_module_graph_image import (
        MAX_BYTES, SCHEMA as MODULE_GRAPH_SCHEMA, WORKSPACE_SCHEMA,
    )
    from .hia_opcodes import opcode_catalog
    from .hia_routes import route_inventory

    routes = route_inventory()
    versions = routes["versions"]
    for version in versions["primitive"]:
        opcodes = opcode_catalog(version["schema"])
        version["opcode_count"] = len(opcodes["instructions"])
        version["catalog_sha256"] = opcodes["catalog_sha256"]
    tool_catalog, catalog_sha256 = catalog()
    profiles = {row["build_backend"]: row["build_profile"]
                for row in routes["backends"] if "build_backend" in row}
    result = {
        "schema": SCHEMA,
        "kind": "implementation_discovery",
        "admission_entry": routes["authority"],
        "discovery_grants_admission": False,
        "discovery_grants_execution": False,
        "language": versions,
        "assembly": {
            "schema": assembly.ASSEMBLY_SCHEMA,
            "wire_header": assembly.WIRE_HEADER,
            "core_schemas": sorted(assembly.CORE_SCHEMAS),
            "parser": "hepta.hia_agent_assembly.assemble_program",
            "renderer": "hepta.hia_agent_assembly.render_assembly",
            "tools": assembly.assembly_tool_capabilities(),
            "forms": {name.lower(): getattr(assembly, "_" + name).pattern
                      for name in ("HEADER", "FUNCTION", "BLOCK", "INSTRUCTION",
                                   "RETURN", "JUMP", "BRANCH", "TRAP")},
            "forms_scope": "parser line patterns; bounded JSON attributes and whole-Core checks remain required",
            "limits": {name.removeprefix("MAX_").lower(): getattr(assembly, name)
                       for name in ("MAX_SOURCE_BYTES", "MAX_LINES", "MAX_LINE_BYTES",
                                    "MAX_FUNCTIONS", "MAX_BLOCKS", "MAX_OPERATIONS",
                                    "MAX_LIST_ITEMS", "MAX_ATTRIBUTE_NODES", "MAX_ATTRIBUTE_DEPTH")},
        },
        "modules": {
            "workspace_schema": WORKSPACE_SCHEMA,
            "graph_image_schema": MODULE_GRAPH_SCHEMA,
            "framing_entry": "hepta.hia_core_module_graph_native.encode_workspace",
            "graph_entry": "hepta.hia_core_module_graph_native.link_workspace",
            "maximum_transport_bytes": MAX_BYTES,
            "scope": "explicit module/import/export graph; one common primitive Core schema",
            "native_abi_scope": "target producer and selected build profile; not implied by workspace framing",
            "document": "docs/HIA_TYPED_SCALAR_MODULES_V1.md",
        },
        "build_profiles": profiles,
        "build_profiles_scope": "public Core API/CLI; Agent callers must use separately issued backend profiles",
        "machine_plans": {
            "schema": deepcopy(PLAN_SCHEMA),
            "target": profiles["native"]["target"],
            "checker": "hepta.hia_machine_plan.preservation_checks",
            "scope": "explicit finite x86-64 choices; conditional on canonical lowering and encoder correctness",
            "scratch_registers": sorted(plans.SCRATCH),
            "value_registers": list(plans.VALUE_REGISTERS),
            "leaf_value_registers": list(plans.LEAF_VALUE_REGISTERS),
            "leaf_value_opcodes": sorted(plans.LEAF_VALUE_OPS),
            "move_choices": sorted(plans.MOVE_CHOICES),
            "alu_choices": sorted(plans.ALU_CHOICES),
            "select_choices": sorted(plans.SELECT_CHOICES),
            "function_alignments": sorted(plans.ALIGNMENTS),
        },
        "verification": {**_proof_inventory(),
                         "core_optimization_profiles": routes["optimization_profiles"]},
        "agent_tools": {
            "catalog_schema": tool_catalog["schema"],
            "resource": "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json",
            "catalog_sha256": catalog_sha256,
            "names": [row["name"] for row in tool_catalog["tools"]],
            "count": len(tool_catalog["tools"]),
            "scope": "current source/package catalog; not frozen native service registration or installed activation",
        },
        "compiler_source_inventory": {
            "resource": "docs/HIA_CAPABILITY_REGISTRY.json",
            "generator": "tools/generate_hia_capability_registry.py",
            "check_command": ["python", "tools/generate_hia_capability_registry.py", "--check"],
            "scope": "source-export measurements; per-image limits are not whole-workspace limits",
        },
    }
    # Opcode dataclasses contain tuples; expose only JSON container types so
    # the in-process API and `hia capabilities` have exactly the same shape.
    return json.loads(json.dumps(result, ensure_ascii=False, allow_nan=False))
