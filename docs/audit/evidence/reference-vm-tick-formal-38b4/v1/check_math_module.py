"""One retained Lean attempt with actual copied inputs observed before and after.

Only the fixed mathematical checker and its pinned process owner are executed.
All project, candidate source and HIA/native bodies remain inert input data.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import time
import traceback

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'platform-f127-formal-001'
PRIOR = ROOT.parent / 'platform-emitter-semantics-001'
TOOL = Path('/tmp/hia-emitter-lean419-001/lean-4.19.0-linux')
WORK = Path('/tmp/hia-reference-tick-proof-001')


def pin(path):
    before = path.stat()
    data = path.read_bytes()
    stat = path.stat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
              'st_size', 'st_mtime_ns', 'st_ctime_ns')
    assert tuple(getattr(before, name) for name in fields) == tuple(getattr(stat, name) for name in fields)
    assert len(data) == stat.st_size
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
            'physical': [stat.st_dev, stat.st_ino, stat.st_mode, stat.st_nlink, stat.st_uid,
                         stat.st_gid, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]}


def full_tools():
    return {path.relative_to(TOOL).as_posix(): pin(path) for path in sorted(TOOL.rglob('*')) if path.is_file()}


def tool_links():
    result = {}
    for path in sorted(TOOL.rglob('*')):
        if path.is_symlink():
            before = path.lstat()
            target = os.readlink(path)
            resolved = path.resolve(strict=True)
            after = path.lstat()
            fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
                      'st_size', 'st_mtime_ns', 'st_ctime_ns')
            physical = [getattr(after, name) for name in fields]
            assert [getattr(before, name) for name in fields] == physical
            assert resolved.is_relative_to(TOOL) and resolved.is_file()
            result[path.relative_to(TOOL).as_posix()] = {
                'target': target, 'resolved': resolved.relative_to(TOOL).as_posix(), 'physical': physical}
    assert len(result) == 12
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('module')
    parser.add_argument('attempt')
    args = parser.parse_args()
    assert args.module.isidentifier() and args.attempt.isidentifier()
    out = ROOT / 'attempts' / args.attempt
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    work = WORK / args.attempt
    work.mkdir(mode=0o700, parents=True, exist_ok=False)
    baseline = json.loads((PRIOR / 'CHECKER_AFTER.json').read_bytes())
    checker_before = full_tools()
    links_before = tool_links()
    assert checker_before == baseline and len(checker_before) == 809
    (out / 'CHECKER_BEFORE.json').write_text(json.dumps(checker_before, indent=2, sort_keys=True) + '\n')
    sources = sorted((ROOT / 'source/formal').glob('*.lean'))
    source_before = {path.name: {'path': str(path), **pin(path)} for path in sources}
    for path in sources:
        shutil.copyfile(path, work / path.name)
    imports = {}
    for folder in (BASE / 'retained-checked-modules', PRIOR / 'retained-checked-modules', ROOT / 'retained-checked-modules'):
        for path in sorted(folder.glob('*.olean')):
            if path.stem == args.module:
                continue
            assert path.name not in imports
            imports[path.name] = {'path': str(path), **pin(path)}
            shutil.copyfile(path, work / path.name)
    input_names = sorted(set(source_before) | set(imports))
    copied_before = {name: pin(work / name) for name in input_names}
    for name, record in {**source_before, **imports}.items():
        assert all(copied_before[name][key] == record[key] for key in ('bytes', 'sha256', 'git_blob'))
    (out / 'WORK_INPUTS_BEFORE.json').write_text(json.dumps(copied_before, indent=2, sort_keys=True) + '\n')
    owner_path = BASE / 'pinned-source/tools/hia_selfhost_process_owner.py'
    owner_before = pin(owner_path)
    assert owner_before['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a'
    runner_before = pin(Path(__file__))
    spec = importlib.util.spec_from_file_location('fixed_math_owner', owner_path)
    owner_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(owner_module)
    command = [str(TOOL / 'bin/lean'), '-o', str(work / (args.module + '.olean')),
               str(work / (args.module + '.lean'))]
    result = {'schema': 'hepta.reference-tick.math-attempt.v1', 'module': args.module, 'attempt': args.attempt,
              'command': command, 'work_directory': str(work), 'source_before': source_before,
              'checked_imports_before': imports, 'owner_source_before': owner_before,
              'runner_before': runner_before, 'budget_seconds': 60, 'cleanup_seconds': 3,
              'tool_symlinks_before': links_before,
              'started_ns': time.time_ns(), 'passed': False, 'hia_or_native_target_executed': False,
              'actual_working_inputs_observed_before': True}
    try:
        owner = owner_module.run_owned(command, cwd=work,
            env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'LEAN_PATH': str(work)},
            stdout_path=out / 'stdout.txt', stderr_path=out / 'stderr.txt', receipt_path=out / 'OWNER.json',
            qualification_seconds=60, cleanup_seconds=3)
        result['owner'] = owner
        output = (out / 'stdout.txt').read_bytes() + (out / 'stderr.txt').read_bytes()
        result['excluded_axioms_present'] = [name for name in ('sorryAx', 'Lean.ofReduceBool', 'Lean.trustCompiler')
                                             if name.encode() in output]
        result['passed'] = bool(owner.get('status') == 'OWNED_PROCESS_COMPLETED' and owner.get('returncode') == 0
            and not owner.get('timed_out') and owner.get('cleanup', {}).get('complete')
            and owner.get('cleanup', {}).get('observed_echild') and not result['excluded_axioms_present'])
        artifact = work / (args.module + '.olean')
        if artifact.exists():
            result['output_module'] = pin(artifact)
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        result['source_after'] = {path.name: {'path': str(path), **pin(path)} for path in sources}
        result['checked_imports_after'] = {name: {'path': row['path'], **pin(Path(row['path']))}
                                           for name, row in imports.items()}
        result['owner_source_after'] = pin(owner_path)
        result['runner_after'] = pin(Path(__file__))
        copied_after = {name: pin(work / name) for name in input_names}
        (out / 'WORK_INPUTS_AFTER.json').write_text(json.dumps(copied_after, indent=2, sort_keys=True) + '\n')
        checker_after = full_tools()
        result['tool_symlinks_after'] = tool_links()
        result['tool_symlinks_unchanged'] = result['tool_symlinks_after'] == links_before
        (out / 'CHECKER_AFTER.json').write_text(json.dumps(checker_after, indent=2, sort_keys=True) + '\n')
        result['checker_before_after_equal'] = checker_after == checker_before
        result['working_inputs_before_after_equal'] = copied_after == copied_before
        result['source_unchanged'] = result['source_after'] == source_before
        result['checked_imports_unchanged'] = result['checked_imports_after'] == imports
        result['owner_source_unchanged'] = result['owner_source_after'] == owner_before
        result['runner_unchanged'] = result['runner_after'] == runner_before
        result['checker_files'] = len(checker_after)
        result['checker_bytes'] = sum(row['bytes'] for row in checker_after.values())
        result['passed'] = bool(result['passed'] and all(result[key] for key in (
            'checker_before_after_equal', 'working_inputs_before_after_equal', 'source_unchanged',
            'checked_imports_unchanged', 'owner_source_unchanged', 'runner_unchanged')))
        result['passed'] = result['passed'] and result['tool_symlinks_unchanged']
        result['finished_ns'] = time.time_ns()
        (out / 'RESULT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'attempt': args.attempt, 'module': args.module, 'passed': result['passed'],
                      'returncode': result.get('owner', {}).get('returncode'), 'work_directory': str(work)}))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
