"""Observe one ordinary Worker installation from the exact b0 native release.

The original native installer, package, cold report and source admission remain
the production path.  This observer makes no SSH request, patches no installed
file, and does not claim the separate real Rust/MCP or Agent qualification.
"""
from pathlib import Path
from hashlib import sha1, sha256
import ctypes
import json
import os
import signal
import stat
import subprocess
import sys
import time
import traceback

TASK = Path('/home/qq/HeptaRuntimeTasks/hia-worker-alias-final-b0dd-20261203-b1359-v1')
SOURCE = TASK / 'hepta'
OUT = TASK / 'worker-install-v2'
HEAD = 'b0dd70ffeb9faf3190257f13b1ecac966e357c10'
TREE = '8039ff62c9faa32389578313c3dedf38d4759100'
RUNTIME_HEAD = '7fb905c5446d693ec89c00ef1dd31796af6e3357'
PACKAGE_PIN = {'bytes': 314619862, 'sha256': '6e2de272b8e64dd40e4884652ff5dfe1aab5d85a75faad6ed3bb5e4ab5a7c848'}
OLD_TASK = '/home/qq/HeptaRuntimeTasks/hia-common-native-final-91bb-20261203-b1359-v1'
TEMPLATE = Path(OLD_TASK) / 'worker-install-v1/private/input-runtime-config.json'
TEMPLATE_SHA = '40da7dc83845237b940b86cf75f5f9bf9195775826ec025fa11555c6b9dcbc11'
READER_SHA = 'bdbe61b7f7a5c427d0cef140582a9e6c04b857031909d3086d4fe6757301abec'
READER_BLOB = '75923cb00c543307dc090f1e620f9069ee984e0c'
started = time.monotonic()
os.umask(0o077)
sys.dont_write_bytecode = True
OUT.mkdir(mode=0o700)
private = OUT / 'private'
private.mkdir(mode=0o700)
inputs = private / 'inputs'
inputs.mkdir(mode=0o700)
installation = private / 'native-installation'
libc = ctypes.CDLL(None, use_errno=True)
assert libc.prctl(36, 1, 0, 0, 0) == 0
git_env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
               PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(TASK / 'tmp'))
for key in ('PYTHONPATH', 'PYTHONHOME'):
    git_env.pop(key, None)
