"""Complete fixed-data admission for separately registered source domains.

A public caller cannot supply a registry, expected pin, or Python adapter.
REGISTRY is populated only by a reviewed source successor. The data validators
are implemented independently of that future literal; absent binding refuses.
Historical reader programs run in explicit private namespaces on actual bytes.
"""
from __future__ import annotations

import ast
import base64
from copy import deepcopy
import gzip
from hashlib import sha256
import importlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import sys
from types import CodeType, FunctionType, MappingProxyType, ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_composition_ordinary_binding.py"
SOURCE_PROFILE = "native-current-composition-1913-v1"
INPUT_PROFILE = "current-composition-1913-post-release-and-publication-v1"
CURRENT_SOURCE_PROFILE = "native-current-composition-1923-v1"
CURRENT_INPUT_PROFILE = "current-composition-1923-post-release-and-publication-v1"
SOURCE_DOMAINS = MappingProxyType({
    "native-current-composition-1913-v1": (
        "current-composition-1913-post-release-and-publication-v1", 1913, 1912,
        114992, "0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924"),
    "native-current-composition-1923-v1": (
        "current-composition-1923-post-release-and-publication-v1", 1923, 1922,
        115699, "2469ad538c9f9f981e0dd2521fc2b37693f9d342cb49fe9542f9bde96d56659f"),
})
SCHEMA = "hepta.hia.current-composition-ordinary-binding.v1"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
AUTHORITY_PIN = {"bytes": 114992,
    "sha256": "0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924"}
REPLAY = "tools/hia_current_constructor_component_replay.py"
REPLAY_PIN = {"bytes": 57887,
    "sha256": "a3f98b0b68fb784be478a448299b688d65d42c4272150057c2d98c37c38298d2"}
REGISTRY = MappingProxyType({SOURCE_PROFILE: None, CURRENT_SOURCE_PROFILE: None})
EXECUTED_SOURCE = Path(__file__).read_bytes()
VALIDATOR_MODULE = "tools.hia_release_contract"
VALIDATOR_ENTRY = "validate_release_contract"
FACTORY_MODULE = "tools.hia_current_composition_ordinary_views"
FACTORY_ENTRY = "selected_namespace"
FACTORY_PATH = FACTORY_MODULE.replace(".", "/") + ".py"
PHYSICAL_MODULE = "tools/hia_current_constructor_physical_evidence.py"
PHYSICAL_MODULE_PIN = {"bytes": 7259,
    "sha256": "1e7887dac2c2b782995fe82f6a617db34fe3dcaf1bd2b1a3d87621408bf58c63"}
PHYSICAL_MANIFEST = "docs/hia_current_composition_ordinary_evidence/physical-manifest.json"
PHYSICAL_REPORT = "docs/hia_current_composition_ordinary_evidence/physical-components.json.gz"
INPUT_NAMES = ("compiler", "source_builder", "post_release_report",
               "publication_report", "cold_report")
FALSE_CLAIMS = ("whole_native_delivery_qualified", "ordinary_qualified",
                "production_activated", "historical_qualification_transferred")
FILE_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
               "st_size", "st_mtime_ns", "st_ctime_ns")
COLD_CHECKS = frozenset((
    "export_manifest_matches_qualification", "native_hia_toolchain_only",
    "nested_full_qualification_pass", "nested_process_exit_zero", "no_ancestor_git_identity",
    "no_bytecode_cache_created", "fresh_home_and_tmp", "no_inherited_target_or_successor_images",
    "origin_hashes_preserved", "owned_process_tree_cleanup_confirmed",
    "source_export_hashes_preserved", "all_independent_references_before_B0",
    "lossless_phase_archives_verified", "all_19_families_both_compilers"))
RETAINED_FUNCTIONS = ("_check_unified_inputs", "_check_supplier_phases", "check_provenance")


class BindingRefused(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise BindingRefused("current1913 binding: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def digest(value, width=64):
    require(type(value) is str and len(value) == width
            and all(c in "0123456789abcdef" for c in value), "invalid lowercase digest")
    return value


def positive(value):
    require(type(value) is int and 0 < value <= (1 << 30), "invalid bounded byte/count value")
    return value


def checked_pin(value):
    require(type(value) is dict and set(value) == {"bytes", "sha256"}, "closed complete byte pin required")
    require(type(value["bytes"]) is int and 0 <= value["bytes"] <= (1 << 30),
            "bounded byte size must be an integer, not a count or Boolean")
    digest(value["sha256"])
    return value


def path_name(value):
    require(type(value) is str and value and "\\" not in value and "\x00" not in value,
            "canonical source path required")
    path = PurePosixPath(value)
    require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == value,
            "canonical relative source path required")
    return value


def _pairs(rows):
    value = {}
    for key, item in rows:
        require(type(key) is str and key not in value, "duplicate JSON key")
        value[key] = item
    return value


def _constant(value):
    raise BindingRefused("current1913 binding: nonfinite JSON number")


def document(raw):
    require(type(raw) is bytes, "complete immutable JSON buffer required")
    return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_constant)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def _keys(value, expected, message):
    require(type(value) is dict and set(value) == set(expected), message)


def profile_domain(profile):
    """Select a complete source-fixed domain, never caller-supplied counts."""
    declarations = [node for node in ast.parse(EXECUTED_SOURCE).body
                    if isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == "SOURCE_DOMAINS"]
    require(len(declarations) == 1, "executing source domain declaration differs")
    node = declarations[0].value
    require(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "MappingProxyType" and len(node.args) == 1
            and not node.keywords and isinstance(node.args[0], ast.Dict),
            "executing source domain wrapper differs")
    literal = ast.literal_eval(node.args[0])
    require(type(SOURCE_DOMAINS) is MappingProxyType and SOURCE_DOMAINS == literal,
            "loaded source domains differ from the executing source literal")
    require(type(profile) is str and profile in literal, "unknown source profile")
    selected = literal[profile]
    require(type(selected) is tuple and len(selected) == 5
            and type(selected[0]) is str
            and all(type(value) is int for value in selected[1:4])
            and selected[1] == selected[2] + 1, "closed source domain differs")
    positive(selected[1]); positive(selected[2]); positive(selected[3]); digest(selected[4])
    return selected


def authority_pin(profile):
    selected = profile_domain(profile)
    return {"bytes": selected[3], "sha256": selected[4]}


