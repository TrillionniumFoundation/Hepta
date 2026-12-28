"""Retain first trials without carrying machine paths or private logs into the repository."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def main(work):
    failures = {}
    for key in ('integration', 'effects', 'effects2', 'replay-effects', 'effects3', 'replay-effects3'):
        body = (work / (key + '.err')).read_bytes()
        text = body.decode()
        assert 'FAILED (' in text
        cases = re.findall(r'^test_(\w+) \(tests\..+?\) \.\.\. (?:FAIL|ERROR)$', text, re.M)
        rows = {'log_sha256': sha256(body).hexdigest(), 'ran': int(re.findall(r'Ran (\d+) tests? in ', text)[-1]),
                'cases': cases, 'default_toolchain': key in ('integration', 'effects'),
                'unapproved_rocm_elf_import': 'unreviewed external import: __register_frame_info' in text,
                'missing_jsonschema': "No module named 'jsonschema'" in text,
                'dedicated_write_timeout': 'TimeoutError' in text and 'cannot_capture_ordinary_writer' in text}
        assert rows['unapproved_rocm_elf_import'] or rows['missing_jsonschema'] or rows['dedicated_write_timeout']
        failures[key] = rows
    witness = (work / 'race.log').read_bytes()
    assert b'3.12.16' in witness and b'3.54.1' in witness and b'in _check_main' in witness
    assert b'3.14.4' in witness and b'3.46.1' in witness and b'TimeoutError' in witness and witness.strip().endswith(b'READY')
    print(json.dumps({'schema': 'hepta.hia.worker-qualification-trials.v1',
                      'initial_failures': failures, 'witness_sha256': sha256(witness).hexdigest(),
                      'sqlite_3_54_1': 'BLOCKED_REPRODUCED_ON_BOTH_BUILD_ROUTES',
                      'sqlite_3_46_1': 'SINGLE_CASE_PASS', 'abi_gate_changed': False,
                      'transaction_timeout_changed': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
