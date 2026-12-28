"""Offline validation of the Android ART and native reload observations."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build
from a64 import digest, require
import redact
import run

PINS = {
    "results.json": "736f9ceaf725e5fa6413592f383af85a53c88418202b06c923eed3e3904dc8fb",
    "../hia_source_scan_arm64/android.json": "d1f83e66b5ebe2faa353d5e928977ff51db37a1d9c4d30a1fe93c68d0e66a664",
    "direct.stdout": "b384265dbf9b61619d3a198ad76687470e3c6fe589ebe05e6d186ad64f605acc",
    "jni-first.stdout": "bef17d8bbca7d7bd85ff4b7069ef225ccb9516da9311d7b3f3f61afd0870a124",
    "jni-second.stdout": "064b1350cd00a6feed0f78329d9a9b460d3eb8187a24da49d4af49ea7660b6b9",
}


def read(name):
    raw = (HERE / name).read_bytes()
    require(digest(raw) == PINS[name], "digest " + name)
    return raw


def verify(report, prior, logs):
    receipt = report["build"]
    require(digest((json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode()) ==
            report["build_sha256"], "build receipt")
    require(receipt["sources"] == build.sources() and
            report["runner_sha256"] == digest((HERE / "run.py").read_bytes()), "test programs")
    require(receipt["objects"] == prior["build"]["builds"], "unchanged HIA objects")
    require(all(receipt[key] == prior[key] for key in ("commit", "tree")), "source identity")
    require(report["corpus_sha256"] == prior["hashes"]["corpus.bin"], "input identity")
    require(len(report["chunks"]) == 2 and
            [row*4 for group in report["chunks"] for row in group] == prior["results"], "prior results")
    for i, label in enumerate(("hia", "other_text")):
        before = prior["corpora"][label]
        require(len(report["chunks"][i]) == before["chunks"], "stream boundaries")
        require(report["streams"][i] == {k: before[k] for k in ("files", "bytes", "sha256")}, "corpus")
    evidence = report["observations"]
    require(evidence["api"] == 36 and evidence["abi"] == "arm64-v8a", "hardware")
    require(all(evidence[k] is True for k in ("cleanup", "binding_stable", "file_hashes_before_after",
                                             "shell_v2")), "device observations")
    require(evidence["process_pattern"] == [0, 1, 1, 2], "process relationship")
    require([item["kind"] for item in evidence["runs"]] == ["art", "direct", "art"], "launch sequence")
    require(all(item["exit_status"] == item["stderr_bytes"] == 0 and
                item["stderr_sha256"] == digest(b"") for item in evidence["runs"]), "process exits")
    require(tuple(report["arms"]) == build.ARMS, "builds")
    samples, identities = [], []
    for i, filename in enumerate(redact.LOGS):
        rows, pids = run.parse(logs[filename], i != 1, report["chunks"], report["streams"],
                               receipt["objects"])
        samples.extend(rows)
        identities.extend(pids)
    require(identities == [1, 2, 2, 3], "redacted process rows")
    require(dict(zip(run.STAGES, samples)) == evidence["samples_ns"], "raw time projection")
    require(len(samples) == 4 and sum(len(t) for phase in samples for task in phase for t in task) == 2304,
            "complete times")
    order = [[(p + r) % 6 for p in (0, 1, 5, 2, 4, 3)] for r in range(24)]
    require(all(Counter(col) == {i: 4 for i in range(6)} for col in zip(*order)), "positions")
    edges = Counter((a, b) for row in order for a, b in zip(row, row[1:]))
    require(edges == {(i, j): 4 for i in range(6) for j in range(6) if i != j}, "pair counts")
    return samples


if __name__ == "__main__":
    samples = verify(json.loads(read("results.json")), json.loads(read("../hia_source_scan_arm64/android.json")),
                     {name: read(name) for name in redact.LOGS})
    print("Median milliseconds", *build.ARMS)
    for name, measurements in zip(run.STAGES, samples):
        for i, task in enumerate(measurements):
            print(name, i, *(f"{median(column)/1e6:.4f}" for column in zip(*task)))
    print("Verified 2,304 timings, 394 JNI controls and two direct load-close cycles")
