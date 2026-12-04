"""Compare the installed native Core CLI with ordinary hia."""

import argparse
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import ctypes
from hashlib import sha256
from io import StringIO
import json
import os
import shutil
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch

from hepta.cli import HIA_AGENT_ACTIONS, _reference_hia_main
from hepta.hia_agent_assembly import diagnose_assembly, render_assembly
from hepta.hia_edit_batch import prepare_batch
from hepta.hia_edit_query import prepare_edit
from hepta.hia_program import verify_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_program_selfhost import build_program_selfhost
from tests.test_hia_core_edit_runtime import (
    nominal_query_fixtures, packed_implementation_sha256, wire,
)
from tests.test_hia_edit_batch import loans, selected, swaps
from tests.test_hia_program_tools import add_two_patch, scalar_program
from tests.test_hia_returned_loan_interfaces import choose_loan
from tools.hia_word_memory_cases import acyclic_program, owned_program


def reference_cli(arguments):
    report = StringIO()
    with redirect_stdout(report):
        try:
            status = _reference_hia_main(arguments)
        except SystemExit as error:
            status = error.code
    assert status == 0, (arguments[0], report.getvalue())
    return report.getvalue().encode()


def check_assembly_rejections(release, directory):
    header = 'hia-asm.v1 hepta.hia.program.v8 m\n'
    function = 'fn f() -> () effects() entry(b)\n'
    body = header + function + 'block b()\n'
    node_payload = ','.join(['0'] * 2046)
    large_body = ('_ = opaque() {"payload":[' + node_payload + ']}\n') * 128
    cases = {
        'utf8': b'\xff',
        'bom': b'\xef\xbb\xbf',
        'bare-cr': b'one\rtwo',
        'line-count': b'\n' * 16384,
        'line-bytes': b'x' * 16385,
        'source-bytes': b'x' * 1048577,
        'empty': b'',
        'header': b'not assembly',
        'unterminated': (header + function).encode(),
        'empty-list': (body + 'ret(a,)\n').encode(),
        'malformed-attributes': (body + 'x:u32 = const() []\n').encode(),
        'invalid-instruction': (body + 'not an instruction\n').encode(),
        'no-functions': header.encode(),
        'unknown-opcode': (body + '_ = opaque()\nret()\nend\n').encode(),
        'undefined': (body + 'ret(undefined)\nend\n').encode(),
        'constant-type': (body + 'y:bool = const() {"value":1}\nret()\nend\n').encode(),
        'node-budget': (body + large_body + 'ret()\nend\n').encode(),
    }
    word_memory = render_assembly(owned_program()).encode()
    cases['v8-word-memory'] = word_memory.replace(b'hepta.hia.program.v9', b'hepta.hia.program.v8', 1)
    cases['v9-unknown-word-operation'] = word_memory.replace(b'buffer.store.u64.le', b'buffer.store.u64.invalid', 1)
    for label, raw in cases.items():
        path = directory / (label + '.hepta')
        path.write_bytes(raw)
        expected = wire(diagnose_assembly(raw), pretty=True)
        result = subprocess.run([release / 'hia', 'check-assembly', path], input=b'ignored stdin',
                                capture_output=True, env={'PATH': ''}, timeout=20, check=False)
        assert (result.returncode, result.stdout, result.stderr) == (1, expected, b''), (
            label, result.returncode, result.stdout, result.stderr)
        target = directory / (label + '-output') / 'program.hepta'
        for output in ([], ['-o', str(target)]):
            arguments = ['import-assembly', str(path), *output]
            reference_stdout = StringIO()
            reference_stderr = StringIO()
            with redirect_stdout(reference_stdout), redirect_stderr(reference_stderr):
                reference_status = _reference_hia_main(arguments)
            assert reference_status == 2, label
            result = subprocess.run([release / 'hia', *arguments], input=b'ignored stdin',
                                    capture_output=True, env={'PATH': ''}, timeout=20, check=False)
            assert (result.returncode, result.stdout, result.stderr) == (
                reference_status, reference_stdout.getvalue().encode(),
                reference_stderr.getvalue().encode()), (label, output, result.returncode, result.stdout, result.stderr)
            assert not target.parent.exists(), label
        assert path.read_bytes() == raw, label
    return len(cases) * 3


def check_v9_assembly(release, directory):
    directory.mkdir()
    word_program = owned_program()
    loan_program = choose_loan()
    loan_program['schema'] = 'hepta.hia.program.v9'
    for name, program in (('word-memory', word_program), ('return-loans', loan_program)):
        source = directory / f'{name}.hepta'
        assembly = directory / f'{name}.asm.hepta'
        source.write_bytes(wire(program))
        assembly.write_text(render_assembly(program))
        for arguments in (['render-assembly', str(source)], ['import-assembly', str(assembly)],
                          ['check-assembly', str(assembly)]):
            observed = subprocess.run([release / 'hia', *arguments], capture_output=True,
                                      env={'PATH': ''}, timeout=20, check=False)
            assert (observed.returncode, observed.stdout, observed.stderr) == (
                0, reference_cli(arguments), b''), (arguments, observed)
    return 6


def check_v9_build(release, directory):
    directory.mkdir()
    program = owned_program()
    source = directory / 'word-memory.hepta'
    actual_path = directory / 'native.o'
    expected_path = directory / 'reference.o'
    source.write_bytes(wire(program))
    expected = build_program_machine(program, expected_path, kind='object')
    expected.update(output=str(actual_path),
                    implementation_sha256=packed_implementation_sha256(release / 'hia-build-object'))
    arguments = ['build', str(source), '--output', str(actual_path)]
    observed = subprocess.run([release / 'hia', *arguments], capture_output=True,
                              env={'PATH': ''}, timeout=20, check=False)
    assert (observed.returncode, observed.stdout, observed.stderr) == (0, wire(expected, pretty=True), b''), (
        observed.returncode, observed.stdout, observed.stderr)
    assert actual_path.read_bytes() == expected_path.read_bytes()
    return 1


