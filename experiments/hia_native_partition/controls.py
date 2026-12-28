"""Differential call-graph fixtures. These exercise the planner and do not admit a Core."""
import argparse
from collections import Counter
from pathlib import Path
import random
from struct import unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from native_partition import attempt, need


def frame(graph, weights, parts):
    body = ["hia-asm.v1 hepta.hia.program.v9 graph"]
    for v, targets in enumerate(graph):
        body.append(f"fn f{v}()")
        for w in targets:
            body.append('  _ = call() {"function":"f' + str(w) + '"}')
        body.extend(["  _ = op()"] * (weights[v] - len(targets)))
        body.append("end")
    return bytes([parts]) + ("\n".join(body) + "\n").encode()


def compare(tool, graph, weight, parts):
    from experiments.hia_compiler_owners_modular.owner_partition import strongly_connected_components
    size = len(graph)
    scc = strongly_connected_components(dict(enumerate(graph)), {i:i for i in range(size)})
    scc.remove([0])
    scc.append([0])
    payload = frame(graph, weight, parts)
    if parts > len(scc):
        attempt(tool, payload, refused=True)
        return "insufficient"
    observed = attempt(tool, payload)
    need(unpack_from("<3Q", observed) == (size, len(scc), parts)
         and len(observed) == 24 + 40*size + size*size, "header")
    remaining = sum(weight)
    at = 0
    for part in range(parts):
        target = -(-remaining // (parts-part))
        used = 0
        first = at
        while at <= len(scc) - (parts - part) and (at == first or part+1 == parts or used < target):
            for i in scc[at]:
                n, start, end, group, owner = unpack_from("<5Q", observed, 24+40*i)
                need((n, group, owner) == (weight[i], at, part), "SCC or owner")
                need(payload[1+start:1+end].startswith(f"fn f{i}(".encode())
                     and payload[1+start:1+end].endswith(b"end\n"), "source coordinates")
                used += weight[i]
            at += 1
        remaining -= used
    need(at == len(scc) and remaining == 0, "incomplete reference")
    need(observed[24+40*size:] == bytes(int(j in graph[i]) for i in range(size)
         for j in range(size)), "graph")
    return "cyclic" if len(scc) < size else "singletons"


def run(tool):
    rng = random.Random(84278)
    result = Counter()
    for n in (2, 3, 4, 5, 16, 63, 64, 65, 128, 255, 256):
        for count in sorted({2, min(4, n), min(64, n)}):
            graph = [[] for _ in range(n)]
            result[compare(tool, graph, [0]*n, count)] += 1
            graph = [[i+1] if i+1 < n else [] for i in range(n)]
            result[compare(tool, graph, [len(g) for g in graph], count)] += 1
            for _ in range(6):
                edges = [[rng.randrange(1, n) for _ in range(rng.randrange(5))] for _ in range(n)]
                weight = [len(e)+rng.randrange(9) for e in edges]
                result[compare(tool, edges, weight, count)] += 1
    valid = frame([[1], []], [1, 0], 2)
    for raw in (b"", valid[:-1], valid.replace(b"fn f1(", b"fn f01("),
                valid.replace(b"fn f1(", b"fn f0("), valid.replace(b'"f1"', b'"f0"'),
                valid.replace(b'"f1"', b'"f2"'), valid.replace(b'"f1"', b'"f256"'),
                valid.replace(b"end\n", b"", 1), bytes([65]) + valid[1:],
                bytes([1]) + valid[1:], frame([[]]*257, [0]*257, 2)):
        attempt(tool, raw, refused=True)
        result["refusal"] += 1
    print(dict(result))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--tool", type=Path, required=True)
    a = p.parse_args()
    sys.path.insert(0, str(a.root.resolve()))
    run(a.tool.resolve())
