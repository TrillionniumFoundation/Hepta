"""Root peer read of the fixed public emitter records; no Lean/HIA calls."""
from pathlib import Path
import hashlib
import json
import time

ROOT = Path('/tmp/hia-root-recovery-38b4-001')
SOURCE = Path('/workspace/scratch/38b49c2e4241/platform-emitter-semantics-001')


def observe(path):
    before = path.stat()
    body = path.read_bytes()
    after = path.stat()
    physical = lambda s: [s.st_dev, s.st_ino, s.st_mode, s.st_nlink,
                          s.st_uid, s.st_gid, s.st_size, s.st_mtime_ns, s.st_ctime_ns]
    assert physical(before) == physical(after), str(path)
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest(),
            'physical': physical(after)}


def main():
    start = time.monotonic_ns()
    original_path = SOURCE / 'verify_public_emitter.py'
    original = original_path.read_text()
    replacements = [
        ('ROOT = Path(__file__).resolve().parent',
         'ROOT = Path(' + repr(str(SOURCE)) + ')'),
        ("(ROOT / 'PUBLIC_RECEIPT.json').write_text",
         "(Path('/tmp/hia-root-recovery-38b4-001') / 'PROOF38_ROOT_COMPLETE_READBACK.json').write_text"),
    ]
    derived = original
    for before, after in replacements:
        assert derived.count(before) == 1
        derived = derived.replace(before, after)
    restored = derived
    for before, after in reversed(replacements):
        assert restored.count(after) == 1
        restored = restored.replace(after, before)
    assert restored == original
    derived_path = ROOT / 'proof38_public_reader_root.py'
    derived_path.write_text(derived)

    fresh_path = ROOT / 'PROOF38_AND_EMIT64_PUBLIC_INPUTS.json'
    fresh = json.loads(fresh_path.read_bytes())['proof']
    cached = {row['kind']: json.loads(row['raw'])
              for row in json.loads((SOURCE / 'PUBLIC_METADATA_RAW.json').read_bytes())}
    fresh_commit = json.loads(fresh['commit']['structuredContent']['content'])
    assert fresh_commit == cached['commit']
    fresh_tree = json.loads(fresh['tree']['structuredContent']['content'])
    assert fresh_tree['sha'] == fresh_commit['sha'] == '574999215deed3d82f443867ae2c92f00e2c7346'
    assert cached['tree']['sha'] == fresh_commit['tree']['sha'] == '519d04c1fb5a3446b7310031f0e642283a6b86b6'
    for tree in (fresh_tree, cached['tree']):
        assert tree['url'] == 'https://api.github.com/repos/TrillionniumFoundation/Hepta/git/trees/' + tree['sha']
        assert tree['truncated'] is False
    assert {k: v for k, v in fresh_tree.items() if k not in ('sha', 'url')} == {
        k: v for k, v in cached['tree'].items() if k not in ('sha', 'url')}
    for path, row in fresh['files'].items():
        assert row['encoding'] == 'utf-8'
        body = row['content'].encode()
        assert hashlib.sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest() == row['sha']
        assert body == (SOURCE / path).read_bytes()

    plan = json.loads((SOURCE / 'PUBLICATION_PLAN.json').read_bytes())
    inputs = {SOURCE / row['path'] for row in plan['files']}
    inputs.update(SOURCE.glob('PUBLIC_BODIES_*.json'))
    inputs.update({original_path, SOURCE / 'PUBLICATION_PLAN.json',
                   SOURCE / 'PUBLIC_METADATA_RAW.json', SOURCE / 'EXPECTED_PUBLIC_TREE.json',
                   SOURCE / 'PUBLIC_RECEIPT.json', SOURCE / 'checkpoint002/ORIGINALS.tar.gz',
                   SOURCE.parent / 'platform-private-offset-001/PUBLIC_COMPLETE_READBACK.json',
                   fresh_path, derived_path, Path(__file__)})
    before = {str(path): observe(path) for path in sorted(inputs)}
    exec(compile(derived, str(derived_path), 'exec'),
         {'__file__': str(derived_path), '__name__': '__main__'})
    after = {str(path): observe(path) for path in sorted(inputs)}
    assert before == after
    result = json.loads((ROOT / 'PROOF38_ROOT_COMPLETE_READBACK.json').read_bytes())
    assert result['passed'] and result['printed_theorem_records'] == 38
    peer = {'schema': 'hepta.audit.root-emitter-38-readback.v1', 'passed': True,
            'original_reader': observe(original_path), 'derived_reader': observe(derived_path),
            'reader_source_full_inverse': True, 'changes_only_root_and_output_path': True,
            'fresh_primary_commit_and_full_recursive_rows_equal_to_all_body_custody_metadata': True,
            'fresh_tree_response_sha_and_url_echo_requested_commit_ref': True,
            'resolved_tree_bound_by_exact_commit_and_full_merkle_recomputation': True,
            'prior_data_reader_failure_retained': 'proof38-root-attempt001/FAILURE.json',
            'fresh_primary_complete_source_bodies': len(fresh['files']),
            'complete_before_after_inputs': len(before),
            'complete_before_after_bytes': sum(row['bytes'] for row in before.values()),
            'all_input_bytes_and_physical_identities_unchanged': True,
            'new_lean_hia_or_native_calls': 0,
            'working_copy_before_historical_call_independently_observed': False,
            'inputs_before': before, 'inputs_after': after,
            'complete_public_original_readback_result': observe(ROOT / 'PROOF38_ROOT_COMPLETE_READBACK.json'),
            'elapsed_ns': time.monotonic_ns() - start}
    (ROOT / 'PROOF38_ROOT_PEER.json').write_text(json.dumps(peer, indent=2, sort_keys=True) + '\n')
    print(json.dumps({key: value for key, value in peer.items()
                      if key not in ('inputs_before', 'inputs_after')}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
