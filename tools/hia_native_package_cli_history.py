"""Run the retained data-only CLI guard with its exact complete original file.

This view is selected only by the original package source-map TestCase. It
never changes a current producer, a cold reader, a test assertion or a native
qualification decision. Nonprojected inputs remain complete current sources.
"""
from contextlib import contextmanager
from hashlib import sha256
import importlib
import importlib.util
import json
from pathlib import Path
import stat
import sys
import tempfile
from types import FunctionType

from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_package_cli_history.py"
PROFILE = "tests/fixtures/hia_native_package_cli_source_cdc4f9.json"
PROFILE_PIN = {'bytes': 11429, 'sha256': '3a04d95a6e5cf524a13475901d02300248b0c7f50d14056b6130755a0c302251', 'git_blob': '4a4dc98d168abed4705d562e70234039e6f5a3b0'}
SOURCE = "tools/build_hia_cli_native.py"
PREFLIGHT = "tools/build_hia_json_preflight.py"
QUALIFIER = "tools/qualify_hia_selfhost.py"
SCOPE = "EXPLICIT_ORIGINAL_PACKAGE_CLI_SOURCE_MAP_GUARD_ONLY"
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
_MISSING = object()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_profile(root=ROOT):
    raw = history._read(Path(root) / PROFILE)[0]
    require(history.pin(raw) == PROFILE_PIN, "complete CLI history profile changed")
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.native-package-cli-source-original.v1"
            and value["scope"] == SCOPE, "CLI history scope changed")
    return value


def original_cli_source(raw, profile):
    return history.original_source(raw, profile["cli_relation"])


def original_history_source(raw, profile):
    return history.original_source(raw, profile["suite_relation"])


def _directory(path):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode), "CLI history requires physical parent directories")
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid,
            info.st_gid, info.st_nlink)


class _Capture:
    """Bind complete files and every physical root/parent before and after reads."""
    def __init__(self, root):
        self.root = Path(root).absolute()
        self.files = {}
        self.parents = {}
        self._parents(self.root)

    def _parents(self, path):
        require(self.root.resolve(strict=True) == self.root,
                "CLI history source root is redirected")
        require(path == self.root or path.is_relative_to(self.root),
                "CLI history input escaped its source root")
        parts = path.relative_to(self.root).parts
        current = self.root
        for part in ("", *parts):
            if part:
                current = current / part
            value = _directory(current)
            require(self.parents.setdefault(current, value) == value,
                    "CLI history physical directory changed: " + str(current))

    def take(self, name):
        require(type(name) is str and name and not name.startswith("/")
                and all(part not in ("", ".", "..") for part in name.split("/")),
                "CLI history requires a canonical relative source name")
        path = self.root / name
        try:
            self._parents(path.parent)
            value = history._read(path)
            self._parents(path.parent)
            require(self.files.setdefault(path, value) == value,
                    "CLI history complete input changed: " + name)
            return value[0]
        except OSError as exc:
            raise ValueError("CLI history source is missing or redirected: " + name) from exc

    def verify(self):
        for path, expected in tuple(self.parents.items()):
            require(_directory(path) == expected,
                    "CLI history physical directory changed: " + str(path))
        for path, expected in tuple(self.files.items()):
            require(self.take(path.relative_to(self.root).as_posix()) == expected[0],
                    "CLI history source bytes changed: " + str(path))
        for path, expected in tuple(self.parents.items()):
            require(_directory(path) == expected,
                    "CLI history physical directory changed during reread: " + str(path))


def _namespace(module):
    functions = {}
    for name, value in module.__dict__.items():
        if isinstance(value, FunctionType) and value.__globals__ is module.__dict__:
            functions[name] = (value, value.__code__, value.__defaults__,
                               dict(value.__kwdefaults__ or {}))
    return {
        "bindings": dict(module.__dict__),
        "functions": functions,
        "constants": json.dumps({name: module.__dict__[name]
                                 for name in ("SOURCES", "SCHEMAS", "CANDIDATES", "OWNER_FILES")
                                 if name in module.__dict__}, sort_keys=True),
    }


