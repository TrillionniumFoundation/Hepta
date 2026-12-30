# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run only the reviewed, pinned static NDK arithmetic test under Linux qemu-user."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory


def main(image):
    raw = image.read_bytes()
    pin = "a5504b08f1bdab70b9bc1aa63a28a591a8bae6d40fee0b1935652fb27de41d8a"
    if platform.system() != "Linux" or len(raw) != 359232 or sha256(raw).hexdigest() != pin:
        raise ValueError("requires pinned arithmetic test on Linux")
    version = subprocess.check_output(["qemu-aarch64", "--version"], timeout=5).splitlines()[0].decode()
    with TemporaryDirectory() as work:
        fixed = Path(work)/"math"
        fixed.write_bytes(raw)
        fixed.chmod(0o500)
        result = subprocess.run(["qemu-aarch64", fixed], input=b"", capture_output=True, timeout=30)
    if result.returncode != 0 or result.stdout != b"arithmetic-ok\n" or result.stderr:
        raise ValueError(("arithmetic", result.returncode, result.stdout[:48], result.stderr[:160]))
    print(json.dumps(dict(image=pin, host=platform.machine(), qemu=version, status=result.returncode,
                          output=result.stdout.decode().strip(), calls=67710, corpus_calls=0), sort_keys=True,
                     indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
