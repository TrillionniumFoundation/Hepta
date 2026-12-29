"""Compare rebuilt ARM64 assemblers and exercise only pinned x86-64 outputs on Linux."""
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.hia_assembler_android.build import (
    EXPECTED, HERE, PIN, PRODUCT, ROOT, SEED, inputs, need, pin, test_cases,
)

CALLERS = {
    "sum": (HERE / "trial.c", "b6fe2d9a8a9ba0c866c521059a075a96482b1d7824ab68ce5fb27c1bcc8d6eb6",
            "65536/65536 byte pairs passed"),
    "adjust": (ROOT / "examples/hia_assembler/probe.c",
               "8741947042d2823ebf51cdf33d2af51f6d68062e2b2baabbaeb9bb7b72254c92",
               "512 scalar ABI checks passed"),
}


def compare(emulated, physical):
    inputs()
    products = {}
    receipts = []
    for root in (emulated, physical):
        report = json.loads((root / "report.json").read_bytes())
        need(report["inputs_sha256"] == PIN and report["status"] == "PASS"
             and report["cold_compiler_sha256"] == SEED and report["packer_refusals"] == 3,
             "build identity")
        found = {"hia-as-android": (root / "hia-as-android").read_bytes()}
        need(pin(found["hia-as-android"]) == PRODUCT, "assembler hash")
        for case, row in zip(test_cases(), report["cases"], strict=True):
            name, raw, _, status = case
            need(row["input_sha256"] == pin(raw) and row["input_bytes"] == len(raw)
                 and row["name"] == name and row["status"] == status, "input " + name)
            if not status:
                artifact = (root / (name + ".x86")).read_bytes()
                need((len(artifact), pin(artifact)) == EXPECTED[name], "x86 identity " + name)
                found[name] = artifact
            else:
                artifact = b""
            need(row["output_sha256"] == pin(artifact) and row["output_bytes"] == len(artifact),
                 "output " + name)
        need(not products or products == found, "emulated and physical artifacts differ")
        products = found
        receipts.append(report)
    left, right = receipts
    need(left["execution"] == "qemu-aarch64 Linux user emulation"
         and right["execution"] == "physical USB Android arm64-v8a API 36 development shell"
         and left["cases"] == right["cases"] and left["stages"] == right["stages"], "run scope")
    for name in ("compiler_session", "standalone_session"):
        stage = right[name]
        need(stage["cleanup_confirmed"] is True and stage["pin_rechecked"] is True
             and stage["abi"] == "arm64-v8a" and stage["api"] == 36, "USB cleanup")
    need(right["standalone_session"]["sha256_checks"] == 2 * len(right["cases"]),
         "before and after device file identity")
    return products


def check_linux(products):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    with TemporaryDirectory(prefix="hia-android-return-") as name:
        tmp = Path(name)
        for key, (source, identity, expected) in CALLERS.items():
            content = source.read_bytes()
            need(pin(content) == identity, "caller source changed")
            (tmp / "trial.c").write_bytes(content)
            (tmp / "subject.o").write_bytes(products[key])
            subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2", "-Wl,-z,noexecstack",
                            "trial.c", "subject.o", "-o", key], check=True, cwd=tmp, timeout=20)
            p = subprocess.run([tmp / key], capture_output=True, cwd=tmp, timeout=5, check=True)
            need(p.stdout == (expected + "\n").encode() and not p.stderr, "probe result " + key)
        path = tmp / "toggle"
        path.write_bytes(products["toggle"])
        path.chmod(0o500)
        for src in (b"Hello HIA!\n", bytes(range(256)), bytes(range(256)) * 16):
            buf = src
            for expected in (bytes(x ^ 32 for x in src), src):
                p = subprocess.run([path], input=buf, capture_output=True, cwd=tmp, timeout=5,
                                   check=True, env={"PATH": ""})
                need(p.stdout == expected and not p.stderr, "toggle output")
                buf = p.stdout
    return {"sum_pairs": 65536, "adjust_cases": 512, "toggle_calls": 6,
            "toggle_round_trips": 3, "target_execution": "Linux x86-64"}


if __name__ == "__main__":
    need(len(sys.argv) == 3, "compare.py QEMU_OUTPUT DEVICE_OUTPUT")
    result = compare(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps({"identical_artifacts": len(result), "assembler_sha256": PRODUCT,
                      **check_linux(result)}, sort_keys=True))
