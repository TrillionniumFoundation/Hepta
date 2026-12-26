"""Qualify complete original lowering callers with retained control disabled."""
from __future__ import annotations
import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager, nullcontext
from threading import RLock
from contextvars import ContextVar
import ctypes
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import sys
import struct
import time
import traceback
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
from tools.qualify_hia_machine_encoding_native_callers import ORIGINAL_MODULES, flatten, strict_pass
from hepta.hia_machine_object_selection import (
    SELECTOR, ABI_SOURCE, checked_abi, source_names, installed_machine_object, active_machine_object)
from hepta.hia_machine_object_native import NativeMachineObject
from hepta.hia_core_lowering_native import LoweringSession
from hepta import hia_program_native as backend, hia_machine_elf as elf

COMPONENT_MODULES = ('tests.test_hia_machine_object_native',)
CORE_MODULES = (
    'tests.test_hia_program_native', 'tests.test_hia_program_native_review',
    'tests.test_hia_machine_lowering_edges', 'tests.test_hia_native_byte_abi',
)
ORIGINAL_IDS = [
    "tests.test_hia_machine_x64.EncoderExecutionTests.test_all_general_registers_rex_arithmetic_shifts_conditions_and_internal_calls",
    "tests.test_hia_machine_x64.EncoderExecutionTests.test_external_allocator_relocations_resolve_with_only_ld",
    "tests.test_hia_machine_x64.EncoderExecutionTests.test_independent_elf_and_isa_tools_accept_output",
    "tests.test_hia_machine_x64.EncoderExecutionTests.test_memory_sib_displacements_lea_and_low_byte_rex",
    "tests.test_hia_machine_x64.EncoderStructuralTests.test_elf_symbol_order_and_stack_flags",
    "tests.test_hia_machine_x64.EncoderStructuralTests.test_invalid_registers_immediates_labels_and_relocations_reject",
    "tests.test_hia_machine_x64.EncoderStructuralTests.test_relocation_and_local_branches_are_deterministic",
    "tests.test_hia_machine_plan.MachinePlanExecutionTests.test_immediate_boundaries_and_live_flags_on_real_machine",
    "tests.test_hia_machine_plan.MachinePlanExecutionTests.test_independent_scratch_selection_and_layout_observations",
    "tests.test_hia_machine_plan.MachinePlanExecutionTests.test_requested_alignment_survives_elf_linking_and_loading",
    "tests.test_hia_machine_plan.MachinePlanValidationTests.test_default_plan_is_byte_identical_and_plan_changes_are_sealed",
    "tests.test_hia_machine_plan.MachinePlanValidationTests.test_each_choice_is_explicit_and_core_bound",
    "tests.test_hia_machine_plan.MachinePlanValidationTests.test_encoder_rejects_unreviewed_registers_and_choices",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_assigned_arithmetic_retains_overflow_abort",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_assigned_indices_retain_trap_before_partial_memory_write",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_assigned_scalars_and_disjoint_register_reuse",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_caller_mutation_after_lifetime_check_cannot_change_emitted_registers",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_changed_plans_preserve_requested_loaded_symbol_alignment",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_cmov_preserves_signed_unsigned_boolean_and_unit_value_representations",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_cmov_selects_both_full_width_values_under_all_plans",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_failed_campaign_arm_retains_all_attempts_and_costs",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_independent_sysv_witness_preserves_all_callee_saved_registers_and_stack_arguments",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_permuted_backedges_and_reordered_blocks_preserve_staged_inputs",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_register_values_survive_calloc_memset_and_free",
    "tests.test_hia_machine_registers.ScalarRegisterExecutionTests.test_register_values_survive_internal_calls_multiple_results_and_recursion",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_dead_parameter_and_dead_definition_writes_cannot_clobber_live_values",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_default_v3_preserves_canonical_bytes_and_needs_every_explicit_field",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_disjoint_lifetimes_and_separate_blocks_have_independent_witnesses",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_live_inputs_outputs_and_branch_condition_interfere",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_plain_json_v1_v2_v3_plans_keep_their_machine_bytes",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_plan_snapshot_bounds_cycles_depth_fanout_and_bytes_before_semantic_checks",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_plan_snapshot_rejects_copy_and_equality_hooks_before_running_them",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_unreviewed_locations_types_and_unknown_values_fail_closed",
    "tests.test_hia_machine_registers.ScalarRegisterValidationTests.test_validated_assignments_are_immutable_and_sealed_in_native_images",
    "tests.test_hia_machine_leaf_registers.LeafRegisterExecutionTests.test_borrowed_byte_addresses_lengths_returns_and_prewrite_traps",
    "tests.test_hia_machine_leaf_registers.LeafRegisterExecutionTests.test_checked_arithmetic_traps_after_placing_inputs_in_new_registers",
    "tests.test_hia_machine_leaf_registers.LeafRegisterExecutionTests.test_dirty_register_inputs_stack_arguments_page_probe_and_callee_saves",
    "tests.test_hia_machine_leaf_registers.LeafRegisterExecutionTests.test_every_leaf_scalar_opcode_keeps_live_r8_r9_against_vm",
    "tests.test_hia_machine_leaf_registers.LeafRegisterExecutionTests.test_parallel_loop_edges_multi_result_and_unassigned_stack_values",
    "tests.test_hia_machine_leaf_registers.LeafRegisterValidationTests.test_entire_function_gate_rejects_calls_allocations_and_recursive_calls",
    "tests.test_hia_machine_leaf_registers.LeafRegisterValidationTests.test_r8_swap_scratch_resources_and_overlapping_lifetimes_are_refused",
    "tests.test_hia_machine_leaf_registers.LeafRegisterValidationTests.test_v4_is_opt_in_and_v3_keeps_its_register_boundary",
    "tests.test_hia_agent_native_machine_choices.CompactFrameChoicesTests.test_discovery_and_original_receipt_bind_compacted_frames",
    "tests.test_hia_agent_native_machine_choices.CompactFrameChoicesTests.test_explicit_layout_changes_bytes_preserves_observations_and_core_anchor",
    "tests.test_hia_agent_native_machine_choices.CompactFrameChoicesTests.test_one_plan_receipt_cannot_authorize_different_layout",
    "tests.test_hia_agent_native_machine_choices.CompactFrameChoicesTests.test_plan_with_duplicate_missing_unknown_blocks_and_machine_bytes_is_refused",
    "tests.test_hia_agent_native_machine_choices.ExplicitMachineChoicesTests.test_explicit_layout_changes_bytes_preserves_observations_and_core_anchor",
    "tests.test_hia_agent_native_machine_choices.ExplicitMachineChoicesTests.test_one_plan_receipt_cannot_authorize_different_layout",
    "tests.test_hia_agent_native_machine_choices.ExplicitMachineChoicesTests.test_plan_with_duplicate_missing_unknown_blocks_and_machine_bytes_is_refused",
    "tests.test_hia_agent_native_machine_choices.ExplicitMachineChoicesTests.test_separate_checks_and_assumptions_remain_in_verification_receipt",
    "tests.test_hia_agent_native_machine_choices.LeafRegisterDiscoveryTests.test_discovered_v4_plan_emits_a_checked_scalar_leaf",
    "tests.test_hia_agent_native_machine_choices.ScalarRegisterChoicesTests.test_explicit_layout_changes_bytes_preserves_observations_and_core_anchor",
    "tests.test_hia_agent_native_machine_choices.ScalarRegisterChoicesTests.test_one_plan_receipt_cannot_authorize_different_layout",
    "tests.test_hia_agent_native_machine_choices.ScalarRegisterChoicesTests.test_plan_with_duplicate_missing_unknown_blocks_and_machine_bytes_is_refused",
    "tests.test_hia_agent_native_machine_choices.ScalarRegisterChoicesTests.test_register_lifetimes_are_retained_without_claiming_identical_slots",
    "tests.test_hia_agent_native_machine_choices.ScalarRegisterChoicesTests.test_unknown_value_register_assignment_is_refused_through_domain_tools"
]
CORE_IDS = [
    "tests.test_hia_program_native.DirectExecutionTests.test_all_integer_widths_wrapping_bits_shifts_and_signed_division",
    "tests.test_hia_program_native.DirectExecutionTests.test_allocator_observer_checks_actual_frees_and_failed_allocation",
    "tests.test_hia_program_native.DirectExecutionTests.test_bulk_operations_v2_through_v6_match_vm",
    "tests.test_hia_program_native.DirectExecutionTests.test_checked_arithmetic_comparisons_casts_and_unary",
    "tests.test_hia_program_native.DirectExecutionTests.test_checked_failures_abort_in_isolated_native_processes",
    "tests.test_hia_program_native.DirectExecutionTests.test_owned_memory_zero_initialization_and_ordinary_error_cleanup",
    "tests.test_hia_program_native.DirectExecutionTests.test_real_loops_calls_multiple_returns_and_parallel_block_moves",
    "tests.test_hia_program_native.DirectExecutionTests.test_recursive_chain_and_composite_v7_have_real_dynamic_execution",
    "tests.test_hia_program_native.DirectExecutionTests.test_scalar_c_abi_register_and_stack_arguments",
    "tests.test_hia_program_native.DirectExecutionTests.test_v8_chain_head_returned_loans_and_pop",
    "tests.test_hia_program_native.DirectExecutionTests.test_v8_parameter_loans_calls_cfg_recursion_and_aliases",
    "tests.test_hia_program_native.DirectObjectTests.test_all_versioned_agent_core_examples_are_emitted_without_llvm",
    "tests.test_hia_program_native.DirectObjectTests.test_artifact_mutation_rejected_even_with_recomputed_object_digest",
    "tests.test_hia_program_native.DirectObjectTests.test_cli_native_object_and_explicit_target_rejection",
    "tests.test_hia_program_native.DirectObjectTests.test_existing_output_is_preserved",
    "tests.test_hia_program_native.DirectObjectTests.test_foreign_target_is_explicitly_rejected",
    "tests.test_hia_program_native.DirectObjectTests.test_forged_verified_core_is_reverified_before_emission",
    "tests.test_hia_program_native.DirectObjectTests.test_object_build_in_fresh_process_prohibits_llvm_import_and_process_launch",
    "tests.test_hia_program_native.DirectObjectTests.test_object_build_within_caller_deadline_preserves_exact_bytes",
    "tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_after_publication_withdraws_own_output",
    "tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_during_inspection_prevents_publication",
    "tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_during_real_reemission_prevents_publication",
    "tests.test_hia_program_native.DirectObjectTests.test_object_generation_is_deterministic_and_bound_to_exact_core",
    "tests.test_hia_program_native.DirectObjectTests.test_route_inventory_names_explicit_direct_machine_selection",
    "tests.test_hia_program_native.DirectSystemLinkerTests.test_cli_native_shared_library_is_callable_with_ld",
    "tests.test_hia_program_native.DirectSystemLinkerTests.test_system_linker_alone_produces_callable_shared_library",
    "tests.test_hia_program_native_review.DirectNativeIndependentReview.test_dirty_high_bits_callee_saves_stack_arguments_and_page_probe",
    "tests.test_hia_program_native_review.DirectNativeIndependentReview.test_invalid_complete_ranges_trap_before_any_partial_write",
    "tests.test_hia_program_native_review.DirectNativeIndependentReview.test_zero_byte_memory_operations_call_neither_allocator_nor_libc_memory",
    "tests.test_hia_program_native_review.DirectNativeProfileReview.test_future_verifier_admission_cannot_silently_extend_machine_lowering",
    "tests.test_hia_program_native_review.DirectNativeProfileReview.test_nonexported_core_hook_name_stays_a_private_renamed_function",
    "tests.test_hia_program_native_review.DirectNativeProfileReview.test_public_loader_hook_symbols_rejected_before_object_publication",
    "tests.test_hia_machine_lowering_edges.MachineLoweringEdgeTests.test_all_integer_cast_pairs_at_both_sides_of_each_destination_boundary",
    "tests.test_hia_machine_lowering_edges.MachineLoweringEdgeTests.test_division_remainder_shift_comparison_and_negation_boundaries",
    "tests.test_hia_machine_lowering_edges.MachineLoweringEdgeTests.test_independent_vm_agrees_on_edge_semantics",
    "tests.test_hia_machine_lowering_edges.MachineLoweringEdgeTests.test_linked_text_changes_only_declared_call_displacements",
    "tests.test_hia_machine_lowering_edges.MachineLoweringEdgeTests.test_many_arguments_dirty_high_bits_parallel_edges_multiple_returns_and_large_frame",
    "tests.test_hia_machine_lowering_edges.MachineLoweringEdgeTests.test_signed_unsigned_arithmetic_boundaries",
    "tests.test_hia_native_byte_abi.ByteABIAdmissionTests.test_direct_byte_object_emission_needs_no_llvm_or_subprocess",
    "tests.test_hia_native_byte_abi.ByteABIAdmissionTests.test_explicit_scalar_contract_and_public_resource_results_stay_closed",
    "tests.test_hia_native_byte_abi.ByteABIAdmissionTests.test_invalid_bounds_types_unknown_and_duplicate_names_fail_closed",
    "tests.test_hia_native_byte_abi.ByteABIAdmissionTests.test_manifest_and_instruction_mutations_cannot_reuse_origin",
    "tests.test_hia_native_byte_abi.ByteABIAdmissionTests.test_manifest_is_explicit_and_never_broadens_default_scalar_abi",
    "tests.test_hia_native_byte_abi.ByteABIAdmissionTests.test_public_loader_hook_name_is_rejected",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_byte_runner_executes_checked_bytes_after_same_inode_replacement",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_disposable_invocation_owns_copies_and_preserves_costs",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_disposable_runner_contains_real_core_traps_and_infinite_loops",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_explicit_v2_machine_plan_preserves_byte_admission_and_native_output",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_extent_null_and_unsigned_address_wrap_reject_before_access",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_missing_launch_or_cleanup_evidence_never_claims_confirmed_termination",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_mixed_register_stack_argument_expansion_preserves_narrow_types",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_mutable_overlap_is_rejected_and_adjacent_ranges_are_allowed",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_ordinary_core_error_and_all_u32_status_values_remain_distinct",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_readonly_overlap_and_empty_mutable_ranges_are_allowed",
    "tests.test_hia_native_byte_abi.ByteABINativeTests.test_real_source_output_buffers_and_surrounding_canaries"
]
HELPERS = ()


