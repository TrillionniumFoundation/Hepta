"""Compare selected HIA runtime manifests with both existing producers and observe their sealed I/O."""
from contextlib import ExitStack
import copy
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from tools import build_hia_cli_native as cli, build_hia_machine_encoding as encoder
from tools import build_hia_release_install as installer, build_hia_release_selection as selector
from tools import build_hia_source_build as bootstrap, hia_release_native_pack as pack
from tools.hia_source_build_bootstrap import BUILDER, KIT, NATIVE_COMPILER
from tools.hia_source_envelope import IMAGE, LIMIT, PROFILES, SOURCE
from tools.hia_runtime_manifest import PROGRAMS
from hepta import artifact_publication


def need(test, why):
    if not test:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return sha256(raw).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def main(work):
    cold = work / 'cold1.json'
    qualification = read(cold)
    need(qualification['status'] == 'COLD_SELFHOST_REPLAY_PASS'
         and qualification['qualification_wall_limit_seconds'] == 180
         and len(qualification['checks']) == 11 and all(qualification['checks'].values()), 'cold gates')
    compiler = Path(read(Path(qualification['nested_report']))['generations'][-1]['produced_image'])
    record = work / 'builder/build.json'
    deployment = read(record)
    legacy = read(work / 'legacy/build.json')
    v2 = read(work / 'envelope/build.json')
    need(deployment['schema'] == 'hepta.hia.source-build-bootstrap.v3'
         and v2['schema'] == 'hepta.hia.source-build-bootstrap.v2'
         and deployment['native_bootstrap']['commands'][:-2] == v2['native_bootstrap']['commands']
         and 'runtime_manifest' not in v2 and 'runtime_manifest' not in legacy
         and legacy['schema'] == 'hepta.hia.source-build-bootstrap.v1'
         and 'source_envelope' not in legacy and deployment['source_manifest'] == legacy['source_manifest']
         and deployment['cold_report_sha256'] == legacy['cold_report_sha256'] == digest(cold)
         and deployment['executable_sha256'] == legacy['executable_sha256'] == BUILDER
         and deployment['sourcekit_sha256'] == legacy['sourcekit_sha256'] == KIT
         and deployment['native_bootstrap']['commands'][:-3] == legacy['native_bootstrap']['commands']
         and deployment['source_envelope']['source_sha256'] == digest(Path(SOURCE))
         and deployment['source_envelope']['image_sha256'] == IMAGE, 'cold bootstrap provenance')
    output = work / 'audit'
    output.mkdir(mode=0o700)
    observed = []
    records = []
    actual_run = subprocess.run

    def hook(event, info):
        if event != 'subprocess.Popen':
            return
        path, argv, _, env = info
        need(path.startswith('/proc/self/fd/') and env == {'PATH': ''}, 'unexpected process')
        fd = int(path.rsplit('/', 1)[1])
        seals = fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034))
        need(seals & 15 == 15 and argv in ([path], [path, 'build'], [path, 'pack']), 'child or seals')
        observed.append((digest(Path(path)), 'standalone' if len(argv) == 1 else argv[1]))

    def inspect(*args, **opts):
        before = len(observed)
        result = actual_run(*args, **opts)
        need(len(observed) == before + 1 and not result.stderr and result.returncode == 0, 'child execution')
        if observed[-1][0] in (IMAGE, *PROGRAMS.values()):
            need(opts['timeout'] == 20 and 0 < len(opts['input']) <= LIMIT
                 and 0 < len(result.stdout) <= LIMIT, 'envelope bounds')
        records.append((sha(opts['input']), sha(result.stdout)))
        return result

    sys.addaudithook(hook)
    with ExitStack() as stack:
        for tool, methods in (
                (bootstrap, ('_host_bootstrap', 'compile_stage', 'invoke', '_source_bundle')),
                (cli, ('_cli_source_bundle', 'compile_stage')), (encoder, ('_bundle', 'build_candidate')),
                (installer, ('_release_source_bundle', 'compile_stage', 'invoke')),
                (selector, ('compile_stage', 'invoke')), (pack, ('_batch',))):
            for method in methods:
                stack.enter_context(patch.object(tool, method, side_effect=AssertionError('host fallback')))
        stack.enter_context(patch.object(subprocess, 'run', side_effect=inspect))
        actual_dumps = json.dumps
        schemas = ('hepta.hia.cli-control-native.v1', 'hepta.hia.cli-format-native.v1',
                   'hepta.hia.cli-native-bundle.v1', 'hepta.hia.machine-encoding-native.v2')

        def diagnostics(value, *args, **opts):
            if isinstance(value, dict) and value.get('schema') in schemas:
                raise AssertionError('host rendered a runtime manifest')
            return actual_dumps(value, *args, **opts)

        stack.enter_context(patch.object(json, 'dumps', side_effect=diagnostics))
        proof = output / 'bootstrap'
        bootstrap.build(proof, compiler, cold, native_compiler=work / 'compiler',
                        native_compiler_sha256=NATIVE_COMPILER, native_source_envelope=True,
                        native_runtime_manifest=True)
        witness = read(proof / 'build.json')
        commands = witness['native_bootstrap']['commands']
        need(commands == deployment['native_bootstrap']['commands']
             and witness['source_envelope'] == deployment['source_envelope']
             and witness['runtime_manifest'] == deployment['runtime_manifest']
             and digest(proof / 'hia-source-build') == BUILDER
             and digest(proof / 'sourcekit.bin') == KIT, 'native bootstrap replay')
        need(len(observed) == 22 and observed == [(c['artifact_sha256'], 'standalone') for c in commands]
             + [(BUILDER, 'build'), (BUILDER, 'pack')]
             and records[:-2] == [(c['input_sha256'], c['produced_sha256']) for c in commands]
             and records[-1] == (KIT, BUILDER) and records[-2][1] == KIT, 'bootstrap child identities')

        options = {'source_builder_manifest': record, 'source_builder_manifest_sha256': digest(record)}
        details = {}
        for kind, tool, name, profiles, total in (
                ('cli_native', cli, 'manifest.json', 'C', 14),
                ('machine_encoding', encoder, 'manifest.json', 'E', 7),
                ('release_install', installer, 'hia-release', 'IHP', 17),
                ('release_selection', selector, 'hia-select', 'SHP', 19)):
            extra = {'native_pack': True} if tool is installer else {}
            first = len(observed)
            run = output / kind
            target = work / kind
            ordinary = work / (kind + '-legacy')
            second = work / (kind + '-envelope')
            result = tool.build(run, compiler, cold, **options, **extra)
            actual = read(run / 'build.json')
            prior = read(ordinary / 'build.json')
            need(result == run / name and result.read_bytes() == (target / name).read_bytes()
                 == (second / name).read_bytes() == (ordinary / name).read_bytes(), 'primary product differs ' + kind)
            need(actual['source_manifest'] == prior['source_manifest'] == deployment['source_manifest']
                 and actual['source_builder_manifest_sha256'] == digest(record)
                 and actual['source_builder_image_sha256'] == BUILDER
                 and actual['python_compiler_children_started'] == 0, 'binding ' + kind)
            files = {path.relative_to(run) for path in run.rglob('*.image.bin')}
            if tool is cli:
                files.update((Path('control/manifest.json'), Path('format/manifest.json')))
            need(len(files) == {cli: 4, encoder: 1, installer: 3, selector: 4}[tool], 'roles ' + kind)
            for path in files:
                need((run / path).read_bytes() == (target / path).read_bytes()
                     == (second / path).read_bytes() == (ordinary / path).read_bytes(), 'role differs ' + str(path))
            expected, wires = [], []
            fields = []

            def add(env, wire):
                tag = env['profile']
                rows = env['commands']
                need(env['schema'] == 'hepta.hia.source-envelope-execution.v1'
                     and env['hosted_wire_fallback'] is False and env['image_sha256'] == IMAGE
                     and tuple(env['verified_members']) == PROFILES[tag][0]
                     and len(rows) == len(env['verified_members']) + 1
                     and rows[-1]['output_sha256'] == env['wire_sha256'] == wire, 'wire identity')
                for row in rows:
                    need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20
                         and row['returncode'] == 0, 'wire process bound')
                    index = first + len(expected)
                    need(records[index] == (row['input_sha256'], row['output_sha256']), 'wire I/O')
                    expected.append((IMAGE, 'standalone'))
                need(records[first + len(expected)][0] == wire, 'builder did not receive exact HIA wire')
                wires.append(tag)
                fields.append({'profile': tag, 'wire_sha256': wire, 'bytes': rows[-1]['output_bytes'],
                               'envelope_commands': len(rows)})

            if tool is not selector:
                base = Path('native-source-builder')
                entry = read(run / base / 'receipt.json')
                need('source_envelope' not in read(ordinary / base / 'receipt.json')
                     and actual['source_builder_receipt_sha256'] == digest(run / base / 'receipt.json')
                     and entry['input_sha256'] == digest(run / base / 'input.hiapack')
                     == digest(ordinary / base / 'input.hiapack')
                     and digest(run / base / 'stdout.hiapack') == digest(ordinary / base / 'stdout.hiapack'),
                     'original source-builder command I/O')
                add(entry['source_envelope'], entry['input_sha256'])
                expected.append((BUILDER, 'build'))
            if tool in (installer, selector):
                rec = read(run / 'native-pack/receipt.json')
                old = read(ordinary / 'native-pack/receipt.json')
                need(rec == actual['pack_receipt'] and 'source_envelopes' not in old
                     and rec['commands'] == old['commands'] and rec['host_pack_child_retained'] is False,
                     'release pack I/O')
                for row in rec['commands']:
                    if row['operation'] == 'build':
                        add(rec['source_envelopes'][row['label']], row['input_sha256'])
                    need(records[first + len(expected)] == (row['input_sha256'], row['output_sha256']),
                         'release pack command mismatch')
                    expected.append((row['executable_sha256'], row['operation']))
            labels = []
            if tool in (cli, encoder):
                directory = run / 'native-runtime-manifest'
                report = read(directory / 'receipt.json')
                need(actual['runtime_manifest_receipt'] == report
                     and report['status'] == 'VERIFIED_BEFORE_PUBLICATION'
                     and report['hosted_manifest_fallback'] is False
                     and report['source_builder_manifest_sha256'] == digest(record)
                     and 'runtime_manifest_receipt' not in prior
                     and 'runtime_manifest_receipt' not in read(second / 'build.json'), 'manifest evidence')
                roles = ('control', 'format') if tool is cli else ('encoder',)
                inputs = {'compiler': compiler.read_bytes()}
                outputs = {}
                for role in roles:
                    if tool is cli:
                        inputs[role + '-source'] = Path(cli.SOURCES[role]).read_bytes()
                        inputs[role + '-image'] = (run / role / ('cli-' + role + '.image.bin')).read_bytes()
                        outputs[role] = (run / role / 'manifest.json').read_bytes()
                    else:
                        inputs[role + '-source'] = Path(encoder.SOURCE).read_bytes()
                        inputs[role + '-image'] = (run / encoder.IMAGE).read_bytes()
                        outputs[role] = result.read_bytes()
                if tool is cli:
                    inputs['control-manifest'] = outputs['control']
                    inputs['format-manifest'] = outputs['format']
                    outputs['bundle'] = result.read_bytes()
                tags = {'control': b'C', 'format': b'F', 'bundle': b'B', 'encoder': b'E'}
                for command in report['commands']:
                    label = command['label']
                    folder = directory / label
                    raw = (folder / 'stdout.bin').read_bytes()
                    need(command['returncode'] == 0 and command['kernel_seals'] & 15 == 15
                         and command['wall_limit_seconds'] == 20 and (folder / 'stderr.bin').stat().st_size == 0
                         and sha(raw) == command['stdout']['sha256'], 'manifest command evidence')
                    program = 'digest' if label in inputs else 'manifest'
                    if program == 'digest':
                        data = inputs[label]
                        need(sha256(data).digest() == raw, 'hash observation')
                    else:
                        keys = (('control-manifest', 'format-manifest') if label == 'bundle' else
                                ('compiler', label + '-image', label + '-source'))
                        data = tags[label] + b''.join(sha256(inputs[k]).digest() for k in keys)
                        need(outputs[label] == raw, 'published bytes did not come from HIA')
                    need(command['image_sha256'] == PROGRAMS[program] and command['role'] == program
                         and sha(data) == command['input_sha256']
                         and records[first + len(expected)] == (sha(data), sha(raw)), 'runtime command I/O')
                    expected.append((PROGRAMS[program], 'standalone'))
                    labels.append(label)
                need(sorted(labels) == sorted([*inputs, *outputs]), 'missing or duplicate runtime roles')
            need(len(expected) == total and observed[first:] == expected and ''.join(wires) == profiles,
                 'child sequence ' + kind)
            details[kind] = {'product': name, 'sha256': digest(result), 'children': total,
                             'envelopes': fields, 'runtime_commands': labels,
                             'members': {str(p): digest(run / p) for p in sorted(files)}}

        child_count = len(observed)
        envelope_count = sum(1 for d, _ in observed if d == IMAGE)
        need(child_count == 79 and envelope_count == 24
             and sum(1 for d, _ in observed if d == PROGRAMS['digest']) == 10
             and sum(1 for d, _ in observed if d == PROGRAMS['manifest']) == 4, 'construction totals')
        failures = []
        mutations = (
            ('v1-downgrade', ('schema',), legacy['schema']),
            ('v2-downgrade', ('schema',), v2['schema']),
            ('missing-commands', ('runtime_manifest',), {}),
            ('substituted-digest', ('runtime_manifest', 'digest', 'image_hex'), '00'),
            ('substituted-manifest', ('runtime_manifest', 'manifest', 'image_hex'), '00'),
            ('changed-manifest-source', ('runtime_manifest', 'manifest', 'source_sha256'), '0' * 64),
            ('extra-role', ('runtime_manifest', 'other'), {}),
            ('wrong-compiler', ('native_bootstrap', 'commands', -2, 'artifact_sha256'), '0' * 64),
            ('short-bootstrap', ('native_bootstrap', 'commands'), commands[-2:]),
            ('unsealed', ('native_bootstrap', 'commands', -1, 'kernel_seals'), 7),
            ('false-status', ('native_bootstrap', 'commands', -2, 'returncode'), False),
            ('wrong-input-size', ('native_bootstrap', 'commands', -1, 'input_bytes'), 1),
            ('wrong-output-size', ('native_bootstrap', 'commands', -1, 'produced_bytes'), 1),
        )
        fixture = output / 'fixture'
        fixture.mkdir(mode=0o700)
        shutil.copyfile(record.parent / 'hia-source-build', fixture / 'hia-source-build')
        changed = fixture / 'build.json'
        for label, path, value in mutations:
            mutated = copy.deepcopy(deployment)
            section = mutated
            for key in path[:-1]:
                section = section[key]
            section[path[-1]] = value
            changed.write_text(json.dumps(mutated))
            before = len(observed)
            try:
                encoder.build(output / label, compiler, cold, source_builder_manifest=changed,
                              source_builder_manifest_sha256=digest(changed))
            except ValueError:
                pass
            else:
                raise ValueError('accepted ' + label)
            need(len(observed) == before and not (output / label).exists(), 'admission wrote files')
            failures.append(label)

        # Alter one actual return at a time. All earlier native calls still run.
        for tool, _, label, stage, count in (
                (cli, 'control', 'digest-byte', 'compiler', 5),
                (cli, 'control', 'changed-control', 'control', 8),
                (cli, 'format', 'changed-format', 'format', 11),
                (cli, 'bundle', 'changed-child-hash', 'format-manifest', 13),
                (cli, 'bundle', 'changed-bundle', 'bundle', 14),
                (cli, 'bundle', 'diagnostic-stderr', 'bundle', 14),
                (cli, 'bundle', 'partial-timeout', 'bundle', 14),
                (cli, 'bundle', 'manifest-drift', 'bundle', 14),
                (encoder, 'encoder', 'changed-image-hash', 'encoder-image', 5),
                (encoder, 'encoder', 'changed-source-hash', 'encoder-source', 6),
                (encoder, 'encoder', 'extra-whitespace', 'encoder', 7),
                (encoder, 'encoder', 'encoder-exit', 'encoder', 7)):
            dest = output / label
            changed.write_bytes(record.read_bytes())
            before = len(observed)

            def tamper(*args, **opts):
                p = inspect(*args, **opts)
                if Path(opts['cwd']).name == stage:
                    if label == 'manifest-drift':
                        changed.write_bytes(b'{}')
                    elif label == 'diagnostic-stderr':
                        p.stderr = b'injected error'
                    elif label == 'encoder-exit':
                        p.returncode = 5
                    elif label == 'partial-timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'injected timeout')
                    elif label == 'extra-whitespace':
                        p.stdout = p.stdout + b' '
                    elif observed[-1][0] == PROGRAMS['digest']:
                        p.stdout = bytes([p.stdout[0] ^ 1]) + p.stdout[1:]
                    else:
                        p.stdout = p.stdout.replace(b'hepta', b'Hepta', 1)
                return p

            with patch.object(subprocess, 'run', side_effect=tamper):
                try:
                    tool.build(dest, compiler, cold, source_builder_manifest=changed,
                               source_builder_manifest_sha256=digest(changed))
                except (ValueError, subprocess.TimeoutExpired):
                    pass
                else:
                    raise ValueError('accepted ' + label)
            evidence = dest / 'native-runtime-manifest'
            proof = read(evidence / 'receipt.json')
            need(len(observed) - before == count and proof['status'] == 'FAILED'
                 and proof['commands'][-1]['label'] == stage and proof['error_type']
                 and not (dest / 'build.json').exists() and not (dest / 'manifest.json').exists()
                 and not (dest / encoder.IMAGE).exists()
                 and not any(list((dest / k).glob('*')) for k in ('control', 'format')),
                 'command failure or premature publication ' + label)
            if label == 'partial-timeout':
                need((evidence / stage / 'stdout.bin').read_bytes() == b'partial'
                     and (evidence / stage / 'stderr.bin').read_bytes() == b'injected timeout'
                     and proof['commands'][-1]['timed_out'], 'timeout evidence')
            if label == 'diagnostic-stderr':
                need((evidence / stage / 'stderr.bin').read_bytes() == b'injected error', 'lost stderr')
            failures.append(label)

        publish = artifact_publication.publish_verified
        for tool, prefix in ((cli, 'cli'), (encoder, 'encoder')):
            for drift in ('evidence', 'competing-writer', 'pin'):
                name = prefix + '-' + drift
                dest = output / name
                changed.write_bytes(record.read_bytes())
                order = []

                def interfere(stage, target, raw):
                    result = publish(stage, target, raw)
                    order.append(str(target.relative_to(dest)))
                    if target == dest / 'manifest.json':
                        if drift == 'evidence':
                            (dest / 'native-runtime-manifest/compiler/stdout.bin').write_bytes(b'different')
                        elif drift == 'competing-writer':
                            target.unlink()
                            target.write_bytes(b'competitor')
                        else:
                            changed.write_bytes(b'{}')
                    return result

                with patch.object(artifact_publication, 'publish_verified', side_effect=interfere):
                    try:
                        tool.build(dest, compiler, cold, source_builder_manifest=changed,
                                   source_builder_manifest_sha256=digest(changed))
                    except ValueError:
                        pass
                    else:
                        raise ValueError('published after ' + name)
                need(len(order) == (6 if tool is cli else 3) and order[-1] == 'manifest.json'
                     and not any((dest / key).exists() for key in order[:-1])
                     and ((dest / 'manifest.json').read_bytes() == b'competitor' if drift == 'competing-writer'
                          else not (dest / 'manifest.json').exists()), 'withdrawal ' + name)
                failures.append(name)
    print(json.dumps({'schema': 'hepta.hia.runtime-manifest-comparison.v1', 'status': 'PASS',
                      'source_contract': digest(Path('docs/HIA_SELFHOST_CORE_SUPPORT.json')),
                      'cold_report_sha256': digest(cold), 'cold_checks': len(qualification['checks']),
                      'cold_elapsed_ns': qualification['wall_elapsed_ns'],
                      'cold_limit_seconds': qualification['qualification_wall_limit_seconds'],
                      'compiler_executable_sha256': NATIVE_COMPILER, 'cold_compiler_sha256': digest(compiler),
                      'builder_sha256': BUILDER, 'sourcekit_sha256': KIT, 'builder_record_sha256': digest(record),
                      'envelope_sha256': IMAGE, 'envelope_source_sha256': digest(Path(SOURCE)),
                      'bootstrap_children': 22, 'selected_construction_children': child_count - 22,
                      'manifest_commands': 4, 'digest_commands': 10, 'runtime_program_sha256': PROGRAMS,
                      'source_envelope_children': envelope_count, 'hosted_compile_or_pack_children': 0,
                      'host_admission_verification_transport_publication': True,
                      'activated': False, 'default_changed': False,
                      'products': details, 'rejections': failures}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
