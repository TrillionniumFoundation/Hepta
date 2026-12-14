"""Explicit fresh fixture domains for keyword component qualification.

The retained profile captures complete historical source, never reference
results, verified programs, images or qualifications. Its private modules live
for one call. Core admission and VM execution are fresh current operations;
machine invocation, process ownership and artifact custody use the current
qualification transport. No canonical tools module or sys.path is replaced.
"""
from __future__ import annotations

import argparse
import builtins
from contextlib import contextmanager
import gzip
from hashlib import sha1, sha256
import importlib
import json
from pathlib import Path
import secrets
import sys
from types import FunctionType, ModuleType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.hia_selfhost_keyword_profiles import V1, GENERAL, PROFILES, select, V1_BASELINE_PATH
from tools.hia_selfhost_keyword_author import retained_baseline_bytes, retained_source_record

ARCHIVE = "tools/hia_selfhost_keyword_v1_reference_sources.json.gz"
ARCHIVE_SHA256 = "9234bdc94484d8145c19ca44bc7c3093a38d1babb1dde8d73721a78c9c9d7d6f"
RETAINED_COMMIT = "ca4f338b45fec53168f32181b95f82ca24041c8f"
_MODULES = (
    "generate_hia_selfhost", "hia_selfhost_batch", "hia_selfhost_bulk",
    "hia_selfhost_capacity", "hia_selfhost_cases", "hia_selfhost_cfg_worklist",
    "hia_selfhost_chain_cases", "hia_selfhost_chain_elf", "hia_selfhost_chain_flow_cases",
    "hia_selfhost_cli", "hia_selfhost_effects", "hia_selfhost_exports",
    "hia_selfhost_exports_cases", "hia_selfhost_keywords", "hia_selfhost_limits",
    "hia_selfhost_loans", "hia_selfhost_multi_results", "hia_selfhost_names",
    "hia_selfhost_owned_elf", "hia_selfhost_owned_elf_cases", "hia_selfhost_owned_flow_cases",
    "hia_selfhost_owner_results", "hia_selfhost_parameter_cases", "hia_selfhost_resources",
    "hia_selfhost_returned_loans", "hia_selfhost_scalar_casts", "hia_selfhost_select",
    "hia_selfhost_signed", "hia_selfhost_signed_cases", "hia_selfhost_tailcalls",
    "hia_selfhost_traps", "hia_selfhost_void_results", "qualify_hia_selfhost",
    "qualify_hia_selfhost_chain_elf", "qualify_hia_selfhost_chain_flow",
    "qualify_hia_selfhost_cli", "qualify_hia_selfhost_exports", "qualify_hia_selfhost_owned_elf",
)
_EXTERNAL_TOOLS = frozenset((
    "tools.hia_selfhost_contract", "tools.hia_selfhost_process_owner",
    "tools.hia_evidence_archive", "tools.hia_selfhost_native_observer",
    "tools.hia_selfhost_references",
))
_NATIVE_BRIDGES = ("compile_stage", "invoke", "observe_native_tool")
REQUEST_SCHEMA = "hepta.hia.keyword-family-phase-request.v2"


def _no_native_reference(*args, **kwargs):
    raise ValueError("independent retained reference cannot invoke a native bridge")


def _record():
    raw = (ROOT / ARCHIVE).read_bytes()
    if len(raw) != 137121 or sha256(raw).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("retained fixture source archive differs")
    expanded = gzip.decompress(raw)
    if len(expanded) != 587809:
        raise ValueError("retained fixture source extent differs")
    record = json.loads(expanded)
    if (set(record) != {"schema", "source_commit", "files", "native_executed",
                        "reference_results_retained", "qualification_transferred"}
            or record["schema"] != "hepta.hia.keyword-v1-reference-sources.v1"
            or record["source_commit"] != RETAINED_COMMIT
            or any(record[name] is not False for name in
                   ("native_executed", "reference_results_retained", "qualification_transferred"))
            or set(record["files"]) != {"tools/" + name + ".py" for name in _MODULES}):
        raise ValueError("retained fixture source inventory differs")
    for path, row in record["files"].items():
        if set(row) != {"module", "bytes", "sha256", "git_blob", "text"}:
            raise ValueError("retained source record has unknown fields")
        source = row["text"].encode("utf-8")
        if (row["module"] != path[:-3].replace("/", ".") or len(source) != row["bytes"]
                or sha256(source).hexdigest() != row["sha256"]
                or sha1(b"blob " + str(len(source)).encode() + b"\0" + source).hexdigest() != row["git_blob"]):
            raise ValueError("retained source record bytes differ: " + path)
    return raw, record


