"""Link the fixed HIA Android inputs against the NDK. No device interaction."""
import base64
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

PIN = 'cef27ab7cc0d1fb30f950d521bcbf8ea0041cae536e384f5fa8dc10d84b6f760'


def require(condition, why):
    if not condition:
        raise ValueError(why)


def check_elf(image, rows):
    require(image[:7] == b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH', image, 16) == (3, 183),
            'little endian AArch64 ELF64 PIE')
    phoff, shoff = struct.unpack_from('<QQ', image, 32)
    phsize, phnum, shsize, shnum = struct.unpack_from('<HHHH', image, 54)
    require(phsize == 56 and shsize == 64 and 0 < phnum <= 128 and 0 < shnum <= 256, 'tables')
    programs = [struct.unpack_from('<IIQQQQQQ', image, phoff + i * phsize) for i in range(phnum)]
    require([image[p[2]:p[2]+p[5]] for p in programs if p[0] == 3] == [b'/system/bin/linker64\0'],
            'Android dynamic loader')
    sections = [struct.unpack_from('<IIQQQQIIQQ', image, shoff + i * shsize) for i in range(shnum)]
    symtab, = [s for s in sections if s[1] == 2]
    require(symtab[9] == 24 and symtab[5] % 24 == 0, 'symbol sizes')
    strings = sections[symtab[6]]
    names = image[strings[4]:strings[4]+strings[5]]
    seen = set()
    for off in range(symtab[4], symtab[4] + symtab[5], 24):
        index, info, _, si, ptr, length = struct.unpack_from('<IBBHQQ', image, off)
        name = names[index:].split(b'\0', 1)[0].decode()
        if name not in rows:
            continue
        expected = bytes.fromhex(rows[name][1])
        require(name not in seen and info == 18 and length == len(expected), name)
        section = sections[si]
        require(section[2] & 4 and section[3] <= ptr and ptr+length <= section[3]+section[5], name)
        segment, = [p for p in programs if p[0] == 1 and p[1] == 5 and
                    p[3] <= ptr and ptr+length <= p[3]+p[5]]
        at = segment[2] + ptr - segment[3]
        require(at == section[4] + ptr - section[3] and image[at:at+length] == expected, name)
        seen.add(name)
    require(seen == set(rows), 'linked symbols')
    return len(seen)


def observe(payload, clang):
    raw = zlib.decompress(base64.b64decode(payload.strip(), validate=True))
    require(hashlib.sha256(raw).hexdigest() == PIN, 'fixture identity')
    require(clang.name == 'aarch64-linux-android26-clang' and clang.is_absolute(), 'NDK target')
    caller, rows = json.loads(raw)
    with tempfile.TemporaryDirectory(prefix='hia-ndk-') as folder:
        work = Path(folder)
        (work / 'probe.c').write_text(caller, encoding='ascii')
        inputs = []
        for name, (obj, _) in rows.items():
            path = work / (name + '.o')
            path.write_bytes(bytes.fromhex(obj))
            inputs.append(path.name)
        compiler = subprocess.check_output([clang, '--version'], text=True, timeout=15).splitlines()[0]
        result = subprocess.run([clang, '-O2', '-Werror', '-fPIE', '-pie', '-Wl,--build-id=none',
                                 '-Wl,-z,defs', 'probe.c', *inputs, '-o', 'probe'],
                                cwd=work, capture_output=True, timeout=60)
        require(not result.returncode and not result.stderr, result.stderr[:400])
        image = (work / 'probe').read_bytes()
        return dict(input_sha256=PIN, android_api=26, matched_functions=check_elf(image, rows),
                    compiler=compiler, image_sha256=hashlib.sha256(image).hexdigest(),
                    loader='/system/bin/linker64', android_installed=False, android_executed=False)


if __name__ == '__main__':
    print(json.dumps(observe(sys.stdin.buffer.read(32768), Path(sys.argv[1])), sort_keys=True, indent=2))
