"""Cross-check the 80 existing callers on the dedicated and shared encoder products."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def main(work):
    path = work / 'selected/machine-encoding/manifest.json'
    raw = path.read_bytes()
    manifest = json.loads(raw)
    expected = sha256(raw).hexdigest()
    image = path.parent / manifest['image_path']
    if (sha256(image.read_bytes()).hexdigest() != manifest['image_sha256']
            or (work / 'qualified-z3/build/manifest.json').read_bytes() != raw
            or (work / 'qualified-z3/build' / image.name).read_bytes() != image.read_bytes()):
        raise ValueError('dedicated encoder and shared candidate differ')
    dedicated, shared = [json.loads((work / label / 'report.json').read_bytes())
                         for label in ('qualified-z3', 'shared-encoder')]
    if (dedicated['source_builder_manifest_sha256'] != sha256((work / 'builder/build.json').read_bytes()).hexdigest()
            or shared['original_development_manifest_sha256'] != expected):
        raise ValueError('caller receipts are not bound to their requested selection')
    for result in (dedicated, shared):
        if (result['status'] != 'PASS' or result['manifest'] != manifest or result['manifest_sha256'] != expected
                or result['native_image_sha256'] != manifest['image_sha256'] or result['retained_encoding_entries']
                or not result['source_stable'] or not result['manifest_image_stable']
                or not all(group['strict_pass'] for group in result['groups'])):
            raise ValueError('incomplete encoder qualification')
    def tests(data):
        return {g['label']: sorted(g['executed_ids']) for g in data['groups']}
    names = tests(shared)
    ids = [test for group in names.values() for test in group]
    if (len(ids) != 80 or len(set(ids)) != 80 or names != tests(dedicated)
            or shared['native_entries'] != dedicated['native_entries']):
        raise ValueError('selected caller or operation differences')
    print(json.dumps({'schema': 'hepta.hia.candidate-encoder-consumers.v1', 'status': 'PASS',
                      'dedicated_scope': dedicated['scope'], 'shared_scope': shared['scope'],
                      'manifest_sha256': expected, 'image_sha256': manifest['image_sha256'],
                      'same_unique_tests': len(ids), 'native_operations_per_run': sum(shared['native_entries'].values()),
                      'retained_entries': [], 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