def registry(profile):
    profile_domain(profile)
    declarations = [node for node in ast.parse(EXECUTED_SOURCE).body
                    if isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == "REGISTRY"]
    require(len(declarations) == 1, "executing source registry declaration differs")
    node = declarations[0].value
    require(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "MappingProxyType" and len(node.args) == 1
            and not node.keywords and isinstance(node.args[0], ast.Dict),
            "executing source registry wrapper differs")
    table = node.args[0]
    names = {"SOURCE_PROFILE": "native-current-composition-1913-v1",
             "CURRENT_SOURCE_PROFILE": "native-current-composition-1923-v1"}
    require(SOURCE_PROFILE == names["SOURCE_PROFILE"]
            and CURRENT_SOURCE_PROFILE == names["CURRENT_SOURCE_PROFILE"]
            and len(table.keys) == len(table.values) == len(names)
            and all(isinstance(key, ast.Name) and key.id in names for key in table.keys)
            and {key.id for key in table.keys} == set(names),
            "executing source registry profile differs")
    literal = {names[key.id]: ast.literal_eval(value)
               for key, value in zip(table.keys, table.values, strict=True)}
    require(type(REGISTRY) is MappingProxyType and REGISTRY == literal,
            "loaded registry differs from its executing source literal")
    value = REGISTRY[profile]
    require(value is not None, "fixed registry is UNBOUND; original source/supplier data are required")
    # Registry data is a fixed literal in reviewed source, never a caller argument.
    raw, expected = value
    require(type(raw) is bytes and pin(raw) == checked_pin(expected), "fixed registry bytes differ")
    selected = document(raw)
    require(canonical(selected) == raw, "canonical complete registry required")
    validate_registry(selected)
    return selected


def validate_registry(value):
    _keys(value, ("schema", "source_profile", "input_profile", "supplier", "source",
                  "locations", "relations", "physical", "adapters", "views", "claims"),
          "closed registry fields required")
    profile = value["source_profile"]
    input_profile, native_count, cold_count, _, _ = profile_domain(profile)
    expected_authority = authority_pin(profile)
    require(value["schema"] == SCHEMA and value["input_profile"] == input_profile,
            "cross-profile registry")
    _keys(value["claims"], FALSE_CLAIMS, "closed false-claim set required")
    require(all(value["claims"][name] is False for name in FALSE_CLAIMS), "registry cannot grant a qualification")
    selected = value["supplier"]
    _keys(selected, ("profile", "source", "inputs", "native_sources", "cold_sources",
                     "whole_source_files", "source_profile", "package_members",
                     "post_schema", "publication_schema"), "closed supplier descriptor required")
    require(selected["profile"] == input_profile and selected["source_profile"] == profile
            and type(selected["native_sources"]) is int and selected["native_sources"] == native_count
            and type(selected["cold_sources"]) is int and selected["cold_sources"] == cold_count,
            "exact selected supplier domain required")
    _keys(selected["source"], ("commit", "tree"), "supplier source identity required")
    for raw in selected["source"].values():
        digest(raw, 40)
    for key in ("whole_source_files", "package_members"):
        positive(selected[key])
    _keys(selected["inputs"], INPUT_NAMES, "all five original supplier buffers required")
    for expected in selected["inputs"].values():
        checked_pin(expected)
    _keys(value["locations"], INPUT_NAMES, "five original supplier locators required")
    for location in value["locations"].values():
        require(type(location) is str and location.startswith("/")
                and str(Path(location)) == location and ".." not in Path(location).parts,
                "supplier locator must be an exact absolute path")
    require(len(set(value["locations"].values())) == 5, "supplier input locators overlap")
    require(selected["post_schema"] == "hepta.hia.current-native-production-chain.v1"
            and type(selected["publication_schema"]) is str and selected["publication_schema"],
            "closed actual report schemas required")
    source = value["source"]
    _keys(source, ("authority", "contract", "native_files", "host_inputs"), "closed source descriptor required")
    require(source["authority"] == expected_authority, "complete selected authority differs")
    checked_pin(source["contract"])
    require(type(source["native_files"]) is dict and len(source["native_files"]) == native_count
            and CONTRACT in source["native_files"] and AUTHORITY in source["native_files"]
            and source["native_files"][AUTHORITY] == expected_authority
            and source["native_files"][CONTRACT] == source["contract"],
            "complete current native source pins required")
    for name, expected in source["native_files"].items():
        path_name(name)
        checked_pin(expected)
    require(type(source["host_inputs"]) is dict and REPLAY in source["host_inputs"]
            and source["host_inputs"][REPLAY] == REPLAY_PIN,
            "complete original supplier reader must be captured")
    require({"tools/hia_release_contract.py", FACTORY_PATH,
             "tools/hia_current_constructor_release_binding.py",
             "tools/hia_current_prepare_c6_source_generation.py",
             "tools/hia_current_prepare_c6_source_generation_binding.py", PHYSICAL_MODULE,
             "tools/build_hia_current_publication_root.py",
             "tools/build_hia_current_prepare_products.py",
             "tools/build_hia_current_generation_depots.py",
             "tools/hia_native_cold_chain.py", "tools/hia_native_final_proof_consumer_prepare.py",
             "tools/verify_hia_current_constructor_components.py"}
            <= set(source["host_inputs"]), "actual validator, factory and both entries must be captured")
    for name, expected in source["host_inputs"].items():
        path_name(name)
        checked_pin(expected)
    require(not (set(source["host_inputs"]) & set(source["native_files"])),
            "host and native input declarations overlap")
    require(type(value["relations"]) is dict, "explicit complete source relations required")
    for name, relation in value["relations"].items():
        path_name(name)
        require(name in source["native_files"] or name in source["host_inputs"], "relation lacks actual source custody")
        _keys(relation, ("before", "after", "before_base64", "edits"), "closed reversible source relation required")
        checked_pin(relation["before"]); checked_pin(relation["after"])
        require(relation["after"] == source["native_files"].get(name, source["host_inputs"].get(name)),
                "relation after pin is not the actual source pin")
        require(type(relation["before_base64"]) is str and type(relation["edits"]) is list,
                "full predecessor bytes and ordered edits required")
        before = base64.b64decode(relation["before_base64"], validate=True)
        require(pin(before) == relation["before"], "complete predecessor bytes differ")
        replay_relation(before, relation)
    _keys(value["physical"], ("retained_comparison", "current_record"),
          "separate historical comparison and current physical records required")
    for name, item in value["physical"].items():
        if name == "current_record" and item is None:
            continue
        _keys(item, ("path", "pin"), "closed physical record locator required")
        path_name(item["path"]); checked_pin(item["pin"])
        require(item["path"] in source["host_inputs"]
                and source["host_inputs"][item["path"]] == item["pin"],
                "physical record lacks full current input custody")
    _keys(value["adapters"], ("component", "ordinary"), "both closed adapter selections required")
    for operation, adapter in value["adapters"].items():
        validate_adapter_descriptor(operation, adapter)
        path = adapter["module"].replace(".", "/") + ".py"
        require(source["host_inputs"][path] == adapter["source"]
                and source["host_inputs"][FACTORY_PATH] == adapter["factory"]["source"],
                "selected adapter/factory source is not captured")
    view = value["views"]
    _keys(view, ("constructor_table_stage36", "root_graph", "products", "normal_generation"),
          "complete fixed ordinary view inputs required")
    checked_pin(view["constructor_table_stage36"]); checked_pin(view["root_graph"])
    _keys(view["products"], ("hia-generation-prepare.so", "hia-generation-sidecar-component.so",
                            "hia-generation-component-root.so"), "original three products required")
    for item in view["products"].values():
        checked_pin(item)
    normal = view["normal_generation"]
    _keys(normal, ("report", "manifest", "binary_manifest", "base_commit"),
          "complete normal generation custody required")
    digest(normal["base_commit"], 40)
    for key in ("report", "manifest", "binary_manifest"):
        _keys(normal[key], ("path", "pin"), "fixed normal-generation input required")
        name = path_name(normal[key]["path"])
        expected = checked_pin(normal[key]["pin"])
        require(source["host_inputs"].get(name) == expected,
                "normal-generation evidence lacks complete source custody")
    return True


