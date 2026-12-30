"""Read the fixed word-store scanner as data and check its local refinement."""
from argparse import ArgumentParser
from dataclasses import asdict
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from image16 import CODE, TABLES, Reader16, image16
from image import TABLES as OLD_TABLES, digest, require
from model import tables, prove
from verify import SOURCE, read

RECEIPT = "37b55f1d8ddb3e7654ae3e4ccefb03fb21022b7cfebc18dacd9e2fe3c7133b48"


def inputs(folder):
    return (read(HERE.parent / "hia_state_workloads/tasks.hepta"),
            read(HERE.parent / "hia_leaf_store16/results.json"),
            read(folder / "store16.o"), read(folder / "store16.so"))


def check_tables(source, text):
    # The previous evaluator has fixed table offsets. Only data is rebased,
    # after resolving all RIP-relative operands against the actual new offsets.
    payload = bytes(OLD_TABLES[0][0])
    for (a, b), (old, end) in zip(TABLES, OLD_TABLES, strict=True):
        require(len(payload) == old and b - a == end - old, "table rebase extent")
        payload += text[a:b]
    return tables(source, payload)


def prove_store(loop, queries=None):
    """Compare final byte memory at any probe, including addresses outside the group."""
    # Memory addresses are relative to the first destination byte. Subtracting
    # the same start modulo 2^64 is a bijection, including for external probes.
    start, probe = z.BitVecs("group_address probe_offset", 64)
    memory = z.Array("before", z.BitVecSort(64), z.BitVecSort(8))
    guard = z.ULE(start, start + 7)
    reference, observed = memory, memory[probe]
    claims = []
    for j, lane in enumerate(loop.lanes):
        packed = z.BitVec(f"r8_{j}", 64)
        address = z.BitVecVal(lane.low, 64)
        # Little-endian wide write semantics at an arbitrary observed address.
        delta = probe - address
        word = z.ZeroExt(48, z.Extract(15, 0, packed))
        observed = z.If(z.ULT(delta, 2), z.Extract(7, 0, z.LShR(word, delta * 8)), observed)
        # The byte projection that the existing scalar-step proof consumes.
        reference = z.Store(reference, address, z.Extract(7, 0, packed))
        reference = z.Store(reference, lane.high,
                            z.Extract(7, 0, z.LShR(packed, lane.high_shift)))
        claims.extend((z.ULE(start, start + address), z.ULT(start + address, start + 7)))
    claims.extend((observed == reference[probe],
                   z.Implies(z.UGE(probe, 8), observed == memory[probe])))
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(guard)
    premise = solver.sexpr()
    require(solver.check() == z.sat, "word store premise")
    solver.add(z.Not(z.And(*claims)))
    if queries is not None:
        queries.append(premise + "\n(check-sat)\n(reset)\n" + solver.sexpr() + "\n(check-sat)\n")
    result = solver.check()
    if result == z.sat:
        raise ValueError("word store counterexample " + str(solver.model()))
    require(result == z.unsat, "inconclusive word store check")
    return {"claim": "four word stores equal the byte projection and preserve other addresses",
            "premise": "sat", "negation": "unsat"}


def verify16(source, receipt, obj, shared, queries=None):
    require(digest(source) == SOURCE, "HIA workload identity")
    require(digest(receipt) == RECEIPT, "measurement identity")
    record = json.loads(receipt)
    measured = record["image"]
    text, obj_start = image16(obj, False)
    linked, so_start = image16(shared, True)
    ranges = []
    for start, end in CODE + TABLES:
        require(text[start:end] == linked[start:end], "linked code or table differs")
        ranges.append({"object_text_offset": start, "bytes": end - start,
                       "object_file_offset": obj_start + start, "shared_file_offset": so_start + start,
                       "sha256": digest(text[start:end])})
    reader = Reader16(text)
    loop = reader.decode()
    require(loop == Reader16(linked).decode(), "different linked loop")
    finite = check_tables(source, text)
    claims = prove(loop, queries)
    claims.append(prove_store(loop, queries))
    for row, region in zip(measured["tables"]["json_marks"], ranges[len(CODE):], strict=True):
        require(row == {"offset": region["object_text_offset"], "bytes": region["bytes"],
                        "sha256": region["sha256"]}, "measurement table mismatch")
    require(digest(obj) == measured["object_sha256"], "whole object differs")
    require(digest(shared) == record["artifacts"]["store16"], "whole shared image differs")
    return {"schema": "hepta.hia.experiment.word-store-loop-check.v1", "source_sha256": SOURCE,
            "measurement_sha256": RECEIPT, "object_sha256": digest(obj), "shared_sha256": digest(shared),
            "code_ranges": ranges[:len(CODE)], "table_ranges": ranges[len(CODE):],
            "word_stores": [{"offset": at, "encoding": text[at:at + 6].hex()} for at in reader.stores],
            "loop_byte_projection": asdict(loop), "finite_domain": finite, "obligations": claims,
            "z3_version": z.get_version_string(), "machine_loop_bytes_checked": True,
            "whole_machine_refinement_proved": False, "wrapper_safety_proved": False,
            "producer_invoked": False, "native_image_executed": False,
            "concurrent_or_volatile_memory_covered": False, "production_qualified": False}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--queries", type=Path, help="fresh directory for SMT-LIB files")
    args = parser.parse_args()
    queries = []
    report = verify16(*inputs(args.folder), queries=queries)
    if args.queries:
        args.queries.mkdir(mode=0o700)
        for i, query in enumerate(queries, 1):
            (args.queries / f"claim-{i}.smt2").write_text(query, encoding="ascii")
    print(json.dumps(report, indent=2, sort_keys=True))
