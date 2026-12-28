"""Independent no-fallback execution audit and refusal controls for the ledger builder."""
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from hepta import artifact_publication
from hepta.hia_installed_release_ledger_protocol import SOURCE_NAME
from tools import build_hia_installed_release_ledger as ledger, qualify_hia_selfhost
from tools.hia_installed_release_build import COMMAND, LEDGER, IMAGE, PROGRAM
from tools.hia_runtime_manifest import PROGRAMS
from tools.hia_source_build_bootstrap import BUILDER
from tools.hia_source_envelope import IMAGE as ENVELOPE


def need(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def test_ids(path, count):
    text = path.read_text()
    names = re.findall(r'^test_\w+ \(([^)]+)\) \.\.\. ok$', text, re.MULTILINE)
    need(len(set(names)) == len(names) == count and text.strip().endswith('OK'), 'test accounting')
    return sorted(names)


def policy_exits(observations):
    """Only the two competing processes in the one-winner case are exchangeable."""
    race = '__main__.NativeLedgerControls.test_independent_processes_have_one_sequence_winner'
    ends = [i for i, x in enumerate(observations) if x.get('test') == race]
    need(len(ends) == 1 and ends[0] >= 2, 'one concurrent test marker')
    end = ends[0]
    pair = observations[end-2:end]
    need(all(set(x) == {'child_pid', 'actual_exit', 'original_child_reaped'}
             and type(x['child_pid']) is int and x['child_pid'] > 0 and type(x['actual_exit']) is int
             and x['original_child_reaped'] is True for x in pair)
         and pair[0]['child_pid'] != pair[1]['child_pid']
         and sorted(x['actual_exit'] for x in pair) == [0, 73], 'two reaped original competitors')
    exits = []
    for i, x in enumerate(observations):
        if i == end-2:
            exits.append((race, (0, 73), True))
        if end-2 <= i < end or 'actual_exit' not in x:
            continue
        need(type(x.get('expected_exit')) is int and type(x['actual_exit']) is int
             and x['actual_exit'] == x['expected_exit'] and x.get('original_child_reaped') is True,
             'ordered original child exit')
        exits.append((x['expected_exit'], x['actual_exit'], True))
    need(len(exits) == 13, 'original twelve ordered exits plus one race')
    return exits


def controls(work):
    evidence = {}
    reference = None
    subject = Path('tests/fixtures/hia_installed_release/prepared_worker_release_subject.json')
    for route in ('ordinary', 'selected'):
        tails = []
        for label, count in (('policy', 18), ('helper', 9)):
            key = route + '-' + label
            path = work / key
            report = read(path / 'RESULT.json')
            ids = test_ids(path / 'tests.stdout', count)
            need(report['tests_expected'] == count and report['complete']
                 and not any(report[k] for k in ('errors', 'failures', 'unexpected_successes', 'expected_failures'))
                 and report['image_sha256'] == LEDGER and report['source_sha256'] == digest(Path(SOURCE_NAME)),
                 'incomplete native qualification')
            if label == 'policy':
                need(report['status'] == 'PASS' and report['tests_run'] == count and not report['skipped']
                     and report['complete_input_bytes_unchanged'] and report['actual_native_policy']
                     and report['python_policy_fallback'] is False and report['synthetic_subject_only']
                     and report['real_worker_lifecycle_qualification'] is False, 'ledger gate')
                exits = policy_exits(report['observations'])
            else:
                need(report['passed'] and report['tests'] == count and not report['skips']
                     and report['source_before'] == report['source_after']
                     and report['subject_sha256'] == digest(subject)
                     and report['actual_prepared_subject_bytes'] and report['synthetic_local_operator_authority_and_journal']
                     and not any(report[k] for k in ('worker_business_executed', 'production_activated',
                                                     'retirement_or_deletion_executed', 'full_worker_lifecycle_qualified')),
                     'helper gate')
                exits = [(x['test'], x['returncode'], x['timeout_seconds']) for x in report['observations']]
            tails.append((ids, exits))
            evidence[key] = {'tests': count, 'observations': len(report['observations']),
                             'result_sha256': digest(path / 'RESULT.json')}
        if reference is None:
            reference = tails
        else:
            need(tails == reference, 'differing test identities or child exits')
    ids = test_ids(work / 'ledger-tests.err', 14) + test_ids(work / 'helpers.err', 12)
    ids += reference[0][0] + reference[1][0]
    need(len(set(ids)) == 53, 'duplicate tests')
    return {'groups': evidence, 'unique_tests': len(ids), 'prepared_subject_sha256': digest(subject),
            'sorted_test_ids_sha256': sha256(('\n'.join(sorted(ids)) + '\n').encode()).hexdigest(),
            'helper_exit_sequence_sha256': sha256(json.dumps(reference[1][1]).encode()).hexdigest()}


def main(work):
    cold = work / 'cold1.json'
    gate = read(cold)
    need(gate['status'] == 'COLD_SELFHOST_REPLAY_PASS' and len(gate['checks']) == 11
         and all(gate['checks'].values()) and gate['qualification_wall_limit_seconds'] == 180, 'cold')
    compiler = Path(read(Path(gate['nested_report']))['generations'][-1]['produced_image'])
    record = work / 'builder/build.json'
    pin = digest(record)
    need(read(record)['schema'] == 'hepta.hia.source-build-bootstrap.v3'
         and read(record)['cold_report_sha256'] == digest(cold), 'source builder')
    selected = work / 'selected'
    ordinary = work / 'ordinary'
    reference = read(ordinary / 'build.json')
    proof = read(selected / 'build.json')
    for field, value in reference.items():
        if field != 'native_compile_receipt':
            need(proof[field] == value, 'original ledger binding differs ' + field)
    for name in (IMAGE, 'manifest.json'):
        need((ordinary / name).read_bytes() == (selected / name).read_bytes(), 'product ' + name)
    need(digest(selected / IMAGE) == LEDGER and proof['python_compiler_children_started'] == 0
         and proof['runtime_manifest_generated_by_hia'] and proof['source_builder_manifest_sha256'] == pin
         and not any(proof[k] for k in ('installed_worker_selection', 'default_route_enabled',
                                        'historical_qualification_transferred', 'candidate_semantic_qualification',
                                        'unknown_owner_recovery_qualified', 'whole_stack_rewritten_in_hia')), 'scope')
    qualification = controls(work)
    root = work / 'audit'
    root.mkdir(mode=0o700)
    actual_run, actual_json = subprocess.run, json.dumps
    events, transfers = [], []

    def hook(event, args):
        if event != 'subprocess.Popen':
            return
        path, argv, _, environment = args
        need(path.startswith('/proc/self/fd/') and environment == {'PATH': ''}
             and argv in ([path], [path, 'build']), 'unexpected hosted child')
        fd = int(path.rsplit('/', 1)[1])
        need(fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) & 15 == 15, 'unsealed program')
        events.append((digest(Path(path)), len(argv) == 2))

    def observe(*args, **kwargs):
        i = len(events)
        result = actual_run(*args, **kwargs)
        need(len(events) == i + 1 and kwargs['timeout'] == 20 and not result.returncode
             and not result.stderr, 'unobserved command')
        transfers.append((kwargs['input'], result.stdout))
        return result

    def diagnostic(value, *args, **kwargs):
        if type(value) is dict and value.get('schema') == 'hepta.hia.installed-release-ledger-native.v1':
            raise AssertionError('host rendered a runtime manifest')
        return actual_json(value, *args, **kwargs)

    sys.addaudithook(hook)
    options = {'source_builder_manifest': record, 'source_builder_manifest_sha256': pin}
    failures = []
    with ExitStack() as context:
        for key in ('compile_stage', 'invoke'):
            context.enter_context(patch.object(qualify_hia_selfhost, key, side_effect=AssertionError('host fallback')))
        context.enter_context(patch.object(subprocess, 'run', side_effect=observe))
        context.enter_context(patch.object(json, 'dumps', side_effect=diagnostic))
        positive = root / 'replay'
        path = ledger.build(positive, compiler, cold, **options)
        need(events == [(ENVELOPE, False)] * 2 + [(BUILDER, True), (COMMAND, False), (BUILDER, True)]
             + [(PROGRAMS['digest'], False)] * 3 + [(COMMAND, False)], 'sealed command sequence')
        image = (positive / IMAGE).read_bytes()
        source = Path(SOURCE_NAME).read_bytes()
        evidence = read(positive / 'native-source-builder/receipt.json')
        need(evidence == proof['native_compile_receipt'] == read(positive / 'build.json')['native_compile_receipt']
             and transfers[0][0] == b'L' + Path(PROGRAM).read_bytes()
             and transfers[1][0] == b'P' + transfers[0][1] and transfers[1][1] == transfers[2][0]
             and transfers[3][0] == b'W' + source and transfers[3][1] == transfers[4][0]
             and transfers[4][1].endswith(image) and image == (ordinary / IMAGE).read_bytes()
             and [x[0] for x in transfers[5:8]] == [compiler.read_bytes(), image, source]
             and all(sha256(a).digest() == b for a, b in transfers[5:8])
             and transfers[8][0] == b'M' + b''.join(x[1] for x in transfers[5:8]) + image
             and transfers[8][1] == path.read_bytes() == (ordinary / 'manifest.json').read_bytes(),
             'native handoff differs')

        def reject(label, count, *, report=cold, rival=False, **changes):
            dest = root / label
            start = len(events)
            try:
                ledger.build(dest, compiler, report, **{**options, **changes})
            except (ValueError, subprocess.TimeoutExpired):
                pass
            else:
                raise ValueError('accepted ' + label)
            need(len(events) == start + count and (count or not dest.exists())
                 and not (dest / IMAGE).exists() and not (dest / 'build.json').exists()
                 and ((dest / 'manifest.json').read_bytes() == b'competitor' if rival else
                      not (dest / 'manifest.json').exists()), 'incorrect refusal ' + label)
            failures.append(label)

        reject('wrong-pin', 0, source_builder_manifest_sha256='0' * 64)
        bad = root / 'invalid-cold'
        bad.write_text('{}')
        reject('cold-refusal', 0, report=bad)
        for name in ('v1', 'v2'):
            candidate = work / name / 'build.json'
            reject(name, 0, source_builder_manifest=candidate, source_builder_manifest_sha256=digest(candidate))
        mirror = root / 'copy'
        mirror.mkdir()
        shutil.copyfile(record.parent / 'hia-source-build', mirror / 'hia-source-build')
        changed = mirror / 'build.json'
        for label, index, offset in (
                ('command-drift', 3, -1), ('changed-source-mode', 4, 32), ('changed-source', 4, -1),
                ('changed-echo', 5, 48), ('changed-image', 5, -1), ('compiler-digest', 6, 0),
                ('image-digest', 7, 0), ('source-digest', 8, 0), ('manifest-byte', 9, -1),
                ('wrong-extent', 9, None), ('stderr', 9, None), ('timeout', 5, None), ('pin-drift', 9, None)):
            changed.write_bytes(record.read_bytes())
            start = len(events)

            def tamper(*args, **kwargs):
                result = observe(*args, **kwargs)
                if len(events) - start == index:
                    if label == 'pin-drift':
                        changed.write_text('{}')
                    elif label == 'timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'timeout')
                    elif label == 'stderr':
                        result.stderr = b'unexpected'
                    elif label == 'wrong-extent':
                        result.stdout = result.stdout.replace(b'"image_bytes": ', b'"image_bytes": 0')
                    else:
                        raw = bytearray(result.stdout)
                        raw[offset] ^= 1
                        result.stdout = bytes(raw)
                return result

            with patch.object(subprocess, 'run', side_effect=tamper):
                reject(label, index, source_builder_manifest=changed)
            directory = root / label / 'native-source-builder'
            need(read(directory / 'receipt.json')['status'] == 'FAILED', 'partial success')
            if label == 'timeout':
                need((directory / 'ledger/stdout.bin').read_bytes() == b'partial'
                     and (directory / 'ledger/stderr.bin').read_bytes() == b'timeout', 'lost timeout')
            if label == 'stderr':
                need((directory / 'manifest/stderr.bin').read_bytes() == b'unexpected', 'lost diagnostics')

        publish = artifact_publication.publish_verified
        for label in ('competing-replacement', 'changed-capture', 'publication-pin'):
            changed.write_bytes(record.read_bytes())
            order = []

            def interfere(stage, destination, raw):
                result = publish(stage, destination, raw)
                order.append(destination.name)
                if destination.name == 'manifest.json':
                    if label == 'competing-replacement':
                        destination.unlink()
                        destination.write_bytes(b'competitor')
                    elif label == 'changed-capture':
                        (destination.parent / 'native-source-builder/ledger/stdout.bin').write_bytes(b'x')
                    else:
                        changed.write_bytes(b'{}')
                return result

            with patch.object(artifact_publication, 'publish_verified', side_effect=interfere):
                reject(label, 9, rival=label == 'competing-replacement', source_builder_manifest=changed)
            need(order == [IMAGE, 'build.json', 'manifest.json'], 'publication order')
    print(json.dumps({'schema': 'hepta.hia.installed-ledger-native-comparison.v1', 'status': 'PASS',
                      'cold_report_sha256': digest(cold), 'cold_checks': 11, 'cold_elapsed_ns': gate['wall_elapsed_ns'],
                      'source_builder_manifest_sha256': pin, 'command_sha256': COMMAND,
                      'source_sha256': digest(Path(SOURCE_NAME)), 'image_sha256': LEDGER, 'image_bytes': len(image),
                      'manifest_sha256': digest(path), 'manifest_bytes': path.stat().st_size,
                      'verified_native_children': 9, 'hosted_compile_or_manifest_fallback': False,
                      'host_checks_and_publication': True, 'full_worker_lifecycle_qualified': False,
                      'rejections': failures, 'qualification': qualification}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