def source_pins():
    from tools.hia_selfhost_contract import CONTRACT_PATH, file_digests
    values = file_digests(ROOT)
    abi_raw = (ROOT / ABI_SOURCE).read_bytes()
    for name in (CONTRACT_PATH, ABI_SOURCE, 'tools/hia_machine_object_policy.py',
                 'tools/hia_machine_object_ir.py', 'tools/generate_hia_machine_object.py',
                 'tools/build_hia_machine_object.py',
                 'tools/qualify_hia_machine_object_callers.py',
                 'tests/test_hia_machine_object_native.py',
                 'tests/fixtures/hia_machine_elf_0e96229.py.txt',
                 'tests/fixtures/hia_machine_object_cases_04ba.json',
                 *source_names(checked_abi(abi_raw))):
        values[name] = sha256((ROOT / name).read_bytes()).hexdigest()
    return values


def bundle_files(manifest):
    raw = manifest.read_bytes()
    result = [(manifest, raw)]
    value = json.loads(raw)
    for name, relative in value['unit_manifests'].items():
        unit_path = manifest.parent / relative
        unit_raw = unit_path.read_bytes()
        unit = json.loads(unit_raw)
        image = (unit_path.parent / unit['image_path']).resolve(strict=True)
        result.extend(((unit_path, unit_raw), (image, image.read_bytes())))
    return result


def copy_bundle(original, destination):
    """Copy exact admitted mappings for one new development evidence root."""
    installed_machine_object(str(original), vars(elf))
    before = bundle_files(original)
    destination.mkdir(mode=0o700)
    value = json.loads(before[0][1])
    for name, relative in value['unit_manifests'].items():
        old_path = original.parent / relative
        old = json.loads(old_path.read_bytes())
        image = (old_path.parent / old['image_path']).resolve(strict=True)
        raw = image.read_bytes()
        if sha256(raw).hexdigest() != old['image_sha256']:
            raise ValueError('development lowering image differs from its manifest')
        folder = destination / name
        folder.mkdir(mode=0o700)
        (folder / 'image.bin').write_bytes(raw)
        old['image_path'] = 'image.bin'
        (folder / 'manifest.json').write_text(json.dumps(old, indent=2, sort_keys=True) + '\n')
    path = destination / 'manifest.json'
    path.write_bytes(before[0][1])
    if any(p.read_bytes() != raw for p, raw in before):
        raise ValueError('original development lowering bundle changed during copy')
    installed_machine_object(str(path), vars(elf))
    return path


