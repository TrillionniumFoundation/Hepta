"""Run the two pinned affine objects on supported local hosts, with an independent oracle."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import subprocess
import tempfile
import zipfile

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

# Derived once from Hepta 6ea8a58c4eb0f5a3d6ab760d8e3dd6fc1cfc06d8.
SOURCE_SHA256 = '3d1b2c288a72805f9fbc926de4d152bb9d01245e3166b6b57e4d86fdf3387f98'
CORE_SHA256 = 'ce65aad9182733c56ec09ca820d45d7d9231c6b9a1c223ac3a3f8db8dd987135'
TARGETS = {
    ('Darwin', 'arm64'): ('arm64-apple-macos13', '6792000aaaf33a0578ca0444525b595dd9271dd07bf2a64ec46ec35ca263c19b'),
    ('Linux', 'x86_64'): ('x86_64-unknown-linux-gnu', 'c165460c2473e3361f5f2f68e117335a390fb893daac5d8ed5ae4cc64704fb82'),
}
CALLER = b"""#include <stdint.h>
#include <stdio.h>
extern uint32_t affine(uint32_t, uint32_t, uint32_t);
int main(void) {
    uint32_t args[3], out;
    while (fread(args, sizeof(args), 1, stdin) == 1) {
        out = affine(args[0], args[1], args[2]);
        if (fwrite(&out, 4, 1, stdout) != 1) return 2;
    }
    return ferror(stdin) || fflush(stdout);
}
"""

def select():
    key = (platform.system(), platform.machine())
    if key[0] == 'Linux' and platform.libc_ver()[0] != 'glibc':
        raise ValueError('requires glibc')
    if key[0] == 'Darwin' and int(platform.mac_ver()[0].split('.')[0]) < 13:
        raise ValueError('requires macOS 13 or later')
    if key not in TARGETS:
        raise ValueError('no qualified caller for this target')
    return TARGETS[key]

def cases():
    edge = [0, 1, 2, 255, 256, 65535, 1 << 31, (1 << 31) - 1, (1 << 32) - 1]
    for x in edge:
        for m in edge:
            for b in edge:
                yield x, m, b
    for i in range(65536):
        raw = hashlib.sha256(b'hia-affine-v1' + i.to_bytes(4, 'little')).digest()
        yield tuple(int.from_bytes(raw[j:j+4], 'little') for j in (0, 4, 8))

def check(obj):
    target, pin = select()
    if digest(obj) != pin:
        raise ValueError('wrong object bytes')
    data, expected = bytearray(), bytearray()
    for x, m, b in cases():
        for value in (x, m, b):
            data.extend(value.to_bytes(4, 'little'))
        expected.extend(((x*m + b - 1) % (1 << 32)).to_bytes(4, 'little'))
    with tempfile.TemporaryDirectory(prefix='hia-affine-') as tmp:
        root = Path(tmp)
        (root / 'caller.c').write_bytes(CALLER)
        (root / 'affine.o').write_bytes(obj)
        subprocess.run(['/usr/bin/cc', '-std=c11', '-O2', 'caller.c', 'affine.o', '-o', 'caller'],
                       cwd=root, timeout=40, check=True)
        image = digest((root / 'caller').read_bytes())
        output = subprocess.run([str(root / 'caller')], cwd=root, input=bytes(data), stdout=subprocess.PIPE,
                                check=True, timeout=20).stdout
        if output != expected or len(output) != 66265 * 4:
            raise ValueError('word mismatch or incomplete return stream')
        if digest((root / 'caller').read_bytes()) != image or (root / 'affine.o').read_bytes() != obj:
            raise ValueError('changed files')
    return dict(schema='hepta.hia.affine-sample.v1', source_sha256=SOURCE_SHA256, core_sha256=CORE_SHA256,
                target=target, object_sha256=pin, caller_sha256=digest(CALLER), image_sha256=image,
                input_sha256=digest(data), output_sha256=digest(output), matched=len(output)//4,
                host_attested=False, in_memory_bytes_verified=False, release_qualified=False)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    args = parser.parse_args()
    target, _ = select()
    with zipfile.ZipFile(args.bundle) as z:
        def read(name):
            if z.namelist().count(name) != 1 or z.getinfo(name).file_size > 4096:
                raise ValueError('unexpected member')
            return z.read(name)
        if digest(read('source.hepta')) != SOURCE_SHA256 or digest(read('program.core.hepta')) != CORE_SHA256:
            raise ValueError('source or Core mismatch')
        print(json.dumps(check(read(target + '.o')), sort_keys=True))

if __name__ == '__main__':
    main()
