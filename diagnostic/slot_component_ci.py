"""Explicit Slot field-profile preparation and complete source custody.

The unchanged original Slot public-v4 supervisor is a separate workflow step.
This observer does not make a new product commit, change an author default, or
substitute for the normal-generator test, native ABI, or current cold admission.
"""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_custody as h

HERE = Path(__file__).resolve().parent
PATH = 'examples/hia_bootstrap/slot_operations.hepta'
OLD = {'bytes': 113306, 'sha256': 'd67c3102bc84c4cc266ade0106ab418876b70f7d85752908048517c91a4e4ee2'}
NEW = {'bytes': 209996, 'sha256': '856cccd91b1597b79c9ce0e8202533bf855f2577aa9b9618c652b83d48033878'}


def load(path):
    return json.loads(h.held(path)[0])


def inputs(manifest_sha):
    raw, version = h.held(HERE / 'manifest.json')
    h.need(h.pin(raw)['sha256'] == manifest_sha, 'whole immutable experiment manifest')
    manifest = json.loads(raw)
    h.need(manifest['source_commit'] == h.HEAD and manifest['source_tree'] == h.TREE,
           'exact source authority')
    own = {'manifest.json': (raw, version)}
    for name, expected in manifest['files'].items():
        h.need(Path(name).name == name and name not in own, 'one-level unique observer member')
        data, stamp = h.held(HERE / name)
        h.need(h.pin(data) == expected, 'full observer member pin: ' + name)
        own[name] = (data, stamp)
    return manifest, own


def own_after(own):
    for name, pair in own.items():
        h.need(h.held(HERE / name) == pair, 'complete observer source changed: ' + name)


def mixed_snapshot(root, rows):
    files = {}
    total = 0
    for name, wanted in sorted(rows.items()):
        raw, version = h.held(root / name)
        expected = NEW if name == PATH else None
        if expected is not None:
            h.need(h.pin(raw) == expected, 'tested complete candidate HIA')
        else:
            h.need(h.object_sha('blob', raw) == wanted['git_blob'], 'unchanged full Git source: ' + name)
        h.need(stat.S_IMODE(version[2]) == int(wanted['mode'][-3:], 8), 'actual tracked mode: ' + name)
        files[name] = {**wanted, **h.pin(raw), 'physical_git_blob': h.object_sha('blob', raw),
                       'version': list(version)}
        total += len(raw)
    h.need(len(files) == 8591 and total == 562972600 - OLD['bytes'] + NEW['bytes'],
           'complete private-overlay source count and bytes')
    h.need(h.git(root, 'diff', '--name-only', '-z') == (PATH + '\0').encode(), 'exactly one private HIA delta')
    h.need(h.git(root, 'diff', '--cached', '--name-only', '-z') == b'', 'original Git index unchanged')
    status = h.git(root, 'status', '--porcelain=v1', '--untracked-files=all', '-z')
    h.need(status == (' M ' + PATH + '\0').encode(), 'no additional tracked or untracked source delta')
    return {'files': files, 'file_count': len(files), 'total_bytes': total}


def prepare(root, out, manifest):
    rows, identity = h.authority(root)
    before = h.snapshot(root, rows)
    h.save(out, 'source-before.json.gz', gzip.compress(h.encoded(before), mtime=0))
    h.save(out, 'source-rows.json', rows)
    h.save(out, 'source-identity.json', identity)
    raw, _ = h.held(root / PATH)
    h.need(h.pin(raw) == OLD, 'original complete HIA identity')
    h.save(out, 'original-slot-operations.hepta', raw)
    sys.path.insert(0, str(root))
    import slot_fields_author_v1 as author
    candidate, proof = author.build(root)
    h.need(h.pin(candidate) == NEW and proof['old_hia'] == OLD and proof['candidate_hia'] == NEW,
           'normal explicit author exactly reproduces tested candidate')
    h.save(out, 'slot_operations_fields.hepta', candidate)
    h.save(out, 'author-report.json', proof)
    after_rows, after_identity = h.authority(root)
    after = h.snapshot(root, after_rows)
    h.need(rows == after_rows and identity == after_identity and before == after,
           'whole original physical source and Git authority unchanged while authoring')
    h.save(out, 'source-after-author.json.gz', gzip.compress(h.encoded(after), mtime=0))
    return {'status': 'PREPARED_SOURCE_ONLY', 'identity': identity, 'candidate': NEW,
            'old_hia': OLD, 'bounds': proof['bounds'], 'clone_count': len(proof['clone_names']),
            'complete_original_source_unchanged': True, 'source_files': len(rows),
            'source_bytes': before['total_bytes']}