def _state(value, private_prefix, active=None):
    """Compare private loaded author data and code, never cache its results."""
    if active is None:
        active = set()
    if type(value) in (str, bytes, int, bool, float, type(None)):
        return (type(value).__name__, value)
    identity = id(value)
    if identity in active:
        return ("cycle", identity)
    active = active | {identity}
    if isinstance(value, FunctionType):
        return ("function", identity, value.__code__,
                _state(value.__defaults__, private_prefix, active),
                _state(value.__kwdefaults__, private_prefix, active),
                tuple(_state(cell.cell_contents, private_prefix, active) for cell in value.__closure__ or ()))
    if isinstance(value, (staticmethod, classmethod)):
        return (type(value).__name__, _state(value.__func__, private_prefix, active))
    if isinstance(value, property):
        return ("property", *(_state(fn, private_prefix, active) for fn in (value.fget, value.fset, value.fdel)))
    if isinstance(value, type) and value.__module__.startswith(private_prefix):
        return ("class", identity, value.__bases__,
                tuple((name, _state(item, private_prefix, active)) for name, item in vars(value).items()))
    if type(value) is dict:
        return ("dict", tuple((_state(k, private_prefix, active), _state(v, private_prefix, active))
                              for k, v in value.items()))
    if type(value) in (list, tuple):
        return (type(value).__name__, tuple(_state(v, private_prefix, active) for v in value))
    if type(value) in (set, frozenset):
        return (type(value).__name__, frozenset(_state(v, private_prefix, active) for v in value))
    return ("external", type(value), identity)


