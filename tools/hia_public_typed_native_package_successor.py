"""Bind the complete public and typed native source package to its CP predecessor.

The predecessor's production remains historical and byte-exact. This layer
binds complete source changes, an explicit additive native domain, and every
new package input. It cannot qualify or manufacture a current native contract.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

from tools import hia_worker_compat_native_package_successor as previous
from tools import hia_public_typed_source_profile as domain

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_public_typed_native_package_successor.py'
AUTHOR = 'tools/generate_hia_public_typed_native_package_successor.py'
TEST = 'tests/test_hia_public_typed_native_package_successor.py'
PROFILE = 'tests/fixtures/hia_public_typed_native_package_source_successor_v1.json'
PROFILE_PIN = {'bytes': 9796027, 'sha256': 'afa068ebcd25264061b34a49af5c1535f87df7ee6e20b0892eafcaea61365de4'}
BASE_COMMIT = '4bc562c3cea636eb44160bc6ba2e401bd86b7954'
SCHEMA = 'hepta.hia.public-typed-native-package-source-successor.v1'
STATUS = 'source_support_bound_pending_native_producer'
REGISTRATION = previous.REGISTRATION
MANIFEST, INVENTORY, CALLER, ASSEMBLY = REGISTRATION
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
AGENT_CONTRACT = previous.AGENT_CONTRACT
CHECKOUT_ONLY = previous.CHECKOUT_ONLY
COMPONENT_ADDITIONS = (
    "docs/HIA_EXPLICIT_SOURCE_COMPONENT.md",
    "docs/HIA_NATIVE_WORKER_TYPED_V6_INVENTORY_39_COMPONENT_20261210.json",
    "docs/HIA_NATIVE_WORKER_TYPED_V6_PENDING.json",
    "docs/HIA_PRIMITIVE_SELFHOST_COMPONENT_20261210.json",
    "docs/HIA_PRIMITIVE_SELFHOST_COMPONENT_20261210.md",
    "docs/HIA_PRIMITIVE_SELFHOST_CONTAINER.json",
    "docs/HIA_PUBLIC_D_E_SOURCE_COMPONENT_20261210.json",
    "docs/HIA_PUBLIC_SELFHOST_CONTAINER.json",
    "docs/HIA_PUBLIC_SELFHOST_D_PENDING_20261210.json",
    "docs/HIA_PUBLIC_SELFHOST_RELEASE_COMPONENT_20261210.json",
    "docs/HIA_PUBLIC_SELFHOST_RELEASE_COMPONENT_20261210.md",
    "examples/hia_bootstrap/core_cli/source_input.hepta",
    "examples/hia_bootstrap/core_primitive_json_cli_packer.hepta",
    "examples/hia_bootstrap/core_primitive_json_frontend.hepta",
    "examples/hia_bootstrap/core_public_json_cli_packer.hepta",
    "examples/hia_bootstrap/core_public_json_frontend.hepta",
    "examples/hia_bootstrap/core_public_release_packer.hepta",
    "examples/hia_bootstrap/worker_candidate_typed.hepta",
    "hepta/hia_primitive_program_selfhost.py",
    "hepta/hia_public_program_selfhost.py",
    "tests/test_hia_candidate_typed_native.py",
    "tests/test_hia_explicit_source_component_routing.py",
    "tests/test_hia_explicit_source_input.py",
    "tests/test_hia_primitive_program_selfhost.py",
    "tests/test_hia_public_program_selfhost.py",
    "tools/build_hia_primitive_selfhost.py",
    "tools/build_hia_public_selfhost.py",
    "tools/generate_hia_explicit_source_input.py",
    "tools/generate_hia_primitive_selfhost_cli.py",
    "tools/generate_hia_primitive_selfhost_frontend.py",
    "tools/generate_hia_public_selfhost_cli.py",
    "tools/generate_hia_public_selfhost_frontend.py",
    "tools/generate_hia_public_selfhost_release.py",
    "tools/qualify_hia_public_selfhost_release.py",
)
COMPONENT_CHANGES = (
    "docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json",
    "examples/hia_bootstrap/cli_control.hepta",
    "examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta",
    "examples/hia_bootstrap/core_edit/nominal_constructor_adapter.hepta",
    "examples/hia_bootstrap/nominal_constructor_transport_adapters.hepta",
    "examples/hia_bootstrap/nominal_constructor_transport_tail.hepta",
    "examples/hia_bootstrap/release_member_sources.tsv",
    "examples/hia_bootstrap/release_stage_constructor.hiastd",
    "examples/hia_bootstrap/release_stage_core.hiastd",
    "examples/hia_bootstrap/release_stage_sources.tsv",
    "examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd",
    "examples/hia_bootstrap/source_core_edit_link.hepta",
    "examples/hia_bootstrap/source_core_packed_assets.hepta",
    "examples/hia_bootstrap/source_filter_member.hepta",
    "examples/hia_bootstrap/source_release_stage_plan.hepta",
    "examples/hia_bootstrap/source_sqlite_unit.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_evaluate_full.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_evaluate_intake.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_evaluate_replay.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_native.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_readonly.hepta",
    "examples/hia_bootstrap/source_worker_install_bind.hepta",
    "examples/hia_bootstrap/source_worker_install_bind_v1.hepta",
    "examples/hia_bootstrap/typed_native_coordinator_manifest.hepta",
    "examples/hia_bootstrap/worker_adopt_flow_packer.hepta",
    "examples/hia_bootstrap/worker_artifact_flow_packer.hepta",
    "examples/hia_bootstrap/worker_bootstrap_flow_packer.hepta",
    "examples/hia_bootstrap/worker_candidate_effect.hepta",
    "examples/hia_bootstrap/worker_candidate_flow.hepta",
    "examples/hia_bootstrap/worker_candidate_flow_packer.hepta",
    "examples/hia_bootstrap/worker_candidate_request.hepta",
    "examples/hia_bootstrap/worker_context_flow_packer.hepta",
    "examples/hia_bootstrap/worker_cost_flow_packer.hepta",
    "examples/hia_bootstrap/worker_describe_flow_packer.hepta",
    "examples/hia_bootstrap/worker_discovery_flow_packer.hepta",
    "examples/hia_bootstrap/worker_emit_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_closeout_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_document_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_full_capsule.hepta",
    "examples/hia_bootstrap/worker_evaluate_full_launcher.hepta",
    "examples/hia_bootstrap/worker_evaluate_intake_capsule.hepta",
    "examples/hia_bootstrap/worker_evaluate_intake_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_intake_launcher.hepta",
    "examples/hia_bootstrap/worker_evaluate_proof_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_replay_capsule.hepta",
    "examples/hia_bootstrap/worker_evaluate_replay_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_replay_launcher.hepta",
    "examples/hia_bootstrap/worker_evaluate_run_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_unkeyed_flow_packer.hepta",
    "examples/hia_bootstrap/worker_input_flow_packer.hepta",
    "examples/hia_bootstrap/worker_inspection_flow_packer.hepta",
    "examples/hia_bootstrap/worker_install_evaluate_full.hiastd",
    "examples/hia_bootstrap/worker_install_evaluate_intake.hiastd",
    "examples/hia_bootstrap/worker_install_evaluate_replay.hiastd",
    "examples/hia_bootstrap/worker_install_native.hiastd",
    "examples/hia_bootstrap/worker_install_v1_evaluate_full.hiastd",
    "examples/hia_bootstrap/worker_install_v1_evaluate_intake.hiastd",
    "examples/hia_bootstrap/worker_install_v1_evaluate_replay.hiastd",
    "examples/hia_bootstrap/worker_install_v1_native.hiastd",
    "examples/hia_bootstrap/worker_install_v2_evaluate_full.hiastd",
    "examples/hia_bootstrap/worker_install_v2_evaluate_intake.hiastd",
    "examples/hia_bootstrap/worker_install_v2_evaluate_replay.hiastd",
    "examples/hia_bootstrap/worker_install_v2_native.hiastd",
    "examples/hia_bootstrap/worker_launcher_flow.hepta",
    "examples/hia_bootstrap/worker_launcher_flow_packer.hepta",
    "examples/hia_bootstrap/worker_native_capsule.hepta",
    "examples/hia_bootstrap/worker_read_external_flow_packer.hepta",
    "examples/hia_bootstrap/worker_read_flow_packer.hepta",
    "examples/hia_bootstrap/worker_read_store_flow_packer.hepta",
    "examples/hia_bootstrap/worker_readonly_capsule.hepta",
    "examples/hia_bootstrap/worker_rollback_flow_packer.hepta",
    "examples/hia_bootstrap/worker_verify_flow_packer.hepta",
    "hepta/cli.py",
    "hepta/hia_agent_contract.py",
    "hepta/hia_nominal_program_native.py",
    "hepta/hia_program_selfhost.py",
    "hepta/hia_typed_native_product.py",
    "tools/build_hia_agent_read_page.py",
    "tools/build_hia_core_edit.py",
    "tools/build_hia_json_preflight.py",
    "tools/build_hia_nominal_constructor.py",
    "tools/generate_hia_candidate_json_ingress.py",
    "tools/generate_hia_core_packed_assets.py",
    "tools/generate_hia_mcp_stdio_packer.py",
    "tools/generate_hia_readonly_worker_capsule.py",
    "tools/generate_hia_release_core_recipe.py",
    "tools/generate_hia_release_stage_recipes.py",
    "tools/generate_hia_typed_native_coordinator_manifest.py",
    "tools/generate_hia_worker_candidate_effect.py",
    "tools/generate_hia_worker_candidate_flow.py",
    "tools/generate_hia_worker_candidate_request.py",
    "tools/hia_cli_control_phases.py",
    "tools/hia_core_edit_build_object.S",
    "tools/hia_nominal_constructor.S",
    "tools/hia_selfhost_contract.py",
    "tools/hia_worker_flow_syscalls.S",
    "tools/qualify_hia_typed_native_manifest.py",
)
COMPONENT_NATIVE_CHANGES = (
    "examples/hia_bootstrap/cli_control.hepta",
    "examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta",
    "examples/hia_bootstrap/core_edit/nominal_constructor_adapter.hepta",
    "examples/hia_bootstrap/nominal_constructor_transport_adapters.hepta",
    "examples/hia_bootstrap/nominal_constructor_transport_tail.hepta",
    "examples/hia_bootstrap/release_member_sources.tsv",
    "examples/hia_bootstrap/release_stage_constructor.hiastd",
    "examples/hia_bootstrap/release_stage_core.hiastd",
    "examples/hia_bootstrap/release_stage_sources.tsv",
    "examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd",
    "examples/hia_bootstrap/source_core_edit_link.hepta",
    "examples/hia_bootstrap/source_core_packed_assets.hepta",
    "examples/hia_bootstrap/source_filter_member.hepta",
    "examples/hia_bootstrap/source_release_stage_plan.hepta",
    "examples/hia_bootstrap/source_sqlite_unit.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_evaluate_full.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_evaluate_intake.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_evaluate_replay.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_native.hepta",
    "examples/hia_bootstrap/source_worker_capsule_check_readonly.hepta",
    "examples/hia_bootstrap/source_worker_install_bind.hepta",
    "examples/hia_bootstrap/source_worker_install_bind_v1.hepta",
    "examples/hia_bootstrap/typed_native_coordinator_manifest.hepta",
    "examples/hia_bootstrap/worker_adopt_flow_packer.hepta",
    "examples/hia_bootstrap/worker_artifact_flow_packer.hepta",
    "examples/hia_bootstrap/worker_bootstrap_flow_packer.hepta",
    "examples/hia_bootstrap/worker_candidate_effect.hepta",
    "examples/hia_bootstrap/worker_candidate_flow.hepta",
    "examples/hia_bootstrap/worker_candidate_flow_packer.hepta",
    "examples/hia_bootstrap/worker_candidate_request.hepta",
    "examples/hia_bootstrap/worker_context_flow_packer.hepta",
    "examples/hia_bootstrap/worker_cost_flow_packer.hepta",
    "examples/hia_bootstrap/worker_describe_flow_packer.hepta",
    "examples/hia_bootstrap/worker_discovery_flow_packer.hepta",
    "examples/hia_bootstrap/worker_emit_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_closeout_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_document_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_full_capsule.hepta",
    "examples/hia_bootstrap/worker_evaluate_full_launcher.hepta",
    "examples/hia_bootstrap/worker_evaluate_intake_capsule.hepta",
    "examples/hia_bootstrap/worker_evaluate_intake_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_intake_launcher.hepta",
    "examples/hia_bootstrap/worker_evaluate_proof_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_replay_capsule.hepta",
    "examples/hia_bootstrap/worker_evaluate_replay_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_replay_launcher.hepta",
    "examples/hia_bootstrap/worker_evaluate_run_flow_packer.hepta",
    "examples/hia_bootstrap/worker_evaluate_unkeyed_flow_packer.hepta",
    "examples/hia_bootstrap/worker_input_flow_packer.hepta",
    "examples/hia_bootstrap/worker_inspection_flow_packer.hepta",
    "examples/hia_bootstrap/worker_install_evaluate_full.hiastd",
    "examples/hia_bootstrap/worker_install_evaluate_intake.hiastd",
    "examples/hia_bootstrap/worker_install_evaluate_replay.hiastd",
    "examples/hia_bootstrap/worker_install_native.hiastd",
    "examples/hia_bootstrap/worker_install_v1_evaluate_full.hiastd",
    "examples/hia_bootstrap/worker_install_v1_evaluate_intake.hiastd",
    "examples/hia_bootstrap/worker_install_v1_evaluate_replay.hiastd",
    "examples/hia_bootstrap/worker_install_v1_native.hiastd",
    "examples/hia_bootstrap/worker_install_v2_evaluate_full.hiastd",
    "examples/hia_bootstrap/worker_install_v2_evaluate_intake.hiastd",
    "examples/hia_bootstrap/worker_install_v2_evaluate_replay.hiastd",
    "examples/hia_bootstrap/worker_install_v2_native.hiastd",
    "examples/hia_bootstrap/worker_launcher_flow.hepta",
    "examples/hia_bootstrap/worker_launcher_flow_packer.hepta",
    "examples/hia_bootstrap/worker_native_capsule.hepta",
    "examples/hia_bootstrap/worker_read_external_flow_packer.hepta",
    "examples/hia_bootstrap/worker_read_flow_packer.hepta",
    "examples/hia_bootstrap/worker_read_store_flow_packer.hepta",
    "examples/hia_bootstrap/worker_readonly_capsule.hepta",
    "examples/hia_bootstrap/worker_rollback_flow_packer.hepta",
    "examples/hia_bootstrap/worker_verify_flow_packer.hepta",
    "tools/hia_core_edit_build_object.S",
    "tools/hia_nominal_constructor.S",
    "tools/hia_worker_flow_syscalls.S",
)
DOMAIN_SUPPORT = (
    "tools/hia_public_typed_source_profile.py",
    "tools/hia_public_typed_native_prepare.py",
    "tools/hia_public_typed_source_derivation.py",
    "tools/hia_public_typed_source_history.py",
    "tools/generate_hia_public_typed_source_history.py",
    "tools/derive_hia_public_typed_publication.py",
    "tools/export_hia_public_typed_bootstrap.py",
    "tools/author_hia_public_typed_native_distribution_frontend.py",
    "tests/test_hia_public_typed_source_profile.py",
    "tests/fixtures/hia_public_typed_source_history_v1.json",
    "tests/fixtures/hia_public_typed_source_history_v2.json",
)
OWNER_SUPPORT = (
    "examples/hia_bootstrap/core_public_selfhost_owner.hepta",
    "examples/hia_bootstrap/core_public_selfhost_owner_packer.hepta",
    "tools/hia_public_selfhost_owner.S",
    "examples/hia_bootstrap/release_stage_public_selfhost.hiastd",
    "tools/generate_hia_public_selfhost_owner.py",
    "tools/generate_hia_public_selfhost_owner_release.py",
    "hepta/hia_public_selfhost_native.py",
    "tests/test_hia_public_selfhost_owner.py",
    "docs/HIA_PUBLIC_COMPLETE_NATIVE_OWNER_COMPONENT_20261210.json",
)
JOURNAL_SUPPORT = (
    "tools/qualify_hia_agent_journal_catalog_binding.py",
    "tests/test_hia_agent_journal_catalog_binding.py",
)
JOURNAL_CHANGES = ("examples/hia_bootstrap/agent_journal.hepta",)
PRODUCTION_SELECTOR_SUPPORT = (
    "tools/hia_public_typed_native_contract_production.py",
    "tests/test_hia_public_typed_native_contract_production.py",
)
# Complete existing-source changes from the reviewed native owner and exact
# generated-domain commits. New history sources belong to DOMAIN_SUPPORT.
# An unbound PROFILE_PIN always refuses admission.
GENERATION_CHANGES = (
    "docs/HIA_ARTIFACT_PAGE_MANIFEST_CURRENT_RECORDS.json",
    "docs/HIA_COLD_NATIVE_SOURCE_FILES.json",
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
    "docs/HIA_WORKER_MANIFEST_COMPAT_V1_RECORDS.json",
    "docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json",
    "docs/HIA_WORKER_MANIFEST_DEFAULT_RECORDS.json",
    "examples/hia_bootstrap/artifact_page_manifest_current_tables.hiastd",
    "examples/hia_bootstrap/cold_build_recipe.hiadat",
    "examples/hia_bootstrap/cold_build_sources.hiadat",
    "examples/hia_bootstrap/cold_report_admit.hepta",
    "examples/hia_bootstrap/cold_source_bootstrap_recipe.hiadat",
    "examples/hia_bootstrap/core_cli/arguments.hepta",
    "examples/hia_bootstrap/release_dag.hepta",
    "examples/hia_bootstrap/release_owner.hepta",
    "examples/hia_bootstrap/release_stage_read_adapters/cost.S",
    "examples/hia_bootstrap/release_stage_read_adapters/read-external.S",
    "examples/hia_bootstrap/release_stage_read_adapters/read-store.S",
    "examples/hia_bootstrap/release_stage_read_adapters/read.S",
    "examples/hia_bootstrap/source_artifact_page_manifest_current.hepta",
    "examples/hia_bootstrap/source_release_cold_admit.hepta",
    "examples/hia_bootstrap/source_worker_install_identity.hepta",
    "examples/hia_bootstrap/source_worker_manifest_compat_v1.hepta",
    "examples/hia_bootstrap/source_worker_manifest_current.hepta",
    "examples/hia_bootstrap/source_worker_manifest_default.hepta",
    "examples/hia_bootstrap/worker_install_dag.hepta",
    "examples/hia_bootstrap/worker_install_identity_paths.hiastd",
    "examples/hia_bootstrap/worker_install_owner.hepta",
    "examples/hia_bootstrap/worker_install_v1_dag.hepta",
    "examples/hia_bootstrap/worker_install_v1_owner.hepta",
    "examples/hia_bootstrap/worker_install_v2_dag.hepta",
    "examples/hia_bootstrap/worker_install_v2_owner.hepta",
    "examples/hia_bootstrap/worker_manifest_compat_v1_tables.hiastd",
    "examples/hia_bootstrap/worker_manifest_current_tables.hiastd",
    "examples/hia_bootstrap/worker_manifest_default_tables.hiastd",
    "setup.py",
    "tools/build_hia_default_release.py",
    "tools/generate_hia_cli_control.py",
    "tools/generate_hia_release_extension_catalog.py",
    "tools/generate_hia_release_owner.py",
)
GENERATION_NATIVE_CHANGES = (
    "docs/HIA_ARTIFACT_PAGE_MANIFEST_CURRENT_RECORDS.json",
    "docs/HIA_COLD_NATIVE_SOURCE_FILES.json",
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
    "docs/HIA_WORKER_MANIFEST_COMPAT_V1_RECORDS.json",
    "docs/HIA_WORKER_MANIFEST_DEFAULT_RECORDS.json",
    "examples/hia_bootstrap/artifact_page_manifest_current_tables.hiastd",
    "examples/hia_bootstrap/cold_build_recipe.hiadat",
    "examples/hia_bootstrap/cold_build_sources.hiadat",
    "examples/hia_bootstrap/cold_source_bootstrap_recipe.hiadat",
    "examples/hia_bootstrap/core_cli/arguments.hepta",
    "examples/hia_bootstrap/release_dag.hepta",
    "examples/hia_bootstrap/release_owner.hepta",
    "examples/hia_bootstrap/release_stage_read_adapters/cost.S",
    "examples/hia_bootstrap/release_stage_read_adapters/read-external.S",
    "examples/hia_bootstrap/release_stage_read_adapters/read-store.S",
    "examples/hia_bootstrap/release_stage_read_adapters/read.S",
    "examples/hia_bootstrap/source_artifact_page_manifest_current.hepta",
    "examples/hia_bootstrap/source_release_cold_admit.hepta",
    "examples/hia_bootstrap/source_worker_install_identity.hepta",
    "examples/hia_bootstrap/source_worker_manifest_compat_v1.hepta",
    "examples/hia_bootstrap/source_worker_manifest_current.hepta",
    "examples/hia_bootstrap/source_worker_manifest_default.hepta",
    "examples/hia_bootstrap/worker_install_dag.hepta",
    "examples/hia_bootstrap/worker_install_identity_paths.hiastd",
    "examples/hia_bootstrap/worker_install_owner.hepta",
    "examples/hia_bootstrap/worker_install_v1_dag.hepta",
    "examples/hia_bootstrap/worker_install_v1_owner.hepta",
    "examples/hia_bootstrap/worker_install_v2_dag.hepta",
    "examples/hia_bootstrap/worker_install_v2_owner.hepta",
    "examples/hia_bootstrap/worker_manifest_compat_v1_tables.hiastd",
    "examples/hia_bootstrap/worker_manifest_current_tables.hiastd",
    "examples/hia_bootstrap/worker_manifest_default_tables.hiastd",
)
ADDITIONAL_SUPPORT = tuple(sorted(set(
    (SELF, AUTHOR, TEST, PROFILE, *COMPONENT_ADDITIONS, *DOMAIN_SUPPORT,
     *OWNER_SUPPORT, *JOURNAL_SUPPORT, *PRODUCTION_SELECTOR_SUPPORT))))
RELATION_PATHS = tuple(sorted(set(
    (*REGISTRATION, *COMPONENT_CHANGES, *JOURNAL_CHANGES,
     *GENERATION_CHANGES, AUTHORITY, COLD_FILES))))
NATIVE_CHANGES = tuple(sorted(set(
    (*COMPONENT_NATIVE_CHANGES, *JOURNAL_CHANGES,
     *GENERATION_NATIVE_CHANGES, AUTHORITY, COLD_FILES))))
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def compose_registration(retained):
    originals = {name: retained(name) for name in REGISTRATION}
    require(ADDITIONAL_SUPPORT == tuple(sorted(set(ADDITIONAL_SUPPORT)))
            and not set(ADDITIONAL_SUPPORT).intersection(CHECKOUT_ONLY),
            'public/typed package support domain differs')
    names = [line[8:] for line in originals[MANIFEST].decode().splitlines()
             if line.startswith('include ')]
    require(originals[MANIFEST].endswith(b'\n') and len(names) == len(set(names))
            and not set(names).intersection(ADDITIONAL_SUPPORT),
            'public/typed manifest repeats existing support')
    manifest = originals[MANIFEST] + b''.join(
        ('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT)

    # Keep the explicitly reviewed v6 wire group registration. The same file
    # is consequently not appended a second time to the outer SOURCE_FILES.
    wire = 'examples/hia_bootstrap/worker_candidate_typed.hepta'
    anchor = b"    'examples/hia_bootstrap/worker_candidate_json_ingress.hepta',\n"
    insertion = anchor + ("    " + repr(wire) + ",\n").encode()
    source = originals[INVENTORY]
    require(source.count(anchor) == 1 and insertion not in source,
            'original complete candidate wire group differs')
    source = source.replace(anchor, insertion)
    nodes = [node.value for node in ast.parse(source).body
             if isinstance(node, ast.Assign) and any(
                 isinstance(t, ast.Name) and t.id == 'SOURCE_FILES' for t in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0], ast.Tuple),
            'complete public/typed source inventory differs')
    node = nodes[0]
    require(all((isinstance(v, ast.Constant) and type(v.value) is str)
                or (isinstance(v, ast.Starred) and isinstance(v.value, ast.Name))
                for v in node.elts),
            'public/typed source inventory expression differs')
    appended = tuple(name for name in ADDITIONAL_SUPPORT if name != wire)
    require(not {v.value for v in node.elts if isinstance(v, ast.Constant)}
            .intersection(appended), 'new support already belongs to complete inventory')
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at - 1:at + 1] == b'\n)', 'complete inventory closing delimiter differs')
    inventory = source[:at] + b''.join(
        ('    ' + repr(name) + ',\n').encode() for name in appended) + source[at:]
    before = b'from tools import hia_worker_compat_native_package_successor as audit_successor'
    after = b'from tools import hia_public_typed_native_package_successor as audit_successor'
    require(originals[CALLER].count(before) == 1 and after not in originals[CALLER],
            'public/typed caller predecessor selection differs')
    caller = originals[CALLER].replace(before, after)
    assembly, count = re.subn(rb'(?m)^NATIVE_CAPTURE_PIN = [^\n]+$',
        ('NATIVE_CAPTURE_PIN = ' + repr(pin(caller))).encode(), originals[ASSEMBLY])
    require(count == 1, 'one complete public/typed caller binding required')
    return {MANIFEST: manifest, INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def retained_reader(read, selected):
    require(PROFILE_PIN is not None and pin(canonical(selected)) == PROFILE_PIN,
            'selected complete public/typed profile differs')
    rows = selected['source_relations']
    originals = {name: roundtrip(read(name), row) for name, row in rows.items()}

    def retained(name):
        raw = read(name)
        if name in originals:
            require(pin(raw) == rows[name]['after'],
                    'current public/typed source changed: ' + name)
            return originals[name]
        return raw

    return retained


def native_state(read, retained, predecessor):
    authority_raw, cold_raw = read(AUTHORITY), read(COLD_FILES)
    require(domain.inverse_authority(authority_raw) == retained(AUTHORITY)
            and domain.inverse_cold(cold_raw) == retained(COLD_FILES),
            'public/typed complete source domain inverse differs')
    paths, cold_paths = json.loads(authority_raw)['paths'], json.loads(cold_raw)['files']
    old_paths = json.loads(retained(AUTHORITY))['paths']
    require(len(paths) == len(set(paths)) == domain.SOURCE_COUNT
            and len(cold_paths) == len(set(cold_paths)) == domain.SOURCE_COUNT - 1
            and set(paths) == set(cold_paths) | {CONTRACT}
            and set(paths) - set(old_paths) == set(domain.ADDITIONS)
            and set(domain.ADDITIONS) <= set(ADDITIONAL_SUPPORT),
            'public/typed package and native domains differ')
    physical_additions = domain.checked_additions(ROOT)
    require(physical_additions == {name: pin(read(name)) for name in domain.ADDITIONS},
            'public/typed added sources differ from their physical capture')
    contract = read(CONTRACT)
    require(contract == retained(CONTRACT),
            'pending public/typed package cannot admit a new native producer output')
    changed = sorted(name for name in old_paths if read(name) != retained(name))
    require(changed == list(NATIVE_CHANGES),
            'public/typed package changed an unreviewed native input')
    prior = predecessor['native_production']
    require(prior['native_contract_provenance_bound'] is True
            and prior['native_contract'] == pin(contract)
            and prior['source_head'] == previous.production.SOURCE_HEAD
            and all(prior[k] is False for k in
                    ('whole_cold_qualified', 'whole_native_delivery_qualified')),
            'complete CP predecessor actual production differs')
    historical = tuple(dict.fromkeys((*previous.NATIVE_OUTPUTS, *previous.ADDITIONAL_SUPPORT)))
    require(not set(historical).intersection(RELATION_PATHS)
            and all(read(name) == retained(name) for name in historical),
            'public/typed source integration changed retained CP production support')
    return {
        'status': 'pending_same_source_native_producer', 'production_record': None,
        'source_domain': domain.PROFILE,
        'authority': pin(authority_raw), 'cold_catalog': pin(cold_raw),
        'authority_count': len(paths), 'cold_count': len(cold_paths),
        'reviewed_changed_native_sources': changed,
        'added_native_sources': physical_additions,
        'retained_CP_production': prior,
        'retained_CP_production_evidence': predecessor['production_evidence'],
        'retained_CP_native_outputs': {n: pin(read(n)) for n in previous.NATIVE_OUTPUTS},
        'retained_CP_support': {n: pin(read(n)) for n in previous.ADDITIONAL_SUPPORT},
        'actual_existing_contract': pin(contract),
        'source_pins': {n: pin(read(n)) for n in sorted(cold_paths)},
        'existing_contract_qualifies_current_sources': False,
        'historical_production_reused': False,
    }


def profile(read):
    captured = {}

    def take(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw,
                'public/typed package input changed during capture: ' + name)
        captured[name] = raw
        return raw

    try:
        require(take(SELF) == EXECUTED_SOURCE,
                'public/typed package reader differs from its executing source')
        raw = take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete public/typed package profile differs')
        selected = previous.production.unique(raw)
        require(canonical(selected) == raw and set(selected) == {
            'schema', 'status', 'base_commit', 'predecessor_profile',
            'additional_sdist_support', 'source_relations', 'support_source_pins',
            'native_state', 'checkout_only_sources_read', 'physical_capture_rewritten',
            'native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified'}
            and selected['schema'] == SCHEMA and selected['status'] == STATUS
            and selected['base_commit'] == BASE_COMMIT
            and selected['predecessor_profile'] ==
                {'path': previous.PROFILE, **previous.PROFILE_PIN}
            and selected['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
            and selected['checkout_only_sources_read'] == []
            and all(selected[k] is False for k in
                    ('physical_capture_rewritten', 'native_execution_claimed',
                     'whole_cold_qualified', 'whole_native_delivery_qualified')),
            'public/typed package changed its pending source-only scope')
        require(set(selected['source_relations']) == set(RELATION_PATHS)
                and all(row['path'] == name for name, row in selected['source_relations'].items())
                and not set(RELATION_PATHS).intersection(CHECKOUT_ONLY),
                'public/typed complete relation domain differs')
        require(set(selected['support_source_pins']) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE},
                'public/typed support pin domain differs')
        for name, expected in selected['support_source_pins'].items():
            require(pin(take(name)) == expected, 'current public/typed support differs: ' + name)
        retained = retained_reader(take, selected)
        require(compose_registration(retained) == {name: take(name) for name in REGISTRATION},
                'public/typed registration changed another complete source statement')
        prior = previous.profile(retained)
        require(native_state(take, retained, prior) == selected['native_state'],
                'public/typed pending source identity differs')
        require(not set(captured).intersection(CHECKOUT_ONLY),
                'checkout observer leaked into public/typed package')
        return selected
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw,
                    'public/typed input changed at terminal readback: ' + name)


def require_current_native_production(read):
    profile(read)
    raise ValueError('public/typed package is pending its actual same-source native producer')


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_reader(read, selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)),
            'public/typed predecessor manifest differs')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT),
            'public/typed support was already registered')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['current_contract'] = pin(read(AGENT_CONTRACT))
    result['public_typed_native_package_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN}, 'status': STATUS,
        'physical_manifest': pin(read(MANIFEST)), 'physical_caller': pin(read(CALLER)),
        'native_authority_count': selected['native_state']['authority_count'],
        'cold_source_count': selected['native_state']['cold_count'],
        'native_production_pending': True,
        'prior_CP_production_is_current_authority': False,
        'reviewed_changed_native_sources': list(NATIVE_CHANGES),
        'added_native_sources': list(domain.ADDITIONS),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    return result

