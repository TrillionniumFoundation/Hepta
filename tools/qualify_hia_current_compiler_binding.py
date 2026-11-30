"""Compare every registered op2/op3 captured source with both real compilers.

Each complete source is compiled twice by the exact predecessor and twice by
the exact current native image, with an empty PATH and the original per-call
120-second bound. This does not qualify generated-source compilation or a
whole release. Historical construction records are read, never rewritten.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha1, sha256
from pathlib import Path
import argparse
import fcntl
import json
import os
import signal
import stat
import subprocess
import sys
import threading
import time
import traceback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--head', required=True)
    parser.add_argument('--prior-compiler', type=Path, required=True)
    parser.add_argument('--current-compiler', type=Path, required=True)
    parser.add_argument('--backend', type=Path, required=True)
    parser.add_argument('--current-construction-receipt', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=8, choices=range(1, 9))
    args = parser.parse_args()
    os.umask(0o022)
    sys.dont_write_bytecode = True
    source, output = args.source.absolute(), args.output.absolute()
    sys.path.insert(0, str(source))
    from tools import hia_current_compiler_binding as binding
    from tools.hia_native_release_dependencies import registered_dags
    output.mkdir(mode=0o700)
    (output / 'native-calls').mkdir(mode=0o700)
    env = {**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_TERMINAL_PROMPT': '0', 'GIT_PAGER': 'cat'}

    def git(*items):
        value = subprocess.run(['git', '-C', str(source), '-c', 'gc.auto=0', *items],
                               env=env, capture_output=True, timeout=120)
        if value.returncode:
            raise RuntimeError(('git input observation failed', items, value.returncode, value.stderr))
        return value.stdout

    def save(path, value):
        temporary = path.with_suffix('.pending')
        with temporary.open('x') as stream:
            json.dump(value, stream, sort_keys=True, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)

    def file_pin(path, *, content=False):
        path = Path(path)
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                raise ValueError('not a regular owned input: ' + str(path))
            digest = sha256()
            blob = sha1(b'blob ' + str(before.st_size).encode() + b'\0')
            size, chunks = 0, []
            while True:
                raw = stream.read(1 << 20)
                if not raw:
                    break
                size += len(raw)
                digest.update(raw)
                blob.update(raw)
                if content:
                    chunks.append(raw)
            after = os.fstat(stream.fileno())
        key = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_size,
                               value.st_mtime_ns, value.st_ctime_ns)
        if key(before) != key(after) or key(before) != key(path.lstat()) or size != before.st_size:
            raise ValueError('physical input changed during complete observation: ' + str(path))
        held = dict(bytes=size, sha256=digest.hexdigest(), mode=stat.S_IMODE(before.st_mode),
                    git_blob=blob.hexdigest())
        return (held, b''.join(chunks)) if content else held

    def tree_inputs():
        rows = {}
        for item in git('ls-files', '--stage', '-z').split(b'\0'):
            if not item:
                continue
            metadata, name = item.decode().split('\t', 1)
            mode, blob, stage = metadata.split()
            if stage != '0' or mode not in ('100644', '100755'):
                raise ValueError('unresolved or unsupported source index entry: ' + name)
            row = file_pin(source / name)
            if row['git_blob'] != blob or row['mode'] != int(mode[-3:], 8):
                raise ValueError('physical source differs from its indexed bytes or mode: ' + name)
            rows[name] = {**row, 'git_mode': mode}
        additions = git('ls-files', '--others', '--exclude-standard', '-z').decode().split('\0')
        additions = {name for name in additions if name}
        allowed = {'tools/hia_current_compiler_binding.py', 'tools/qualify_hia_current_compiler_binding.py',
                   'examples/hia_bootstrap/cold_build_plans/build-plan.json',
                   'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
        if not additions <= allowed:
            raise ValueError(('unexpected unfrozen source input', sorted(additions - allowed)))
        for name in sorted(additions):
            rows[name] = file_pin(source / name)
        return rows

    if git('rev-parse', 'HEAD').decode().strip() != args.head or git('diff', 'HEAD', '--'):
        raise ValueError('compiler comparison requires its exact unchanged source commit')
    head, tree = args.head, git('rev-parse', 'HEAD^{tree}').decode().strip()
    before = tree_inputs()
    save(output / 'physical-source-before.json', before)
    executable_paths = {'prior': args.prior_compiler.absolute(), 'current': args.current_compiler.absolute()}
    held_executables, executable_bytes = {}, {}
    for role, expected in (('prior', binding.PRIOR), ('current', binding.CURRENT)):
        held, raw = file_pin(executable_paths[role], content=True)
        if binding.pin(raw) != expected or held['mode'] & 0o111 == 0:
            raise ValueError('compiler is not the exact executable selected by the comparison: ' + role)
        held_executables[role], executable_bytes[role] = held, raw
    backend_pin, backend = file_pin(args.backend.absolute(), content=True)
    if binding.pin(backend) != binding.BACKEND:
        raise ValueError('native compiler backend differs from the fixed complete B3')
    embedded = {}
    for role, raw in executable_bytes.items():
        if raw.count(backend) != 1:
            raise ValueError('compiler does not contain exactly one complete fixed B3: ' + role)
        embedded[role] = {'offset': raw.index(backend), 'complete_backend_bytes_equal': True}
    receipt_pin, receipt = file_pin(args.current_construction_receipt.absolute(), content=True)
    if binding.pin(receipt) != {'bytes': 25971, 'sha256': 'b6a3c3d2e62e930882d97744e1eacebad867674900e279195cefe0c80c294854'}:
        raise ValueError('current native source-builder construction record differs')
    recipes, inputs = {}, {}
    names = registered_dags(source)
    if len(names) != 27:
        raise ValueError('native comparison has a different registered release domain')
    for name in names:
        path = 'examples/hia_bootstrap/release_stage_' + name + '.hiastd'
        raw = binding.physical(source, path)
        nodes, _, _ = binding.decode(raw)
        paths = binding.captured_compile_sources(nodes)
        base_compiler = None
        if name in binding.PINNED:
            base_compiler = binding.actual_compiler_identity(nodes)
        changed = base_compiler is not None and base_compiler != binding.CURRENT
        recipes[name] = {'path': path, 'base_recipe': binding.pin(raw),
                         'base_compiler': base_compiler,
                         'compiler_identity_guarded': name in binding.PINNED,
                         'compiler_pin_rebound': changed,
                         'compiler_literal_changes': 2 if changed else 0,
                         'compile_sources': paths}
        for path in paths:
            data = binding.physical(source, path)
            if path in inputs and inputs[path] != data:
                raise ValueError('a repeated compilation source changed while being captured: ' + path)
            inputs[path] = data
    planned = [name + ':' + role + ':' + str(number)
               for name in sorted(inputs) for role in ('prior', 'current') for number in (1, 2)]
    started, stopped, completed, lock = [], [], {}, threading.Lock()
    report = dict(schema='hia.native-current-compiler.actual-comparison.v2', passed=False,
                  scope='REGISTERED_OP2_OP3_STATIC_CAPTURES_ONLY', source_head=head, source_tree=tree,
                  whole_native_release_qualified=False, generated_source_compilation_qualified=False,
                  prior_compiler=held_executables['prior'], current_compiler=held_executables['current'],
                  backend=backend_pin, complete_embedded_backend=embedded,
                  current_native_construction_receipt=receipt_pin,
                  recipes=recipes, planned=planned, started=started, stopped=stopped,
                  source_results=completed, source_count=len(inputs), phase='actual-native-compilation')
    save(output / 'result.json', report)
    sealed_compilers = {}
    try:
        for role, raw in executable_bytes.items():
            fd = os.memfd_create('hia-compiler-comparison-' + role,
                                 os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
            sealed_compilers[role] = fd
            view = memoryview(raw)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    raise OSError('incomplete captured compiler descriptor write')
                view = view[written:]
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
            if fcntl.fcntl(fd, fcntl.F_GET_SEALS) != 15 or os.pread(fd, len(raw) + 1, 0) != raw:
                raise ValueError('captured compiler descriptor is not complete and sealed')
    except BaseException:
        for fd in sealed_compilers.values():
            os.close(fd)
        raise
    report['execution_identity'] = 'COMPLETE_CAPTURED_ELF_SEALED_DESCRIPTOR'

    def compile_source(index, name):
        raw = inputs[name]
        directory = output / 'native-calls' / ('%04d' % index)
        directory.mkdir(mode=0o700)
        (directory / 'complete-input.hepta').write_bytes(raw)
        calls, products = [], []
        for role in ('prior', 'current'):
            executable = executable_paths[role]
            descriptor = sealed_compilers[role]
            for number in (1, 2):
                identity = name + ':' + role + ':' + str(number)
                row = dict(identity=identity, source=binding.pin(raw), compiler=binding.pin(executable_bytes[role]),
                           argv=[str(executable), 'compile'], timeout_seconds=120,
                           environment={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'},
                           execution_identity='COMPLETE_CAPTURED_ELF_SEALED_DESCRIPTOR')
                begin = time.monotonic()
                stdout, stderr, process = b'', b'', None
                try:
                    if file_pin(executable) != held_executables[role]:
                        raise ValueError('compiler physical bytes or mode changed before native execution')
                    if (fcntl.fcntl(descriptor, fcntl.F_GET_SEALS) != 15
                            or os.pread(descriptor, len(executable_bytes[role]) + 1, 0) != executable_bytes[role]):
                        raise ValueError('actual execution descriptor differs from the captured compiler')
                    process = subprocess.Popen([str(executable), 'compile'], stdin=subprocess.PIPE,
                                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                               cwd=directory, env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'},
                                               executable='/proc/self/fd/' + str(descriptor),
                                               pass_fds=(descriptor,),
                                               start_new_session=True)
                    row['pid'] = process.pid
                    with lock:
                        started.append(identity)
                    try:
                        stdout, stderr = process.communicate(raw, timeout=120)
                    except subprocess.TimeoutExpired:
                        row['timed_out'] = True
                        os.killpg(process.pid, signal.SIGKILL)
                        stdout, stderr = process.communicate(timeout=5)
                    row['returncode'] = process.returncode
                    row.setdefault('timed_out', False)
                    row['compiler_unchanged'] = (
                        file_pin(executable) == held_executables[role]
                        and fcntl.fcntl(descriptor, fcntl.F_GET_SEALS) == 15
                        and os.pread(descriptor, len(executable_bytes[role]) + 1, 0) == executable_bytes[role])
                    row['passed'] = (process.returncode == 0 and not row['timed_out'] and not stderr
                                     and 0 < len(stdout) <= 1048576 and row['compiler_unchanged'])
                except BaseException as error:
                    row.update(passed=False, error=repr(error), traceback=traceback.format_exc())
                    if process is not None and process.poll() is None:
                        os.killpg(process.pid, signal.SIGKILL)
                        stdout, stderr = process.communicate(timeout=5)
                        row['returncode'] = process.returncode
                finally:
                    row['elapsed_seconds'] = time.monotonic() - begin
                    row['stdout'], row['stderr'] = binding.pin(stdout), binding.pin(stderr)
                    prefix = role + '-' + str(number)
                    (directory / (prefix + '.flat')).write_bytes(stdout)
                    (directory / (prefix + '.stderr')).write_bytes(stderr)
                    save(directory / (prefix + '.json'), row)
                    if process is not None:
                        with lock:
                            stopped.append(identity)
                    calls.append(row)
                    products.append(stdout)
        identical = len(products) == 4 and bool(products[0]) and all(item == products[0] for item in products)
        unchanged = binding.physical(source, name) == raw
        result = dict(source=binding.pin(raw), flat=binding.pin(products[0]), actual_compile_calls=4,
                      four_native_builds_identical=identical, calls=calls, source_unchanged=unchanged,
                      passed=identical and unchanged and all(row['passed'] for row in calls))
        save(directory / 'result.json', result)
        return name, result

    begun = time.monotonic()
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            pending = [pool.submit(compile_source, index, name) for index, name in enumerate(sorted(inputs))]
            for future in as_completed(pending):
                name, row = future.result()
                completed[name] = row
                if len(completed) % 25 == 0 or len(completed) == len(inputs):
                    with lock:
                        save(output / 'result.json', report)
                    print(json.dumps({'completed_sources': len(completed), 'total_sources': len(inputs),
                                      'passed_sources': sum(row['passed'] for row in completed.values())}), flush=True)
        after = tree_inputs()
        save(output / 'physical-source-after.json', after)
        report['source_unchanged'] = before == after
        report['compiler_unchanged'] = all(file_pin(path) == held_executables[role] for role, path in executable_paths.items())
        report['backend_unchanged'] = file_pin(args.backend.absolute()) == backend_pin
        report['construction_receipt_unchanged'] = file_pin(args.current_construction_receipt.absolute()) == receipt_pin
        report['sealed_compilers_unchanged'] = all(
            fcntl.fcntl(sealed_compilers[role], fcntl.F_GET_SEALS) == 15
            and os.pread(sealed_compilers[role], len(raw) + 1, 0) == raw
            for role, raw in executable_bytes.items())
        report['source_head_unchanged'] = (git('rev-parse', 'HEAD').decode().strip() == head
                                           and git('rev-parse', 'HEAD^{tree}').decode().strip() == tree
                                           and git('diff', 'HEAD', '--') == b'')
        report['passed'] = (set(completed) == set(inputs) and all(row['passed'] for row in completed.values())
                            and sorted(planned) == sorted(started) == sorted(stopped)
                            and len(set(started)) == len(planned)
                            and all(report[key] for key in ('source_unchanged', 'compiler_unchanged',
                                     'backend_unchanged', 'construction_receipt_unchanged', 'source_head_unchanged',
                                     'sealed_compilers_unchanged')))
        if report['passed']:
            declaration = dict(schema=binding.SCHEMA, scope='FOUR_ACTUAL_NATIVE_COMPILES_PER_CAPTURED_SOURCE',
                               coverage='REGISTERED_OP2_OP3_STATIC_CAPTURES_ONLY',
                               prior_compiler=binding.PRIOR, current_compiler=binding.CURRENT, backend=binding.BACKEND,
                               generated_source_compilation_qualified=False,
                               retained_historical_receipts_rewritten=False, whole_native_release_qualified=False,
                               actual_compile_calls=len(planned), recipes=recipes,
                               sources={name: {key: row[key] for key in ('source', 'flat', 'actual_compile_calls',
                                                'four_native_builds_identical')} for name, row in sorted(completed.items())})
            save(output / 'HIA_CURRENT_NATIVE_COMPILER_BINDING.json', declaration)
            report['declaration'] = file_pin(output / 'HIA_CURRENT_NATIVE_COMPILER_BINDING.json')
        report['phase'] = 'complete' if report['passed'] else 'failed-comparison'
    except BaseException as error:
        report.update(passed=False, phase='failed-observation', error=repr(error), traceback=traceback.format_exc())
        raise
    finally:
        for fd in sealed_compilers.values():
            os.close(fd)
        report['elapsed_seconds'] = time.monotonic() - begun
        save(output / 'result.json', report)
    print(json.dumps({key: report.get(key) for key in ('passed', 'source_count', 'declaration', 'elapsed_seconds', 'phase')}), flush=True)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
