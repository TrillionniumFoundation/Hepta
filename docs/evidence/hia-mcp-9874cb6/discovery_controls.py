"""Replay the private discovery controls without contacting a Worker."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_discovery import decode, verify


def mutations(capture, index):
    def change(field, value):
        candidate = deepcopy(capture)
        candidate["jobs"][index]["status"][field] = value
        return candidate

    yield "exit", change("exit_code", 1)
    yield "terminal_record", change("terminal_publication_confirmed", False)
    yield "durability", change("output_durable", False)
    yield "cancel", change("cancelled", True)
    yield "owner", change("job_id", "different")
    for kind in ("drop", "cursor", "truncate", "backend_pin", "host"):
        candidate = deepcopy(capture)
        row = candidate["jobs"][index]
        if kind == "drop":
            candidate["jobs"].pop(index)
        elif kind == "cursor":
            row["arguments"]["cursor"] = "foreign"
        elif kind == "truncate":
            row["log"] = row["log"][:-1]
        elif kind == "backend_pin":
            old = decode(row["log"])["backend_sha256"]
            new = ("0" if old[0] != "0" else "1") + old[1:]
            row["log"] = row["log"].replace(old, new, 1)
        elif kind == "host":
            row["accepted"]["operation"]["host"] += "-different"
        yield kind, candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("catalog", type=Path)
    args = parser.parse_args()
    original = decode(args.capture.read_bytes())
    catalog = args.catalog.read_bytes()
    expected = verify(original, catalog)
    counts = {}
    for i in range(len(original["jobs"])):
        for name, altered in mutations(original, i):
            try:
                verify(altered, catalog)
            except ValueError:
                counts[name] = counts.get(name, 0) + 1
            else:
                raise ValueError(f"accepted {name} in job {i}")
    if verify(original, catalog) != expected:
        raise ValueError("original result changed")
    print(json.dumps(dict(rejected=counts, total=sum(counts.values()),
                          original_rechecked=True), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
