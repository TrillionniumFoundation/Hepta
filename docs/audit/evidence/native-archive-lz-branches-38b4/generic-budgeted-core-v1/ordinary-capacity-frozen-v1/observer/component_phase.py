"""One ordinary positive numeric capacity phase using the retained slot carrier."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import struct
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import capture, error_record, parse_json, pin, require_pin, save_json, save_raw

INPUTS_PIN = {"bytes":48502,"git_blob":"b3c5bbbe49f9701d4ce8d44c0fa771879a7df837","sha256":"09acb5a0524e6b0f0ccd50c9416c4917ed2f96dcfd8fc2856ca7731ffb827102"}
PHASES = ('prepare', 'compile', 'inspect')


def no_ambient_selection():
    from hepta import hia_native_helpers as helpers
    from hepta import hia_default_native_pin as default_pin
    from hepta.hia_program import _VERIFIED_ADMISSION
    return (default_pin.RELEASE_PIN is None and not helpers.native_helpers_scope_active()
            and _VERIFIED_ADMISSION.get() is None
            and not any(key.startswith("HEPTA_HIA_") for key in os.environ))



def save_observation(out, observed, errors):
    rows = {}
    values = {
        'source.before.bin': observed.source_before, 'source.after.bin': observed.source_after,
        'output.bin': observed.output, 'workspace.bin': observed.workspace,
        'slots.before.bin': observed.slots_before, 'slots.after.bin': observed.slots_after,
        'result.bin': observed.result_slot,
    }
    for name, raw in values.items():
        try:
            rows[name] = save_raw(out / name, raw)
        except BaseException as error:
            errors[name] = error_record(error)
    try:
        value = {'abi_status': observed.abi_status, 'core_status': observed.core_status,
                 'input_unchanged': observed.source_unchanged, 'slots_unchanged': observed.slots_unchanged,
                 'result_slot_bytes': len(observed.result_slot), 'physical_result_write_bytes': 8,
                 'declared_initial_output_fill': 165, 'declared_initial_workspace_fill': 0,
                 'emitted_output_executed': False}
        rows['OBSERVATION.json'] = save_json(out / 'OBSERVATION.json', value)
    except BaseException as error:
        errors['OBSERVATION.json'] = error_record(error)
    try:
        compiled = observed.compiled_bytes()
        rows['compiled.bin'] = save_raw(out / 'compiled.bin', compiled)
    except BaseException as error:
        errors['compiled.bin'] = error_record(error)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=PHASES)
    parser.add_argument('out', type=Path)
    parser.add_argument('spec_sha256')
    args = parser.parse_args()
    out = args.out.absolute()
    record = {'schema': 'hepta.audit.generic-capacity.semantic-phase.v1', 'phase': args.phase,
              'success': False, 'native_component_calls': 0,
              'target_executed': None if args.phase == 'compile' else False,
              'compiler_api_call_attempted': False, 'installed_entry_executed': False,
              'emitted_output_executed': False, 'whole_compiler_qualified': False,
              'executed_python_code_attested': False}
    retained, errors = {}, {}
    selection = component = observed = None
    started = time.monotonic_ns()

    def read_bound(label, row):
        path = Path(row['path'])
        raw, before = capture(path)
        require_pin(raw, row)
        retained[label] = {'path': str(path), 'before': before}
        return raw

    try:
        config_raw = read_bound('frozen_config', {'path': str(HERE / 'INPUTS.json'), **INPUTS_PIN})
        config = parse_json(config_raw)
        spec_raw, before = capture(out / 'SPEC.json')
        if hashlib.sha256(spec_raw).hexdigest() != args.spec_sha256:
            raise ValueError('phase specification differs from the exact parent argument')
        spec = parse_json(spec_raw)
        if spec['phase'] != args.phase or spec['inputs_pin'] != INPUTS_PIN:
            raise ValueError('phase binding differs')
        retained['phase_specification'] = {'path': str(out / 'SPEC.json'), 'before': before}
        source = Path(config['source_root'])
        sys.path.insert(0, str(source))
        if not no_ambient_selection():
            raise ValueError('ambient native selection is not empty')
        record['no_ambient_selection_before'] = True
        if args.phase == 'prepare':
            from tools.prepare_hia_generic_budgeted_capacity_experiment import main as prepare_main
            manifest = out / 'compiler.manifest.json'
            original_argv = sys.argv
            try:
                sys.argv = [str(source / 'tools/prepare_hia_generic_budgeted_capacity_experiment.py'),
                            '--build-root', config['build_root'], '--output', str(manifest)]
                status = prepare_main()
            finally:
                sys.argv = original_argv
            if status != 0:
                raise ValueError('normal manifest entry did not succeed')
            raw, current = capture(manifest)
            record['manifest'] = {'path': str(manifest), **pin(raw)}
            record['manifest_current_observation'] = current
            value = parse_json(raw)
            if value['image'] != config['expected_build_image']:
                raise ValueError('normal selection names a different actual compiler image')
            record['source_signature'] = value['signature']
            record['selected_original_files'] = value['files']
        elif args.phase == 'compile':
            from hepta.hia_generic_budgeted_capacity_experiment import CurrentCoreCompilerSelection, NativeCurrentCoreCompiler
            manifest_raw = read_bound('selected_manifest', spec['manifest'])
            input_raw = read_bound('actual_compiler_input', spec['input'])
            require_pin(input_raw, config['actual_input'])
            if len(input_raw) != config['actual_input']['bytes']:
                raise ValueError('the frozen complete eight-byte seed must be the capacity input')
            selection = CurrentCoreCompilerSelection(spec['manifest']['path'], hashlib.sha256(manifest_raw).hexdigest())
            if selection.identity['image'] != config['expected_build_image']:
                raise ValueError('selected actual compiler identity differs')
            record['selection_identity'] = selection.identity
            record['compiler_image'] = pin(selection._image)
            record['compiler_descriptor'] = pin(selection._descriptor)
            component = NativeCurrentCoreCompiler(selection)
            record['compiler_api_call_attempted'] = True
            observed = component.observe_compile(input_raw)
            record['native_component_calls'] = 1
            record['target_executed'] = True
            # A normal return is distinct from the later full numeric reference comparison.
            compiled = observed.compiled_bytes()
            record['compiled_length'] = len(compiled)
            record['compiler_returned'] = True
        else:
            reference_raw = read_bound('reference_complete_compiled_output', spec['reference'])
            require_pin(reference_raw, config['reference']['expected'])
            reference_workspace = read_bound('reference_complete_workspace', spec['reference_workspace'])
            require_pin(reference_workspace, config['reference']['expected_workspace'])
            raw = {name: read_bound('actual_observation_' + name, row)
                   for name, row in spec['observations'].items()}
            expected_names = {'source.before.bin', 'source.after.bin', 'output.bin', 'workspace.bin',
                              'slots.before.bin', 'slots.after.bin', 'result.bin',
                              'OBSERVATION.json', 'compiled.bin'}
            if set(raw) != expected_names:
                raise ValueError('complete actual compiler observation is required')
            require_pin(raw['source.before.bin'], config['actual_input'])
            if raw['source.after.bin'] != raw['source.before.bin']:
                raise ValueError('actual capacity component changed its complete numeric input')
            observation = parse_json(raw['OBSERVATION.json'])
            if (observation['abi_status'] != 0 or observation['core_status'] != len(reference_raw)
                    or observation['emitted_output_executed'] is not False):
                raise ValueError('compiler ABI and Core results differ from the finite expected result')
            if raw['result.bin'] != struct.pack('<Q', len(reference_raw)) + b'\xa5' * 8:
                raise ValueError('the complete physical result slot differs')
            if raw['compiled.bin'] != reference_raw:
                raise ValueError('complete capacity output differs from the independent numeric reference')
            if raw['output.bin'] != reference_raw + b'\xa5' * ((1 << 20) - len(reference_raw)):
                raise ValueError('actual complete output or untouched tail differs')
            if len(raw['workspace.bin']) != 1 << 20:
                raise ValueError('actual workspace extent differs')
            if raw['workspace.bin'] != reference_workspace:
                raise ValueError('complete actual workspace differs from the retained finite reference')
            if len(raw['slots.before.bin']) != 48 or raw['slots.before.bin'] != raw['slots.after.bin']:
                raise ValueError('actual argument slots changed')
            slots = struct.unpack('<6Q', raw['slots.before.bin'])
            if slots[1::2] != (config['actual_input']['bytes'], 1 << 20, 1 << 20):
                raise ValueError('actual argument buffer lengths differ')
            intervals = [(slots[i], slots[i] + slots[i + 1]) for i in (0, 2, 4)]
            if (any(not 0 < start < end < 1 << 64 for start, end in intervals)
                    or any(max(a[0], b[0]) < min(a[1], b[1])
                           for i, a in enumerate(intervals) for b in intervals[i + 1:])):
                raise ValueError('the caller recorded overlapping or invalid actual argument intervals')
            record['finite_complete_output_equal_bound_reference'] = True
            record['finite_complete_workspace_equal_bound_reference'] = True
            record['actual_input'] = pin(raw['source.before.bin'])
            record['actual_output'] = pin(raw['compiled.bin'])
            record['observed_argument_intervals_disjoint'] = True
            record['physical_ownership_general_proof'] = False
            record['whole_compiler_refinement_proved'] = False
            record['machine_code_safety_proved'] = False
        record['success'] = True
    except BaseException as error:
        record['first_exception'] = {**error_record(error), 'traceback': traceback.format_exc()}
    finally:
        if component is not None:
            if observed is None:
                observed = component.last_observation
            if observed is not None:
                record['native_component_calls'] = 1
                record['target_executed'] = True
                record['observation_files'] = save_observation(out, observed, errors)
            if component.last_after_error is not None:
                errors['component_after_observation'] = component.last_after_error
            try:
                component.close()
                record['mapping_closed'] = True
            except BaseException as error:
                errors['mapping_close'] = error_record(error)
        if args.phase == 'compile' and not record['compiler_api_call_attempted']:
            record['target_executed'] = False
        if selection is not None:
            try:
                selection.check()
                record['selected_files_preserved'] = True
            except BaseException as error:
                errors['selected_files_after'] = error_record(error)
        for label, row in retained.items():
            try:
                _, after = capture(Path(row['path']))
                row['after'] = after
                row['unchanged'] = after == row['before']
                if not row['unchanged']:
                    errors[label] = {'type': 'InputChanged', 'message': row['path']}
            except BaseException as error:
                errors[label] = error_record(error)
        if record.get('no_ambient_selection_before'):
            try:
                record['no_ambient_selection_after'] = no_ambient_selection()
                if not record['no_ambient_selection_after']:
                    raise ValueError('ambient helper or admission state changed')
            except BaseException as error:
                errors['ambient_selection_after'] = error_record(error)
        record['retained_inputs'] = retained
        record['finally_errors'] = errors
        record['elapsed_ns'] = time.monotonic_ns() - started
        record['success'] = bool(record['success'] and 'first_exception' not in record and not errors)
        try:
            save_json(out / 'CHILD_RESULT.json', record)
        except BaseException as error:
            record['success'] = False
            print(json.dumps({'unwritten_child_result': record, 'write_error': error_record(error)}, sort_keys=True))
        print(json.dumps({key: record.get(key) for key in (
            'phase', 'success', 'native_component_calls', 'target_executed',
            'emitted_output_executed', 'first_exception', 'finally_errors')}, sort_keys=True))
    return 0 if record['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