def replay_relation(before, relation):
    require(type(before) is bytes and pin(before) == relation["before"], "source relation predecessor differs")
    chunks, cursor, inverse_rows = [], 0, []
    for edit in relation["edits"]:
        _keys(edit, ("offset", "old_base64", "new_base64"), "closed ordered byte edit required")
        offset = edit["offset"]
        require(type(offset) is int and cursor <= offset <= len(before), "overlapping or invalid edit offset")
        old = base64.b64decode(edit["old_base64"], validate=True)
        new = base64.b64decode(edit["new_base64"], validate=True)
        require(old and old != new and before[offset:offset + len(old)] == old,
                "complete byte-edit preimage differs")
        chunks.extend((before[cursor:offset], new))
        inverse_rows.append((sum(map(len, chunks)) - len(new), new, old))
        cursor = offset + len(old)
    after = b"".join((*chunks, before[cursor:]))
    require(pin(after) == relation["after"], "complete source forward replay differs")
    restored = after
    for offset, current, previous in reversed(inverse_rows):
        require(restored[offset:offset + len(current)] == current, "complete inverse edit differs")
        restored = restored[:offset] + previous + restored[offset + len(current):]
    require(restored == before, "full source relation inverse differs")
    return after


class Capture:
    """Actual source and five explicit external inputs; no historical callback."""
    def __init__(self, root, source_pins, external_pins):
        given = Path(root)
        self.root = given.resolve(strict=True)
        require(given.is_absolute() and str(given) == str(self.root),
                "source root must be its canonical absolute locator")
        require(type(source_pins) is dict and type(external_pins) is dict, "closed capture inventories required")
        self.expected = {}
        for name, expected in source_pins.items():
            self.expected[self.root / path_name(name)] = deepcopy(checked_pin(expected))
        for path, expected in external_pins.items():
            path = Path(path)
            require(path.is_absolute() and ".." not in path.parts and path not in self.expected,
                    "external supplier locator differs")
            self.expected[path] = deepcopy(checked_pin(expected))
        self.rows = {}
        self.closed = False

    @staticmethod
    def _read(path, expected):
        # Walk every component from / using no-follow directory descriptors.
        path = Path(path)
        require(path.is_absolute() and ".." not in path.parts, "absolute canonical capture path required")
        fds = []
        try:
            parent = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            fds.append(parent)
            dirs = []
            for part in path.parts[1:-1]:
                parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                                 dir_fd=parent)
                fds.append(parent)
                item = os.fstat(parent)
                dirs.append((item.st_dev, item.st_ino, item.st_mode, item.st_uid, item.st_gid))
            fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
            fds.append(fd)
            first = os.fstat(fd)
            require(stat.S_ISREG(first.st_mode) and first.st_nlink == 1
                    and first.st_size == expected["bytes"], "source/supplier file identity differs")
            data, offset = [], 0
            while offset < first.st_size:
                block = os.pread(fd, min(1 << 20, first.st_size - offset), offset)
                require(block, "short complete source read")
                data.append(block); offset += len(block)
            raw = b"".join(data)
            stamp = tuple(getattr(first, key) for key in FILE_FIELDS)
            require(tuple(getattr(os.fstat(fd), key) for key in FILE_FIELDS) == stamp
                    and tuple(getattr(os.stat(path.name, dir_fd=parent, follow_symlinks=False), key)
                              for key in FILE_FIELDS) == stamp and pin(raw) == expected,
                    "complete source/supplier changed while captured")
            return raw, stamp, tuple(dirs)
        finally:
            for fd in reversed(fds):
                os.close(fd)

    def read(self, path):
        require(not self.closed, "capture is closed")
        path = Path(path)
        if not path.is_absolute():
            path = self.root / path_name(path.as_posix())
        require(path in self.expected, "undeclared physical input")
        row = self._read(path, self.expected[path])
        require(self.rows.setdefault(path, row) == row, "actual physical input changed")
        return row[0]

    def verify(self):
        require(not self.closed, "capture is closed")
        for path, before in tuple(self.rows.items()):
            require(self._read(path, self.expected[path]) == before, "terminal physical input changed")
        return True

    def capture_all(self):
        for path in self.expected:
            self.read(path)
        return True

    def close(self):
        try:
            return self.verify()
        finally:
            self.closed = True


