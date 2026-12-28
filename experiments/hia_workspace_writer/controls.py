"""Native frame boundaries and independent canonical module checks on synthetic functions."""
import argparse
import json
from pathlib import Path
from struct import pack, pack_into
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from writer import digest, invoke, need, write


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def frame(n, count, owners, edges):
    plan = bytearray(pack("<3Q", n, n, count))
    for i, owner in enumerate(owners):
        plan.extend(pack("<5Q", i+1, i*20, i*20+19, n-i-1, owner))
    plan.extend(bytes(int((i, j) in edges) for i in range(n) for j in range(n)))
    return bytes(plan)


def check(writer):
    tested = 0
    segments = 0
    for n, count in ((2, 2), (17, 4), (101, 13), (256, 64)):
        namespace = "x" + "z_1"*15 + "99"
        owners = [(n-1-i)*count//n for i in range(n)]
        edges = {(i, i+1) for i in range(n-1)} | {(i, n-1) for i in range(0, n-1, 4)}
        plan = frame(n, count, owners, edges)
        for v in (8, 9):
            schema = f"hepta.hia.program.v{v}"
            bodies = [{"name": f"f{i}", "bytes": "y" * (i%17+1)} for i in range(n)]
            core = dict(schema=schema, functions=bodies)
            names = [f"{namespace}_part_{m}" for m in range(count)]
            modules = []
            for m in range(count):
                imp = sorted({j for i, j in edges if owners[i] == m and owners[j] != m})
                exp = {j for i, j in edges if owners[j] == m and owners[i] != m}
                if owners[0] == m:
                    exp.add(0)
                modules.append(dict(core=dict(schema=schema, module=names[m],
                                              functions=[b for b, x in zip(bodies, owners) if x == m]),
                                    imports=[dict(alias=f"f{j}", module=names[owners[j]], symbol=f"f{j}") for j in imp],
                                    exports=[f"f{j}" for j in sorted(exp)]))
            expected = wire(dict(schema="hepta.hia.core-workspace.v1", entry=names[-1], modules=modules))
            for cap in (900000, len(plan)+33+len(namespace)+(180 if n < 100 else 4100)):
                result, records = write(writer, core, plan, namespace, count, cap)
                need(result == expected, "segmented JSON or visibility")
                tested += 1
                segments += len(records)
    plan = frame(4, 2, [1, 1, 0, 0], {(1, 2), (0, 3)})
    h = len(plan)
    good = plan + pack("<4QB", 0, 0, 4, 1, 9) + b"x" + (pack("<Q", 2) + b"{}")*4
    need(invoke(writer, good).startswith(b'{"entry":"x_part_1"'), "positive frame")
    invalid = [b"x", good[:h], good[:-1], good + b"x", good.ljust(900001, b"x")]
    for offset, number in ((0, 257), (8, 1), (16, 1), (16, 65), (48, 4), (56, 0), (96, 9),
                           (h, 2), (h+8, 4), (h+16, 5), (h+24, 0), (h+24, 49),
                           (h+34, 0), (h+34, (1 << 64)-1), (48+2*40, 3)):
        changed = bytearray(good)
        pack_into("<Q", changed, offset, number)
        invalid.append(changed)
    for offset, value in ((h+32, 7), (h+33, 95), (h+42, 32), (h+43, 32), (h-16, 1), (h-15, 2), (h-7, 1)):
        changed = bytearray(good)
        changed[offset] = value
        invalid.append(changed)
    for request in invalid:
        invoke(writer, request, refuse=True)
    print(json.dumps(dict(writer=digest(writer.read_bytes()), driver=digest(Path(__file__).read_bytes()),
                          cases=tested, segments=segments, accepted_frame=1, refusals=len(invalid)), sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--writer", type=Path, required=True)
    args = p.parse_args()
    sys.path.insert(0, str(args.root.resolve()))
    check(args.writer.resolve())
