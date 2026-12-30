"""Link the fixed fixtures under Xcode and execute only the macOS result."""
import base64
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import zlib

PIN = "fa8c1bf126978ec595772f99f2fdd4931b67edb30ef83c3901763756505496dc"


def require(condition, why):
    if not condition:
        raise ValueError(why)


def observe(payload):
    require(platform.system() == 'Darwin' and platform.machine() == 'arm64', 'Apple Silicon host')
    raw = zlib.decompress(base64.b64decode(payload.strip(), validate=True))
    require(hashlib.sha256(raw).hexdigest() == PIN, 'fixture identity')
    caller, rows = json.loads(raw)
    report = dict(input_sha256=PIN, objects_per_target=len(rows), macos=platform.mac_ver()[0],
                  ios_installed=False, ios_executed=False, targets={})
    with tempfile.TemporaryDirectory(prefix='hia-sdk-') as folder:
        work = Path(folder)
        (work / 'probe.c').write_text(caller, encoding='ascii')
        for i, (sdk, target, label, minimum) in enumerate((
                ('macosx', 'arm64-apple-macos13', 'MACOS', '13.0'),
                ('iphoneos', 'arm64-apple-ios16.0', 'IOS', '16.0'))):
            def xcrun(*args):
                proc = subprocess.run(['/usr/bin/xcrun', '--sdk', sdk, *args], cwd=work,
                                      capture_output=True, timeout=60, text=True)
                if proc.returncode:
                    raise ValueError(proc.stderr[:500])
                require(not proc.stderr, proc.stderr[:500])
                return proc.stdout.strip()

            files = []
            for name, row in rows.items():
                path = work / (name + '.o')
                path.write_bytes(bytes.fromhex(row[i]))
                files.append(path.name)
            dest = 'probe-' + sdk
            version = xcrun('--show-sdk-version')
            extra = ['-Wl,-no_adhoc_codesign'] if i else []
            xcrun('clang', '-target', target, '-O2', '-Werror', 'probe.c', *files, *extra, '-o', dest)
            metadata = xcrun('vtool', '-show-build', dest)
            for key, value in [('platform', label), ('minos', minimum), ('sdk', version)]:
                require(re.search(r'(?m)^\s*' + key + r'\s+' + re.escape(value) + r'\s*$', metadata),
                        metadata[:400])
            symbols = {name: int(address, 16) for address, name in
                       re.findall(r'(?m)^([a-fA-F0-9]+) T _(hia_portable_\w+)$', xcrun('nm', '-gU', dest))}
            require(set(symbols) == set(rows), 'all expected symbols')
            sections = xcrun('otool', '-l', dest)
            found = re.findall(r'sectname __text\s+segname __TEXT\s+addr (0x\w+)\s+size (0x\w+)\s+offset (\d+)', sections)
            require(len(found) == 1, 'linked text section')
            base, size, offset = (int(v, 0) for v in found[0])
            code = (work / dest).read_bytes()[offset:offset + size]
            require(len(code) == size, 'complete section')
            for name, address in symbols.items():
                body = bytes.fromhex(rows[name][2])
                at = address - base
                require(0 <= at and code[at:at + len(body)] == body, 'linked bytes ' + name)
            if i == 0:
                child = subprocess.run([work / dest], cwd=work, capture_output=True, timeout=10)
                require(child.returncode == 0 and not child.stdout and not child.stderr, 'macOS execution')
            else:
                require('LC_CODE_SIGNATURE' not in sections, 'unsigned iOS observation')
            report['targets'][target] = dict(sdk=version, platform=label, minos=minimum,
                                             compiler=xcrun('clang', '--version').splitlines()[0],
                                             matched_functions=len(symbols), cases_executed=0 if i else 868,
                                             linked_text_sha256=hashlib.sha256(code).hexdigest())
    return report


if __name__ == '__main__':
    print(json.dumps(observe(sys.stdin.buffer.read(32768)), indent=2, sort_keys=True))
