"""Check private per-entry records without ignoring solver results or changing the 60 s ceiling."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def check(value, why):
    if not value:
        raise ValueError(why)


def reconcile(root):
    summary = {}
    modes = ("first","checked-first","checked-cross","checked-local")
    operations = 0
    for mode in modes:
        here = root/mode
        data = json.loads((here/"report.json").read_bytes())
        check(len(data["entries"]) == 10, "entry count")
        for name, record in data["entries"].items():
            raw = (here/name/"validation.json").read_bytes()
            check(sha256(raw).hexdigest() == record["validation_sha256"], "raw validation")
            v = json.loads(raw)
            check(v["ok"] and v["complete"] and v["status"] == "smt_validated" and
                  0 < v.pop("elapsed_seconds") < 60, "status or deadline")
            rows = v["obligations"]
            check(len(rows) in (9,10) and record["query_sha256"] == [q["query_sha256"] for q in rows], "obligations")
            remaining = 60000
            for row in rows:
                ms = row.pop("solver_timeout_ms")
                elapsed = row.pop("elapsed_seconds")
                check(0 < ms <= remaining and 0 <= elapsed < ms/1000 and row["result"] == row["expected"], "solver")
                remaining = ms
                p = here/name/"queries"/row["query_file"]
                check(sha256(p.read_bytes()).hexdigest() == row["query_sha256"], "original query")
                operations += 1
            key = sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            check(summary.setdefault(name,key) == key, "non-timing field changed")
    check(operations == 380 and len(summary) == 10, "scope")
    print(json.dumps(dict(validation_records=40, checked_query_files=operations, normalized_sha256=summary),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    reconcile(Path(sys.argv[1]).resolve(strict=True))
