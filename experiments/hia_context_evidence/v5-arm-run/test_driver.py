"""Linux x86-64 dry run. Both sides are C++ and no Apple or HIA object is loaded."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import package  # noqa: E402
from package import run as r  # noqa: E402


def call(args, root, inp=b"", expect=0):
    s = subprocess.run(
        args,
        cwd=root,
        input=inp,
        capture_output=True,
        timeout=120,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(root)},
    )
    assert s.returncode == expect, (s.returncode, s.stderr[:120])
    return s.stdout


def dry_run():
    assert os.uname().machine == "x86_64" and sys.platform == "linux"
    blob = package.build()
    assert blob == (HERE / "arm-leaf-mac.zip").read_bytes()
    _, files, streams = r.read_package(blob)
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        root = Path(d)
        (root / "driver.c").write_bytes(files["driver.c"])
        (root / "reference.cpp").write_bytes(files["reference.cpp"])
        members = []
        for i, name in enumerate(r.NAMES):
            for side in ("", "cpp_"):
                f = side + name + ".o"
                members.append(f)
                rename = [] if side else ["-Dcpp_" + name + "=" + name]
                call(
                    [
                        "g++",
                        "-O3",
                        "-fno-lto",
                        "-std=c++17",
                        "-c",
                        "-DPART=" + str(i),
                        *rename,
                        "reference.cpp",
                        "-o",
                        f,
                    ],
                    root,
                )
        call(
            [
                "gcc",
                "-std=c11",
                "-Wall",
                "-Werror",
                "-O3",
                "-fno-lto",
                "-no-pie",
                "driver.c",
                *members,
                "-o",
                "check",
            ],
            root,
        )
        raw = (root / "check").read_bytes()
        # x86-64-only dry run probes; executable segment address-to-file conversion.
        text = next(
            v.split()
            for v in call(["objdump", "-h", "check"], root).decode().splitlines()
            if " .text " in v
        )
        delta = int(text[3], 16) - int(text[5], 16)
        code = {}
        for line in call(["nm", "-S", "check"], root).decode().splitlines():
            row = line.split()
            if len(row) == 4 and row[3] in r.symbol_order(0):
                off = int(row[0], 16) - delta
                code[row[3]] = raw[off : off + int(row[1], 16)]
        bodies = [code[n] for n in r.symbol_order(0)]
        header = r.struct.pack("<10I", *[len(b) for b in bodies])
        live = b"".join(bodies)
        blocks = bytearray()
        for seq, (trial, alt, layout) in enumerate(r.TRIALS):
            inputs, want, meta = streams[trial]
            out = call(["./check", str(seq)], root, header + inputs)
            blocks += r.parse_process(out, live, want, meta["tasks"], seq)
        assert len(r.summarize(blocks, streams)) == 14
        # Local rejection cases are separate from the underlying Apple-specific checks.
        broken = bytearray(inputs)
        broken[8 + 6 * 8] ^= 1
        call(["./check", "0"], root, header + broken, 66)
        call(["./check", "0"], root, header + inputs[:-1], 65)
        call(["./check", "8"], root, header + inputs, 64)
        rejected = []

        def reject(label, fn):
            try:
                fn()
            except r.Rejected:
                rejected.append(label)
                return
            raise AssertionError(label)

        reject(
            "changed live text",
            lambda: r.parse_process(
                out, bytes([live[0] ^ 1]) + live[1:], want, meta["tasks"], 7
            ),
        )
        reject(
            "wrong preflight",
            lambda: r.parse_process(out, live, b"\x01" + want, meta["tasks"], 7),
        )
        for label, index in [
            ("wrong order", 2),
            ("lost operation", 4),
            ("wrong sum", 24),
        ]:
            changed = bytearray(blocks)
            changed[index] ^= 1
            reject(label, lambda: r.summarize(changed, streams))
        reject("dropped block", lambda: r.summarize(blocks[:-32], streams))
    return dict(
        linux_x86_64_cpp_vs_cpp_only=True,
        apple_executed=False,
        hia_executed=False,
        rows_per_method=streams[0][2]["preflight_per_method"],
        trials=len(r.TRIALS),
        checked_timing_blocks=len(blocks) // r.RECORD.size,
        raw_bytes=len(blocks),
        driver_refusals=["wrong oracle", "truncated stream", "invalid trial"],
        parser_refusals=rejected,
        zip_sha256=r.sha(blob),
    )


if __name__ == "__main__":
    print(json.dumps(dry_run(), sort_keys=True))
