"""Read-only E input capture and native result-policy regression qualification."""
import base64
import fcntl
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback
import unittest

os.umask(0o077)
ROOT = Path('/home/qian-qi/HeptaRuntimeTasks/hia-worker-install-receipt-20261203-2c4ada-v1')
COMMON = Path('/home/qian-qi/HeptaRuntimeTasks/hia-common-D6-R6-installed-20261203-2c4ada')
SOURCE, RUNTIME = COMMON / 'hepta', COMMON / 'runtime'
E = COMMON / 'campaign-E-v1/acceptance'
INSTALL = E / 'private/native-installation'
DEPOT = E / 'default-distribution/omitted/ordinary-depot/bb15a06f34401464522278c360ec0bc15008e6b271d1a7671fbffb1ca9ed56ab'
OUT = ROOT / 'component-v3'
OUT.mkdir(mode=0o700)
(OUT / 'tmp').mkdir(mode=0o700)
os.environ['TMPDIR'] = str(OUT / 'tmp')
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOURCE))
captured, calls = {}, []
report = {'schema': 'hepta.hia.worker-install-result-component.v1', 'status': 'HOLD',
          'scope': 'Actual E-installed source-builder compiles old/new result formatter; reconstructed controller frame and synthetic refusal fixtures; no new installation executed',
          'base_hepta_head': 'c981ee2e9a51406803735c230177321c5cdf59b4',
          'base_runtime_head': '79cd6acdc6a412152a8fc80cc12097d1122a57f0',
          'whole_installation_qualified': False, 'original_E_parent_passed': False,
          'native_calls': calls, 'inputs': captured}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def take(path, maximum=64 << 20, *, expected_links=1):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == expected_links
        if expected_links != 1:
            assert expected_links == 3 and stat.S_IMODE(before.st_mode) == 0o400
        assert before.st_mode & 0o022 == 0 and 0 <= before.st_size <= maximum
        with os.fdopen(os.dup(fd), 'rb') as stream:
            raw = stream.read(maximum + 1)
        assert len(raw) == before.st_size
        assert stamp(before) == stamp(os.fstat(fd)) == stamp(path.stat(follow_symlinks=False))
        captured[str(path)] = {**pin(raw), 'stat': stamp(before)}
        return raw
    finally:
        os.close(fd)

def unchanged():
    for name, record in tuple(captured.items()):
        p = Path(name)
        assert stamp(p.stat(follow_symlinks=False)) == tuple(record['stat']), name
        assert hashlib.sha256(p.read_bytes()).hexdigest() == record['sha256'], name
    for root, head in ((SOURCE, report['base_hepta_head']), (RUNTIME, report['base_runtime_head'])):
        assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip() == head
        assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain'])

def save():
    (OUT / 'REPORT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')

def call(label, image, operation, wire):
    folder = OUT / label
    folder.mkdir(mode=0o700)
    (folder / 'input.bin').write_bytes(wire)
    fd = os.memfd_create('worker-result-component', os.MFD_ALLOW_SEALING)
    try:
        at = 0
        while at < len(image):
            used = os.write(fd, memoryview(image)[at:]); assert used > 0; at += used
        os.fchmod(fd, 0o500)
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
        assert fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15
        start = time.monotonic_ns()
        child = subprocess.Popen(['/proc/self/fd/' + str(fd), operation],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={'PATH': ''}, cwd=folder, pass_fds=(fd,), start_new_session=True)
        timed_out = False
        try:
            stdout, stderr = child.communicate(wire, timeout=120)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(child.pid, signal.SIGKILL)
            stdout, stderr = child.communicate(timeout=3)
        elapsed = time.monotonic_ns() - start
    finally:
        os.close(fd)
    (folder / 'stdout.bin').write_bytes(stdout); (folder / 'stderr.bin').write_bytes(stderr)
    entry = {'name': label, 'image': pin(image), 'input': pin(wire), 'stdout': pin(stdout),
             'stderr': pin(stderr), 'returncode': child.returncode, 'timed_out': timed_out,
             'elapsed_ns': elapsed, 'work_timeout_seconds': 120, 'cleanup_limit_seconds': 3,
             'image_seals': 15, 'child_reaped': child.returncode is not None}
    calls.append(entry); save()
    assert not timed_out, label
    return child.returncode, stdout, stderr

def module(name, path):
    raw = take(path)
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    # Execute exactly the bytes captured above; do not permit a pyc or a second
    # pathname read to choose a different qualification helper.
    sys.modules[name] = result
    exec(compile(raw, str(path), 'exec'), result.__dict__)
    return result