def check_direct_shared_build(release, directory):
    directory.mkdir()
    program = scalar_program()
    multiple = deepcopy(program)
    multiple['functions'].append(deepcopy(multiple['functions'][0]))
    multiple['functions'][-1]['name'] = 'alternate'
    manifest = release / 'elf-shared-linker-manifest.json'
    checked = 0
    for label, source_program, exports in (
        ('scalar', program, ('increment',)),
        ('multiple', multiple, ('alternate', 'increment')),
        ('word-memory', owned_program(), ('load_be', 'load_le', 'store_be', 'store_le')),
    ):
        source = directory / (label + '.hepta')
        source.write_bytes(wire(source_program))
        expected_file = directory / (label + '-reference.so')
        output = directory / (label + '.so')
        with patch.dict(os.environ, {'HEPTA_HIA_ELF_SHARED_LINKER_MANIFEST': str(manifest)}):
            expected = build_program_machine(source_program, expected_file, kind='shared')
        expected.update(output=str(output),
                        implementation_sha256=packed_implementation_sha256(release / 'hia-build-object'))
        assert tuple(expected['exports']) == exports
        command = [release / 'hia', 'build', source, '--backend', 'native', '--kind', 'shared', '-o', output]
        result = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20, check=False)
        assert (result.returncode, result.stdout, result.stderr) == (0, wire(expected, pretty=True), b''), (
            label, result.returncode, result.stdout, result.stderr)
        retained = output.read_bytes()
        inode = output.stat().st_ino
        assert retained == expected_file.read_bytes()
        assert sha256(retained).hexdigest() == expected['artifact_sha256']
        loaded = ctypes.CDLL(str(output))
        if 'increment' in exports:
            loaded.increment.argtypes = [ctypes.c_uint32]
            loaded.increment.restype = ctypes.c_uint32
            assert loaded.increment(41) == 42
        replay = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20, check=False)
        assert replay.returncode > 0 and not replay.stdout and not replay.stderr
        assert output.stat().st_ino == inode and output.read_bytes() == retained
        checked += 2
    symlink = directory / 'unowned.so'
    symlink.symlink_to(directory / 'missing.so')
    command[-1] = symlink
    refused = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20, check=False)
    assert refused.returncode > 0 and not refused.stdout and not refused.stderr
    assert symlink.is_symlink() and not symlink.exists()
    return checked + 1


def check_verified_shared_build(release, directory):
    directory.mkdir()
    primitive = scalar_program()
    primitive['schema'] = 'hepta.hia.program.v8'
    function = primitive['functions'][0]
    arguments = [{'name': word, 'type': 'u32'} for word in ('x', 'y')]
    function.update(params=arguments, effects=[])
    function['blocks'][0].update(params=arguments, ops=[
        {'op': 'int.add.wrap', 'args': ['x', 'y'],
         'out': [{'name': 'answer', 'type': 'u32'}], 'attrs': {}},
    ])
    source = directory / 'scalar.hepta'
    source.write_bytes(wire(primitive))
    accepted = []
    for backend in ([], ['--backend', 'auto']):
        shared = directory / f'verified-{len(accepted)}.so'
        command = [release / 'hia', 'build', source, *backend, '--kind', 'shared',
                   '--output', shared]
        result = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20, check=False)
        assert result.returncode == 0 and not result.stderr, result
        receipt = json.loads(result.stdout)
        proof = receipt['machine_proof']
        assert proof['obligations_proven'] == 5 and proof['profile'] > 0
        assert len(bytes.fromhex(proof['receipt_sha256'])) == 32
        assert receipt['binary_inventory']['claims']['backend_refinement_proven'] is True
        artifact = shared.read_bytes()
        assert receipt['artifact_sha256'] == sha256(artifact).hexdigest()
        library = ctypes.CDLL(str(shared))
        library.increment.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
        library.increment.restype = ctypes.c_uint32
        assert library.increment(0xffffffff, 2) == 1
        accepted.append((artifact, proof))
    assert accepted[0] == accepted[1]
    function['blocks'][0]['ops'][0]['op'] = 'int.mul.checked'
    function['effects'] = ['trap']
    source.write_bytes(wire(primitive))
    # Checked multiplication now has an independently verified register implementation.
    # Exercise the same source with an intact proof companion and with its archive damaged.
    isolated = directory / 'proof-companion'
    isolated.mkdir()
    for role in ('hia', 'hia-build-object'):
        shutil.copy2(release / role, isolated / role)
    proved = directory / 'multiply.so'

    def build_multiply(target):
        return subprocess.run([isolated / 'hia', 'build', source, '--kind', 'shared', '-o', target],
                              capture_output=True, env={'PATH': ''}, timeout=20, check=False)

    good = build_multiply(proved)
    assert good.returncode == 0 and not good.stderr
    verified = json.loads(good.stdout)
    assert verified['artifact_sha256'] == sha256(proved.read_bytes()).hexdigest()
    assert verified['validation']['complete'] and verified['validation']['ok']
    assert verified['machine_proof']['receipt_sha256'] == verified['validation']['checker']['receipt_sha256']
    multiply = ctypes.CDLL(str(proved)).increment
    multiply.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
    multiply.restype = ctypes.c_uint32
    assert multiply(6, 7) == 42

    launcher = isolated / 'hia-build-object'
    payload = launcher.read_bytes()
    marker = b'HIAECP01'
    companion = payload.rfind(marker)
    assert companion > payload.find(marker) >= 0
    assert struct.unpack_from('<Q', payload, companion + len(marker))[0] == (release / 'hia-safe-core-prove').stat().st_size
    launcher.chmod(0o700)
    with launcher.open('r+b') as stream:
        stream.seek(companion)
        stream.write(b'HIAECP00')
    launcher.chmod(0o500)
    unproved = directory / 'unproved.so'
    result = build_multiply(unproved)
    assert result.returncode > 0 and not result.stdout and not result.stderr and not unproved.exists()
    return 4


