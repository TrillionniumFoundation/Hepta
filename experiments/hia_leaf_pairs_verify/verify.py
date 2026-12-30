"""Offline checker for the measured paired loop. No emitter, linker or image execution."""

from argparse import ArgumentParser
from dataclasses import asdict
import json
from pathlib import Path
import sys
import z3

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from image import CODE, TABLES, Reader, digest, image, require
from model import prove, tables

SOURCE = "ff4ad7c1456d47ed0bb61ca5bb818fd36ac7b96cd6bb50c8a6b906c200c2be0a"
RECEIPT = "63a7c09c49cc2d44c281f916494ec8384b98340130cba979ea5fa6d5503adb00"


def read(path):
    with path.open("rb") as stream:
        data = stream.read(131073)
    require(len(data) <= 131072, "oversized input")
    return data


def inputs(folder):
    source = read(HERE.parent / "hia_state_workloads/tasks.hepta")
    receipt = read(HERE.parent / "hia_leaf_pairs/results.json")
    obj, shared = (read(folder / name) for name in ("paired.o", "paired.so"))
    return source, receipt, obj, shared


def verify(source, receipt, obj, shared, queries=None):
    require(digest(source) == SOURCE, "HIA workload identity")
    require(digest(receipt) == RECEIPT, "historical measurement identity")
    record = json.loads(receipt)
    measured = record["images"]["paired"]
    text, obj_base = image(obj, False)
    linked, so_base = image(shared, True)
    ranges = []
    for start, end in CODE + TABLES:
        require(text[start:end] == linked[start:end], "linked code or table differs")
        ranges.append({"object_text_offset": start, "bytes": end - start,
                       "object_file_offset": obj_base + start, "shared_file_offset": so_base + start,
                       "sha256": digest(text[start:end])})
    loop = Reader(text).decode()
    require(loop == Reader(linked).decode(), "different loop")
    finite = tables(source, text)
    claims = prove(loop, queries)
    recorded = measured["tables"]["json_marks"]
    for row, bound in zip(recorded, ranges[len(CODE):], strict=True):
        require(row == {"offset": bound["object_text_offset"], "sha256": bound["sha256"],
                        "bytes": bound["bytes"]}, "historical table mismatch")
    require(digest(obj) == measured["object_sha256"], "whole object differs from measurement")
    require(digest(shared) == record["artifacts"]["paired.so"], "whole shared image differs from measurement")
    return {
        "schema": "hepta.hia.experiment.paired-loop-check.v1", "source_sha256": SOURCE,
        "measurement_sha256": RECEIPT, "object_sha256": digest(obj), "shared_sha256": digest(shared),
        "code_ranges": ranges[:len(CODE)], "table_ranges": ranges[len(CODE):],
        "loop": asdict(loop), "finite_domain": finite, "obligations": claims,
        "z3_version": z3.get_version_string(), "check": "fixed_x86_64_scanner_loop",
        "machine_loop_bytes_checked": True, "whole_machine_refinement_proved": False,
        "wrapper_safety_proved": False, "producer_invoked": False, "native_image_executed": False,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--queries", type=Path, help="new directory for independent SMT-LIB replay")
    args = parser.parse_args()
    queries = []
    report = verify(*inputs(args.folder), queries=queries)
    if args.queries:
        args.queries.mkdir(mode=0o700)
        for i, query in enumerate(queries, 1):
            with (args.queries / f"claim-{i}.smt2").open("x", encoding="ascii") as stream:
                stream.write(query)
    print(json.dumps(report, indent=2, sort_keys=True))