class _RetainedScope:
    """One explicit closed source namespace; no object escapes as authority."""
    def __init__(self, *, native=False):
        if type(native) is not bool:
            raise ValueError("fixture native transport must be explicit")
        self.raw, self.record = _record()
        self.baseline = retained_baseline_bytes()
        self.author = retained_source_record()
        self.native = native
        self.closed = False
        self.prefix = "_hepta_keyword_v1_" + secrets.token_hex(16)
        self.modules = {}
        self.package = ModuleType(self.prefix)
        self.package.__path__ = []
        self.tools = ModuleType(self.prefix + ".tools")
        self.tools.__path__ = []
        self.system = ModuleType(self.prefix + ".sys")
        self.system.__dict__.update(vars(sys))
        self.system.path = list(sys.path)
        self.current = importlib.import_module("tools.qualify_hia_selfhost")
        self.current_functions = {name: getattr(self.current, name)
                                  for name in (*_NATIVE_BRIDGES, "qualification_phase", "_phase_inputs")}
        self.current_states = {name: _state(fn, self.prefix) for name, fn in self.current_functions.items()}
        self.current_bytes = Path(self.current.__file__).read_bytes()
        self.original_import = builtins.__import__
        self.builtins = {**vars(builtins), "__import__": self._import}
        self.states = None
        sys.modules[self.prefix] = self.package
        sys.modules[self.tools.__name__] = self.tools
        try:
            for name in _MODULES:
                self._load("tools." + name)
            if self.module("tools.generate_hia_selfhost").source_program() != self.author["source_program"]:
                raise ValueError("complete retained author dependency closure differs")
            for name in sorted(_EXTERNAL_TOOLS):
                module = self.original_import(name, None, None, ("*",), 0)
                setattr(self.tools, name.split(".")[-1], module)
            self.states = {name: self._module_state(module) for name, module in self.modules.items()}
            self.import_state = _state(self.builtins, self.prefix)
            self.package_state = self._module_state(self.tools)
            self.private_sys_path = tuple(self.system.path)
            self.canonical_sys_path = tuple(sys.path)
            self.verify()
        except BaseException:
            self._discard()
            raise

    def _open(self):
        if self.closed:
            raise ValueError("retained source scope is closed")

    def _module_state(self, module):
        return tuple((name, _state(value, self.prefix)) for name, value in vars(module).items()
                     if name != "__builtins__")

    def _load(self, name):
        self._open()
        if name in self.modules:
            return self.modules[name]
        path = name.replace(".", "/") + ".py"
        if path not in self.record["files"]:
            raise ValueError("unknown retained tools source: " + name)
        row = self.record["files"][path]
        module = ModuleType(self.prefix + "." + name)
        # __file__ is the real, captured carrier. The original logical path
        # remains in the compile filename and receipt; it is not a claim that
        # the current same-named file contains the retained source.
        module.__file__ = str(ROOT / ARCHIVE)
        module.__package__ = self.tools.__name__
        module.__dict__["__builtins__"] = self.builtins
        self.modules[name] = module
        setattr(self.tools, name.split(".")[-1], module)
        sys.modules[module.__name__] = module
        exec(compile(row["text"], str(ROOT / ARCHIVE) + "#" + path, "exec", dont_inherit=True), vars(module))
        if name == "tools.qualify_hia_selfhost":
            expected = ROOT / "examples/hia_bootstrap/selfhost.hepta"
            if module.SOURCE != expected:
                raise ValueError("retained compiler source binding changed")
            module.SOURCE = ROOT / V1_BASELINE_PATH
            for symbol in _NATIVE_BRIDGES:
                setattr(module, symbol, self.current_functions[symbol] if self.native else _no_native_reference)
        return module

    def _import(self, name, globals=None, locals=None, fromlist=(), level=0):
        self._open()
        if level:
            raise ValueError("relative imports are outside the retained source inventory")
        if name == "sys":
            return self.system
        if name == "tools" or name.startswith("tools."):
            requested = ["tools." + item for item in fromlist] if name == "tools" else [name]
            for item in requested:
                if item in _EXTERNAL_TOOLS:
                    module = self.original_import(item, globals, locals, ("*",), 0)
                    setattr(self.tools, item.split(".")[-1], module)
                else:
                    module = self._load(item)
            return self.tools if name == "tools" or not fromlist else module
        return self.original_import(name, globals, locals, fromlist, level)

    def module(self, name):
        self._open()
        return self._load(name)

    def verify(self):
        self._open()
        if ((ROOT / ARCHIVE).read_bytes() != self.raw or retained_baseline_bytes() != self.baseline
                or retained_source_record() != self.author
                or Path(self.current.__file__).read_bytes() != self.current_bytes):
            raise ValueError("retained fixture or current native transport source changed")
        for name, function in self.current_functions.items():
            if (getattr(self.current, name) is not function
                    or _state(function, self.prefix) != self.current_states[name]):
                raise ValueError("current native transport function changed: " + name)
        if self.states is not None:
            if (self.import_state != _state(self.builtins, self.prefix)
                    or self.package_state != self._module_state(self.tools)
                    or tuple(self.system.path) != self.private_sys_path
                    or tuple(sys.path) != self.canonical_sys_path
                    or sys.modules.get(self.prefix) is not self.package
                    or sys.modules.get(self.tools.__name__) is not self.tools):
                raise ValueError("retained private import or package binding changed")
            if set(self.states) != set(self.modules):
                raise ValueError("retained loaded module inventory changed")
            for name, module in self.modules.items():
                if (module.__dict__.get("__builtins__") is not self.builtins
                        or self._module_state(module) != self.states[name]
                        or sys.modules.get(module.__name__) is not module):
                    raise ValueError("retained loaded author changed: " + name)

    def identity(self):
        self.verify()
        return {"profile": V1, "source_commit": RETAINED_COMMIT,
                "archive_path": ARCHIVE, "archive_sha256": ARCHIVE_SHA256,
                "source_files": {path: {k: row[k] for k in ("bytes", "sha256", "git_blob")}
                                 for path, row in self.record["files"].items()},
                "compiler_source_path": V1_BASELINE_PATH,
                "compiler_source_sha256": sha256(self.baseline).hexdigest(),
                "fresh_current_core_reference": True, "historical_vm_equivalence_claimed": False,
                "native_transport": "current" if self.native else "not permitted by native bridges",
                "native_transport_source_path": "tools/qualify_hia_selfhost.py",
                "native_transport_source_sha256": sha256(self.current_bytes).hexdigest(),
                "qualification_transferred": False}

    def phase_view(self):
        self.verify()
        original = self.current_functions["qualification_phase"]
        namespace = dict(original.__globals__)
        # The complete current phase still binds its actual canonical native
        # transport. Its family imports alone select complete retained bodies.
        phase_tools = ModuleType(self.prefix + ".phase_tools")
        phase_tools.__dict__.update(vars(self.tools))
        phase_tools.qualify_hia_selfhost = self.current
        def selected_import(name, globals=None, locals=None, fromlist=(), level=0):
            self._open()
            if level == 0 and name == "tools.qualify_hia_selfhost":
                return self.current if fromlist else phase_tools
            return self._import(name, globals, locals, fromlist, level)
        namespace["__builtins__"] = {**vars(builtins), "__import__": selected_import}
        namespace["qualify_elf_outputs"] = self.module("tools.qualify_hia_selfhost").qualify_elf_outputs
        view = FunctionType(original.__code__, namespace, original.__name__, original.__defaults__, original.__closure__)
        view.__kwdefaults__ = original.__kwdefaults__
        return view

    def _discard(self):
        for module in (*self.modules.values(), self.tools, self.package):
            if sys.modules.get(module.__name__) is module:
                del sys.modules[module.__name__]
        self.closed = True

    def close(self):
        try:
            self.verify()
        finally:
            self._discard()

    def __enter__(self):
        self.verify()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()


@contextmanager
def fixture_scope(profile=V1, *, native=False):
    select(profile)
    if profile == V1:
        with _RetainedScope(native=native) as scope:
            yield scope
    else:
        yield None


