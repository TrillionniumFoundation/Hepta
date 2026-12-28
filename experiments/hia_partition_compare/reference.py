"""Independent two-pass SCC oracle for the admitted HIA partition profile."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import re
from struct import pack


INVENTORY = Path("docs/evidence/hia-native-f94386a/roles.json")
PROFILE = Path("experiments/hia_native_partition")
ROLES = "4b24802f00d5f07427a34c8aec4316dd78f6524b47ca36e97dd133be7bfd1291"
RECORDS = "d6d43c4c01556a392b01f808973c2feef8c1bb3324cc250604f29c0f9c279859"
ORIGINAL = "a627110b46294d1c741260a7ab8371818441c5f2767efb2c8dfeb0c51e7120cd"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    require(path.resolve(strict=True) == path, "noncanonical file")
    raw = path.read_bytes()
    require(digest(raw) == expected, "content differs " + path.name)
    return raw


def inventory(root):
    rows = json.loads(pinned(root / INVENTORY, ROLES))["cases"]
    records = json.loads(pinned(root / PROFILE / "records.json", RECORDS))
    old = json.loads(pinned(root / PROFILE / "original.json", ORIGINAL))
    require(len(rows) == 62 and sum(len(r["roles"]) for r in rows) == 64 and
            set(records) == set(old) == {Path(r["path"]).stem for r in rows}, "missing sources")
    for row in rows:
        name = Path(row["path"]).stem
        entry = records[name]
        require(all(old[name][field] == entry[field] for field in ("source", "workspace", "facts"))
                and row["source_sha256"] == entry["source"] and row["source_bytes"] == entry["bytes"]
                and row["functions"] == entry["functions"]
                and row["match"] is not entry["prior_scalar_refused"], name)
    require([sum(r[k] for r in records.values()) for k in ("bytes", "functions", "components")]
            == [8209909, 2112, 2104], "inventory totals")
    return sorted(rows, key=lambda row: row["path"]), records


def kosaraju(graph):
    """Use a transpose traversal, then order components by increasing last finish."""
    n = len(graph)
    reverse = [[] for _ in graph]
    for i, neighbors in enumerate(graph):
        for j in neighbors:
            require(0 < j < n, "entry or unknown target")
            reverse[j].append(i)
    seen, finished, groups = set(), [], []

    def visit(i):
        if i in seen:
            return
        seen.add(i)
        for j in sorted(graph[i]):
            visit(j)
        finished.append(i)

    for i in range(n):
        visit(i)
    seen.clear()
    for root in reversed(finished):
        if root in seen:
            continue
        group, pending = [], [root]
        while pending:
            i = pending.pop()
            if i not in seen:
                seen.add(i)
                group.append(i)
                pending.extend(reverse[i])
        groups.append(group)
    groups.reverse()
    groups.remove([0])
    groups.append([0])
    return groups


def oracle(payload):
    raw, parts = payload[1:], payload[0]
    lines = raw.splitlines(keepends=True)
    require(lines[0].startswith(b"hia-asm.v1 "), "unsupported profile")
    cursor = len(lines[0])
    graph, weights, starts, ends = [], [], [], []
    calls = 0
    for line in lines[1:]:
        if line.startswith(b"fn "):
            require(line.startswith(f"fn f{len(graph)}(".encode()) and len(starts) == len(ends), "function order")
            graph.append(set())
            weights.append(0)
            starts.append(cursor)
        elif line == b"end\n":
            require(len(starts) == len(ends) + 1, "unexpected end")
            ends.append(cursor + len(line))
        elif b" = " in line:
            weights[-1] += 1
            if b" = call(" in line:
                target = json.loads(line[line.index(b"{"):])["function"]
                require(re.fullmatch(r"f[1-9][0-9]*", target), "invalid callee")
                graph[-1].add(int(target[1:]))
                calls += 1
        cursor += len(line)
    n = len(graph)
    require(len(ends) == n and cursor == len(raw), "incomplete coordinates")
    groups = kosaraju(graph)
    if parts > len(groups):
        return None, None
    at, remaining = 0, sum(weights)
    rows = [None] * n
    for module in range(parts):
        free = parts - module
        goal = (remaining + free - 1) // free
        first, used = at, 0
        while at <= len(groups) - free and (first == at or free == 1 or used < goal):
            for f in groups[at]:
                used += weights[f]
                rows[f] = pack("<5Q", weights[f], starts[f], ends[f], at, module)
            at += 1
        remaining -= used
    require(remaining == 0 and at == len(groups) and None not in rows, "incomplete weighted cut")
    matrix = bytes(j in targets for targets in graph for j in range(n))
    data = pack("<3Q", n, len(groups), parts) + b"".join(rows) + matrix
    return data, dict(functions=n, components=len(groups), operations=sum(weights),
                      edges=sum(map(len, graph)), calls=calls, output_bytes=len(data))


def corpus(root):
    rows, records = inventory(root)
    frames = []
    for row in rows:
        path = root / row["path"]
        name = path.stem
        entry = records[name]
        raw = pinned(path, entry["source"])
        frame = b"\x04" + raw
        native, facts = oracle(frame)
        require(len(raw) == entry["bytes"] and digest(native) == entry["native"]
                and facts["functions"] == entry["functions"] and facts["components"] == entry["components"],
                "complete published answer differs " + name)
        frames.append((name, frame, native, facts))
    return frames


def fixture(graph, weights, parts):
    lines = ["hia-asm.v1 hepta.hia.program.v9 graph"]
    for i, targets in enumerate(graph):
        lines.append(f"fn f{i}()")
        for j in targets:
            lines.append('  _ = call() {"function":"f' + str(j) + '"}')
        lines.extend(["  _ = op()"] * (weights[i] - len(targets)))
        lines.append("end")
    return bytes([parts]) + ("\n".join(lines) + "\n").encode()


def controls():
    """Match the upstream partition controls including duplicate edges and zero weights."""
    rng = random.Random(84278)
    for n in (2, 3, 4, 5, 16, 63, 64, 65, 128, 255, 256):
        for parts in sorted({2, min(4, n), min(64, n)}):
            for k in range(8):
                if k == 0:
                    graph = [[] for _ in range(n)]
                elif k == 1:
                    graph = [[i + 1] if i + 1 < n else [] for i in range(n)]
                else:
                    graph = [[rng.randrange(1, n) for _ in range(rng.randrange(5))] for _ in range(n)]
                weights = [len(edges) + (rng.randrange(9) if k > 1 else 0) for edges in graph]
                payload = fixture(graph, weights, parts)
                expected, facts = oracle(payload)
                label = ("insufficient" if facts is None else
                         "cyclic" if facts["components"] < n else "singletons")
                yield label, payload, expected
    valid = fixture([[1], []], [1, 0], 2)
    for payload in (b"", valid[:-1], valid.replace(b"fn f1(", b"fn f01("),
                    valid.replace(b"fn f1(", b"fn f0("), valid.replace(b'"f1"', b'"f0"'),
                    valid.replace(b'"f1"', b'"f2"'), valid.replace(b'"f1"', b'"f256"'),
                    valid.replace(b"end\n", b"", 1), bytes([65]) + valid[1:],
                    bytes([1]) + valid[1:], fixture([[]] * 257, [0] * 257, 2)):
        yield "refusal", payload, None


if __name__ == "__main__":
    print(dict(Counter(label for label, _, _ in controls())))
