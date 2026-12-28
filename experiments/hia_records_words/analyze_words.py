"""Recompute the six-way word scanner study from all individual process counters."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
W = runpy.run_path(str(HERE / "measure_words.py"))
REPORT = "b28870ba7b589eeca136b4dc2cba64a84452c4794b3c8bd4e41d965e6dde11c4"
PRIOR = "eeeb1b1844adcba41cb8cb0472aa7d6dd2f893867b1cb08819934d530da2c0dc"


def require(ok, name):
    if not ok:
        raise ValueError(name)


def read(path, sha=None):
    raw = path.read_bytes()
    require(sha is None or sha256(raw).hexdigest() == sha, "digest " + path.name)
    return json.loads(raw)


def bindings(report, prior):
    require(report["schema"] == "hia.records.words.v1" and report["words"] == W["WORDS"] and
            report["words_runner_sha256"] == sha256((HERE / "measure_words.py").read_bytes()).hexdigest(),
            "word trial")
    for k in ("source", "tree", "inventory", "generations", "new_generations", "files", "flags",
              "runner_sha256", "bulk_runner_sha256", "record_sha256", "bulk", "batch", "seed",
              "controls", "reference", "author", "full_source", "patch", "candidate", "flat_image",
              "swap_per_compiler"):
        require(report[k] == prior[k], "shared inputs " + k)
    expected = dict(prior["binaries"])
    for k, (sha, size) in W["IMAGES"].items():
        expected[k] = dict(sha256=sha, bytes=size, static_exec=True)
    require(set(report["binaries"]) == set(expected), "binary inventory")
    for k, image in report["binaries"].items():
        require(image["static_exec"] is True and image["bytes"] > 0 and
                (k in ("rust", "cpp") or image == expected[k]), "static image " + k)
    a, b, c, d = report["blocks"]
    require(a["logical_cpus"] == d["logical_cpus"] and b["logical_cpus"] == c["logical_cpus"]
            and len(b["logical_cpus"]) == len(set(report["siblings"])) == 2
            and set(b["logical_cpus"]) < set(a["logical_cpus"]), "CPU selection")
    previous = None
    for n, item in enumerate(report["blocks"]):
        start, end = (datetime.fromisoformat(item[k]) for k in ("start", "finish"))
        require(n == item["block"] and start < end and (previous is None or previous <= start), "trial order")
        previous = end


def summarize(records, full, borrow):
    b = W["base"](borrow)["base"](full)
    b["pinned"](full / "analyze.py", "890be377d1df5868067d1d0b4eb28a09df6a2ae13e28aeb6c53943a40c5546f3")
    counts = runpy.run_path(str(full / "analyze.py"))
    prior = read(borrow / "report.json", PRIOR)
    report = read(records / "report.json", REPORT if records.resolve() == HERE else None)
    bindings(report, prior)
    runner = {"TOOLS": W["TOOLS"], "schedule": lambda i: W["schedule"](b, i)}
    blocks = [counts["rows"](records, item, runner) for item in report["blocks"]]

    def aggregate(data):
        out = counts["aggregate"](data, "borrow_words")
        key = "full_words/stock_words"
        out["paired"][key] = counts["aggregate"](data, "full_words")["paired"][key]
        return out

    return dict(blocks=[aggregate(d) for d in blocks], pooled=aggregate(sum(blocks, [])),
                unrestricted=aggregate(blocks[0] + blocks[3]), bound=aggregate(blocks[1] + blocks[2]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records", type=Path, default=HERE)
    p.add_argument("--full", type=Path, default=HERE.parent / "hia_records_full")
    p.add_argument("--borrow", type=Path, default=HERE.parent / "hia_records_borrow")
    print(json.dumps(summarize(**vars(p.parse_args())), sort_keys=True, indent=2))