def _verify_namespace(module, expected):
    require(set(module.__dict__) == set(expected["bindings"])
            and all(module.__dict__[name] is value
                    for name, value in expected["bindings"].items()),
            "CLI history executed namespace changed")
    now = _namespace(module)
    require(now["functions"] == expected["functions"]
            and now["constants"] == expected["constants"],
            "CLI history complete function or constant changed")


def _restore(parent, name, old_module, old_attribute):
    qualified = "tools." + name
    if old_module is _MISSING:
        sys.modules.pop(qualified, None)
    else:
        sys.modules[qualified] = old_module
    if old_attribute is _MISSING:
        if hasattr(parent, name):
            delattr(parent, name)
    else:
        setattr(parent, name, old_attribute)


@contextmanager
def original_cli_guard_view(root=ROOT, *, install=True):
    """Materialize all nine CLI owner inputs; project only the complete CLI file."""
    current = _Capture(root)
    raw_profile = current.take(PROFILE)
    require(history.pin(raw_profile) == PROFILE_PIN, "complete CLI history profile changed")
    profile = json.loads(raw_profile)
    require(profile["scope"] == SCOPE, "CLI history scope changed")
    require(current.take(SELF) == _EXECUTED_SOURCE
            and history._read(_EXECUTED_PATH)[0] == _EXECUTED_SOURCE,
            "executing CLI history reader differs")
    executing = history._read(_EXECUTED_PATH)
    inputs = {name: current.take(name) for name in profile["current_input_sources"]}
    from tools import hia_native_package_cli_input_successor as input_successor
    comparison = input_successor.InputComparison(current, inputs, profile)
    require({name: history.pin(raw) for name, raw in comparison.sources.items()}
            == profile["current_input_sources"], "complete CLI history support inputs changed")
    prior = original_cli_source(inputs[SOURCE], profile)
    original_history_source(inputs[history.SELF], profile)
    original_profile = json.loads(inputs[history.PROFILE])
    require(history.pin(inputs[history.PROFILE]) == history.PROFILE_PIN,
            "original source-map profile changed")
    history.original_control_class(inputs[history.CONTROL], original_profile)
    require(profile["retained_control_id"] == original_profile["retained_control_id"],
            "CLI history selected a different original control")
    require(history._read(Path(history.__file__).resolve(strict=True))[0]
            == inputs[history.SELF], "executing original suite reader differs")
    qualifier = importlib.import_module("tools.qualify_hia_selfhost")
    compiler_function = qualifier.compile_stage
    require(Path(qualifier.__file__).absolute() == ROOT / QUALIFIER
            and isinstance(compiler_function, FunctionType)
            and compiler_function.__globals__ is qualifier.__dict__
            and compiler_function.__code__.co_filename == str(ROOT / QUALIFIER)
            and history._read(ROOT / QUALIFIER)[0] == inputs[QUALIFIER],
            "CLI history borrowed compiler source differs")
    qualifier_state = _namespace(qualifier)
    owners = {name: inputs[name] for name in profile["owner_files"]}
    require(len(owners) == 9 and SOURCE in owners, "complete original CLI owner inventory changed")
    owners[SOURCE] = prior
    physical = {**owners, PREFLIGHT: inputs[PREFLIGHT]}
    import tools
    old_preflight = sys.modules.get("tools.build_hia_json_preflight", _MISSING)
    old_preflight_attribute = getattr(tools, "build_hia_json_preflight", _MISSING)
    old_cli = sys.modules.get("tools.build_hia_cli_native", _MISSING)
    old_cli_attribute = getattr(tools, "build_hia_cli_native", _MISSING)
    with tempfile.TemporaryDirectory(prefix="hia-original-package-cli-") as directory:
        view = Path(directory)
        for name, raw in physical.items():
            path = view / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
            path.chmod(0o644)
        materialized = _Capture(view)
        for name, raw in physical.items():
            require(materialized.take(name) == raw, "complete CLI view differs during creation")
        preflight_path = view / PREFLIGHT
        spec = importlib.util.spec_from_file_location("tools.build_hia_json_preflight", preflight_path)
        preflight = importlib.util.module_from_spec(spec)
        exec(compile(inputs[PREFLIGHT], str(preflight_path), "exec"), preflight.__dict__)
        require(preflight.ROOT == view
                and preflight.admit_cold_build.__code__.co_filename == str(preflight_path),
                "CLI history preflight has no physical source root")
        source_path = view / SOURCE
        spec = importlib.util.spec_from_file_location("tools.build_hia_cli_native", source_path)
        module = importlib.util.module_from_spec(spec)
        sys.modules["tools.build_hia_json_preflight"] = preflight
        tools.build_hia_json_preflight = preflight
        try:
            exec(compile(prior, str(source_path), "exec"), module.__dict__)
        finally:
            _restore(tools, "build_hia_json_preflight", old_preflight, old_preflight_attribute)
        require(module.ROOT == view and tuple(module.OWNER_FILES) == tuple(profile["owner_files"])
                and module.SOURCES == profile["sources"]
                and module._build.__code__.co_filename == str(source_path)
                and module.admit_cold_build is preflight.admit_cold_build
                and module.current_sources is preflight.current_sources
                and module.compile_stage is compiler_function,
                "CLI history executed original input identity differs")
        require(module.owner_sources() == {name: sha256(raw).hexdigest()
                                           for name, raw in owners.items()},
                "CLI history original owner reader did not read complete materialized inputs")
        module_state, preflight_state = _namespace(module), _namespace(preflight)
        record = {
            "schema": "hepta.hia.native-package-cli-original-source-view.v1", "scope": SCOPE,
            "original_commit": profile["original_commit"],
            "retained_control_id": profile["retained_control_id"],
            "complete_current_cli": history.pin(inputs[SOURCE]),
            "complete_original_cli": history.pin(prior),
            "complete_inverse_and_forward_replay_verified": True,
            "suite_complete_inverse_and_forward_replay_verified": True,
            "physical_current_sources": {name: history.pin(raw) for name, raw in inputs.items()},
            "retained_input_comparison": comparison.review,
            "materialized_owner_sources": {name: history.pin(raw) for name, raw in owners.items()},
            "materialized_current_preflight": history.pin(inputs[PREFLIGHT]),
            "borrowed_current_compiler_source": history.pin(inputs[QUALIFIER]),
            "projected_source_paths": [SOURCE],
            "nonprojected_inputs_are_current_physical_bytes": True,
            "historical_native_input_bytes_claimed": False,
            "current_producer_files_rewritten": False, "original_assertions_rewritten": False,
            "current_product_execution_qualified": False, "whole_native_stack_qualified": False,
            "terminal_reread_identical": False, "current_module_restored": False,
        }
        record_before = json.dumps(record, sort_keys=True)
        current.verify()
        materialized.verify()
        comparison.verify()
        if install:
            sys.modules["tools.build_hia_cli_native"] = module
            tools.build_hia_cli_native = module
        try:
            yield module, record, view
        finally:
            aliases_ok = (not install or
                          (sys.modules.get("tools.build_hia_cli_native") is module
                           and getattr(tools, "build_hia_cli_native", None) is module))
            preflight_ok = (sys.modules.get("tools.build_hia_json_preflight", _MISSING) is old_preflight
                            and getattr(tools, "build_hia_json_preflight", _MISSING) is old_preflight_attribute)
            if install:
                _restore(tools, "build_hia_cli_native", old_cli, old_cli_attribute)
            _restore(tools, "build_hia_json_preflight", old_preflight, old_preflight_attribute)
            require(aliases_ok and preflight_ok, "CLI history module selection changed")
            require(json.dumps(record, sort_keys=True) == record_before,
                    "CLI history source review changed")
            _verify_namespace(module, module_state)
            _verify_namespace(preflight, preflight_state)
            _verify_namespace(qualifier, qualifier_state)
            current.verify()
            materialized.verify()
            comparison.verify()
            require(history._read(_EXECUTED_PATH) == executing,
                    "executing CLI history reader changed at terminal")
            require(history._read(ROOT / QUALIFIER)[0] == inputs[QUALIFIER],
                    "borrowed current compiler changed at terminal")
            record["terminal_reread_identical"] = True
            record["current_module_restored"] = True