def current_native_map(capture, source, code, *, profile=SOURCE_PROFILE):
    _, native_count, cold_count, _, _ = profile_domain(profile)
    authority_raw = capture.read(AUTHORITY)
    require(pin(authority_raw) == authority_pin(profile), "actual authority differs")
    authority = document(authority_raw)
    _keys(authority, ("schema", "paths"), "closed native authority required")
    names = authority["paths"]
    require(type(names) is list and len(names) == len(set(names)) == native_count
            and set(names) == set(source["native_files"]), "complete native membership differs")
    contract_raw = capture.read(CONTRACT)
    normal_validator = code.function(VALIDATOR_MODULE, VALIDATOR_ENTRY)
    require(normal_validator.__defaults__ == (capture.root,)
            and normal_validator.__kwdefaults__ is None,
            "the original validator defaults differ")
    contract = normal_validator(capture.root)
    code.verify()
    domain = code.function(VALIDATOR_MODULE, "source_domain")
    require(domain(contract) == "native" and document(contract_raw) == contract
            and pin(contract_raw) == source["contract"],
            "normal release validator does not describe actual current bytes")
    files = contract["source_identity"]["files"]
    require(type(files) is dict and len(files) == cold_count and CONTRACT not in files
            and set(names) == set(files) | {CONTRACT}, "exact cold/authority distinction differs")
    actual = {name: pin(capture.read(name))["sha256"] for name in names}
    require({name: digest for name, digest in actual.items() if name != CONTRACT} == files
            and actual[CONTRACT] == source["contract"]["sha256"],
            "complete current native source map differs from actual contract")
    require(capture.read(AUTHORITY) == authority_raw and capture.read(CONTRACT) == contract_raw,
            "authority or contract changed after source validation")
    return actual, contract


def selected_supplier(selected):
    input_profile = profile_domain(selected["source_profile"])[0]
    require(selected["profile"] == input_profile, "cross-profile supplier selection")
    frozen = canonical(selected)
    def obtain(profile):
        require(type(profile) is str and profile == input_profile, "unknown supplier profile")
        require(canonical(selected) == frozen, "fixed supplier changed during admission")
        return deepcopy(selected)
    return obtain


def _code_index(code):
    result = {}
    pending = [code]
    while pending:
        current = pending.pop()
        result.setdefault(current.co_qualname, []).append(current)
        pending.extend(item for item in current.co_consts if type(item) is CodeType)
    return result


def _value_state(value, seen=None):
    """Snapshot live author state; no native/source qualification is cached."""
    if seen is None:
        seen = set()
    kind = type(value)
    if kind in (type(None), bool, int, str, bytes):
        return kind, value
    identity = id(value)
    if identity in seen:
        return "cycle", value
    seen.add(identity)
    if kind in (tuple, list):
        return kind, tuple(_value_state(item, seen) for item in value)
    if kind is dict:
        return kind, tuple((_value_state(key, seen), _value_state(item, seen))
                           for key, item in value.items())
    if kind is FunctionType:
        return (kind, value, value.__code__, value.__globals__,
                _value_state(value.__defaults__, seen), _value_state(value.__kwdefaults__, seen),
                None if value.__closure__ is None else tuple(
                    _value_state(cell.cell_contents, seen) for cell in value.__closure__))
    if kind is SimpleNamespace:
        return kind, value, _value_state(vars(value), seen)
    if kind is type:
        return kind, value, value.__mro__, _value_state(dict(vars(value)), seen)
    if kind in (staticmethod, classmethod):
        return kind, value, _value_state(value.__func__, seen)
    if kind is property:
        return kind, value, tuple(_value_state(item, seen)
                                 for item in (value.fget, value.fset, value.fdel))
    # Opaque modules/types/descriptors remain strong identities. Their selected
    # Python definitions are separately matched against complete captured source.
    return "identity", value