def reference(family, sample=None):
    from tools.hia_selfhost_references import BUILDERS
    if family not in BUILDERS or family == "names":
        raise ValueError("retained reference family requires an explicit selected entry")
    with _RetainedScope(native=False) as scope:
        module, symbol = BUILDERS[family]
        builder = getattr(scope.module(module), symbol)
        result = builder(sample) if family == "core" else builder()
        # Only serialized data crosses this source lifetime. Every next
        # reference process repeats its Core/VM observations from source.
        json.dumps(result, sort_keys=True)
        scope.verify()
        return result, scope.identity()


def _read_pin(pin):
    if type(pin) is not dict or set(pin) != {"path", "sha256"}:
        raise ValueError("keyword selected phase pin inventory differs")
    raw = Path(pin["path"]).read_bytes()
    if sha256(raw).hexdigest() != pin["sha256"]:
        raise ValueError("keyword selected phase pinned bytes differ")
    return raw


def qualification_phase(request_path, *, profile=V1):
    layout = select(profile)
    from tools import qualify_hia_selfhost as native
    from tools.build_hia_selfhost_keyword_bundle import inspect_bundle
    from tools.hia_selfhost_references import validate_envelope
    path = Path(request_path)
    raw = path.read_bytes()
    request = json.loads(raw)
    if (type(request) is not dict or set(request) != {
            "schema", "keyword_profile", "profile_identity", "phase", "component_images", "reference_envelope"}
            or request["schema"] != REQUEST_SCHEMA or request["keyword_profile"] != profile
            or request["profile_identity"] != layout.observer_identity):
        raise ValueError("keyword selected family request profile differs")
    phase = request["phase"]
    if (type(phase) is not dict or set(phase) != {
            "schema", "family", "compiler_label", "directory", "inputs", "source_manifest_sha256"}
            or phase["schema"] != "hepta.hia.selfhost-phase-request.v1"
            or phase["family"] not in set(native.QUALIFICATION_FAMILIES) - {"names", "elf", "cli"}
            or phase["compiler_label"] not in {"original", "modified"}
            or set(request["component_images"]) != set(layout.source_paths)):
        raise ValueError("keyword selected family input inventory differs")
    parts = {name: _read_pin(pin) for name, pin in request["component_images"].items()}
    bundle = _read_pin(phase["inputs"]["compiler"])
    inspect_bundle(bundle, parts["initializer"], parts["semantic"], profile=profile)
    expected_source = ROOT / layout.source_paths["semantic"]
    if (Path(phase["inputs"]["source"]["path"]).resolve() != expected_source.resolve()
            or _read_pin(phase["inputs"]["source"]) != expected_source.read_bytes()):
        raise ValueError("keyword selected family compiler source domain differs")
    envelope_raw = None
    if "reference" in phase["inputs"]:
        envelope_raw = _read_pin(request["reference_envelope"])
        envelope = json.loads(envelope_raw)
        reference_data = validate_envelope(envelope, phase["family"], phase["source_manifest_sha256"], profile)
        if json.loads(_read_pin(phase["inputs"]["reference"])) != reference_data:
            raise ValueError("keyword family reference profile or payload differs")
    elif request["reference_envelope"] is not None:
        raise ValueError("unexpected keyword family reference envelope")
    # Preserve the complete original phase admission and dispatch. Its six
    # fields are an exact nested value, serialized once to a new owned input;
    # both this wrapper and that original request remain retained evidence.
    projected = Path(phase["directory"]) / "selected-original-phase-request.json"
    projected_raw = (json.dumps(phase, sort_keys=True, indent=2) + "\n").encode()
    with projected.open("xb") as stream:
        stream.write(projected_raw)
    with fixture_scope(profile, native=True) as scope:
        function = scope.phase_view() if scope is not None else native.qualification_phase
        report = function(projected)
        fixture_identity = scope.identity() if scope is not None else None
    if path.read_bytes() != raw or projected.read_bytes() != projected_raw:
        raise ValueError("keyword selected phase request changed")
    for name, pin in request["component_images"].items():
        if _read_pin(pin) != parts[name]:
            raise ValueError("keyword selected component changed")
    if _read_pin(phase["inputs"]["compiler"]) != bundle:
        raise ValueError("keyword selected bundle changed")
    if envelope_raw is not None and _read_pin(request["reference_envelope"]) != envelope_raw:
        raise ValueError("keyword selected reference envelope changed")
    report.update({"keyword_profile": profile, "profile_identity": layout.observer_identity,
                   "selected_request_sha256": sha256(raw).hexdigest(),
                   "original_request_sha256": sha256(projected_raw).hexdigest(),
                   "retained_fixture_sources": fixture_identity})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, required=True)
    parser.add_argument("--phase-request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualification_phase(args.phase_request, profile=args.profile)
    with args.output.open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(json.dumps({"status": report["status"], "checks": len(report["checks"]), "profile": args.profile}))
    raise SystemExit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
