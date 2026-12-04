"""Independent pure-data cross checks for the original c2 receipt decomposition."""
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
ORIGINAL = Path('/tmp/hia-root-b1359-20261204/c2-formal')
ANALYSIS_SHA = '5d1f05c16385374d8d8e4f3c8fd385cb2def19e8f0d48e18253e6c7762eea1fe'


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha(raw)}


def canon(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def read_pin(ref):
    raw = (ROOT / ref['name']).read_bytes()
    need(pin(raw) == {k: ref[k] for k in ('bytes', 'sha256')}, 'complete derived file differs')
    return json.loads(raw)


def main():
    raw = (ROOT / 'ANALYSIS.json').read_bytes()
    need(sha(raw) == ANALYSIS_SHA, 'original analysis differs')
    report = json.loads(raw)
    need(report['analysis_complete'] is True and report['original_input_unchanged'] is True
         and report['qualification'] is False and report['native_images_executed'] == 0,
         'analysis scope differs')
    inv_raw = (ORIGINAL / 'COMPLETE-INVENTORY-v2.json').read_bytes()
    need(pin(inv_raw) == report['source_pins']['original_inventory'], 'original whole inventory differs')
    inventory = json.loads(inv_raw)
    first_raw = (ORIGINAL / 'FIRST-CAUSE.json').read_bytes()
    need(pin(first_raw) == report['source_pins']['original_first_cause'], 'original first-cause differs')
    first = json.loads(first_raw)
    grouped = {'cold': defaultdict(lambda: {'calls': 0, 'elapsed_ns': 0, 'rc': Counter()}),
               'toolchain': defaultdict(lambda: {'calls': 0, 'elapsed_ns': 0, 'rc': Counter()})}
    native = defaultdict(lambda: {'calls': 0, 'native_elapsed_ns': 0, 'outer_elapsed_ns': 0,
                                  'phases': Counter(), 'source_extents': Counter()})
    by_observer = defaultdict(lambda: {'counted_calls': 0, 'outer_elapsed_ns': 0, 'inner_elapsed_ns': 0})
    all_refs = {}
    longest = []
    for row in report['phases']:
        row_data = read_pin(row['row_file'])
        need(row_data == {k: v for k, v in row.items() if k != 'row_file'}, 'per-phase report mismatch')
        runs = read_pin(row['runs_file'])
        all_refs[row['row_file']['name']] = {k: row['row_file'][k] for k in ('bytes', 'sha256')}
        all_refs[row['runs_file']['name']] = {k: row['runs_file'][k] for k in ('bytes', 'sha256')}
        need(len(runs) == row['complete_run_records'], 'complete RUN count mismatch')
        need(sum(r['elapsed_ns'] for r in runs) == row['complete_target_elapsed_ns'], 'per-phase sum differs')
        need(sum((r.get('native_inner_clock') or {}).get('elapsed_ns', 0) for r in runs)
             == row['complete_native_inner_elapsed_ns'], 'per-phase inner sum differs')
        need(inventory[row['member']]['sha256'] == row['physical_sha256']
             and inventory[row['member']]['bytes'] == row['physical_bytes'], 'original journal pin differs')
        for run in runs:
            need(type(run['elapsed_ns']) is int and run['elapsed_ns'] >= 0, 'child elapsed domain')
            origin = run.get('image_origin') or {}
            key = origin.get('sha256') or 'unresolved-import-handle:' + str(run['image_handle'])
            group = grouped[row['scope']][key]
            group['calls'] += 1
            group['elapsed_ns'] += run['elapsed_ns']
            group['rc'][str(run['returncode'])] += 1
            if row['scope'] != 'cold':
                continue
            longest.append({'phase': row['phase'], 'node': run['index'], 'elapsed_ns': run['elapsed_ns'],
                            'image': origin, 'source': run.get('source_origin'),
                            'receipt_sha256': run['receipt_sha256'], 'returncode': run['returncode']})
            clock = run.get('native_inner_clock')
            if clock is None:
                continue
            need(type(clock['elapsed_ns']) is int and 0 <= clock['elapsed_ns'] <= run['elapsed_ns'],
                 'inner measured elapsed domain')
            packet = run['source_origin']['native_byte_abi']
            need(clock['image_sha256'] == packet['image_sha256']
                 and clock['source_sha256'] == packet['source_sha256']
                 and clock['source_bytes'] == packet['source_bytes']
                 and clock['image_bytes'] == packet['image_bytes'], 'packet identity differs')
            g = native[clock['image_sha256']]
            g['calls'] += 1
            g['native_elapsed_ns'] += clock['elapsed_ns']
            g['outer_elapsed_ns'] += run['elapsed_ns']
            g['phases'][row['phase']] += 1
            g['source_extents'][str(clock['source_bytes'])] += 1
            obs = by_observer[key]
            obs['counted_calls'] += 1
            obs['outer_elapsed_ns'] += run['elapsed_ns']
            obs['inner_elapsed_ns'] += clock['elapsed_ns']
    for scope, groups in grouped.items():
        prior = report['scopes'][scope]
        need(sum(g['calls'] for g in groups.values()) == prior['complete_run_records'], 'scope count')
        need(sum(g['elapsed_ns'] for g in groups.values()) == prior['complete_target_elapsed_ns'], 'scope sum')
        need(set(groups) == set(prior['image_groups']), 'scope group identities')
        for key, g in groups.items():
            need(g['calls'] == prior['image_groups'][key]['calls']
                 and g['elapsed_ns'] == prior['image_groups'][key]['elapsed_ns'], 'scope group aggregate')
    need(set(native) == set(report['scopes']['cold']['native_image_groups']), 'native group identity')
    for key, g in native.items():
        for field in ('calls', 'native_elapsed_ns', 'outer_elapsed_ns'):
            need(g[field] == report['scopes']['cold']['native_image_groups'][key][field], 'native group sum')
    needed = set(grouped['cold']) | set(grouped['toolchain']) | set(native)
    longest.sort(key=lambda r: r['elapsed_ns'], reverse=True)
    for row in longest[:24]:
        if row['source']:
            needed.add(row['source']['sha256'])
    matched = defaultdict(list)
    zip_path = ORIGINAL / 'artifact-15824284782.zip'
    before = zip_path.stat()
    physical_fields = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    with zipfile.ZipFile(zip_path) as archive:
        for name, metadata in inventory.items():
            if metadata['sha256'] not in needed:
                continue
            raw = archive.read(name)
            need(pin(raw) == {k: metadata[k] for k in ('bytes', 'sha256')}, 'mapped original image/source bytes differ')
            matched[sha(raw)].append({'member': name, 'bytes': len(raw), 'whole_bytes_read': True})
        for name in ['hia-formal-cold.native-cold/cold/source/tools/hia_native_observer_template.S']:
            raw = archive.read(name)
            need(pin(raw) == {k: inventory[name][k] for k in ('bytes', 'sha256')}, 'original clock writer differs')
            all_refs['original_member:' + name] = pin(raw)
    after = zip_path.stat()
    need(all(getattr(before, k) == getattr(after, k) for k in physical_fields), 'input ZIP changed')
    cold_rows = [r for r in report['phases'] if r['scope'] == 'cold']
    unfinished = [{k: r[k] for k in ('phase', 'complete_records', 'expected_node_count', 'diagnostic_complete')}
                  for r in cold_rows if not r['complete_expected_records']]
    native_rows = []
    for digest, g in sorted(native.items(), key=lambda item: item[1]['native_elapsed_ns'], reverse=True):
        native_rows.append(dict(sha256=digest, artifact_members=matched.get(digest, []),
                                **{k: dict(v) if isinstance(v, Counter) else v for k, v in g.items()}))
    scope_rows = {}
    for scope, groups in grouped.items():
        scope_rows[scope] = [dict(sha256=h, calls=g['calls'], elapsed_ns=g['elapsed_ns'],
            returncodes=dict(g['rc']), artifact_members=matched.get(h, []))
            for h, g in sorted(groups.items(), key=lambda item: item[1]['elapsed_ns'], reverse=True)]
    summary = {
        'schema': 'hepta.hia.c2-physical-child-cost-cross-binding.v1',
        'readback_passed': True, 'qualification': False, 'native_images_executed': 0,
        'source_head': report['source_head'], 'source_tree': report['source_tree'],
        'artifact': {k: report['artifact'][k] for k in ('bytes', 'sha256')},
        'analysis': {'bytes': (ROOT / 'ANALYSIS.json').stat().st_size, 'sha256': ANALYSIS_SHA},
        'all_44_original_journals_decoded': True,
        'whole_original_member_pins_checked': True, 'all_44_run_files_and_phase_reports_full_read': True,
        'complete_cold_run_records': report['scopes']['cold']['complete_run_records'],
        'complete_cold_child_elapsed_ns': report['scopes']['cold']['complete_target_elapsed_ns'],
        'complete_native_inner_elapsed_ns': report['scopes']['cold']['complete_native_inner_elapsed_ns'],
        'cold_node_records_complete': report['scopes']['cold']['complete_records'],
        'original_planned_nodes': first['planned_nodes'], 'original_planned_phases': first['planned_phases'],
        'complete_expected_phase_journals': sum(r['complete_expected_records'] for r in cold_rows),
        'clean_but_incomplete_phase_prefixes': unfinished,
        'phase_journals_absent': first['phase_journals_absent'],
        'complete_original_archives': first['complete_phase_archive_byte_inventories'],
        'original_cold_work_ns': report['owners']['cold']['work_ns'],
        'original_cold_cleanup_ns': report['owners']['cold']['cleanup_ns'],
        'original_cold_result': 'timeout', 'child_elapsed_is_not_wall': True,
        'inner_is_nested_not_additive': True, 'hotspot_CPU_sample_or_counterfactual': False,
        'direct_image_elapsed': scope_rows, 'native_inner_elapsed': native_rows,
        'matched_subset_by_observer': {h: dict(g, matched_subset_difference_ns=g['outer_elapsed_ns']-g['inner_elapsed_ns'])
                                       for h, g in by_observer.items()},
        'longest_original_cold_calls': longest[:24],
        'complete_derived_file_inventory': all_refs,
        'limitations': [
            'No original job, native code, model, or business request was replayed.',
            'Clean physical/logical EOF is not completion of the planned phase domain.',
            'Child elapsed may overlap and nest and cannot be summed with ABI elapsed or equated to wall time.',
            'Wrapper minus ABI includes setup, mapping, IO and observation and is not demonstrated removable cost.',
            'SHA and journal codec execute inside the driver and are not individually timed by RUN receipts.',
            'Unmatched image/source hashes remain unresolved; names are never assigned from sizes or chronology.',
            'Complete journal domains do not substitute for missing original sealed phase archives.',
        ],
    }
    target = ROOT / 'CROSS-BINDING.json'
    with target.open('xb') as output:
        data = canon(summary)
        output.write(data)
    print(json.dumps({'readback_passed': True, 'report': dict(name=target.name, **pin(data)),
                      'matched_full_original_members': sum(len(v) for v in matched.values()),
                      'cold_run_records': summary['complete_cold_run_records'],
                      'full_phase_journals': summary['complete_expected_phase_journals'],
                      'incomplete_phase_prefixes': unfinished,
                      'observer': summary['matched_subset_by_observer'], 'qualification': False}), flush=True)


if __name__ == '__main__':
    main()