class CodeCustody:
    """Canonical loaded functions whose complete code comes from captured files."""
    def __init__(self, capture):
        require(type(capture) is Capture and not capture.closed, "actual capture owner required")
        self.capture = capture
        self.modules = {}
        self.functions = {}
        self.classes = {}
        self.data = {}

    def module(self, name):
        require(type(name) is str and (name.startswith("tools.") or name.startswith("hepta."))
                and all(part.isidentifier() for part in name.split(".")),
                "only declared project module names are allowed")
        path = name.replace(".", "/") + ".py"
        raw = self.capture.read(path)
        module = importlib.import_module(name)
        require(type(module) is ModuleType and sys.modules.get(name) is module
                and module.__name__ == name
                and Path(module.__file__).absolute() == self.capture.root / path,
                "canonical loaded module locator or identity differs")
        require(not hasattr(module, "EXECUTED_SOURCE") or module.EXECUTED_SOURCE == raw,
                "loaded module captured another executing source")
        compiled = compile(raw, str(module.__file__), "exec", dont_inherit=True,
                           optimize=sys.flags.optimize)
        state = (module, raw, _code_index(compiled))
        prior = self.modules.setdefault(name, state)
        require(prior[0] is module and prior[1] == raw, "canonical module was replaced")
        return module, prior[2]

    def function(self, module_name, name):
        module, codes = self.module(module_name)
        require(type(name) is str and name.isidentifier(), "top-level function required")
        value = vars(module).get(name)
        require(type(value) is FunctionType and value.__module__ == module_name
                and value.__qualname__ == name and value.__globals__ is vars(module)
                and value.__closure__ is None and len(codes.get(name, ())) == 1
                and value.__code__ == codes[name][0],
                "complete canonical function code or namespace differs")
        identity = (value, value.__code__, value.__defaults__, value.__kwdefaults__,
                    _value_state(value.__defaults__), _value_state(value.__kwdefaults__))
        old = self.functions.setdefault((module_name, name), identity)
        require(all(old[index] is identity[index] for index in range(4))
                and old[4:] == identity[4:], "loaded function/defaults changed")
        return value

    def declarations(self, module_name):
        """Check every complete factory function and class method before use."""
        require(module_name == FACTORY_MODULE, "only the fixed namespace factory uses this declaration set")
        module, codes = self.module(module_name)
        raw = self.modules[module_name][1]
        values = {"ROOT": self.capture.root, "EXECUTED_SOURCE": raw}
        def literal_data(node):
            if isinstance(node, ast.Name):
                require(node.id in values, "undeclared factory data reference")
                return values[node.id]
            if isinstance(node, ast.Constant):
                return ast.literal_eval(node)
            if isinstance(node, (ast.Tuple, ast.List)):
                selected = [literal_data(item) for item in node.elts]
                return tuple(selected) if isinstance(node, ast.Tuple) else selected
            if isinstance(node, ast.Dict):
                keys = [literal_data(item) for item in node.keys]
                require(len(set(keys)) == len(keys), "duplicate factory data key")
                return dict(zip(keys, (literal_data(item) for item in node.values), strict=True))
            require(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "frozenset" and len(node.args) == 1 and not node.keywords,
                    "factory data must be a closed literal declaration")
            return frozenset(literal_data(node.args[0]))
        imports = {"ast": ast, "deepcopy": deepcopy, "Path": Path, "sys": sys,
                   "CodeType": CodeType, "FunctionType": FunctionType,
                   "SimpleNamespace": SimpleNamespace, "admission": sys.modules[__name__],
                   "require": require, "pin": pin}
        require(all(vars(module).get(name) is value for name, value in imports.items()),
                "complete factory import bindings differ")
        for node in ast.parse(raw).body:
            if not isinstance(node, ast.Assign):
                continue
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple):
                require(ast.dump(node.targets[0]) == ast.dump(ast.parse("require, pin = None").body[0].targets[0]),
                        "undeclared factory binding tuple")
                continue
            require(len(node.targets) == 1 and isinstance(node.targets[0], ast.Name),
                    "single factory data declaration required")
            name = node.targets[0].id
            expected = values[name] if name in ("ROOT", "EXECUTED_SOURCE") else literal_data(node.value)
            actual = vars(module).get(name)
            require(type(actual) is type(expected) and actual == expected,
                    "loaded factory data differs from complete source: " + name)
            values[name] = expected
        snapshot = {name: _value_state(vars(module)[name]) for name in values}
        prior_data = self.data.setdefault(module_name, (tuple(values), snapshot, imports))
        require(prior_data[0] == tuple(values) and prior_data[1] == snapshot,
                "complete factory data changed")
        def defaults(node, function):
            def literal(value):
                if isinstance(value, ast.Name) and value.id == "ROOT":
                    return self.capture.root
                return ast.literal_eval(value)
            expected = tuple(literal(item) for item in node.args.defaults) or None
            kw = {item.arg: literal(value) for item, value in
                  zip(node.args.kwonlyargs, node.args.kw_defaults, strict=True) if value is not None} or None
            require(function.__defaults__ == expected and function.__kwdefaults__ == kw,
                    "complete factory defaults do not match its captured declarations")
        for node in ast.parse(raw).body:
            if isinstance(node, ast.FunctionDef):
                defaults(node, self.function(module_name, node.name))
            elif isinstance(node, ast.ClassDef):
                cls = vars(module).get(node.name)
                require(type(cls) is type and cls.__module__ == module_name
                        and cls.__qualname__ == node.name, "complete factory class identity differs")
                for item in node.body:
                    if not isinstance(item, ast.FunctionDef):
                        continue
                    value = vars(cls).get(item.name)
                    if type(value) in (staticmethod, classmethod):
                        value = value.__func__
                    qualified = node.name + "." + item.name
                    require(type(value) is FunctionType and value.__globals__ is vars(module)
                            and value.__qualname__ == qualified and len(codes.get(qualified, ())) == 1
                            and value.__code__ == codes[qualified][0],
                            "complete factory method code/globals differs: " + qualified)
                    defaults(item, value)
                state = _value_state(cls)
                key = (module_name, node.name)
                before = self.classes.setdefault(key, (cls, state))
                require(before[0] is cls and before[1] == state, "loaded factory class changed")
        return True

    def verify(self):
        for name, (module, raw, _) in tuple(self.modules.items()):
            require(sys.modules.get(name) is module and self.capture.read(
                    name.replace(".", "/") + ".py") == raw,
                    "terminal loaded module/source differs")
        for (module_name, name), old in tuple(self.functions.items()):
            actual = self.function(module_name, name)
            require(actual is old[0], "terminal canonical function differs")
        for (module_name, name), (cls, before) in tuple(self.classes.items()):
            require(vars(self.modules[module_name][0]).get(name) is cls and _value_state(cls) == before,
                    "terminal complete factory class changed")
        for module_name, (names, before, imports) in tuple(self.data.items()):
            namespace = vars(self.modules[module_name][0])
            require(all(namespace.get(name) is value for name, value in imports.items())
                    and {name: _value_state(namespace.get(name)) for name in names} == before,
                    "terminal complete factory data or imports changed")
        return True


def retained_programs(raw, namespace):
    require(pin(raw) == REPLAY_PIN, "complete original supplier program differs")
    tree = ast.parse(raw)
    definitions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    require(all(name in definitions for name in RETAINED_FUNCTIONS), "complete retained definitions missing")
    module = compile(raw, "<captured-current1913-retained-supplier>", "exec", dont_inherit=True)
    code = {item.co_name: item for item in module.co_consts if type(item) is CodeType}
    scope = dict(namespace)
    for name in RETAINED_FUNCTIONS:
        require(name in code and not code[name].co_freevars, "retained function closure differs")
        function = FunctionType(code[name], scope, name)
        if name == "check_provenance":
            function.__kwdefaults__ = {"native_contract": None}
        scope[name] = function
    return scope


