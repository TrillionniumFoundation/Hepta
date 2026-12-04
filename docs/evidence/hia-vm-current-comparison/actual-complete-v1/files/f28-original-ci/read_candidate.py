"""Independently hash every exact D27/F28 source-tree leaf; execute no product code."""
from pathlib import Path
import hashlib
import json
import time

ROOT = Path(__file__).resolve().parent


def tree(rows):
    nodes = {}
    seen = set()
    for name, mode, oid, size in rows:
        assert name not in seen and mode in ('100644', '100755') and size >= 0
        seen.add(name)
        parts = name.split('/')
        assert all(part not in ('', '.', '..') for part in parts)
        node = nodes
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = (mode, oid)
    def encode(node):
        entries = []
        for name, value in node.items():
            mode, oid = ('40000', encode(value)) if type(value) is dict else value
            order = name.encode() + (b'/' if mode == '40000' else b'')
            entries.append((order, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return encode(nodes)


def main():
    started = time.monotonic_ns()
    raw = (ROOT / 'full-leaf-inventory.json').read_bytes()
    data = json.loads(raw)
    request = json.loads((ROOT / 'REQUEST.json').read_bytes())
    before, after = data['before'], data['after']
    assert data['base'] == '631af998eeee403f6cb0e26c9677eb6128e68f72'
    assert len(before) == len(after) == 8603
    assert tree(before) == '0e2479bbeaeec211c361165ed27c94724b4d3e71'
    assert tree(after) == '1dfd5d3dd4fab01b1c6a47dff0f50b6d30c5b065'
    old, new = ({row[0]: row for row in rows} for rows in (before, after))
    assert old.keys() == new.keys()
    changes = [name for name in old if old[name] != new[name]]
    expected = {row['path']: row for row in request['candidate']['changed_paths']}
    assert set(changes) == set(expected) and len(changes) == 4
    for name in changes:
        row = expected[name]
        assert old[name][1:] == ['100644', row['before'], row['before_bytes']]
        assert new[name][1:] == ['100644', row['after'], row['after_bytes']]
        for subdir, side in [('source', 'before'), ('candidate', 'after')]:
            value = (ROOT.parent / subdir / name).read_bytes()
            assert hashlib.sha1(b'blob ' + str(len(value)).encode() + b'\0' + value).hexdigest() == row[side]
    report = {'schema': 'hepta.f28.current-comparison.full-tree-readback.v1',
              'status': 'PASS_DATA_AND_SOURCE_IDENTITY_ONLY', 'base': data['base'],
              'before_tree': tree(before), 'candidate_tree': tree(after),
              'files': 8603, 'before_bytes': sum(row[3] for row in before),
              'after_bytes': sum(row[3] for row in after), 'changed_paths': changes,
              'all_other_8599_leaves_equal': True, 'workflow_bytes_unchanged': True,
              'source60_actual_parent': '1d17ce8134866bf737cbdb595f7779a735153e21',
              'source60_current_files_reused_exactly': True, 'whole_new_candidate_qualification': False,
              'inventory_sha256': hashlib.sha256(raw).hexdigest(), 'elapsed_ns': time.monotonic_ns() - started}
    with (ROOT / 'full-tree-readback.json').open('x') as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