def check_v9_edits(release, directory):
    directory.mkdir()
    program = acyclic_program()
    base = verify_program(program)
    selection = selected('offset', 'attrs', 'probe')
    patch = {
        'schema': 'hepta.hia.patch.v1', 'expected_sha256': base.sha256,
        'edits': [{
            'action': 'replace_operation', 'function': 'probe', 'block': 'entry', 'index': 1,
            'operation': {**program['functions'][0]['blocks'][0]['ops'][1], 'attrs': {'value': 2}},
        }],
    }

    def save(name, document):
        path = directory / name
        path.write_bytes(wire(document))
        return str(path)

    source = save('source.hepta', program)
    request = save('patch.json', patch)
    selections = save('sites.json', [selection])
    query = save('query.json', prepare_edit(program, **selection))
    edit = save('edit.json', {'attrs': {'value': 2}})
    batch_query = save('batch-query.json', prepare_batch(program, [selection]))
    batch_edit = save('batch-edit.json', {'edits': [{'site': 0, 'changes': {'attrs': {'value': 2}}}]})
    cases = (
        ('normalize', ()),
        ('edit-query', ('--function', 'probe', '--block', 'entry', '--value', 'offset', '--fields', 'attrs')),
        ('edit-batch-query', ('--selections', selections)),
        ('patch', ('--request', request)),
        ('impact', ('--request', request)),
        ('edit-apply', ('--query', query, '--response', edit)),
        ('edit-batch-apply', ('--query', batch_query, '--response', batch_edit)),
    )
    count = 0
    for action, options in cases:
        arguments = [action, source, *options]
        result = subprocess.run([release / 'hia', *arguments], capture_output=True,
                                env={'PATH': ''}, timeout=20, check=False)
        assert (result.returncode, result.stdout, result.stderr) == (
            0, reference_cli(arguments), b''), (action, result)
        count += 1
        if action == 'impact':
            continue
        reference = directory / 'reference' / action / 'result'
        target = directory / 'native' / action / 'result'
        arguments.append('--output')
        expected = json.loads(reference_cli([*arguments, str(reference)]))
        publication = expected if 'output' in expected else expected['publication']
        publication['output'] = str(target)
        result = subprocess.run([release / 'hia', *arguments, target], capture_output=True,
                                env={'PATH': ''}, timeout=20, check=False)
        assert (result.returncode, result.stdout, result.stderr) == (
            0, wire(expected, pretty=True), b''), (action, result)
        assert target.read_bytes() == reference.read_bytes(), action
        count += 1
    assert Path(source).read_bytes() == wire(program)
    return count


def check_import_existing_destinations(release, source, directory):
    ordinary = directory / 'ordinary'
    ordinary.write_bytes(b'retained original')
    folder = directory / 'folder'
    folder.mkdir()
    link = directory / 'link'
    link.symlink_to(ordinary)
    missing = directory / 'missing'
    dangling = directory / 'dangling'
    dangling.symlink_to(missing)
    fifo = directory / 'fifo'
    os.mkfifo(fifo)
    targets = (ordinary, folder, link, dangling, fifo)

    def identity(path):
        info = path.lstat()
        return info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns

    before = [identity(path) for path in targets]
    for target in targets:
        args = ['import-assembly', source, '-o', str(target)]
        reference_stdout = StringIO()
        with redirect_stdout(reference_stdout):
            code = _reference_hia_main(args)
        assert code == 2, target
        result = subprocess.run([release / 'hia', *args], capture_output=True,
                                env={'PATH': ''}, timeout=20, check=False)
        assert (result.returncode, result.stdout, result.stderr) == (
            code, reference_stdout.getvalue().encode(), b''), (target, result)
    assert [identity(path) for path in targets] == before
    assert ordinary.read_bytes() == b'retained original' and not missing.exists()
    assert set(directory.iterdir()) == set(targets)
    return len(targets)


