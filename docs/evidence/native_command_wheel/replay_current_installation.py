"""Qualify the actual current 319-member native command wheel.

The HIA transition owner changes only the source-qualified wheel dispatcher.
The HIA archive owner emits every ZIP byte. Python frames the immutable inputs,
checks the complete outputs independently, and runs the original CLI cases.
This gate does not replace the public Python import/object API.
"""
from pathlib import Path, PurePosixPath
import base64, csv, hashlib, io, json, os, signal, stat, struct
import subprocess, sys, tarfile, tempfile, time, traceback, zipfile

ORIGIN = Path('/home/qian-qi/hia-native-followthrough-20261126-620a')
RUN = Path('/home/qian-qi/hia-native-final-run24-620a')
SOURCE = RUN/'candidate-workspace'
ARCHIVE = Path('/home/qian-qi/hia-native-wheel-source-63dc-v3.tar.xz')
DISPATCH = Path('/home/qian-qi/hia-native-wheel-dispatch-current-63dc-v3')
OUT = Path('/home/qian-qi/hia-native-command-wheel-current-63dc-v3')
PACKAGE = RUN/'ordinary/release/store.hiapack'
COMPILER = RUN/'cold/run/qualification/base/B3.flat'
COLD = RUN/'cold/run/final-cold.json'
PREFIX = 'hia_core-0.3.0.data/scripts/'
DIST = 'hia_core-0.3.0.dist-info/'
META = b'Metadata-Version: 2.1\nName: hia-core\nVersion: 0.3.0\nSummary: HIA Core\nRequires-Python: >=3.11\n\n'
WHEEL = b'Wheel-Version: 1.0\nGenerator: hepta.hia.native-wheel.v1\nRoot-Is-Purelib: false\nTag: py3-none-linux_x86_64\n'
PIN_ARCHIVE = {'bytes': 463372, 'sha256': 'e2f006df039510f0d913a9eda5fe554d6e607130dbc2b8072a56ef688fb0c4f0'}
PIN_MANIFEST = '59bbd850cf9dbb1c9a2924f264073377b182a1ed162a57019b9aff1e8bbcc74f'
PIN_PACKAGE = {'bytes': 255824166, 'sha256': '00d31b945bb70eaf1ab4bddcb69c221acf9985263a0e384049514f255b1d8132'}
PIN_COMPILER = {'bytes': 641344, 'sha256': 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'}
PIN_COLD = {'bytes': 227232, 'sha256': '0f49dd02f0de8db887ce038e0c01c9c576c9e0a9a18f15dff39bd185c9d37e3f'}
PIN_OLD_DISPATCH = {'bytes': 1581800, 'sha256': '78383a022405c3b41871a9a54dd0e429b0c94b74de3a098dea88379b5bb7061f'}
PIN_NEW_DISPATCH = {'bytes': 1582104, 'sha256': 'f6f3cc2b36ba5ea1afd1e7df538260171607d2648ceb0a166185322398d34fce'}
PIN_DISPATCH_REPORT = {'bytes': 294093, 'sha256': '4c8f5f12df1854b1c01847e8cc203bd8c8dc85836f0d1cc12df541743ff3fe9a'}
PIN_DISPATCH_CONTROLLER = {'bytes': 2363, 'sha256': '143879ea5cae2b0affe49d329bcecc119de387916e2927503e5f9e534d118283'}

def pin(path):
    h = hashlib.sha256(); size = 0
    with path.open('rb') as stream:
        while part := stream.read(1048576): h.update(part); size += len(part)
    return {'bytes': size, 'sha256': h.hexdigest()}

def identity(path):
    s = path.stat()
    return {'dev': s.st_dev, 'ino': s.st_ino, 'nlink': s.st_nlink,
            'mode': s.st_mode, 'uid': s.st_uid, 'gid': s.st_gid,
            'mtime_ns': s.st_mtime_ns, 'ctime_ns': s.st_ctime_ns, **pin(path)}

def owners():
    rows = []
    words = (b'hia-native-final-run', b'hia-run24-public11', b'hia-run24-verify-fd-diagnostic',
             b'hia-native-command-wheel-current', b'qualify-native-wheel-dispatch',
             b'qualify-current-native-command-wheel', b'qualify_hia_cold',
             b'qualify_hia_strict_native', b'hia-wheel-release', b'hia-wheel-pack')
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name) in (os.getpid(), os.getppid()): continue
        try:
            args = (proc/'cmdline').read_bytes().split(b'\0')
            if any(len(arg) < 4096 and any(word in arg for word in words) for arg in args):
                rows.append({'pid': int(proc.name),
                             'start_ticks': (proc/'stat').read_text().rsplit(')', 1)[1].split()[19],
                             'argv': [arg.decode(errors='replace') for arg in args if arg]})
        except (FileNotFoundError, PermissionError): pass
    return rows

