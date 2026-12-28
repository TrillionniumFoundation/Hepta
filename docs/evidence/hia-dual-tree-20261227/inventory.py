"""Rebuild the complete tracked file inventory at four pinned commits."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys

PINS = {
    "Hepta": ("e8e4620c38ddad64a57a8fc54aed027fb85b82b7", "718b2510b09b4d3070a780fed2221d94942f2710"),
    "hepta-runtime": ("ba4ff924efcf02d166394bf6da010631de2f4eac", "66645ef62088aeabe86b8b51b5d5b32e2d3969e2"),
}


def check(test):
    if not test:
        raise ValueError("unexpected Git object or inventory")


def snapshot(directory, revision):
    git = ["git", "--no-replace-objects", "-C", str(directory)]
    def run(*args):
        return subprocess.check_output([*git, *args])
    tree = run("rev-parse", revision+"^{tree}").decode().strip()
    rows = run("ls-tree", "-rzl", revision).split(b"\0")
    check(rows.pop() == b"")
    seen = {}
    buckets = Counter()
    kinds = Counter()
    ext = Counter()
    digest = sha256()
    total = 0
    with subprocess.Popen([*git, "cat-file", "--batch"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as p:
        for row in rows:
            info, name = row.split(b"\t", 1)
            mode, kind, oid, length = info.split()
            check(name not in seen and kind == b"blob" and mode in (b"100644", b"100755", b"120000"))
            p.stdin.write(oid+b"\n")
            p.stdin.flush()
            check(p.stdout.readline().split() == [oid, kind, length])
            raw = p.stdout.read(int(length))
            check(p.stdout.read(1) == b"\n" and len(raw) == int(length))
            check(sha1(b"blob "+length+b"\0"+raw).hexdigest().encode() == oid)
            sha = sha256(raw).hexdigest().encode()
            digest.update(mode+b" "+length+b" "+sha+b"\t"+name+b"\0")
            seen[name] = mode, sha
            text = name.decode()
            buckets[text.split("/",1)[0] if "/" in text else "."] += 1
            kinds[mode.decode()] += 1
            ext[Path(text).suffix] += 1
            total += len(raw)
        p.stdin.close()
        check(not p.stdout.read() and p.wait() == 0)
    return seen, dict(commit=revision, tree=tree, files=len(seen), bytes=total, modes=dict(kinds),
                      directories=dict(buckets), suffixes=dict(ext), content_inventory_sha256=digest.hexdigest())


def compare(directory, pins):
    a, baseline = snapshot(directory, pins[0])
    b, candidate = snapshot(directory, pins[1])
    same = sum(b[k] == a[k] for k in a.keys() & b.keys())
    return dict(main=baseline, research=candidate, delta=dict(added=len(b.keys()-a.keys()),
                removed=len(a.keys()-b.keys()), unchanged=same, changed=len(b.keys() & a.keys())-same))


if __name__ == "__main__":
    check(len(sys.argv) == 3)
    print(json.dumps({n: compare(Path(arg), pins) for arg, (n, pins) in zip(sys.argv[1:], PINS.items(), strict=True)},
                     sort_keys=True, ensure_ascii=False, indent=2))