def check_selected_selfhost(release, directory):
    manifest = release / 'compiler-manifest.json'
    manifest_pin = sha256(manifest.read_bytes()).hexdigest()
    selector = ['--selfhost-manifest', str(manifest), '--selfhost-manifest-sha256', manifest_pin]
    program = scalar_program()
    program['schema'] = 'hepta.hia.program.v8'
    source = directory / 'program.hepta'
    raw = wire(program)
    source.write_bytes(raw)
    dashed = directory / '-program.hepta'
    dashed.write_bytes(raw)
    reference = directory / 'reference.o'
    expected = build_program_selfhost(raw, reference, manifest=manifest, manifest_sha256=manifest_pin)
    expected['claims']['hosted_cli_and_publication'] = False
    switch = ['--backend', 'selfhost', *selector]
    cases = (
        ('absolute', [str(source), *switch, '--output', str(directory / 'absolute.o')]),
        ('relative', [source.name, *switch, '--output', './relative.o']),
        ('attached', ['--backend=selfhost', '--kind=object', '--target=x86_64-unknown-linux-gnu',
                      f'--selfhost-manifest={manifest}', f'--selfhost-manifest-sha256={manifest_pin}',
                      '-oattached.o', source.name]),
        ('separator', [*switch, '--output', 'separator.o', '--', dashed.name]),
    )
    for label, arguments in cases:
        result = subprocess.run([release / 'hia', 'build', *arguments], cwd=directory,
                                input=b'unrelated stdin', capture_output=True, env={'PATH': ''},
                                timeout=35, check=False)
        assert (result.returncode, result.stderr) == (0, b''), (
            label, result.returncode, result.stdout, result.stderr)
        target = directory / (label + '.o')
        assert target.read_bytes() == reference.read_bytes(), label
        actual = json.loads(result.stdout)
        expected['output'] = str(target)
        expected['capture']['wall_seconds'] = actual['capture']['wall_seconds']
        assert 0 <= expected['capture']['wall_seconds'] <= 30, label
        assert (len(actual), result.stdout) == (23, wire(expected, pretty=True)), label
    word_program = owned_program()
    v9_programs = {
        'v9-scalar': {**program, 'schema': 'hepta.hia.program.v9'},
        'v9-word': word_program,
    }
    for label, document in v9_programs.items():
        content = wire(document)
        path = directory / (label + '.hepta')
        path.write_bytes(content)
        reference = directory / (label + '.reference.o')
        expected = build_program_selfhost(content, reference, manifest=manifest, manifest_sha256=manifest_pin)
        target = directory / (label + '.o')
        result = subprocess.run([release / 'hia', 'build', path, *switch, '-o', target],
                                cwd=directory, capture_output=True, env={'PATH': ''}, timeout=35, check=False)
        assert (result.returncode, result.stderr) == (0, b''), (label, result)
        assert target.read_bytes() == reference.read_bytes(), label
        actual = json.loads(result.stdout)
        wall_seconds = actual['capture']['wall_seconds']
        assert 0 <= wall_seconds <= 30, label
        expected.update(output=str(target))
        expected['claims']['hosted_cli_and_publication'] = False
        expected['capture']['wall_seconds'] = wall_seconds
        assert result.stdout == wire(expected, pretty=True), label
        assert path.read_bytes() == content, label

    wrong_schema = directory / 'not-supported.hepta'
    wrong_schema.write_bytes(wire({**program, 'schema': 'hepta.hia.program.v7'}))
    v9_invalid = {
        'v9-invalid-word': wire(word_program).replace(b'buffer.store.u64.le', b'buffer.store.invalid', 1),
        'v9-invalid-module': wire(dict(word_program, module='9invalid')),
        'v9-extra-field': wire(dict(word_program, unexpected=True)),
        'v9-escaped-opcode': wire(word_program).replace(
            b'buffer.store.u64.le', json.dumps('unknown-é"\\\n', ensure_ascii=False).encode()[1:-1], 1),
    }
    for label, content in v9_invalid.items():
        path = directory / (label + '.hepta')
        path.write_bytes(content)
        target = directory / (label + '.o')
        arguments = ['build', str(path), *switch, '-o', str(target)]
        stdout = StringIO()
        with redirect_stdout(stdout):
            status = _reference_hia_main(arguments)
        result = subprocess.run([release / 'hia', *arguments], cwd=directory, capture_output=True,
                                env={'PATH': ''}, timeout=35, check=False)
        assert (status, result.returncode, result.stdout, result.stderr) == (
            2, 2, stdout.getvalue().encode(), b''), (label, result)
        assert not target.exists() and path.read_bytes() == content, label
    negative = (
        ('pin', source, ['--backend=selfhost', *selector[:-1], '0' * 64], 'E_HIA_SELFHOST_PIN'),
        ('profile', wrong_schema, switch, 'E_HIA_SELFHOST_PROFILE'),
        ('pin-v9', directory / 'v9-word.hepta', ['--backend=selfhost', *selector[:-1], '0' * 64],
         'E_HIA_SELFHOST_PIN'),
        ('missing-pin', source, ['--backend=selfhost', *selector[:2]], None),
        ('native-with-pin', source, ['--backend=native', *selector], None),
    )
    for label, path, options, error in negative:
        target = directory / (label + '.o')
        arguments = ['build', path, *options, '--output', target]
        environment = {'PATH': '', 'LC_ALL': 'C.UTF-8', 'NO_COLOR': '1'}
        result = subprocess.run([release / 'hia', *arguments],
                                cwd=directory, input=b'ignored', capture_output=True, env=environment,
                                timeout=35, check=False)
        if error:
            assert (result.returncode, result.stderr) == (2, b''), label
            diagnostic, = json.loads(result.stdout)['diagnostics']
            assert diagnostic['code'] == 'E_DRIVER' and diagnostic['message'].startswith(error + ':'), label
        else:
            reference_env = {**environment, 'PYTHONPATH': str(Path(__file__).resolve().parents[1])}
            reference = subprocess.run(
                [sys.executable, '-c',
                 'from hepta.cli import _reference_hia_main; raise SystemExit(_reference_hia_main())', *arguments],
                cwd=directory, capture_output=True, env=reference_env, timeout=10, check=False)
            assert reference.returncode == 2 and not reference.stdout and reference.stderr
            assert (result.returncode, result.stdout, result.stderr) == (
                reference.returncode, reference.stdout, reference.stderr), label
        assert not target.exists(), label
    tampered_release = directory / 'tampered-release'
    tampered_release.mkdir(mode=0o700)
    hia = tampered_release / 'hia'
    hia.write_bytes((release / 'hia').read_bytes())
    hia.chmod(0o500)
    component = tampered_release / 'hia-selfhost-component'
    component_bytes = (release / component.name).read_bytes()
    component.write_bytes(component_bytes[:-1] + bytes([component_bytes[-1] ^ 1]))
    component.chmod(0o500)
    target = directory / 'tampered.o'
    result = subprocess.run([hia, 'build', directory / 'v9-word.hepta', *switch, '-o', target],
                            cwd=directory, capture_output=True, env={'PATH': ''}, timeout=35, check=False)
    assert (result.returncode, result.stdout, result.stderr) == (4, b'', b''), result
    assert not target.exists()
    assert source.read_bytes() == dashed.read_bytes() == raw
    assert sha256(manifest.read_bytes()).hexdigest() == manifest_pin
    return len(cases) + len(v9_programs) + len(v9_invalid) + len(negative) + 1


