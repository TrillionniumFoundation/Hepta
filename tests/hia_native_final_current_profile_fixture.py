"""Separate actual final-source custody from complete historical 1912 controls.

Every current native input and Python fixture support file is captured as its
actual physical bytes. A separately named ordinary fixture changes exactly the
complete authority and metadata data buffers through existing relations. The
old test module is executed byte-for-byte, including all eleven test methods;
its ROOT is the physical fixture, never a projected current capture callback.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import tempfile
import unittest

from tests import hia_current_caller_input_profile as custody
from tests import hia_native_final_service_capture_scope as authority_history
from tools import hia_common_operator_successor as metadata_history
from tools import hia_current_native_source_profile as retained
from tools import hia_native_final_source_derivation as final_capture

ROOT = Path(__file__).resolve().parents[1]
SELF = "tests/hia_native_final_current_profile_fixture.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
MODULE = "tests/test_hia_current_native_source_profile.py"
MODULE_PIN = (10139, "b1204172e8f535b21a31b16200317f6a0f8fcff5f06acd26b8bf0e5b6ebadebc")
CLASSES = ("CurrentNativeSourceProfileTests", "CurrentNativePreparationTests")
EXPECTED_METHODS = 11
READER_PINS = {
    "tests/hia_current_caller_input_profile.py": (18509, "79f735987294b5c1fb4a6d13779dbe7480dc76c198c58f70070e183143eb9d24"),
    "tests/hia_native_final_service_capture_scope.py": (6426, "a69c33f6a4e419204cb4aaa0d4012bbc1bd27ddd0e6e118be1f142ce3cd19f91"),
    "tools/hia_current_native_prepare.py": (5767, "dbf04278c89488583a62b21ad1f845a8294474c0fbbf4ba7cc311712a434852a"),
    "tools/hia_borrowed_u64_cold_profile.py": (17233, "51a87b38247b76b2ce940a1fa481b68645107193e8ca7ed199fe5077dc7b3eba"),
    "tools/hia_borrowed_u64_preparation_receipt.py": (5404, "5306dbdad0c28c1bf8a64fbf75d10f9929e8a2c93a93b0dbf8ed19d1892f7775"),
    "tools/hia_common_operator_successor.py": (7847, "f724e20023fb7105399c1c1679e144f2158de3d57aa10c7c137f68da99efa7fd"),
    "tools/hia_borrowed_u64_operator_profile.py": (2596, "4af43e56be5d86a8188653e840bc52bd01ffcfba7b0748e2e928b35f3380385d"),
}
require, pin = retained.require, retained.pin


def support_names(root):
    """Select actual Python package files needed by the original help control."""
    return tuple(sorted({path.relative_to(root).as_posix()
                         for package in ("hepta", "tools", "tests")
                         for path in (root / package).rglob("*.py")
                         if "__pycache__" not in path.parts}))


def metadata_predecessor(raw):
    """Verify the two whole metadata boundaries and their full forward replay."""
    operator = metadata_history.metadata_operator(raw)
    before = metadata_history.operator.metadata_retained(operator)
    require(pin(before) == retained.borrowed.CURRENT_METADATA,
            "complete original borrowed metadata required")
    replay = json.loads(before)
    replay["agent_stdio_application"]["output_profile_selection"] = (
        json.loads(operator)["agent_stdio_application"]["output_profile_selection"])
    require(metadata_history.encoded(replay) == operator,
            "whole borrowed-to-operator metadata replay differs")
    replay["native_static_elf_linker"] = json.loads(raw)["native_static_elf_linker"]
    require(metadata_history.encoded(replay) == raw,
            "whole operator-to-current metadata replay differs")
    return before


class Fixture:
    """Own distinct current physical rows and historical fixture descriptors."""
    def __init__(self):
        require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
                "executing historical fixture owner differs")
        self.physical = custody.Capture(ROOT)
        for name, expected in {**READER_PINS, MODULE: MODULE_PIN}.items():
            require(pin(self.physical.read(name)) == expected,
                    "complete retained fixture source differs: " + name)
        require(self.physical.read(SELF) == EXECUTED_SOURCE,
                "physical fixture owner differs from executing bytes")
        authority = self.physical.read(retained.AUTHORITY)
        self.native_paths = tuple(final_capture.selected_authority_paths(authority, final_capture.PROFILE))
        require(len(self.native_paths) == 1878 and not set(self.native_paths).intersection(final_capture.current.RETIRED),
                "actual current native source domain differs")
        self.python_paths = support_names(ROOT)
        self.names = tuple(sorted(set(self.native_paths) | set(self.python_paths)))
        require(set(self.physical.rows) <= set(self.names),
                "fixture input closure omitted an authenticated reader")
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-final-current-profile-history-")
        self.root = Path(self.temporary.name) / "historical-source"
        self.root.mkdir(mode=0o700)
        self.closed = False
        try:
            for name in self.names:
                raw = self.physical.read(name)
                path = self.root / name
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(self.physical.rows[name][1][2] & 0o777)
            versions = authority_history.authority_versions(authority)
            current_authority = next(raw for profile, raw in versions if profile == retained.PROFILE)
            require(pin(current_authority) == retained.AUTHORITY_PIN,
                    "complete original 1912 authority required")
            metadata = self.physical.read(metadata_history.METADATA)
            self.historical = {
                retained.AUTHORITY: current_authority,
                metadata_history.METADATA: metadata_predecessor(metadata),
            }
            for name, raw in self.historical.items():
                (self.root / name).write_bytes(raw)
            self.fixture_capture = custody.Capture(self.root)
            for name in self.names:
                expected = self.historical.get(name, self.physical.rows[name][0])
                require(self.fixture_capture.read(name) == expected,
                        "complete fixture publication differs: " + name)
            self.verify()
        except BaseException:
            self.temporary.cleanup()
            self.closed = True
            raise

    def verify(self):
        require(not self.closed, "historical fixture is already closed")
        require(support_names(ROOT) == self.python_paths,
                "current Python fixture support inventory changed")
        self.physical.verify()
        self.fixture_capture.verify()
        for name in self.names:
            require(self.fixture_capture.rows[name][0] == self.historical.get(name, self.physical.rows[name][0]),
                    "historical fixture data no longer matches its captured relation")
            physical_identity = self.physical.rows[name][1]
            fixture_identity = self.fixture_capture.rows[name][1]
            require(fixture_identity[2:5] == physical_identity[2:5]
                    and fixture_identity[:2] != physical_identity[:2],
                    "historical fixture must preserve mode/owner/link count on an independent inode")

    def observation(self):
        self.verify()
        return {
            "schema": "hepta.hia.native-final-current-profile-historical-fixture.v1",
            "current_authority_profile": final_capture.PROFILE,
            "current_native_source_count": len(self.native_paths),
            "current_native_sources": {name: custody.pin(self.physical.rows[name][0]) for name in self.native_paths},
            "current_python_support_count": len(self.python_paths),
            "physical_capture_count": len(self.physical.rows),
            "historical_data": {name: {"physical_current": custody.pin(self.physical.rows[name][0]),
                                       "fixture": custody.pin(raw)} for name, raw in self.historical.items()},
            "historical_test_methods": EXPECTED_METHODS,
            "fixture_modes_and_owners_preserved": True,
            "fixture_inodes_independent": True,
            "current_physical_capture_rewritten": False,
            "retired_sources_claimed_physical": False,
            "historical_qualification_transferred": False,
            "native_execution_claimed": False,
            "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False,
        }

    def module(self):
        self.verify()
        raw = self.fixture_capture.read(MODULE)
        require(pin(raw) == MODULE_PIN and raw == self.physical.rows[MODULE][0],
                "whole original historical control module differs")
        namespace = {"__name__": "tests._final_retained_current_native_profile",
                     "__file__": str(self.root / MODULE), "__package__": "tests"}
        # No AST, assertion, expected count, setup, process or test body changes.
        exec(compile(raw, str(self.root / MODULE), "exec"), namespace)
        require(namespace["ROOT"] == self.root,
                "retained controls did not select the separately named physical fixture")
        loader = unittest.TestLoader()
        expected = {}
        for node in ast.parse(raw).body:
            if isinstance(node, ast.ClassDef) and node.name in CLASSES:
                expected[node.name] = sorted(item.name for item in node.body
                    if isinstance(item, ast.FunctionDef) and item.name.startswith("test_"))
        require(set(expected) == set(CLASSES) and sum(map(len, expected.values())) == EXPECTED_METHODS,
                "complete historical control class/method inventory differs")
        require(all(loader.getTestCaseNames(namespace[name]) == expected[name] for name in CLASSES),
                "retained discovery lost an original method")
        self.verify()
        return namespace

    def close(self):
        if not self.closed:
            try:
                self.verify()
            finally:
                self.temporary.cleanup()
                self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.close()


class RetainedSuite(unittest.TestSuite):
    """Keep terminal physical and fixture readback outside every original body."""
    def __init__(self, fixture, tests):
        self.fixture = fixture
        super().__init__(tests)

    def run(self, result, debug=False):
        try:
            self.fixture.verify()
            return super().run(result, debug=debug)
        finally:
            self.fixture.close()


def suite(loader):
    fixture = Fixture()
    try:
        namespace = fixture.module()
        selected = RetainedSuite(fixture, [loader.loadTestsFromTestCase(namespace[name]) for name in CLASSES])
        require(selected.countTestCases() == EXPECTED_METHODS,
                "complete historical eleven-method suite required")
        return selected
    except BaseException:
        fixture.close()
        raise
