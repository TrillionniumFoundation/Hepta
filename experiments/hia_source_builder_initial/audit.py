"""Check the HIA bootstrap, the standalone trace, and the unchanged release gates."""
from collections import Counter
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
from unittest.mock import patch

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from tools import build_hia_source_build as source_build
from tools import hia_source_build_bootstrap as bootstrap
from tools.qualify_hia_selfhost import mutate_compiler


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def compiler_from_kit(path, sources):
    raw = path.read_bytes()
    need(struct.unpack_from('<8s2Q', raw) == (b'HIAREL01', 6, 0), 'source kit header')
    pos = 24
    images = {}
    for name, source in zip(source_build.ROLE_NAMES, sources, strict=True):
        for label, expected in ((name, source), (name + '.bin', None)):
            n, mode, size = struct.unpack_from('<3Q', raw, pos)
            pos += 24
            need(mode == 0o400 and n == len(label) and raw[pos:pos+n] == label.encode()
                 and 0 < size <= 1 << 20 and pos+n+size <= len(raw), 'member identity')
            pos += n
            value = raw[pos:pos+size]
            pos += size
            if expected is not None:
                need(value == expected, 'echoed assembly differs')
            else:
                images[label] = sha256(value).hexdigest()
    need(pos == len(raw), 'trailing kit bytes')
    return images['selfhost.hepta.bin']