def admit_supplier(binding, args, capture, code):
    """Run complete original 1889 full-chain predicates with an explicit new subject."""
    validate_registry(binding)
    profile = binding["source_profile"]
    input_profile, native_count, cold_count, _, _ = profile_domain(profile)
    expected_authority = authority_pin(profile)
    require(getattr(args, "native_input_profile", None) == input_profile, "wrong supplier input selection")
    selected = deepcopy(binding["supplier"])
    source = deepcopy(binding["source"])
    before = canonical(binding)
    native, contract = current_native_map(capture, source, code, profile=profile)
    check_normal_generation(binding, capture, native)
    for name, relation in binding["relations"].items():
        raw = capture.read(name)
        old = base64.b64decode(relation["before_base64"], validate=True)
        require(replay_relation(old, relation) == raw, "physical source is not the complete relation successor")
    def native_map(read):
        # The original checker supplies its actual Capture-based reader.
        require(all(pin(read(name)) == expected for name, expected in source["native_files"].items()),
                "retained checker callback differs from complete actual current source")
        require(pin(read(AUTHORITY)) == expected_authority, "retained checker authority callback differs")
        return dict(native), deepcopy(contract)
    scope = retained_programs(capture.read(REPLAY), {
        "__builtins__": __builtins__, "Path": Path, "ROOT": capture.root,
        "json": SimpleNamespace(loads=document), "pin": pin, "require": require,
        "UNIFIED_INPUT_PROFILE": input_profile, "COLD_CHECKS": COLD_CHECKS,
        "_supplier_profile": selected_supplier(selected),
        "generation": SimpleNamespace(unified_native_source_map=native_map)})
    failure = None
    try:
        result = scope["_check_unified_inputs"](args, capture.read, pin)
        scope["check_provenance"](result[3], result[2], native_contract={
            "authority_paths": native_count, "source_files": cold_count, "source_profile": profile,
            "normal_source_domain_check_passed": True})
        require(canonical(binding) == before, "registry changed during complete supplier admission")
        return result
    except BaseException as error:
        failure = error
        raise
    finally:
        try:
            capture.verify()
            code.verify()
        except BaseException as error:
            if failure is None:
                raise
            failure.add_note("current1913 supplier postflight failed: " + repr(error))


def check_normal_generation(binding, capture, native):
    """Consume actual normal preparation, separately from a qualification."""
    profile = binding["source_profile"]
    native_count = profile_domain(profile)[1]
    selected = binding["views"]["normal_generation"]
    raw = capture.read(selected["report"]["path"])
    manifest_raw = capture.read(selected["manifest"]["path"])
    binary_raw = capture.read(selected["binary_manifest"]["path"])
    require(pin(raw) == selected["report"]["pin"]
            and pin(manifest_raw) == selected["manifest"]["pin"]
            and pin(binary_raw) == selected["binary_manifest"]["pin"],
            "complete original normal-preparation bytes differ")
    record, manifest = document(raw), document(manifest_raw)
    require(record["schema"] == "hepta.hia.current-native-source-preparation.v1"
            and record["passed"] is True and record["development_authoring"] is True
            and record["base_commit"] == selected["base_commit"]
            and record["source_count"] == native_count
            and record["source_manifest"] == pin(binary_raw)
            and record["source_authority"] == authority_pin(profile)
            and record["native_contract"] == binding["source"]["contract"]
            and record["ndu_construction_profile"] == "current-composition-ndu-v1"
            and record["source_phase_recipe_profile"] == "current-source-length-frame-v1"
            and record["qualification_factory_profile"] == "current-word-factory-v1"
            and record["whole_cold_qualified"] is False
            and record["whole_native_delivery_qualified"] is False,
            "normal-preparation source/profile/scope differs")
    require(manifest == native and len(native) == native_count,
            "complete normal-preparation native manifest differs")
    files = binding["source"]["native_files"]
    require(set(files) == set(native)
            and all(files[name]["sha256"] == digest for name, digest in native.items()),
            "normal-preparation source pins differ from the actual native map")
    expected_binary = b"HIASXM01" + struct.pack("<3Q", len(native), 1, 0) + b"".join(
        struct.pack("<2Q", len(name.encode("ascii")), files[name]["bytes"]) +
        bytes.fromhex(digest) + name.encode("ascii") for name, digest in sorted(native.items()))
    require(binary_raw == expected_binary
            and record["source_bytes"] == sum(files[name]["bytes"] for name in native),
            "complete normal-preparation binary manifest differs")
    labels = ("release-source-dependencies", "release-stage-recipes", "worker-native-authority",
        "source-qualification-phases", "native-contract-producer", "worker-native-authority-check",
        "source_release_cold_admit-check", "cold_report_admit-check", "release-stage-recipes-check",
        "source-qualification-phases-check", "release-contract-check")
    require(type(record["calls"]) is list and len(record["calls"]) == 11,
            "all eleven original normal calls required")
    for row, label in zip(record["calls"], labels, strict=True):
        owned = row["process_ownership"]
        cleanup = owned["cleanup"]
        require(row["label"] == label and row["returncode"] == owned["returncode"] == 0
                and owned["qualification_seconds"] == (30 if label == "native-contract-producer" else 120)
                and owned["cleanup_seconds"] == 3 and owned["timed_out"] is False
                and owned["status"] == "OWNED_PROCESS_COMPLETED"
                and owned["exit_observed_before_deadline"] is True
                and owned["event_overflow"] is False and owned["supervisor_returncode"] == 0
                and cleanup["complete"] is True and cleanup["observed_echild"] is True
                and cleanup["leader_reaped"] is True and cleanup["remaining_direct_children"] == []
                and cleanup["errors"] == [] and cleanup["deadline_exceeded"] is False,
                "normal call omitted its original result, budget or cleanup")
    return True


ADAPTERS = MappingProxyType({
    "ordinary": ("tools.hia_native_final_proof_consumer_prepare", "prepare"),
    "component": ("tools.verify_hia_current_constructor_components", "run")})
NAMESPACE_KEYS = MappingProxyType({
    "ordinary": frozenset(("publication_policy_reader", "_publication_policy_view")),
    "component": frozenset(("binding", "constructor", "component_constructor"))})


def selected_state(operation, namespace):
    if operation == "ordinary":
        return _value_state(namespace)
    require(operation == "component" and set(namespace) == NAMESPACE_KEYS[operation],
            "closed component namespace required")
    constructor = namespace["constructor"]
    engine = constructor.engine
    dynamic = frozenset(("SOURCE", "OUT", "started", "captured", "PINS", "report", "compiler", "builder"))
    require(type(engine) is SimpleNamespace and engine.LIMIT == 1830 and engine.PER_CALL == 120,
            "original privately owned engine/deadlines differ")
    return _value_state({"binding": namespace["binding"],
        "component_constructor": namespace["component_constructor"],
        "constructor": {key: value for key, value in vars(constructor).items() if key != "engine"},
        "engine": {key: value for key, value in vars(engine).items() if key not in dynamic}},
        seen={id(engine)})