class _ArenaCallerAttribution:
    """Bind native rows to actual test or fixture calls within one suite run."""
    SCHEMA = 'hepta.hia.object-arena-caller-attribution.v1'
    FIXTURES = {
        'class_setup': 'setUpClass', 'class_teardown': 'tearDownClass',
        'class_cleanup': 'doClassCleanups',
        'module_setup': 'setUpModule', 'module_teardown': 'tearDownModule',
        'module_cleanup': 'doModuleCleanups',
    }

    def __init__(self, group, tests):
        if group not in ('original-machine', 'original-core'):
            raise AssertionError('unknown original caller group')
        self.group = group
        self.events, self.violations, self._frames = [], [], []
        self._tests, self._classes, self._modules = {}, {}, {}
        self.declared_tests = []
        self._test_frames = {}
        self._next_event = 1
        self._running = self.complete = False
        self._module_owner = None
        self._lock = RLock()
        for test in tests:
            name, cls = test.id(), type(test)
            owner = cls.__module__ + '.' + cls.__qualname__
            module = sys.modules.get(cls.__module__)
            if (type(name) is not str or not name.startswith(owner + '.')
                    or module is None or id(test) in self._tests):
                raise AssertionError('ambiguous actual caller identity')
            self._tests[id(test)] = (test, name, cls)
            self._classes[cls] = owner
            self._modules[cls.__module__] = module
            self.declared_tests.append({
                'test': name, 'class': owner, 'module': cls.__module__})
        if len({row['test'] for row in self.declared_tests}) != len(self.declared_tests):
            raise AssertionError('duplicate actual caller identity')

    def _refuse(self, reason):
        self.violations.append(reason)
        raise AssertionError('native caller attribution: ' + reason)

    def _record(self, kind, **fields):
        sequence = len(self.events)
        self.events.append(dict(sequence=sequence, kind=kind, **fields))
        return sequence

    def _begin(self, phase, owner, module, test, via):
        with self._lock:
            if not self._running:
                self._refuse('event outside the actual suite run')
            if phase == 'group':
                if self._frames or owner != self.group or module is not None or test is not None:
                    self._refuse('invalid group boundary')
            elif not self._frames or self._frames[0]['phase'] != 'group':
                self._refuse('event has no group boundary')
            elif phase == 'test':
                if (len(self._frames) != 1 or test is None
                        or not any(row == {'test': test, 'class': owner, 'module': module}
                                   for row in self.declared_tests)):
                    self._refuse('test is not an actual case in this group')
            elif phase in self.FIXTURES:
                if test is not None or module not in self._modules:
                    self._refuse('fixture has an unknown module or a test alias')
                if phase.startswith('class_'):
                    if owner not in self._classes.values() or not owner.startswith(module + '.'):
                        self._refuse('fixture class is not in this group')
                elif owner != module:
                    self._refuse('module fixture owner differs')
            else:
                self._refuse('unknown event phase')
            frame = dict(event_id=self._next_event,
                parent_id=self._frames[-1]['event_id'] if self._frames else None,
                group=self.group, phase=phase, owner=owner, module=module,
                test=test, via=via)
            self._next_event += 1
            self._record('begin', **frame)
            self._frames.append(frame)
            if module is not None:
                self._module_owner = module
            return frame

    def _end(self, frame, outcome):
        with self._lock:
            if not self._frames or self._frames[-1] is not frame:
                self._refuse('unbalanced event closure')
            self._record('end', event_id=frame['event_id'], outcome=outcome)
            self._frames.pop()

    @contextmanager
    def _event(self, phase, owner, module, test, via):
        frame = self._begin(phase, owner, module, test, via)
        propagating = False
        try:
            yield frame
        except BaseException:
            propagating = True
            raise
        finally:
            try:
                self._end(frame, 'raised' if propagating else 'returned')
            except BaseException:
                # Preserve the exact original fixture exception. The retained
                # violation and incomplete stack still refuse qualification.
                if not propagating:
                    raise

    @contextmanager
    def run(self):
        if self._running or self.complete or self._frames:
            self._refuse('suite run reused')
        self._running = True
        try:
            with self._event('group', self.group, None, None, 'TextTestRunner.run'):
                yield
        finally:
            self._running = False
            self.complete = not self._frames and not self._test_frames and not self.violations

    def start_test(self, test, name):
        saved = self._tests.get(id(test))
        if saved is None or saved[0] is not test or saved[1] != name or id(test) in self._test_frames:
            self._refuse('startTest is not the declared actual case')
        cls = saved[2]
        frame = self._begin('test', self._classes[cls], cls.__module__,
                            name, 'TestResult.startTest')
        self._test_frames[id(test)] = (test, frame)

    def stop_test(self, test):
        saved = self._test_frames.get(id(test))
        if saved is None or saved[0] is not test:
            self._refuse('stopTest has no matching actual case')
        self._end(saved[1], 'returned')
        del self._test_frames[id(test)]

    def capture(self):
        with self._lock:
            if not self._running or not self._frames or self._frames[-1]['phase'] == 'group':
                self._refuse('native writer called outside a test or fixture')
            return dict(self._frames[-1])

    def mark(self, kind, frame, index, entry_index=None):
        with self._lock:
            if (kind not in ('native_entry', 'writer_return') or not self._running
                    or not self._frames or self._frames[-1]['event_id'] != frame['event_id']):
                self._refuse('native row escaped its invocation event')
            fields = dict(event_id=frame['event_id'], index=index)
            if kind == 'writer_return':
                if type(entry_index) is not int or entry_index < 0:
                    self._refuse('writer return has no native entry')
                fields['entry_index'] = entry_index
            return self._record(kind, **fields)

    def ledger(self):
        return dict(schema=self.SCHEMA, group=self.group,
                    declared_tests=[dict(row) for row in self.declared_tests],
                    events=[dict(row) for row in self.events],
                    violations=list(self.violations), complete=self.complete)

    def _module_identity(self, name):
        module = self._modules.get(name)
        if module is None or sys.modules.get(name) is not module:
            self._refuse('fixture module identity changed')
        return module

    def _class_fixture(self, descriptor, phase):
        def observed(actual_class, *arguments, **keywords):
            if actual_class not in self._classes:
                self._refuse('fixture invoked for an undeclared actual class')
            module = actual_class.__module__
            self._module_identity(module)
            owner = self._classes[actual_class]
            with self._event(phase, owner, module, None, self.FIXTURES[phase]):
                # Bind the retained descriptor to the actual class, including
                # inherited classmethods and explicit super() calls.
                original = descriptor.__get__(None, actual_class) if hasattr(descriptor, '__get__') else descriptor
                return original(*arguments, **keywords)
        return classmethod(observed)

    def _module_fixture(self, original, module, phase):
        def observed(*arguments, **keywords):
            self._module_identity(module)
            with self._event(phase, module, module, None, self.FIXTURES[phase]):
                return original(*arguments, **keywords)
        return observed

    def _module_cleanup(self, original):
        def observed(*arguments, **keywords):
            with self._lock:
                active = self._frames[-1]['module'] if self._frames else None
                module = active if active is not None else self._module_owner
                self._module_identity(module)
            with self._event('module_cleanup', module, module, None, 'doModuleCleanups'):
                return original(*arguments, **keywords)
        return observed

    def install(self, stack):
        # Snapshot every original descriptor before installing any wrapper, so
        # an inherited descriptor cannot accidentally capture another wrapper.
        class_slots = []
        for cls in self._classes:
            for phase in ('class_setup', 'class_teardown', 'class_cleanup'):
                name = self.FIXTURES[phase]
                try:
                    descriptor = inspect.getattr_static(cls, name)
                except AttributeError:
                    continue
                if descriptor is None:
                    continue
                class_slots.append((cls, name, descriptor, phase))
        module_slots = []
        for name, module in self._modules.items():
            for phase in ('module_setup', 'module_teardown'):
                method = self.FIXTURES[phase]
                original = vars(module).get(method)
                if callable(original):
                    module_slots.append((module, method, original, name, phase))
        cleanup_slots = [(unittest.case, unittest.case.doModuleCleanups),
                         (unittest, unittest.doModuleCleanups)]
        for cls, name, descriptor, phase in class_slots:
            stack.enter_context(patch.object(cls, name, self._class_fixture(descriptor, phase)))
        for module, method, original, name, phase in module_slots:
            stack.enter_context(patch.object(module, method, self._module_fixture(original, name, phase)))
        for module, original in cleanup_slots:
            stack.enter_context(patch.object(module, 'doModuleCleanups', self._module_cleanup(original)))


