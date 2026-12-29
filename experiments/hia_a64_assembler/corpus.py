"""Check tracked HIA input on the private ARM64 profile without executing its products."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT, APP, QEMU = [Path(arg).resolve(strict=True) for arg in sys.argv[1:4]]
sys.path.insert(0, str(ROOT / "experiments/hia_a64_assembler"))
from qualify_arm import ASM, checked, need, oracle, pin, record


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip()


def identity():
    need(not git("diff", "--name-only"), "unstaged change")
    checked(APP, ASM)
    return git("write-tree"), pin(QEMU.read_bytes())


def inspect(task):
    path, cwd = task
    raw = (ROOT / path).read_bytes()
    if raw.lstrip().startswith(b"{"):
        return None
    row = {"path": path, "source": record(raw), "selfhost_exec": raw.splitlines()[0].endswith(b" selfhost_exec")}
    try:
        expected = oracle(raw)
    except ValueError as exc:
        row.update(status="outside_profile", reason=str(exc).split(" ")[0])
        return row
    checked(APP, ASM)
    p = subprocess.run([QEMU, APP], input=raw, capture_output=True, cwd=cwd, env={"PATH": ""}, timeout=60)
    need(not p.stderr and p.returncode in (0, 2, 3) and bool(p.stdout) == (p.returncode == 0),
         "unexpected exit " + path)
    if p.returncode:
        return dict(row, status="arm_refused", code=p.returncode)
    need(p.stdout == expected, "different output " + path)
    return dict(row, status="identical", output=record(p.stdout))


def main():
    before = identity()
    names = git("ls-files", "--", "*.hepta").splitlines()
    names.sort(key=lambda p: (not (ROOT / p).read_bytes().splitlines()[0].endswith(b" selfhost_exec"), p))
    results = []
    with TemporaryDirectory(prefix="hia-native-arm-corpus-") as temp:
        with ProcessPoolExecutor(max_workers=2) as pool:
            for item in pool.map(inspect, ((name, temp) for name in names)):
                if item is None:
                    continue
                results.append(item)
                if len(results) % 15 == 0 or len(results) == 85:
                    print(len(results), dict(Counter(row["status"] for row in results)), file=sys.stderr, flush=True)
    need(before == identity(), "changing inputs")
    results.sort(key=lambda item: item["path"])
    ok = [r for r in results if r["status"] == "identical"]
    doc = dict(schema="hia.experimental.arm64-native-corpus.v1", tree=before[0],
               qemu_sha256=before[1], assembler_sha256=ASM, driver_sha256=pin(Path(__file__).read_bytes()),
               tracked=len(names), assembly=len(results), json_separate=len(names)-len(results),
               status_counts=dict(Counter(r["status"] for r in results)),
               explicit_selfhost_exec=dict(Counter(r["status"] for r in results if r["selfhost_exec"])),
               rows_sha256=pin(json.dumps(results, sort_keys=True, separators=(",", ":")).encode()),
               original_source_bytes=sum(r["source"]["bytes"] for r in ok),
               equal_elf_bytes=sum(r["output"]["bytes"] for r in ok),
               rows=[r for r in results if r["status"] != "identical"],
               device_execution=False, outputs_executed=False, host="QEMU ARM64",
               scope="The checked command also requires selfhost_exec. Other modules are private encoding trials only.")
    print(json.dumps(doc, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
