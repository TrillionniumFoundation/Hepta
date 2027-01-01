#!/usr/bin/env python3
"""Acquire one complete immutable GitHub source snapshot for isolated authoring."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import signal
import stat
import subprocess
import tarfile
import time

ROOT = Path('/home/alex/HeptaRuntimeTasks/hia-db57-source-for-root-integration-a79e-r1')
COMMIT = 'db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f'
TREE = '824f47f15aaee9ebba5dbaea51cb1bfe33318734'
REPO = 'TrillionniumFoundation/hepta-runtime'
START = time.monotonic()
CREATED = False
REPORT = {'schema': 'hepta.audit.immutable-runtime-source-acquisition.v1',
          'commit': COMMIT, 'tree': TREE, 'commands': [], 'status': 'FAIL',
          'purpose': 'isolated source authoring; no product qualification',
          'service_changed': False, 'product_executed': False}

def pin(raw, kind='blob'):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_oid': hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(1024*1024):
            h.update(block)
    return {'bytes': path.stat().st_size, 'sha256': h.hexdigest()}

def run(label, endpoint, seconds):
    argv = ['/usr/bin/gh', 'api', '--method', 'GET', endpoint]
    request = {'argv': argv, 'timeout_seconds': seconds, 'cleanup_seconds': 3}
    (ROOT/(label+'.REQUEST.json')).write_text(json.dumps(request, indent=2)+'\n')
    out, err = ROOT/(label+'.stdout'), ROOT/(label+'.stderr')
    at = time.monotonic()
    with out.open('xb') as so, err.open('xb') as se:
        child = subprocess.Popen(argv, stdout=so, stderr=se,
                                 env={**os.environ, 'GH_PROMPT_DISABLED': '1'}, start_new_session=True)
        timed_out = False
        try:
            code = child.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                code = child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                code = child.wait(timeout=3)
    try:
        os.killpg(child.pid, 0)
        group_absent = False
    except ProcessLookupError:
        group_absent = True
    result = {**request, 'returncode': code, 'timed_out': timed_out,
              'group_absent': group_absent, 'elapsed_seconds': time.monotonic()-at,
              'stdout': digest(out), 'stderr': digest(err)}
    REPORT['commands'].append(result)
    assert code == 0 and not timed_out and group_absent, label+' acquisition did not close'
    return out

try:
    ROOT.mkdir(mode=0o700)
    CREATED = True
    source = ROOT/'source'
    source.mkdir(mode=0o700)
    tree_file = run('tree', 'repos/'+REPO+'/git/trees/'+TREE+'?recursive=1', 60)
    body = json.loads(tree_file.read_bytes())
    assert body['sha'] == TREE and body['truncated'] is False
    entries = body['tree']
    paths = {r['path']: r for r in entries}
    assert len(paths) == len(entries)
    directories = {'': TREE}
    children = {}
    for name, row in paths.items():
        rel = PurePosixPath(name)
        assert not rel.is_absolute() and '..' not in rel.parts and str(rel) == name
        assert row['type'] in ('tree', 'blob')
        assert row['mode'] in ('040000', '100644', '100755')
        parent, leaf = name.rsplit('/', 1) if '/' in name else ('', name)
        children.setdefault(parent, []).append((leaf, row))
        if row['type'] == 'tree':
            directories[name] = row['sha']
    for parent, expected in directories.items():
        rows = sorted(children.get(parent, []), key=lambda p: (p[0]+('/' if p[1]['type']=='tree' else '')).encode())
        wire = b''.join((('40000' if r['type']=='tree' else r['mode'])+' '+n).encode()+b'\0'+bytes.fromhex(r['sha']) for n,r in rows)
        assert pin(wire, 'tree')['git_oid'] == expected, parent
    archive = run('archive', 'repos/'+REPO+'/tarball/'+COMMIT, 180)
    blobs = {p:r for p,r in paths.items() if r['type']=='blob'}
    seen, roots, records = set(), set(), []
    with tarfile.open(archive, 'r:gz') as tar:
        for member in tar:
            parts = PurePosixPath(member.name).parts
            assert parts and not member.name.startswith('/') and '..' not in parts
            roots.add(parts[0]); assert len(roots) == 1
            if member.isdir():
                continue
            assert member.isfile() and len(parts)>1
            name = '/'.join(parts[1:])
            assert name in blobs and name not in seen
            row = blobs[name]
            assert member.size == row['size']
            raw = tar.extractfile(member).read()
            identity = pin(raw)
            assert identity['git_oid'] == row['sha'] and identity['bytes'] == row['size']
            expected_mode = 0o755 if row['mode']=='100755' else 0o644
            assert member.mode & 0o111 == expected_mode & 0o111
            path = source/name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(expected_mode)
            physical = path.lstat()
            assert stat.S_ISREG(physical.st_mode) and physical.st_nlink == 1
            assert stat.S_IMODE(physical.st_mode) == expected_mode
            records.append({'path': name, 'mode': row['mode'], **identity})
            seen.add(name)
    assert seen == set(blobs)
    assert len(seen) == 12526 and sum(r['bytes'] for r in records) == 496270502
    raw = (json.dumps(sorted(records, key=lambda r:r['path']), sort_keys=True, indent=2)+'\n').encode()
    (ROOT/'SOURCE_MANIFEST.json').write_bytes(raw)
    REPORT.update(status='PASS', source=str(source), source_files=len(seen),
                  source_bytes=sum(r['bytes'] for r in records), source_manifest=pin(raw),
                  complete_git_tree_objects_recomputed=len(directories), archive=digest(archive),
                  ordinary_regular_files=True, git_checkout=False,
                  requested_source_commit=COMMIT, qualification_transferred=False)
except Exception as error:
    REPORT['error'] = type(error).__name__+': '+str(error)
finally:
    REPORT['elapsed_seconds'] = time.monotonic()-START
    if CREATED:
        (ROOT/'REPORT.json').write_text(json.dumps(REPORT, indent=2, sort_keys=True)+'\n')
    print(json.dumps(REPORT, sort_keys=True))
raise SystemExit(0 if REPORT['status']=='PASS' else 1)
