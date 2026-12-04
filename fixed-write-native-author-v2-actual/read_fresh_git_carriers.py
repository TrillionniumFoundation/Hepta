"""Verify fresh carrier bodies and repeat the complete raw author read."""
from pathlib import Path
import base64
import hashlib
import json
import runpy
import time

HERE = Path(__file__).resolve().parent
FRESH = Path('/tmp/hia-fixedwrites-author-v2-fresh-git-a0c846c577cc-v1')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def main():
    started = time.monotonic_ns()
    index = json.loads((HERE / 'custody-index.json').read_bytes())
    parts = []
    for sequence, expected in enumerate(index['carriers']):
        raw = (FRESH / ('carrier-%04d.json' % sequence)).read_bytes()
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256', 'git_blob')}
        carrier = json.loads(raw)
        assert carrier['sequence'] == sequence and carrier['offset'] == sum(map(len, parts))
        assert carrier['packet_sha256'] == index['packet']['sha256'] and carrier['encoding'] == 'base64'
        body = base64.b64decode(carrier['content'], validate=True)
        assert pin(body) == carrier['raw'] == expected['raw'] and len(body) <= 524288
        parts.append(body)
    complete = b''.join(parts)
    assert len(parts) == 6 and pin(complete) == index['packet']
    (FRESH / 'complete-actual-author-evidence.tar.xz').write_bytes(complete)
    original_index = (HERE / 'evidence-index.json').read_bytes()
    assert pin(original_index) == index['original_index']
    (FRESH / 'evidence-index.json').write_bytes(original_index)
    reader = HERE / 'read_actual_author.py'
    own_source = reader.read_bytes()
    namespace = runpy.run_path(str(reader))
    namespace['main'].__globals__['ROOT'] = FRESH
    namespace['main']()
    raw_result = (FRESH / 'local-complete-readback.json').read_bytes()
    result = json.loads(raw_result)
    assert result['passed'] and result['members'] == 266 and result['raw_bytes'] == 55586752
    report = {'schema': 'hepta.fixed-write.author-fresh-git-complete-readback.v1', 'passed': True,
              'carriers': len(parts), 'archive': pin(complete), 'members': result['members'],
              'raw_bytes': result['raw_bytes'], 'all_sha_git_blobs_and_modes_verified': True,
              'independent_full_reader': pin(own_source), 'actual_full_readback': pin(raw_result),
              'candidate_tree_recomputed': result['candidate_tree_recomputed'],
              'native_executed': False, 'elapsed_ns': time.monotonic_ns() - started}
    (HERE / 'fresh-git-complete-readback.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
