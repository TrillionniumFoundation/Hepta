from pathlib import Path
from hashlib import sha1, sha256
import json, os, re, stat, sys, time, traceback, zlib

def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns, s.st_uid, s.st_gid)


def tick():
    require(time.monotonic() <= deadline, 'original component preparation budget exceeded')


def safe(name):
    return (type(name) is str and name and not name.startswith('/') and
            all(x not in ('', '.', '..', '.git', '__pycache__') for x in name.split('/')))


def read(path, expected=None, maximum=64 << 20):
    path = Path(path)
    for parent in (path.parent, *path.parent.parents):
        require(stat.S_ISDIR(parent.lstat().st_mode), 'non-directory input parent: ' + str(parent))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.getuid()
            and 0 <= before.st_size <= maximum, 'non-owned regular input: ' + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(maximum + 1)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    require(stamp(before) == stamp(opened) == stamp(after) == stamp(path.lstat()) and
            len(raw) == before.st_size, 'input changed during complete read: ' + str(path))
    if expected is not None:
        require(pin(raw) == expected, 'complete bytes differ: ' + str(path))
    return raw, stamp(before)


def write(path, raw, mode=0o600):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(mode)
    observed, physical = read(path)
    require(observed == raw and stat.S_IMODE(physical[2]) == mode, 'new write differs')
    return {'path': str(path), **pin(raw), 'mode': mode}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def physical_names(root):
    names = []
    for here, dirs, files in os.walk(root, followlinks=False):
        here = Path(here)
        if here == root and '.git' in dirs:
            dirs.remove('.git')
        for name in dirs:
            s = (here / name).lstat()
            require(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid(), 'source directory differs')
        for name in files:
            relative = (here / name).relative_to(root).as_posix()
            require(safe(relative), 'source member domain differs')
            names.append(relative)
    require(len(names) == len(set(names)) <= 10000, 'source member cardinality differs')
    return sorted(names)