def activate(root, out, manifest):
    prepared = load(out / 'prepare-report.json')
    h.need(prepared['status'] == 'PREPARED_SOURCE_ONLY' and not (out / 'prepare-failure.json').exists(),
           'actual author preparation pass without a late/failure marker')
    control_raw, _ = h.held(out / 'vm-controls' / 'report.json')
    controls = json.loads(control_raw)
    h.need(controls['status'] == 'BOUNDED_FIELDS_VM_CONTROLS_PASS'
           and controls['pairs'] == 1914 and controls['clone_count'] == 23
           and controls['all_outcomes_buffers_resources_equal'] is True
           and controls['old_arbitrary_entry_steps_equal'] is True
           and controls['partial_alias_vm_support'] is False
           and controls['vm_limits'] == [4000000, 16777216, 128], 'actual complete independent-VM controls')
    observed_raw, _ = h.held(out / 'vm-controls' / 'observations.jsonl.gz')
    h.need(h.pin(observed_raw) == controls['observations']['gzip'], 'actual complete VM-control raw gzip')
    decoded = gzip.decompress(observed_raw)
    h.need(h.pin(decoded) == controls['observations']['decoded'] and len(decoded.splitlines()) == 1914,
           'actual all VM-control observations')
    for row_raw in decoded.splitlines():
        row = json.loads(row_raw)
        h.need(row['equal'] is True, 'an actual differential VM row failed')
    rows, identity = h.authority(root)
    before = h.snapshot(root, rows)
    h.need(before == json.loads(gzip.decompress(h.held(out / 'source-before.json.gz')[0]))
           and identity == load(out / 'source-identity.json'), 'original full source still exact before overlay')
    candidate, _ = h.held(out / 'slot_operations_fields.hepta')
    h.need(h.pin(candidate) == NEW, 'exact tested candidate bytes')
    target = root / PATH
    old, old_version = h.held(target)
    h.need(h.pin(old) == OLD, 'only original leaf can be overlaid')
    temporary = target.with_name(target.name + '.slot-fields-private-new')
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, 'wb', closefd=False) as stream:
            stream.write(candidate)
            stream.flush()
            os.fchmod(fd, 0o644)
            os.fsync(fd)
    finally:
        os.close(fd)
    h.need(h.held(temporary)[0] == candidate and h.held(target) == (old, old_version),
           'complete new leaf and old physical source before private replacement')
    os.replace(temporary, target)
    after = mixed_snapshot(root, rows)
    for name, row in before['files'].items():
        if name != PATH:
            h.need(all(after['files'][name][key] == value for key, value in row.items()),
                   'another physical source changed during private overlay: ' + name)
    h.save(out, 'overlay-source-before-matrix.json.gz', gzip.compress(h.encoded(after), mtime=0))
    return {'status': 'PRIVATE_COMPONENT_SOURCE_READY', 'source_files': after['file_count'],
            'source_bytes': after['total_bytes'], 'only_overlay': PATH,
            'original_tests_unchanged': True, 'actual_vm_controls': h.pin(control_raw),
            'original_normal_generator_test_executed': False,
            'current_cold_source_admitted': False, 'native_alias_qualified': False}


