"""One immutable, bounded Lean-only development attempt; retain every outcome."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent
LEAN = Path('/tmp/hia-f127-lean419-002/lean-4.19.0-linux/bin/lean')


def pin(path):
    data = path.read_bytes()
    s = path.stat()
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
            'physical': [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
                         s.st_size, s.st_mtime_ns, s.st_ctime_ns]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('module')
    parser.add_argument('attempt')
    args = parser.parse_args()
    assert args.module.isidentifier() and args.attempt.isidentifier()
    out = ROOT / 'attempts' / args.attempt
    out.mkdir(parents=True, mode=0o700, exist_ok=False)
    work = out / 'work'; work.mkdir(mode=0o700)
    sources = sorted((ROOT / 'source/formal').glob('*.lean'))
    before = {p.name: pin(p) for p in sources}
    for source in sources:
        shutil.copyfile(source, work / source.name)
    imports = {}
    for artifact in sorted((ROOT / 'retained-checked-modules').glob('*.olean')):
        imports[artifact.name] = pin(artifact)
        shutil.copyfile(artifact, work / artifact.name)
    owner_path = ROOT / 'pinned-source/tools/hia_selfhost_process_owner.py'
    owner_pin = pin(owner_path)
    assert owner_pin['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a'
    spec = importlib.util.spec_from_file_location('fixed_math_owner', owner_path)
    owner_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(owner_module)
    assert pin(LEAN)['sha256'] == '92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023'
    command = [str(LEAN), '-o', str(work / (args.module + '.olean')), str(work / (args.module + '.lean'))]
    result = {'schema': 'hepta.audit.f127.math-development-attempt.v1', 'module': args.module,
              'command': command, 'source_before': before, 'checked_imports_before': imports,
              'owner_source_before': owner_pin, 'started_ns': time.time_ns(),
              'hia_or_machine_code_target_executed': False, 'budget_seconds': 60,
              'toolchain': str(LEAN.parent.parent), 'passed': False}
    try:
        result['owner'] = owner_module.run_owned(command, cwd=work,
            env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'LEAN_PATH': str(work)},
            stdout_path=out / 'stdout.txt', stderr_path=out / 'stderr.txt',
            receipt_path=out / 'OWNER.json', qualification_seconds=60, cleanup_seconds=3)
        owner = result['owner']
        output = (out / 'stdout.txt').read_bytes() + (out / 'stderr.txt').read_bytes()
        result['excluded_axioms_present'] = [x for x in ('sorryAx', 'Lean.ofReduceBool', 'Lean.trustCompiler') if x.encode() in output]
        result['passed'] = (owner.get('status') == 'OWNED_PROCESS_COMPLETED' and owner.get('returncode') == 0
            and not owner.get('timed_out') and owner.get('cleanup', {}).get('complete')
            and owner.get('cleanup', {}).get('observed_echild') and not result['excluded_axioms_present'])
        artifact = work / (args.module + '.olean')
        if artifact.exists(): result['output_module'] = pin(artifact)
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        result['source_after'] = {p.name: pin(p) for p in sources}
        result['checked_imports_after'] = {p.name: pin(p) for p in sorted((ROOT / 'retained-checked-modules').glob('*.olean'))}
        result['owner_source_after'] = pin(owner_path)
        result['source_unchanged'] = result['source_after'] == before
        result['checked_imports_unchanged'] = result['checked_imports_after'] == imports
        result['passed'] = bool(result['passed'] and result['source_unchanged'] and result['checked_imports_unchanged'] and result['owner_source_after'] == owner_pin)
        result['finished_ns'] = time.time_ns()
        (out / 'RESULT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'attempt': args.attempt, 'module': args.module, 'passed': result['passed'],
                      'returncode': result.get('owner', {}).get('returncode')}))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
