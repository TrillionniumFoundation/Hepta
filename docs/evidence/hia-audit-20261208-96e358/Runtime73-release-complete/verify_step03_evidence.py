"""Read only the fixed completed release-step logs; do not execute products."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).parent
OLD = Path('/tmp/hia-runtime-512-complete-log-recovery-96e358/original-nextest-all-features.log')
NEW = ROOT / 'logs/013-original-release-step-3.stderr'
PATTERN = re.compile(r'^\s*(PASS|FAIL|TIMEOUT|LEAK|XFAIL|XPASS)\s+\[\s*([0-9.]+)s\]\s+\(\s*(\d+)/(\d+)\)\s+(\S+)\s+(.+)$', re.MULTILINE)


def digest(raw: bytes) -> dict:
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def parse(path: Path, size: int, sha256: str, count: int) -> tuple[dict, bytes, int]:
    raw = path.read_bytes()
    assert digest(raw) == {'bytes': size, 'sha256': sha256}
    text = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', raw.decode('utf-8'))
    rows = {}
    occurrences = 0
    for status, seconds, position, denominator, binary, method in PATTERN.findall(text):
        occurrences += 1
        key = binary + ' ' + method
        value = {'status': status, 'seconds': float(seconds),
                 'position': int(position), 'denominator': int(denominator)}
        assert key not in rows or rows[key] == value, ('conflicting repeated log row', key)
        rows[key] = value
    assert len(rows) == count
    assert {v['position'] for v in rows.values()} == set(range(1, count + 1))
    assert {v['denominator'] for v in rows.values()} == {count}
    return rows, raw, occurrences


def save(name: str, value: object) -> dict:
    raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode('utf-8')
    path = ROOT / name
    if path.exists():
        assert path.read_bytes() == raw, ('refuse evidence overwrite', name)
    else:
        path.write_bytes(raw)
    return {'path': name, **digest(raw)}


def main() -> None:
    old, old_raw, old_occurrences = parse(OLD, 428475, '503883c39e7ad5db2f7f40b84f19991717f78f39570a93d0083bed84fbcf476b', 2732)
    current, current_raw, current_occurrences = parse(NEW, 434948, '44897cf842c74e33a827d2fbdc0a9b857db71099a1455dda9b6f9c8203295046', 2813)
    assert old_occurrences == 2736 and current_occurrences == 2813
    assert sum(v['status'] == 'PASS' for v in old.values()) == 2728
    assert sum(v['status'] == 'FAIL' for v in old.values()) == 4
    assert all(v['status'] == 'PASS' for v in current.values())
    assert set(old).issubset(current)
    summary = [line.strip() for line in current_raw.decode().splitlines()
               if re.search(r'\bSummary\s+\[', line)]
    assert summary == ['Summary [1600.631s] 2813 tests run: 2813 passed (1 slow), 50 skipped']
    assert re.search(r'\nRan 9 tests in 0\.685s\n\nOK\n\Z', current_raw.decode())
    ids = save('CURRENT_EXECUTED_IDS.json', sorted(current))
    result = {
        'schema': 'runtime73-release-step03-independent-evidence-review.v1',
        'source_commit': '73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1',
        'original_job_id': '1a2579545b2-e37d-1e4a2',
        'scope': 'Pure data review of completed original step03 logs; no product or test reexecution.',
        'current_log': digest(current_raw), 'historical_log': digest(old_raw),
        'executed_unique_ids': 2813, 'passed_unique_ids': 2813,
        'duplicate_executed_ids': 0, 'executed_positions': 'all integers 1 through 2813',
        'current_log_row_occurrences': current_occurrences,
        'historical_log_row_occurrences': old_occurrences,
        'historical_identical_failure_rows_reprinted': 4,
        'executed_ids': ids,
        'skipped_summary_count': 50,
        'skipped_ids_printed_by_original_protocol': False,
        'skipped_tests_qualified': False,
        'summary_lines': summary,
        'original_2732_executed_ids_all_retained_and_passed': True,
        'historical_48_skips_remain_unqualified_by_old_run': True,
        'historical_four_failed_ids_current_results': {
            key: {'historical': old[key], 'current': current[key]}
            for key in sorted(old) if old[key]['status'] == 'FAIL'
        },
        'new_executed_ids': sorted(set(current) - set(old)),
        'file_capabilities_tests': {
            'reported_count': 9, 'reported_status': 'OK',
            'individual_ids_printed_by_original_protocol': False,
            'included_in_nextest_2813': False,
        },
        'release_overall_pass_claimed': False,
        'native_or_whole_worker_qualification_claimed': False,
    }
    assert len(result['new_executed_ids']) == 81
    review = save('STEP03_METHOD_ID_VERIFICATION.json', result)
    print(json.dumps({'review': review, 'executed_ids': ids, 'unique': 2813, 'passed': 2813,
                      'skipped': 50, 'historical_ids_missing': 0, 'new_ids': 81}, sort_keys=True))


if __name__ == '__main__':
    main()
