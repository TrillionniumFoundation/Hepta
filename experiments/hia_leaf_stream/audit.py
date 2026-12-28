"""Check archived observations, including independent transition reconstruction."""
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "hia_leaf_opt"
ORIGINAL = HERE.parent / "hia_state_workloads"
PIN = "284f5e2024758307befb81f34e6b1fe19e748a2cc76586d73b9339c019784aad"
COMPACT = "29f682e7f3c78e679816b030ab0aa3a23c75ba62da7bdaa7e5658e04ca1fb732"
BASE = "f7fcf356636910824e94932a78687709c3b9ea521f19acd5f7c9a3c77352e17a"
ARMS = ["hia", "compact", "flow", "tables", "cpp", "rust"]
TASKS = ["histogram", "json_marks", "ci_record"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def need(ok, label):
    if not ok:
        raise ValueError("stream evidence mismatch: " + label)


def transition_digest():
    raw = bytearray()
    for byte in range(256):
        for state in range(4):
            if state == 0:
                pair = (1, 1) if byte == 34 else (byte if byte in b"{}[]:," else 0, 0)
            elif state == 2:
                pair = (0, 1)
            elif byte == 34:
                pair = (2, 0)
            else:
                pair = (0, 2 if byte == 92 else 1)
            raw.extend(pair)
    return sha256(raw).hexdigest()


def images(data, prior):
    for key in ("hia", "compact"):
        need(data["counts"][key] == prior["counts"][key], "fixed disassembly")
    baseline = prior["images"]["compact"]
    need(data["images"]["compact"] == baseline, "prior lowering")
    for mode in ("flow", "tables"):
        image = data["images"][mode]
        need(image["mode"] == mode and image["artifact_sha256"] == data["artifacts"][mode+".so"]
             and image["profile"] == "hepta.hia.program.direct-x86_64-stream-leaf.v1", "image")
        for key in ("core_sha256", "input_sha256", "target", "ordinary_object_sha256", "exports",
                    "foreign_buffer_exports", "linker_sha256", "flags"):
            need(image[key] == baseline[key], key)
        need(image["backend_refinement_proved"] is False and
             image["native_execution_qualified"] is False, "claim boundary")
        for task in TASKS[:2]:
            fn = image["functions"][task]
            for key in ("entry", "elided", "frame", "spill_words"):
                need(fn[key] == baseline["functions"][task][key], key)
            stats = fn["stats"]
            need(stats["indexed"] >= 2 and stats["repeated_headers"] == 1
                 and stats["fused_comparisons"] >= 2, "control flow")
            if task == "histogram":
                need(stats["unrolled_loops"] == 1 and stats["memory_adds"] == stats["scaled_offsets"] == 9,
                     "eight ordered copies plus scalar tail")
            if mode == "tables" and task == "json_marks":
                table, = fn["tables"]
                need(stats["table_rows"] == 1024 and table["bytes"] == 2048 and
                     table["offset"] % 64 == 0 and table["offset"] + table["bytes"] == image["machine_text_bytes"]
                     and table["sha256"] == transition_digest(), "transition rows")
            else:
                need(fn["tables"] == [] and "table_rows" not in stats, "unexpected table")
    need(data["images"]["flow"]["functions"]["histogram"] ==
         data["images"]["tables"]["functions"]["histogram"], "same histogram lowering")


def verify(data, prior, initial):
    need(data["schema"] == "hepta.hia.leaf-stream.v1" and data["previous"] == COMPACT and
         prior["baseline_sha256"] == BASE, "receipt chain")
    for file, expected in data["sources"].items():
        need(digest(HERE.parents[1] / "hepta" / file) == expected, file)
    for file, expected in initial["sources"].items():
        need(digest(ORIGINAL / file) == expected, file)
    need(digest(HERE / "measure.py") == data["driver_sha256"] and
         digest(PREVIOUS / "measure_leaf.py") == prior["driver_sha256"], "drivers")
    for key in ("cpu", "kernel", "fields", "affinity", "nice"):
        need(data[key] == prior[key], key)
    for file in ("observe", "hia.so", "compact.so", "cpp.so", "rust.so"):
        need(data["artifacts"][file] == prior["artifacts"][file], file)
    need(data["arms"] == ARMS and data["failures"] == 0 and data["post_run_verified"] is True, "success")
    need(data["controls"] == {a: initial["controls"]["hia"] for a in ARMS}, "ABI controls")
    errors = [("histogram", 984, 0, 1), ("histogram", 2055, 1, 0),
              ("json_marks", 0, 122, 123), ("json_marks", 8, 1, 0)]
    need(data["negative_controls"] == [
        [task, arm, pos, 71, f"MISMATCH {pos} {bad} {good}"]
        for task, pos, bad, good in errors for arm in ARMS], "negative controls")
    images(data, prior)
    for task in TASKS[:2]:
        need(data["datasets"][task] == initial["datasets"][task], "fixed oracles")
    archive = data["datasets"]["ci_record"]
    need(archive["bytes"] == 53015541 and archive["sha256"] ==
         "bb2452d2d7f7c02841983ded3b899836d9ae4c620cc9bb89b137fb9a1bdd1c37" and
         archive["reference_sha256"] == "bad6df463075212cf764035f902d4ae5280fc9a069d0d883c42a43a3e716ca2d"
         and sum(archive["symbols"].values()) == archive["bytes"]
         and archive["symbols"]["1"] == archive["symbols"]["2"] == 1022336 and
         archive["boundary_states"] == {"0": 2989, "1": 3419, "2": 65} and
         archive["chunks"] == 6473 and archive["reference_bytes"] == archive["bytes"] + 8*6473,
         "archive coverage")
    rounds = data["rounds"]
    need(len(rounds) == 24 and all(sorted(r) == sorted(ARMS) for r in rounds), "rounds")
    need(all(Counter(col) == {a: 4 for a in ARMS} for col in zip(*rounds)), "positions")
    pairs = Counter((x, y) for r in rounds for x, y in zip(r, r[1:]))
    need(pairs == {p: 4 for p in permutations(ARMS, 2)}, "adjacent pair balance")
    expected = [(r, TASKS[(i+r) % 3], a) for r, order in enumerate([ARMS, *rounds], -1)
                for i in range(3) for a in order]
    measured = {task: {a: [] for a in ARMS} for task in TASKS}
    for key, row in zip(expected, data["samples"], strict=True):
        r, task, arm, fields = row
        need((r, task, arm) == key and type(fields) is list and
             all(type(x) is int and x >= 0 for x in fields), "process")
        stats = dict(zip(data["fields"], fields, strict=True))
        case = data["datasets"][task]
        need(stats["chunks"] == case["chunks"] and stats["checked_bytes"] == case["reference_bytes"] and
             stats["peak_hwm_kib"] >= stats["ready_hwm_kib"] > 0 and stats["elapsed_ns"] > 0,
             "coverage and counters")
        if r >= 0:
            measured[task][arm].append(stats)
    return measured


def summarize(measured):
    for task, arms in measured.items():
        print(task, "median_ms p95_ms peak_KiB ordinary/arm compact/arm arm/rust arm/cpp")
        times = {a: sorted(x["elapsed_ns"] for x in rows) for a, rows in arms.items()}
        med = {a: median(ns) for a, ns in times.items()}
        for a, stats in arms.items():
            need(len(stats) == 24, "sample count")
            print(a, f"{med[a]/1e6:.3f} {times[a][22]/1e6:.3f}",
                  max(v["peak_hwm_kib"] for v in stats),
                  f"{med['hia']/med[a]:.3f} {med['compact']/med[a]:.3f}",
                  f"{med[a]/med['rust']:.3f} {med[a]/med['cpp']:.3f}")
        for ref in ("rust", "cpp"):
            ratios = [a["elapsed_ns"]/b["elapsed_ns"] for a, b in
                      zip(arms["tables"], arms[ref], strict=True)]
            print("paired tables/"+ref, "faster rounds", sum(x < 1 for x in ratios),
                  f"range {min(ratios):.3f} to {max(ratios):.3f}")


if __name__ == "__main__":
    files = [folder / "results.json" for folder in (HERE, PREVIOUS, ORIGINAL)]
    need([digest(f) for f in files] == [PIN, COMPACT, BASE], "published receipts")
    summarize(verify(*(json.loads(f.read_bytes()) for f in files)))