def check_batch_apply_refusals(release, directory):
    program = loans()
    query = prepare_batch(program, [selected('reader'), selected('writer')])
    response = swaps()
    site = query['sites'][0]
    first, second = response['edits']
    cases = (
        ('scalar query', True, response),
        ('unknown schema', {**query, 'schema': 'hepta.hia.edit-batch-query.v1'}, response),
        ('wrong sites type', {**query, 'sites': None}, response),
        ('empty sites', {**query, 'sites': []}, response),
        ('malformed site', {**query, 'sites': [False]}, response),
        ('site identity type', {**query, 'sites': [{**site, 'site': False}]}, response),
        ('nested query type', {**query, 'sites': [{**site, 'query': []}]}, response),
        ('missing nested selector', {**query, 'sites': [{**site, 'query': {}}]}, response),
        ('stale digest', {**query, 'base_sha256': '0' * 64}, response),
        ('null response', query, None),
        ('wrong response key', query, {'alternate': []}),
        ('response site count', query, {'edits': [first]}),
        ('extra edit key', query, {'edits': [{**first, 'extra': True}, second]}),
        ('duplicate response site', query, {'edits': [first, first]}),
        ('invalid response site', query, {'edits': [{**first, 'site': False}, second]}),
        ('unselected changes', query, {'edits': [{**first, 'changes': {'op': 'owner.move'}}, second]}),
    )
    original, request, reply = (directory / name for name in ('source.hepta', 'query.json', 'response.json'))
    original.write_bytes(wire(program))
    target = directory / 'unpublished' / 'target.hepta'
    for label, query_input, response_input in cases:
        request.write_bytes(wire(query_input))
        reply.write_bytes(wire(response_input))
        arguments = ['edit-batch-apply', str(original), '--query', str(request), '--response', str(reply)]
        for options in ([], ['-o', str(target)]):
            reference = StringIO()
            with redirect_stdout(reference):
                code = _reference_hia_main([*arguments, *options])
            result = subprocess.run([release / 'hia', *arguments, *options], input=b'ignored',
                                    capture_output=True, env={'PATH': ''}, timeout=20, check=False)
            assert (code, result.returncode, result.stdout, result.stderr) == (
                2, 2, reference.getvalue().encode(), b''), (label, options, result)
            assert not target.parent.exists(), (label, options)
    assert original.read_bytes() == wire(program)
    return len(cases) * 2


def check_nominal_queries(release, directory):
    passed = 0
    for index, (document, site, query) in enumerate(nominal_query_fixtures()):
        source = directory / f'{index}.hepta'
        source.write_bytes(wire(document, pretty=True))
        arguments = ['edit-query', str(source), '--function', site['function'],
                     '--block', site['block'], '--value', site['output'],
                     '--fields', ','.join(site['fields'])]
        executable = release / 'hia'
        result = subprocess.run([executable, *arguments], capture_output=True,
                                env={'PATH': ''}, timeout=20, check=False)
        assert (result.returncode, result.stdout, result.stderr) == (
            0, wire(query, pretty=True), b''), result

        reference = directory / f'reference-{index}.json'
        expected = json.loads(reference_cli([*arguments, '-o', str(reference)]))
        target = directory / f'native-{index}.json'
        expected['output'] = str(target)
        command = [executable, *arguments, '-o', target]
        result = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20)
        assert (result.returncode, result.stdout, result.stderr) == (
            0, wire(expected, pretty=True), b''), result
        assert target.read_bytes() == reference.read_bytes()
        pinned = target.stat()
        replay = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20)
        assert replay.returncode != 0 and not replay.stdout and not replay.stderr, replay
        assert target.stat().st_ino == pinned.st_ino and target.read_bytes() == reference.read_bytes()
        passed += 3
    return passed


def check_nominal_batch_queries(release, directory):
    passed = 0
    for index, (document, site, single_query) in enumerate(nominal_query_fixtures()):
        source = directory / f'{index}.hepta'
        source.write_bytes(wire(document, pretty=True))
        request = directory / f'{index}.json'
        request.write_bytes(wire([site]))
        arguments = ['edit-batch-query', str(source), '--selections', str(request)]
        executable = release / 'hia'
        result = subprocess.run([executable, *arguments], capture_output=True,
                                env={'PATH': ''}, timeout=20)
        expected = prepare_batch(document, [site])
        assert (result.returncode, result.stdout, result.stderr) == (0, wire(expected, pretty=True), b''), result
        assert expected['input_sha256'] == single_query['input_sha256'] != expected['base_sha256']
        assert expected['sites'][0]['query']['input_sha256'] == expected['input_sha256']

        reference = directory / f'{index}.reference'
        target = directory / f'{index}.target'
        receipt = json.loads(reference_cli([*arguments, '-o', str(reference)]))
        receipt['output'] = str(target)
        command = [executable, *arguments, '-o', target]
        result = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20)
        assert (result.returncode, result.stdout, result.stderr) == (0, wire(receipt, pretty=True), b''), result
        assert target.read_bytes() == reference.read_bytes()
        pinned = target.stat()
        replay = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20)
        assert replay.returncode != 0 and not replay.stdout and not replay.stderr, replay
        assert target.stat().st_ino == pinned.st_ino and target.read_bytes() == reference.read_bytes()

        request.write_bytes(wire([site, site]))
        absent = directory / f'{index}.absent'
        report = StringIO()
        with redirect_stdout(report):
            status = _reference_hia_main(arguments)
        for options in ([], ['-o', str(absent)]):
            refusal = subprocess.run([executable, *arguments, *options], capture_output=True,
                                     env={'PATH': ''}, timeout=20)
            assert (status, refusal.returncode, refusal.stdout, refusal.stderr) == (
                2, 2, report.getvalue().encode(), b''), refusal
            assert not absent.exists()
        passed += 5
    return passed


