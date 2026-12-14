"""Keep current source custody separate from an explicit historical behavior view.

The current 502-file capture is never rewritten. Complete service and named
cohort relations create separate historical inputs for the unchanged carrier
and v7 readers. The original tests, qualifiers and child budgets stay unchanged.
Passing this historical comparison does not close current behavior qualification.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import MappingProxyType
import zlib

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools import hia_audit_package_successor as engine
from tools import hia_behavior_integrated_service_successor as integrated
from tools import hia_behavior_typed_service_successor as typed
from tools import hia_bootstrap_carrier_predecessor as carrier
from tools import qualify_hia_behavior_imports as retained_gate
from tools import run_hia_unittest_gate as retained_runner

SELF = "tools/hia_behavior_current_service_successor.py"
PROFILE = "tests/fixtures/hia_behavior_current_service_successor_v1.json"
ARCHIVE = "tests/fixtures/hia_behavior_current_cohort_relations_v1.json.gz"
AUTHOR = "tools/generate_hia_behavior_current_service_successor.py"
TEST = "tests/test_hia_behavior_current_service_successor.py"
PROFILE_PIN = {'bytes': 235867, 'sha256': '0a52ba9fa4aeaf1da2e832c36d5f689cb9fceac25bb390896748b1ae6b91b598'}
SCHEMA = "hepta.hia.behavior-current-service-custody.v1"
SCOPE = "CURRENT_502_CUSTODY_WITH_EXPLICIT_SERVICE_AND_COHORT_COMPARISONS"
SERVICE_SOURCE_BASE = "24f2097815d96d3a21aad0f6074505df7e1876e8"
SERVICE_SOURCE_TREE = "bf2e42a53fe2100c84f397f4d4a355e42f2cb183"
COHORT_HEAD = "0ab357a5a9583dbc03b00382a9e69576320e6549"
COHORT_TREE = "23a5d5849597eb3331cbb6a5fa75b5c07b92fdd9"
COHORT_COUNT = 125
SERVICE = typed.SERVICE
CURRENT = {"bytes": 394967,
           "sha256": "a7818d0ec03044156d3e5e8a9edb98ecfc276af4ad7bee8b71037e5a8eab3709",
           "git_blob": "ecc8f0873c7de70bea4687f1e20a91939c67ec0e"}
QUALIFIER = retained_gate.SELF
RUNNER = "tools/run_hia_unittest_gate.py"
CONTROL_MODULES = {
    "imports": ("tests.test_hia_behavior_import_gate",
                "tests.test_hia_behavior_integrated_service_successor"),
    "verification-source": ("tests.test_hia_behavior_verification_source_gate",),
}
CONTROL_FILES = tuple(sorted({name.replace(".", "/") + ".py"
                             for names in CONTROL_MODULES.values() for name in names}))
RETAINED_SUPPORT = (*integrated.EXTRA_SUPPORT, QUALIFIER, *CONTROL_FILES)
EXTRA_SUPPORT = (SELF, PROFILE, ARCHIVE, AUTHOR, TEST, *RETAINED_SUPPORT)
AUTHORITIES = (carrier.SELF, carrier.FIXTURE, carrier.BASE_READER,
               carrier.BEHAVIOR_READER, carrier.BEHAVIOR_FIXTURE, RUNNER)
QUALIFICATION = dict(typed.QUALIFICATION)
CURRENT_REVIEW_SUPPORT = (
    "examples/hia_bootstrap/worker_compiler_install_carrier_packer.hepta",
    "examples/hia_bootstrap/worker_compiler_install_config.hepta",
    "examples/hia_bootstrap/worker_install_selected_compiler.hiastd",
    "tests/test_hia_worker_compiler_install_carrier.py",
    "tests/test_hia_worker_compiler_install_config.py",
    "tools/generate_hia_worker_compiler_install_carrier.py",
    "tools/generate_hia_worker_compiler_install_config.py",
    "tools/generate_hia_worker_install_selected_compiler.py",
    "tests/test_hia_inspection_component_profiles.py", SELF, AUTHOR, TEST, PROFILE, ARCHIVE,
)
CURRENT_VALIDATION_OPEN = (
    "current nine native business methods with an admitted current image",
    "ordinary and journal callers from the same current cold compiler",
    "complete current cold, native delivery and installed distribution",
)
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
require, pin, identity, canonical = typed.require, typed.pin, typed.identity, typed.canonical


def _profile(support):
    raw = support.read(PROFILE)
    require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
            "current behavior relation fixture differs")
    selected = json.loads(raw, object_pairs_hook=typed._pairs)
    require(canonical(selected) == raw and set(selected) == {
        "schema", "scope", "service_source_base", "service_source_tree", "service",
        "current", "integrated_comparison", "service_relation", "authorities",
        "retained_support", "extra_support", "control_domains", "retained_stage_files",
        "retained_entries", "retained_physical_source_count", "qualification",
        "cohort_head", "cohort_tree", "cohort_sources", "cohort_unavailable_sources",
        "cohort_archive", "current_package_registration"}
        and selected["schema"] == SCHEMA and selected["scope"] == SCOPE
        and selected["service_source_base"] == SERVICE_SOURCE_BASE
        and selected["service_source_tree"] == SERVICE_SOURCE_TREE
        and selected["service"] == SERVICE and selected["current"] == CURRENT
        and selected["integrated_comparison"] == integrated.CURRENT
        and selected["extra_support"] == list(EXTRA_SUPPORT)
        and selected["retained_stage_files"] == 472 and selected["retained_entries"] == 12
        and selected["retained_physical_source_count"] == 502
        and selected["qualification"] == QUALIFICATION
        and selected["cohort_head"] == COHORT_HEAD and selected["cohort_tree"] == COHORT_TREE
        and type(selected["cohort_sources"]) is dict and len(selected["cohort_sources"]) == COHORT_COUNT
        and selected["current_package_registration"]["additions"] == list(CURRENT_REVIEW_SUPPORT),
        "current behavior relation changed its explicitly named historical domain")
    require(set(selected["authorities"]) == set(AUTHORITIES)
            and set(selected["retained_support"]) == set(RETAINED_SUPPORT)
            and set(selected["control_domains"]) == set(CONTROL_MODULES),
            "current behavior relation omitted an original authority or domain")
    for domain, modules in CONTROL_MODULES.items():
        row = selected["control_domains"][domain]
        require(set(row) == {"modules", "ids"} and row["modules"] == list(modules)
                and type(row["ids"]) is list and row["ids"]
                and len(row["ids"]) == len(set(row["ids"]))
                and all(type(name) is str for name in row["ids"]),
                "current behavior relation changed complete original control selectors")
    return selected


def _cohort_archive(support, selected):
    """Read bounded, canonical byte relations; never execute historical sources."""
    row = selected["cohort_archive"]
    require(set(row) == {"path", "bytes", "sha256", "decoded_bytes", "decoded_sha256"}
            and row["path"] == ARCHIVE and type(row["decoded_bytes"]) is int
            and 0 < row["decoded_bytes"] <= 16 * 1024 * 1024,
            "historical cohort archive extent or identity differs")
    raw = support.read(ARCHIVE)
    require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")},
            "complete historical cohort archive changed")
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    decoded = decoder.decompress(raw, row["decoded_bytes"] + 1)
    require(len(decoded) == row["decoded_bytes"] and decoder.eof
            and not decoder.unused_data and not decoder.unconsumed_tail
            and sha256(decoded).hexdigest() == row["decoded_sha256"],
            "historical cohort archive has another, partial or oversized payload")
    value = json.loads(decoded, object_pairs_hook=typed._pairs)
    require(canonical(value) == decoded and set(value) == {
        "schema", "cohort_head", "cohort_tree", "current_service_source_base", "relations"}
        and value["schema"] == "hepta.hia.behavior-current-cohort-byte-relations.v1"
        and value["cohort_head"] == COHORT_HEAD and value["cohort_tree"] == COHORT_TREE
        and value["current_service_source_base"] == SERVICE_SOURCE_BASE
        and set(value["relations"]) == set(selected["cohort_sources"]),
        "historical cohort archive changed its exact named source inventory")
    return value, decoded


def project_service(raw, selected):
    """Reconstruct and replay the entire named integrated source, as data only."""
    require(identity(raw) == CURRENT, "unknown current behavior service source")
    relation = selected["service_relation"]
    require(relation["path"] == SERVICE
            and relation["after"] == pin(raw)
            and relation["before"] == {key: integrated.CURRENT[key]
                                       for key in ("bytes", "sha256")},
            "current behavior selected a different complete service relation")
    comparison = engine.project(raw, relation, reverse=True)
    require(identity(comparison) == integrated.CURRENT
            and engine.project(comparison, relation, reverse=False) == raw,
            "current behavior whole-source inverse or forward replay differs")
    return comparison


def _inventory(root):
    files, directories = set(), set()
    for path in root.rglob("*"):
        info = path.lstat()
        name = path.relative_to(root).as_posix()
        require(not stat.S_ISLNK(info.st_mode), "private behavior view acquired a symlink")
        if stat.S_ISREG(info.st_mode):
            files.add(name)
        elif stat.S_ISDIR(info.st_mode):
            directories.add(name)
        else:
            raise ValueError("private behavior view acquired a special file")
    return files, directories


class Custody:
    """Own actual current inputs and a separate, explicitly projected view."""

    def __init__(self, root, *, take=Path.read_bytes, support_root=ROOT):
        self.root, self.take = Path(root).resolve(strict=True), take
        self.support = typed._SupportCapture(support_root)
        require(self.support.root / SELF == _EXECUTED_PATH
                and self.support.read(SELF) == _EXECUTED_SOURCE,
                "current behavior reader differs from its executing physical source")
        self.selected = _profile(self.support)
        for name in EXTRA_SUPPORT:
            self.support.read(name)
        for name in RETAINED_SUPPORT:
            require(pin(self.support.rows[name][0]) == self.selected["retained_support"][name],
                    "complete retained behavior support differs: " + name)
        for module, name, raw in (
                (integrated, integrated.SELF, integrated._EXECUTED_SOURCE),
                (typed, typed.SELF, typed._EXECUTED_SOURCE),
                (engine, typed.ENGINE, engine.EXECUTED_SOURCE),
                (retained_gate, QUALIFIER, retained_gate._EXECUTED_SOURCE)):
            require(Path(module.__file__).resolve() == self.support.root / name
                    and self.support.rows[name][0] == raw,
                    "current behavior loaded another retained implementation: " + name)
        self.physical = typed._SupportCapture(self.root)
        self._captures = {}
        for name in AUTHORITIES:
            self._capture(name)
            require(pin(self._captures[name][0]) == self.selected["authorities"][name],
                    "current behavior original authority differs: " + name)
        fixture = json.loads(self._captures[carrier.BEHAVIOR_FIXTURE][0],
                             object_pairs_hook=typed._pairs)
        require(len(fixture["stage_files"]) == len(set(fixture["stage_files"])) == 472
                and len(fixture["entries"]) == 12,
                "current behavior changed the original 472-file / 12-entry domain")
        names = set(fixture["stage_files"]) | set(carrier.RELATED_INPUTS) | set(AUTHORITIES)
        require(len(names) == 502 and not names.intersection(EXTRA_SUPPORT),
                "current and historical support inventories overlap or changed")
        for name in sorted(names):
            self._capture(name)
        require(Path(retained_runner.__file__).resolve() == self.support.root / RUNNER
                and Path(retained_runner.__file__).read_bytes() == self._captures[RUNNER][0],
                "current behavior loaded another original regression runner")
        require(self._captures[carrier.SELF][0] == carrier._EXECUTED_SOURCE
                and Path(carrier.__file__).resolve() == self.support.root / carrier.SELF,
                "current behavior did not capture the executing original carrier")
        self._initial = dict(self._captures)
        self.captures = MappingProxyType(self._captures)
        self.extra_sources = MappingProxyType(self.support.rows)
        self.actual = self._captures[SERVICE][0]
        self.comparison = project_service(self.actual, self.selected)
        cohort, self._cohort_canonical = _cohort_archive(self.support, self.selected)
        self._cohort = cohort
        require(not set(cohort["relations"]).intersection(set(fixture["entries"]) | set(AUTHORITIES))
                and set(cohort["relations"]) <= set(fixture["stage_files"]),
                "historical cohort may not alter an original entry, reader or source inventory")
        comparisons = {SERVICE: self.comparison}
        for name, relation in cohort["relations"].items():
            actual = self._captures[name][0]
            endpoints = self.selected["cohort_sources"][name]
            require(set(endpoints) == {"current", "cohort"}
                    and identity(actual) == endpoints["current"] and relation["path"] == name,
                    "current cohort source differs from its complete physical endpoint: " + name)
            prior = engine.project(actual, relation, reverse=True)
            require(identity(prior) == endpoints["cohort"]
                    and engine.project(prior, relation, reverse=False) == actual,
                    "complete historical cohort inverse or replay differs: " + name)
            comparisons[name] = prior
        registration = self.selected["current_package_registration"]
        require(set(registration) == {"path", "public_base", "physical_current", "additions"}
                and registration["path"] == "tools/hia_selfhost_contract.py"
                and pin(self._captures[registration["path"]][0]) == registration["physical_current"],
                "current package registration was confused with its historical comparison")
        self.comparisons = MappingProxyType(comparisons)
        self._comparisons = dict(comparisons)
        self._actual, self._comparison = self.actual, self.comparison
        self._selected = canonical(self.selected)
        self._physical_rows = self.physical.rows
        self._physical_identities = dict(self.physical.identities)
        self._support_rows = self.support.rows
        self._support_identities = dict(self.support.identities)
        self._root, self._take, self._support_root = self.root, self.take, self.support.root
        self.stage = self.inner = self._stage_capture = None
        self.closed = False
        self.report = {
            "schema": SCHEMA, "scope": SCOPE,
            "profile": {"path": PROFILE, **PROFILE_PIN},
            "service_source_base": SERVICE_SOURCE_BASE,
            "physical_current_service": CURRENT,
            "integrated_comparison_service": integrated.CURRENT,
            "physical_current_root": str(self.root),
            "current_physical_source_count": len(self._captures),
            "current_physical_sources": carrier._pins(self._captures),
            "extra_support_root": str(self.support.root),
            "extra_support_source_count": len(self.support.rows),
            "extra_support_sources": carrier._pins(self.support.rows),
            "retained_stage_files": 472, "retained_entries": 12,
            "retained_physical_source_count": 502,
            "total_current_observed_source_count": len(self._captures) + len(self.support.rows),
            "complete_inverse_verified": True, "complete_forward_replay_verified": True,
            "comparison_is_current_physical_source": False,
            "current_capture_rewritten": False, "original_assertions_rewritten": False,
            "historical_qualification_transferred": False,
            "qualification": dict(QUALIFICATION),
            "qualification_domain": "RETAINED_HISTORICAL_COMPARISON_ONLY",
            "current_behavior_source3_qualified": False,
            "current_native_validation_open": list(CURRENT_VALIDATION_OPEN),
            "historical_cohort": {"head": COHORT_HEAD, "tree": COHORT_TREE,
                "changed_nonentry_sources": COHORT_COUNT,
                "source_endpoints": self.selected["cohort_sources"],
                "unavailable_sources_retained_as_current_inputs": self.selected["cohort_unavailable_sources"],
                "fixed_original_entries_reprojected": False},
        }
        self._report = canonical(self.report)
        self.verify()

    def _capture(self, name):
        physical = self.physical.read(name)
        actual = carrier._read(self.root, name, self.take, self._captures)
        require(actual == physical and self._captures[name] == self.physical.rows[name],
                "current behavior logical read differs from actual descriptor custody")

    def attach(self, stage):
        require(self.stage is None and not self.closed, "behavior custody is already materialized")
        self.stage = Path(stage).resolve(strict=True)
        expected = dict(self._captures)
        for name, raw in self.comparisons.items():
            expected[name] = (raw, expected[name][1])
        expected.update({name: self.support.rows[name] for name in RETAINED_SUPPORT})
        for name, (raw, mode) in expected.items():
            path = self.stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
            path.chmod(mode)
        self._stage_expected = expected
        self._stage_inventory = _inventory(self.stage)
        require(self._stage_inventory[0] == set(expected), "private comparison inventory differs")
        self._stage_capture = typed._SupportCapture(self.stage)
        for name, row in expected.items():
            self._stage_capture.read(name)
            require(self._stage_capture.rows[name] == row, "private comparison materialization differs")
        self.view, self.inner = carrier.prepare(self.stage)
        self._view = dict(self.view)
        require(len(self.inner["captures"]) == 502 and len(self.inner["entries"]) == 12
                and self.inner["captures"][SERVICE][0] == self.comparison
                and set(self.inner["captures"]) == set(self._captures)
                and all(self.inner["captures"][name] == expected[name] for name in self._captures)
                and self.inner["preparation"][integrated.REPORT_KEY]["qualification"]
                    == QUALIFICATION,
                "original carrier changed its complete explicit historical admission")
        self.verify()

    def verify(self):
        require(not self.closed and self.actual == self._actual and self.comparison == self._comparison
                and self.root == self._root and self.take is self._take
                and self.physical.root == self._root and self.support.root == self._support_root
                and self._captures == self._initial and dict(self.captures) == self._initial
                and canonical(self.selected) == self._selected
                and canonical(self._cohort) == self._cohort_canonical
                and dict(self.comparisons) == self._comparisons
                and canonical(self.report) == self._report
                and self.physical.rows is self._physical_rows
                and self.physical.rows == self._initial
                and self.physical.identities == self._physical_identities
                and self.support.rows is self._support_rows
                and set(self.support.rows) == set(EXTRA_SUPPORT)
                and dict(self.extra_sources) == self.support.rows
                and self.support.identities == self._support_identities,
                "current behavior custody or its historical claim changed")
        self.physical.verify()
        self.support.verify()
        carrier._verify_current(self.root, self.take, self._captures, self._initial)
        if self._stage_capture is not None:
            require(_inventory(self.stage) == self._stage_inventory
                    and self._stage_capture.rows == self._stage_expected,
                    "private comparison acquired another file, directory, mode or source")
            self._stage_capture.verify()
        if self.inner is not None:
            require(self.view == self._view, "private original view changed")
            carrier.verify_unchanged(self.inner)


@contextmanager
def prepared(root, *, take=Path.read_bytes, temporary_directory=None):
    custody = Custody(root, take=take)
    with TemporaryDirectory(prefix="hia-current-behavior-", dir=temporary_directory) as value:
        try:
            custody.attach(Path(value))
            yield custody
        finally:
            try:
                custody.verify()
            finally:
                custody.closed = True


def _complete_controls(record, expected):
    return (type(record) is dict and type(record.get("tests_run")) is int
            and record["tests_run"] == len(expected) and bool(expected)
            and all(record.get(key) == expected for key in
                    ("planned", "started", "finished", "successes"))
            and all(record.get(key) == [] for key in
                    ("errors", "failures", "skipped", "expected_failures", "unexpected_successes"))
            and type(record.get("subtests")) is list
            and all(type(row) is dict and row.get("status") == "success" and row.get("test_id") in expected
                    for row in record["subtests"]))


# Only the test supervisor records consumption. All complete test files are
# staged unchanged and imported from that private source root by the child.
_CONTROL_CHILD = '''import json,pathlib,sys,unittest
source=pathlib.Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(source))
from tools import run_hia_unittest_gate as runner
from tools import qualify_hia_behavior_imports as gate
modules=json.loads(sys.argv[2]); expected=json.loads(sys.argv[3])
suite,planned=runner.load_declared_suite(modules)
if list(planned)!=expected: raise ValueError("complete original control inventory differs")
result=unittest.TextTestRunner(verbosity=2,resultclass=gate._Events).run(suite)
record={"planned":list(planned),"started":result.started,"finished":result.finished,
"successes":result.successes,"tests_run":result.testsRun,"subtests":result.subtests,
"errors":[(t.id(),v) for t,v in result.errors],"failures":[(t.id(),v) for t,v in result.failures],
"skipped":[(t.id(),v) for t,v in result.skipped],
"expected_failures":[(t.id(),v) for t,v in result.expectedFailures],
"unexpected_successes":[t.id() for t in result.unexpectedSuccesses]}
with pathlib.Path(sys.argv[4]).open("x") as stream: json.dump(record,stream,sort_keys=True,indent=2)
clean=(result.testsRun==len(expected) and result.started==expected and result.finished==expected
and result.successes==expected and not(result.errors or result.failures or result.skipped
or result.expectedFailures or result.unexpectedSuccesses) and result.wasSuccessful())
raise SystemExit(0 if clean else 1)
'''


def run(root, output, *, domain="imports", controls=False, temporary_directory=None):
    require(domain in CONTROL_MODULES, "unlisted original behavior domain")
    root, output = Path(root).resolve(strict=True), Path(output).resolve()
    require(not output.exists() and not output.is_relative_to(root),
            "behavior evidence requires a new directory outside the actual source")
    with prepared(root, temporary_directory=temporary_directory) as custody:
        output.mkdir(mode=0o700)
        report = {"schema": "hepta.hia.current-custody-original-behavior-gate.v1",
                  "domain": domain, "controls": bool(controls), "status": "FAIL",
                  "current_custody": custody.report, "qualification": dict(QUALIFICATION),
                  "qualification_domain": "RETAINED_HISTORICAL_COMPARISON_ONLY",
                  "current_behavior_source3_qualified": False,
                  "current_native_validation_open": list(CURRENT_VALIDATION_OPEN)}
        try:
            if controls:
                spec = custody.selected["control_domains"][domain]
                command = [sys.executable, "-I", "-B", "-c", _CONTROL_CHILD,
                           str(custody.stage), json.dumps(spec["modules"]), json.dumps(spec["ids"]),
                           str(output / "consumption.json")]
                env = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_HIA_")}
                env["PYTHONDONTWRITEBYTECODE"] = "1"
                report["argv"] = command
                with (output / "stdout").open("xb") as stdout, (output / "stderr").open("xb") as stderr:
                    process = subprocess.run(command, cwd=custody.stage, env=env,
                                             stdout=stdout, stderr=stderr, timeout=None)
                consumption = json.loads((output / "consumption.json").read_bytes(),
                                         object_pairs_hook=typed._pairs)
                report["returncode"], report["consumption"] = process.returncode, consumption
                passed = process.returncode == 0 and _complete_controls(consumption, spec["ids"])
            else:
                original = retained_gate.qualify(custody.stage, output / "original", domain=domain)
                report["retained_gate"] = original
                report["retained_gate_physical_root_is_comparison"] = True
                report["original_result"] = pin((output / "original/result.json").read_bytes())
                require(original["physical_before"] == carrier._pins(custody.inner["captures"])
                        and original.get("physical_after") == original["physical_before"]
                        and original["current_graph_qualified"] is False
                        and original["whole_native_stack_qualified"] is False,
                        "original gate no longer describes its complete separate comparison inputs")
                passed = original["status"] == "PASS"
            report["status"] = "PASS" if passed else "FAIL"
        except BaseException as error:
            report["status"], report["error"] = "FAIL", repr(error)
            raise
        finally:
            try:
                custody.verify()
                report["current_physical_after"] = carrier._pins(custody.captures)
                report["physical_and_comparison_unchanged"] = True
            except BaseException as error:
                report["status"], report["terminal_error"] = "FAIL", repr(error)
                raise
            finally:
                report["raw_results"] = {name: pin((output / name).read_bytes())
                    for name in ("stdout", "stderr", "consumption.json") if (output / name).is_file()}
                with (output / "result.json").open("xb") as stream:
                    stream.write(canonical(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--domain", choices=tuple(CONTROL_MODULES), default="imports")
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--temporary-directory", type=Path)
    args = parser.parse_args()
    report = run(args.source, args.output, domain=args.domain, controls=args.controls,
                 temporary_directory=args.temporary_directory)
    directory = args.output if args.controls else args.output / "original"
    for name, stream in (("stdout", sys.stdout), ("stderr", sys.stderr)):
        stream.write((directory / name).read_text(errors="replace"))
    print(json.dumps({"status": report["status"], "domain": args.domain,
                      "result": str(args.output / "result.json"),
                      "qualification_domain": "RETAINED_HISTORICAL_COMPARISON_ONLY",
                      "current_qualification_granted": False}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