def validate_adapter_descriptor(operation, selected):
    require(operation in ADAPTERS, "unknown adapter operation")
    _keys(selected, ("module", "entry", "source", "program_sha256", "factory", "namespace"),
          "closed complete adapter descriptor required")
    require((selected["module"], selected["entry"]) == ADAPTERS[operation],
            "undeclared adapter module or entry")
    checked_pin(selected["source"])
    digest(selected["program_sha256"])
    _keys(selected["factory"], ("module", "entry", "source", "program_sha256"),
          "closed namespace factory descriptor required")
    require(selected["factory"]["module"] == FACTORY_MODULE
            and selected["factory"]["entry"] == FACTORY_ENTRY,
            "only the registered current1913 namespace factory may select code")
    checked_pin(selected["factory"]["source"])
    digest(selected["factory"]["program_sha256"])
    _keys(selected["namespace"], NAMESPACE_KEYS[operation],
          "the complete fixed adapter namespace is required")
    for name, value in selected["namespace"].items():
        _keys(value, ("kind", "factory_export"), "closed namespace export identity required")
        require(value["kind"] == ("function" if operation == "ordinary" else "namespace")
                and value["factory_export"] == name, "wrong selected namespace shape")


def select_adapter(operation, selected, owner):
    """Select the complete original entry through one fixed captured factory."""
    validate_adapter_descriptor(operation, selected)
    require(type(owner) is Session and owner.phase == "admitted" and not owner.closed,
            "one live admitted source owner is required")
    capture, code = owner.capture, owner.code
    module_name, entry = ADAPTERS[operation]
    current = code.function(module_name, entry)
    module = sys.modules[module_name]
    raw = capture.read(module_name.replace(".", "/") + ".py")
    require(pin(raw) == selected["source"], "adapter full executing source differs")
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef) and node.name == entry]
    require(len(nodes) == 1, "adapter full entry body is not unique")
    require(sha256(ast.get_source_segment(raw.decode(), nodes[0]).encode()).hexdigest()
            == selected["program_sha256"], "complete adapter program differs")
    code.declarations(FACTORY_MODULE)
    factory = code.function(FACTORY_MODULE, FACTORY_ENTRY)
    factory_raw = capture.read(FACTORY_PATH)
    factory_nodes = [node for node in ast.parse(factory_raw).body
                     if isinstance(node, ast.FunctionDef) and node.name == FACTORY_ENTRY]
    require(len(factory_nodes) == 1 and pin(factory_raw) == selected["factory"]["source"]
            and sha256(ast.get_source_segment(factory_raw.decode(), factory_nodes[0]).encode()).hexdigest()
                == selected["factory"]["program_sha256"], "complete selected factory program differs")
    require(factory.__defaults__ is None and factory.__kwdefaults__ is None,
            "namespace factory defaults differ")
    namespace = factory(operation, owner)
    require(type(namespace) is dict and set(namespace) == set(selected["namespace"]),
            "complete explicit adapter namespace differs")
    for name, value in namespace.items():
        require(type(value) is (FunctionType if operation == "ordinary" else SimpleNamespace),
                "factory returned an unregistered namespace kind")
        if operation == "ordinary":
            require(value.__module__ == FACTORY_MODULE and value.__globals__ is factory.__globals__
                    and value.__closure__ is not None
                    and any(cell.cell_contents is owner for cell in value.__closure__),
                    "selected ordinary function has no live source owner")
            candidates = code.modules[FACTORY_MODULE][2].get(value.__qualname__, ())
            require(len(candidates) == 1 and value.__code__ == candidates[0],
                    "selected ordinary closure is not the complete captured factory program")
    scoped = dict(vars(module), **namespace)
    function = FunctionType(current.__code__, scoped, entry, current.__defaults__)
    function.__kwdefaults__ = None if current.__kwdefaults__ is None else dict(current.__kwdefaults__)
    require(function.__code__ == current.__code__, "complete adapter body changed")
    owner.selected_namespace = namespace
    owner.selected_state = selected_state(operation, namespace)
    owner.selected_function = function
    owner.selected_globals = dict(scoped)
    owner.verify()
    return function


def physical_namespace(owner, replay_view):
    """Bind the complete consumer without inventing a first component record."""
    require(type(owner) is Session and not owner.closed, "one live physical-record owner required")
    selected = owner.binding["physical"]["current_record"]
    capture = owner.capture
    manifest_raw, raw, manifest, value = b"", b"", None, None
    if selected is not None:
        require(selected["path"] == PHYSICAL_MANIFEST, "fixed physical manifest path required")
        manifest_raw = capture.read(PHYSICAL_MANIFEST)
        require(pin(manifest_raw) == selected["pin"], "current physical manifest differs")
        manifest = document(manifest_raw)
        require(canonical(manifest) == manifest_raw, "complete canonical physical manifest required")
        for field in ("compressed", "expanded"):
            checked_pin(manifest[field])
        require(manifest["expanded"]["bytes"] <= 64 << 20,
                "current physical record exceeds the original bounded byte domain")
        packed = capture.read(PHYSICAL_REPORT)
        require(pin(packed) == manifest["compressed"], "complete current physical archive differs")
        with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:
            raw = stream.read(manifest["expanded"]["bytes"] + 1)
            require(stream.read(1) == b"", "current physical archive has an extra tail")
        require(pin(raw) == manifest["expanded"], "complete expanded physical record differs")
        value = document(raw)
        require(canonical(value) == raw, "canonical complete physical record required")
    else:
        require(owner.operation == "component", "fresh current physical record is not bound")
    program = capture.read(PHYSICAL_MODULE)
    require(pin(program) == PHYSICAL_MODULE_PIN, "complete retained physical consumer differs")
    codes = _code_index(compile(program, "<current1913-complete-physical-consumer>", "exec",
                                dont_inherit=True, optimize=sys.flags.optimize))
    require(len(codes.get("checked_record", ())) == 1, "complete physical consumer is not unique")
    original, _ = owner.code.module("tools.hia_current_constructor_physical_evidence")
    namespace = dict(vars(original), **{"__builtins__": __builtins__, "ROOT": capture.root, "SELF": PHYSICAL_MODULE,
        "EXECUTED_SOURCE": program, "MANIFEST": PHYSICAL_MANIFEST, "REPORT": PHYSICAL_REPORT,
        "MANIFEST_PIN": None if selected is None else selected["pin"],
        "REPORT_PIN": None if manifest is None else manifest["compressed"],
        "EXPANDED_PIN": None if manifest is None else manifest["expanded"],
        "SOURCE_STATE": None if manifest is None else manifest["source"],
        "SOURCE_CAPTURE_COUNT": 0 if manifest is None else manifest["source_capture_count"],
        "_manifest": manifest, "_manifest_raw": manifest_raw,
        "_REPORT_BYTES": raw, "_REPORT_VALUE": value,
        "OBSERVER": replay_view.OBSERVER, "replay": replay_view,
        "require": require, "pin": pin, "canonical": canonical, "gzip": gzip, "Path": Path})
    function = FunctionType(codes["checked_record"][0], namespace, "checked_record", (None,))
    function.__kwdefaults__ = {"_author_memo": None}
    namespace["checked_record"] = function
    return namespace


