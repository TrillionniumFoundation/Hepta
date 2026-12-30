# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Pack the verified local kit, unpack it privately and rebuild the complete tools."""
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import KIT, read, digest, check


def main(kit, out):
    check(platform.system() == "Darwin" and platform.machine() == "arm64", "Darwin")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    data = {"SHA256SUMS": read(kit/"SHA256SUMS", KIT)}
    for line in data["SHA256SUMS"].decode().splitlines():
        key, name = line.split("  ")
        data[name] = read(kit/name, key)
    programs = ("hia", "hia-cross", "hia-object", "hia-scalar")
    prefix = "hia-formals-macos-arm64"
    archive = out/(prefix+".tar.xz")
    with tarfile.open(archive, "x:xz", format=tarfile.USTAR_FORMAT) as tar:
        for name, raw in sorted(data.items()):
            entry = tarfile.TarInfo(prefix+"/"+name)
            entry.size = len(raw)
            entry.mode = 0o500 if name in programs or name.endswith(".sh") else 0o400
            tar.addfile(entry, BytesIO(raw))
    # Only read names and bytes known to be in our own fixed manifest.
    folder = out/prefix
    with tarfile.open(archive, "r:xz") as tar:
        check(tar.getnames() == [prefix+"/"+p for p in sorted(data)], "manifest")
        for name, raw in data.items():
            handle = tar.extractfile(prefix+"/"+name)
            check(handle is not None and handle.read() == raw, name)
            path = folder/name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(tar.getmember(prefix+"/"+name).mode)

    def run(*args):
        return subprocess.run(args, capture_output=True, timeout=120, check=True).stdout

    for tag, owner, wire in (("HIAMAC01", "src", "mac.self"), ("HIAMAC02", "targets", "mac.cross")):
        check(run("bash", folder/"frame.sh", tag, folder/owner) == data[wire], "framing")
    run("bash", folder/"rebuild.sh", folder/"hia", folder/"mac.self", folder/"mac.cross", out/"gen")
    run("bash", folder/"bridge.sh", out/"gen", out/"extra")
    for program in programs:
        base = "gen" if program in programs[:2] else "extra"
        check((out/base/program).read_bytes() == data[program], ("rebuilt", program))
    print(json.dumps(dict(kit_manifest=KIT, archive=digest(archive.read_bytes()), files=len(data),
                          size=archive.stat().st_size, restored_programs=programs),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
