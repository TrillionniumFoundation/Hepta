"""Exact package source succession for the current typed and borrowed components.

This pending layer binds actual source bytes and the complete preceding package.
It does not treat the old native contract producer as authority for a new source
domain. Native preparation may read these inputs; publication qualification must
wait for the independently observed producer from the same committed source.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

from tools import hia_integrated_package_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_typed_borrowed_package_successor.py"
AUTHOR = "tools/generate_hia_typed_borrowed_package_successor.py"
TEST = "tests/test_hia_typed_borrowed_package_successor.py"
PROFILE = "tests/fixtures/hia_typed_borrowed_package_source_successor_v1.json"
PROFILE_PIN = {'bytes': 1059803, 'sha256': 'eb24dce655b6c667d6e6d7ee1bee2f912baa2ff3640420c93e4f2645788a1a2e'}
BASE_COMMIT = "8e7f88913c46e24c9aca3bf459c1e1cf7ee63409"
SCHEMA = "hepta.hia.typed-borrowed-package-source-successor.v1"
STATUS = "source_support_bound_pending_native_producer"
MANIFEST, INVENTORY, CALLER, ASSEMBLY = previous.REGISTRATION
CLASSIFIER = "tools/hia_native_package_custody.py"
AGENT_CONTRACT = "hepta/hia_agent_contract.py"
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
REGISTRATION = previous.REGISTRATION
DEVELOPMENT_ADDITIONS = (
    "examples/hia_bootstrap/selfhost_borrowed_adapter.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_packer.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_projector.hepta",
    "tools/hia_selfhost_borrowed_coordinator.S",
)
NATIVE_ADDITIONS = (
    'examples/hia_bootstrap/core_chain_workspace.hepta',
    'examples/hia_bootstrap/core_chain_workspace_json.hepta',
    'examples/hia_bootstrap/core_chain_workspace_materializer.hepta',
    'examples/hia_bootstrap/core_chain_workspace_projector.hepta',
    'examples/hia_bootstrap/core_typed_workspace.hepta',
    'examples/hia_bootstrap/core_typed_workspace_json.hepta',
    'examples/hia_bootstrap/core_typed_workspace_materializer.hepta',
    'examples/hia_bootstrap/core_typed_workspace_projector.hepta',
    'examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd',
    'examples/hia_bootstrap/typed_native_coordinator_manifest.hepta',
    'examples/hia_bootstrap/typed_native_coordinator_packer.hepta',
    'tools/hia_typed_native_coordinator.S',
)
COMPONENT_PACKAGE_SOURCES = (
    'docs/HIA_AGENT_TYPED_WORKSPACE_V3.md',
    'docs/HIA_AGENT_TYPED_WORKSPACE_V3_EXAMPLES.json',
    'docs/HIA_AGENT_TYPED_WORKSPACE_V6.md',
    'docs/HIA_AGENT_TYPED_WORKSPACE_V6_EXAMPLES.json',
    'docs/HIA_MCP_PENDING_CURRENT_COMPONENT.md',
    'docs/HIA_SELFHOST_BORROWED_COMPONENT.md',
    'docs/HIA_SELFHOST_BORROWED_CONTAINER.json',
    'examples/hia_bootstrap/core_chain_workspace.hepta',
    'examples/hia_bootstrap/core_chain_workspace_json.hepta',
    'examples/hia_bootstrap/core_chain_workspace_materializer.hepta',
    'examples/hia_bootstrap/core_chain_workspace_projector.hepta',
    'examples/hia_bootstrap/core_typed_workspace.hepta',
    'examples/hia_bootstrap/core_typed_workspace_json.hepta',
    'examples/hia_bootstrap/core_typed_workspace_materializer.hepta',
    'examples/hia_bootstrap/core_typed_workspace_projector.hepta',
    'examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd',
    'examples/hia_bootstrap/selfhost_borrowed_adapter.hepta',
    'examples/hia_bootstrap/selfhost_borrowed_packer.hepta',
    'examples/hia_bootstrap/selfhost_borrowed_projector.hepta',
    'examples/hia_bootstrap/typed_native_coordinator_manifest.hepta',
    'examples/hia_bootstrap/typed_native_coordinator_packer.hepta',
    'hepta/hia_agent_typed_program.py',
    'hepta/hia_agent_typed_workspace.py',
    'hepta/hia_selfhost_borrowed_native.py',
    'hepta/hia_typed_current_worker_bundle.py',
    'hepta/hia_typed_json_facts_adapter.py',
    'hepta/hia_typed_json_materializer_adapter.py',
    'hepta/hia_typed_json_projector_adapter.py',
    'hepta/hia_typed_native_product.py',
    'hepta/hia_typed_program_worker_bundle.py',
    'hepta/hia_typed_program_worker_runner.py',
    'hepta/hia_typed_workspace_worker_bundle.py',
    'tests/fixtures/hia_agent_typed_workspace_original_contract_v1.json',
    'tests/fixtures/hia_mcp_missing_owner_observation.json',
    'tests/fixtures/hia_typed_program_v6_before/CURRENT-DISCOVERY-REFERENCES.json',
    'tests/fixtures/hia_typed_program_v6_before/DISCOVERY-TABLE-UNCHANGED-REFERENCES.json',
    'tests/fixtures/hia_typed_program_v6_before/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
    'tests/fixtures/hia_typed_program_v6_before/hepta/hia_agent_describe_answer_native.py',
    'tests/fixtures/hia_typed_program_v6_before/hepta/hia_agent_discovery_native.py',
    'tests/fixtures/hia_typed_program_v6_before/hepta/hia_agent_typed_workspace.py',
    'tests/fixtures/hia_typed_program_v6_before/hepta/hia_native_helpers.py',
    'tests/fixtures/hia_typed_program_v6_before/tools/generate_hia_agent_discovery.py',
    'tests/hia_typed_installed_component_e2e.py',
    'tests/test_hia_agent_typed_bundle_identity.py',
    'tests/test_hia_agent_typed_workspace.py',
    'tests/test_hia_mcp_job_bridge_status.py',
    'tests/test_hia_native_release_dependencies_contract.py',
    'tests/test_hia_selfhost_borrowed.py',
    'tests/test_hia_selfhost_borrowed_installed.py',
    'tests/test_hia_typed_current_native_install.py',
    'tests/test_hia_typed_current_source_profile.py',
    'tests/test_hia_typed_current_worker_build.py',
    'tests/test_hia_typed_current_worker_bundle.py',
    'tests/test_hia_typed_discovery_scope.py',
    'tests/test_hia_typed_native_coordinator_release.py',
    'tests/test_hia_typed_native_installed_layout.py',
    'tests/test_hia_typed_package_resources.py',
    'tests/test_hia_typed_program_worker_host.py',
    'tests/test_hia_typed_workspace_worker_bundle.py',
    'tools/build_hia_selfhost_borrowed.py',
    'tools/build_hia_typed_current_worker.py',
    'tools/generate_hia_selfhost_borrowed.py',
    'tools/generate_hia_selfhost_borrowed_coordinator.py',
    'tools/generate_hia_typed_native_coordinator_manifest.py',
    'tools/generate_hia_typed_native_coordinator_release.py',
    'tools/hia_selfhost_borrowed_coordinator.S',
    'tools/hia_selfhost_borrowed_policy.py',
    'tools/hia_typed_current_native_install.py',
    'tools/hia_typed_current_native_prepare.py',
    'tools/hia_typed_current_source_profile.py',
    'tools/hia_typed_native_coordinator.S',
    'tools/package_hia_selfhost_borrowed.py',
    'tools/qualify_hia_mcp_job_bridge_current.py',
    'tools/qualify_hia_selfhost_borrowed.py',
    'tools/qualify_hia_selfhost_borrowed_installed.py',
    'tools/qualify_hia_typed_native_manifest.py',
    'tools/qualify_hia_typed_release_registration.py',
)
RELATION_PATHS = (
    'MANIFEST.in',
    'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
    'docs/HIA_COLD_NATIVE_SOURCE_FILES.json',
    'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'examples/hia_bootstrap/mcp_job_bridge_process.hepta',
    'examples/hia_bootstrap/mcp_job_bridge_status.hepta',
    'examples/hia_bootstrap/native_wheel_dag.hepta',
    'examples/hia_bootstrap/native_wheel_owner.hepta',
    'examples/hia_bootstrap/release_dag.hepta',
    'examples/hia_bootstrap/release_owner.hepta',
    'examples/hia_bootstrap/release_stage_sources.tsv',
    'hepta/hia_agent_candidate_native.py',
    'hepta/hia_agent_contract.py',
    'hepta/hia_agent_service.py',
    'hepta/hia_core_module_graph_native.py',
    'hepta/hia_native_helpers.py',
    'hepta/hia_nominal_program_native.py',
    'hepta/hia_program_selfhost.py',
    'hepta/hia_service_discovery_native.py',
    'hepta/hia_service_inspection_native.py',
    'hepta/hia_typed_native_coordinator.py',
    'hepta/hia_typed_workspace_json_native.py',
    'hepta/hia_typed_workspace_native.py',
    'setup.py',
    'tests/hia_current_caller_input_profile.py',
    'tools/generate_hia_mcp_job_bridge_process.py',
    'tools/generate_hia_release_extension_catalog.py',
    'tools/generate_hia_release_owner.py',
    'tools/hia_cli_assembly_source_history.py',
    'tools/hia_native_package_custody.py',
    'tools/hia_native_release_dependencies.py',
    'tools/hia_selfhost_contract.py',
)
ADDITIONAL_SUPPORT = (SELF, AUTHOR, TEST, PROFILE, *COMPONENT_PACKAGE_SOURCES)
# These are source-checkout observers, not installable package prerequisites.
CHECKOUT_ONLY = frozenset({
    'tools/hia_typed_current_source_derivation.py',
    'tests/fixtures/hia_typed_current_source_derivation_v1.json',
    'tests/test_hia_typed_current_source_derivation.py',
    'tools/derive_hia_typed_current_publication.py',
    'tests/test_hia_typed_current_publication.py',
    "tools/generate_hia_selfhost_compact.py",
    "tools/qualify_hia_selfhost_compact.py",
    "tests/test_hia_selfhost_compact.py",
    "docs/HIA_SELFHOST_COMPACT_COMPONENT.md",
    "tools/hia_background_bridge_generation_derivation.py",
    "tools/qualify_hia_background_bridge_generation_controls.py",
    "tools/hia_background_bridge_source_derivation.py",
    "tools/hia_generation_source_derivation.py",
    "tools/qualify_hia_generation_source_derivation.py",
    "tools/hia_current_source_derivation.py",
    "tools/qualify_hia_current_source_derivation.py",
    ".github/workflows/hia-native-source-derivation.yml",
})
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def compose_classifier(raw):
    anchor = b'    "tools/hia_core_unpack_transaction.S",\n'
    require(type(raw) is bytes and raw.count(anchor) == 1
            and not any(name.encode() in raw for name in DEVELOPMENT_ADDITIONS),
            "complete package classifier predecessor differs")
    return raw.replace(anchor, anchor + b"".join(
        ('    "' + name + '",\n').encode() for name in DEVELOPMENT_ADDITIONS))


def compose_registration(retained):
    original = {name: retained(name) for name in REGISTRATION}
    names = [line.removeprefix("include ") for line in original[MANIFEST].decode().splitlines()
             if line.startswith("include ")]
    require(original[MANIFEST].endswith(b"\n") and len(names) == len(set(names))
            and not set(names).intersection(ADDITIONAL_SUPPORT)
            and not CHECKOUT_ONLY.intersection(ADDITIONAL_SUPPORT),
            "typed/borrowed package additions overlap prior or checkout-only inputs")
    manifest = original[MANIFEST] + b"".join(("include " + name + "\n").encode()
                                                for name in ADDITIONAL_SUPPORT)
    source = original[INVENTORY]
    values = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == "SOURCE_FILES" for target in node.targets)]
    require(len(values) == 1 and isinstance(values[0], ast.Tuple), "package source tuple differs")
    node = values[0]
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at - 1:at + 1] == b"\n)", "package source tuple delimiter differs")
    inventory = source[:at] + b"".join(("    " + repr(name) + ",\n").encode()
                                       for name in ADDITIONAL_SUPPORT) + source[at:]
    before = b"from tools import hia_integrated_package_successor as audit_successor"
    after = b"from tools import hia_typed_borrowed_package_successor as audit_successor"
    require(original[CALLER].count(before) == 1 and after not in original[CALLER],
            "package caller successor selection differs")
    caller = original[CALLER].replace(before, after)
    assembly, count = re.subn(rb"(?m)^NATIVE_CAPTURE_PIN = [^\n]+$",
        ("NATIVE_CAPTURE_PIN = " + repr(pin(caller))).encode(), original[ASSEMBLY])
    require(count == 1, "one complete assembly caller binding required")
    return {MANIFEST: manifest, INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def retained_reader(read, selected):
    require(PROFILE_PIN is not None and pin(canonical(selected)) == PROFILE_PIN,
            "typed/borrowed selected profile changed")
    rows = selected["source_relations"]
    originals = {name: roundtrip(read(name), row) for name, row in rows.items()}

    def retained(name):
        physical = read(name)
        if name in originals:
            require(pin(physical) == rows[name]["after"], "current package source changed: " + name)
            return originals[name]
        return physical

    return retained


def native_state(read, retained):
    """Capture a pending source domain without borrowing predecessor execution."""
    authority_raw, cold_raw = read(AUTHORITY), read(COLD_FILES)
    authority, cold = json.loads(authority_raw), json.loads(cold_raw)
    old_authority, old_cold = json.loads(retained(AUTHORITY)), json.loads(retained(COLD_FILES))
    require(authority == dict(old_authority, paths=sorted([*old_authority["paths"], *NATIVE_ADDITIONS]))
            and cold == dict(old_cold, files=sorted([*old_cold["files"], *NATIVE_ADDITIONS])),
            "typed native domain changed more than its exact twelve source additions")
    paths, cold_paths = authority["paths"], cold["files"]
    require(len(paths) == len(set(paths)) == 1924 and len(cold_paths) == len(set(cold_paths)) == 1923
            and set(paths) == set(cold_paths) | {CONTRACT}
            and set(ADDITIONAL_SUPPORT).intersection(paths) == set(NATIVE_ADDITIONS)
            and not set(DEVELOPMENT_ADDITIONS).intersection(paths),
            "typed/borrowed source domains overlap or differ")
    contract = read(CONTRACT)
    # The unchanged predecessor remains data while the producer is pending.
    # Its identity is recorded honestly, rather than asserted to bind new HIA.
    require(contract == retained(CONTRACT), "pending source layer cannot admit a new producer output")
    return {
        "status": "pending_same_source_native_producer", "production_record": None,
        "authority": pin(authority_raw), "cold_catalog": pin(cold_raw),
        "authority_count": len(paths), "cold_count": len(cold_paths),
        "additional_native_sources": list(NATIVE_ADDITIONS),
        "actual_existing_contract": pin(contract),
        "source_pins": {name: pin(read(name)) for name in sorted(cold_paths)},
        "existing_contract_qualifies_current_sources": False,
        "historical_production_reused": False,
    }


def profile(read):
    captured = {}

    def take(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw, "package input changed during capture: " + name)
        captured[name] = raw
        return raw

    try:
        require(take(SELF) == EXECUTED_SOURCE, "package reader differs from executing source")
        raw = take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN, "complete typed/borrowed package profile differs")
        selected = json.loads(raw)
        require(canonical(selected) == raw and set(selected) == {
            "schema", "status", "base_commit", "predecessor_profile", "additional_sdist_support",
            "source_relations", "support_source_pins", "native_state", "package_only_hia_sources",
            "checkout_only_sources_read", "physical_capture_rewritten", "native_execution_claimed",
            "whole_cold_qualified", "whole_native_delivery_qualified"}
            and selected["schema"] == SCHEMA and selected["status"] == STATUS
            and selected["base_commit"] == BASE_COMMIT
            and selected["predecessor_profile"] == {"path": previous.PROFILE, **previous.PROFILE_PIN}
            and selected["additional_sdist_support"] == list(ADDITIONAL_SUPPORT)
            and selected["package_only_hia_sources"] == list(DEVELOPMENT_ADDITIONS)
            and selected["checkout_only_sources_read"] == []
            and all(selected[key] is False for key in ("physical_capture_rewritten", "native_execution_claimed",
                "whole_cold_qualified", "whole_native_delivery_qualified")),
            "typed/borrowed package changed its pending source-only scope")
        require(type(selected["source_relations"]) is dict
                and set(selected["source_relations"]) == set(RELATION_PATHS)
                and not set(RELATION_PATHS).intersection(CHECKOUT_ONLY),
                "package complete relation domain differs")
        for name, row in selected["source_relations"].items():
            require(type(name) is str and Path(name).as_posix() == name
                    and not Path(name).is_absolute() and ".." not in Path(name).parts
                    and row["path"] == name, "package source relation path differs")
        require(set(selected["support_source_pins"]) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE},
                "package support pin domain differs")
        for name, expected in selected["support_source_pins"].items():
            require(pin(take(name)) == expected, "actual package support differs: " + name)
        retained = retained_reader(take, selected)
        require(compose_registration(retained) == {name: take(name) for name in REGISTRATION},
                "package registration changed another source statement")
        require(compose_classifier(retained(CLASSIFIER)) == take(CLASSIFIER),
                "package classifier changed more than the four fixed development paths")
        # The complete old package and its a05 production run only in this
        # explicitly retained byte view. Physical capture never changes roots.
        previous.profile(retained)
        require(native_state(take, retained) == selected["native_state"],
                "actual pending native source capture differs")
        require(not set(captured).intersection(CHECKOUT_ONLY),
                "checkout-only observer leaked into installed package reads")
        return selected
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, "package input changed at terminal readback: " + name)


def require_current_native_production(read):
    profile(read)
    raise ValueError("typed/borrowed package is pending an actual same-source native producer")


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_reader(read, selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result["current_manifest"] == pin(retained(MANIFEST)), "package predecessor manifest differs")
    existing = set(result["original_sdist_support"]) | set(result["additional_sdist_support"])
    require(not existing.intersection(ADDITIONAL_SUPPORT), "package support is already registered")
    result["additional_sdist_support"] += list(ADDITIONAL_SUPPORT)
    result["current_manifest"] = pin(read(MANIFEST))
    result["current_contract"] = pin(read(AGENT_CONTRACT))
    result["typed_borrowed_package_successor"] = {
        "profile": {"path": PROFILE, **PROFILE_PIN}, "status": STATUS,
        "physical_manifest": pin(read(MANIFEST)), "physical_caller": pin(read(CALLER)),
        "physical_agent_contract": pin(read(AGENT_CONTRACT)),
        "native_authority_count": 1924, "cold_source_count": 1923,
        "native_production_pending": True, "prior_production_is_current_authority": False,
        "complete_inverse_and_forward_replay_verified": True,
        "physical_capture_rewritten": False, "native_execution_claimed": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
    }
    return result