def nominal_constant_site(program):
    return next(
        (function, block, offset, operation)
        for function in program.as_dict()['functions']
        for block in function['blocks']
        for offset, operation in enumerate(block['ops'])
        if operation['op'] == 'const' and type(operation['attrs']['value']) is int
    )


def check_nominal_apply(release, directory, *, batch=False):
    passed = 0
    for index, (document, _, _) in enumerate(nominal_query_fixtures()):
        program = verify_program(document)
        function, block, _, operation = nominal_constant_site(program)
        site = {'function': function['name'], 'block': block['id'],
                'output': operation['out'][0]['name'], 'fields': ['attrs']}
        changes = {'attrs': {**operation['attrs'], 'value': operation['attrs']['value'] + 1}}
        if batch:
            query = prepare_batch(program, [site])
            response_value = {'edits': [{'site': 0, 'changes': changes}]}
            action = 'edit-batch-apply'
        else:
            query = prepare_edit(program, **site)
            response_value = changes
            action = 'edit-apply'
        source, query_file, response, target, reference, absent = (
            directory / f'{index}.{suffix}' for suffix in
            ('hepta', 'query', 'response', 'target', 'reference', 'absent')
        )
        source.write_bytes(wire(document, pretty=True))
        query_file.write_bytes(wire(query, pretty=True))
        response.write_bytes(wire(response_value, pretty=True))
        arguments = [action, str(source), '--query', str(query_file), '--response', str(response)]
        executable = release / 'hia'
        result = subprocess.run([executable, *arguments], capture_output=True, env={'PATH': ''}, timeout=20)
        expected = reference_cli(arguments)
        assert (result.returncode, result.stdout, result.stderr) == (0, expected, b''), result

        receipt = json.loads(reference_cli([*arguments, '-o', str(reference)]))
        receipt['publication']['output'] = str(target)
        command = [executable, *arguments, '-o', target]
        result = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20)
        assert (result.returncode, result.stdout, result.stderr) == (0, wire(receipt, pretty=True), b''), result
        assert target.read_bytes() == reference.read_bytes()
        pinned = target.stat()
        replay = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20)
        assert replay.returncode != 0 and not replay.stdout and not replay.stderr, replay
        assert target.stat().st_ino == pinned.st_ino and target.read_bytes() == reference.read_bytes()

        # Even a correct lowered Core hash cannot stand in for the original input.
        if batch:
            nested = query['sites'][0]['query']
            nested['input_sha256'] = query['base_sha256']
        else:
            query['input_sha256'] = query['base_sha256']
        query_file.write_bytes(wire(query, pretty=True))
        report = StringIO()
        with redirect_stdout(report):
            status = _reference_hia_main(arguments)
        for options in ([], ['-o', str(absent)]):
            refusal = subprocess.run([executable, *arguments, *options], capture_output=True,
                                     env={'PATH': ''}, timeout=20)
            assert (status, refusal.returncode, refusal.stdout, refusal.stderr) == (
                2, 2, report.getvalue().encode(), b''), refusal
            assert not absent.exists()
        passed += 5
    return passed


def check_nominal_patches(release, directory):
    passed = 0
    for index, (document, _, query) in enumerate(nominal_query_fixtures()):
        source = directory / f'{index}.hepta'
        source.write_bytes(wire(document, pretty=True))
        verified = verify_program(document)
        function, block, offset, operation = nominal_constant_site(verified)
        replacement = {**operation, 'attrs': {**operation['attrs'], 'value': operation['attrs']['value'] + 1}}
        for version in (1, 2):
            name = f'{index}-v{version}'
            request = {'schema': f'hepta.hia.patch.v{version}', 'expected_sha256': verified.sha256,
                       'edits': [{'action': 'replace_operation', 'function': function['name'],
                                  'block': block['id'], 'index': offset, 'operation': replacement}]}
            if version == 2:
                request['interface_policy'] = 'preserve'
            patch = directory / f'{name}.json'
            patch.write_bytes(wire(request, pretty=True))
            reference = directory / f'{name}.reference'
            target = directory / f'{name}.target'
            for action, publish in (('patch', False), ('impact', False), ('patch', True)):
                arguments = [action, str(source), '--request', str(patch)]
                expected = reference_cli([*arguments, '-o', str(reference)] if publish else arguments)
                if publish:
                    receipt = json.loads(expected)
                    receipt['publication']['output'] = str(target)
                    expected = wire(receipt, pretty=True)
                    arguments.extend(('-o', str(target)))
                result = subprocess.run([release / 'hia', *arguments], capture_output=True,
                                        env={'PATH': ''}, timeout=20)
                assert (result.returncode, result.stdout, result.stderr) == (0, expected, b''), result
                if publish:
                    assert target.read_bytes() == reference.read_bytes()
                passed += 1

            patch.write_bytes(wire({**request, 'expected_sha256': query['input_sha256']}))
            absent = directory / f'{name}.absent'
            for arguments in (['patch'], ['impact'], ['patch', '-o', str(absent)]):
                action, *options = arguments
                result = subprocess.run([release / 'hia', action, source, '--request', patch, *options],
                                        capture_output=True, env={'PATH': ''}, timeout=20)
                assert result.returncode == 2 and not result.stderr and not absent.exists(), result
                passed += 1
    return passed


