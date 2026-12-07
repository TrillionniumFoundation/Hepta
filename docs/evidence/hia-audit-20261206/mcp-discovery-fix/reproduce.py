"""Reproduce the discovery repair's local domain checks, without live MCP access."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.qualify_hia_json_wire_native_callers import DEFAULT_MODULES

HERE = Path(__file__).resolve().parent
MODULES = (*DEFAULT_MODULES, "tests.test_hia_agent_tool_discovery", "tests.test_hia_selfhost_contract")
SOURCES = ("hepta/hia_agent_service.py", "docs/HIA_AGENT_PROOF_RESULTS.md",
           "tests/test_hia_agent_tool_discovery.py", "tools/hia_selfhost_contract.py",
           "docs/HIA_SELFHOST_CORE_SUPPORT.json", "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")


def stamp():
    return datetime.now(timezone.utc).isoformat()


def identities():
    return {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES}


class Recorder(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.discovery_observations = []
        self.started = {}

    def startTest(self, test):
        self.started[test.id()] = stamp()
        super().startTest(test)

    def stopTest(self, test):
        if type(test).__module__ == "tests.test_hia_agent_tool_discovery":
            client = getattr(test, "client", None)
            self.discovery_observations.append({
                "test": test.id(), "started_at": self.started[test.id()], "finished_at": stamp(),
                "catalog_sha256": None if client is None else client.catalog_sha256,
                "calls": [] if client is None else client.records,
            })
        super().stopTest(test)


def main():
    report_path = HERE / "local-domain-report.json"
    trace_path = HERE / "local-discovery-trace.json"
    log_path = HERE / "local-domain-tests.txt"
    if any(path.exists() for path in (report_path, trace_path, log_path)):
        raise SystemExit("Preserve prior evidence: use a fresh checkout/evidence directory.")
    before = identities()
    counts = {name: unittest.defaultTestLoader.loadTestsFromName(name).countTestCases()
              for name in MODULES}
    started = stamp()
    clock = time.monotonic_ns()
    with log_path.open("x", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2, resultclass=Recorder).run(
            unittest.defaultTestLoader.loadTestsFromNames(MODULES))
    after = identities()
    elapsed = time.monotonic_ns() - clock
    report = {
        "schema": "hia-audit.discovery-repair.local-domain.v1",
        "scope": "local actual HIAAgentService; not live MCP, selected native wire owner, or cold qualification",
        "started_at": started, "finished_at": stamp(), "elapsed_ns": str(elapsed),
        "module_counts": counts, "tests_run": result.testsRun,
        "failures": [{"test": test.id(), "traceback": text} for test, text in result.failures],
        "errors": [{"test": test.id(), "traceback": text} for test, text in result.errors],
        "skips": [{"test": test.id(), "reason": reason} for test, reason in result.skipped],
        "source_sha256_before": before, "source_sha256_after": after,
        "source_stable": before == after,
        "passed": result.wasSuccessful() and not result.skipped and before == after,
        "native_fixture_scope": "The new discovery fixture retains three local candidates, proves/refutes Core equivalence, emits one shared image, and checks encoding plus independent native refinement. It never invokes evaluate/adopt/rollback.",
        "existing_regression_scope": "The original 91 tests include isolated local lifecycle/adoption fixtures. No live worker or production slot is accessed.",
        "cold_experiment_backfilled": False, "live_worker_deployed": False,
    }
    trace_path.write_text(json.dumps({"schema": "hia-audit.discovery-repair.local-call-trace.v1",
        "scope": report["scope"], "observations": result.discovery_observations}, indent=2) + "\n")
    report["trace_sha256"] = sha256(trace_path.read_bytes()).hexdigest()
    report["log_sha256"] = sha256(log_path.read_bytes()).hexdigest()
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"passed": report["passed"], "tests_run": result.testsRun,
                      "errors": len(result.errors), "failures": len(result.failures),
                      "skips": len(result.skipped), "report": str(report_path)}, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