report = {'schema': 'hepta.current-native-command-wheel-qualification.v2', 'passed': False,
          'scope': 'complete 319-member current native command wheel with the existing HIA wheel layout',
          'origin_commit': '9cd831f8d79410059ebf5cfe2821fcaa4a1e538b',
          'native_source_snapshot': str(SOURCE), 'whole_native_delivery_qualified': False,
          'old_python_import_library_retired': False, 'default_backend_changed': False,
          'original_python_api_replacement_qualified': False, 'phase': 'preflight'}
started = time.monotonic_ns()
owned_output = False

def save():
    pending = OUT/'report.pending'
    with pending.open('w') as stream:
        json.dump(report, stream, indent=2, sort_keys=True); stream.write('\n')
        stream.flush(); os.fsync(stream.fileno())
    os.replace(pending, OUT/'report.json')

def captured(label, command, *, env=None, cwd=OUT, timeout=60, stdin=None, stdout_path=None):
    row = {'command': [str(value) for value in command], 'timeout_seconds': timeout}
    report[label] = row; save(); clock = time.monotonic_ns(); child = None
    out = stdout_path or OUT/(label+'.stdout'); err = OUT/(label+'.stderr')
    try:
        with out.open('xb') as stdout, err.open('xb') as stderr:
            child = subprocess.Popen(row['command'], stdin=stdin, stdout=stdout, stderr=stderr,
                                     env=env, cwd=cwd, start_new_session=True)
            row['pid'] = child.pid; save()
            try: child.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                row['timed_out'] = True
                os.killpg(child.pid, signal.SIGTERM)
                try: child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL); child.wait()
                raise
    finally:
        row.update(wall_ns=time.monotonic_ns()-clock,
                   returncode=child.returncode if child else None,
                   child_reaped=child is not None and child.returncode is not None)
        if out.exists(): row['stdout'] = pin(out)
        if err.exists(): row['stderr'] = pin(err)
        save()
    return row

def check_native_trace(label):
    path = OUT/(label+'.trace'); text = path.read_text()
    assert text.count(' execve(') == 1 and 'execveat(' not in text
    assert not any(word in text for word in (' clone(', ' clone3(', ' fork(', ' vfork('))
    assert 'PROT_WRITE|PROT_EXEC' not in text and 'PROT_EXEC|PROT_WRITE' not in text
    report[label+'_trace'] = pin(path); save()

class Utf8ZipInfo(zipfile.ZipInfo):
    def _encodeFilenameFlags(self): return self.filename.encode('utf8'), self.flag_bits | 0x800

def zip_info(name, mode):
    value = Utf8ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    value.create_system = 3; value.create_version = value.extract_version = 20
    value.external_attr = (stat.S_IFREG | mode) << 16
    return value

