# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check a source edit, the three new HIA components and explicit rejection."""
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import TARGETS, IMAGE, need, digest, checked, expected_elf, mobile


def main(root, expanded, region, layout, typed, mach, three, windows, exe):
    checked(exe, IMAGE)
    checked(mach/"proofs.py", "e0f1bf1f6cf3f5f2865545b67060a56744b407b98f61e8aca7cd549892afa1d4")
    checked(windows/"model_win.py", "6d7a4486e0b2f86b2cc12e19b3c3593014445c068dad2413d85f7702c1f08ce0")
    sys.path[:0] = [str(p) for p in (root, expanded, layout, typed, mach, three, windows)]
    from hepta.hia_agent_assembly import assemble_program
    import layout4
    import a64
    import proofs
    import inspect_three
    import model_win as win
    import model as apple
    _, model, _ = layout4.setup(root, region)
    host = {"aarch64": [], "x86_64": ["qemu-aarch64"]}[platform.machine()]

    def invoke(raw, status=0):
        p = subprocess.run(host+[exe], input=raw, capture_output=True, timeout=50)
        need(p.returncode == status and not p.stderr and bool(p.stdout) == (status == 0),
             (raw[:48], p.returncode, status))
        return p.stdout

    summary = {}
    changed = proofs.MATH.replace(b"int.add.wrap", b"int.sub.wrap")
    cases = [("add", proofs.MATH), ("sub", changed)]
    for name in ("driver", "combine", "windows"):
        folder = windows if name == "windows" else HERE
        cases.append((name, (folder/(name+".hepta.inc")).read_bytes()))
    controls = []
    for title, src in cases:
        private = title not in ("add", "sub")
        if private:
            _, code = model(src)
            names = inspect_three.indexed(src, code)
            initial = expected_elf(code, names, a64)
        else:
            statements, labels, symbols = a64.statements(assemble_program(src).as_dict())
            initial = a64.expected(a64.clang_text(statements, labels), symbols)
        old, syms = win.parse_elf(initial, a64)
        code, names = mobile(old, syms, private, win)
        expected = [initial, expected_elf(code, names, a64), apple.object_file(code, names, "macos"),
                    apple.object_file(code, names, "ios"), win.coff(*win.rebuild(old, syms, private))]
        for target, image in zip(TARGETS, expected, strict=True):
            header = target.encode()+b"\n"
            need(invoke(header+src) == image, (target, title))
            if title == "add":
                controls.extend([header, header+image, header+header+src, target.encode()+b"\r\n"+src,
                                 header+src.replace(b"int.add.wrap", b"int.fake.wrap")])
        summary[title] = dict(input=digest(src), objects=list(map(digest, expected)))
    need(all(x != y for x, y in zip(summary["add"]["objects"], summary["sub"]["objects"], strict=True)),
         "source edit propagated")
    controls += [b"", b"targets", b"targets\n\n", proofs.MATH, b"x86_64-pc-windows-msvc\n"+proofs.MATH]
    for data in controls:
        invoke(data, 75)
    invoke(TARGETS[0].encode()+b"\n"+bytes(1 << 20), 74)
    print(json.dumps(dict(positives=summary, object_count=25, rejections=len(controls), oversize=1,
                          applications_executed=0), indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
