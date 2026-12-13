"""Admit current registrations while retaining exact v1 comparison inputs.

The v2 caller reader captures every real current file and its own versioned
profile. Only the retained leaf comparisons receive the complete original v1
reader and manifest. No original test or v1 fixture is changed.
"""
from __future__ import annotations
from hashlib import sha1
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_encoder_caller as current
SELF = 'tools/hia_current_caller_registration.py'
TEST = 'tests/test_hia_current_caller_registration.py'
MANIFEST = 'MANIFEST.in'
READER_PIN = {'bytes': 28335, 'sha256': '953266dd918e7c43fe572bf96d59bc3767baa47c0ab6a7cb957f716b054b0e97'}
READER_BLOB = 'f962cd432382fc9020de28bc3c2d068ad3b7a4ee'
MANIFEST_PIN = {'bytes': 241292, 'sha256': '739a39e41a82c370ab2ecc9e49ff78505782d2cf8af380a965390102661f3e5d'}
MANIFEST_BLOB = 'ab0ff7c4e66a0f79f42462bb5b507a34da0b1ce1'
ADDITIONS = b'\n# Current integrated service comparison for the retained behavior controls.\ninclude tools/hia_behavior_integrated_service_successor.py\ninclude tests/fixtures/hia_behavior_integrated_service_successor_v1.json\ninclude tests/test_hia_behavior_integrated_service_successor.py\n\n# CLI platform metadata and complete retained comparison inputs.\ninclude tests/test_hia_cli_discovery_platform_metadata.py\ninclude tests/test_hia_cli_discovery_platform_history.py\ninclude tests/fixtures/hia_cli_discovery_platform_history_v1.json\ninclude tools/hia_cli_discovery_platform_history.py\ninclude tools/generate_hia_cli_discovery_platform_history.py\n\n# Complete current caller admission and explicitly retained source controls.\ninclude docs/HIA_CURRENT_CALLER_SOURCE_GATE.md\ninclude tests/test_hia_current_caller_source_gate.py\ninclude tests/fixtures/hia_current_caller_source_gate_v1.json\ninclude tests/fixtures/hia_current_caller_retained_sources_v1.json.gz\ninclude tools/hia_current_caller_source_gate.py\ninclude tools/generate_hia_current_caller_source_gate.py\n\n# Additive current registration over the retained complete caller reader.\ninclude tools/hia_current_caller_registration.py\ninclude tests/test_hia_current_caller_registration.py\ninclude tests/fixtures/hia_current_encoder_caller_v2.json\n\n# Execute the original CLI source inventory with explicit current platform input.\ninclude tools/hia_cli_discovery_platform_scope.py\ninclude tools/run_hia_cli_discovery_platform_source.py\n\n# Current native ARM64, keyword compiler and Worker selection implementation.\ninclude docs/HIA_NATIVE_ARM64_COMPONENTS.md\ninclude docs/HIA_NATIVE_ARM64_PIPELINE.md\ninclude docs/HIA_NATIVE_MCP_SELFHOST_SELECTION.md\ninclude docs/HIA_NATIVE_WORKER_COMPILER_CAPTURE.md\ninclude docs/HIA_NATIVE_WORKER_COMPILER_SELECTION.md\ninclude docs/HIA_SELFHOST_KEYWORD_MODULES_V1.md\ninclude docs/HIA_SELFHOST_KEYWORD_MODULES_V2.md\ninclude examples/hia_bootstrap/arm64_container_input.hepta\ninclude examples/hia_bootstrap/arm64_encoding.hepta\ninclude examples/hia_bootstrap/arm64_object_container.hepta\ninclude examples/hia_bootstrap/arm64_pipeline_input.hepta\ninclude examples/hia_bootstrap/arm64_pipeline_packer.hepta\ninclude examples/hia_bootstrap/arm64_scalar_lowering.hepta\ninclude examples/hia_bootstrap/arm64_scalar_packet.hepta\ninclude examples/hia_bootstrap/release_stage_arm64_scalar.hiastd\ninclude examples/hia_bootstrap/release_stage_keyword.hiastd\ninclude examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta\ninclude examples/hia_bootstrap/selfhost_keyword_core.hepta\ninclude examples/hia_bootstrap/selfhost_keyword_table.hepta\ninclude examples/hia_bootstrap/worker_compiler_capture.hepta\ninclude examples/hia_bootstrap/worker_compiler_capture_packer.hepta\ninclude examples/hia_bootstrap/worker_compiler_selection.hepta\ninclude hepta/hia_arm64_encoding_native.py\ninclude hepta/hia_arm64_object_container_native.py\ninclude hepta/hia_arm64_scalar_lowering_native.py\ninclude hepta/hia_arm64_scalar_native.py\ninclude hepta/hia_arm64_scalar_native_lowering.py\ninclude hepta/hia_arm64_scalar_native_object.py\ninclude hepta/hia_arm64_scalar_packet_native.py\ninclude tests/fixtures/hia_cli_custody_retained_sources_v1.json.gz\ninclude tests/fixtures/hia_cli_custody_source_gate_v1.json\ninclude tests/fixtures/hia_keyword_source_history_v1.json\ninclude tests/fixtures/hia_merged_keyword_table_v2.json\ninclude tests/fixtures/hia_merged_keyword_table_v3.json\ninclude tests/test_hia_arm64_current_packet.py\ninclude tests/test_hia_arm64_encoding_native.py\ninclude tests/test_hia_arm64_object_container_native.py\ninclude tests/test_hia_arm64_pipeline.py\ninclude tests/test_hia_arm64_pipeline_release.py\ninclude tests/test_hia_arm64_scalar_lowering_native.py\ninclude tests/test_hia_arm64_scalar_packet_native.py\ninclude tests/test_hia_cli_custody_source_gate.py\ninclude tests/test_hia_keyword_current.py\ninclude tests/test_hia_keyword_source_history.py\ninclude tests/test_hia_mcp_selfhost_native.py\ninclude tests/test_hia_mcp_selfhost_profile.py\ninclude tests/test_hia_mcp_selfhost_reference.py\ninclude tests/test_hia_merged_keyword_controls.py\ninclude tests/test_hia_selfhost_keyword_delivery.py\ninclude tests/test_hia_selfhost_keyword_modules.py\ninclude tests/test_hia_current_native_release_catalog.py\ninclude tests/test_hia_worker_compiler_capture.py\ninclude tests/test_hia_worker_compiler_selection.py\ninclude tools/build_hia_arm64_encoding.py\ninclude tools/build_hia_arm64_object_container.py\ninclude tools/build_hia_arm64_scalar_lowering.py\ninclude tools/build_hia_arm64_scalar_packet.py\ninclude tools/build_hia_keyword_current.py\ninclude tools/build_hia_selfhost_keyword_bundle.py\ninclude tools/generate_hia_arm64_encoding.py\ninclude tools/generate_hia_arm64_object_container.py\ninclude tools/generate_hia_arm64_pipeline.py\ninclude tools/generate_hia_arm64_pipeline_release.py\ninclude tools/generate_hia_arm64_scalar_packet.py\ninclude tools/generate_hia_cli_custody_source_gate.py\ninclude tools/generate_hia_keyword_release.py\ninclude tools/generate_hia_keyword_source_history.py\ninclude tools/generate_hia_selfhost_keyword_modules.py\ninclude tools/generate_hia_worker_compiler_capture.py\ninclude tools/generate_hia_worker_compiler_selection.py\ninclude tools/hia_cli_custody_source_gate.py\ninclude tools/hia_keyword_history_child.py\ninclude tools/hia_keyword_source_history.py\ninclude tools/hia_merged_keyword_controls.py\ninclude tools/hia_selfhost_keyword_cases.py\ninclude tools/hia_selfhost_keyword_child.py\ninclude tools/hia_selfhost_keyword_child_v2.py\ninclude tools/hia_selfhost_keyword_current_cases.py\ninclude tools/hia_selfhost_keyword_delivery.py\ninclude tools/hia_selfhost_keyword_delivery_cases.py\ninclude tools/hia_selfhost_keyword_names.py\ninclude tools/qualify_hia_arm64_pipeline.py\ninclude tools/qualify_hia_current_arm64_components.py\ninclude tools/qualify_hia_keyword_current_components.py\ninclude tools/qualify_hia_mcp_selfhost_profile.py\ninclude tools/qualify_hia_selfhost_keyword_bundle.py\ninclude tools/qualify_hia_worker_compiler_capture.py\ninclude tools/qualify_hia_worker_compiler_selection.py\n\n# Native selected compiler process construction and release.\ninclude docs/HIA_NATIVE_WORKER_COMPILER_PRODUCT.md\ninclude examples/hia_bootstrap/release_stage_worker_compiler.hiastd\ninclude examples/hia_bootstrap/worker_compiler_product.hepta\ninclude examples/hia_bootstrap/worker_compiler_product_bind.hepta\ninclude examples/hia_bootstrap/worker_compiler_product_packer.hepta\ninclude tests/test_hia_worker_compiler_product.py\ninclude tools/generate_hia_worker_compiler_product.py\ninclude tools/generate_hia_worker_compiler_product_bind.py\ninclude tools/generate_hia_worker_compiler_release.py\ninclude tools/qualify_hia_worker_compiler_product.py\n\n# Explicit current native source profile and complete stage38 physical comparison.\ninclude tools/hia_native_continuation_source.py\ninclude tools/hia_native_continuation_prepare.py\ninclude tools/generate_hia_native_continuation_source.py\ninclude tools/capture_hia_native_continuation_source_manifest.py\ninclude tests/test_hia_native_continuation_source.py\ninclude tests/test_hia_native_continuation_prepare.py\ninclude tests/test_hia_native_continuation_registration.py\ninclude tests/test_hia_cli_discovery_installed_scope.py\ninclude tests/fixtures/hia_native_continuation_source_v1.json\ninclude tests/fixtures/hia_native_continuation_retained_v1.json.gz\n\n# Native call proof, Read encoding, borrowed workspaces and selected compiler components.\ninclude docs/HIA_BORROWED_NATIVE_COMPONENT_V1.json\ninclude docs/HIA_BORROWED_NATIVE_WORKSPACE_V1.md\ninclude docs/HIA_NATIVE_WORKER_COMPILER_BOUND.md\ninclude docs/HIA_NATIVE_WORKER_COMPILER_RECEIPTS.md\ninclude docs/HIA_SCALAR_HELPER_NATIVE_COMPONENT_V1.json\ninclude docs/HIA_SCALAR_HELPER_NATIVE_WORKSPACE_V1.md\ninclude examples/hia_bootstrap/borrowed_module_frontend.hepta\ninclude examples/hia_bootstrap/borrowed_module_linker.hepta\ninclude examples/hia_bootstrap/borrowed_module_object.hepta\ninclude examples/hia_bootstrap/borrowed_workspace_internal.hepta\ninclude examples/hia_bootstrap/borrowed_workspace_packer.hepta\ninclude examples/hia_bootstrap/borrowed_workspace_projector.hepta\ninclude examples/hia_bootstrap/release_stage_borrowed_workspace.hiastd\ninclude examples/hia_bootstrap/release_stage_scalar_helper_workspace.hiastd\ninclude examples/hia_bootstrap/release_stage_worker_compiler_bound.hiastd\ninclude examples/hia_bootstrap/release_stage_worker_compiler_report.hiastd\ninclude examples/hia_bootstrap/safe_core_call_binder.hepta\ninclude examples/hia_bootstrap/safe_core_call_projector.hepta\ninclude examples/hia_bootstrap/scalar_helper_module_frontend.hepta\ninclude examples/hia_bootstrap/scalar_helper_module_object.hepta\ninclude examples/hia_bootstrap/scalar_helper_workspace_projector.hepta\ninclude examples/hia_bootstrap/worker_compiler_bound.hepta\ninclude examples/hia_bootstrap/worker_compiler_bound_packer.hepta\ninclude examples/hia_bootstrap/worker_compiler_build_observation.hepta\ninclude examples/hia_bootstrap/worker_compiler_emit_receipt.hepta\ninclude examples/hia_bootstrap/worker_compiler_report.hepta\ninclude examples/hia_bootstrap/worker_compiler_retained_build.hepta\ninclude examples/hia_bootstrap/worker_read_native_entry_packer.hepta\ninclude hepta/hia_safe_core_call_binder_native.py\ninclude hepta/hia_safe_core_call_projector_native.py\ninclude hepta/hia_safe_core_calls.py\ninclude hepta/hia_safe_core_calls_elf.py\ninclude hepta/hia_safe_core_calls_loaded.py\ninclude hepta/hia_safe_core_calls_native.py\ninclude tests/fixtures/hia_borrowed_draft_history_v1.json\ninclude tests/fixtures/hia_scalar_helper_draft_history_v1.json\ninclude tests/hia_borrowed_pipeline_observer.py\ninclude tests/hia_scalar_helper_buffer_observer.py\ninclude tests/test_hia_borrowed_pipeline.py\ninclude tests/test_hia_cli_discovery_vm_preparation.py\ninclude tests/test_hia_native_component_catalog.py\ninclude tests/test_hia_safe_core_call_binder_native.py\ninclude tests/test_hia_safe_core_calls.py\ninclude tests/test_hia_safe_core_calls_native.py\ninclude tests/test_hia_scalar_helper_workspace.py\ninclude tests/test_hia_worker_compiler_bound.py\ninclude tests/test_hia_worker_compiler_report.py\ninclude tools/generate_hia_borrowed_history.py\ninclude tools/generate_hia_borrowed_module_frontend.py\ninclude tools/generate_hia_borrowed_module_linker.py\ninclude tools/generate_hia_borrowed_module_object.py\ninclude tools/generate_hia_borrowed_pipeline.py\ninclude tools/generate_hia_borrowed_release.py\ninclude tools/generate_hia_borrowed_workspace.py\ninclude tools/generate_hia_safe_core_call_binder.py\ninclude tools/generate_hia_safe_core_call_projector.py\ninclude tools/generate_hia_scalar_helper_history.py\ninclude tools/generate_hia_scalar_helper_module_frontend.py\ninclude tools/generate_hia_scalar_helper_module_object.py\ninclude tools/generate_hia_scalar_helper_release.py\ninclude tools/generate_hia_scalar_helper_workspace.py\ninclude tools/generate_hia_worker_compiler_bound.py\ninclude tools/generate_hia_worker_compiler_bound_release.py\ninclude tools/generate_hia_worker_compiler_receipts.py\ninclude tools/generate_hia_worker_compiler_report.py\ninclude tools/generate_hia_worker_compiler_report_release.py\ninclude tools/generate_hia_worker_read_native_entry.py\ninclude tools/hia_borrowed_history.py\ninclude tools/hia_borrowed_module_support.py\ninclude tools/hia_borrowed_pipeline_cases.py\ninclude tools/hia_cli_discovery_vm_preparation.py\ninclude tools/hia_retained_git_sources.py\ninclude tools/hia_scalar_helper_cases.py\ninclude tools/hia_worker_compiler_bound_syscalls.S\ninclude tools/qualify_hia_borrowed_native.py\ninclude tools/qualify_hia_safe_core_calls_native.py\ninclude tools/qualify_hia_scalar_helper_native.py\ninclude tools/qualify_hia_worker_compiler_bound.py\ninclude tools/qualify_hia_worker_compiler_report.py\ninclude tools/qualify_hia_worker_read_native_entry.py\ninclude docs/HIA_NATIVE_COMPONENT_CATALOG_V1.json\n'
ORIGINAL_PROFILE_ASSIGNMENT = "PROFILE_PIN = {'bytes': 60595, 'sha256': 'dcf6972bf1ccd53b3dc72d7ad40565a9cc196603b023743535dacf8dd9a7c8fe'}"
READER_CHANGES = (("PROFILE = 'tests/fixtures/hia_current_encoder_caller_v1.json'",
  "PROFILE = 'tests/fixtures/hia_current_encoder_caller_v2.json'"),
 ("SCHEMA = 'hepta.hia.current-encoder-caller.v1'", "SCHEMA = 'hepta.hia.current-encoder-caller.v2'"),
 ('SUPPORT = (SELF, TEST, PROFILE)', "SUPPORT = (SELF, TEST, 'tests/fixtures/hia_current_encoder_caller_v1.json')"),
 ('            self.leaf, self.leaf_relation = leaf, leaf.relation(self.take)\n'
  '            self.previous = leaf.PreviousInputs(self.physical, self.leaf_relation)',
  '            from tools import hia_current_caller_registration as registration\n'
  '            encoder.loaded_functions(registration, self.take(registration.SELF))\n'
  '            self.registration = registration.Registration(self.physical)\n'
  '            self.leaf, self.leaf_relation = leaf, leaf.relation(self.registration.take)\n'
  '            self.previous = leaf.PreviousInputs(self.registration, self.leaf_relation)'),
 ('        self.physical.verify()\n',
  '        self.physical.verify()\n'
  "        if self.source_profile == 'scalar-leaf1890':\n"
  '            from tools import hia_current_caller_registration as registration\n'
  '            encoder.loaded_functions(registration, self.take(registration.SELF))\n'
  '            require(type(self.registration) is registration.Registration\n'
  '                    and self.registration.capture is self.physical\n'
  '                    and self.previous.capture is self.registration,\n'
  "                    'current registration lost its actual source owner')\n"
  '            self.registration.verify()\n'),
 ("SOURCE_BASE = 'c70309069c56a222cd08d1cea93c6a50d159deb7'\n"
  "SUPPORT = (SELF, TEST, 'tests/fixtures/hia_current_encoder_caller_v1.json')\n"
  "SOURCE_PROFILES = {'encoder1885': (1885, 1884), 'scalar-leaf1890': (1890, 1889)}\n"
  'QUALIFICATION = {\n'
  "    'physical_capture_rewritten': False,\n",
  "SOURCE_BASE = 'c70309069c56a222cd08d1cea93c6a50d159deb7'\n"
  "SUPPORT = (SELF, TEST, 'tests/fixtures/hia_current_encoder_caller_v1.json')\n"
  "SOURCE_PROFILES = {'encoder1885': (1885, 1884), 'scalar-leaf1890': (1890, 1889),\n"
  "                   'native-continuation1908-stage41': (1908, 1907)}\n"
  'QUALIFICATION = {\n'
  "    'physical_capture_rewritten': False,\n"),
 ("                and len(value['ordinary_additions']) == len(set(value['ordinary_additions'])) == 20,\n"
  "                'complete current test plans differ')\n"
  '        self.leaf = None\n'
  '        self.leaf_relation = None\n',
  "                and len(value['ordinary_additions']) == len(set(value['ordinary_additions'])) == 20,\n"
  "                'complete current test plans differ')\n"
  '        self.continuation = None\n'
  '        self.leaf = None\n'
  '        self.leaf_relation = None\n'),
 ('            self.leaf, self.leaf_relation = leaf, leaf.relation(self.registration.take)\n'
  '            self.previous = leaf.PreviousInputs(self.registration, self.leaf_relation)\n'
  '            self.encoder_relation = encoder.relation(self.previous.take)\n'
  '        else:\n',
  '            self.leaf, self.leaf_relation = leaf, leaf.relation(self.registration.take)\n'
  '            self.previous = leaf.PreviousInputs(self.registration, self.leaf_relation)\n'
  '            self.encoder_relation = encoder.relation(self.previous.take)\n'
  "        elif self.source_profile == 'native-continuation1908-stage41':\n"
  '            from tools import hia_native_continuation_source as native\n'
  '            from tools import hia_scalar_leaf_native_prepare as leaf\n'
  '            from tools import hia_current_caller_registration as registration\n'
  '            encoder.loaded_functions(native, self.take(native.SELF))\n'
  '            encoder.loaded_functions(leaf, self.take(leaf.SELF))\n'
  '            encoder.loaded_functions(registration, self.take(registration.SELF))\n'
  '            self.registration = registration.Registration(self.physical)\n'
  '            self.continuation = native.SourceInputs(self.root, read=self.take)\n'
  "            require(self.continuation.spec['release']['stages'] == 41,\n"
  "                    'current native continuation release domain differs')\n"
  '            self.leaf, self.leaf_relation = leaf, leaf.relation(self.continuation.retained)\n'
  '            self.previous = leaf.PreviousInputs(native.Stage38Inputs(self.continuation), self.leaf_relation)\n'
  '            self.encoder_relation = encoder.relation(self.previous.take)\n'
  '        else:\n'),
 ('        self.registered = all(self.manifest.count(name) == self.inventory.count(name) == 1\n'
  '                              for name in SUPPORT)\n'
  "        if self.source_profile == 'scalar-leaf1890':\n"
  "            require(self.registered, 'combined current caller support is not registered')\n"
  '        self.roles = caller.roles(self.take(caller.CONTRACT))\n',
  '        self.registered = all(self.manifest.count(name) == self.inventory.count(name) == 1\n'
  '                              for name in SUPPORT)\n'
  "        if self.source_profile in ('scalar-leaf1890', 'native-continuation1908-stage41'):\n"
  "            require(self.registered, 'combined current caller support is not registered')\n"
  '        self.roles = caller.roles(self.take(caller.CONTRACT))\n'),
 ("                    'current registration lost its actual source owner')\n"
  '            self.registration.verify()\n'
  '\n'
  '    def current_contract(self):\n',
  "                    'current registration lost its actual source owner')\n"
  '            self.registration.verify()\n'
  "        elif self.source_profile == 'native-continuation1908-stage41':\n"
  '            from tools import hia_native_continuation_source as native\n'
  '            from tools import hia_current_caller_registration as registration\n'
  '            encoder.loaded_functions(native, self.take(native.SELF))\n'
  '            encoder.loaded_functions(registration, self.take(registration.SELF))\n'
  '            require(type(self.continuation) is native.SourceInputs\n'
  '                    and self.continuation.root == self.root\n'
  '                    and type(self.previous.capture) is native.Stage38Inputs\n'
  '                    and self.previous.capture.source_inputs is self.continuation\n'
  "                    and tuple(self.continuation.spec['native']['authority_paths']) == self.native\n"
  "                    and tuple(self.continuation.spec['native']['cold_paths']) == self.cold\n"
  '                    and type(self.registration) is registration.Registration\n'
  '                    and self.registration.capture is self.physical,\n'
  "                    'current continuation source comparison lost its physical owner')\n"
  '            self.registration.verify()\n'
  '            self.continuation.verify()\n'
  '\n'
  '    def current_contract(self):\n'))

EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical = current.require, current.pin, current.canonical


def git_blob(raw):
    return sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def manifest_predecessor(raw):
    require(type(raw) is bytes and ADDITIONS and raw.endswith(ADDITIONS),
            'current manifest has unreviewed or incomplete additions')
    previous = raw[:-len(ADDITIONS)]
    require(pin(previous) == MANIFEST_PIN and git_blob(previous) == MANIFEST_BLOB,
            'complete original manifest identity differs')
    old = current.package.manifest_names(previous)
    added = current.package.manifest_names(ADDITIONS)
    actual = current.package.manifest_names(raw)
    require(len(added) == len(set(added)) and not set(old).intersection(added)
            and actual == old + added and SELF in added and TEST in added
            and current.PROFILE in added and previous + ADDITIONS == raw,
            'current registration is not a complete additive manifest')
    return previous


def reader_predecessor(raw):
    require(type(raw) is bytes and raw == current.EXECUTED_SOURCE
            and (ROOT / current.SELF).read_bytes() == raw,
            'v2 reader differs from its executing source')
    normalized = current.encoder.template(raw)
    before = normalized.decode()
    for old, new in reversed(READER_CHANGES):
        require(before.count(new) == 1, 'complete v2 reader inverse anchor differs')
        before = before.replace(new, old, 1)
    require(before.count('PROFILE_PIN = None') == 1, 'complete v1 reader binding differs')
    before = before.replace('PROFILE_PIN = None', ORIGINAL_PROFILE_ASSIGNMENT).encode()
    require(pin(before) == READER_PIN and git_blob(before) == READER_BLOB,
            'complete original v1 caller reader differs')
    replay = current.encoder.template(before).decode()
    for old, new in READER_CHANGES:
        require(replay.count(old) == 1, 'complete v2 reader forward anchor differs')
        replay = replay.replace(old, new, 1)
    require(replay.encode() == normalized, 'complete v2 reader forward replay differs')
    return before


