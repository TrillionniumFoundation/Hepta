"""Compare complete sealed native journals from independently compiled drivers.

The original physical producer reader, 30-second native compile calls and each
plan's 180+3-second boundary are retained. This development component gate does
not replace the full sixty-phase cold qualification or select a default.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import random
import resource
import signal
import struct
import subprocess
import sys
import time
import traceback

from tools import generate_hia_cold_argument_record_driver as generated
from tools import generate_hia_cold_qualification_driver as parent
from tools import hia_cold_argument_record_coalescing as author
from tools.generate_hia_cold_qualification_plan import Plan
from tools.hia_cold_qualification_journal import journal_records
from tools.qualify_hia_cold_qualification_codec_lz import decode
from tools.qualify_hia_cold_driver_frame import CurrentFrameCustody, CurrentFrameSeeds, run_plan, pin

ROOT = Path(__file__).resolve().parents[1]
WORK_SECONDS = 240
COMPILES = (("seed_cold_bulk_word_backend.hepta", "v1"), ("seed_backend_filter_packer.hepta", "v1"),
            ("cold_qualification_driver_packer.hepta", "v1"), ("seed_word_backend.hepta", "v1"),
            ("cold_sha256_stream.hepta", "word"), ("seed_cold_endian_shift_backend.hepta", "v1"),
            ("cold_sha256_nonalias_rolling.hepta", "cold-endian-shift"),
            ("cold_sha256_alias_packer.hepta", "word"),
            ("old-driver.hepta", "cold-bulk-word"), ("new-driver.hepta", "cold-bulk-word"))


def logical_journal(raw):
    at, chunks, logical, physical = 0, {}, bytearray(), []
    while at < len(raw):
        author.require(len(raw) - at >= 32, "complete physical chunk header required")
        magic, size, payload, mode = struct.unpack_from("<8s3Q", raw, at)
        end = at + 32 + payload
        author.require(0 < size <= 16384 and end <= len(raw), "original whole chunk extent differs")
        if magic == b"HIAQAZ03":
            author.require(payload == 8 and mode == 3, "complete original back-reference required")
            offset = struct.unpack_from("<Q", raw, at + 32)[0]
            author.require(offset in chunks and offset < at, "back-reference is not an earlier physical boundary")
            decoded = chunks[offset]
        else:
            author.require(magic in (b"HIAQAZ01", b"HIAQAZ02"), "unknown original physical chunk")
            decoded = decode(raw[at:end])
            chunks[at] = decoded
        author.require(len(decoded) == size, "whole back-reference/decoded raw extent differs")
        logical.extend(decoded)
        physical.append({"offset": at, "extent": end - at, "raw_bytes": size, "mode": mode})
        at = end
    author.require(at == len(raw), "physical journal has trailing bytes")
    return bytes(logical), physical


def plans():
    p, word = Plan(), bytes(range(8))
    first = p.literal(word)
    for count in range(1, 129):
        result = p.concat(*([first] * count))
        wanted = p.literal(word * count)
        p.compare(result, wanted)
        p.drop(result, wanted)
    p.drop(first)
    rows = [("all-arguments", p, word)]
    p, value = Plan(), 0x8172635445362718
    first = p.literal(struct.pack("<Q", value))
    for _ in range(2048):
        p.word(first, 0, value)
    p.drop(first)
    rows.append(("word-heavy", p, word))
    p, rng = Plan(), random.Random(0x4a4f55524e414c)
    for size in (0, 1, 7, 8, 31, 32, 33, 63, 64, 65, 1023, 1024, 16384, 16385, 65536):
        data = rng.randbytes(size)
        value = p.literal(data)
        full = p.concat(value, value, value, value, value)
        wanted = p.literal(data * 5)
        p.compare(full, wanted)
        p.drop(value, full, wanted)
    rows.append(("payload-boundaries", p, rng.randbytes(256)))
    author.require([len(p.nodes) for _, p, _ in rows] == [514, 2050, 75], "fixed complete plan inventory differs")
    return rows


def write(path, raw, executable=False):
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o500 if executable else 0o400)
    author.require(path.read_bytes() == raw, "new complete product differs")
    return path


def qualify(bootstrap, output, expected_head):
    author.require(sys.flags.optimize == 0, "all original native and journal assertions must remain enabled")
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    bootstrap = Path(bootstrap).resolve(strict=True)
    report = {"schema": "hia.private127.argument-journal-native.v1", "passed": False,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "performance_claimed": False, "profile": author.PROFILE, "products": {}, "plans": []}
    started = time.monotonic_ns()
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args], timeout=30).decode().strip()
    author.require(git("rev-parse", "HEAD") == expected_head and not git("status", "--porcelain=v1", "--untracked-files=all"),
                   "exact clean component source required")
    report["source"] = {"head": expected_head, "tree": git("rev-parse", "HEAD^{tree}")}
    paths = ["tools/qualify_hia_cold_argument_records.py", "tools/generate_hia_cold_argument_record_driver.py",
             "tools/hia_cold_argument_record_coalescing.py", "tools/hia_cold_qualification_driver_syscalls.S",
             "tools/generate_hia_cold_qualification_driver.py", generated.OUTPUT]
    paths += ["examples/hia_bootstrap/" + name + ".hepta" for name in
              ("cold_qualification_driver", "cold_qualification_driver_packer", "cold_sha256_stream",
               "cold_sha256_nonalias_rolling", "cold_sha256_alias_packer", "seed_word_backend",
               "seed_cold_endian_shift_backend", "seed_cold_bulk_word_backend", "seed_backend_filter_packer")]
    custody = CurrentFrameCustody(ROOT, bootstrap, output, paths)
    seeds = CurrentFrameSeeds(ROOT, bootstrap, output / "construction", custody)
    def publish(name, raw, executable=False):
        path = write(output / name, raw, executable)
        seeds.record_product(path, raw, executable)
        report["products"][name] = pin(raw)
        return path
    def save():
        seeds.save()
        report["elapsed_ns"] = time.monotonic_ns() - started
        (output / "REPORT.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    try:
        current, source_report = generated.rendered()
        author.require(current == custody.inputs.read(ROOT / generated.OUTPUT), "current HIA differs from complete author")
        old = custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_qualification_driver.hepta")
        author.require(old == parent.render_assembly(parent.document(parent.policy_source(), generated.MODULE)).encode(),
                       "complete predecessor HIA differs")
        report["source_relation"] = source_report
        seeds.backend("cold-bulk-word")
        packer_flat = seeds.compile(custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_qualification_driver_packer.hepta"))
        packer = publish("driver-packer", seeds.invoke(seeds.output / "hia-seed-filter-pack",
            b"HIAFLT01" + struct.pack("<Q", len(packer_flat)) + packer_flat), True)
        fallback = seeds.compile(custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_sha256_stream.hepta"), "word")
        fast = seeds.compile(custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta"), "cold-endian-shift")
        sha_packer_flat = seeds.compile(custody.inputs.read(ROOT / "examples/hia_bootstrap/cold_sha256_alias_packer.hepta"), "word")
        sha_packer = publish("sha-packer", seeds.invoke(seeds.output / "hia-seed-filter-pack",
            b"HIAFLT01" + struct.pack("<Q", len(sha_packer_flat)) + sha_packer_flat), True)
        sha = seeds.invoke(sha_packer, b"HIASHA01" + struct.pack("<2Q", len(fallback), len(fast)) + fallback + fast)
        publish("sha.flat", sha)
        drivers = {}
        for lane, raw in (("old", old), ("new", current)):
            source_path = publish(lane + "-driver.hepta", raw)
            flat = seeds.compile(raw, "cold-bulk-word", source_path=source_path)
            publish(lane + "-driver.flat", flat)
            image = seeds.invoke(packer, b"HIAQDP01" + struct.pack("<2Q", len(flat), len(sha)) + flat + sha)
            prefix, holes = parent.template()
            expected = bytearray(prefix + flat + sha)
            struct.pack_into("<Q", expected, 96, len(expected))
            struct.pack_into("<Q", expected, 104, len(expected))
            struct.pack_into("<I", expected, holes["policy_hole"], len(prefix) - holes["policy_hole"] - 4)
            struct.pack_into("<I", expected, holes["sha_hole"], len(prefix) + len(flat) - holes["sha_hole"] - 4)
            author.require(image == bytes(expected), "complete independent driver pack reference differs")
            drivers[lane] = publish(lane + "-driver", image, True)
        author.require([(Path(row["source_path"]).name, row["profile"]) for row in seeds._compiles] == list(COMPILES)
                       and len(seeds.calls) == 39, "complete 10-source/39-native producer domain differs")
        author.require({row[key] for row in seeds._compiles
                        for key in ("assembly_call", "projector_call", "backend_call")}
                       == {row["index"] for row in seeds.calls
                           if row["input_kind"] in ("assembly", "projection", "backend")},
                       "complete current compilation omitted or borrowed a producer invocation")
        seeds.verify()
        save()
        print("ARGUMENT_JOURNAL_NATIVE_CONSTRUCTION_PASS", len(seeds.calls), flush=True)
        for group, plan, sample in plans():
            author.require(all(meta["operation"] != 5 for _, meta in plan.nodes),
                           "these independent journal plans must not spawn target descendants")
            expected_logical = None
            for round_index in range(2):
                for lane in (("old", "new") if round_index == 0 else ("new", "old")):
                    folder = output / (group + "-round" + str(round_index) + "-" + lane)
                    before_cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
                    row = run_plan(folder, drivers[lane], bootstrap, plan, sample, custody=custody)
                    after_cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
                    physical = custody.inputs.read(folder / "journal.hiaqj")
                    logical, chunks = logical_journal(physical)
                    records = journal_records(logical)
                    author.require(len(records) == len(plan.nodes), "complete actual journal node inventory differs")
                    for record, (node, meta) in zip(records, plan.nodes, strict=True):
                        author.require(record["op"] == meta["operation"] and record["id"] == meta["id"]
                            and record["args"] == meta["args"] and record["failure"] == 0
                            and record["payload"] == node[32 + len(meta["args"]) * 8:],
                            "actual complete journal differs from the original immutable plan")
                    if expected_logical is None:
                        expected_logical = logical
                    author.require(logical == expected_logical, "full actual logical journal bytes differ")
                    write(folder / "logical.bin", logical)
                    custody.inputs.watch(folder / "logical.bin", logical)
                    row.update(group=group, round=round_index, lane=lane, logical=pin(logical),
                               complete_nodes=len(records), physical_chunks=len(chunks),
                               child_user_seconds=after_cpu.ru_utime-before_cpu.ru_utime,
                               child_system_seconds=after_cpu.ru_stime-before_cpu.ru_stime)
                    report["plans"].append(row)
                    print("ARGUMENT_JOURNAL_PLAN_PASS", group, round_index, lane, row["elapsed_ns"], flush=True)
                    save()
        expected_cases = [(group, n, lane) for group, _, _ in plans() for n in range(2)
                          for lane in (("old", "new") if n == 0 else ("new", "old"))]
        author.require([(row["group"], row["round"], row["lane"]) for row in report["plans"]] == expected_cases
                       and len(custody.plan_records) == 12, "complete twelve-plan comparison required")
        custody.verify_plans()
        seeds.verify()
        custody.check()
        author.require(git("rev-parse", "HEAD") == expected_head and not git("status", "--porcelain=v1", "--untracked-files=all"),
                       "component source changed during native comparison")
        report.update(passed=True, compiler_invocations=len(seeds.calls), driver_invocations=12,
                      total_native_entries=len(seeds.calls)+12, logical_node_observations=sum(row["complete_nodes"] for row in report["plans"]),
                      component_work_seconds=WORK_SECONDS, per_compile_seconds=30,
                      plan_work_seconds=180, plan_cleanup_seconds=3, all_complete_journals_equal=True)
        save()
        custody.check()
        seeds.verify()
        custody.verify_plans()
        return report
    except BaseException:
        report.update(passed=False, error=traceback.format_exc())
        save()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    def deadline(signum, frame):
        raise TimeoutError("fixed 240-second whole component work budget")
    previous = signal.signal(signal.SIGALRM, deadline)
    signal.setitimer(signal.ITIMER_REAL, WORK_SECONDS)
    try:
        result = qualify(args.bootstrap, args.output, args.expected_head)
        print(json.dumps({key: result[key] for key in ("passed", "compiler_invocations", "driver_invocations",
              "total_native_entries", "logical_node_observations", "whole_cold_qualified")}), flush=True)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


if __name__ == "__main__":
    main()
