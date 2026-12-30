"""Compare supplied ARM64 relocatables to the exact inputs of prior SDK checks."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zlib import decompress

HERE = Path(__file__).resolve().parent
SDK = HERE.parent / 'hia_mobile_sdk_scalar'


def need(condition, what):
    if not condition:
        raise ValueError(what)


def check(work):
    recorded = json.loads((HERE / 'result.json').read_bytes())['programs']
    expected = {r['name']: r['objects'] for r in recorded}
    need(len(expected) == len(recorded) == 11, 'portable corpus')
    result = {}
    for kind, receipt, targets in (
        ('apple', 'sdk', ['arm64-apple-macos13', 'arm64-apple-ios16.0']),
        ('android', 'ndk', ['aarch64-linux-android']),
    ):
        p = subprocess.run([sys.executable, '-IB', SDK / 'prepare.py', work, kind],
                           check=True, capture_output=True, timeout=60)
        stream = decompress(b64decode(p.stdout.strip(), validate=True))
        digest = sha256(stream).hexdigest()
        source = json.loads((SDK / (receipt + '.json')).read_bytes())
        need(digest == source['input_sha256'] == p.stderr.strip().decode('ascii'), kind)
        _, objects = json.loads(stream)
        need(set(objects) == set(expected), kind)
        for name, items in objects.items():
            need(len(items) == len(targets) + 1, name)
            for target, body in zip(targets, items[:-1], strict=True):
                need(sha256(bytes.fromhex(body)).hexdigest() == expected[name][target], (name, target))
            if kind == 'android':
                need(expected[name][targets[0]] == expected[name]['aarch64-unknown-linux-gnu'], name)
        result[kind] = {'sdk_input_sha256': digest, 'matches': len(objects) * len(targets)}
    return {'sdk_reexecuted': False, 'inputs': result}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: sdk.py BUILD_ARM_DIRECTORY')
    print(json.dumps(check(Path(sys.argv[1]).resolve(strict=True)), indent=2, sort_keys=True))
