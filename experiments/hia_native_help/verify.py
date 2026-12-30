# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay a pinned native HIA help command. No user text or demo object is executed."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
HIA = "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"
SOURCE = "1bbcff07620946028c2e759d5851dc4b32b50329384f9875072b0b7f7e654a21"
HELP = "f86203fff12703107e7d5e6f24ccb5f6d01af06bac42dcd670ed5fcc42d787b6"
DEMO = "185c23a98ce94e24bb73fedf49fb1a1ec752bb1a203cd4e75b4b3c22b99ac1fa"


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def edits(a, b):
    # Full matrix, including the empty string, independent of the one-row HIA recurrence.
    mat = [[0] * (len(b)+1) for _ in range(len(a)+1)]
    mat[0] = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        mat[i][0] = i
        for j, y in enumerate(b, 1):
            mat[i][j] = min(mat[i-1][j]+1, mat[i][j-1]+1, mat[i-1][j-1]+(x != y))
    return mat[-1][-1]


def suggestions(query, keys):
    possible = [(edits(query, k), k) for k in keys if abs(len(k)-len(query)) <= 2]
    best = min([c for c, k in possible] + [2])
    return [k for c, k in possible if c == best]


def verify(root, hia, scratch):
    sys.path[:0] = [str(root), str(root / "experiments/hia_agent_teach")]
    from teach import guide, spec, STARTER
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_opcodes import OPCODES
    keys = sorted(OPCODES)
    need(len(keys) == 54, "new catalog")
    raw = (HERE / "help.hepta").read_bytes()
    need(digest(raw) == SOURCE and digest(hia.read_bytes()) == HIA, "source or assembler")
    need(subprocess.check_output([sys.executable, "-IBS", HERE / "generate.py", root],
                                 timeout=60, cwd=scratch) == raw, "catalog drift")

    def invoke(command, request, status=0):
        p = subprocess.run([command], input=request, capture_output=True, timeout=20,
                           cwd=scratch, env={"PATH": "", "LC_ALL": "C"})
        need(p.returncode == status and not p.stderr and bool(p.stdout) == (status == 0),
             (request[:50], status, p.returncode))
        return p.stdout

    image = invoke(hia, raw)
    need(digest(image) == HELP, "native image")
    tool = scratch / "hia-help"
    tool.write_bytes(image)
    tool.chmod(0o500)
    checks = Counter()
    transcript = sha256()

    def query(data, kind, bad=False):
        out = invoke(tool, data, 2 if bad else 0)
        checks[kind] += 1
        for payload in (data, out):
            transcript.update(len(payload).to_bytes(8, "little") + payload)
        return out

    demo = query(b"demo\n", "demo")
    need(demo == STARTER.encode(), "example spelling")
    main = json.loads(query(b"help", "guide"))
    need(main == json.loads(query(b"help\n", "guide")), "LF")
    reference = json.loads(json.dumps(guide()))
    for k in ("example", "example_core", "core_versions", "opcodes", "operand_notation", "spellings"):
        need(main[k] == reference[k], k)
    need(assemble_program(demo).sha256 == main["example_core"], "demo Core")
    obj = invoke(hia, demo)
    need(digest(obj) == DEMO, "demo object")
    for k in keys:
        got = json.loads(query(("spec "+k+"\n").encode(), "spec"))
        need(got == json.loads(json.dumps(spec(k))), k)
    for s in sorted({name[:i] for name in keys for i in range(1, len(name)+1)} | {"zz", "z"*32}):
        got = json.loads(query(("find "+s).encode(), "find"))
        need(got == [k for k in keys if k.startswith(s)], s)

    probes = {"int.add.warp", "z"*32, "trap", "buffer.ld", "calll", "const", "."}
    for k in keys:
        for i in range(len(k)):
            probes.add(k[:i]+k[i+1:])
            probes.add(k[:i]+"z"+k[i+1:])
            probes.add(k[:i]+"_"+k[i:])
    ties = 0
    for s in sorted(probes):
        got = json.loads(query(("near "+s).encode(), "near"))
        need(got == suggestions(s, keys), (s, got))
        ties += len(got) > 1
    need(ties > 0, "tie control")
    negative = [b"", b"\n", b"foo", b"demo ", b"demO", b"spec ", b"find", b"near",
                b"spec unknown", b"spec int.add", b"spec int.add.warp", b"find  a",
                b"NEAR op", b"near a\r\n", b"near a\n\n", b"near a\nb", b"spec b\0",
                b"near \xff", b"find -*", b"near "+b"x"*33, b"find "+b"x"*33+b"\n"]
    for data in negative:
        query(data, "rejected", bad=True)
    return dict(checks=dict(checks), total=sum(checks.values()), tied_queries=ties,
                executable_bytes=len(image), executable_sha256=HELP, source_sha256=SOURCE,
                demo_object=DEMO, demo_core=main["example_core"], responses_sha256=transcript.hexdigest())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        result = verify(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(strict=True),
                        Path(tmp))
    print(json.dumps(result, indent=2, sort_keys=True))