try:
    payload = json.load(sys.stdin)
    (ROOT / 'tools').mkdir(mode=0o700, exist_ok=True)
    (ROOT / 'tests').mkdir(mode=0o700, exist_ok=True)
    author_path = ROOT / 'tools/generate_hia_worker_install_bind.py'
    author_raw = (ROOT / 'generate_hia_worker_install_bind.py').read_bytes()
    if author_path.exists():
        assert author_path.read_bytes() == author_raw
    else:
        author_path.write_bytes(author_raw)
    test_path = ROOT / 'tests/test_hia_worker_install_result.py'
    if test_path.exists():
        assert test_path.read_text() == payload['tests']
    else:
        test_path.write_text(payload['tests'])
    author = module('tools.generate_hia_worker_install_bind', author_path)
    import tools
    tools.generate_hia_worker_install_bind = author
    tests = module('hia_worker_result_regression', test_path)
    public = module('hia_r6_installed_public_jobs', RUNTIME / 'tests/hia_installed_public_jobs_integration.py')
    from tools.build_hia_source_build import _source_bundle, _compiled_sources
    from tools.qualify_hia_selfhost_cli import inspect_executable

    original_stdout = take(E / 'native-worker-install.stdout')
    assert pin(original_stdout)['sha256'] == '83e5c678f24a4eacd7f05dab59f25a19739e968f3d5a20eb0f3823f3405d6fc8'
    original = public.strict_json(original_stdout)
    original_command = public.strict_json(take(E / 'native-worker-install.command.json'))
    original_argv = original_command['argv']
    assert original_argv.count('--package') == 1
    package_path = Path(original_argv[original_argv.index('--package') + 1])
    # The original directory-package has three observed read-only publication
    # links. Bind that exact count and inode before/after; never grant the same
    # exception to executable, source or manifest input custody.
    package = take(package_path, 512 << 20, expected_links=3)
    package_pin = hashlib.sha256(package).hexdigest()
    assert package_pin == original['package_sha256']
    del package
    base_config = public.strict_json(take(E / 'private/input-runtime-config.json'))
    catalog = take(RUNTIME / 'src/mcp/hia_tool_catalog.json')
    public.installed_binding(INSTALL, base_config, catalog)
    report['original_installed_binding_passed'] = True

    controller_manifest = Path(original['hia_controller_manifest'])
    controller_raw = take(controller_manifest)
    public.controller_manifest(controller_raw)
    controller_id = bytes.fromhex(controller_manifest.parent.name)
    assert len(controller_id) == 32
    assert hashlib.sha256(controller_raw).hexdigest() == original['hia_controller_sha256']
    # The original 96-byte controller receipt was a now-closed memfd. This is a
    # named reconstruction from independently checked installed bytes, not a
    # claim that the original wire was preserved or the owner ran again.
    controller_frame = (struct.pack('<8s2Q', b'HIACTO01', 26, 20) + controller_id
                        + hashlib.sha256(controller_raw).digest() + bytes(8))
    report['controller_frame_provenance'] = {
        'original_receipt_bytes_retained': False, 'reconstructed_component_fixture': True,
        'directory_id': controller_id.hex(), 'manifest': captured[str(controller_manifest)],
        'schema_counts_from_exact_producer': [26, 20], 'reserved': 0}
    parts = [str(INSTALL).encode(), bytes.fromhex(package_pin), take(INSTALL / 'worker.json'),
             take(INSTALL / 'hia-agent-worker')]
    parts += [take(INSTALL / (kind + '-worker.json')) for kind in tests.KINDS]
    parts += [controller_frame, struct.pack('<Q', 1)]
    for i, raw in enumerate(parts):
        (OUT / ('part-%02d.bin' % i)).write_bytes(raw)
    wire = tests.frame(parts)
    report['component_input_parts'] = [pin(raw) for raw in parts]

    seed = take(DEPOT / 'hia-source-build')
    assert pin(seed)['sha256'] == 'd3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073'
    compiler = take(E / 'default-distribution/omitted/work-0/cold.native-cold/cold/qualification/base/B3.flat')
    assert pin(compiler)['sha256'] == 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
    assert seed.count(compiler) == 1
    selfhost = take(SOURCE / 'examples/hia_bootstrap/selfhost.hepta')
    packer = take(SOURCE / 'examples/hia_bootstrap/source_build_packer.hepta')
    programs, inspections = {}, {}
    for label, src in (
            ('old-03', SOURCE / 'examples/hia_bootstrap/source_worker_install_bind.hepta'),
            ('new-03', ROOT / 'examples/hia_bootstrap/source_worker_install_bind.hepta'),
            ('new-01', ROOT / 'examples/hia_bootstrap/source_worker_install_bind_v1.hepta')):
        policy = take(src)
        sources = dict(zip(('source_build_policy.hepta', 'selfhost.hepta', 'source_build_packer.hepta'),
                           (policy, selfhost, packer), strict=True))
        code, kit, stderr = call(label + '-compile', seed, 'build', _source_bundle(list(sources.values())))
        assert code == 0 and stderr == b'', (label, code)
        compiled = _compiled_sources(kit, sources)
        assert compiled['selfhost.hepta'] == compiler
        code, image, stderr = call(label + '-pack', seed, 'pack', kit)
        assert code == 0 and stderr == b''
        assert image.endswith(b''.join(compiled[name] for name in sources))
        inspections[label] = inspect_executable(image)
        path = OUT / (label + '.elf'); path.write_bytes(image); path.chmod(0o500)
        programs[label] = {'path': str(path), **pin(image), 'source_sha256': pin(policy)['sha256']}
        code, result, stderr = call(label + '-E-result', image, 'build', wire)
        assert code == 0 and stderr == b''
        if label == 'old-03':
            assert result == original_stdout
            try:
                public.install_receipt(result, package_pin)
            except RuntimeError:
                report['old_exact_stdout_refused_by_unchanged_R6_consumer'] = True
            else:
                raise AssertionError('original defective receipt unexpectedly admitted')
        else:
            value = public.install_receipt(result, package_pin)
            assert value == {**original, 'schema': tests.SCHEMA, 'installed': True, 'source_attested': True}
            assert value == tests.expected(parts)
            assert result[:len(original_stdout)-2] == original_stdout[:-2]
            report[label + '_actual_E_fields_unchanged_and_strict_consumer_passed'] = True
    report['programs'], report['executable_inspections'] = programs, inspections
    manifest = OUT / 'programs.json'
    manifest.write_text(json.dumps({'schema': 'hepta.hia.worker-install-result-programs.v1',
        'programs': {protocol: programs['new-' + protocol] for protocol in ('01', '03')}}, sort_keys=True) + '\n')
    os.environ[tests.NATIVE] = str(manifest)
    os.environ[tests.EVIDENCE] = str(OUT / 'native-test-calls')
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromModule(tests))
    (OUT / 'unittest.stdout').write_text(stream.getvalue())
    report['unittest'] = {'methods': result.testsRun, 'errors': len(result.errors),
        'failures': len(result.failures), 'passed': result.wasSuccessful(),
        'native_positive_cases': 8, 'native_refusal_cases': 2 * len(tests.refusals(tests.fixture()))}
    assert result.wasSuccessful(), stream.getvalue()
    consumer_refusals = 0
    valid = {**original, 'schema': tests.SCHEMA, 'installed': True, 'source_attested': True}
    changed = []
    for name in ('schema', 'installed', 'source_attested', 'package_sha256'):
        row = dict(valid); row.pop(name); changed.append(('missing-' + name, row))
    for name in ('installed', 'source_attested'):
        for value in (False, 1, 'true', None):
            changed.append((name + '-' + repr(value), {**valid, name: value}))
    changed += [('foreign-package', {**valid, 'package_sha256': '0' * 64}),
                ('foreign-schema', {**valid, 'schema': 'hepta.hia.native-worker-install.v0'})]
    for label, value in changed:
        try:
            public.install_receipt(json.dumps(value).encode(), package_pin)
        except RuntimeError:
            consumer_refusals += 1
        else:
            raise AssertionError(label)
    report['unchanged_runtime_consumer_refusals'] = consumer_refusals
    # The actual unchanged E owner must still refuse an incomplete attested
    # source tree before it can reach the result formatter. This is a negative
    # invocation with its own output path, never a repair/reinstallation of E.
    missing_source = OUT / 'missing-attested-source'; missing_source.mkdir(mode=0o700)
    installer = DEPOT / 'hia-worker-install'; take(installer)
    cold = E / 'default-distribution/omitted/work-0/cold.json'; take(cold)
    compiler_path = E / 'default-distribution/omitted/work-0/cold.native-cold/cold/qualification/base/B3.flat'
    argv = [str(installer), '--source', str(missing_source), '--output', str(OUT / 'refused-installation'),
        '--compiler', str(compiler_path), '--cold-report', str(cold),
        '--package', str(package_path), '--package-sha256', package_pin,
        '--timeout-seconds', '120']
    child = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'}, start_new_session=True)
    try:
        stdout, stderr = child.communicate(timeout=120)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL); child.communicate(timeout=3); raise
    (OUT / 'missing-source.stdout').write_bytes(stdout)
    (OUT / 'missing-source.stderr').write_bytes(stderr)
    report['unchanged_native_owner_missing_attested_source'] = {
        'argv': argv, 'returncode': child.returncode, 'stdout': pin(stdout), 'stderr': pin(stderr),
        'work_timeout_seconds': 120, 'cleanup_limit_seconds': 3,
        'output_is_original_E': False, 'child_reaped': True}
    assert child.returncode != 0 and stdout == stderr == b''
    public.installed_binding(INSTALL, base_config, catalog)
    unchanged()
    report['all_captured_inputs_unchanged'] = True
    report['status'] = 'PASS_COMPONENT_ONLY'
except BaseException as error:
    report['error'] = repr(error)
    report['traceback'] = traceback.format_exc()
    save()
    raise
save()
print(json.dumps({'status': report['status'], 'report': pin((OUT / 'REPORT.json').read_bytes()),
    'output': str(OUT), 'unittest': report['unittest'],
    'consumer_refusals': report['unchanged_runtime_consumer_refusals'],
    'native_calls': len(calls), 'parent_E_passed': False}, sort_keys=True))