def observe_tree(root):
    rows, physical = [], {}
    names = physical_names(root)
    for name in names:
        tick(); raw, held_stat = read(root / name)
        mode = stat.S_IMODE(held_stat[2])
        require(mode in (0o644, 0o755), 'source mode domain')
        rows.append({'path': name, **pin(raw), 'mode': mode,
                     'git_mode': '100755' if mode == 0o755 else '100644',
                     'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()})
        physical[name] = held_stat
    require(physical_names(root) == names, 'terminal source enumeration drift')
    return rows, physical


def tree(rows):
    root = {}
    for name, row in rows.items():
        require(type(name) is str and not name.startswith('/') and
                all(p not in ('', '.', '..') for p in name.split('/')), 'Git path domain differs')
        d = root
        parts = name.split('/')
        for part in parts[:-1]:
            d = d.setdefault(part, {})
            require(type(d) is dict, 'Git path overlaps a file')
        require(parts[-1] not in d and row['git_mode'] in ('100644', '100755') and
                re.fullmatch('[0-9a-f]{40}', row['git_blob']), 'duplicate or invalid Git leaf')
        d[parts[-1]] = (row['git_mode'], row['git_blob'])
    def descend(d):
        pieces = []
        for name, item in sorted(d.items(), key=lambda kv: (kv[0] + ('/' if isinstance(kv[1], dict) else '')).encode()):
            mode, blob = ('40000', descend(item)) if isinstance(item, dict) else item
            pieces.append(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(blob))
        raw = b''.join(pieces)
        return sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return descend(root)


def git_small_seal(root):
    git = root / '.git'
    names = ['HEAD', 'config', 'index', 'shallow', 'refs/heads/development']
    require(not (git / 'objects/info/alternates').exists() and not (git / 'objects/info/http-alternates').exists(),
            'private Git objects must have no alternates')
    require(not list((git / 'objects').rglob('*.promisor')), 'private Git objects must be complete without promisor packs')
    return {name: {'pin': pin(raw), 'physical': list(physical)}
            for name in names for raw, physical in [read(git / name)]}


def verify_git_snapshot(rows):
    require(type(rows) is list and len(rows) == len({r['oid'] for r in rows}) <= 12000, 'complete private Git object snapshot domain differs')
    physical = sorted((SOURCE / '.git/objects').glob('[0-9a-f][0-9a-f]/*'))
    require({p.parent.name + p.name for p in physical} == {r['oid'] for r in rows}, 'complete private Git object domain changed')
    for row in rows:
        tick(); path = SOURCE / '.git/objects' / row['oid'][:2] / row['oid'][2:]
        compressed, stamp_now = read(path, row['storage'])
        require(list(stamp_now) == row['physical'] and stat.S_IMODE(stamp_now[2]) == 0o400, 'complete private object physical identity changed')
        packet = zlib.decompress(compressed); header, body = packet.split(b'\0', 1)
        require(header == row['kind'].encode() + b' ' + str(len(body)).encode() and pin(body) == row['body'] and
                sha1(packet).hexdigest() == row['oid'], 'complete private Git object content changed')


STEM = '/home/qian-qi/hia-audit-96e358051fdd-backend-coordinator-native-source-author-v1'
SOURCE = Path(STEM + '-prepared/source')
OUT = Path(STEM + '-failure-observation-v1')
ORIGINAL = Path(STEM + '-native-author')
START = time.monotonic()
deadline = START + 180


def main():
    require(len(sys.argv) == 2 and re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'exact self digest argument required')
    self_raw, self_physical = read(Path(__file__))
    require(sha256(self_raw).hexdigest() == sys.argv[1], 'fixed observer complete bytes differ')
    OUT.mkdir(mode=0o700, exist_ok=False)
    result = {'schema': 'hepta.audit.failed-author-post-terminal-observation.v1',
              'observational_only': True, 'original_author_passed': False,
              'original_job_id': '1a25c52c6c6-e37d-24502',
              'original_request_digest': 'e7221625f19e2323d89ebd5bafb40061438a9fc82b79e0b5e50741e2d063fcc4',
              'source': str(SOURCE), 'budget_seconds': 180,
              'source_writes': 0, 'subprocesses': 0, 'project_imports': 0,
              'cold_qualified': False, 'native_delivery_qualified': False,
              'worker_qualified': False, 'errors': []}
    held = {str(Path(__file__)): (self_raw, self_physical)}

    def input_file(path, expected):
        raw, physical = read(path, expected)
        held[str(path)] = (raw, physical)
        return raw

    try:
        input_file(Path(STEM + '.AUTHOR.py'), {'bytes': 59039, 'sha256': 'c2cad46f4fc3dd9c4dc59cb58ce76cfc30813ab86b3a23a4e20588e8c82db5d1'})
        original = json.loads(input_file(ORIGINAL / 'RESULT.json', {'bytes': 7456, 'sha256': '006c518a47238dea8887079437ad99cce88a9dfb4afad83efce79c04025ffd9c'}))
        require(original['passed'] is False and original['body_completed'] is True and
                original['errors'] == [{'source_terminal_error': 'ValueError: native author changed an undeclared authoring source domain'}],
                'original failed author differs')
        before_raw = input_file(ORIGINAL / 'SOURCE-before.json', {'bytes': 4760219, 'sha256': '648ea2eec994c2d14c3d157739d3d200c4221fae626ff5013e85ba7a8f06d657'})
        before = json.loads(before_raw)
        old = {r['path']: r for r in before['files']}
        require(len(old) == len(before['files']) == 9445 and tree(old) == before['tree'] == 'e5da338f4c5338b5adf3a507424ff8db9cdff825',
                'original complete before-source differs')
        prep = json.loads(input_file(Path(STEM + '-prepared/RESULT.json'), {'bytes': 20347, 'sha256': '89d7f1e6564dd2659632358364ec3922fb21d1f523962207b75e9b8e9fd0fe1e'}))
        require(prep['passed'] is True, 'original preparation differs')
        git_before = git_small_seal(SOURCE)
        require(git_before == prep['git_small_seal'], 'original private Git small files changed')
        objects_row = prep['objects_manifest']
        objects = json.loads(input_file(Path(objects_row['path']), {k: objects_row[k] for k in ('bytes', 'sha256')}))
        require(objects['complete_content_readback'] is True, 'complete private Git objects absent')
        verify_git_snapshot(objects['files'])
        for row in prep['original_roots']['roots']:
            input_file(Path(row['path']), {k: row[k] for k in ('bytes', 'sha256')})
            require(list(held[row['path']][1]) == row['physical'], 'original root physical identity changed')
        receipt_path = Path(STEM + '-prepared/original-roots/original-roots.json')
        input_file(receipt_path, prep['original_roots']['receipt']['pin'])
        require(list(held[str(receipt_path)][1]) == prep['original_roots']['receipt']['physical'], 'root receipt physical identity changed')
        authority = json.loads(input_file(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', {'bytes': 116047, 'sha256': '3076f562ab2eddb4312a4f37723c43dc6483a816af084cb336c0ea8ae0af221e'}))
        paths = authority['paths']
        require(paths == sorted(set(paths)) and len(paths) == 1926, 'original current authority differs')
        prior_allowed = set(paths) | {'examples/hia_bootstrap/cold_build_plans/build-plan.json', 'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
        after, physical = observe_tree(SOURCE)
        current = {r['path']: r for r in after}
        after_record = {'files': after, 'physical': physical, 'tree': tree(current)}
        result['source_after'] = write(OUT / 'SOURCE-after.json', encoded(after_record))
        result['source_paths_added'] = sorted(set(current)-set(old))
        result['source_paths_removed'] = sorted(set(old)-set(current))
        changed = [n for n in sorted(set(current) & set(old)) if current[n] != old[n]]
        changes = [{'path': n, 'before': old[n], 'after': current[n], 'within_original_observer_allowed': n in prior_allowed,
                    'before_physical': before['physical'][n], 'after_physical': physical[n]} for n in changed]
        result['changed'] = write(OUT / 'CHANGED.json', encoded({'changes': changes,
            'outside_original_observer_allowed': [n for n in changed if n not in prior_allowed]}))
        result['changed_paths'] = changed
        result['outside_original_observer_allowed'] = [n for n in changed if n not in prior_allowed]
        result['unchanged_body_physical_changes'] = [n for n in sorted(set(current) & set(old))
            if n not in changed and list(physical[n]) != before['physical'][n]]
        require(set(current) == set(old), 'complete source path domain changed')
        require(sum(current[n]['bytes'] for n in changed) <= 64 << 20, 'changed source capture exceeds diagnostic bound')
        for name in changed:
            data, state = read(SOURCE / name, {k: current[name][k] for k in ('bytes', 'sha256')})
            require(state == physical[name], 'changed source changed during capture')
            write(OUT / 'changed-source' / name, data)
        final, final_physical = observe_tree(SOURCE)
        require(final == after and final_physical == physical, 'complete source changed during observation')
        result['source_final'] = write(OUT / 'SOURCE-final.json', encoded({'files': final, 'physical': final_physical, 'tree': tree(current)}))
        require(git_small_seal(SOURCE) == git_before, 'private Git small files changed during observation')
        verify_git_snapshot(objects['files'])
        result['private_git_complete_and_unchanged'] = True
        result['complete_source_observed_twice'] = True
        result['source_tree'] = tree(current)
        result['source_count'] = len(current)
        result['source_bytes'] = sum(r['bytes'] for r in current.values())
        result['observation_completed'] = True
    except BaseException as error:
        result['errors'].append({'error': type(error).__name__ + ': ' + str(error), 'traceback': traceback.format_exc()})
    finally:
        try:
            for name, (raw, physical) in held.items():
                observed, current_physical = read(Path(name), pin(raw))
                require(observed == raw and current_physical == physical, 'held original input changed: ' + name)
            result['original_inputs_unchanged'] = True
        except BaseException as error:
            result['errors'].append({'input_terminal_error': type(error).__name__ + ': ' + str(error)})
        result['elapsed_seconds'] = time.monotonic() - START
        result['observation_succeeded'] = bool(result.get('observation_completed') and result.get('original_inputs_unchanged') and
            not result['errors'] and result['elapsed_seconds'] <= 180)
        write(OUT / 'RESULT.json', encoded(result))
        print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result['observation_succeeded'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
