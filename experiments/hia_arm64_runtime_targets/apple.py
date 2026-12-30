# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Local macOS execution of synthetic folds only. iOS device SDK link only."""
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

PIN = "e3c6404a25c5cddc06b55aa2a6034be1d0ff6dc41cd8840d7d90f9b130a0cbb3"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def text(data, device, linked):
    need(data[:8] == bytes.fromhex("cffaedfe0c000001"), "arm64")
    kind, count = struct.unpack_from("<II", data, 12)
    need(kind == ((6 if device else 2) if linked else 1), "file type")
    body, build = None, None
    start = 32
    for _ in range(count):
        tag, size = struct.unpack_from("<II", data, start)
        if tag == 0x19:
            for i in range(struct.unpack_from("<I", data, start+64)[0]):
                pos = start+72+80*i
                if data[pos:pos+7] == b"__text\0":
                    n, at = struct.unpack_from("<QI", data, pos+40)
                    body = data[at:at+n]
        if tag == 0x32:
            build = struct.unpack_from("<II", data, start+8)
        start += size
    need(build == ((2, 16 << 16) if device else (1, 13 << 16)), "platform and minimum")
    need(body and len(body) % 4 == 0, "text bytes")
    return body


def source(n):
    args = ",".join("unsigned" for _ in range(n))
    values = ",".join(f"x[{i}]" for i in range(n))
    return (f"extern unsigned fold{n}({args});\n#define N {n}\n"
            f"#define F(x) fold{n}({values})\n"+"""
int main(void) {
    unsigned x[N], seed = 0xb721d419u;
    for (unsigned r=0; r<N+66; ++r) {
        unsigned expected = 0;
        for (unsigned i=0; i<N; ++i) {
            seed = seed*1664525u + 1013904223u;
            x[i] = r<N ? (r==i ? 0x80000101u+i : 0)
                 : r==N ? 0u : r==N+1 ? ~0u : seed;
            expected = expected*33u + x[i];
        }
        if (F(x) != expected) return 1;
    }
    return 0;
}
""")


def main(raw):
    need(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    need(digest(raw) == PIN, "fixed folds only")
    data = json.loads(raw)
    results = []
    with TemporaryDirectory(prefix="hia-wide-arm-", dir="/tmp") as folder:
        root = Path(folder)
        env = dict(os.environ, LC_ALL="C", TMPDIR=folder, CLANG_MODULE_CACHE_PATH=folder+"/cache")

        def run(args):
            return subprocess.check_output(args, cwd=root, env=env, input=b"", timeout=60)

        for device, name, target in [(False, "macosx", "arm64-apple-macos13"),
                                     (True, "iphoneos", "arm64-apple-ios16.0")]:
            sdk = run(["/usr/bin/xcrun", "--sdk", name, "--show-sdk-path"]).decode().strip()
            version = run(["/usr/bin/xcrun", "--sdk", name, "--show-sdk-version"]).decode().strip()
            for n in (9, 18, 108, 128):
                obj = base64.b64decode(data[f"fold{n}-{target}.o"], validate=True)
                code = text(obj, device, False)
                (root/"fold.o").write_bytes(obj)
                (root/"test.c").write_text(source(n))
                product = "test.dylib" if device else "test"
                mode = ["-dynamiclib"] if device else []
                run(["/usr/bin/clang", "-O2", "-target", target, "-isysroot", sdk, *mode,
                     "test.c", "fold.o", "-o", product])
                section = text((root/product).read_bytes(), device, True)
                need(section.count(code) == 1, "linked HIA body")
                if not device:
                    need(run(["./test"]) == b"", "unexpected output")
                results.append(dict(arity=n, target=target, sdk=version, object=digest(obj),
                                    linked_text=digest(section), hia_text=digest(code),
                                    ran=not device, vectors=0 if device else n+66))
        return dict(compiler=run(["/usr/bin/clang", "--version"]).decode().splitlines()[0],
                    os=platform.mac_ver()[0], bundle=PIN, results=results,
                    executed_corpus=0, vectors=sum(x["vectors"] for x in results))


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).read_bytes()), sort_keys=True, indent=2))