def verify_arena_caller_attribution(report):
    """Require an unbroken actual test/fixture event trace for every native row."""
    wanted = {'original-machine', 'original-core'}
    group_rows = report['groups']
    assert type(group_rows) is list and all(type(row) is dict for row in group_rows)
    labels = [row['label'] for row in group_rows]
    assert all(type(label) is str for label in labels)
    assert len(labels) == len(set(labels))
    assert wanted <= set(labels) <= wanted | {'component'}
    groups = {row['label']: row for row in group_rows}
    ledgers = report['object_arena_caller_attribution']
    assert type(ledgers) is dict and set(ledgers) == wanted
    all_entries = report['object_arena_native_entry_returns']
    all_returns = report['object_arena_complete_writer_returns']
    assert type(all_entries) is list and type(all_returns) is list
    assert all(type(row) is dict and row.get('group') in wanted for row in all_entries)
    assert all(type(row) is dict and row.get('group') in wanted for row in all_returns)
    accepted = {}
    consumed_entries = consumed_returns = 0
    fixture_via = {
        'class_setup': 'setUpClass', 'class_teardown': 'tearDownClass',
        'class_cleanup': 'doClassCleanups',
        'module_setup': 'setUpModule', 'module_teardown': 'tearDownModule',
        'module_cleanup': 'doModuleCleanups',
    }
    begin_keys = {'sequence', 'kind', 'event_id', 'parent_id', 'group',
                  'phase', 'owner', 'module', 'test', 'via'}
    for group in sorted(wanted):
        executed = groups[group]['executed_ids']
        assert groups[group]['strict_pass'] is True
        assert groups[group]['tests_run'] == len(executed)
        assert all(groups[group][key] == [] for key in
                   ('errors', 'failures', 'skipped', 'expectedFailures', 'unexpectedSuccesses'))
        assert executed == groups[group]['loaded_ids'] and len(set(executed)) == len(executed)
        declared = []
        for test in executed:
            assert type(test) is str
            owner = test.rsplit('.', 1)[0]
            module = owner.rsplit('.', 1)[0]
            declared.append({'test': test, 'class': owner, 'module': module})
        ledger = ledgers[group]
        assert set(ledger) == {'schema', 'group', 'declared_tests', 'events', 'violations', 'complete'}
        assert ledger['schema'] == 'hepta.hia.object-arena-caller-attribution.v1'
        assert ledger['group'] == group and ledger['declared_tests'] == declared
        assert ledger['violations'] == [] and ledger['complete'] is True
        class_modules = {row['class']: row['module'] for row in declared}
        modules = set(class_modules.values())
        test_owners = {row['test']: (row['class'], row['module']) for row in declared}
        entries = [row for row in all_entries if row['group'] == group]
        returned = [row for row in all_returns if row['group'] == group]
        assert entries and returned
        events = ledger['events']
        assert type(events) is list and events
        stack, started, stopped = [], [], []
        entry_events, returned_entries = {}, set()
        next_event_id = 1
        entry_count = return_count = 0
        module_owner = None
        group_closed = False
        for sequence, event in enumerate(events):
            assert type(event) is dict
            assert type(event['sequence']) is int and event['sequence'] == sequence
            kind = event['kind']
            assert not group_closed
            if kind == 'begin':
                assert set(event) == begin_keys
                assert type(event['event_id']) is int and event['event_id'] == next_event_id
                next_event_id += 1
                assert event['group'] == group
                parent = stack[-1]['event_id'] if stack else None
                assert event['parent_id'] is None or type(event['parent_id']) is int
                assert event['parent_id'] == parent
                phase, owner, module, test = event['phase'], event['owner'], event['module'], event['test']
                if phase == 'group':
                    assert sequence == 0 and not stack and event['event_id'] == 1
                    assert owner == group and module is None and test is None
                    assert event['via'] == 'TextTestRunner.run'
                else:
                    assert stack and stack[0]['phase'] == 'group'
                    if phase == 'test':
                        assert len(stack) == 1 and test in test_owners
                        assert (owner, module) == test_owners[test]
                        assert test not in started and event['via'] == 'TestResult.startTest'
                        started.append(test)
                    else:
                        assert phase in fixture_via and event['via'] == fixture_via[phase]
                        assert test is None and module in modules
                        if phase.startswith('class_'):
                            assert class_modules.get(owner) == module
                        else:
                            assert owner == module
                        if phase == 'module_cleanup':
                            active_module = stack[-1]['module']
                            actual_module = active_module if active_module is not None else module_owner
                            assert module == actual_module
                stack.append(event)
                if module is not None:
                    module_owner = module
            elif kind == 'end':
                assert set(event) == {'sequence', 'kind', 'event_id', 'outcome'}
                assert stack and type(event['event_id']) is int
                frame = stack[-1]
                assert event['event_id'] == frame['event_id']
                if frame['phase'] in fixture_via:
                    assert event['outcome'] in ('returned', 'raised')
                else:
                    assert event['outcome'] == 'returned'
                if frame['phase'] == 'test':
                    stopped.append(frame['test'])
                if frame['phase'] == 'group':
                    assert len(stack) == 1 and sequence == len(events) - 1
                    group_closed = True
                stack.pop()
            elif kind == 'native_entry':
                assert set(event) == {'sequence', 'kind', 'event_id', 'index'}
                assert stack and stack[-1]['phase'] != 'group'
                frame = stack[-1]
                assert type(event['event_id']) is int and event['event_id'] == frame['event_id']
                assert type(event['index']) is int and event['index'] == entry_count
                assert entry_count < len(entries)
                row = entries[entry_count]
                expected = dict(event_id=frame['event_id'], phase=frame['phase'],
                                owner=frame['owner'], entry_sequence=sequence)
                assert row['group'] == group and row['test'] == frame['test']
                assert type(row['attribution']) is dict
                assert type(row['attribution']['event_id']) is int
                assert type(row['attribution']['entry_sequence']) is int
                assert row['attribution'] == expected
                if frame['phase'] == 'test':
                    assert row['test'] in executed
                else:
                    assert frame['phase'] in fixture_via and row['test'] is None
                accepted[(group, sequence)] = expected
                entry_events[entry_count] = frame['event_id']
                entry_count += 1
            elif kind == 'writer_return':
                assert set(event) == {'sequence', 'kind', 'event_id', 'index', 'entry_index'}
                assert stack and stack[-1]['phase'] != 'group'
                frame = stack[-1]
                assert type(event['event_id']) is int and event['event_id'] == frame['event_id']
                assert type(event['index']) is int and event['index'] == return_count
                index = event['entry_index']
                assert type(index) is int and index in entry_events and index not in returned_entries
                assert entry_events[index] == frame['event_id'] and return_count < len(returned)
                assert returned[return_count] == entries[index]
                returned_entries.add(index)
                return_count += 1
            else:
                raise AssertionError('unknown native caller attribution event')
        assert group_closed and not stack
        assert started == stopped == executed
        assert entry_count == len(entries) and return_count == len(returned)
        consumed_entries += entry_count
        consumed_returns += return_count
    assert consumed_entries == len(accepted) == len(all_entries)
    assert consumed_returns == len(all_returns)
    return accepted


