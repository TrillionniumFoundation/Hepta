"""Run original strict/borrowed controls over named complete historical data.

Physical current source is captured before the view and re-read afterwards.
Old class bodies, method IDs and denominators remain intact. Their historical
comparisons do not qualify the current native products.
"""
from contextlib import contextmanager
import importlib.util
import os
from pathlib import Path
import stat
import sys
import tempfile
from types import ModuleType
import unittest

from tools import hia_ndu_constructor_successor as current

ROOT = Path(__file__).resolve().parents[1]
SELF = "tests/hia_ndu_constructor_retained_controls.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()


@contextmanager
def retained_view():
    captured = {}

    def read(name):
        path = ROOT / name
        before = path.lstat()
        current.require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                        "current control input must be a regular independent file")
        raw = path.read_bytes()
        after = path.lstat()
        held = (before.st_dev, before.st_ino, before.st_mode, before.st_size,
                before.st_mtime_ns, before.st_ctime_ns)
        now = (after.st_dev, after.st_ino, after.st_mode, after.st_size,
               after.st_mtime_ns, after.st_ctime_ns)
        current.require(held == now and len(raw) == before.st_size,
                        "physical current control input changed while reading")
        if name in captured:
            current.require(captured[name] == (raw, held), "physical current control input changed")
        captured[name] = (raw, held)
        return raw

    def verify():
        for name in tuple(captured):
            read(name)

    current.require(read(SELF) == EXECUTED_SOURCE, "executing historical domain selector differs")
    previous, selected = current.predecessors(read)
    for name, row in selected["retained_test_modules"].items():
        previous[name] = current.predecessor(read(name), row["source_relation"])
    # A complete source-data copy, not a sparse current-inventory stand-in.
    for directory, folders, files in os.walk(ROOT, followlinks=False):
        folders[:] = [name for name in folders if name not in (".git", "__pycache__", ".pytest_cache")]
        for name in files:
            if name == ".git":
                continue
            read((Path(directory) / name).relative_to(ROOT).as_posix())
    verify()
    with tempfile.TemporaryDirectory(prefix="hia-ndu-constructor-predecessor-data-") as directory:
        stage = Path(directory).resolve()
        current.require(not stage.is_relative_to(ROOT), "historical data view must be outside current source")
        expected = {}
        for name, (raw, held) in captured.items():
            body = previous.get(name, raw)
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(body)
            target.chmod(stat.S_IMODE(held[2]))
            expected[name] = body
        try:
            yield stage, selected
        finally:
            for name, raw in expected.items():
                current.require((stage / name).read_bytes() == raw, "complete retained source-data view changed")
            verify()


@contextmanager
def historical_modules(stage, namespace):
    from tools import generate_hia_ndu_evaluator_recipe as graph_author
    old_root = graph_author.ROOT
    saved_modules, saved_attributes, modules = {}, {}, {}
    saved_globals = {}
    old_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        for path in current.HOST_SOURCES:
            name = path[:-3].replace("/", ".")
            parent_name, _, child = name.rpartition(".")
            parent = sys.modules[parent_name]
            saved_modules[name] = sys.modules.get(name)
            saved_attributes[name] = (parent, child, hasattr(parent, child), getattr(parent, child, None))
            spec = importlib.util.spec_from_file_location(name, stage / path)
            current.require(spec is not None and spec.loader is not None, "complete old module could not be selected")
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            setattr(parent, child, module)
            spec.loader.exec_module(module)
            modules[name] = module
        for name, value in tuple(namespace.items()):
            if isinstance(value, ModuleType) and value.__name__ in modules:
                saved_globals[name] = value
                namespace[name] = modules[value.__name__]
        graph_author.ROOT = stage
        yield
    finally:
        graph_author.ROOT = old_root
        namespace.update(saved_globals)
        for name, (parent, child, existed, value) in reversed(tuple(saved_attributes.items())):
            if existed:
                setattr(parent, child, value)
            elif hasattr(parent, child):
                delattr(parent, child)
            if saved_modules[name] is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = saved_modules[name]
        sys.dont_write_bytecode = old_bytecode


class RetainedConstructorSuite(unittest.TestSuite):
    def __init__(self, suite, namespace):
        super().__init__([suite])
        self.namespace = namespace

    def run(self, result, debug=False):
        namespace = self.namespace
        old_root = namespace["ROOT"]
        control = Path(namespace["__file__"]).resolve().relative_to(ROOT).as_posix()
        current.require(old_root == ROOT, "original NDU control module belongs to another source root")
        with retained_view() as (stage, selected):
            row = selected["retained_test_modules"][control]
            current.require(self.countTestCases() == row["test_count"], "original NDU control count differs")
            nested = getattr(result, "_testRunEntered", False)
            namespace["ROOT"] = stage
            with historical_modules(stage, namespace):
                try:
                    super().run(result, debug=debug)
                finally:
                    if nested:
                        self._tearDownPreviousClass(None, result)
                        self._handleModuleTearDown(result)
                        result._previousTestClass = None
                    current.require(namespace["ROOT"] == stage, "historical NDU input selection changed")
                    namespace["ROOT"] = old_root
        return result


def retained_suite(suite, namespace):
    selected = RetainedConstructorSuite(suite, namespace)
    current.require(selected.countTestCases() == suite.countTestCases(), "original NDU control denominator changed")
    return selected
