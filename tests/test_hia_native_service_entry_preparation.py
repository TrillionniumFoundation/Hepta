"""Current entry preparation and every original service-workflow control."""
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_native_service_entry_prepare as current

ROOT = Path(__file__).resolve().parents[1]


def selected_nodes():
    seen = []
    original = current.source_builder_preparation

    def observe(node):
        result = original(node)
        seen.append((copy.deepcopy(node), copy.deepcopy(result)))
        return result

    with patch.object(current, "source_builder_preparation", observe):
        function = current.preparation_function()
    current.require(len(seen) == 1, "one complete selected preparation main required")
    return function, *seen[0]


class EntryPreparationTests(unittest.TestCase):
    def test_complete_main_changes_only_three_module_constants(self):
        function, original, selected = selected_nodes()
        previous = current.retained.source_builder_preparation(original)
        restored = current.retained.current.replace_constants(selected, tuple(
            (after, before, count) for before, after, count in reversed(current.CONSTANTS)))
        self.assertEqual(current._ast_bytes(restored), current._ast_bytes(previous))
        profile = current.load_profile(ROOT)
        self.assertEqual(current.pin(current._ast_bytes(original)), profile["selected_input_ast"])
        self.assertEqual(current.pin(current._ast_bytes(selected)), profile["current_selected_ast"])
        for before, after, count in current.CONSTANTS:
            self.assertEqual(sum(isinstance(node, ast.Constant) and node.value == after
                                 for node in ast.walk(selected)), count)
            self.assertFalse(any(isinstance(node, ast.Constant) and node.value == before
                                 for node in ast.walk(selected)))
        self.assertEqual(function.__name__, "main")
        calls = [node for node in ast.walk(selected) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "module"]
        names = {node.args[0].value: node for node in calls if node.args and isinstance(node.args[0], ast.Constant)}
        self.assertEqual(names["source-builder-bindings"].args[1].value,
                         "tools.hia_native_service_entry_binding")
        self.assertEqual(names["source-builder-bindings-check"].args[1].value,
                         "tools.hia_native_service_entry_binding")
        args = ast.literal_eval(names["source-builder-binding-controls"].args[2])
        self.assertEqual(args, ["-v", "tests.test_hia_native_service_entry_binding",
                               "tests.test_hia_generation_identity_catalog_author",
                               "tests.test_hia_scalar_reference_sealing"])

    def test_unknown_preparation_statement_and_changed_original_budget_are_rejected(self):
        _, original, _ = selected_nodes()
        for altered in (ast.Module(body=[], type_ignores=[]), copy.deepcopy(original)):
            if isinstance(altered, ast.FunctionDef):
                altered.body.append(ast.Pass())
            with self.assertRaises(ValueError):
                current.select_main(altered)
        changed = copy.deepcopy(original)
        node = next(node for node in ast.walk(changed)
                    if isinstance(node, ast.Constant) and type(node.value) is int and node.value == 180)
        node.value = 181
        with self.assertRaises(ValueError):
            current.select_main(changed)

    def test_complete_workflow_inverse_preserves_original_steps_and_budgets(self):
        raw = (ROOT/current.WORKFLOW).read_bytes()
        before = current.workflow_predecessor(raw)
        profile = current.load_profile(ROOT)
        self.assertEqual(current.pin(before), profile["workflows"][current.WORKFLOW]["previous"])
        self.assertEqual(current.pin(raw), profile["workflows"][current.WORKFLOW]["current"])
        self.assertEqual(re.findall(rb"timeout-minutes: [0-9]+", raw),
                         re.findall(rb"timeout-minutes: [0-9]+", before))
        names = lambda value: [line for line in value.splitlines() if line.startswith(b"      - name:")]
        self.assertEqual(names(raw), names(before))
        for marker in (b"--kill-after=3s", b"--qualification-seconds 180",
                       b"trace=execve,execveat", b"timeout --signal=TERM"):
            self.assertEqual(raw.count(marker), before.count(marker))
        for name, row in profile["workflows"].items():
            actual = (ROOT/name).read_bytes()
            previous = current.workflow_predecessor(actual, name=name)
            self.assertEqual(current.pin(previous), row["previous"])
            self.assertEqual(names(actual), names(previous))
        self.assertEqual(len(profile["original_control_ids"]), 87)
        self.assertIs(profile["qualification_granted"], False)
        self.assertIs(profile["native_authority_expanded"], False)
        self.assertIs(profile["whole_release_qualified"], False)

    def test_changed_missing_or_old_workflow_domains_remain_rejected(self):
        raw = (ROOT/current.WORKFLOW).read_bytes()
        before = current.workflow_predecessor(raw)
        for changed in (raw+b"\n", raw[:-1], before,
                        raw.replace(b"timeout-minutes: 20", b"timeout-minutes: 21", 1),
                        raw.replace(b"tests.test_hia_native_service_entry_binding", b"", 1),
                        raw.replace(b"tools/hia_native_service_entry_prepare.py",
                                    b"tools/hia_native_front_word_c2_service_prepare.py", 1)):
            self.assertNotEqual(raw, changed)
            with self.assertRaises(ValueError):
                current.workflow_predecessor(changed)
        with self.assertRaises(ValueError):
            current.history.workflow_predecessor(current.WORKFLOW, raw)

    def test_actual_workflow_chooses_current_author_and_preserves_all_other_arguments(self):
        raw = (ROOT/current.WORKFLOW).read_bytes()
        self.assertEqual(raw.count(b"python -I -B tools/hia_native_service_entry_prepare.py "), 1)
        self.assertEqual(raw.count(b"tests.test_hia_native_service_entry_preparation "), 1)
        self.assertEqual(raw.count(b"tests.test_hia_native_service_entry_binding "), 1)
        self.assertEqual(raw.count(b"--frontend-vm-profile inline-read-guarded-word-c2-service-v1"), 1)
        self.assertEqual(raw.count(b"prep['source_count'] == 1911"), 1)
        self.assertNotIn(b"tests.test_hia_native_generation_catalog_binding ", raw)
        for name in current.ORIGINAL_MODULES:
            self.assertNotIn(name.encode("ascii")+b" ", raw)
        self.assertEqual(current.ORIGINAL_CONTROL_FILES, tuple(
            name.replace(".", "/")+".py" for name in current.ORIGINAL_MODULES))

    def test_new_development_files_are_declared_without_expanding_native_authority(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        from tools.hia_native_worker_source_authority import load_native_source_authority

        authority = load_native_source_authority(ROOT/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json")
        self.assertEqual(len(authority), 1911)
        manifest = (ROOT/"MANIFEST.in").read_text().splitlines()
        for name in current.load_profile(ROOT)["new_files"]:
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertEqual(manifest.count("include "+name), 1)
            for workflow in current.history.IDENTITIES:
                raw = (ROOT/workflow).read_text()
                self.assertEqual(raw.count("      - '"+name+"'\n"),
                                 1 if workflow == current.WORKFLOW else 2)
            self.assertNotIn(name, authority)

    def test_complete_profile_and_all_legacy_sources_are_pinned(self):
        profile = current.load_profile(ROOT)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            paths = {current.PROFILE_PATH, *current.LEGACY_FILES, *profile["retained_component_sources"]}
            for name in paths:
                path = root/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT/name).read_bytes())
            for name in (current.PROFILE_PATH, *current.LEGACY_FILES):
                path = root/name
                original = path.read_bytes()
                path.write_bytes(original+b"\n")
                with self.subTest(path=name), self.assertRaises(ValueError):
                    current.load_profile(root)
                path.write_bytes(original)

    def test_isolated_current_cli_retains_original_profile_and_required_inputs(self):
        result = subprocess.run([sys.executable, "-I", "-B",
            ROOT/"tools/hia_native_service_entry_prepare.py", "--help"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stderr, b"")
        for option in (b"--source", b"--base", b"--preseed", b"--output",
                       b"--frontend-vm-profile", b"inline-read-guarded-word-c2-service-v1"):
            self.assertIn(option, result.stdout)


def original_view(root, profile):
    """Capture complete current support; replace only the admitted workflow bytes."""
    from tools.hia_selfhost_contract import SOURCE_FILES
    from tools.hia_native_worker_source_authority import load_native_source_authority

    authority_name = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
    selection_sources = {name: (ROOT/name).read_bytes()
                         for name in ("MANIFEST.in", authority_name)}
    authority = load_native_source_authority(ROOT/authority_name)
    current.require((ROOT/authority_name).read_bytes() == selection_sources[authority_name],
                    "native support declaration changed during selection")
    names = set(authority) | set(SOURCE_FILES) | set(current.history.IDENTITIES) | {"MANIFEST.in"}
    for line in selection_sources["MANIFEST.in"].decode("utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split()
        current.require(len(fields) == 2 and fields[0] == "include",
                        "complete explicit source package declaration required")
        name = fields[1]
        path = Path(name)
        current.require(not path.is_absolute() and path.as_posix() == name
                        and all(part not in ("", ".", "..") for part in path.parts)
                        and not any(char in name for char in "*?[]"),
                        "noncanonical explicit source package path")
        names.add(name)
    names.update(profile["retained_component_sources"])
    names.update(str(path.relative_to(ROOT)) for path in (ROOT/"hepta").rglob("*.py"))
    captures = {}
    for name in sorted(names):
        source = ROOT/name
        before = source.lstat()
        current.require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                        "complete regular original-workflow support required")
        raw = source.read_bytes()
        if name in selection_sources:
            current.require(raw == selection_sources[name],
                            "complete support declaration changed after selection")
        after = source.lstat()
        fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
        stamp = lambda value: tuple(getattr(value, field) for field in fields)
        current.require(stamp(before) == stamp(after) and len(raw) == before.st_size,
                        "workflow support changed during complete capture")
        selected = (current.workflow_predecessor(raw, name=name)
                    if name in current.history.IDENTITIES else raw)
        target = root/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(selected)
        target.chmod(stat.S_IMODE(before.st_mode))
        captures[name] = (raw, selected, stat.S_IMODE(before.st_mode))
    for name in current.ORIGINAL_CONTROL_FILES:
        current.require((root/name).read_bytes() == (ROOT/name).read_bytes(),
                        "complete original workflow/profile/product controls were modified")
    return captures


_CHILD = r"""
from pathlib import Path
from hashlib import sha256
import json,sys,unittest
root, report_path, modules, expected_ids, expected_pins = (
    Path(sys.argv[1]), Path(sys.argv[2]), json.loads(sys.argv[3]),
    json.loads(sys.argv[4]), json.loads(sys.argv[5]))
for name, expected_pin in expected_pins.items():
    raw=(root/name).read_bytes()
    if {'bytes':len(raw),'sha256':sha256(raw).hexdigest()} != expected_pin:
        raise ValueError('complete original control module differs: '+name)
sys.path.insert(0,str(root))
loader=unittest.TestLoader()
suite=loader.loadTestsFromNames(modules)
def flatten(value):
    for child in value:
        if isinstance(child,unittest.TestSuite):
            yield from flatten(child)
        else:
            yield child
cases=list(flatten(suite))
if loader.errors or [case.id() for case in cases] != expected_ids:
    raise ValueError('complete original control case inventory differs')
class Observation(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.records=[]
        self.current={}
        self.ended=[]
        self.fixture_errors=[]
    def startTest(self,test):
        record={'id':test.id(),'status':'running','detail':''}
        if test.id() in self.current:
            raise ValueError('duplicate original test execution')
        self.records.append(record)
        self.current[test.id()]=record
        super().startTest(test)
    def outcome(self,test,status,detail=''):
        if test.id() not in self.current:
            self.fixture_errors.append({'id':test.id(),'status':status,'detail':detail})
        else:
            self.current[test.id()].update(status=status,detail=detail)
    def addSuccess(self,test):
        self.outcome(test,'passed')
        super().addSuccess(test)
    def addFailure(self,test,error):
        self.outcome(test,'failure',self._exc_info_to_string(error,test))
        super().addFailure(test,error)
    def addError(self,test,error):
        self.outcome(test,'error',self._exc_info_to_string(error,test))
        super().addError(test,error)
    def addSkip(self,test,reason):
        self.outcome(test,'skipped',reason)
        super().addSkip(test,reason)
    def addExpectedFailure(self,test,error):
        self.outcome(test,'expected_failure',self._exc_info_to_string(error,test))
        super().addExpectedFailure(test,error)
    def addUnexpectedSuccess(self,test):
        self.outcome(test,'unexpected_success')
        super().addUnexpectedSuccess(test)
    def addSubTest(self,test,subtest,error):
        if error is not None:
            status='failure' if issubclass(error[0],test.failureException) else 'error'
            detail=str(subtest)+'\n'+self._exc_info_to_string(error,test)
            if test.id() in self.current and self.current[test.id()]['detail']:
                detail=self.current[test.id()]['detail']+'\n'+detail
            self.outcome(test,status,detail)
        super().addSubTest(test,subtest,error)
    def stopTest(self,test):
        self.ended.append(test.id())
        super().stopTest(test)
result=unittest.TextTestRunner(verbosity=2,resultclass=Observation).run(suite)
clean=not(result.errors or result.failures or result.skipped or
          result.expectedFailures or result.unexpectedSuccesses)
report={'ids':expected_ids,'records':result.records,'ended':result.ended,
        'fixture_errors':result.fixture_errors,'tests_run':result.testsRun,
        'clean':clean,'successful':result.wasSuccessful()}
report_path.open('x').write(json.dumps(report,indent=2)+'\n')
raise SystemExit(0 if result.testsRun==len(expected_ids) and clean and result.wasSuccessful() else 1)
"""


def original_case(identity):
    class OriginalCase(unittest.TestCase):
        """Transport one observed original unittest result without executing its body again."""
        def __init__(self, identity):
            super().__init__("runTest")
            self.identity = identity
            self.observed = None

        def id(self):
            return self.identity

        def __str__(self):
            return self.identity

        def runTest(self):
            self.assertIsNotNone(self.observed, "original case has not executed")
            self.assertEqual(self.observed["id"], self.identity)
            status, detail = self.observed["status"], self.observed["detail"]
            if status == "passed":
                self.assertEqual(detail, "")
            elif status == "failure":
                self.fail(detail)
            elif status == "error":
                raise RuntimeError(detail)
            elif status == "skipped":
                self.skipTest(detail)
            else:
                self.fail("nonqualifying original observation: " + status + "\n" + detail)

    return OriginalCase(identity)


class OriginalWorkflowSuite(unittest.TestSuite):
    """Run all three complete original modules once, preserving their class fixtures."""
    def __init__(self):
        ids = current.load_profile(ROOT)["original_control_ids"]
        super().__init__(original_case(identity) for identity in ids)

    def run(self, result, debug=False):
        profile = current.load_profile(ROOT)
        ids = profile["original_control_ids"]
        current.require([case.id() for case in self] == ids,
                        "complete original control discovery differs")
        with tempfile.TemporaryDirectory(prefix="hia-entry-original-controls-") as folder:
            root = Path(folder)/"source"
            captured = original_view(root, profile)
            report_path = Path(folder)/"original-results.json"
            observed = subprocess.run([sys.executable, "-I", "-B", "-c", _CHILD,
                str(root), str(report_path), json.dumps(profile["original_modules"]),
                json.dumps(ids), json.dumps(current.LEGACY_FILES)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if not report_path.is_file():
                raise ValueError("original control process did not finish:\n"
                                 + observed.stderr.decode("utf-8", "replace"))
            report = json.loads(report_path.read_bytes())
            current.require(report["ids"] == ids and report["ended"] == ids
                            and [row["id"] for row in report["records"]] == ids
                            and report["tests_run"] == len(ids)
                            and not report["fixture_errors"],
                            "incomplete original control execution:\n"
                            + observed.stderr.decode("utf-8", "replace"))
            allowed = {"passed", "failure", "error", "skipped",
                       "expected_failure", "unexpected_success"}
            current.require(all(row["status"] in allowed and type(row["detail"]) is str
                                for row in report["records"]),
                            "unfinished or malformed original control outcome")
            passed = all(row["status"] == "passed" for row in report["records"])
            current.require(report["clean"] is passed
                            and (observed.returncode == 0) is passed
                            and (not passed or report["successful"] is True),
                            "original process status disagrees with actual outcomes")
            if observed.stdout:
                sys.stdout.buffer.write(observed.stdout)
            if not passed:
                sys.stderr.write(observed.stderr.decode("utf-8", "replace"))
            for case, record in zip(self, report["records"], strict=True):
                case.observed = record
            super().run(result, debug=debug)
            for name, (raw, selected, mode) in captured.items():
                current.require((ROOT/name).read_bytes() == raw and (root/name).read_bytes() == selected
                                and stat.S_IMODE((ROOT/name).stat().st_mode) == mode
                                and stat.S_IMODE((root/name).stat().st_mode) == mode,
                                "complete original control/support changed at final readback")
        return result


def load_tests(loader, tests, pattern):
    tests.addTest(OriginalWorkflowSuite())
    return tests


if __name__ == "__main__":
    unittest.main()