class _ArenaWriterObservation:
    """Observe a selected writer while allowing oracle calls outside it."""
    def __init__(self, owner, group, current_test, packet_limit, attribution):
        self.owner, self.group, self.current_test = owner, group, current_test
        self.attribution = attribution
        self.image = owner._arena_image
        self.packet_limit = packet_limit
        self._original_invoke = owner.invoke
        self._original_entry = self.image._entry
        self._active = ContextVar('hia_complete_arena_writer_observation', default=None)
        self.entries, self.returns, self.guard_attempts = [], [], []

    def guard(self, name, original):
        def guarded(*arguments, **keywords):
            call = self._active.get()
            if call is not None:
                self.guard_attempts.append({'group':self.group,'test':call['test'],'entry':name})
                raise AssertionError('host or generic object operation entered the native arena writer: ' + name)
            return original(*arguments, **keywords)
        return guarded

    def entry(self, source, size, output, output_capacity, workspace, workspace_capacity):
        call = self._active.get()
        if call is None:
            self.guard_attempts.append({'group':self.group,'test':None,
                                        'entry':'native_entry_outside_selected_writer'})
            raise AssertionError('native arena entry has no selected writer invocation')
        if type(size) is not int or not 80 <= size <= self.packet_limit:
            raise AssertionError('native arena entry has a different packet extent')
        wire = ctypes.string_at(source, size)
        status = self._original_entry(source, size, output, output_capacity, workspace, workspace_capacity)
        successful_extent = type(status) is int and 64 <= status <= output_capacity
        emitted = ctypes.string_at(output, status) if successful_extent else None
        row = {'group':self.group,'test':call['test'],'image_sha256':self.image.image_sha256,
               'input_bytes':size,'input_sha256':sha256(wire).hexdigest(),
               'output_capacity':output_capacity,'workspace_capacity':workspace_capacity,
               'status':status,'output_bytes':len(emitted) if emitted is not None else None,
               'output_sha256':sha256(emitted).hexdigest() if emitted is not None else None,
               'ELF_magic':emitted.startswith(b'\x7fELF') if emitted is not None else False}
        # A native return can still be followed by a bridge refusal.
        with self.attribution._lock:
            index = len(self.entries)
            sequence = self.attribution.mark('native_entry', call['frame'], index)
            frame = call['frame']
            row['attribution'] = dict(event_id=frame['event_id'], phase=frame['phase'],
                                     owner=frame['owner'], entry_sequence=sequence)
            self.entries.append(row)
            call['entries'].append(row)
            call['entry_indexes'].append(index)
        return status

    def invoke(self, name, arguments):
        if name != 'write_elf_object':
            return self._original_invoke(name, arguments)
        frame = self.attribution.capture()
        if frame['group'] != self.group:
            self.attribution._refuse('writer observer and actual event groups differ')
        call = {'test':frame['test'],'frame':frame,'entries':[],'entry_indexes':[]}
        token = self._active.set(call)
        try:
            result = self._original_invoke(name, arguments)
            if type(result) is not bytes or len(call['entries']) != 1:
                raise AssertionError('selected complete writer did not return one actual native output')
            entry = call['entries'][0]
            if (not entry['ELF_magic'] or entry['output_bytes'] != len(result)
                    or entry['status'] != len(result)
                    or entry['output_sha256'] != sha256(result).hexdigest()):
                raise AssertionError('returned complete object differs from its actual native entry output')
            with self.attribution._lock:
                self.attribution.mark('writer_return', frame, len(self.returns), call['entry_indexes'][0])
                self.returns.append(dict(entry))
            return result
        finally:
            self._active.reset(token)

    def require_complete(self):
        if self.guard_attempts or not self.entries or not self.returns:
            raise AssertionError('complete native arena writer evidence is missing or a forbidden path was attempted')
        if any(row['image_sha256'] != self.image.image_sha256 for row in self.entries):
            raise AssertionError('native arena entry returned from a different admitted image')
        if not self.attribution.complete or self.attribution.violations:
            raise AssertionError('native arena caller event boundaries are incomplete')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--cold-report', type=Path)
    selection.add_argument('--development-manifest', type=Path)
    parser.add_argument('--with-core-lowering', action='store_true',
                        help='Also admit and require the independent Core Function owner for original callers.')
    parser.add_argument('--paired-development-manifest', type=Path,
                        help='Explicit development-only Core Function bundle; requires --with-core-lowering.')
    parser.add_argument('--with-core-emitter', action='store_true',
                        help='Also require the independent Core emitter owner for original callers.')
    parser.add_argument('--emitter-development-manifest', type=Path,
                        help='Explicit development-only emitter bundle; requires --with-core-emitter.')
    parser.add_argument('--with-byte-wrapper', action='store_true',
                        help='Also require the independent native byte-wrapper owner for original callers.')
    parser.add_argument('--byte-development-manifest', type=Path,
                        help='Explicit development-only byte bundle; requires --with-byte-wrapper.')
    object_owner = parser.add_mutually_exclusive_group()
    object_owner.add_argument('--with-object-fields', action='store_true',
                        help='Require actual native ELF field entries in both complete original caller groups.')
    object_owner.add_argument('--with-object-arena', action='store_true',
                        help='Require complete native ELF arena output in both original caller groups.')
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--development-group', choices=('component', 'original-machine', 'original-core'),
                        help='Run exactly one complete development group; never establishes whole qualification.')
    args = parser.parse_args()
    if args.with_object_fields and (not args.cold_report or args.development_group):
        parser.error('native object fields require a matching cold report and all three original groups')
    if args.with_object_arena and (not args.cold_report or args.development_group):
        parser.error('native object arena requires a matching cold report and all three original groups')
    if args.development_group and args.cold_report:
        parser.error('--development-group is forbidden with --cold-report')
    if args.paired_development_manifest and (not args.with_core_lowering or args.cold_report):
        parser.error('paired development manifest requires development-only paired selection')
    if args.with_core_lowering and not (args.cold_report or args.paired_development_manifest):
        parser.error('paired selection requires its matching cold or explicit development bundle')
    if args.emitter_development_manifest and (not args.with_core_emitter or args.cold_report):
        parser.error('emitter development manifest requires development-only emitter selection')
    if args.with_core_emitter and not (args.cold_report or args.emitter_development_manifest):
        parser.error('emitter selection requires its matching cold or explicit development bundle')
    if args.byte_development_manifest and (not args.with_byte_wrapper or args.cold_report):
        parser.error('byte development manifest requires development-only byte selection')
    if args.with_byte_wrapper and not (args.cold_report or args.byte_development_manifest):
        parser.error('byte selection requires its matching cold or explicit development bundle')
    directory = args.evidence.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    report = {
        'schema': 'hepta.hia.machine-object-selected-callers.v1', 'status': 'STARTED',
        'scope': ('EXPLICIT_DEVELOPMENT_GROUP_ONLY' if args.development_group else
                  'MATCHING_SOURCE_COLD_SELECTED_CALLERS' if args.cold_report else 'EXPLICIT_DEVELOPMENT_ONLY'),
        'development_group': args.development_group,
        'complete_three_groups_required_for_qualification': True,
        'complete_three_groups_executed': False,
        'groups': [], 'retained_owner_entries': [], 'python': sys.version,
        'native_step_ledger_schema': 'hepta.hia.machine-object-native-step-returns.v1',
        'native_step_return_semantics': 'Actual admitted HIA unit entry and output framing returned status0/1/2; not method or product success.',
        'native_mode_entries_are_attempts': True,
        'public_control_mode_count': 3, 'abi_control_mode_count': 10,
        'private_fixture_modes': ['elf.callback.' + str(i) for i in range(7)],
        'native_step_unit_index_basis': 'owner.images excludes literal pool; unit_index0 is machine_object_000; bundle_image_index is unit_index+1; complete bundle index0 is machine_object_pool.',
        'component_denominator': 11, 'original_machine_denominator': 56,
        'original_core_denominator': 55, 'original_methods_modified': False,
        'hosted_primitive_kinds': 18, 'machine_object_control_still_hosted': False, 'object_runtime_and_ELF_wrapper_still_hosted': True,
        'default_activated': False, 'whole_native_claimed': False,
        'object_fields_selected': args.with_object_fields,
        'object_fields_scope': ('IN_PROCESS_ORIGINAL_MACHINE_AND_CORE_GROUPS'
                                if args.with_object_fields else None),
        'object_arena_selected': args.with_object_arena,
        'object_arena_scope': ('IN_PROCESS_ORIGINAL_MACHINE_AND_CORE_GROUPS'
                               if args.with_object_arena else None),
        'object_arena_entry_semantics': 'Actual native return and complete returned ELF bytes; generic object primitives remain available outside the captured writer.',
        'child_process_native_arena_qualified': False,
        'component_uses_original_object_owner': True,
        'child_process_native_fields_qualified': False,
    }
    started = time.monotonic()
    before = source_pins()
    report['source_before'] = before
    inputs, component_inputs = [], []
    report['group_bundle_roles'] = {
        'component': 'component', 'original-machine': 'caller', 'original-core': 'caller'}
    report['bundle_observations'] = {}
    expected_groups = ({args.development_group} if args.development_group else
                       {'component', 'original-machine', 'original-core'})
    expected_roles = {'caller', 'component'} if 'component' in expected_groups else {'caller'}
    report['expected_groups'] = sorted(expected_groups)
    report['expected_bundle_roles'] = sorted(expected_roles)
    def observed_inputs(manifest_path):
        values = bundle_files(manifest_path)
        build_receipt = manifest_path.parent / 'build.json'
        if args.cold_report or build_receipt.is_file():
            values.append((build_receipt, build_receipt.read_bytes()))
        return values
    def bindings(values):
        return [{'path': str(path), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                for path, raw in values]
    def describe_bundle(manifest_path, owner, values, scope):
        loaded = owner._admitted_bundle
        return {
            'scope': scope, 'manifest': str(manifest_path),
            'manifest_sha256': sha256(manifest_path.read_bytes()).hexdigest(),
            'abi_sha256': loaded.abi_sha256,
            'bundle_sha256': loaded.bundle_sha256,
            'unit_names': list(loaded.names),
            'unit_image_sha256': [image.image_sha256 for image in loaded.images],
            'source_sha256': dict(loaded.source_hashes),
            'input_bindings_before': bindings(values),
        }
    entries, actual_steps, per_test = Counter(), Counter(), Counter()
    paired_steps = Counter()
    paired_inputs = []
    paired_manifest = paired_owner = None
    emitter_manifest = emitter_owner = None
    emitter_inputs, emitter_steps = [], Counter()
    byte_manifest = byte_owner = None
    byte_inputs, byte_steps = [], Counter()
    field_manifest = field_image = None
    field_inputs, field_steps = [], Counter()
    field_host_pack_attempts = []
    field_scope_identities = {}
    arena_manifest = arena_image = None
    arena_inputs, arena_observers, arena_scope_identities = [], {}, {}
    mode_returns, group_attempts, step_returns = Counter(), Counter(), Counter()
    current = ['outside-test']
    current_group = ['outside-group']
    # Cache only immutable instrumentation descriptions, never a semantic
    # decision or foreign observation. Values retain each actual owner so ids
    # cannot be reused while a ledger description survives.
    owner_mode_records = {}
    original_invoke, original_step = NativeMachineObject.invoke, LoweringSession.step
    def invoke(owner, name, arguments):
        admitted = isinstance(owner, NativeMachineObject) and hasattr(owner, '_admitted_bundle')
        if admitted:
            entries[name] += 1
            per_test[current[0]] += 1
            group_attempts[(current_group[0], name)] += 1
        result = original_invoke(owner, name, arguments)
        if admitted:
            mode_returns[(current_group[0], name)] += 1
        return result
    def step(session, packet):
        owner = session.owner
        admitted = isinstance(owner, NativeMachineObject) and hasattr(owner, '_admitted_bundle')
        record = None
        if admitted:
            saved = getattr(session, '_qualification_step_records', None)
            if saved is None or saved[0] != current_group[0]:
                number = int.from_bytes(session.initial[24:32], 'little')
                key = (id(owner), current_group[0], number)
                cached = owner_mode_records.get(key)
                if cached is None:
                    loaded = owner._admitted_bundle
                    names = [name for name, mode in owner.modes.items()
                             if mode['number'] == number]
                    if len(names) != 1 or len(owner.images) + 1 != len(loaded.images):
                        raise AssertionError('native ledger mode/image inventory differs')
                    records = []
                    for index, image in enumerate(owner.images):
                        if image is not loaded.images[index + 1]:
                            raise AssertionError('native ledger image is not the admitted unit')
                        records.append((current_group[0], names[0], number, index,
                            loaded.names[index + 1], image.image_sha256,
                            loaded.abi_sha256, loaded.bundle_sha256))
                    cached = (owner, tuple(records))
                    owner_mode_records[key] = cached
                saved = (current_group[0], cached[1])
                session._qualification_step_records = saved
            record = saved[1][session.unit]
        # Record only after the actual entry and its bridge frame admission
        # return normally. A later HIA-selected RAISE observation can still
        # reject the method; it must not be mislabeled a successful method.
        result = original_step(session, packet)
        if admitted:
            actual_steps[str(result)] += 1
            step_returns[(*record, result)] += 1
        elif paired_owner is not None and owner is paired_owner:
            paired_steps[(current_group[0], result)] += 1
        elif emitter_owner is not None and owner is emitter_owner:
            emitter_steps[(current_group[0], result)] += 1
        elif byte_owner is not None and owner is byte_owner:
            byte_steps[(current_group[0], result)] += 1
        return result
    def forbid(name):
        def reject(*arguments, **keywords):
            report['retained_owner_entries'].append(name)
            raise AssertionError('retained Core emitter owner entered: ' + name)
        return reject
    def helper_guard(name, original):
        def guarded(*arguments, **keywords):
            # These five helpers also reject inputs before ordinary emit entry.
            # Their old behavior outside the captured lowering scope is retained.
            if active_machine_object() is not None:
                return forbid(name)(*arguments, **keywords)
            return original(*arguments, **keywords)
        return guarded
    original_primitive = LoweringSession._primitive

    def field_primitive(session, opcode, arguments, vector):
        # Only the original machine-object bridge is under this field scope.
        # Other admitted families retain their original primitive semantics.
        if isinstance(session.owner, NativeMachineObject) and opcode == 6:
            from hepta.hia_machine_object_native import _call_arguments
            target = session.value(arguments[0])
            if (target is struct.pack or
                    (target is _call_arguments and session.value(arguments[2]) is struct.pack)):
                field_host_pack_attempts.append({'group': current_group[0], 'test': current[0]})
                raise AssertionError('host struct.pack entered the selected native object-field scope')
        return original_primitive(session, opcode, arguments, vector)

    def observed_field_entry(owner, group):
        image = owner._fields_image
        original_entry = image._entry

        def entry(source, size, *arguments):
            if size != object_fields.FRAME_BYTES:
                raise AssertionError('selected native field entry received a different frame')
            wire = ctypes.string_at(source, size)
            mode = int.from_bytes(wire[8:16], 'little')
            status = original_entry(source, size, *arguments)
            field_steps[(group, mode, status, image.image_sha256)] += 1
            return status
        return entry

    try:
        if args.with_object_arena:
            from hepta import hia_object_arena_native as object_arena
            from tools.build_hia_object_arena import build as build_arena
            outer = json.loads(args.cold_report.read_bytes())
            nested = json.loads(Path(outer['nested_report']).read_bytes())
            arena_manifest = build_arena(directory / 'object-arena-build',
                Path(nested['generations'][-1]['produced_image']), args.cold_report)
            arena_raw = arena_manifest.read_bytes()
            arena_pin = sha256(arena_raw).hexdigest()
            arena_image = object_arena.installed_object_arena(arena_manifest, arena_pin)
            arena_doc = json.loads(arena_raw)
            arena_image_path = (arena_manifest.parent / arena_doc['image_path']).resolve(strict=True)
            arena_inputs = [(arena_manifest, arena_raw),
                            (arena_image_path, arena_image_path.read_bytes()),
                            (arena_manifest.parent / 'build.json',
                             (arena_manifest.parent / 'build.json').read_bytes())]
            report['object_arena_bundle'] = dict(manifest=str(arena_manifest),
                manifest_sha256=arena_pin, image_sha256=arena_image.image_sha256,
                source_sha256=arena_image.admitted_source_sha256,
                input_bindings_before=bindings(arena_inputs))
        if args.with_object_fields:
            from hepta import hia_object_fields_native as object_fields
            from tools.build_hia_object_fields import build as build_fields
            outer = json.loads(args.cold_report.read_bytes())
            nested = json.loads(Path(outer['nested_report']).read_bytes())
            field_manifest = build_fields(directory / 'object-fields-build',
                Path(nested['generations'][-1]['produced_image']), args.cold_report)
            field_raw = field_manifest.read_bytes()
            field_pin = sha256(field_raw).hexdigest()
            field_image = object_fields.installed_object_fields(field_manifest, field_pin)
            field_doc = json.loads(field_raw)
            field_image_path = (field_manifest.parent / field_doc['image_path']).resolve(strict=True)
            field_inputs = [(field_manifest, field_raw),
                            (field_image_path, field_image_path.read_bytes()),
                            (field_manifest.parent / 'build.json',
                             (field_manifest.parent / 'build.json').read_bytes())]
            report['object_fields_bundle'] = dict(manifest=str(field_manifest),
                manifest_sha256=field_pin, image_sha256=field_image.image_sha256,
                source_sha256=field_image.admitted_source_sha256,
                input_bindings_before=bindings(field_inputs))
        if args.with_byte_wrapper:
            from hepta import hia_native_byte_abi as byte_abi
            from hepta.hia_byte_wrapper_selection import installed_byte_wrapper
            if args.cold_report:
                from tools.build_hia_byte_wrapper import build as build_byte
                outer = json.loads(args.cold_report.read_bytes())
                nested = json.loads(Path(outer['nested_report']).read_bytes())
                byte_manifest = build_byte(directory / 'paired-byte-build',
                    Path(nested['generations'][-1]['produced_image']), args.cold_report)
            else:
                byte_manifest = args.byte_development_manifest.resolve(strict=True)
            byte_owner = installed_byte_wrapper(str(byte_manifest), vars(byte_abi))
            byte_inputs = bundle_files(byte_manifest)
            report['paired_byte_bundle'] = dict(manifest=str(byte_manifest),
                source_sha256=dict(byte_owner._admitted_bundle.source_hashes),
                image_sha256=[im.image_sha256 for im in byte_owner._admitted_bundle.images],
                input_bindings_before=bindings(byte_inputs))
        if args.with_core_emitter:
            from hepta.hia_core_emitter_selection import installed_core_emitter
            if args.cold_report:
                from tools.build_hia_core_emitter import build as build_emitter
                outer = json.loads(args.cold_report.read_bytes())
                nested = json.loads(Path(outer['nested_report']).read_bytes())
                emitter_manifest = build_emitter(directory / 'paired-emitter-build',
                    Path(nested['generations'][-1]['produced_image']), args.cold_report)
            else:
                emitter_manifest = args.emitter_development_manifest.resolve(strict=True)
            emitter_owner = installed_core_emitter(str(emitter_manifest), vars(backend))
            emitter_inputs = bundle_files(emitter_manifest)
            report['paired_emitter_bundle'] = dict(manifest=str(emitter_manifest),
                source_sha256=dict(emitter_owner._admitted_bundle.source_hashes),
                image_sha256=[im.image_sha256 for im in emitter_owner._admitted_bundle.images],
                input_bindings_before=bindings(emitter_inputs))
        if args.with_core_lowering:
            from hepta.hia_core_lowering_selection import installed_core_lowering
            if args.cold_report:
                from tools.build_hia_core_lowering import build as build_function
                outer = json.loads(args.cold_report.read_bytes())
                nested = json.loads(Path(outer['nested_report']).read_bytes())
                paired_manifest = build_function(directory / 'paired-function-build',
                    Path(nested['generations'][-1]['produced_image']), args.cold_report)
            else:
                paired_manifest = args.paired_development_manifest.resolve(strict=True)
            paired_owner = installed_core_lowering(str(paired_manifest), vars(backend))
            paired_inputs = bundle_files(paired_manifest)
            report['paired_function_bundle'] = dict(manifest=str(paired_manifest),
                source_sha256=dict(paired_owner._admitted_bundle.source_hashes),
                image_sha256=[im.image_sha256 for im in paired_owner._admitted_bundle.images],
                input_bindings_before=bindings(paired_inputs))
        if args.cold_report:
            from tools.build_hia_machine_object import build
            outer = json.loads(args.cold_report.read_bytes())
            nested = json.loads(Path(outer['nested_report']).read_bytes())
            manifest = build(directory / 'build', Path(nested['generations'][-1]['produced_image']), args.cold_report)
        else:
            source_manifest = args.development_manifest.resolve(strict=True)
            manifest = copy_bundle(source_manifest, directory / 'build')
            report['original_development_manifest'] = str(source_manifest)
            report['original_development_manifest_sha256'] = sha256(source_manifest.read_bytes()).hexdigest()
        native = installed_machine_object(str(manifest), vars(elf))
        inputs = observed_inputs(manifest)
        report['bundle_observations']['caller'] = describe_bundle(
            manifest, native, inputs,
            'MATCHING_SOURCE_COLD_BUILD' if args.cold_report else 'EXPLICIT_DEVELOPMENT_ONLY')
        report.update(manifest=str(manifest), manifest_sha256=sha256(manifest.read_bytes()).hexdigest(),
                      abi_sha256=native._admitted_bundle.abi_sha256,
                      complete_image_sha256=[image.image_sha256 for image in native._admitted_bundle.images],
                      input_bindings=[{'path': str(p), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                                      for p, raw in inputs])
        with patch.object(NativeMachineObject, 'invoke', invoke), patch.object(LoweringSession, 'step', step):
            for label, modules, count, expected_ids, guard_reference in (
                ('component', COMPONENT_MODULES, 11, None, False),
                ('original-machine', ORIGINAL_MODULES, 56, ORIGINAL_IDS, True),
                ('original-core', CORE_MODULES, 55, CORE_IDS, True)):
                if label not in expected_groups:
                    continue
                current_group[0] = label
                if args.with_object_arena:
                    current[0] = 'outside-test'
                loader = unittest.TestLoader()
                suite = loader.loadTestsFromNames(modules)
                loaded_tests = list(flatten(suite))
                loaded = [test.id() for test in loaded_tests]
                executed = []
                attribution = None
                class Result(unittest.TextTestResult):
                    def startTest(self, test):
                        current[0] = test.id()
                        executed.append(test.id())
                        if attribution is not None:
                            attribution.start_test(test, current[0])
                        # unittest has completed this class's single actual
                        # setUpClass before startTest. Capture its build once
                        # before any method; never call setUpClass again.
                        if label == 'component' and not component_inputs and hasattr(type(test), 'manifest'):
                            component_manifest = Path(type(test).manifest).resolve(strict=True)
                            expected_component = (directory / 'component-fixture' / 'qualified' / 'manifest.json'
                                                  if args.cold_report else manifest)
                            if component_manifest != expected_component.resolve(strict=True):
                                raise AssertionError('component selected the wrong fresh bundle')
                            component_inputs.extend(observed_inputs(component_manifest))
                            report['bundle_observations']['component'] = describe_bundle(
                                component_manifest, type(test).owner, component_inputs, type(test).scope)
                        super().startTest(test)
                    def stopTest(self, test):
                        try:
                            super().stopTest(test)
                        finally:
                            if attribution is not None:
                                attribution.stop_test(test)
                            if args.with_object_arena:
                                current[0] = 'outside-test'
                row = {'label': label, 'modules': list(modules), 'expected_methods': count,
                       'loaded_ids': loaded, 'loader_errors': list(loader.errors),
                       'frozen_original_ids': list(expected_ids) if expected_ids is not None else None}
                report['groups'].append(row)
                if (loader.errors or len(loaded) != count or len(set(loaded)) != count
                        or (expected_ids is not None and loaded != list(expected_ids))):
                    raise AssertionError('complete original caller identity differs: ' + label)
                with ExitStack() as stack:
                    if guard_reference:
                        stack.enter_context(patch.dict(os.environ, {SELECTOR: str(manifest)}))
                        if args.with_object_fields:
                            field_owner = stack.enter_context(object_fields.native_object_fields_scope(
                                manifest, field_manifest, field_pin, vars(elf)))
                            if (field_owner._admitted_bundle.bundle_sha256 != native._admitted_bundle.bundle_sha256
                                    or field_owner._fields_image.image_sha256 != field_image.image_sha256):
                                raise AssertionError('selected native field owner differs from the admitted images')
                            field_scope_identities[label] = field_owner._native_object_fields_identity().hex()
                            stack.enter_context(patch.object(field_owner._fields_image, '_entry',
                                observed_field_entry(field_owner, label)))
                            stack.enter_context(patch.object(LoweringSession, '_primitive', field_primitive))
                        if args.with_object_arena:
                            arena_owner = stack.enter_context(object_arena.native_object_arena_scope(
                                manifest, arena_manifest, arena_pin, vars(elf)))
                            if (arena_owner._admitted_bundle.bundle_sha256 != native._admitted_bundle.bundle_sha256
                                    or arena_owner._arena_image.image_sha256 != arena_image.image_sha256):
                                raise AssertionError('selected native arena owner differs from the admitted images')
                            arena_scope_identities[label] = arena_owner._native_object_arena_identity().hex()
                            attribution = _ArenaCallerAttribution(label, loaded_tests)
                            attribution.install(stack)
                            arena_observer = _ArenaWriterObservation(arena_owner, label, current,
                                                                    object_arena.MAX_PACKET_BYTES, attribution)
                            arena_observers[label] = arena_observer
                            stack.enter_context(patch.object(arena_owner, 'invoke', arena_observer.invoke))
                            stack.enter_context(patch.object(arena_owner._arena_image, '_entry', arena_observer.entry))
                            stack.enter_context(patch.object(struct, 'pack',
                                arena_observer.guard('struct.pack', struct.pack)))
                            stack.enter_context(patch.object(LoweringSession, '_primitive',
                                arena_observer.guard('LoweringSession._primitive', original_primitive)))
                        for name in ('_name', '_exact_int', 'write_elf_object'):
                            target = '_reference' + name if name.startswith('_') else '_reference_' + name
                            replacement = (arena_observer.guard('elf.' + name, getattr(elf, target))
                                           if args.with_object_arena else forbid('elf.' + name))
                            stack.enter_context(patch.object(elf, target, replacement))
                        for name in HELPERS:
                            legacy = '_reference' + name
                            stack.enter_context(patch.object(backend, legacy,
                                helper_guard(legacy, getattr(backend, legacy))))
                        if byte_owner is not None:
                            stack.enter_context(patch.dict(os.environ, {
                                'HEPTA_HIA_BYTE_WRAPPER_MANIFEST': str(byte_manifest)}))
                            for name in ('normalize_exports', 'emit_wrapper'):
                                stack.enter_context(patch.object(byte_abi, '_reference_' + name,
                                    forbid('byte_abi.' + name)))
                        if emitter_owner is not None:
                            stack.enter_context(patch.dict(os.environ, {
                                'HEPTA_HIA_CORE_EMITTER_MANIFEST': str(emitter_manifest)}))
                            for name, method in backend._Emitter.__dict__.items():
                                if inspect.isfunction(method) and name != '__new__':
                                    stack.enter_context(patch.object(backend._Emitter, name,
                                        forbid('_Emitter.' + name)))
                        if paired_owner is not None:
                            from hepta.hia_core_lowering_selection import active_core_lowering
                            stack.enter_context(patch.dict(os.environ, {
                                'HEPTA_HIA_CORE_LOWERING_MANIFEST': str(paired_manifest)}))
                            for name, method in backend._Function.__dict__.items():
                                if inspect.isfunction(method) and name != '__new__':
                                    stack.enter_context(patch.object(backend._Function, name,
                                        forbid('_Function.' + name)))
                            for name in ('_reject', '_words', '_bounds', '_normalize', '_prologue'):
                                legacy = '_reference' + name
                                original_helper = getattr(backend, legacy)
                                def guarded_helper(*a, _name=legacy, _old=original_helper, **kw):
                                    if active_core_lowering() is not None:
                                        return forbid(_name)(*a, **kw)
                                    return _old(*a, **kw)
                                stack.enter_context(patch.object(backend, legacy, guarded_helper))
                    else:
                        stack.enter_context(patch.dict(os.environ, {
                            SELECTOR: '',
                            'HEPTA_HIA_MACHINE_OBJECT_COLD_REPORT': str(args.cold_report.resolve()) if args.cold_report else '',
                            'HEPTA_HIA_MACHINE_OBJECT_DEVELOPMENT_MANIFEST': '' if args.cold_report else str(manifest),
                            'HEPTA_HIA_MACHINE_OBJECT_FIXTURE_EVIDENCE': str(directory / 'component-fixture')}))
                    at = time.monotonic()
                    with (directory / (label + '.unittest.log')).open('x') as log:
                        with (attribution.run() if attribution is not None else nullcontext()):
                            result = unittest.TextTestRunner(stream=log, verbosity=2, resultclass=Result).run(suite)
                    row['seconds'] = time.monotonic() - at
                row.update(executed_ids=executed, tests_run=result.testsRun)
                for key in ('errors', 'failures', 'skipped', 'expectedFailures'):
                    row[key] = [[test.id(), detail] for test, detail in getattr(result, key)]
                row['unexpectedSuccesses'] = [test.id() for test in result.unexpectedSuccesses]
                row['strict_pass'] = strict_pass(result, loaded, executed)
                if not row['strict_pass']:
                    raise AssertionError('complete caller group failed: ' + label)
        required = set(native.modes)
        observed_modes = {row[1] for row, count in step_returns.items() if count > 0}
        observed_groups = {row[0] for row, count in step_returns.items() if count > 0}
        report['actual_original_object_step_groups'] = sorted(observed_groups)
        if args.with_object_arena:
            for label in ('original-machine', 'original-core'):
                arena_observers[label].require_complete()
            report['actual_complete_arena_writer_groups'] = sorted(arena_observers)
            observed_groups |= set(arena_observers)
        if report['retained_owner_entries'] or observed_groups != expected_groups or not step_returns:
            raise AssertionError('selected complete group did not enter actual HIA lowering')
        report['all_required_modes_attempted'] = required <= set(entries)
        report['all_required_modes_have_actual_step_returns'] = required <= observed_modes
        report['all_native_step_statuses_observed'] = all(actual_steps[str(v)] for v in (0, 1, 2))
        if not args.development_group:
            if (not report['all_required_modes_attempted']
                    or not report['all_required_modes_have_actual_step_returns']
                    or not report['all_native_step_statuses_observed']):
                raise AssertionError('complete actual HIA lowering policy/continuation ownership was not observed')
            report['complete_three_groups_executed'] = True
        if paired_owner is not None:
            report['paired_actual_native_step_returns'] = [
                dict(group=group, status=status, count=count)
                for (group, status), count in sorted(paired_steps.items())]
            for group in expected_groups - {'component'}:
                if not any(key[0] == group and count for key, count in paired_steps.items()):
                    raise AssertionError('paired Core Function owner did not return native steps: ' + group)
        if emitter_owner is not None:
            report['paired_emitter_actual_native_step_returns'] = [
                dict(group=group, status=status, count=count)
                for (group, status), count in sorted(emitter_steps.items())]
            for group in expected_groups - {'component'}:
                if not any(key[0] == group and count for key, count in emitter_steps.items()):
                    raise AssertionError('paired emitter owner did not return native steps: ' + group)
        if byte_owner is not None:
            report['paired_byte_actual_native_step_returns'] = [
                dict(group=group, status=status, count=count)
                for (group, status), count in sorted(byte_steps.items())]
            for group in expected_groups - {'component'}:
                if not any(key[0] == group and count for key, count in byte_steps.items()):
                    raise AssertionError('paired byte owner did not return native steps: ' + group)
        if args.with_object_fields:
            for group in ('original-machine', 'original-core'):
                observed = {mode for (label, mode, status, digest), count in field_steps.items()
                            if label == group and (mode, status) in ((1, 24), (2, 24), (3, 64), (4, 64)) and count > 0
                            and digest == field_image.image_sha256}
                if observed != {1, 2, 3, 4}:
                    raise AssertionError('complete caller group did not return all four native field layouts: ' + group)
            if field_host_pack_attempts:
                raise AssertionError('retained host field packing was attempted')
            report['all_original_caller_groups_returned_all_four_native_field_layouts'] = True
        if args.with_object_arena:
            report['all_original_caller_groups_returned_complete_native_arena_objects'] = True
        report['status'] = 'DEVELOPMENT_GROUP_PASS' if args.development_group else 'PASS'
    except BaseException:
        report['status'] = 'FAIL'
        report['exception'] = traceback.format_exc()
    finally:
        if args.with_object_arena:
            report['object_arena_native_entry_returns'] = [row for observer in arena_observers.values() for row in observer.entries]
            report['object_arena_complete_writer_returns'] = [row for observer in arena_observers.values() for row in observer.returns]
            report['object_arena_forbidden_path_attempts'] = [row for observer in arena_observers.values() for row in observer.guard_attempts]
            report['object_arena_scope_identities'] = arena_scope_identities
            report['object_arena_caller_attribution'] = {
                label: observer.attribution.ledger() for label, observer in arena_observers.items()}
            if report['status'] == 'PASS':
                try:
                    verify_arena_caller_attribution(report)
                except BaseException:
                    report['status'] = 'FAIL'
                    report['attribution_validation_error'] = traceback.format_exc()
        if args.with_object_fields:
            report['object_fields_native_entry_returns'] = [
                dict(group=group, mode=mode, status=status, image_sha256=digest, count=count)
                for (group, mode, status, digest), count in sorted(field_steps.items())]
            report['object_fields_host_pack_attempts'] = field_host_pack_attempts
            report['object_fields_scope_identities'] = field_scope_identities
        report['native_mode_entries'] = dict(entries)
        report['actual_native_step_statuses'] = dict(actual_steps)
        report['per_test_native_mode_entries'] = dict(per_test)
        report['group_native_mode_attempts'] = [
            {'group': group, 'mode': mode, 'count': count}
            for (group, mode), count in sorted(group_attempts.items())]
        report['native_mode_normal_returns'] = [
            {'group': group, 'mode': mode, 'count': count}
            for (group, mode), count in sorted(mode_returns.items())]
        report['native_step_returns'] = [
            {'group': row[0], 'mode': row[1], 'mode_number': row[2],
             'unit_index': row[3], 'bundle_image_index': row[3] + 1, 'unit_name': row[4],
             'image_sha256': row[5], 'abi_sha256': row[6],
             'bundle_sha256': row[7], 'status': row[8], 'count': count}
            for row, count in sorted(step_returns.items())]
        try:
            report['source_after'] = source_pins()
            report['source_stable'] = before == report['source_after']
            for role, values in (('caller', inputs), ('component', component_inputs)):
                observation = report['bundle_observations'].get(role)
                if observation is not None:
                    after = [(path, path.read_bytes()) for path, _ in values]
                    observation['input_bindings_after'] = bindings(after)
                    observation['stable'] = bool(values) and all(
                        old_path == new_path and old_raw == new_raw
                        for (old_path, old_raw), (new_path, new_raw) in zip(values, after))
                report[role + '_bundle_stable'] = bool(
                    observation is not None and observation.get('stable'))
            report['manifest_images_bundle_stable'] = all(
                report[role + '_bundle_stable'] for role in expected_roles)
            if not report['source_stable'] or not report['manifest_images_bundle_stable']:
                report['status'] = 'FAIL'
            if paired_owner is not None:
                after = [(path, path.read_bytes()) for path, _ in paired_inputs]
                report['paired_function_bundle']['input_bindings_after'] = bindings(after)
                report['paired_function_bundle']['stable'] = all(
                    path == current_path and raw == current_raw
                    for (path, raw), (current_path, current_raw) in zip(paired_inputs, after))
                if not report['paired_function_bundle']['stable']:
                    report['status'] = 'FAIL'
            if emitter_owner is not None:
                after = [(path, path.read_bytes()) for path, _ in emitter_inputs]
                report['paired_emitter_bundle']['input_bindings_after'] = bindings(after)
                report['paired_emitter_bundle']['stable'] = all(
                    path == current_path and raw == current_raw
                    for (path, raw), (current_path, current_raw) in zip(emitter_inputs, after))
                if not report['paired_emitter_bundle']['stable']:
                    report['status'] = 'FAIL'
            if byte_owner is not None:
                after = [(path, path.read_bytes()) for path, _ in byte_inputs]
                report['paired_byte_bundle']['input_bindings_after'] = bindings(after)
                report['paired_byte_bundle']['stable'] = all(
                    path == current_path and raw == current_raw
                    for (path, raw), (current_path, current_raw) in zip(byte_inputs, after))
                if not report['paired_byte_bundle']['stable']:
                    report['status'] = 'FAIL'
            if arena_image is not None:
                after = [(path, path.read_bytes()) for path, _ in arena_inputs]
                report['object_arena_bundle']['input_bindings_after'] = bindings(after)
                report['object_arena_bundle']['stable'] = bool(arena_inputs) and all(
                    path == current_path and raw == current_raw
                    for (path, raw), (current_path, current_raw) in zip(arena_inputs, after))
                if not report['object_arena_bundle']['stable']:
                    report['status'] = 'FAIL'
            if field_image is not None:
                after = [(path, path.read_bytes()) for path, _ in field_inputs]
                report['object_fields_bundle']['input_bindings_after'] = bindings(after)
                report['object_fields_bundle']['stable'] = bool(field_inputs) and all(
                    path == current_path and raw == current_raw
                    for (path, raw), (current_path, current_raw) in zip(field_inputs, after))
                if not report['object_fields_bundle']['stable']:
                    report['status'] = 'FAIL'
        except BaseException:
            report['status'] = 'FAIL'
            report['final_identity_error'] = traceback.format_exc()
        report['seconds'] = time.monotonic() - started
        (directory / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
        print(json.dumps({k: report.get(k) for k in ('schema', 'scope', 'status', 'seconds',
            'source_stable', 'manifest_images_bundle_stable', 'exception')}, sort_keys=True))
    return 0 if report['status'] in {'PASS', 'DEVELOPMENT_GROUP_PASS'} else 1


if __name__ == '__main__':
    raise SystemExit(main())