def main(work):
    cold = work / 'cold1.json'
    original = read(cold)
    compiler = Path(read(Path(original['nested_report']))['generations'][-1]['produced_image'])
    need(all(original['checks'].values()) and len(original['checks']) == 11, 'cold conditions')
    seed = work / 'compiler'
    selected = work / 'builder'
    record = read(selected / 'build.json')
    identity = digest(selected / 'build.json')
    area = work / 'standalone1'
    trace = (work / 'standalone1.trace').read_text()
    tally = Counter(re.findall(r'execve\("([^"]+)"', trace))
    allowed = {'/bin/bash', '/usr/bin/mkdir', '/usr/bin/chmod', '/usr/bin/cp', '/usr/bin/cat',
               '/usr/bin/sha256sum', '/usr/bin/timeout', '/usr/bin/cmp', './frame', './compiler0',
               './compiler1', './packer', './b0', './b1', './b2', './b3', './m1', './m2', './m3'}
    need(set(tally) == allowed and not any(x in trace for x in ('execveat(', 'connect('))
         and trace.count('execve(') == sum(tally.values()), 'unexpected standalone transport')
    need(digest(area / 'compiler0') == digest(area / 'compiler1') == digest(seed) == bootstrap.NATIVE_COMPILER,
         'compiler identity')
    need(digest(area / 'selfhost') == digest(compiler) == record['compiler_sha256'], 'cold flat compiler')
    need(record['cold_report_sha256'] == digest(cold), 'selected cold receipt')
    for name in ('policy.image.bin', 'packer.image.bin', 'hia-source-build', 'sourcekit.bin'):
        need((selected / name).read_bytes() == (work / 'classic' / name).read_bytes(), 'classic artifact ' + name)
    need(digest(selected / 'hia-source-build') == digest(area / 'b0') == bootstrap.BUILDER, 'builder')
    need(digest(selected / 'sourcekit.bin') == bootstrap.KIT, 'source kit')
    source = [(ROOT / name).read_bytes() for name in source_build.SOURCES[:3]]
    mutated = list(source)
    mutated[1] = mutate_compiler(source[1])
    need(mutated[1] == (area / 'changed.hepta').read_bytes() != source[1], 'source mutation')
    generations = {}
    for prefix, expected, key in (('b', source, 'generation_sha256'), ('m', mutated, 'modified_generation_sha256')):
        outputs = []
        for n in range(1, 4):
            app = area / (prefix + str(n))
            kit = app.with_suffix('.kit')
            outputs.append({'executable': digest(app), 'source_kit': digest(kit),
                            'compiler': compiler_from_kit(kit, expected)})
        need([x['compiler'] for x in outputs] == original[key], 'cold generation equality')
        if prefix == 'b':
            need(all(x['executable'] == bootstrap.BUILDER and x['source_kit'] == bootstrap.KIT
                     for x in outputs), 'fixed point')
        else:
            need(outputs[0]['executable'] != outputs[1]['executable'] != bootstrap.BUILDER
                 and outputs[1] == outputs[2], 'changed compiler fixed point')
        generations[prefix] = outputs
    consumed = {}
    for name in ('machine_encoding', 'cli_native', 'release_install'):
        built = read(work / name / 'build.json')
        batch = work / name / 'native-source-builder' / 'receipt.json'
        need(built['source_builder_manifest_sha256'] == identity
             and built['source_builder_image_sha256'] == bootstrap.BUILDER
             and built['source_builder_receipt_sha256'] == digest(batch)
             and built['python_compiler_children_started'] == 0
             and read(batch)['returncode'] == 0 and read(batch)['selected_inputs_unchanged'] is True,
             'selected builder consumer ' + name)
        consumable = 'hia-release' if name == 'release_install' else 'manifest.json'
        consumed[name] = {'receipt_sha256': digest(batch), 'product_sha256': digest(work / name / consumable)}
    checked = read(work / 'checked' / 'report.json')
    need(checked['status'] == 'PASS' and checked['source_builder_manifest_sha256'] == identity
         and checked['source_stable'] and checked['manifest_image_stable']
         and not checked['retained_encoding_entries'] and len(checked['groups']) == 3
         and all(g['strict_pass'] for g in checked['groups']), 'checked release')
    calls = []
    def audit(event, values):
        if event != 'subprocess.Popen':
            return
        path, argv, _, env = values
        need(path.startswith('/proc/self/fd/') and env == {'PATH': ''}, 'unexpected child')
        fd = int(path.split('/')[-1])
        seals = fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034))
        need(seals & 15 == 15, 'incomplete seals')
        calls.append((digest(Path(path)), argv[1:]))
    sys.addaudithook(audit)
    negatives = []
    with patch.object(source_build, '_host_bootstrap', side_effect=AssertionError('host fallback')), \
            patch.object(source_build, '_source_bundle', side_effect=AssertionError('host framing')), \
            patch.object(source_build, 'compile_stage', side_effect=AssertionError('host compile')), \
            patch.object(source_build, 'invoke', side_effect=AssertionError('host pack')):
        fresh = work / 'audit'
        fresh.mkdir()
        result = source_build.build(fresh / 'product', compiler, cold, native_compiler=seed,
                                    native_compiler_sha256=bootstrap.NATIVE_COMPILER)
        need(digest(result) == bootstrap.BUILDER, 'audited result')
        commands = record['native_bootstrap']['commands']
        need(len(commands) == 17 and calls == [(r['artifact_sha256'], []) for r in commands]
             + [(bootstrap.BUILDER, ['build']), (bootstrap.BUILDER, ['pack'])], 'observed process sequence')
        need(read(result.parent / 'build.json')['native_bootstrap'] == record['native_bootstrap'],
             'native command receipts')
        def reject(case, *, executable=seed, pin=bootstrap.NATIVE_COMPILER, cold_input=cold, flat=compiler,
                   children=0):
            dest = fresh / case
            before = len(calls)
            try:
                source_build.build(dest, flat, cold_input, native_compiler=executable, native_compiler_sha256=pin)
            except ValueError:
                pass
            else:
                raise ValueError('unexpected acceptance ' + case)
            need(len(calls) == before + children and not any((dest / f).exists()
                 for f in ('build.json', 'hia-source-build', 'sourcekit.bin')), 'rejected build leaked ' + case)
            if children == 0:
                need(not dest.exists(), 'directory before admission')
            negatives.append(case)
        reject('missing-path', executable=None)
        reject('missing-pin', pin=None)
        reject('unreviewed-pin', pin='0' * 64)
        reject('changed-seed', executable=compiler)
        reject('confused-compiler', flat=seed)
        for index, flag in enumerate(original['checks']):
            failed = fresh / ('false-' + str(index) + '.json')
            failed.write_text(json.dumps({**original, 'checks': {**original['checks'], flag: False}}))
            reject('false-' + flag, cold_input=failed)
        replacement = fresh / 'seed'
        shutil.copyfile(seed, replacement)
        replacement.chmod(0o500)
        run = source_build._run_captured
        def change_after_pack(executable, operation, wire, directory):
            p = run(executable, operation, wire, directory)
            if operation == 'pack':
                replacement.chmod(0o600)
                replacement.write_bytes(b'changed after final native repack')
            return p
        with patch.object(source_build, '_run_captured', change_after_pack):
            reject('before-publication', executable=replacement, children=19)
    return {'schema': 'hia.source-builder.native-compiler-bootstrap-observations.v1',
            'status': 'PASS', 'cold_sha256': digest(cold), 'cold_checks_passed': len(original['checks']),
            'cold_elapsed_ns': original['wall_elapsed_ns'], 'executable_compiler_sha256': digest(seed),
            'compiler_source_sha256': sha256(source[1]).hexdigest(),
            'changed_source_sha256': sha256(mutated[1]).hexdigest(),
            'builder_manifest_sha256': identity, 'initial_artifact_sha256': digest(area / 'b0'),
            'generation_identities': generations, 'audited_sealed_executions_per_product': 19,
            'native_bootstrap_calls': len(commands), 'native_self_build_and_pack': 2,
            'hosted_compile_or_pack_children': 0, 'earlier_source_builder_required': False,
            'host_custody_transport_and_comparison': True, 'standalone_execve': dict(tally),
            'standalone_connections': 0, 'refusals': negatives,
            'consumers': consumed, 'checked_report_sha256': digest(work / 'checked' / 'report.json'),
            'checked_calls': sum(checked['native_entries'].values()),
            'checked_tests': {r['label']:r['tests_run'] for r in checked['groups']},
            'whole_toolchain_self_hosted': False, 'activation_changed': False}


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1]).absolute()), sort_keys=True, indent=2))
