"""Keep the retired Worker v2 Page recipe in its authenticated historical domain.

The current native authority deliberately excludes this recipe. Its complete
archived bytes may be used by retained source controls, but are never restored
to the current source tree or entered as a current physical capture.
"""
from __future__ import annotations

from contextlib import contextmanager
import atexit
import ast
import builtins
from hashlib import sha256
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import ModuleType

from tests.hia_current_caller_input_profile import Capture
from tools import hia_native_final_consumer_successor as consumers
from tools import hia_native_retired_fixture_sources as retired

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_page_retired_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "examples/hia_bootstrap/worker_install_v2_profile.hiastd"
CURRENT_PROFILE = "examples/hia_bootstrap/worker_install_profile.hiastd"
PROFILE_PIN = {"bytes": 11272,
               "sha256": "8823a82053a5c5c4d4e918e17baecc4d9803f923c74a3de0aea4b258a42ff176"}
CURRENT_PIN = {"bytes": 9053,
               "sha256": "35bcbf82664cbb9bf63131d4974dcf992a9613a2546b41b9aeeb2e7b9ca6af73"}
PREVIOUS_CURRENT_PIN = {"bytes": 11272,
                        "sha256": "f2f2cb04906fa77f06e4a82a3484705230722147f6cdb57566b0d6c6bceae79d"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable Page profile bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


class RetiredProfile:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve(strict=True)
        require(self.root == ROOT, "retired Page profile requires its executing source")
        self.capture = Capture(self.root)
        require(self.capture.read(SELF) == EXECUTED_SOURCE,
                "executing retired Page profile helper differs")
        self.retired_sources = retired.load(self.capture.read)
        self.raw = self.retired_sources[PROFILE]
        require(pin(self.raw) == PROFILE_PIN, "complete retired Page profile differs")
        selected, history = consumers.load_history(self.capture)
        old_index = consumers.checked_git_index(history["historical_git"])
        new_index = consumers.checked_git_index(history["source_base_git"])
        self.history, self.old_index, self.new_index = history, old_index, new_index
        self.historical_sources = {}
        require(history["historical_git"]["head"] == consumers.HISTORICAL_HEAD
                and history["historical_git"]["tree"] == consumers.HISTORICAL_TREE
                and {key: history["source_base_git"][key] for key in ("head", "tree")}
                == selected["source_base"], "complete Page profile source lineage differs")
        self.current_raw = self.capture.read(CURRENT_PROFILE)
        self.previous_current = consumers.previous.roundtrip(
            self.current_raw, history["source_relations"][CURRENT_PROFILE])
        require(pin(self.current_raw) == CURRENT_PIN
                and pin(self.previous_current) == PREVIOUS_CURRENT_PIN
                and consumers.git_hash("blob", self.current_raw) == new_index[CURRENT_PROFILE]["blob"]
                and consumers.git_hash("blob", self.previous_current) == old_index[CURRENT_PROFILE]["blob"],
                "complete current and predecessor Page profile identities differ")
        self.verify()

    def historical_source(self, name):
        """Return a complete old Git-bound input without changing physical reads."""
        require(name in self.old_index, "undeclared historical Page source: " + name)
        if name in self.retired_sources:
            require(not os.path.lexists(self.root / name),
                    "retired historical Page source appeared in the current tree")
            old = self.retired_sources[name]
        else:
            raw = self.capture.read(name)
            require(consumers.git_hash("blob", raw) == self.new_index[name]["blob"],
                    "current Page model input differs from its complete source endpoint: " + name)
            relation = self.history["source_relations"].get(name) or self.history["consumers"].get(name)
            old = consumers.previous.roundtrip(raw, relation) if relation else raw
        require(consumers.git_hash("blob", old) == self.old_index[name]["blob"],
                "complete historical Page model source differs: " + name)
        require(self.historical_sources.setdefault(name, old) == old,
                "historical Page model source changed between reads")
        return old

    def verify(self):
        require(self.root == ROOT == self.capture.root,
                "retired Page profile executing source root changed")
        require(not os.path.lexists(self.root / PROFILE),
                "retired Page profile must remain absent from current source")
        require(PROFILE not in self.capture.rows and pin(self.raw) == PROFILE_PIN,
                "retired Page data or its physical capture domain changed")
        require(pin(self.current_raw) == CURRENT_PIN
                and pin(self.previous_current) == PREVIOUS_CURRENT_PIN
                and self.capture.read(CURRENT_PROFILE) == self.current_raw,
                "current Page profile or complete comparison changed")
        for name, raw in self.historical_sources.items():
            require(consumers.git_hash("blob", raw) == self.old_index[name]["blob"],
                    "historical Page model source identity changed")
        self.capture.verify()

    def observation(self):
        self.verify()
        return {
            "schema": "hepta.hia.retired-page-profile-input.v1",
            "historical_input": {"path": PROFILE, **PROFILE_PIN},
            "surviving_profile_relation": {"path": CURRENT_PROFILE,
                "physical": CURRENT_PIN, "complete_predecessor": PREVIOUS_CURRENT_PIN,
                "profile": {"path": consumers.PROFILE, **consumers.PROFILE_PIN},
                "complete_inverse_and_forward_replay_verified": True},
            "archive": {"path": retired.ARCHIVE, "bytes": retired.ARCHIVE_PIN[0],
                        "sha256": retired.ARCHIVE_PIN[1]},
            "current_physical_inputs": {name: pin(row[0])
                                        for name, row in self.capture.rows.items()},
            "current_source_path_absent": True,
            "historical_input_is_current_physical_source": False,
            "historical_model_sources": {name: pin(raw)
                                         for name, raw in sorted(self.historical_sources.items())},
            "native_execution_claimed": False,
            "whole_native_delivery_qualified": False,
        }


class _HistoricalModelPath:
    """Only the original model's declared reads and directory-name observation."""
    def __init__(self, selected, name=""):
        self.selected, self.relative = selected, name

    def __truediv__(self, name):
        name = str(name)
        require(name and not name.startswith("/") and ".." not in name.split("/"),
                "historical Page model path is not canonical")
        return type(self)(self.selected, "/".join(part for part in (self.relative, name) if part))

    @property
    def name(self):
        return Path(self.relative).name

    def read_bytes(self):
        return self.selected.historical_source(self.relative)

    def glob(self, pattern):
        require(self.relative == "hepta" and pattern == "*.py",
                "undeclared historical Page model directory observation")
        return [type(self)(self.selected, name) for name in sorted(self.selected.old_index)
                if name.startswith("hepta/") and name.endswith(".py") and name.count("/") == 1]


class RetainedWorkerAuthor:
    """Private complete old modules for the two retired-protocol assertions.

    Current tools.hia_worker_protocols is never patched. The original functions
    import their historical protocol object only inside their private module
    namespaces; the complete 1,934-path authority is separate physical data.
    """
    SOURCES = (
        "tools/hia_worker_protocols.py",
        "tools/hia_worker_protocol_model.py",
        "tools/generate_hia_worker_install_recipes.py",
    )
    AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
    SHARED_SOURCES = (
        "tools/generate_hia_release_core_recipe.py",
        "tools/generate_hia_worker_install_owner.py",
        "tools/generate_hia_worker_capsule_check.py",
        "tools/hia_core_companion_worker_recipe.py",
        "tools/hia_core_companion_release.py",
        "tools/hia_core_host_custody.py",
        "tools/generate_hia_core_companion_worker_manifest.py",
        "tools/generate_hia_worker_manifest.py",
        "tools/hia_native_worker_source_authority.py",
        "tools/build_hia_worker_release.py",
        "tools/build_hia_json_preflight.py",
    )
    CONSTANT_SOURCE = "tools/generate_hia_worker_install_bind.py"
    CONSTANT_FIELDS = ("PROFILE_IMAGES", "REFERENCES")

    def __init__(self, selected):
        require(isinstance(selected, RetiredProfile), "retired Page profile binding is required")
        self.selected = selected
        self.temporary = TemporaryDirectory(prefix="hia-page-historical-worker-author-")
        atexit.register(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve(strict=True)
        self.materialized = Capture(self.root)
        self.modules, self.current_modules = {}, {}
        self.historical_root = _HistoricalModelPath(selected)
        for path in self.SHARED_SOURCES:
            raw = selected.capture.read(path)
            require(raw == selected.historical_source(path),
                    "complete shared Page author dependency differs: " + path)
            self.current_modules[path] = pin(raw)
        # Only these two unchanged literal data declarations are imported from
        # the binder author; its retired/current code-generation functions are
        # not executed by the original profile function.
        old_constants = selected.historical_source(self.CONSTANT_SOURCE)
        current_constants = selected.capture.read(self.CONSTANT_SOURCE)
        def declarations(raw):
            lines = raw.splitlines(keepends=True)
            return {node.targets[0].id: (b"".join(lines[node.lineno - 1:node.end_lineno]),
                                        ast.literal_eval(node.value))
                    for node in ast.parse(raw).body if isinstance(node, ast.Assign)
                    and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id in self.CONSTANT_FIELDS}
        before, after = declarations(old_constants), declarations(current_constants)
        require(before == after and set(before) == set(self.CONSTANT_FIELDS),
                "complete retained Page binder data declarations differ")
        self.constant_values = {name: value for name, (_, value) in before.items()}
        self.constant_pins = {name: pin(raw) for name, (raw, _) in before.items()}
        self.current_modules[self.CONSTANT_SOURCE] = pin(current_constants)
        for name in (*self.SOURCES, self.AUTHORITY):
            raw = selected.historical_source(name)
            target = self.root / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
            target.chmod(0o644)
            require(self.materialized.read(name) == raw, "complete historical Page module publication differs")
        from tools.hia_native_worker_source_authority import parse_native_source_authority
        require(len(parse_native_source_authority(self.materialized.read(self.AUTHORITY))) == 1934,
                "complete historical Worker authority domain differs")
        self.private_names = []
        for path in self.SOURCES:
            ordinary_name = path[:-3].replace("/", ".")
            private_name = "_hia_page_retained_" + self.root.name.replace("-", "_") + "_" + Path(path).stem
            module = ModuleType(private_name)
            module.__file__ = str(self.root / path)
            module.__package__ = "tools"
            module.__dict__["__builtins__"] = {**vars(builtins), "__import__": self._import}
            sys.modules[private_name] = module
            self.private_names.append(private_name)
            self.modules[ordinary_name] = module
            exec(compile(self.materialized.read(path), module.__file__, "exec"), module.__dict__)
        self.install = self.modules["tools.generate_hia_worker_install_recipes"]
        self.verify()

    def _import(self, name, globals=None, locals=None, fromlist=(), level=0):
        if level == 0 and name in self.modules:
            return self.modules[name]
        imported = builtins.__import__(name, globals, locals, fromlist, level)
        if level == 0 and name.startswith(("tools.", "hepta.")):
            module = sys.modules[name]
            path = Path(module.__file__).resolve(strict=True)
            require(path.is_relative_to(self.selected.root),
                    "Page model dependency selected another source root")
            source = path.relative_to(self.selected.root).as_posix()
            raw = self.selected.capture.read(source)
            self.current_modules[source] = pin(raw)
        return imported

    def worker_model(self, root, native_source_authority=None, *, protocol="03"):
        require(os.fspath(root) == str(self.selected.root),
                "historical Page model selected another physical current capture")
        authority = None
        if native_source_authority is not None:
            require(os.fspath(native_source_authority) == str(self.selected.root / self.AUTHORITY),
                    "historical Page model selected an undeclared authority")
            authority = self.root / self.AUTHORITY
        self.verify()
        result = self.modules["tools.hia_worker_protocol_model"].worker_model(
            self.historical_root, authority, protocol=protocol)
        self.verify()
        return result

    def verify(self):
        from tools import hia_worker_protocols as current
        from tools import generate_hia_worker_install_bind as binder
        require(current.PROTOCOLS == ("03",), "current Worker protocol retirement changed")
        require(all(getattr(binder, name) == value for name, value in self.constant_values.items()),
                "actual Page binder imported data changed")
        self.materialized.verify()
        self.selected.verify()
        for name, expected in self.current_modules.items():
            require(pin(self.selected.capture.read(name)) == expected,
                    "current Page model dependency changed")

    def observation(self):
        self.verify()
        return {"scope": "COMPLETE_RETAINED_WORKER_FUNCTIONS_FOR_PAGE_SOURCE_CONTROLS",
            "historical_commit": consumers.HISTORICAL_HEAD,
            "historical_tree": consumers.HISTORICAL_TREE,
            "complete_modules": {name: pin(self.materialized.read(name)) for name in self.SOURCES},
            "historical_authority": {"path": self.AUTHORITY,
                **pin(self.materialized.read(self.AUTHORITY)), "paths": 1934},
            "physical_current_dependencies": dict(sorted(self.current_modules.items())),
            "unchanged_complete_shared_sources": list(self.SHARED_SOURCES),
            "unchanged_binder_data_declarations": dict(self.constant_pins),
            "current_published_protocols": ["03"], "current_protocol_module_replaced": False,
            "historical_inputs_are_current_sources": False,
            "native_execution_claimed": False, "whole_native_delivery_qualified": False}


@contextmanager
def original_two_profile_inputs(root=ROOT):
    """Supply the unchanged two-protocol source assertion its exact two inputs."""
    selected = RetiredProfile(root)
    with TemporaryDirectory(prefix="hia-page-original-profiles-") as temporary:
        destination = Path(temporary).resolve(strict=True)
        materialized = Capture(destination)
        for name, raw in ((PROFILE, selected.raw), (CURRENT_PROFILE, selected.previous_current)):
            path = destination / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
            path.chmod(0o644)
            require(materialized.read(name) == raw,
                    "complete Page assertion input publication differs")
        selected.verify()
        try:
            yield destination, selected.observation()
        finally:
            materialized.verify()
            selected.verify()
