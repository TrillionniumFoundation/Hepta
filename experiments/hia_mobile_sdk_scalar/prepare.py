"""Build a deterministic, small SDK input stream on the Linux G3 host."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_ios_arm64_scalar import emit_ios_arm64_scalar_object
from hepta.hia_program import verify_program
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures, CTYPE


def digest(data):
    return hashlib.sha256(data).hexdigest()


def native(work, tag, source):
    result = subprocess.run([work / 'command'], input=tag + b'\n' + source, capture_output=True,
                            env={'PATH': '', 'LC_ALL': 'C'}, timeout=10, check=True)
    if result.stderr or not result.stdout:
        raise ValueError('native result shape')
    return result.stdout


def main(work, android):
    experiment = HERE.parent / 'hia_arm64_scalar_command'
    pins = dict(reversed(line.split()) for line in (experiment / 'products.sha256').read_text().splitlines())
    if digest((work / 'command').read_bytes()) != pins['command']:
        raise ValueError("native command identity")
    data = {}
    declarations, calls = ['#include <stdint.h>'], []
    for row in fixtures():
        src = canonical(row['document'])
        core = verify_program(src)
        name, typ = row['name'], CTYPE[row['type']]
        ios = native(work, b'ios16.0', src)
        mac = native(work, b'macos13', src)
        elf = native(work, b'android', src)
        linux = native(work, b'linux64', src)
        hosted = emit_macos_arm64_scalar_object(core)
        hosted_ios = emit_ios_arm64_scalar_object(core)
        hosted_android = emit_android_arm64_scalar_object(core)
        if (ios != hosted_ios.object_bytes or mac != hosted.object_bytes or
                elf != hosted_android.object_bytes or linux != elf or
                hosted.text_bytes != hosted_ios.text_bytes or hosted_android.text_bytes != hosted.text_bytes):
            raise ValueError('object or program disagreement')
        count = len(row['document']['functions'][0]['params'])
        declarations.append('extern %s %s(%s);' % (typ, name, ','.join([typ] * count) or 'void'))
        data[name] = ([elf.hex(), hosted.text_bytes.hex()] if android else
                      [mac.hex(), ios.hex(), hosted.text_bytes.hex()])
        for case in row['cases']:
            args = ','.join('UINT64_C(%s)' % n for n in case['arguments'])
            calls.append('if (%s(%s) != UINT64_C(%s)) return 1;' % (name, args, case['expected']))
    if len(calls) != 868 or len(data) != 11:
        raise ValueError('case count')
    source = '\n'.join(declarations + ['int main(void) {'] + calls + ['return 0;', '}', ''])
    raw = json.dumps([source, data], separators=(',', ':'), sort_keys=True).encode('ascii')
    print(digest(raw), file=sys.stderr)
    print(base64.b64encode(zlib.compress(raw, 9)).decode('ascii'))


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[2] not in ("apple", "android"):
        raise SystemExit("expected a private native build directory and apple or android")
    main(Path(sys.argv[1]).resolve(), sys.argv[2] == "android")
