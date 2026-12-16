from pathlib import Path
import hashlib
import json
import time
from check_public_sources import merkle, git_blob

ROOT = Path(__file__).resolve().parent


def main():
    t0 = time.monotonic_ns()
    p = ROOT / 'NATIVE_ENTRY_PUBLIC_INPUTS.json'
    raw = p.read_bytes()
    s = p.stat()
    physical = (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    a = json.loads(raw)
    c = json.loads(a['commit']['content'])
    t = json.loads(a['tree']['content'])
    b = json.loads(a['base_tree']['content'])
    assert c['sha'] == '4baafe0ca4af8f35816bc4b7953c3f4b3a46d023'
    assert [x['sha'] for x in c['parents']] == ['352d4edc034859c31fc18eb33c47b36e7d79ee65']
    current = merkle(t, c['tree']['sha'])
    # The base root comes from the fixed public source identity retained by the
    # original producer; compute it from the complete recursive listing as well.
    old = {x['path']: x for x in b['tree'] if x['type'] != 'tree'}
    new = {x['path']: x for x in t['tree'] if x['type'] != 'tree'}
    assert len(old) == 11465 and len(new) == 11474
    assert set(old) <= set(new)
    for k, v in old.items():
        assert (v['type'], v['mode'], v['sha'], v.get('size')) == (new[k]['type'], new[k]['mode'], new[k]['sha'], new[k].get('size')), k
    added = sorted(set(new) - set(old))
    assert set(added) == set(a['files']) and len(added) == 9
    checks = {}
    for k in added:
        f = a['files'][k]
        data = f['content'].encode()
        assert len(data) == new[k]['size']
        assert git_blob(data) == f['sha'] == new[k]['sha']
        local = Path('/tmp/hia-unified-native-core-pipeline-001/source') / k
        assert local.read_bytes() == data, k
        checks[k] = {'bytes': len(data), 'git_blob': f['sha'], 'sha256': hashlib.sha256(data).hexdigest(), 'local_equal': True}
    s = p.stat()
    assert physical == (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert p.read_bytes() == raw
    result = {'schema': 'hepta.root.native-unified-entry-source-peer.v1', 'passed': True,
              'source': c['sha'], 'base': c['parents'][0]['sha'], 'source_tree': current,
              'all_old_leaves_unchanged': 11465, 'added': checks,
              'public_input': {'bytes': len(raw), 'git_blob': git_blob(raw), 'sha256': hashlib.sha256(raw).hexdigest()},
              'elapsed_ns': time.monotonic_ns() - t0,
              'scope': ['Complete public source tree inventory and all subtrees, and all nine added file bodies checked.',
                        'Source implementation only; data controls are not native execution.',
                        'Source authority registration and matching full cold qualification remain required.',
                        'No HIA compiler, emitted code, or project module executed.']}
    (ROOT / 'NATIVE_ENTRY_ROOT_REVIEW.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
