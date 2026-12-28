"""Read only a locally owned original build and compare all 62 partition inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def pin(p):
    return sha256(p.read_bytes()).hexdigest()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def verify(build, expected, results):
    need = json.loads(results.read_bytes())
    doc = build / "build.json"
    check(pin(doc) == expected and build == build.resolve(), "build identity")
    receipts = json.loads(doc.read_bytes())["receipts"]
    check(len(receipts) == len(need) == 62 and {Path(p).stem for p in receipts} == set(need), "roster")
    for path, row in receipts.items():
        folder = Path(row["consumer_folder"])
        check(folder.resolve() == folder and build in folder.parents, path)
        report = folder / "report.json"
        check(pin(report) == row["consumer_report_sha256"], "receipt")
        observed = need[Path(path).stem]
        check(observed["source"] == row["source_sha256"] == pin(folder / "input.hepta")
              and observed["workspace"] == pin(folder / "workspace.json")
              and observed["facts"] == pin(folder / "partition.json"), path)
    check(pin(doc) == expected, "changed build")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--build-sha256", required=True)
    p.add_argument("--records", type=Path, required=True)
    a = p.parse_args()
    verify(a.build, a.build_sha256, a.records)
    print("62 workspace and partition pairs matched the retained build.")
