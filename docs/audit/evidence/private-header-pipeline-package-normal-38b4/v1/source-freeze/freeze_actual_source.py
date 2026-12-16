"""Read the existing normal originals and form their exact Git tree; run no product."""
from pathlib import Path
import hashlib
import json

ROOT = Path('/tmp/hia-private-header-pipeline-package-normal-001')
HEAD = '33ef0d377ebc55139013836de906d718ae2c94f9'
BEFORE_TREE = '2f6bc4dfebfdb50f9b3bc49fe64f85a000786f9a'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def merkle(rows):
    root = {}
    for row in rows:
        assert row['type'] == 'blob'
        parts = row['path'].split('/')
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['sha'])
    def encode(node):
        body = bytearray()
        for name, entry in sorted(node.items(), key=lambda item: (item[0] + ('/' if isinstance(item[1], dict) else '')).encode()):
            mode, sha = ('40000', encode(entry)) if isinstance(entry, dict) else entry
            body.extend(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha))
        return hashlib.sha1(b'tree ' + str(len(body)).encode() + b'\0' + body).hexdigest()
    return encode(root)

def rows_from_map(value):
    assert value['errors'] == {}
    return sorted(({'path': p, 'mode': '100755' if r['mode'] == 493 else '100644',
                    'type': 'blob', 'sha': r['git_blob'], 'size': r['bytes']}
                   for p, r in value['files'].items() if r['mode'] in (420, 493)),
                  key=lambda r: r['path'])

def main():
    originals = ROOT / 'normal-author-001'
    index_raw = (originals / 'INPUT_TREE.json').read_bytes()
    assert pin(index_raw)['git_blob'] == '3231f0df10015142261a62ce76b6a8ffb9fb032d'
    index = json.loads(index_raw)
    assert index['source_head'] == HEAD and index['source_tree'] == BEFORE_TREE
    before_raw = (originals / 'BEFORE.json').read_bytes()
    before = json.loads(before_raw)
    after_raw = (originals / 'AFTER_GENERATE.json').read_bytes()
    assert (originals / 'AFTER_CHECK.json').read_bytes() == after_raw
    assert (originals / 'AFTER_CONTROLS.json').read_bytes() == after_raw
    after = json.loads(after_raw)
    old = sorted(index['entries'], key=lambda r: r['path'])
    assert rows_from_map(before) == old and len(old) == 11463
    assert merkle(old) == BEFORE_TREE and sum(r['size'] for r in old) == 714015979
    new = rows_from_map(after)
    assert len(new) == len(after['files']) == 11465
    previous = {r['path']: r for r in old}
    actual = {r['path']: r for r in new}
    changes = sorted(p for p in set(previous) | set(actual) if previous.get(p) != actual.get(p))
    summary = json.loads((ROOT / 'data-readback-001/SUMMARY.json').read_bytes())
    products = summary['products']
    assert changes == sorted(products) and not (set(previous) - set(actual))
    for path in changes:
        raw = (originals / 'outputs' / path).read_bytes()
        assert pin(raw) == products[path]
        assert actual[path] == {'path': path, 'mode': '100644', 'type': 'blob',
                                'sha': products[path]['git_blob'], 'size': len(raw)}
        current = ROOT / 'source' / path
        stamp = current.stat()
        assert current.read_bytes() == raw and current.stat() == stamp
    for path in set(previous) - set(changes):
        assert before['files'][path] == after['files'][path]
    after_tree = merkle(new)
    backwards = dict(actual)
    for path in changes:
        if path in previous:
            backwards[path] = previous[path]
        else:
            del backwards[path]
    assert merkle(list(backwards.values())) == BEFORE_TREE
    out = ROOT / 'source-freeze'
    out.mkdir(exist_ok=False)
    tree_raw = (json.dumps(new, indent=2, sort_keys=True) + '\n').encode()
    (out / 'SOURCE_TREE.json').write_bytes(tree_raw)
    result = {'schema': 'hepta.audit.normal1919-package-generated-source.v1',
              'status': 'EXACT_THREE_GENERATED_OUTPUTS_DATA_REVIEW_PASS',
              'parent_source': HEAD, 'parent_tree': BEFORE_TREE,
              'source_tree': after_tree, 'source_files': len(new),
              'source_bytes': sum(r['size'] for r in new),
              'exact_changed_paths': changes, 'products': products,
              'all_other_source_rows_and_physical_fields_unchanged': True,
              'full_inverse_restores_parent_tree': True,
              'index': pin(index_raw), 'source_before': pin(before_raw),
              'source_after': pin(after_raw), 'complete_tree': pin(tree_raw),
              'normal_result': pin((originals / 'RESULT.json').read_bytes()),
              'lookup_note': 'An earlier preview used a nonexistent top-level INPUT_TREE.json; this review uses the preserved original normal-author-001/INPUT_TREE.json. No product was rerun.',
              'product_or_author_or_controls_reexecuted': False,
              'whole_cold_or_installed_qualification': False,
              'generated_child_commit_created_by_this_reader': False}
    (out / 'REVIEW.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps(result, sort_keys=True))

if __name__ == '__main__':
    main()