class Registration:
    def __init__(self, capture):
        self.capture = capture
        require(capture.root == ROOT and capture.take(SELF) == EXECUTED_SOURCE,
                'registration reader differs from complete actual source')
        self.actual = capture.take(MANIFEST)
        self.previous = manifest_predecessor(self.actual)
        self.reader = capture.take(current.SELF)
        self.previous_reader = reader_predecessor(self.reader)
        self.report = {'scope': 'ACTUAL_V2_CALLER_WITH_EXPLICIT_AD80_COMPARISONS',
            'current_manifest': pin(self.actual), 'comparison_manifest': MANIFEST_PIN,
            'comparison_manifest_git_blob': MANIFEST_BLOB,
            'current_reader': pin(self.reader), 'comparison_reader': READER_PIN,
            'comparison_reader_git_blob': READER_BLOB,
            'additional_paths': list(current.package.manifest_names(ADDITIONS)),
            'complete_inverse_verified': True, 'complete_forward_replay_verified': True,
            'physical_capture_rewritten': False, 'original_assertions_rewritten': False,
            'historical_qualification_transferred': False,
            'qualification': dict(current.QUALIFICATION)}
        self._state = (capture, self.actual, self.previous, self.reader,
                       self.previous_reader, canonical(self.report))
        self.verify()

    def take(self, name):
        raw = self.capture.take(name)
        if name == MANIFEST:
            require(raw == self.actual and manifest_predecessor(raw) == self.previous,
                    'current manifest comparison changed')
            return self.previous
        if name == current.SELF:
            require(raw == self.reader and reader_predecessor(raw) == self.previous_reader,
                    'current reader comparison changed')
            return self.previous_reader
        return raw

    def verify(self):
        require((self.capture, self.actual, self.previous, self.reader,
                 self.previous_reader, canonical(self.report)) == self._state
                and self.capture.take(SELF) == EXECUTED_SOURCE
                and self.capture.take(MANIFEST) == self.actual
                and manifest_predecessor(self.actual) == self.previous
                and self.capture.take(current.SELF) == self.reader
                and reader_predecessor(self.reader) == self.previous_reader,
                'current registration custody or comparison changed')