def finish(root, out, manifest):
    h.need(load(out / 'activate-report.json')['status'] == 'PRIVATE_COMPONENT_SOURCE_READY',
           'actual component activation completed')
    h.need(not (out / 'prepare-failure.json').exists() and not (out / 'activate-failure.json').exists(),
           'no prior late source-observer or activation failure')
    rows = load(out / 'source-rows.json')
    after = mixed_snapshot(root, rows)
    before = json.loads(gzip.decompress(h.held(out / 'overlay-source-before-matrix.json.gz')[0]))
    h.need(before == after, 'all 8591 private component source bytes/modes/identities unchanged')
    h.save(out, 'overlay-source-after-matrix.json.gz', gzip.compress(h.encoded(after), mtime=0))
    matrix = load(out / 'matrix-invocation-result.json')
    h.need(matrix['status'] == 'PASS' and matrix['tests_run'] == 1
           and matrix['failures'] == matrix['errors'] == matrix['skips'] == 0,
           'one unchanged original full-matrix test actually passed')
    directories = sorted((out / 'original-source-test').glob('complete-VM-*'))
    h.need(len(directories) == 1, 'one actual original matrix invocation')
    complete = directories[0] / 'complete'
    supervision = load(complete / 'complete-supervision.json')
    reader = load(complete / 'independent-readback' / 'report.json')
    plan = load(complete / 'plan.json')
    h.need(supervision['status'] == reader['status'] == 'PASS'
           and supervision['total_seconds'] == 1800 and supervision['cleanup_seconds'] == 5
           and supervision['wall_seconds_including_independent_readback'] < 1800
           and reader['total_cases_per_backend'] == 7822
           and plan['backends'] == ['vm'] and plan['original_repetitions'] == 2
           and plan['original_cases']['original248']['count'] == 248
           and plan['original_cases']['derived7574']['count'] == 7574,
           'original complete groups, repetitions, original deadlines and independent reader')
    entries = {}
    for file in sorted((out / 'original-source-test').rglob('*')):
        if file.is_dir():
            h.need(not file.is_symlink(), 'no observation directory alias')
            continue
        raw, version = h.held(file, 512 << 20)
        entries[str(file.relative_to(out))] = {**h.pin(raw), 'version': list(version)}
    h.save(out, 'original-complete-evidence-inventory.json', entries)
    return {'status': 'ORIGINAL_SLOT_248_7574_COMPONENT_PASS', 'candidate': NEW,
            'original_test': matrix['test_id'], 'original_source_gate_methods_executed': 1,
            'original_248': 248, 'derived_7574': 7574, 'original_repetitions': 2,
            'unchanged_original_supervisor': True, 'unchanged_original_independent_reader': True,
            'original_total_seconds': 1800, 'original_cleanup_seconds': 5,
            'observed_seconds': supervision['wall_seconds_including_independent_readback'],
            'all_physical_source_before_after_equal': True, 'raw_evidence_members': len(entries),
            'normal_author_default_qualified': False, 'arbitrary_entry_native_alias_qualified': False,
            'whole_slot_source_suite_qualified': False, 'whole_cold_qualified': False,
            'production_or_default_modified': False}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('action', choices=('prepare', 'activate', 'finish'))
    cli.add_argument('--source', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--manifest-sha256', required=True)
    args = cli.parse_args()
    root, out = args.source.absolute(), args.output.absolute()
    h.need(root != out and root not in out.parents, 'observer output outside private source')
    if args.action == 'prepare':
        out.mkdir(mode=0o700, parents=True, exist_ok=False)
    else:
        h.need(out.is_dir() and not out.is_symlink(), 'existing owned preparation output')
    started = time.monotonic()
    # Each source/readback observation is independently bounded; the original
    # 1800-second Slot execution is elsewhere and is never reset here.
    h.START = started
    h.DEADLINE = started + 180
    old_handler = signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('source custody 180 seconds')))
    signal.setitimer(signal.ITIMER_REAL, 180)
    result = {'status': 'HOLD', 'action': args.action, 'source_observation_seconds': 180}
    try:
        manifest, own = inputs(args.manifest_sha256)
        result.update(globals()[args.action](root, out, manifest))
        own_after(own)
        result['observer_runtime'] = sys.version
        result['observation_seconds'] = time.monotonic() - started
        h.check()
        h.save(out, args.action + '-report.json', result)
        print(json.dumps({'status': result['status'], 'report': h.pin((out / (args.action + '-report.json')).read_bytes())}), flush=True)
        h.check()
        return 0
    except BaseException as error:
        result.update(status='HOLD', error={'type': type(error).__name__, 'message': str(error),
                                          'traceback': traceback.format_exc()},
                      observation_seconds=time.monotonic() - started)
        # Bounded no-qualification failure output must survive an expired work
        # clock. It neither starts new work nor changes the execution budget.
        raw = h.encoded(result)
        if len(raw) > (2 << 20):
            raw = h.encoded({'status': 'HOLD', 'action': args.action, 'error': repr(error), 'report_overflow': True})
        path = out / (args.action + '-failure.json')
        with path.open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        print(json.dumps({'status': 'HOLD', 'action': args.action, 'failure': h.pin(raw)}), flush=True)
        return 1
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)


if __name__ == '__main__':
    raise SystemExit(main())