class Session:
    """One admitted operation; no source reader or qualification survives close."""
    def __init__(self, root, profile, operation, args=None):
        self.profile = profile
        self.domain = profile_domain(profile)
        require(operation in ADAPTERS, "unknown current composition operation")
        require(Path(root).is_absolute() and Path(root).resolve(strict=True) == ROOT,
                "selection belongs to another executing checkout")
        self.binding = registry(profile)
        self.binding_bytes = canonical(self.binding)
        self.operation, self.phase, self.closed = operation, "new", False
        self.selected_namespace = self.selected_state = None
        self.selected_function = self.selected_globals = None
        self.record = None
        self.views = None
        locations = self.binding["locations"]
        if operation == "component":
            require(getattr(args, "native_input_profile", None) == self.domain[0],
                    "component input profile differs")
            require(all(str(getattr(args, name)) == locations[name] for name in INPUT_NAMES),
                    "component request differs from the fixed original supplier locators")
            self.args = args
        else:
            require(args is None, "ordinary source entry has no caller supplier override")
            self.args = SimpleNamespace(native_input_profile=self.domain[0],
                                        **{name: Path(value) for name, value in locations.items()})
        source = self.binding["source"]
        expected = dict(source["host_inputs"], **source["native_files"])
        require(SELF not in expected, "registry cannot recursively pin its own literal")
        expected[SELF] = pin(EXECUTED_SOURCE)
        require(expected.get(AUTHORITY) == authority_pin(profile),
                "the complete authority must be captured within the native domain")
        self.capture = Capture(root, expected, {Path(locations[name]): value
            for name, value in self.binding["supplier"]["inputs"].items()})
        self.code = CodeCustody(self.capture)

    def source_pin(self, name):
        name = path_name(name)
        source = self.binding["source"]
        require(name in source["native_files"] or name in source["host_inputs"],
                "undeclared complete current source")
        return source["native_files"].get(name, source["host_inputs"].get(name))

    def predecessor(self, name, actual):
        require(pin(actual) == self.source_pin(name)
                and self.capture.read(name) == actual, "comparison lost the real physical source")
        relation = self.binding["relations"].get(name)
        if relation is None:
            return actual
        before = base64.b64decode(relation["before_base64"], validate=True)
        require(replay_relation(before, relation) == actual, "complete current relation differs")
        return before

    def successor(self, name, earlier):
        relation = self.binding["relations"].get(path_name(name))
        result = earlier if relation is None else replay_relation(earlier, relation)
        require(pin(result) == self.source_pin(name) and self.capture.read(name) == result,
                "author relation does not reproduce complete actual current bytes")
        return result

    def relation_record(self):
        return {"schema": "hepta.hia.current-composition-ordinary-source-relation.v1",
            "source_profile": self.profile,
            "complete_relations": {name: {key: deepcopy(row[key]) for key in ("before", "after")}
                                   for name, row in self.binding["relations"].items()},
            "physical_capture_rewritten": False, "historical_qualification_transferred": False,
            "named_comparison_is_current_physical_source": False}

    def native_map(self, read):
        require(callable(read), "actual current reader required")
        result = current_native_map(self.capture, self.binding["source"], self.code,
                                    profile=self.profile)
        for name, expected in self.binding["source"]["native_files"].items():
            require(pin(read(name)) == expected and read(name) == self.capture.read(name),
                    "native-map callback is not complete actual source")
        return result

    def admit(self):
        require(not self.closed and self.phase == "new", "admission has another lifetime")
        self.capture.capture_all()
        self.supplier = admit_supplier(self.binding, self.args, self.capture, self.code)
        self.phase = "admitted"
        self.verify()
        return self

    def verify(self):
        require(not self.closed and canonical(self.binding) == self.binding_bytes,
                "closed or mutated current1913 source owner")
        require(self.binding["source_profile"] == self.profile
                and self.domain == profile_domain(self.profile),
                "selected source domain changed during operation")
        self.capture.verify()
        self.code.verify()
        if self.selected_namespace is not None:
            require(selected_state(self.operation, self.selected_namespace) == self.selected_state,
                    "complete current1913 selected namespace changed")
            require(self.selected_function.__globals__.keys() == self.selected_globals.keys()
                    and all(self.selected_function.__globals__[key] is value
                            for key, value in self.selected_globals.items()),
                    "selected complete entry globals changed")
        if self.views is not None:
            self.views.verify()
        return True

    def close(self):
        require(not self.closed, "source owner already closed")
        try:
            self.verify()
        finally:
            self.capture.closed = True
            self.closed = True
            self.selected_namespace = self.selected_state = None
            self.selected_function = self.selected_globals = None
            self.record = None
            self.views = None


def dispatch(root, operation, *, profile=SOURCE_PROFILE, write=False, args=None):
    """Admit fixed inputs before selecting any complete ordinary/component code."""
    require(type(write) is bool and operation in ADAPTERS, "closed request arguments required")
    owner = Session(root, profile, operation, args)
    failure = None
    try:
        owner.admit()
        function = select_adapter(operation, owner.binding["adapters"][operation], owner)
        if operation == "ordinary":
            result = function(owner.capture.root, write=write)
            require(owner.record is not None and owner.record["consumed"] is True,
                    "ordinary entry did not consume its complete current physical record")
            return result
        return function(args)
    except BaseException as error:
        failure = error
        raise
    finally:
        try:
            owner.close()
        except BaseException as error:
            if failure is None:
                raise
            failure.add_note("current1913 operation postflight failed: " + repr(error))


