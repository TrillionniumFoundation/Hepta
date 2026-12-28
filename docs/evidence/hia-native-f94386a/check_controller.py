"""Bind both v26 installations to the independently recorded component inventory."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[2] / "experiments"
DRIVER = EXPERIMENTS / "hia_controller_components" / "assemble.py"
verify = runpy.run_path(str(DRIVER))["verify"]


def require(ok, problem):
    if not ok:
        raise ValueError(problem)


def load(name):
    return json.loads((HERE / name).read_bytes())


def check(a, b):
    for row in (a, b):
        verify(row)
    volatile = {"qualification_sha256", "refusals_sha256"}
    for field in volatile:
        require(a[field] != b[field] and all(len(bytes.fromhex(r[field])) == 32 for r in (a, b)),
                "identical or absent receipts")
    require({k: v for k, v in a.items() if k not in volatile}
            == {k: v for k, v in b.items() if k not in volatile}, "replay mismatch")
    parts = load("components.json")
    pins = {}
    for group, prefix in (("stateful", "hia-"), ("controller-stdio", "hia-agent-"), ("controller-tools", "")):
        require(parts[group]["complete"] is True, group)
        for key, product in parts[group]["products"].items():
            pins[prefix + key] = product["sha256"]
    catalog = "HIA_AGENT_NATIVE_TOOL_CATALOG.json"
    pins[catalog] = sha256((HERE.parents[1] / catalog).read_bytes()).hexdigest()
    require(len(pins) == 20, "component domain")
    report = json.loads((EXPERIMENTS / "hia_schema_controller" / "report.json").read_bytes())
    require(report["status"] == "PASS" and report["source_commit"] == a["source_commit"]
            and report["controller_calls"] == 282 and report["native_adapter_calls"] == 270
            and report["service_records"] == 42 and report["tool_kinds"] == 12
            and report["tests"] == 25, "schema receipt")
    for key, role in (("input", "input"), ("response", "response"), ("verify", "proof")):
        product = report["products"][key]
        require(product["mode"] == 6 and product["role"] == "mcp-" + role + "-schema", key)
        pins["hia-agent-" + product["role"]] = product["elf_sha256"]
    require(pins == a["inputs"], "controller inputs")


if __name__ == "__main__":
    first, second = load("controller.json"), load("controller-second.json")
    check(first, second)
    mutations = [
        ("inputs", "hia-agent-mcp-input-schema", "0" * 64),
        ("inputs", "hia-job-entry", "0" * 64),
        ("inputs", "hia-directory-package-build", "0" * 64),
        ("refusals", "missing_role", 65), ("refusals", "wrong_tool_pin", 0),
        (None, "manifest_sha256", "0" * 64), (None, "production_activated", True),
        (None, "published_on_refusal", 1), (None, "exec_count", 86),
        (None, "qualification_sha256", first["qualification_sha256"]),
    ]
    for group, key, value in mutations:
        changed = deepcopy(second)
        (changed if group is None else changed[group])[key] = value
        try:
            check(first, changed)
        except ValueError:
            continue
        raise ValueError("bad projection accepted for " + key)
    print("Two private v26 installs, 19 roles, 36 refusals each and 10 projection controls verified.")
