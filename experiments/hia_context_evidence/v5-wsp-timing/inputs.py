"""Fixed Runtime inputs with original workload cases and two additional distributions."""

import base64
import gzip
import json
import struct
from pathlib import Path
from assemble import OLD, require, sha

HERE = Path(__file__).resolve().parent
BUNDLE = "bdd36c87f8d3ebdc67229f66dda82745074f7facc208c16feb069f3aeea2a35b"
MODES = ("baseline", "stack", "placed", "rust", "cpp")
RULES = ("wsp_quality_gate", "wsp_clock_select", "wsp_local_fosd_select")
PROFILES = ("original", "ordinary", "edge")
SEEDS = (0x510E527FADE682D1, 0x9B05688C2B3E6C1F)
WIDTHS = (6, 4, 5)
FULL = (1 << 64) - 1
SIGN = 1 << 63
INF = 0x7FF0000000000000


def unpack():
    data = gzip.decompress((HERE / "bundle.json.gz").read_bytes())
    require(sha(data) == BUNDLE, "original bundle")
    rules = json.loads(data)["rules"]
    require(set(rules) == set(RULES), "rule inventory")
    for name, record in rules.items():
        require(set(record["modes"]) == set(MODES[:3]), "modes")
        for which, meta in record["modes"].items():
            binary = base64.b64decode(meta["object"], validate=True)
            pin = OLD[name]["outputs"][which]
            require(
                sha(binary) == pin["object"]
                and sha(meta["plan"].encode()) == pin["sidecar"],
                "pinned object",
            )
            meta["object"] = binary
        for field in ("core", "workload"):
            record[field] = json.loads(base64.b64decode(record[field], validate=True))
    return rules


def reference(idx, args):
    def sign(x):
        return x >= SIGN

    def finite(x):
        return ((x >> 52) & 2047) != 2047

    def negative(x):
        return sign(x) and x != SIGN

    if idx == 0:
        m, r, c, j, floor, scope = args
        flags = [
            not all(map(finite, args[:5])),
            negative(m),
            negative(r),
            negative(c),
            sign(j) or j <= floor,
            sign(floor),
            scope != 2,
        ]
        return sum((1 << bit) for bit, failed in enumerate(flags) if failed)
    if idx == 1:
        parent, candidate, tick, want = args
        return candidate if tick == want and 0 <= tick < 7 else parent
    a, b, cdf, mean, scope = args
    ok = (
        a in (1, 2, 3)
        and b in (0, 4, 5)
        and finite(cdf)
        and not negative(cdf)
        and finite(mean)
        and not sign(mean)
        and mean != 0
        and scope == 1
    )
    return b if ok else a


TABLE = 8192
BLOCK = 1 << 19
FLOATS = (
    0,
    SIGN,
    1,
    SIGN + 1,
    (1 << 52) - 1,
    SIGN + (1 << 52) - 1,
    1 << 52,
    SIGN + (1 << 52),
    INF - 1,
    SIGN + INF - 1,
    INF,
    SIGN + INF,
    INF + 1,
    SIGN + INF + 1,
    INF + (1 << 51),
    SIGN + INF + (1 << 51),
)
IDS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 2**32, 2**63 - 1, 2**63, FULL - 1, FULL)


def generated(idx, edge, seed):
    state = seed

    def rnd(n):
        nonlocal state
        state = (state + 0x9E3779B97F4A7C15) & FULL
        z = ((state ^ (state >> 30)) * 0xBF58476D1CE4E5B9) & FULL
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & FULL
        return (z ^ (z >> 31)) % n

    def normal():
        return (1010 + rnd(16)) << 52 | rnd(1 << 52)

    for i in range(TABLE):
        if idx == 0:
            points = sorted([normal(), normal()])
            args = [normal(), normal(), normal(), points[1], points[0], 2]
            if edge:
                which = i % 8
                if which < 5:
                    args[which] = FLOATS[(i // 8) % len(FLOATS)]
                elif which == 5:
                    args[5] = IDS[rnd(len(IDS))]
                elif which == 6:
                    args[3] = args[4] + rnd(3) - 1
                else:
                    args[:5] = [FLOATS[rnd(len(FLOATS))] for _ in range(5)]
            elif rnd(4) == 0:
                args[3], args[4] = args[4], args[3]
        elif idx == 1:
            if edge:
                tick = IDS[(i // 2) % len(IDS)]
                args = [
                    rnd(1 << 64),
                    rnd(1 << 64),
                    tick,
                    tick if i % 2 else IDS[rnd(len(IDS))],
                ]
            else:
                tick = rnd(7)
                args = [
                    1 + rnd(3),
                    [0, 4, 5][rnd(3)],
                    tick,
                    tick if rnd(2) else (tick + 1 + rnd(6)) % 7,
                ]
        else:
            args = [1 + rnd(3), [0, 4, 5][rnd(3)], normal(), normal(), 1]
            if edge:
                slot = i % 5
                domain = FLOATS if slot in (2, 3) else IDS
                args[slot] = domain[(i // 5) % len(domain)]
            elif rnd(2):
                args[2 + rnd(2)] |= SIGN
        yield args


def prepare(rules, seed):
    blob = bytearray()
    stats = []
    for idx, name in enumerate(RULES):
        original = rules[name]["workload"]["cases"]
        require(len(original) == OLD[name]["workload"], "original count")
        for row in original:
            want = reference(idx, row["arguments"])
            require(
                row["function"] == name
                and row["expected"]["status"] == "returned"
                and row["expected"]["values"] == [want],
                "independent rule",
            )
        for profile, label in enumerate(PROFILES):
            rows = (
                [c["arguments"] for c in original]
                if profile == 0
                else list(generated(idx, profile == 2, seed ^ (0x1000 * idx + profile)))
            )
            repeats = BLOCK // len(rows)
            blob.extend(struct.pack("<II", len(rows), repeats))
            output = []
            for args in rows:
                require(
                    len(args) == WIDTHS[idx]
                    and all(type(x) is int and 0 <= x <= FULL for x in args),
                    "ABI",
                )
                value = reference(idx, args)
                blob.extend(struct.pack("<7Q", *args, *([0] * (6 - len(args))), value))
                output.append(value)
            accepted = sum(
                (v == 0 if idx == 0 else v != arg[0]) for v, arg in zip(output, rows)
            )
            packed = struct.pack(f"<{len(output)}Q", *output)
            stats.append(
                {
                    "rule": name,
                    "profile": label,
                    "length": len(rows),
                    "calls": len(rows) * repeats,
                    "repeats": repeats,
                    "unique_inputs": len(set(tuple(a) for a in rows)),
                    "zero_mask_or_changed_parent": accepted,
                    "same_parent_candidate": 0
                    if idx == 0
                    else sum(a[0] == a[1] for a in rows),
                    "output_sha256": sha(packed),
                    "sum": f"{sum(output) * repeats & FULL:016x}",
                }
            )
    return bytes(blob), {"seed": f"{seed:016x}", "sha256": sha(blob), "tasks": stats}