def main():
    global owned_output
    os.umask(0o077)
    assert sys.version_info[:3] == (3, 14, 4)
    assert pin(Path(sys.executable)) == {'bytes': 7477160, 'sha256': '52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41'}
    assert subprocess.check_output(['/usr/bin/git', '-C', str(ORIGIN), 'rev-parse', 'HEAD'], text=True).strip() == report['origin_commit']
    pre = owners(); assert not pre, pre
    OUT.mkdir(mode=0o700, exist_ok=False)
    owned_output = True
    report['owner_preflight'] = pre; save()
    inputs = {ARCHIVE: PIN_ARCHIVE, PACKAGE: PIN_PACKAGE, COMPILER: PIN_COMPILER, COLD: PIN_COLD,
              DISPATCH/'build/hia-wheel': PIN_NEW_DISPATCH,
              DISPATCH/'build/hia-ordinary-rebuilt': PIN_OLD_DISPATCH,
              DISPATCH/'build/report.json': PIN_DISPATCH_REPORT,
              DISPATCH/'controller.json': PIN_DISPATCH_CONTROLLER}
    for path, expected in inputs.items(): assert pin(path) == expected, str(path)
    fixed = {str(path): identity(path) for path in inputs}
    report['input_identities'] = fixed
    space = os.statvfs(OUT); free = space.f_bavail*space.f_frsize
    report['free_bytes_before'] = free; assert free >= 2*(1<<30), free
    dispatcher = json.loads((DISPATCH/'build/report.json').read_bytes())
    control = json.loads((DISPATCH/'controller.json').read_bytes())
    assert control['passed'] and control['returncode'] == 0 and control['child_reaped'] and control['owners_after'] == []
    assert control['build_report'] == PIN_DISPATCH_REPORT
    for key in ('passed', 'exact_native_v2_cold_admitted', 'original_180_plus_3_gate_unchanged',
                'source_seed_reproduces_current_B3', 'ordinary_reproduced_equal',
                'only_dispatcher_changed', 'original_source_and_release_unchanged'):
        assert dispatcher[key] is True, key
    assert dispatcher['negative_admission_controls'] == 2 and len(dispatcher['calls']) == 32
    assert dispatcher['ordinary_dispatch'] == PIN_OLD_DISPATCH and dispatcher['wheel_dispatch'] == PIN_NEW_DISPATCH
    native_sources = dispatcher['source_manifest']; assert len(native_sources) == 1617
    for path, sha in native_sources.items():
        assert not path.endswith('.py') and pin(SOURCE/path)['sha256'] == sha, path
    report['dispatcher_source_and_actual_cold_admission_verified'] = True
    retained = OUT/'retained'; retained.mkdir(mode=0o700)
    with tarfile.open(ARCHIVE, 'r:xz') as archive:
        raw = archive.extractfile('manifest.json').read()
        assert hashlib.sha256(raw).hexdigest() == PIN_MANIFEST
        manifest = json.loads(raw)
        assert len(manifest['files']) == 949 and len(archive.getmembers()) == len(manifest['files'])+1
        names = [row['path'] for row in manifest['files']]; assert len(set(names)) == len(names)
        assert set(archive.getnames()) == {'manifest.json', *('payload/'+name for name in names)}
        for row in manifest['files']:
            relative = PurePosixPath(row['path'])
            assert not relative.is_absolute() and '..' not in relative.parts
            item = archive.getmember('payload/'+row['path'])
            assert item.isfile() and item.mode == row['mode']
            body = archive.extractfile(item).read()
            assert len(body) == row['bytes'] and hashlib.sha256(body).hexdigest() == row['sha256']
            path = retained/row['path']; path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with path.open('xb') as stream: stream.write(body)
            path.chmod(item.mode)
    report['retained_members_verified'] = len(manifest['files'])
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith(('HEPTA_HIA_', 'HIA_LOCAL_MCP_', 'HIA_TRANSPORT_'))
                   and key not in ('PYTHONHOME', 'PYTHONPATH')}
    environment.update(PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=str(retained)+':'+str(SOURCE))
    report['phase'] = 'native-build'; save()
    result = captured('build-transition', [sys.executable, '-B', retained/'tools/qualify_native_wheel_release_build.py',
                      '--root', retained, '--compiler', COMPILER, '--compiler-sha', PIN_COMPILER['sha256'],
                      '--output', OUT/'build-transition'], env=environment)
    assert result['returncode'] == 0
    transition = OUT/'build-transition/hia-wheel-release'
    assert pin(transition) == {'bytes': 94337, 'sha256': 'aee2debbb625bca6450e2bdab7aa559730b81d1411a1bd789fb4fecaeb6bb986'}
    report['transition_build_report'] = pin(OUT/'build-transition/report.json')
    result = captured('build-archive', [sys.executable, '-B', retained/'tools/qualify_native_wheel_build.py',
                      '--root', retained, '--compiler', COMPILER, '--compiler-sha256', PIN_COMPILER['sha256'],
                      '--output', OUT/'build-archive'], env=environment)
    assert result['returncode'] == 0
    packer = OUT/'build-archive/hia-wheel-pack'
    assert pin(packer) == {'bytes': 142404, 'sha256': '4fd8bb57d3f31c24dc45267c8d178ff0d889a7bf744497dfd84674ce251dcb29'}
    report['archive_build_report'] = pin(OUT/'build-archive/build.json')
    for row in manifest['files']:
        assert pin(retained/row['path']) == {key: row[key] for key in ('bytes', 'sha256')}, row['path']
    report['phase'] = 'native-release-transition'; save()
    native_package = OUT/'wheel-profile.hiapack'
    # This is only the wire frame. The HIA owner validates and emits the package.
    header = struct.pack('<8sQQQ', b'HIANDP01', 1, PIN_PACKAGE['bytes'], PIN_NEW_DISPATCH['bytes'])
    header += b''.join(bytes.fromhex(p['sha256']) for p in (PIN_PACKAGE, PIN_OLD_DISPATCH, PIN_NEW_DISPATCH))
    assert len(header) == 128
    with tempfile.TemporaryFile(dir=OUT) as request:
        h = hashlib.sha256(); length = 0
        def emit(body):
            nonlocal length
            request.write(body); h.update(body); length += len(body)
        emit(header)
        for path in (PACKAGE, DISPATCH/'build/hia-wheel'):
            with path.open('rb') as stream:
                while body := stream.read(1048576): emit(body)
        request.flush(); request.seek(0)
        report['transition_request'] = {'bytes': length, 'sha256': h.hexdigest(),
            'header_hex': header.hex(), 'body_recipe': [str(PACKAGE), str(DISPATCH/'build/hia-wheel')],
            'recipe_inputs': [PIN_PACKAGE, PIN_NEW_DISPATCH]}; save()
        result = captured('native-transition', ['/usr/bin/strace', '-f', '-qq', '-s', '512', '-e', 'trace=all',
                          '-o', OUT/'native-transition.trace', transition], env={'PATH': ''}, stdin=request,
                          stdout_path=native_package)
    assert result['returncode'] == 0 and result['stderr']['bytes'] == 0
    check_native_trace('native-transition')
    package_pin = pin(native_package); assert package_pin['bytes'] == 255824470
    entries = []; changed = []; new_hia = (DISPATCH/'build/hia-wheel').read_bytes()
    with PACKAGE.open('rb') as old, native_package.open('rb') as current:
        assert old.read(24) == current.read(24) == struct.pack('<8sQQ', b'HIAREL02', 319, 0)
        for _ in range(319):
            n, mode, size = struct.unpack('<QQQ', old.read(24)); name = old.read(n)
            body = old.read(size); assert len(body) == size
            if name == b'hia':
                assert {'bytes': size, 'sha256': hashlib.sha256(body).hexdigest()} == PIN_OLD_DISPATCH
                wanted = new_hia; changed.append(name.decode())
            else: wanted = body
            assert current.read(24) == struct.pack('<QQQ', n, mode, len(wanted))
            assert current.read(n) == name and current.read(len(wanted)) == wanted
            entries.append({'name': name.decode('ascii'), 'mode': mode, 'bytes': len(wanted),
                            'sha256': hashlib.sha256(wanted).hexdigest()})
        assert old.read() == current.read() == b'' and changed == ['hia']
    assert [row['name'] for row in entries] == sorted(row['name'] for row in entries)
    report.update(native_release_package=package_pin, independently_equal_complete_release=True,
                  only_changed_member=changed, unchanged_members=318, members=entries, phase='native-wheel-archive'); save()
    wheel = OUT/'hia_core-0.3.0-py3-none-linux_x86_64.whl'
    with native_package.open('rb') as stream:
        result = captured('native-pack', ['/usr/bin/strace', '-f', '-qq', '-s', '512', '-e', 'trace=all',
                          '-o', OUT/'native-pack.trace', packer, '--package-sha256', package_pin['sha256']],
                          env={'PATH': ''}, stdin=stream, stdout_path=wheel)
    assert result['returncode'] == 0 and result['stderr']['bytes'] == 0
    check_native_trace('native-pack')
    records = io.StringIO(newline=''); writer = csv.writer(records, lineterminator='\n')
    def record(name, body):
        writer.writerow([name, 'sha256='+base64.urlsafe_b64encode(hashlib.sha256(body).digest()).rstrip(b'=').decode(), str(len(body))])
    with tempfile.TemporaryFile(dir=OUT) as reference:
        with zipfile.ZipFile(reference, 'w', compression=zipfile.ZIP_STORED, allowZip64=False) as archive, native_package.open('rb') as stream:
            assert stream.read(24) == struct.pack('<8sQQ', b'HIAREL02', 319, 0)
            for member in entries:
                n, mode, size = struct.unpack('<QQQ', stream.read(24)); name = stream.read(n).decode('ascii'); body = stream.read(size)
                assert name == member['name'] and mode in (0o400, 0o500) and len(body) == size
                assert not name.endswith(('.py', '.pyc', '.pyo', '.pth'))
                archive.writestr(zip_info(PREFIX+name, mode), body); record(PREFIX+name, body)
            assert stream.read() == b''
            provenance = json.dumps({'schema': 'hepta.hia.native-wheel-package.v1', 'package_sha256': package_pin['sha256'],
                                    'package_bytes': package_pin['bytes'], 'member_count': 319}, separators=(',', ':')).encode()+b'\n'
            for name, body in [('METADATA', META), ('WHEEL', WHEEL), ('native-package.json', provenance)]:
                archive.writestr(zip_info(DIST+name, 0o400), body); record(DIST+name, body)
            writer.writerow([DIST+'RECORD', '', '']); archive.writestr(zip_info(DIST+'RECORD', 0o400), records.getvalue().encode())
        reference.seek(0); h = hashlib.sha256(); length = 0
        with wheel.open('rb') as actual:
            while wanted := reference.read(1048576):
                assert actual.read(len(wanted)) == wanted, 'native ZIP differs from complete independent reference'
                h.update(wanted); length += len(wanted)
            assert actual.read() == b''
        report['independent_zip_reference'] = {'bytes': length, 'sha256': h.hexdigest(), 'full_bytes_equal': True}
    report['phase'] = 'pip-install'; save()
    installed = OUT/'installed'
    result = captured('pip', [sys.executable, '-B', '-m', 'pip', 'install', '--no-deps', '--no-index',
                      '--no-compile', '--target', installed, wheel], env=environment)
    assert result['returncode'] == 0
    report['installed_members'] = []
    for member in entries:
        path = installed/'bin'/member['name']; actual = pin(path)
        assert actual == {key: member[key] for key in ('bytes', 'sha256')}
        report['installed_members'].append({'path': str(path.relative_to(installed)), **actual, 'mode': path.stat().st_mode & 0o777})
    assert not any(path.suffix in ('.py', '.pyc', '.pyo', '.pth') for path in installed.rglob('*') if path.is_file())
    profile = json.loads((RUN/'installation/installed-worker/worker.json').read_bytes())
    original = RUN/'installation/installed-worker'/profile['release_path']/'hia'
    candidate = installed/'bin/hia'
    assert pin(original) == PIN_OLD_DISPATCH and pin(candidate) == PIN_NEW_DISPATCH
    sample = retained/'examples/hia_bootstrap/native_wheel_request.hepta'
    cases = [('help', ['--help']), ('version', ['--version']), ('capabilities', ['capabilities']),
             ('catalog', ['catalog']), ('bad-command', ['missing-action']),
             ('check-assembly', ['check-assembly', str(sample)]), ('import-assembly', ['import-assembly', str(sample)])]
    report.update(phase='installed-cli', cli=[]); save()
    for name, args in cases:
        rows = []
        for label, binary in [('original', original), ('installed', candidate)]:
            tag = 'cli-'+name+'-'+label
            rows.append(captured(tag, ['/usr/bin/strace', '-f', '-qq', '-s', '512', '-e', 'trace=execve,execveat',
                                 '-o', OUT/(tag+'.trace'), binary, *args], env={'PATH': ''}))
        equal = all(rows[0][key] == rows[1][key] for key in ('returncode', 'stdout', 'stderr'))
        report['cli'].append({'name': name, 'equal': equal, 'original': rows[0], 'installed': rows[1]}); save()
        assert equal, (name, rows)
        if name != 'bad-command': assert rows[0]['returncode'] == 0, (name, rows)
    for path, before in fixed.items(): assert identity(Path(path)) == before, path
    for path, sha in native_sources.items(): assert pin(SOURCE/path)['sha256'] == sha, path
    for row in manifest['files']:
        assert pin(retained/row['path']) == {key: row[key] for key in ('bytes', 'sha256')}, row['path']
    after = owners(); assert not after, after
    report.update(passed=True, phase='completed', source_package_unchanged=True,
                  all_319_installed_bytes_equal=True, no_python_module=True,
                  all_1617_native_inputs_unchanged=True, owners_after=after)

try:
    main()
except BaseException:
    report['error'] = traceback.format_exc(); raise
finally:
    report['wall_ns'] = time.monotonic_ns()-started
    report['owners_after'] = owners()
    if owned_output: save()
    print(json.dumps({'report': str(OUT/'report.json'), 'passed': report['passed'],
                      'phase': report['phase'], 'wall_ns': report['wall_ns'],
                      'report_pin': pin(OUT/'report.json') if owned_output and (OUT/'report.json').is_file() else None,
                      'owners': report['owners_after']}), flush=True)