report = {
    'schema': 'hepta.hia.worker-alias-final-native-install-observation.v2',
    'passed': False, 'source_head': HEAD, 'source_tree': TREE,
    'runtime_reader_source': RUNTIME_HEAD,
    'scope': 'ordinary native Worker installation from one exact complete native release',
    'real_ssh_qualified': False, 'real_rust_mcp_qualified': False,
    'all_eleven_mcp_qualified': False, 'fresh_agent_qualified': False,
    'native_work_seconds': 3600, 'native_cleanup_seconds': 3,
    'original_install_observer_seconds': 3630,
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def save():
    raw = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
    with (OUT / 'RESULT.json').open('wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def physical():
    def git(*args):
        return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', *args],
                                       cwd=SOURCE, env=git_env)
    assert git('rev-parse', 'HEAD').decode().strip() == HEAD
    assert git('rev-parse', 'HEAD^{tree}').decode().strip() == TREE
    count, extent, digest = 0, 0, sha256()
    for record in git('ls-tree', '-rz', '--full-tree', 'HEAD').split(b'\0'):
        if not record:
            continue
        metadata, name = record.split(b'\t')
        mode, kind, expected = metadata.split()
        path = SOURCE / os.fsdecode(name)
        before = path.lstat()
        assert kind == b'blob' and mode in (b'100644', b'100755')
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
        assert stat.S_IMODE(before.st_mode) == (0o755 if mode == b'100755' else 0o644)
        raw = path.read_bytes()
        after = path.lstat()
        stamp = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
                               value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
        assert stamp(before) == stamp(after)
        assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest().encode() == expected
        count += 1
        extent += len(raw)
        digest.update(record + b'\0')
    assert git('status', '--porcelain=v1', '--untracked-files=no') == b''
    assert count == 8642 and extent == 563769335
    return {'files': count, 'bytes': extent, 'full_ls_tree_sha256': digest.hexdigest()}


def reap():
    deadline, rows = time.monotonic() + 3, []
    while True:
        try:
            pid, status = os.waitpid(-1, os.WNOHANG)
            if pid:
                rows.append([pid, status])
                continue
        except ChildProcessError:
            return {'complete': True, 'terminal': 'ECHILD', 'reaped': rows}
        if time.monotonic() >= deadline:
            return {'complete': False, 'terminal': 'children-remain', 'reaped': rows}
        time.sleep(0.02)


try:
    payload = json.load(sys.stdin)
    assert set(payload) == {'runtime_public_reader'}
    reader_raw = payload['runtime_public_reader'].encode()
    assert len(reader_raw) == 47169 and sha256(reader_raw).hexdigest() == READER_SHA
    assert sha1(b'blob ' + str(len(reader_raw)).encode() + b'\0' + reader_raw).hexdigest() == READER_BLOB
    reader_path = OUT / 'hia_installed_public_jobs_integration.py'
    reader_path.write_bytes(reader_raw)
    public = {'__name__': 'retained_public_native_install_reader', '__file__': str(reader_path)}
    exec(compile(reader_raw, str(reader_path), 'exec'), public)
    ordinary = public['ordinary']
    strict_json = public['strict_json']
    report['runtime_public_reader'] = dict(pin(reader_raw), git_blob=READER_BLOB,
        path='tests/hia_installed_public_jobs_integration.py')
    report['source_before'] = physical()
    sys.path.insert(0, str(SOURCE))
    from tools.hia_native_cold_chain import collection_members, regular, COLLECTION_LIMIT
    from tools.build_hia_json_preflight import admit_cold_build
    from tools.generate_hia_worker_install_mcp_profile import RELEASE_ALIASES, selection_fields
    chain_path = TASK / 'chain-v1/qualification.json'
    chain_raw = ordinary(chain_path, 1 << 20)
    chain = strict_json(chain_raw)
    outer_raw = ordinary(TASK / 'full-chain-observer-v1/SUMMARY.json', 1 << 20)
    outer = strict_json(outer_raw)
    assert outer['passed'] and outer['source_unchanged'] and outer['head'] == HEAD and outer['tree'] == TREE
    assert chain['passed'] and chain['whole_cold_qualified'] and chain['source_head'] == HEAD
    assert chain['installed_whole_source_rebuild_passed'] and chain['source_pins_preserved']
    report['complete_native_chain'] = pin(chain_raw)
    report['complete_native_chain_observer'] = pin(outer_raw)
    package = TASK / 'chain-v1/release/store.hiapack'
    package_raw = regular(package, COLLECTION_LIMIT, single_link=False, mode=0o400)
    package_pin = pin(package_raw)
    assert package_pin == PACKAGE_PIN
    assert all(chain['ordinary_release'][key] == value for key, value in package_pin.items())
    members, collection = collection_members(package_raw, package_pin['sha256'])
    rebuilt = TASK / 'chain-v1/installed-rebuild/store.hiapack'
    assert regular(rebuilt, COLLECTION_LIMIT, single_link=False, mode=0o400) == package_raw
    depot = TASK / 'chain-v1/depot' / package_pin['sha256']
    assert Path(chain['installation']['root']) == depot
    assert {path.name for path in depot.iterdir()} == set(members)
    for name, member in members.items():
        observed = regular(depot / name, 268435456, mode=member['mode'])
        assert observed == package_raw[member['offset']:member['offset'] + member['bytes']], name
    report['package'] = dict(path=str(package), **package_pin, files=len(members), collection=collection)
    report['installed_source_rebuild_full_bytes_equal'] = True
    report['all_depot_members_full_bytes_modes_equal'] = True
    installer = depot / 'hia-worker-install'
    installer_raw = ordinary(installer, 64 << 20, mode=0o500)
    assert installer_raw[:7] == b'\x7fELF\x02\x01\x01'
    cold_path = TASK / 'chain-v1/cold/final-cold.json'
    cold_raw = ordinary(cold_path, 64 << 20)
    assert pin(cold_raw) == {key: chain['cold'][key] for key in ('bytes', 'sha256')}
    compiler = TASK / 'chain-v1/cold/qualification/base/B3.flat'
    compiler_raw = ordinary(compiler, 1 << 20)
    assert sha256(compiler_raw).hexdigest() == 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
    # The normal native chain already records exact physical generation paths.
    # Use the same complete production admission called by read_cold_build_inputs,
    # without manufacturing its optional authoring location-index sidecar.
    admitted_sources = admit_cold_build(compiler_raw, cold_raw)
    assert len(admitted_sources) == 1898
    assert admitted_sources == strict_json(cold_raw)['source_manifest']
    generations = []
    for name in ('B1', 'B2', 'B3'):
        path = compiler.with_name(name + '.flat')
        raw = ordinary(path, 1 << 20)
        assert raw == compiler_raw and pin(raw) == chain['generations'][name]
        generations.append((path, raw))
    report['native_cold_admission'] = {
        'entry': 'tools.build_hia_json_preflight.admit_cold_build',
        'complete_original_gate': True, 'native_sources': len(admitted_sources),
        'generation_paths': [str(path) for path, raw in generations],
        'physical_generations_equal': True, 'location_index_manufactured': False}
    report['installer'] = dict(path=str(installer), **pin(installer_raw))
    report['compiler'] = dict(path=str(compiler), **pin(compiler_raw))
    report['cold'] = dict(path=str(cold_path), **pin(ordinary(cold_path, 64 << 20)))
    template = ordinary(TEMPLATE, 65536, mode=0o600)
    assert len(template) == 2307 and sha256(template).hexdigest() == TEMPLATE_SHA
    assert OLD_TASK.encode() in template and str(TASK).encode() not in template
    old_install = (OLD_TASK + '/worker-install-v1').encode()
    assert old_install in template
    base_raw = template.replace(old_install, str(OUT).encode())
    base_raw = base_raw.replace(OLD_TASK.encode(), str(TASK).encode())
    inverse = base_raw.replace(str(OUT).encode(), old_install)
    assert inverse.replace(str(TASK).encode(), OLD_TASK.encode()) == template
    base = strict_json(base_raw)
    assert base['hia_worker']['working_directory'] == str(installation)
    assert base['hia_worker']['artifact_roots'] == [str(inputs)]
    base_path = private / 'input-runtime-config.json'
    with base_path.open('xb') as stream:
        stream.write(base_raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert ordinary(base_path, 65536, mode=0o600) == base_raw
    report['input_config'] = dict(pin(base_raw), template=pin(template),
        exact_path_relocation_inverse=True, synthetic_host_for_installation_only=True)
    assert not installation.exists()
    native_env = {'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'}
    trace = OUT / 'native-worker-install.exec.trace'
    command = ['/usr/bin/strace', '-f', '-qq', '-s', '4096', '-e', 'trace=execve,execveat',
        '-o', str(trace), str(installer), '--source', str(SOURCE), '--output', str(installation),
        '--compiler', str(compiler), '--cold-report', str(cold_path), '--package', str(package),
        '--package-sha256', package_pin['sha256'], '--runtime-config', str(base_path),
        '--artifact-root', str(inputs), '--timeout-seconds', '3600']
    report['command'] = command
    save()
    print('FINAL_B0_NATIVE_WORKER_INSTALL_BEGIN', flush=True)
    beginning = time.monotonic_ns()
    with (OUT / 'native-worker-install.stdout').open('xb') as stdout, \
            (OUT / 'native-worker-install.stderr').open('xb') as stderr:
        child = subprocess.Popen(command, cwd=SOURCE, env=native_env, stdout=stdout,
                                 stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=3630)
        except subprocess.TimeoutExpired:
            report['observer_timeout'] = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
            raise
    cleanup = reap()
    stdout_raw = ordinary(OUT / 'native-worker-install.stdout', 64 << 20)
    stderr_raw = ordinary(OUT / 'native-worker-install.stderr', 64 << 20)
    report['native_result'] = {'exit_code': code, 'elapsed_ns': time.monotonic_ns() - beginning,
        'stdout': pin(stdout_raw), 'stderr': pin(stderr_raw), 'cleanup': cleanup}
    save()
    print('FINAL_B0_NATIVE_WORKER_INSTALL_TERMINAL', json.dumps(report['native_result']), flush=True)
    assert code == 0 and stderr_raw == b'' and cleanup['complete']
    report['installation_receipt'] = public['install_receipt'](stdout_raw, package_pin['sha256'])
    report['installation_trace'] = public['trace_native_install'](trace, installer)
    catalog = ordinary(SOURCE / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json', 1 << 20)
    assert sha256(catalog).hexdigest() == 'bc2f7371ba118e25a99b76f4cd81ac99417e061ab4cf21c75f51ebc13efd7b26'
    config_path, config, manifest_path, binding = public['installed_binding'](installation, base, catalog)
    report['installed_binding'] = binding
    report['installed_config'] = str(config_path)
    report['controller_manifest'] = str(manifest_path)
    worker = config['hia_worker']
    identity_command = [str(installation / 'hia-agent-worker'), '-B', '-E', '-s', '-m',
        'hepta.hia_agent_worker', '--installation-manifest', '--native-helpers-manifest',
        str(installation / 'worker.json'), '--expected-native-helpers-sha256',
        worker['native_helpers_sha256']]
    with (OUT / 'installed-worker-identity.stdout').open('xb') as identity_stdout, \
            (OUT / 'installed-worker-identity.stderr').open('xb') as identity_stderr:
        identity_started = time.monotonic_ns()
        identity_child = subprocess.Popen(identity_command, cwd=installation, env={'PATH': ''},
            stdout=identity_stdout, stderr=identity_stderr, start_new_session=True)
        try:
            identity_code = identity_child.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(identity_child.pid, signal.SIGTERM)
            try:
                identity_child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(identity_child.pid, signal.SIGKILL)
                identity_child.wait()
            raise
    identity_raw = ordinary(OUT / 'installed-worker-identity.stdout', 1 << 20)
    identity_error = ordinary(OUT / 'installed-worker-identity.stderr', 1 << 20)
    identity_cleanup = reap()
    identity_fields = ('worker_sha256', 'backend_sha256', 'catalog_sha256', 'native_helpers_sha256')
    report['installed_worker_identity_query'] = {
        'argv': identity_command, 'exit_code': identity_code,
        'elapsed_ns': time.monotonic_ns() - identity_started,
        'stdout': pin(identity_raw), 'stderr': pin(identity_error), 'cleanup': identity_cleanup}
    save()
    assert identity_code == 0 and identity_error == b'' and identity_cleanup['complete']
    assert strict_json(identity_raw) == {key: worker[key] for key in identity_fields}
    controller = Path(binding['controller_directory'])
    for name, expected in binding['roles'].items():
        assert name in members and expected == {key: members[name][key] for key in ('bytes', 'sha256')}
        assert ordinary(controller / name, public['ROLE_LIMITS'].get(name, 1 << 20)) == package_raw[
            members[name]['offset']:members[name]['offset'] + members[name]['bytes']]
    report['nineteen_roles_equal_same_package_full_bytes'] = True
    aliases = {}
    for retained, destination, mode in RELEASE_ALIASES:
        row = members[retained]
        raw = ordinary(installation / destination, 64 << 20, mode=mode)
        assert raw == package_raw[row['offset']:row['offset'] + row['bytes']]
        aliases[destination] = sha256(raw).hexdigest()
    selection_raw = ordinary(installation / 'native-mcp-profile.json', 64 << 20, mode=0o400)
    assert strict_json(selection_raw) == dict(selection_fields(), files=aliases)
    report['four_retained_release_aliases'] = aliases
    report['native_mcp_selection'] = pin(selection_raw)
    assert ordinary(cold_path, 64 << 20) == cold_raw
    assert all(ordinary(path, 1 << 20) == raw for path, raw in generations)
    assert ordinary(installer, 64 << 20, mode=0o500) == installer_raw
    assert regular(package, COLLECTION_LIMIT, single_link=False, mode=0o400) == package_raw
    assert ordinary(base_path, 65536, mode=0o600) == base_raw
    assert ordinary(reader_path, 65536) == reader_raw
    assert ordinary(TEMPLATE, 65536, mode=0o600) == template
    assert physical() == report['source_before']
    report.update(passed=True, complete_native_worker_installation_qualified=True,
                  source_unchanged=True, original_inputs_unchanged=True,
                  elapsed_seconds=time.monotonic() - started)
    save()
    print('FINAL_B0_NATIVE_WORKER_INSTALL_PASS', json.dumps({
        'source_head': HEAD, 'package_sha256': package_pin['sha256'],
        'elapsed_seconds': report['elapsed_seconds'], 'roles': len(binding['roles'])}), flush=True)
except BaseException:
    report['error'] = traceback.format_exc()
    report['elapsed_seconds'] = time.monotonic() - started
    try:
        report['source_unchanged'] = physical() == report.get('source_before')
    except BaseException:
        report['source_terminal_error'] = traceback.format_exc()
    report['terminal_cleanup'] = reap()
    save()
    raise
