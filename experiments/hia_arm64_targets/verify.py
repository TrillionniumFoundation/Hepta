# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare complete object bytes with prior tools and reconstruct ABI-specific bodies."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from driver import TARGETS

IMAGE = "40dd4391884e37d09d44bce0b0c804d95b06c3ec7e81fa0e4fd154a99da6becf"
SDK = "df5e812c4ccfd35dc048823e099b4181ae27d9f6d8bfba3a1734e7ded7a43a7b"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(blob):
    return sha256(blob).hexdigest()


def checked(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, path)
    return raw


def mobile(old, syms, private, win):
    if private:
        return old.replace(win.GUARD, win.STOP), [(n, b, p) for n, b, p, _ in syms]
    dest, calls, out = {}, {}, bytearray()
    for p, end, pages, head, tail in win.old_frames(old, syms, False):
        dest[p] = len(out)
        out += win.words(0xd14007ff, 0xa9007bfd)*pages+win.words(0x910003fd)
        payload = old[p+len(head):end]
        for offset in range(0, len(payload), 4):
            instruction = win.u32(payload, offset)
            if instruction >> 26 == 37:
                jump = instruction & 0x3ffffff
                if jump & (1 << 25):
                    jump -= 1 << 26
                calls[len(out)+offset] = p+len(head)+offset+4*jump
        out += payload.replace(tail, win.words(0xa9407bfd)+tail[4:])
    for addr, target in calls.items():
        out[addr:addr+4] = win.words(0x94000000 | (((dest[target]-addr)//4) & 0x3ffffff))
    return bytes(out), [(n, b, dest[p]) for n, b, p, _ in syms]


def expected_elf(code, names, oracle):
    ascending = sorted(names, key=lambda item: item[2])
    ends = [p for _, _, p in ascending[1:]]+[len(code)]
    return oracle.expected(code, [(n, b, p, end-p) for (n, b, p), end in zip(ascending, ends, strict=True)])


def run(root, typed, mach, windows, exe, out):
    checked(exe, IMAGE)
    checked(typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    checked(mach/"model.py", "3e209af54113df216bf70ed128d25ec6e92dece37b38a0a400bb39228e87fea0")
    raw = checked(windows/"cases.jsonl", "ccc5382a13e52f7830b61e727f3f48d69278e44741750025e3eff627485f42b3")
    records = list(map(json.loads, raw.splitlines()))
    need(len(records) == 570, "570 references")
    sys.path[:0] = [str(windows), str(typed), str(mach)]
    import model_win as win
    import model as apple
    import a64
    host = {"aarch64": [], "x86_64": ["qemu-aarch64"]}[platform.machine()]
    out.mkdir(mode=0o700)

    def call(data):
        return subprocess.check_output(host+[exe], input=data, timeout=65)

    listing = "".join(t+"\n" for t in TARGETS).encode()
    need(call(b"targets\n") == listing, "target names")

    def compare(row):
        label = row["path"]
        src = checked(root/label, row["source"])
        objects = [call(t.encode()+b"\n"+src) for t in TARGETS]
        linux, android, mac, ios, coff = objects
        need(digest(linux) == row["old"] and digest(coff) == row["coff"], ("prior", label))
        original, symbols = win.parse_elf(linux, a64)
        private = row["route"] == "three"
        code, names = mobile(original, symbols, private, win)
        need(android == expected_elf(code, names, a64), ("Android", label))
        need(mac == apple.object_file(code, names, "macos"), ("macOS", label))
        need(ios == apple.object_file(code, names, "ios"), ("iOS", label))
        need(win.reverse(coff, private) == original, ("Windows inverse", label))
        need(sorted(n for n, exported, _ in names if exported) == row["exports"], ("ABI", label))
        return dict(path=label, source=row["source"], objects=list(map(digest, objects)),
                    sizes=list(map(len, objects)))

    with ThreadPoolExecutor(max_workers=4) as pool:
        data = list(pool.map(compare, records))
    project = {row["path"]: [row["source"], *row["objects"][:4]] for row in data}
    reference = json.dumps(project, sort_keys=True, separators=(",", ":")).encode()
    raw = "".join(json.dumps(r, separators=(",", ":"), sort_keys=True)+"\n" for r in data).encode()
    (out/"cases.jsonl").write_bytes(raw)
    need(digest(reference) == SDK, "every ELF and Darwin digest in the linked SDK ledgers")
    report = dict(image=IMAGE, ledger=digest(raw), target_order=TARGETS, sdk_identity=SDK,
                  inventory=digest(listing), routes=Counter(r["route"] for r in records),
                  cases=len(data), object_count=len(TARGETS)*len(data), corpus_executions=0,
                  bytes=[sum(r["sizes"][i] for r in data) for i in range(len(TARGETS))],
                  public_symbols=sum(len(r["exports"]) for r in records))
    (out/"results.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    run(*(Path(s).resolve() for s in sys.argv[1:]))
