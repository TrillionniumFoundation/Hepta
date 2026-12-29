"""Compare all tracked assembly inputs on x86 and a QEMU ARM64 host without running outputs."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def pin(raw):
    return sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compare(root, host, arm, qemu, jobs=3):
    root, host, arm, qemu = [Path(p).resolve(strict=True) for p in (root, host, arm, qemu)]

    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args], text=True).strip()

    def identity():
        require(not git("diff", "--name-only"), "unstaged source change")
        require(pin(host.read_bytes()) == "6fad199ad6e0f7b7c0e1bc3cc893d4c6b04146bf83995b8cea0f0fa2feec9cd4", "host")
        require(pin(arm.read_bytes()) == "463470676334f6d15ab87ee3d1ff43b8df4cd690b61ba385589c1eba64cc0f90", "ARM")
        return git("write-tree"), pin(qemu.read_bytes())

    before = identity()
    paths = git("ls-files", "--", "*.hepta").splitlines()
    with TemporaryDirectory(prefix="hia-asm-arm-cross-") as tmp:
        def row(name):
            src = (root / name).read_bytes()
            if src.lstrip().startswith(b"{"):
                return None

            def run(argv):
                p = subprocess.run(argv, input=src, capture_output=True, cwd=tmp, timeout=30, env={"PATH": ""})
                require(p.returncode in (0, 2, 3) and not p.stderr and bool(p.stdout) == (p.returncode == 0),
                        "terminal " + name + " " + str(p.returncode))
                return p.returncode, p.stdout

            x86 = run([host])
            android = run([qemu, arm])
            require(x86 == android, "different output or status " + name)
            return [name, pin(src), x86[0], len(x86[1]), pin(x86[1])]

        rows = []
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for item in pool.map(row, paths):
                if item:
                    rows.append(item)
                    if len(rows) % 50 == 0:
                        print("matched", len(rows), file=sys.stderr, flush=True)
    require(before == identity(), "source or tool changed")
    return {"tree": before[0], "qemu_sha256": before[1], "x86_assembler_sha256": pin(host.read_bytes()),
            "arm_assembler_sha256": pin(arm.read_bytes()), "driver_sha256": pin(Path(__file__).read_bytes()),
            "tracked_hepta": len(paths), "json_separate": len(paths) - len(rows), "matched": len(rows),
            "status_counts": dict(Counter(x[2] for x in rows)), "outputs_executed": False,
            "android_device_execution": False, "arm_host": "qemu-aarch64",
            "records_sha256": pin(json.dumps(rows, separators=(",", ":")).encode()),
            "refused": [x[0] for x in rows if x[2] != 0]}


if __name__ == "__main__":
    print(json.dumps(compare(*sys.argv[1:]), sort_keys=True, indent=2))
