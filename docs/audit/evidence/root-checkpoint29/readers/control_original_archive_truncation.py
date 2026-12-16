"""Independently confirm one already observed truncation in historical data.

The first control remains a failure of its assumed 26 sealed phases. This focused
control verifies the byte-level cause, without re-running native code or relaxing
the future reader's requirement that all 60 journals and archives be complete.
"""
from pathlib import Path
import binascii
from collections import Counter
import json
import os
import runpy
import stat
import struct
import time
import traceback
import zipfile

ROOT = Path(__file__).absolute().parent
READER = ROOT / 'read_cold_actual.py'
ORIGINAL_CONTROL = ROOT.parent / 'cold-wire-reader-control001'
OUTPUT = ROOT.parent / 'cold-wire-reader-control002'
COLD = Path('/tmp/runtime-private-header-cold1919-result-49869637611/original.zip')
COLD_PIN = {'bytes': 239584296, 'git_blob': '5b38dfa82210db94c2f8114370fd9d3d17606623',
            'sha256': 'd088eb8d51943872e50c68bdd3c7282d18f51593960de882586dd457aca7a7ca'}
READER_PIN = {'bytes': 74479, 'git_blob': '2c22f9a5f44295679000f16c89e17b3ed65908a6',
              'sha256': '42d578631aede3ca0363695f31bd416ba4599d54f1d417430a5fc46755f17589'}
ARCHIVE_NAME = 'chain/cold/qualification/original-scalar-casts.hiaqar'
JOURNAL_NAME = 'chain/cold/qualification/original-scalar-casts/evidence.hiaqj'


