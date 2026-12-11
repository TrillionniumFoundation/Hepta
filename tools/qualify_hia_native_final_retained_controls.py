"""Run unchanged old controls in independently captured historical fixtures.

Current native descriptor rows remain separate. Complete existing relations
supply historical data; original source pins and inner deadlines are retained.
These historical observations grant no current native or cold qualification.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha1
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import qualify_hia_current_source_derivation as original
from tools import hia_native_integrated_workflow_selection as workflows
from tools import hia_native_final_source_derivation as current
from tools import hia_native_retired_fixture_sources as retired
from tests import hia_native_final_current_profile_fixture as profile_fixture

SELF = "tools/qualify_hia_native_final_retained_controls.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin = original.require, original.pin
CONTROL_ROWS = {
    "workflow": (
        ("tests.test_hia_native_final_workflow_selection", "NativeFinalWorkflowSelectionTests", 5,
         11515, "59d4a871cf19985919786f72f396173f6bc05da05d7c14f88702504254de71e5"),
    ),
    "bridge-source": (
        ("tests.test_hia_background_bridge_generation_derivation", "BackgroundBridgeGenerationDerivationTests", 8,
         8288, "2158fd4d14ad7596eb943f0607343c8b9dc038fd63aa54a92b6eded4991724eb"),
        ("tests.test_hia_background_bridge_generation_controls", "BackgroundBridgeGenerationControlsTests", 5,
         6147, "c3df08efdcddcc16c622fc81c3e010093c7d4ad2827a1a0a1ae3ed13c29182bf"),
        ("tests.test_hia_background_bridge_successor", "BackgroundBridgeSuccessorTests", 12,
         6628, "08aafb83975c776bbf4388d597bcc60ccd90773c8295b257a1d04f723d4ce7e2"),
    ),
}
COMMANDS = {
    "bridge-generation": ("tools/qualify_hia_background_bridge_generation_controls.py",),
    "generation-predecessor": ("tools/hia_generation_source_derivation.py", "retained-controls"),
    "source-predecessor": ("tools/qualify_hia_generation_source_derivation.py",),
}
EXPECTED_COUNTS = {"workflow": 5, "bridge-source": 25, "bridge-generation": 39,
                   "generation-predecessor": 29, "source-predecessor": 162}
EXPORTER = "tools/export_hia_borrowed_u64_bootstrap.py"
EXPORTER_CURRENT = {"bytes": 6507,
                    "sha256": "6060729e58aebe82272be44554fb1d2dccc14d89f1dbfb743afa8c08635b3f77"}
EXPORTER_HISTORY = {
    "source_commit": "d80a189bfe1668fe7225ce655f0582de5993d2d0",
    "source_tree": "a1669cf591a506b1a15a439e3162c36f1b916a2d",
    "git_blob": "102eb293ea8a11ebd1f202f1b5333a1b13c4cd59",
    "bytes": 6351,
    "sha256": "94107c5b2bbfd0e2057cbc047b7e2159541d5139ed0040eedca16f07616b0c0d",
}


def exporter_predecessor(raw):
    """Pair the old YAML and metadata with their complete public export reader.

    The later operator reader added one dependency and changed one metadata
    selection. Recover every byte of the original d80a189 reader; do not edit
    its original tests, their dependency loop, or the current physical reader.
    """
    require(type(raw) is bytes and pin(raw) == EXPORTER_CURRENT,
            "complete current borrowed export reader differs")
    imports = b"from tools import hia_borrowed_u64_cold_profile as cold\n"
    sources = b'    "tools/hia_borrowed_u64_cold_profile.py": Path(cold.__file__).read_bytes(),\n'
    edits = (
        (imports, imports + b"from tools import hia_borrowed_u64_operator_profile as operator\n"),
        (sources, sources + b'    "tools/hia_borrowed_u64_operator_profile.py": Path(operator.__file__).read_bytes(),\n'),
        (b"    previous = cold.metadata_predecessor(raw)\n",
         b"    previous = operator.metadata_predecessor(raw)\n"),
    )
    previous = raw
    for before, after in reversed(edits):
        require(previous.count(after) == 1, "complete historical exporter inverse anchor differs")
        previous = previous.replace(after, before)
    require(pin(previous) == {key: EXPORTER_HISTORY[key] for key in ("bytes", "sha256")}
            and sha1(b"blob " + str(len(previous)).encode() + b"\0" + previous).hexdigest()
            == EXPORTER_HISTORY["git_blob"], "complete public historical export reader differs")
    restored = previous
    for before, after in edits:
        require(restored.count(before) == 1, "complete historical exporter forward anchor differs")
        restored = restored.replace(before, after)
    require(restored == raw, "whole historical exporter forward replay differs")
    return previous


def original_ids(kind, read):
    require(kind in CONTROL_ROWS, "registered complete ordinary control group required")
    identities = []
    for module, class_name, count, size, digest in CONTROL_ROWS[kind]:
        name = module.replace(".", "/") + ".py"
        raw = read(name)
        require(pin(raw) == {"bytes": size, "sha256": digest},
                "complete original control source differs: " + name)
        classes = [node for node in ast.parse(raw).body
                   if isinstance(node, ast.ClassDef) and node.name == class_name]
        require(len(classes) == 1, "complete original control class differs")
        methods = sorted(node.name for node in classes[0].body
                         if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
        require(len(methods) == len(set(methods)) == count,
                "complete original control method inventory differs")
        identities.extend(module + "." + class_name + "." + method for method in methods)
    require(len(identities) == len(set(identities)) == EXPECTED_COUNTS[kind],
            "complete original control identity domain differs")
    return identities


def support_names(root):
    names = set(profile_fixture.support_names(root))
    names.update(path.relative_to(root).as_posix() for path in (root / "tests/fixtures").rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts)
    return tuple(sorted(names))


def ndu_historical_inputs(capture):
    """Keep all seven constructor predecessors in an explicit data reader."""
    from tools import hia_ndu_constructor_successor as constructor
    previous, profile = constructor.predecessors(capture.read)
    require(len(previous) == 7 and set(previous) == set(profile["source_relations"]),
            "complete constructor history domain differs")
    current_bytes = {name: capture.read(name) for name in previous}
    previous_bytes = dict(previous)

    def read(name):
        actual = capture.read(name)
        if name in previous:
            require(actual == current_bytes[name], "current constructor source changed: " + name)
            return previous[name]
        return actual

    def verify():
        require(previous == previous_bytes, "constructor historical input map changed")
        for name, raw in current_bytes.items():
            require(capture.read(name) == raw,
                    "terminal current constructor source differs: " + name)
            require(constructor.predecessor(raw, profile["source_relations"][name]) == previous[name],
                    "complete constructor source inverse differs: " + name)
        capture.verify()

    verify()
    return previous, SimpleNamespace(root=capture.root, read=read, verify=verify), verify


def historical_buffers(kind, capture):
    """Derive named data after actual reads; never replace capture.read/rows."""
    require(kind in EXPECTED_COUNTS, "registered complete retained-control selection required")
    require(capture.read(SELF) == EXECUTED_SOURCE, "executing retained-control source differs")
    workflows.observation(capture.read)
    buffers = {name: workflows.predecessor(name, capture.read(name))
               for name in workflows.previous.CURRENT}
    archive = {}
    verifier = lambda: None
    if kind != "workflow":
        from tools import hia_native_final_proof_consumer_prepare as policy
        from tools import hia_public_typed_source_history as worker
        from tools import hia_current_native_source_profile as old_profile
        from tools import hia_common_operator_successor as metadata
        from tests import hia_native_final_service_capture_scope as authority_history
        selected, consumer_buffers = policy.historical_buffers(capture)
        depot_selected, depot_buffers = policy.depot_historical_buffers(capture)
        ndu_buffers, ndu_data, ndu_verify = ndu_historical_inputs(capture)
        require(set(depot_buffers) == set(policy.DEPOT_PATHS),
                "complete depot data-preimage inventory differs")
        def verifier():
            selected.verify()
            depot_selected.verify()
            ndu_verify()
            capture.verify()
        # Preserve the original eighteen-row historical domain independently.
        buffers.update({name: selected.previous_files[name]
                        for name in policy.previous.CURRENT_PATHS})
        archive = retired.load(capture.read)
        for name in tuple(workflows.previous.CURRENT):
            buffers[name] = workflows.previous.workflow_predecessor(name, buffers[name])
        authority = capture.read(old_profile.AUTHORITY)
        buffers[old_profile.AUTHORITY] = next(raw for profile, raw in
            authority_history.authority_versions(authority) if profile == old_profile.PROFILE)
        require(old_profile.pin(buffers[old_profile.AUTHORITY]) == old_profile.AUTHORITY_PIN,
                "complete historical 1912 authority differs")
        buffers[metadata.METADATA] = profile_fixture.metadata_predecessor(capture.read(metadata.METADATA))
        for role, name in original.WORKER_PATHS.items():
            raw = archive[name] if name in archive else capture.read(name)
            typed = worker.worker_predecessor(role, raw)
            buffers[name] = worker.previous.worker_predecessor(role, typed)
        require(len(buffers) == 18, "complete historical policy/data boundary differs")
        from tools import hia_background_bridge_generation_derivation as bridge
        def historical_data(name):
            physical_or_archive = archive[name] if name in archive else capture.read(name)
            return ndu_buffers.get(name, depot_buffers.get(name, consumer_buffers.get(name, buffers.get(name, physical_or_archive))))
        # Enumerate and bind the unchanged bridge reader's complete dependencies,
        # including its source-only assembly author and evidence files. This is
        # a named data read, not the current physical capture callback or rows.
        bridge.load_profile(capture.root, read=historical_data)
        # The unchanged original qualifier declares fourteen strict-NDU fixture
        # dependencies beyond its base inventory; retain that complete domain.
        bridge.generation.retained_fixture_inputs(ndu_data)
        if kind == "generation-predecessor":
            require(EXPORTER not in buffers, "historical export reader was already selected")
            buffers[EXPORTER] = exporter_predecessor(capture.read(EXPORTER))
    capture.verify()
    verifier()
    return buffers, archive, verifier



def current_historical_buffers(kind, capture):
    """Add the three complete consumer preimages to the original named domain."""
    buffers, archive, original_verify = historical_buffers(kind, capture)
    if kind == "workflow":
        return buffers, archive, original_verify
    from tools import hia_native_final_proof_consumer_prepare as consumer
    selected, additional = consumer.historical_buffers(capture)
    require(set(additional) == set(consumer.ADDITIONAL_PATHS)
            and not set(additional).intersection(buffers),
            "complete consumer historical domain overlaps original policy rows")
    expected = 19 if kind == "generation-predecessor" else 18
    require(len(buffers) == expected and len(additional) == 3,
            "complete original and current consumer fixture domains differ")
    result = dict(buffers, **additional)
    require(len(result) == expected + 3,
            "complete current consumer fixture omitted a whole preimage")
    def verify():
        original_verify()
        selected.verify()
        capture.verify()
    verify()
    return result, archive, verify



def depot_historical_buffers(kind, capture):
    """Compose five complete depot preimages outside the old 21/22 domain."""
    buffers, archive, original_verify = current_historical_buffers(kind, capture)
    if kind == "workflow":
        return buffers, archive, original_verify
    from tools import hia_native_final_proof_consumer_prepare as consumer
    selected, additional = consumer.depot_historical_buffers(capture)
    expected = 22 if kind == "generation-predecessor" else 21
    require(len(buffers) == expected and len(additional) == 5
            and set(additional) == set(consumer.DEPOT_PATHS)
            and set(additional).isdisjoint(buffers),
            "explicit original and depot historical domains differ")
    result = dict(buffers, **additional)
    require(len(result) == expected + 5,
            "complete current depot fixture omitted a whole preimage")
    def verify():
        original_verify()
        selected.verify()
        capture.verify()
    verify()
    return result, archive, verify


def integrated_historical_buffers(kind, capture):
    """Compose independent depot, mainline and constructor source histories."""
    buffers, archive, original_verify = current_historical_buffers(kind, capture)
    if kind == "workflow":
        return buffers, archive, original_verify
    from tools import hia_native_mainline_audit_source_history as mainline
    from tools import hia_native_final_proof_consumer_prepare as consumer
    # The mainline API retains its exact preceding 21/22-row domain. Do not
    # feed it the separately retained 26/27-row depot selection.
    mainline_buffers, mainline_archive, mainline_verify = mainline.compose_fixture_buffers(
        kind, capture, buffers, archive, original_verify)
    selected, additional = consumer.depot_historical_buffers(capture)
    ndu_buffers, _, ndu_verify = ndu_historical_inputs(capture)
    expected = 22 if kind == "generation-predecessor" else 21
    require(mainline_archive is archive and len(mainline_buffers) == expected + 3
            and len(additional) == 5 and set(additional) == set(consumer.DEPOT_PATHS)
            and set(additional).isdisjoint(mainline_buffers)
            and set(additional).isdisjoint(archive),
            "independent complete source histories overlap or omit an input")
    result = dict(mainline_buffers, **additional)
    require(len(ndu_buffers) == 7 and set(ndu_buffers).isdisjoint(result)
            and set(ndu_buffers).isdisjoint(archive),
            "complete constructor inputs overlap an independent history")
    result.update(ndu_buffers)
    original_buffers, final_buffers = dict(buffers), dict(result)
    require(len(result) == expected + 15
            and {name: result[name] for name in buffers} == buffers,
            "integrated fixture changed the original historical domain")

    def verify():
        mainline_verify()
        selected.verify()
        ndu_verify()
        capture.verify()
        require(buffers == original_buffers and result == final_buffers,
                "integrated complete source histories changed")

    verify()
    return result, archive, verify


class Fixture:
    """Keep current descriptor rows, archive data and fixture rows distinct."""
    def __init__(self, kind, source, destination):
        self.kind, self.source = kind, Path(source).resolve(strict=True)
        require(self.source == ROOT, "retained controls require their actual executing source")
        self.destination = Path(destination).absolute()
        require(not self.destination.exists() and not self.destination.is_relative_to(self.source),
                "historical fixture requires a new external destination")
        self.physical = original.PhysicalInputs(self.source)
        for name in current.current.SOURCES:
            self.physical.read(name)
        authority = self.physical.read(current.current.AUTHORITY)
        self.native_paths = tuple(current.selected_authority_paths(authority, current.PROFILE))
        require(len(self.native_paths) == 1878, "complete actual native source domain differs")
        self.buffers, self.archive, self.verify_relations = integrated_historical_buffers(kind, self.physical)
        self.support = support_names(self.source)
        names = set(original.fixture_names(self.physical)) | set(self.native_paths) | set(self.support)
        if kind != "workflow":
            names.update(json.loads(self.buffers[current.current.AUTHORITY])["paths"])
            names.update(self.archive)
        names.update(self.physical.rows)
        names.update(self.buffers)
        self.names = tuple(sorted(names))
        self.destination.mkdir(mode=0o700, parents=True)
        self.fixture = original.PhysicalInputs(self.destination)
        self.expected = {}
        for name in self.names:
            path = self.source / name
            if name in self.archive:
                require(not path.exists(), "retired historical input unexpectedly became physical: " + name)
                raw, mode = self.archive[name], 0o644
            else:
                raw = self.physical.read(name)
                mode = stat.S_IMODE(self.physical.rows[name][2][2])
            raw = self.buffers.get(name, raw)
            target = self.destination / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
            target.chmod(mode)
            self.expected[name] = (pin(raw), mode)
            require(self.fixture.read(name) == raw, "complete historical fixture publication differs")
        self.verify()

    def verify(self):
        require(support_names(self.source) == self.support, "complete current fixture-support inventory changed")
        self.verify_relations()
        self.physical.verify()
        self.fixture.verify()
        actual_names = tuple(sorted(path.relative_to(self.destination).as_posix()
                                    for path in self.destination.rglob("*") if path.is_file()))
        require(actual_names == self.names, "historical fixture member inventory changed")
        require(not set(self.archive).intersection(self.physical.rows),
                "retired data was recorded as current physical source")
        for name, (expected, mode) in self.expected.items():
            row = self.fixture.rows[name]
            require(dict(zip(("bytes", "sha256"), row[:2])) == expected
                    and stat.S_IMODE(row[2][2]) == mode, "complete historical fixture changed: " + name)
            if name in self.physical.rows:
                before = self.physical.rows[name][2]
                require(row[2][:2] != before[:2] and row[2][2:5] == before[2:5],
                        "fixture must retain mode/owner/link count on an independent inode")

    def observation(self):
        self.verify()
        return {
            "schema": "hepta.hia.native-final-retained-fixture.v1", "selection": self.kind,
            "current_authority_profile": current.PROFILE,
            "current_native_source_count": len(self.native_paths),
            "current_native_sources": {name: dict(zip(("bytes", "sha256"), self.physical.rows[name][:2]))
                                       for name in self.native_paths},
            "physical_capture": self.physical.rows, "fixture_files": len(self.names),
            "historical_data": {name: {"physical_current": (
                dict(zip(("bytes", "sha256"), self.physical.rows[name][:2]))
                if name in self.physical.rows else None), "historical": pin(raw)}
                for name, raw in self.buffers.items()},
            "retired_archive_files": {name: pin(raw) for name, raw in self.archive.items()},
            "historical_reader_sources": ({EXPORTER: dict(EXPORTER_HISTORY)}
                                           if self.kind == "generation-predecessor" else {}),
            "current_physical_capture_rewritten": False, "retired_sources_claimed_physical": False,
            "historical_qualification_transferred": False, "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        }


CHILD = r'''
from hashlib import sha256
from pathlib import Path
import json,sys,unittest
root,output,rows,expected=Path(sys.argv[1]),Path(sys.argv[2]),json.loads(sys.argv[3]),json.loads(sys.argv[4])
sys.path.insert(0,str(root))
for module,_,_,size,digest in rows:
    raw=(root/(module.replace('.','/')+'.py')).read_bytes()
    if (len(raw),sha256(raw).hexdigest())!=(size,digest):
        raise ValueError('complete original retained control source differs: '+module)
from tools.run_hia_unittest_gate import load_declared_suite
suite,ids=load_declared_suite([row[0] for row in rows])
if list(ids)!=expected or suite.countTestCases()!=len(expected):
    raise ValueError('complete original retained control identity domain differs')
for module,*_ in rows:
    if Path(sys.modules[module].__file__).resolve()!=root/(module.replace('.','/')+'.py'):
        raise ValueError('original control imported another physical source')
class Observed(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.started=[];self.ended=[]
    def startTest(self,test):
        self.started.append(test.id());super().startTest(test)
    def stopTest(self,test):
        self.ended.append(test.id());super().stopTest(test)
result=unittest.TextTestRunner(verbosity=2,resultclass=Observed).run(suite)
clean=all(not getattr(result,k) for k in ('failures','errors','skipped','expectedFailures','unexpectedSuccesses'))
record={'expected_ids':expected,'started':result.started,'ended':result.ended,'tests_run':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),
        'expected_failures':len(result.expectedFailures),'unexpected_successes':len(result.unexpectedSuccesses)}
record['passed']=result.wasSuccessful() and clean and result.testsRun==len(expected) and result.started==expected==result.ended
output.write_text(json.dumps(record,indent=2)+'\n')
raise SystemExit(0 if record['passed'] else 1)
'''


def run(kind, source, output):
    require(kind in EXPECTED_COUNTS, "registered complete retained-control group required")
    source, output = Path(source).resolve(strict=True), Path(output).absolute()
    require(source == ROOT and not output.exists() and not output.is_relative_to(source),
            "retained controls require their source and a new external output")
    output.mkdir(mode=0o700, parents=True)
    with tempfile.TemporaryDirectory(prefix="hia-final-retained-", dir=output) as temporary:
        directory = Path(temporary)
        fixture = Fixture(kind, source, directory / "historical-source")
        (output / "inputs.json").write_bytes(original.canonical(fixture.observation()))
        scratch = directory / "temporary"
        scratch.mkdir(mode=0o700)
        expected = EXPECTED_COUNTS[kind]
        if kind in CONTROL_ROWS:
            ids = original_ids(kind, fixture.fixture.read)
            command = [sys.executable, "-I", "-B", "-c", CHILD, str(fixture.destination),
                       str(output / "original-results.json"), json.dumps(CONTROL_ROWS[kind]), json.dumps(ids)]
        else:
            command = [sys.executable, "-I", "-B", str(fixture.destination / COMMANDS[kind][0]),
                       *COMMANDS[kind][1:], "--source", str(fixture.destination),
                       "--output", str(output / "original")]
        started = time.monotonic_ns()
        stdout, stderr, returncode = b"", b"", None
        try:
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    timeout=240 if kind in CONTROL_ROWS else 900,
                                    env={**os.environ, "TMPDIR": str(scratch), "PYTHONDONTWRITEBYTECODE": "1"})
            stdout, stderr, returncode = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired as error:
            stdout, stderr = error.stdout or b"", error.stderr or b""
            raise
        finally:
            (output / "original.stdout").write_bytes(stdout)
            (output / "original.stderr").write_bytes(stderr)
            (output / "process.json").write_bytes(original.canonical({
                "returncode": returncode, "elapsed_ns": time.monotonic_ns() - started,
                "inner_original_timeout_seconds": 240,
                "outer_timeout_seconds": 240 if kind in CONTROL_ROWS else 900,
                "stdout": pin(stdout), "stderr": pin(stderr)}))
            fixture.verify()
        require(returncode == 0, "complete original controls failed; see original.stderr")
        if kind in CONTROL_ROWS:
            observed = json.loads((output / "original-results.json").read_bytes())
        else:
            report = json.loads((output / "original/report.json").read_bytes())
            require(report["passed"] is True and report["native_execution_claimed"] is False,
                    "original historical observer did not retain its source-only scope")
            observed = report["historical"]
        require(observed["passed"] is True and observed["tests_run"] == expected,
                "complete original control result domain differs")
        record = fixture.observation()
        record.update(passed=True, expected_original_controls=expected, original=observed,
                      original_nested_deadline_seconds=240, original_control_bodies_changed=False)
        (output / "report.json").write_bytes(original.canonical(record))
    print(json.dumps({"passed": True, "selection": kind, "original_tests": expected,
                      "historical_qualification_transferred": False}))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=tuple(EXPECTED_COUNTS))
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.kind, args.source, args.output)


if __name__ == "__main__":
    main()
