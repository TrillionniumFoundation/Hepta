"""Compare the selected builder observations on the integrated checkout."""
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    "encoder": "4aef216a522770c3ed8dd4bb8910de8599f5335eaf4e0d8134b9c7964e1d0b22",
    "matrix": "c5be3c79ad353abb19df30cd9b976373b3e592123e8027d412e8208b69d37c98",
    "tests": "80cce2c7d2b6b373cc31ca08dc3638120f97c32d345b0f3c2e2fbfde0147c36a",
}


def need(test, reason):
    if not test:
        raise ValueError(reason)


def verify():
    for name, digest in PINS.items():
        raw = (HERE/(name+".json")).read_bytes()
        need(sha256(raw).hexdigest() == digest, name)
        actual = json.loads(raw)
        prior = json.loads((HERE.parent/(name+".json")).read_bytes())
        if name == "tests":
            for key, expected in actual["sha256"].items():
                folder = HERE if key == "matrix" else HERE.parent
                need(sha256((folder/(key+".json")).read_bytes()).hexdigest() == expected, key)
            need(actual["unique_tests"] == 170 and actual["status"] == "PASS", name)
            for doc in (actual, prior):
                doc["sha256"].pop("matrix")
        elif name == "matrix":
            need(actual["cold_checks"] == 11 and actual["cold_elapsed_ns"] < 180*10**9
                 and len(actual["roles"]) == 54 and not actual["compile_or_manifest_fallback"]
                 and sum(t["native_commands"] for t in actual["roles"].values()) == 486, name)
            for key in ("cold_elapsed_ns", "cold_report_sha256", "source_builder_manifest_sha256"):
                need(actual.pop(key) != prior.pop(key), "distinct builds")
        else:
            need(actual["same_unique_tests"] == 79 and actual["native_operations_per_run"] == 93605
                 and not actual["retained_entries"] and not actual["production_activated"], name)
        need(actual == prior, "caller or program drift")
    print("Verified all 54 selected roles, 170 distinct tests and both encoder routes.")


if __name__ == "__main__":
    verify()
