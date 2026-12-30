# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-link fixed folds on macOS with the actual Android NDK. No target execution."""
import base64
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from apple import need, source, digest

PIN = "a7b0b5229cb24af7bc423ed0903f5dce63737dc7825763a976dd3b03373250ec"


def main(raw, ndk, android, three):
    need(digest(raw) == PIN, "fixed folds only")
    need(digest((android/"android_elf.py").read_bytes()) ==
         "9d32c27d9bd2bb118a9471195feada3877bdc9f834ab52150ef4ca8e726df852", "ELF model")
    need(digest((three/"inspect_three.py").read_bytes()) ==
         "401639969003f4775415b395be195a2f10106d4dfe18c2c4bc07cd6084ba500c", "frame model")
    sys.path[:0] = [str(android), str(three)]
    from android_elf import FLAGS, checked_image
    data = json.loads(raw)
    bins = ndk/"toolchains/llvm/prebuilt/darwin-x86_64/bin"
    results = []
    with TemporaryDirectory(prefix="hia-wide-ndk-", dir="/tmp") as folder:
        root = Path(folder)
        env = dict(os.environ, LC_ALL="C", TMPDIR=folder, CLANG_MODULE_CACHE_PATH=folder+"/cache")

        def run(args):
            return subprocess.check_output([bins/"aarch64-linux-android24-clang", *args],
                                           cwd=root, env=env, input=b"", timeout=60)

        for n in (9, 18, 108, 128):
            obj = base64.b64decode(data[f"fold{n}-aarch64-linux-android.o"], validate=True)
            table = struct.unpack_from("<Q", obj, 40)[0]
            start, size = struct.unpack_from("<QQ", obj, table+88)
            text = obj[start:start+size]
            expected = [(text, [(f"fold{n}", True, 0, size)])]
            (root/"fold.o").write_bytes(obj)
            caller = source(n).replace("    return 0;", '    puts("pass");\n    return 0;')
            (root/"test.c").write_text("#include <stdio.h>\n"+caller)
            case = dict(arity=n, object=digest(obj), hia_text=digest(text))
            for kind in ("shared", "static"):
                run(["-O2", "-fvisibility=hidden", "-"+kind, "test.c", "fold.o", FLAGS, "-o", "test"])
                linked = (root/"test").read_bytes()
                meta = checked_image(linked, expected, shared=kind == "shared")
                case[kind] = dict(**meta, bytes=len(linked), sha256=digest(linked))
            results.append(case)
        revision = next(line.split("=", 1)[1].strip() for line in (ndk/"source.properties").read_text().splitlines()
                        if line.startswith("Pkg.Revision"))
        version = run(["--version"]).decode().split("clang version ", 1)[1].split()[0]
        return dict(clang=version, revision=revision,
                    bundle=PIN, results=results, executed=False)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).read_bytes(), *(Path(s).resolve(strict=True)
                                                          for s in sys.argv[2:])), indent=2, sort_keys=True))
