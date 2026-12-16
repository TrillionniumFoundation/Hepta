"""Exercise the future data reader only on one retained historical failed cold.

The original product is never imported or run. The future reader remains unbound.
This checks complete old data decoding; it cannot qualify any current product.
"""
from pathlib import Path
import json
import runpy
import time
import traceback

ROOT = Path(__file__).absolute().parent
READER = ROOT / 'read_cold_actual.py'
OUTPUT = ROOT.parent / 'cold-wire-reader-control001'
COLD = Path('/tmp/runtime-private-header-cold1919-result-49869637611/original.zip')
CONSTRUCTION = Path('/tmp/runtime-vm-word-access-001/original-construct.zip')
COLD_PIN = {'bytes': 239584296, 'git_blob': '5b38dfa82210db94c2f8114370fd9d3d17606623',
            'sha256': 'd088eb8d51943872e50c68bdd3c7282d18f51593960de882586dd457aca7a7ca'}
CONSTRUCTION_PIN = {'bytes': 111495575, 'git_blob': 'bc2adca859ca28cfd5a6b6d2a34a53b2340d65e8',
                    'sha256': '4a30feab898b3b38bd45d228c84d85fc8ebd0c3c7331c533ce96219f2a29eb8a'}


def main():
    api = runpy.run_path(str(READER), run_name='external_cold_data_reader_format_control')
    started = time.monotonic_ns()

    class ProgressReader(api['Reader']):
        def write(self, name, value):
            result = super().write(name, value)
            if name.startswith('phase-archives/'):
                print(json.dumps({'complete_old_phase': name, 'data_output': result}), flush=True)
            return result

    reader = ProgressReader(OUTPUT)
    result = {'schema': 'hepta.audit.unbound-cold-reader-original-format-control.v1',
        'status': 'FAIL', 'original_cold_run': 49869637611, 'original_construction_run': 49852873575,
        'original_cold_product_passed': False, 'current_cold_executed': False,
        'current_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'target_calls': 0, 'native_executions': 0, 'product_imports': 0, 'subprocess_calls': 0, 'network_calls': 0,
        'scope': 'Complete retained historical data format only; current source/run/artifact bindings remain None.'}
    try:
        reader.read(Path(__file__))
        source = reader.read(READER)
        result['reader'] = api['pin'](source)
        future = ['SOURCE_HEAD', 'SOURCE_TREE', 'SOURCE_COUNT', 'SOURCE_BYTES', 'RUNNER_HEAD', 'RUNNER_TREE',
                  'RUN_ID', 'JOB_ID', 'ARTIFACT_ID', 'ARTIFACT_PIN', 'ARTIFACT_MEMBERS', 'ARTIFACT_EXPANDED_BYTES',
                  'PRIOR_RUN_ID', 'PRIOR_JOB_ID', 'PRIOR_RUNNER_HEAD', 'PRIOR_ARTIFACT_ID', 'PRIOR_ARTIFACT_PIN',
                  'PRIOR_READER_PIN', 'PRIOR_MEMBERS', 'PRIOR_EXPANDED_BYTES', 'PRIOR_SUPPLIER', 'NATIVE_SOURCE_BYTES',
                  'EXPECTED_NODES']
        assert all(api[name] is None for name in future)
        touched = []
        parser = api['argparse'].ArgumentParser

        def forbidden_parser(*args, **kwargs):
            touched.append(True)
            raise AssertionError('unbound main reached argument parsing')

        try:
            api['argparse'].ArgumentParser = forbidden_parser
            try:
                api['main']()
            except ValueError as error:
                assert str(error) == 'actual cold reader inputs are UNBOUND'
            else:
                raise AssertionError('unbound main unexpectedly returned')
        finally:
            api['argparse'].ArgumentParser = parser
        assert not touched
        result['unbound_main_rejected_before_argument_parsing'] = True

        cold = api['Archive'](reader, COLD, COLD_PIN, 2043, 997019822, 'historical failed cold')
        construction = api['Archive'](reader, CONSTRUCTION, CONSTRUCTION_PIN, 2051, 466899580,
                                      'historical original construction')
        reader.write('COLD_ARCHIVE_MANIFEST.json', sorted(cold.rows.values(), key=lambda row: row['path']))
        reader.write('CONSTRUCTION_ARCHIVE_MANIFEST.json', sorted(construction.rows.values(), key=lambda row: row['path']))
        original = cold.json('observation/RESULT.json')
        original_construct = construction.json('observation/RESULT.json')
        assert original['status'] == 'FAIL' and original_construct['status'] == 'PASS'
        assert original['source_head'] == original_construct['source_head'] == '352d4edc034859c31fc18eb33c47b36e7d79ee65'
        member_manifest = cold.json('inputs/ORIGINAL_MEMBER_MANIFEST.json')
        assert member_manifest['run_id'] == 49852873575 and member_manifest['archive'] == CONSTRUCTION_PIN
        assert {row['path']: row for row in member_manifest['members']} == construction.rows
        contract_raw = construction.body('export/run/source/docs/HIA_SELFHOST_CORE_SUPPORT.json')
        assert contract_raw == cold.body('chain/cold/source/docs/HIA_SELFHOST_CORE_SUPPORT.json')
        contract = api['document'](contract_raw)
        catalog = contract['native_cold_qualification']['phase_plan_catalog']
        assert len(catalog) == 60 and len({row['plan_sha256'] for row in catalog}) == 44
        assert sum(row['node_count'] for row in catalog) == 479890
        owner_raw = cold.body('chain/cold/process-owner.receipt')
        owner = api['decode_owner'](owner_raw)
        assert owner['owner_success'] is False and owner['header']['status'] == 2
        assert owner['header']['leader_returncode'] == 124 and owner['header']['deadline_expired'] == 1
        assert owner['header']['kernel_echild'] == owner['header']['leader_reaped'] == owner['header']['final_empty_scan'] == 1
        assert owner['native_workload_ns'] == 180010151312 and owner['native_cleanup_ns'] == 23784557
        reader.write('ORIGINAL_FAILED_OWNER_RECORDS.json', owner)
        phases = api['phase_readbacks'](reader, cold, construction, {'contract': contract})
        complete = [row for row in phases if row['complete']]
        partial = [row for row in phases if row['journal_present'] and not row['complete']]
        absent = [row for row in phases if not row['journal_present']]
        result['complete_phases'] = len(complete)
        result['present_but_incomplete_phases'] = len(partial)
        result['absent_phases'] = len(absent)
        result['partial_details'] = partial
        result['complete_plan_records'] = sum(row['decoded_journal']['complete_records'] for row in complete)
        result['complete_native_call_records'] = sum(row['native_call_records'] for row in complete)
        result['complete_logical_bytes'] = sum(row['decoded_journal']['logical_bytes'] for row in complete)
        result['complete_phase_ids'] = [row['id'] for row in complete]
        assert len(phases) == 60 and len(complete) == 26 and len(partial) == 2 and len(absent) == 32
        assert {row['id'] for row in partial} == {'original-names', 'modified-names'}
        assert all('cover the full fixed plan' in row['error'] or 'truncated' in row['error'] for row in partial)
        assert all(row['decoded_journal']['all_record_headers_and_full_inputs_match_complete_plan'] is True
                   and row['decoded_journal']['all_record_result_bytes_fully_hashed'] is True for row in complete)
        assert all(api[name] is None for name in future)
        result.update(status='PASS_FORMAT_CONTROL', fixed_plan_phases=60, unique_fixed_plan_hashes=44,
                      fixed_plan_records=479890, future_bindings_still_unbound=len(future),
                      complete_original_archive_bytes=COLD_PIN['bytes'] + CONSTRUCTION_PIN['bytes'],
                      complete_original_member_bytes=997019822 + 466899580,
                      all_archive_member_bytes_hashed_and_crc_checked=True,
                      source_member_limit=67108864, native_member_limit=268435456)
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        errors = []
        for archive in reader.archives:
            try:
                archive.check_identity()
            except BaseException as error:
                errors.append({'archive': archive.label, 'error': repr(error)})
            finally:
                try:
                    archive.close()
                except BaseException as error:
                    errors.append({'archive': archive.label, 'close_error': repr(error)})
        for path in sorted(reader.current):
            try:
                reader.read(path, keep=False, limit=None, postflight=True)
            except BaseException as error:
                errors.append({'path': path, 'error': repr(error)})
        result['current_input_postflight_errors'] = errors
        result['current_input_postflight_equal'] = not errors
        result['current_input_files'] = len(reader.current)
        result['current_input_bytes'] = sum(row['pin']['bytes'] for row in reader.current.values())
        result['elapsed_ns'] = time.monotonic_ns() - started
        if errors:
            result['status'] = 'FAIL'
        reader.write('CURRENT_INPUTS.private.json', reader.current)
        reader.write('RESULT.json', result)
        print(json.dumps({key: result[key] for key in ('status', 'complete_phases', 'present_but_incomplete_phases',
            'absent_phases', 'complete_plan_records', 'complete_native_call_records', 'elapsed_ns') if key in result}), flush=True)
    return 0 if result['status'] == 'PASS_FORMAT_CONTROL' else 1


if __name__ == '__main__':
    raise SystemExit(main())