def check_release(release, directory):
    program = scalar_program()
    program['schema'] = 'hepta.hia.program.v8'
    program_wire = wire(program)
    assembly = render_assembly(program).encode()
    request = add_two_patch(program)
    request_v2 = {**request, 'schema': 'hepta.hia.patch.v2', 'interface_policy': 'preserve'}
    site = selected('one', 'attrs', 'increment')
    query = prepare_edit(program, **site)
    batch_query = prepare_batch(program, [site])
    edit = {'attrs': {'value': 2}}
    batch_response = {'edits': [{'site': 0, 'changes': edit}]}

    def saved(name, value):
        path = directory / name
        path.write_bytes(value if type(value) is bytes else wire(value))
        return str(path)

    source = saved('source.hepta', program_wire)
    assembly_source = saved('assembly.hepta', assembly)
    request_file = saved('patch.json', request)
    request_v2_file = saved('patch-v2.json', request_v2)
    query_file = saved('query.json', query)
    edit_file = saved('edit.json', edit)
    selections_file = saved('selections.json', [site])
    batch_query_file = saved('batch-query.json', batch_query)
    batch_response_file = saved('batch-edit.json', batch_response)
    inputs = {path.name: path.read_bytes() for path in directory.iterdir()}
    cases = (
        ('program', 'normalize', source, (), program_wire, ()),
        ('import', 'import-assembly', assembly_source, (), assembly, ()),
        ('assembly', 'render-assembly', source, (), program_wire, ()),
        ('patch', 'patch', source, ('--request', request_file), wire([program, request]), ('v1',)),
        ('patch-v2', 'patch', source, ('--request', request_v2_file), wire([program, request_v2]), ('v2',)),
        ('edit', 'edit-apply', source, ('--query', query_file, '--response', edit_file),
         wire([program, {'query': query, 'response': wire(edit).decode()}]), ()),
        ('query', 'edit-query', source, ('--function', 'increment', '--block', 'entry',
                                        '--value', 'one', '--fields', 'attrs'),
         wire([program, site]), ()),
        ('batch-query', 'edit-batch-query', source, ('--selections', selections_file),
         wire([program, {'selections': [site]}]), ()),
        ('batch', 'edit-batch-apply', source, ('--query', batch_query_file, '--response', batch_response_file),
         wire([program, {'query': wire(batch_query).decode(), 'response': wire(batch_response).decode()}]), ()),
    )
    arguments_by_action = {action: [input_path, *arguments]
                           for name, action, input_path, arguments, _, _ in cases if name != 'patch-v2'}
    arguments_by_action.update(
        capabilities=[], catalog=[], verify=[source], inspect=[source],
        impact=[source, '--request', request_file], build=[source],
    )
    arguments_by_action['check-assembly'] = [assembly_source]
    assert set(arguments_by_action) == set(HIA_AGENT_ACTIONS)
    build_target = directory / 'native-build' / 'target.o'
    build_target.parent.mkdir()
    checked_actions = 0
    for action, arguments in arguments_by_action.items():
        if action == 'build':
            original = directory / 'reference-build' / 'target.o'
            original.parent.mkdir()
            receipt = build_program_machine(program, original, kind='object')
            receipt['output'] = str(build_target)
            receipt['implementation_sha256'] = packed_implementation_sha256(release / 'hia-build-object')
            expected = wire(receipt, pretty=True)
            arguments += ['--output', str(build_target)]
        elif action == 'capabilities':
            capabilities = json.loads(reference_cli([action]))
            capabilities['implementation'] = 'hia_native'
            build = capabilities['build']
            build['selfhost']['hosted_cli_and_publication'] = False
            shared = build['auto_shared']
            assert shared['default_target_isa'] == 'native'
            assert shared['available_target_isas'] == ['native', 'sse2', 'avx2', 'avx512']
            shared['selection'] = 'admitted scalar Core or a supported SIMD kernel'
            shared['simd_target_isas'] = ['sse2', 'avx2', 'avx512']
            shared['simd_native_selection'] = {
                'applies_to': ['implicit', 'native'],
                'preference': ['avx512', 'avx2', 'sse2'],
                'scope': 'features and OS vector state enabled on every CPU in the current affinity mask',
            }
            shared['simd_kernels'] = ['sum_u8', 'all_zero_u8', 'copy_u8']
            build['native_shared'] = 'ordinary linked native ABI; ABI inventory checked, no machine verification claim'
            expected = wire(capabilities, pretty=True)
        else:
            expected = reference_cli([action, *arguments])
        normal = subprocess.run([release / 'hia', action, *arguments], input=b'ignored stdin',
                                capture_output=True, env={'PATH': ''}, timeout=20, check=False)
        assert (normal.returncode, normal.stdout, normal.stderr) == (0, expected, b''), (
            action, normal.returncode, normal.stdout, normal.stderr)
        if action == 'build':
            assert build_target.read_bytes() == original.read_bytes()
        checked_actions += 1
        if action == 'catalog':
            for version in range(1, 10):
                selection = [action, '--schema', f'hepta.hia.program.v{version}']
                output = subprocess.run([release / 'hia', *selection], capture_output=True,
                                        env={'PATH': ''}, timeout=20, check=False)
                assert (output.returncode, output.stdout, output.stderr) == (0, reference_cli(selection), b''), (
                    selection, output.returncode, output.stdout, output.stderr)
                checked_actions += 1
    explicit_object = directory / 'explicit.o'
    command = [release / 'hia', 'build', source, '--backend', 'auto', '--kind', 'object',
               '--output', explicit_object]
    result = subprocess.run(command, capture_output=True, env={'PATH': ''}, timeout=20, check=False)
    explicit_receipt = json.loads(result.stdout)
    assert explicit_receipt['output'] == str(explicit_object)
    explicit_receipt['output'] = str(build_target)
    assert (result.returncode, explicit_receipt, result.stderr) == (0, receipt, b'')
    assert explicit_object.read_bytes() == original.read_bytes()
    checked_actions += 1
    checked_actions += check_verified_shared_build(release, directory / 'verified-shared')
    for action in ('patch', 'impact'):
        arguments = [action, source, '--request', request_v2_file]
        result = subprocess.run([release / 'hia', *arguments], input=b'ignored',
                                capture_output=True, env={'PATH': ''}, timeout=20, check=False)
        assert (result.returncode, result.stdout, result.stderr) == (0, reference_cli(arguments), b''), (
            action, result.returncode, result.stdout, result.stderr)
        checked_actions += 1
    for flag in ('--help', '--version'):
        result = subprocess.run([release / 'hia', flag], input=b'', capture_output=True,
                                env={'PATH': ''}, timeout=20, check=False)
        assert (result.returncode, result.stdout, result.stderr) == (0, reference_cli([flag]), b''), flag
        checked_actions += 1

    for name, action, input_path, arguments, raw, native_options in cases:
        reference = directory / 'reference' / name / 'target'
        target = directory / 'native' / name / 'target'
        command_args = [action, input_path, *arguments, '--output']
        expected = json.loads(reference_cli([*command_args, str(reference)]))
        published = expected if 'output' in expected else expected['publication']
        published['output'] = str(target)
        command = [release / 'hia', *command_args, target]
        raw_name = 'patch' if name == 'patch-v2' else name
        raw_command = ([release / 'hia-import-assembly', '--publish'] if name == 'import'
                       else [release / ('hia-publish-' + raw_name), *native_options])
        for executable, payload in ((command, b'ignored stdin'),
                                    ([*raw_command, directory / 'raw' / name], raw)):
            published['output'] = str(executable[-1])
            result = subprocess.run(executable, input=payload, capture_output=True, env={'PATH': ''},
                                    timeout=20, check=False)
            assert (result.returncode, result.stdout, result.stderr) == (0, wire(expected, pretty=True), b''), (
                action, result.returncode, result.stdout, result.stderr)
            assert Path(executable[-1]).read_bytes() == reference.read_bytes(), action
        assert target.read_bytes() == reference.read_bytes(), action
        actual_stat, reference_stat = target.lstat(), reference.lstat()
        assert (actual_stat.st_mode, actual_stat.st_uid, actual_stat.st_nlink) == (
            reference_stat.st_mode, reference_stat.st_uid, 1), action
        assert stat.S_ISREG(actual_stat.st_mode) and list(target.parent.iterdir()) == [target], action

        replay = subprocess.run(command, input=b'ignored stdin', capture_output=True, env={'PATH': ''},
                                timeout=20, check=False)
        if name in {'import', 'assembly', 'program'}:
            refusal = StringIO()
            with redirect_stdout(refusal):
                code = _reference_hia_main([*command_args, str(target)])
            assert (replay.returncode, replay.stdout, replay.stderr) == (
                code, refusal.getvalue().encode(), b''), (action, replay)
        else:
            assert replay.returncode > 0 and not replay.stdout and not replay.stderr, (action, replay)
        assert actual_stat.st_ino == target.stat().st_ino and target.read_bytes() == reference.read_bytes()
        assert list(target.parent.iterdir()) == [target], action
    assert {name: (directory / name).read_bytes() for name in inputs} == inputs
    checked_v9 = check_v9_assembly(release, directory / 'v9-assembly')
    checked_v9 += check_v9_build(release, directory / 'v9-build')
    checked_v9 += check_v9_edits(release, directory / 'v9-edits')
    checked_v9 += check_direct_shared_build(release, directory / 'direct-shared')
    diagnostics = directory / 'diagnostics'
    diagnostics.mkdir()
    selfhost = directory / 'selfhost'
    selfhost.mkdir()
    destinations = directory / 'destinations'
    destinations.mkdir()
    batch = directory / 'batch-refusals'
    batch.mkdir()
    nominal = directory / 'nominal-queries'
    nominal.mkdir()
    nominal_batch = directory / 'nominal-batch-queries'
    nominal_batch.mkdir()
    apply = directory / 'nominal-apply'
    apply.mkdir()
    batch_apply = directory / 'nominal-batch-apply'
    batch_apply.mkdir()
    patches = directory / 'nominal-patches'
    patches.mkdir()
    return (len(cases) * 3 + checked_actions + checked_v9 + check_assembly_rejections(release, diagnostics)
            + check_nominal_queries(release, nominal) + check_nominal_patches(release, patches)
            + check_nominal_batch_queries(release, nominal_batch) + check_nominal_apply(release, apply)
            + check_nominal_apply(release, batch_apply, batch=True)
            + check_import_existing_destinations(release, assembly_source, destinations)
            + check_selected_selfhost(release, selfhost) + check_batch_apply_refusals(release, batch))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='hia-core-publication-runtime-') as root:
        print(f'{check_release(args.release.resolve(), Path(root))} native CLI, publication and diagnostic checks passed')
