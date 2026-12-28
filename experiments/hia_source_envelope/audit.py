"""Exercise the four real cold-selected builders with hosted source-batch writers denied."""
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
    need(deployment['schema'] == 'hepta.hia.source-build-bootstrap.v2'
         and legacy['schema'] == 'hepta.hia.source-build-bootstrap.v1'
         and 'source_envelope' not in legacy and deployment['source_manifest'] == legacy['source_manifest']
         and deployment['cold_report_sha256'] == legacy['cold_report_sha256'] == digest(cold)
         and deployment['executable_sha256'] == legacy['executable_sha256'] == BUILDER
         and deployment['sourcekit_sha256'] == legacy['sourcekit_sha256'] == KIT
         and deployment['native_bootstrap']['commands'][:-1] == legacy['native_bootstrap']['commands']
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
        if observed[-1][0] == IMAGE:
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
        proof = output / 'bootstrap'
        bootstrap.build(proof, compiler, cold, native_compiler=work / 'compiler',
                        native_compiler_sha256=NATIVE_COMPILER, native_source_envelope=True)
        witness = read(proof / 'build.json')
        commands = witness['native_bootstrap']['commands']
        need(commands == deployment['native_bootstrap']['commands']
             and witness['source_envelope'] == deployment['source_envelope']
             and digest(proof / 'hia-source-build') == BUILDER
             and digest(proof / 'sourcekit.bin') == KIT, 'native bootstrap replay')
        need(len(observed) == 20 and observed == [(c['artifact_sha256'], 'standalone') for c in commands]
             + [(BUILDER, 'build'), (BUILDER, 'pack')]
             and records[:-2] == [(c['input_sha256'], c['produced_sha256']) for c in commands]
             and records[-1] == (KIT, BUILDER) and records[-2][1] == KIT, 'bootstrap child identities')

        options = {'source_builder_manifest': record, 'source_builder_manifest_sha256': digest(record)}
        details = {}
        for kind, tool, name, profiles, total in (
                ('cli_native', cli, 'manifest.json', 'C', 4),
                ('machine_encoding', encoder, 'manifest.json', 'E', 3),
                ('release_install', installer, 'hia-release', 'IHP', 17),
                ('release_selection', selector, 'hia-select', 'SHP', 19)):
            extra = {'native_pack': True} if tool is installer else {}
            first = len(observed)
            run = output / kind
            target = work / kind
            ordinary = work / (kind + '-legacy')
            result = tool.build(run, compiler, cold, **options, **extra)
            actual = read(run / 'build.json')
            prior = read(ordinary / 'build.json')
            need(result == run / name and result.read_bytes() == (target / name).read_bytes()
                 == (ordinary / name).read_bytes(), 'primary product differs ' + kind)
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
                     == (ordinary / path).read_bytes(), 'role differs ' + str(path))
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
            need(len(expected) == total and observed[first:] == expected and ''.join(wires) == profiles,
                 'child sequence ' + kind)
            details[kind] = {'product': name, 'sha256': digest(result), 'children': total,
                             'envelopes': fields, 'members': {str(p): digest(run / p) for p in sorted(files)}}

        child_count = len(observed)
        envelope_count = sum(1 for d, _ in observed if d == IMAGE)
        need(child_count == 63 and envelope_count == 24, 'construction totals')
        failures = []

        def reject(label, *, calls=0, **changes):
            dest = output / label
            before = len(observed)
            try:
                encoder.build(dest, compiler, cold, **{**options, **changes})
            except ValueError:
                pass
            else:
                raise ValueError('unexpected acceptance ' + label)
            need(len(observed) == before + calls and not (dest / 'build.json').exists()
                 and not (dest / 'manifest.json').exists() and not (dest / encoder.IMAGE).exists(),
                 'publication or unexpected fallback ' + label)
            failures.append(label)

        reject('wrong-pin', source_builder_manifest_sha256='0' * 64)
        fixture = output / 'fixture'
        fixture.mkdir(mode=0o700)
        shutil.copyfile(record.parent / 'hia-source-build', fixture / 'hia-source-build')
        modified = fixture / 'build.json'
        for label, path, value in (
                ('wrong-schema', ('schema',), 'hepta.hia.source-build-bootstrap.v3'),
                ('v1-with-helper', ('schema',), legacy['schema']),
                ('v1-with-helper-receipt', ('schema',), legacy['schema']),
                ('missing-helper', ('source_envelope',), None),
                ('wrong-source', ('source_envelope', 'source_sha256'), '0' * 64),
                ('wrong-helper', ('source_envelope', 'image_hex'), '00'),
                ('noncanonical-hex', ('source_envelope', 'image_hex'),
                 deployment['source_envelope']['image_hex'].upper()),
                ('missing-prior-calls', ('native_bootstrap', 'commands'), commands[-1:]),
                ('substituted-compiler', ('native_bootstrap', 'compiler_executable_sha256'), '0' * 64),
                ('wrong-successor', ('native_bootstrap', 'commands', 2, 'produced_sha256'), '0' * 64),
                ('wrong-call-source', ('native_bootstrap', 'commands', -1, 'input_sha256'), '0' * 64),
                ('failed-once', ('native_bootstrap', 'commands', 1, 'returncode'), 1),
                ('false-not-zero', ('native_bootstrap', 'commands', -1, 'returncode'), False),
                ('negative-seals', ('native_bootstrap', 'commands', -1, 'kernel_seals'), -1),
                ('missing-seals', ('native_bootstrap', 'commands', -1, 'kernel_seals'), 7),
                ('wrong-timeout', ('native_bootstrap', 'commands', -1, 'wall_limit_seconds'), 21)):
            mutated = copy.deepcopy(deployment)
            cursor = mutated
            for key in path[:-1]:
                cursor = cursor[key]
            cursor[path[-1]] = value
            if label in ('v1-with-helper-receipt', 'missing-helper'):
                del mutated['source_envelope']
            modified.write_text(json.dumps(mutated))
            reject(label, source_builder_manifest=modified, source_builder_manifest_sha256=digest(modified))

        for label, pos, index in (('changed-length', 1, 0), ('changed-source', 1, -1),
                                  ('changed-count', 2, 8), ('changed-mode', 2, 32),
                                  ('changed-name', 2, 48), ('changed-payload', 2, -1),
                                  ('changed-pin-at-return', 2, None)):
            modified.write_bytes(record.read_bytes())
            first = len(observed)

            def tamper(*args, **opts):
                process = inspect(*args, **opts)
                if len(observed) - first == pos:
                    if index is None:
                        modified.write_bytes(b'{}')
                    else:
                        changed = bytearray(process.stdout)
                        changed[index] ^= 1
                        process.stdout = bytes(changed)
                return process

            with patch.object(subprocess, 'run', side_effect=tamper):
                reject(label, calls=pos, source_builder_manifest=modified)
    print(json.dumps({'schema': 'hepta.hia.source-envelope-comparison.v1', 'status': 'PASS',
                      'source_contract': digest(Path('docs/HIA_SELFHOST_CORE_SUPPORT.json')),
                      'cold_report_sha256': digest(cold), 'cold_checks': len(qualification['checks']),
                      'cold_elapsed_ns': qualification['wall_elapsed_ns'],
                      'cold_limit_seconds': qualification['qualification_wall_limit_seconds'],
                      'compiler_executable_sha256': NATIVE_COMPILER, 'cold_compiler_sha256': digest(compiler),
                      'builder_sha256': BUILDER, 'sourcekit_sha256': KIT, 'builder_record_sha256': digest(record),
                      'envelope_sha256': IMAGE, 'envelope_source_sha256': digest(Path(SOURCE)),
                      'bootstrap_children': 20, 'selected_construction_children': child_count - 20,
                      'source_envelope_children': envelope_count, 'hosted_compile_or_pack_children': 0,
                      'host_admission_verification_transport_publication': True,
                      'activated': False, 'default_changed': False,
                      'products': details, 'rejections': failures}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
