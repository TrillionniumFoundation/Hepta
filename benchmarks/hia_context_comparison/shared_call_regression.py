from hashlib import sha256
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

repo, compiler, out = (Path(p).resolve(strict=True) for p in sys.argv[1:])
sys.path.insert(0, str(repo))
from tools import hia_selfhost_loans as loans, hia_selfhost_multi_results as multi


def digest(raw):
    return sha256(raw).hexdigest()


expected = "cc1db1d9129abef63c5e5690f4f8edd1e2e2cc3fd74df5c0b037ad9df59c2638"
if digest(compiler.read_bytes()) != expected:
    raise ValueError("compiler")
for name, ref, gate in (("loans", loans.independent_loan_reference, loans.qualify_loans),
                         ("multi", multi.independent_reference, multi.qualify)):
    with TemporaryDirectory(dir=out) as work:
        cases = ref()
        checks = {}
        observations = gate(Path(work), [("trial", compiler)], checks, cases)
        failures = [k for k in checks if checks[k] is not True]
        print(name, len(checks), len(observations), failures, flush=True)
        record = {"compiler": expected, "case_count": len(cases["cases"]),
                  "refusal_count": len(cases.get("rejected", cases.get("refusals", []))),
                  "checks": checks, "observations": len(observations),
                  "failures": failures, "suite": name,
                  "driver_sha256": digest(Path(__file__).read_bytes())}
        (out / (name + ".json")).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        if failures:
            raise ValueError(name)