def main():
    api = runpy.run_path(str(READER), run_name='external_cold_archive_truncation_control')
    reader = api['Reader'](OUTPUT)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.audit.historical-cold-archive-truncation-focused-control.v1',
        'status': 'FAIL', 'original_run': 49869637611, 'original_source': '352d4edc034859c31fc18eb33c47b36e7d79ee65',
        'future_source': None, 'future_cold_executed': False, 'future_cold_qualified': False,
        'original_cold_product_passed': False, 'original_control_overwritten': False,
        'future_reader_relaxed': False, 'native_calls': 0, 'product_imports': 0, 'subprocess_calls': 0,
        'network_calls': 0, 'historical_complete_descendant_inventory_claimed': False}
    stream = opened = None
    try:
        reader.read(Path(__file__))
        api['check'](reader.read(READER), READER_PIN, 'unchanged future reader')
        first_raw = reader.read(ORIGINAL_CONTROL / 'RESULT.json')
        first = api['document'](first_raw)
        assert first['status'] == 'FAIL' and first['current_input_postflight_equal'] is True
        assert first['reader'] == READER_PIN and first['complete_phases'] == 25
        assert first['present_but_incomplete_phases'] == 3 and first['absent_phases'] == 32
        assert 'len(complete) == 26' in first['error']
        rows_raw = reader.read(ORIGINAL_CONTROL / 'COLD_ARCHIVE_MANIFEST.json')
        rows_list = api['document'](rows_raw)
        rows = {row['path']: row for row in rows_list}
        assert len(rows) == len(rows_list) == 2043
        assert sum(row['bytes'] for row in rows_list) == 997019822
        phases_raw = reader.read(ORIGINAL_CONTROL / 'PHASE_READBACKS.json')
        phases = api['document'](phases_raw)
        assert len(phases) == 60 and sum(row['declared']['node_count'] for row in phases) == 479890
        assert len({row['declared']['plan_sha256'] for row in phases}) == 44
        phase = next(row for row in phases if row['id'] == 'original-scalar-casts')
        assert phase['complete'] is False and phase['error'] == 'ValueError: phase archive body truncated'
        assert phase['decoded_journal']['complete_records'] == phase['declared']['node_count'] == 23768
        api['same_pin'](reader.read(COLD, keep=False, limit=COLD_PIN['bytes']), COLD_PIN, 'original historical ZIP')
        stream = os.fdopen(os.open(COLD, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC), 'rb')
        assert api['stamp'](os.fstat(stream.fileno())) == reader.current[str(COLD)]['physical']
        opened = zipfile.ZipFile(stream)
        infos = {row.filename: row for row in opened.infolist()}
        assert len(infos) == len(opened.infolist()) == len(rows) and set(infos) == set(rows)
        for name, info in infos.items():
            assert (info.file_size, info.compress_size, info.CRC, info.external_attr >> 16) == (
                rows[name]['bytes'], rows[name]['compressed_bytes'], rows[name]['crc32'], rows[name]['archive_mode'])
        with opened.open(ARCHIVE_NAME) as source, opened.open(JOURNAL_NAME) as journal:
            header = source.read(240)
            assert len(header) == 240 and header[:8] == b'HIAQAR01'
            count, node_count, plan_bytes = struct.unpack_from('<3Q', header, 8)
            length, size = struct.unpack_from('<2Q', header, 64)
            name = header[112:112 + length].decode('ascii')
            assert count == 1 and node_count == 23768 and plan_bytes == 1317875
            assert name == 'evidence.hiaqj' and size == 41671195
            assert header[32:64].hex() == phase['declared']['plan_sha256']
            assert header[80:112].hex() == rows[JOURNAL_NAME]['sha256']
            import hashlib
            archive_sha, archive_git = hashlib.sha256(), hashlib.sha1(b'blob 19464432\0')
            archive_sha.update(header)
            archive_git.update(header)
            archive_crc, archive_size, prefix_size = binascii.crc32(header), 240, 0
            journal_sha, journal_git = hashlib.sha256(), hashlib.sha1(b'blob 41671195\0')
            journal_crc, journal_size = 0, 0
            while True:
                part = source.read(1048576)
                if not part:
                    break
                other = journal.read(len(part))
                assert part == other
                archive_size += len(part)
                prefix_size += len(part)
                archive_sha.update(part)
                archive_git.update(part)
                archive_crc = binascii.crc32(part, archive_crc)
                journal_size += len(other)
                journal_sha.update(other)
                journal_git.update(other)
                journal_crc = binascii.crc32(other, journal_crc)
            while True:
                part = journal.read(1048576)
                if not part:
                    break
                journal_size += len(part)
                journal_sha.update(part)
                journal_git.update(part)
                journal_crc = binascii.crc32(part, journal_crc)
        archive_pin = {'bytes': archive_size, 'sha256': archive_sha.hexdigest(), 'git_blob': archive_git.hexdigest()}
        journal_pin = {'bytes': journal_size, 'sha256': journal_sha.hexdigest(), 'git_blob': journal_git.hexdigest()}
        api['same_pin'](archive_pin, rows[ARCHIVE_NAME], 'complete retained partial archive')
        api['same_pin'](journal_pin, rows[JOURNAL_NAME], 'complete retained journal')
        assert archive_crc & 0xffffffff == infos[ARCHIVE_NAME].CRC
        assert journal_crc & 0xffffffff == infos[JOURNAL_NAME].CRC
        assert archive_size == 19464432 and prefix_size == 19464192 and journal_size == size
        assert 240 + size - archive_size == 22207003
        plan_raw = opened.read('chain/cold/source/examples/hia_bootstrap/cold_plans/original-scalar-casts.hiacases')
        api['check'](plan_raw, phase['plan'], 'complete unchanged original phase plan')
        nodes = api['parse_plan'](plan_raw)

        class ArchiveView:
            zip = opened

            def check_identity(self):
                assert api['stamp'](os.fstat(stream.fileno())) == api['stamp'](COLD.lstat()) == reader.current[str(COLD)]['physical']

        view = ArchiveView()
        view.rows, view.infos = rows, infos
        try:
            api['phase_archive'](view, 'original-scalar-casts', plan_raw, nodes)
        except ValueError as error:
            assert str(error) == 'phase archive body truncated'
        else:
            raise AssertionError('original truncated archive was incorrectly accepted')
        view.check_identity()

        journal_records, calls, codes, modes = 0, 0, Counter(), Counter()
        complete_journals, sealed_phases = 0, 0
        for item in phases:
            sealed_phases += item['complete'] is True
            if 'records' not in item:
                continue
            raw = reader.read(ORIGINAL_CONTROL / 'phase-records' / (item['id'] + '.json'))
            api['check'](raw, item['records'], 'complete retained decoded record list')
            records = api['document'](raw)
            assert len(records) == item['decoded_journal']['complete_records'] == item['declared']['node_count']
            assert all(row['index'] == index and row['status'] == 0 for index, row in enumerate(records))
            complete_journals += 1
            journal_records += len(records)
            for row in records:
                if row['operation'] != 5:
                    continue
                call = row['native_call']
                modes[call['mode']] += 1
                code = call['receipt_header'][1 if call['mode'] == 0 else 9]
                code = code - (1 << 64) if code >= 1 << 63 else code
                codes[code] += 1
                calls += 1
        assert sealed_phases == 25 and complete_journals == 26 and journal_records == 237474
        assert calls == 12431
        assert all(api[name] is None for name in ('SOURCE_HEAD', 'RUN_ID', 'ARTIFACT_ID', 'PRIOR_RUN_ID', 'EXPECTED_NODES'))
        result.update(status='PASS_EXPECTED_REFUSAL', reader=READER_PIN, original_zip=COLD_PIN,
            first_control_result=api['pin'](first_raw), first_control_original_status='FAIL',
            first_control_failure_kind='Incorrect expectation that archive presence implied a complete sealed phase.',
            original_manifest=api['pin'](rows_raw), all_phase_readbacks=api['pin'](phases_raw),
            archive=archive_pin, journal=journal_pin, header=api['pin'](header),
            archive_header_bytes=64, entry_header_bytes=176, declared_entries=1, complete_entries=0,
            only_entry='evidence.hiaqj', entry_declared_bytes=size, retained_entry_prefix_bytes=prefix_size,
            missing_entry_bytes=size - prefix_size, archive_required_bytes=240 + size,
            full_retained_archive_matches_original_journal_prefix=True,
            archive_and_journal_full_bytes_hashed_and_crc_checked=True,
            strict_archive_decoder_refused_original_truncation=True,
            original_owner_deadline_seconds=180, original_cleanup_seconds=3,
            phase_directory_entries=60, distinct_plan_hashes=44, declared_plan_records=479890,
            complete_sealed_phases=sealed_phases, complete_journals=complete_journals,
            complete_journal_records=journal_records, complete_native_call_records=calls,
            native_call_modes=dict(modes), native_call_returncode_counts=dict(codes),
            complete_journal_with_truncated_archive=1, incomplete_journals=2, phases_not_occurred=32,
            all_future_bindings_unchanged=True,
            future_qualification_still_requires_60_complete_journals_and_archives=True)
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        errors = []
        if opened is not None:
            try:
                opened.close()
            except BaseException as error:
                errors.append({'archive_close': repr(error)})
        if stream is not None:
            try:
                assert api['stamp'](os.fstat(stream.fileno())) == api['stamp'](COLD.lstat()) == reader.current[str(COLD)]['physical']
            except BaseException as error:
                errors.append({'archive_identity': repr(error)})
            finally:
                stream.close()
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
        print(json.dumps({key: result[key] for key in ('status', 'complete_sealed_phases', 'complete_journals',
            'complete_journal_records', 'missing_entry_bytes', 'elapsed_ns') if key in result}), flush=True)
    return 0 if result['status'] == 'PASS_EXPECTED_REFUSAL' else 1


if __name__ == '__main__':
    raise SystemExit(main())
