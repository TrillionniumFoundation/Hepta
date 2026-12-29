"""Compare two trusted snapshot readers on the same admitted Worker sources.

Run in an isolated interpreter from the original, untouched checkout. This
benchmark imports a second local Python implementation and cannot qualify it.
"""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time

sys.path.insert(0, str(Path.cwd()))
from hepta import hia_module_compiler_v9_generation_json_producer as profile
from tools.build_hia_json_preflight import admit_cold_build


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def admit(cold_path, pin):
    raw = cold_path.read_bytes()
    require(digest(raw) == pin, "cold report pin differs")
    outer = json.loads(raw)
    nested = Path(outer["nested_report"]).read_bytes()
    require(digest(nested) == outer["nested_report_sha256"], "nested report differs")
    generations = json.loads(nested)["generations"]
    require(len(generations) == 3, "three generations required")
    image = Path(generations[-1]["produced_image"]).read_bytes()
    require(digest(image) == generations[-1]["produced_sha256"], "B3 differs")
    sources = admit_cold_build(image, raw)
    root = profile.ROOT
    require(root == Path.cwd(), "run from the selected checkout root")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    source_map, snapshots = profile.module.capture_sources()
    for item in snapshots:
        require(sources[item.path.relative_to(root).as_posix()] == digest(item.raw),
                "Worker source differs from the admitted cold roster")
    return {
        "head": head, "python": platform.python_version(),
        "cold_report_sha256": pin, "nested_report_sha256": digest(nested),
        "cold_files": len(sources), "b3_sha256": digest(image),
        "worker_source_map_sha256": digest(source_map),
        "worker_files": len(snapshots), "worker_bytes": sum(len(x.raw) for x in snapshots),
        "reader_sha256": digest((root / "hepta/hia_program_selfhost.py").read_bytes()),
        "harness_sha256": digest(Path(__file__).read_bytes()),
    }, snapshots


def measure(calls, pairs, check):
    samples = {name: [] for name in calls}
    for index in range(pairs):
        for name in (tuple(calls) if index % 2 == 0 else tuple(reversed(calls))):
            start_wall, start_process = time.monotonic_ns(), time.process_time_ns()
            value = calls[name]()
            wall = time.monotonic_ns() - start_wall
            process = time.process_time_ns() - start_process
            check(value)
            del value
            samples[name].append([wall, process])
    return {
        "first_pair_order": list(calls), "alternate_pair_order": True,
        "wall_process_ns": samples,
        "median_wall_ms": {k: round(median(x[0] for x in v) / 1e6, 3)
                           for k, v in samples.items()},
        "median_process_ms": {k: round(median(x[1] for x in v) / 1e6, 3)
                              for k, v in samples.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", required=True, type=Path)
    parser.add_argument("--cold-pin", required=True)
    parser.add_argument("--candidate", required=True, type=Path,
                        help="trusted candidate hia_program_selfhost.py source")
    parser.add_argument("--candidate-pin", required=True)
    args = parser.parse_args()
    evidence, snapshots = admit(args.cold, args.cold_pin)
    candidate = args.candidate.resolve(strict=True)
    require(candidate.name == "hia_program_selfhost.py"
            and digest(candidate.read_bytes()) == args.candidate_pin,
            "candidate source differs")
    require(not Path(importlib.util.cache_from_source(str(candidate))).exists(),
            "provide candidate source without a bytecode cache")
    spec = importlib.util.spec_from_file_location("hepta._snapshot_trial", candidate)
    trial = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = trial
    spec.loader.exec_module(trial)

    def sweep(reader):
        return tuple(reader(item.path, profile.module.SOURCE_FILE_LIMIT) for item in snapshots)

    def check(found):
        for expected, actual in zip(snapshots, found, strict=True):
            require((actual.path, actual.raw, actual.identity)
                    == (expected.path, expected.raw, expected.identity),
                    "snapshot path, bytes or metadata differ")

    evidence["candidate_sha256"] = args.candidate_pin
    evidence["source_file_limit"] = profile.module.SOURCE_FILE_LIMIT
    evidence["timings"] = measure({
        "original": lambda: sweep(profile.module._read),
        "candidate": lambda: sweep(trial._read),
    }, 6, check)
    require(digest(candidate.read_bytes()) == args.candidate_pin, "candidate changed")
    require(profile.module.capture_sources()[1] == snapshots, "source roster changed")
    print(json.dumps(evidence, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
