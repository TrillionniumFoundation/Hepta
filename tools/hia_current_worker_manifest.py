"""Author a native manifest framer from the selected current Core declarations.

Protocol current-native-manifest-v1 is separate from historical Worker 03.
The emitted HIA program validates pinned binary tables and input pieces; Python
is used only by this author. A generated table is not a Worker qualification.
"""
from __future__ import annotations

import ast
import copy
from dataclasses import dataclass, field
from hashlib import sha1, sha256
import importlib
from pathlib import Path, PurePosixPath
import re
import struct

from tools.generate_hia_current_worker_capsule_recipes import (
    Capture, _literal, digest, json_bytes,
)
from tools.hia_native_worker_recipe import relative_name
import json

CONTEXT_SCHEMA = "hepta.hia.current-native-worker-manifest-context.v1"
AUTHORITY_SCHEMA = "hepta.hia.current-native-worker-manifest-sources.v1"
MODEL_SCHEMA = "hepta.hia.current-native-worker-manifest-model.v1"
SPEC_SCHEMA = "hepta.hia.current-native-worker-manifest-records.v1"
PROTOCOL = "current-native-manifest-v1"
REQUEST_MAGIC = b"HIAWMF04"
TABLE_MAGIC = b"HIAWMT04"
SOURCE_PATH = "examples/hia_bootstrap/source_current_worker_manifest.hepta"
TABLE_PATH = "examples/hia_bootstrap/current_worker_manifest_tables.hiastd"
MODEL_PATH = "docs/HIA_CURRENT_WORKER_MANIFEST_RECORDS.json"
SOURCE_SUFFIXES = frozenset({".hepta", ".S", ".s", ".inc", ".hiastd"})
DATA_SUFFIXES = frozenset({".hiacases", ".hiadat", ".hiabundle", ".json", ".tsv", ".md", ".txt"})
NATIVE_CONTINUATION_RUNTIME = (
    "examples/hia_bootstrap/continuation_policy.hepta",
    "examples/hia_bootstrap/continuation_inprocess_packer.hepta",
    "examples/hia_bootstrap/source_worker_continuation_pack.hepta",
)
FAMILY_NAMES = (
    "execution-observation", "core-lowering", "core-emitter",
    "byte-wrapper", "machine-object",
)
MASK = re.compile(r"__HIA_WMF_SLOT_([0-9]+)__")
SUBSTITUTION = re.compile(r"__HIA_WMF_SLOT_([0-9]+)__|__HIA_WMF_SOURCE_([0-9]+)_([0-9a-f]+)__")


def source_admission_scope():
    """Describe byte capture without granting the caller normal-source admission."""
    return {
        "standalone_validation": "captured-bytes-raw-commit-and-declared-source-rows",
        "requires_outer_normal_git_admission": True,
        "requires_outer_complete_source_and_git_closure": True,
        "standalone_normal_source_qualified": False,
        "independent_semantic_or_machine_refinement_proof": False,
    }


def checked_paths(value):
    if type(value) not in (list, tuple) or not 1 <= len(value) <= 4096:
        raise ValueError("native source authority requires 1..4096 explicit paths")
    paths = tuple(value)
    for path in paths:
        relative_name(path)
        if path != "Makefile" and PurePosixPath(path).suffix not in SOURCE_SUFFIXES | DATA_SUFFIXES:
            raise ValueError("native source authority does not accept host-language source")
    if paths != tuple(sorted(set(paths))):
        raise ValueError("native source authority must be sorted and unique")
    if 16 + sum(40 + len(path.encode("ascii")) for path in paths) > 1 << 20:
        raise ValueError("native source authority exceeds the original inventory budget")
    return paths


def core_inputs(capture, context):
    """Capture declarations; the outer producer binds the complete rows to Git."""
    if (type(context) is not dict or set(context) != {"schema", "core", "native_sources"}
            or context["schema"] != CONTEXT_SCHEMA):
        raise ValueError("current native manifest context differs")
    core = context["core"]
    if (type(core) is not dict
            or set(core) != {"root", "head", "tree", "raw_commit", "source_rows"}
            or not digest(core["head"], 40) or not digest(core["tree"], 40)):
        raise ValueError("explicit current Core identity required")
    root = Path(core["root"])
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError("current Core root must be canonical")
    raw_commit = capture.pinned(core["raw_commit"])
    if (sha1(b"commit " + str(len(raw_commit)).encode() + b"\0" + raw_commit).hexdigest() != core["head"]
            or raw_commit.splitlines()[0] != ("tree " + core["tree"]).encode()):
        raise ValueError("current Core raw commit or tree differs")
    rows = json_bytes(capture.pinned(core["source_rows"]))
    if type(rows) is not dict or not rows:
        raise ValueError("complete current Core source rows required")
    for name, row in rows.items():
        relative_name(name)
        if (type(row) is not dict or row.get("mode") not in ("100644", "100755")
                or type(row.get("bytes")) is not int or not 0 <= row["bytes"] <= 64 << 20
                or not digest(row.get("sha256")) or not digest(row.get("blob"), 40)):
            raise ValueError("invalid current Core source row")
    native = json_bytes(capture.pinned(context["native_sources"]))
    if (type(native) is not dict or set(native) != {"schema", "source_inputs"}
            or native["schema"] != AUTHORITY_SCHEMA or type(native["source_inputs"]) is not dict):
        raise ValueError("explicit captured native source map required")
    paths = checked_paths(tuple(native["source_inputs"]))
    source_pins = {}
    for name in paths:
        ref = native["source_inputs"][name]
        raw = capture.pinned(ref)
        if name in rows:
            if (ref["path"] != str(root / name)
                    or len(raw) != rows[name]["bytes"] or sha256(raw).hexdigest() != rows[name]["sha256"]):
                raise ValueError("existing current source may not be shadowed: " + name)
        source_pins[name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
    return root, rows, source_pins


def _current(capture, root, rows, name, pins):
    relative_name(name)
    if name not in rows:
        raise ValueError("current source declaration absent: " + name)
    raw = capture.read(root / name)
    row = rows[name]
    if (len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]
            or sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != row["blob"]):
        raise ValueError("current source declaration differs: " + name)
    pins[name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
    return raw


def _current_import(capture, root, rows, name, pins):
    rel = name.replace(".", "/") + ".py"
    raw = _current(capture, root, rows, rel, pins)
    module = importlib.import_module(name)
    loaded = Path(module.__file__).resolve(strict=True)
    loaded_raw = capture.read(loaded)
    if loaded != root / rel or loaded_raw != raw:
        raise ValueError("loaded current source is outside the selected Core: " + name)
    return module


def _resource_source(tree):
    nodes = [node.value for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in node.targets)]
    if len(nodes) != 1:
        raise ValueError("helper SOURCE declaration is not unique")
    value = nodes[0]
    if (not isinstance(value, ast.Call) or not isinstance(value.func, ast.Name)
            or value.func.id not in ("_source_resource_path", "_agent_resource_path") or len(value.args) != 1 or value.keywords):
        raise ValueError("helper SOURCE is not an explicit resource literal")
    name = ast.literal_eval(value.args[0])
    relative_name(name)
    if not name.startswith("examples/hia_bootstrap/") or not name.endswith(".hepta"):
        raise ValueError("helper source is outside the explicit HIA input domain")
    return name


def current_model(capture, context):
    root, rows, native_pins = core_inputs(capture, context)
    pins = {}
    authority = ast.parse(_current(capture, root, rows, "hepta/hia_native_helpers.py", pins))
    helpers_decl = _literal(authority, "HELPERS")
    if type(helpers_decl) is not dict or not helpers_decl:
        raise ValueError("current helper table is empty")
    helpers = []
    for number, (selector, declared) in enumerate(helpers_decl.items(), 1):
        if (type(selector) is not str or re.fullmatch(r"HEPTA_HIA_[A-Z0-9_]+_MANIFEST", selector) is None
                or type(declared) is not tuple or len(declared) != 2
                or any(type(x) is not str for x in declared)):
            raise ValueError("current helper declaration differs")
        module, class_name = declared
        if re.fullmatch(r"hia_[a-z0-9_]+", module) is None:
            raise ValueError("helper module is not a closed module name")
        helper_path = "hepta/" + module + ".py"
        tree = ast.parse(_current(capture, root, rows, helper_path, pins))
        if sum(isinstance(n, ast.ClassDef) and n.name == class_name for n in tree.body) != 1:
            raise ValueError("declared helper class is absent or ambiguous")
        source = _resource_source(tree)
        schema = _literal(tree, "SCHEMA")
        if type(schema) is not str or not schema.startswith("hepta.hia."):
            raise ValueError("helper schema is not current explicit text")
        selectors = [n for n in tree.body if isinstance(n, ast.Assign)
                     and any(isinstance(t, ast.Name) and t.id == "SELECTOR" for t in n.targets)]
        if selectors and _literal(tree, "SELECTOR") != selector:
            raise ValueError("helper selector disagrees with its authority")
        name = selector[len("HEPTA_HIA_"):-len("_MANIFEST")].lower().replace("_", "-")
        helpers.append(dict(role=number, name=name, selector=selector,
            source=source, schema=schema, installed=True,
            image_path=PurePosixPath(source).stem + ".image.bin",
            module=helper_path, class_name=class_name))
    if len({h["name"] for h in helpers}) != len(helpers):
        raise ValueError("current helper role names collide")
    reports = []
    for number, (name, module, schema_name) in enumerate((
            ("policy", "hia_worker_report_native", "POLICY_SCHEMA"),
            ("wire", "hia_json_wire_native", "SCHEMA")), 1):
        tree = ast.parse(_current(capture, root, rows, "hepta/" + module + ".py", pins))
        source = _resource_source(tree)
        schema = _literal(tree, schema_name)
        if type(schema) is not str or not schema.startswith("hepta.hia."):
            raise ValueError("current report schema differs")
        reports.append(dict(role=number, name=name, source=source, schema=schema,
            image_path=PurePosixPath(source).stem.replace("_", "-") + ".image.bin"))
    scheduling = ast.parse(_current(capture, root, rows, "hepta/hia_worker_scheduling_bundle.py", pins))
    families_decl = _literal(scheduling, "FAMILIES")
    if type(families_decl) is not dict or tuple(families_decl) != FAMILY_NAMES:
        raise ValueError("the complete five-family current scheduling domain differs")
    families, ordinal = [], 1
    for number, (name, declared) in enumerate(families_decl.items(), 1):
        if type(declared) is not tuple or len(declared) != 2 or any(type(x) is not str for x in declared):
            raise ValueError("current scheduling declaration differs")
        module_name = declared[0]
        if re.fullmatch(r"[a-z][a-z0-9_]+", module_name) is None:
            raise ValueError("current family module is invalid")
        rel = "hepta/hia_" + module_name + "_selection.py"
        tree = ast.parse(_current(capture, root, rows, rel, pins))
        abi_source, schema, unit_schema = (_literal(tree, field)
                                          for field in ("ABI_SOURCE", "SCHEMA", "UNIT_SCHEMA"))
        relative_name(abi_source)
        raw = _current(capture, root, rows, abi_source, pins)
        selected = _current_import(capture, root, rows, "hepta.hia_" + module_name + "_selection", pins)
        if (getattr(selected, "ABI_SOURCE", None), getattr(selected, "SCHEMA", None),
                getattr(selected, "UNIT_SCHEMA", None)) != (abi_source, schema, unit_schema):
            raise ValueError("loaded ABI declarations differ")
        abi = selected.checked_abi(raw)
        if (type(abi) is not dict or type(abi.get("units")) is not list or not abi["units"]
                or any(type(n) is not str or re.fullmatch(r"[a-z][a-z0-9_]+", n) is None for n in abi["units"])
                or len(set(abi["units"])) != len(abi["units"])):
            raise ValueError("current checked ABI units differ")
        units = []
        for unit_name in (module_name + "_pool", *abi["units"]):
            units.append(dict(role=ordinal, name=unit_name,
                source="examples/hia_bootstrap/" + unit_name + ".hepta",
                image_path=unit_name + ".image.bin", schema=unit_schema))
            ordinal += 1
        families.append(dict(role=number, name=name, module=module_name,
            abi_source=abi_source, abi_sha256=sha256(raw).hexdigest(),
            schema=schema, unit_schema=unit_schema, units=units, abi=abi))
    contract = ast.parse(_current(capture, root, rows, "hepta/hia_agent_contract.py", pins))
    resources = _literal(contract, "CONTINUATION_BUILD_FILES")
    if type(resources) not in (tuple, list) or not resources or any(type(p) is not str for p in resources):
        raise ValueError("current continuation resource declaration differs")
    for path in resources:
        relative_name(path)
    from tools import hia_current_worker_continuation_frontend as frontend
    generated_raw, generated_record = frontend.render(capture, root, rows)
    generated_name = frontend.SOURCE_PATH
    generated_pin = {"bytes": len(generated_raw), "sha256": sha256(generated_raw).hexdigest()}
    if generated_name in native_pins and native_pins[generated_name] != generated_pin:
        raise ValueError("supplied continuation frontend differs from current author")
    if generated_name in rows:
        actual = _current(capture, root, rows, generated_name, pins)
        if actual != generated_raw:
            raise ValueError("current checked-in continuation frontend differs from current author")
    native_pins[generated_name] = generated_pin
    native_pins = dict(sorted(native_pins.items()))
    pins.update(generated_record["current_authoring_source_pins"])
    required = set(NATIVE_CONTINUATION_RUNTIME) | set(resources)
    required.update(h["source"] for h in helpers)
    required.update(r["source"] for r in reports)
    required.update(f["abi_source"] for f in families)
    required.update(u["source"] for f in families for u in f["units"])
    missing = sorted(required - set(native_pins))
    if missing:
        raise ValueError("native manifest authority omits required implementation inputs: " + repr(missing))
    for name in required:
        if name in rows:
            _current(capture, root, rows, name, pins)
    paths = checked_paths(tuple(native_pins))
    result = dict(schema=MODEL_SCHEMA, protocol=PROTOCOL, core=context["core"]["head"],
        core_tree=context["core"]["tree"], helpers=helpers, reports=reports, families=families,
        helpers_schema=_literal(authority, "SCHEMA"), target=_literal(authority, "TARGET"),
        abi=_literal(authority, "ABI"), continuation_resources=list(resources),
        continuation_runtime=list(NATIVE_CONTINUATION_RUNTIME),
        runtime_files=[p for p in paths if PurePosixPath(p).suffix in SOURCE_SUFFIXES],
        native_source_authority={"schema": AUTHORITY_SCHEMA, "paths": list(paths),
            "source_pins": native_pins,
            "binding": "exact supplied native source map; complete Worker DAG is a separate producer admission"},
        authoring_source_pins=pins,
        generated_continuation=generated_record,
        complete_worker_authority=False, worker_release_qualified=False,
        installed_execution_qualified=False, request_recovery_qualified=False)
    validate_model(result)
    return result


def validate_model(m):
    if type(m) is not dict or m.get("schema") != MODEL_SCHEMA or m.get("protocol") != PROTOCOL:
        raise ValueError("current manifest model protocol differs")
    if (not digest(m.get("core"), 40) or not digest(m.get("core_tree"), 40)
            or type(m.get("helpers")) is not list or not m["helpers"]):
        raise ValueError("current manifest Core or helper domain differs")
    for number, helper in enumerate(m["helpers"], 1):
        if helper.get("role") != number or type(helper.get("installed")) is not bool:
            raise ValueError("current helper roles are not contiguous")
        relative_name(helper["name"])
        relative_name(helper["source"])
        relative_name(helper["image_path"])
        if "/" in helper["name"] or "/" in helper["image_path"]:
            raise ValueError("helper output is not a leaf")
        if re.fullmatch(r"HEPTA_HIA_[A-Z0-9_]+_MANIFEST", helper["selector"]) is None:
            raise ValueError("current helper selector is not explicit")
    if (len({h["name"] for h in m["helpers"]}) != len(m["helpers"])
            or len({h["selector"] for h in m["helpers"]}) != len(m["helpers"])):
        raise ValueError("duplicate helper names or selectors")
    if (type(m.get("reports")) is not list or len(m["reports"]) != 2
            or [(r["role"], r["name"]) for r in m["reports"]] != [(1, "policy"), (2, "wire")]):
        raise ValueError("current policy and wire report domain differs")
    for record in m["reports"]:
        relative_name(record["source"])
        relative_name(record["image_path"])
        if "/" in record["image_path"] or type(record["schema"]) is not str:
            raise ValueError("current report output differs")
    if (type(m.get("families")) is not list
            or tuple(f["name"] for f in m["families"]) != FAMILY_NAMES):
        raise ValueError("complete current family list required")
    ordinal = 1
    for number, family in enumerate(m["families"], 1):
        if family["role"] != number or not digest(family["abi_sha256"]):
            raise ValueError("family role or ABI identity differs")
        relative_name(family["abi_source"])
        if type(family["units"]) is not list or not 2 <= len(family["units"]) <= 61:
            raise ValueError("family units exceed the original piece count")
        for unit in family["units"]:
            if unit["role"] != ordinal:
                raise ValueError("unit roles are not contiguous")
            relative_name(unit["source"])
            relative_name(unit["image_path"])
            ordinal += 1
    authority = m.get("native_source_authority")
    if type(authority) is not dict or authority.get("schema") != AUTHORITY_SCHEMA:
        raise ValueError("current native source authority required")
    paths = checked_paths(authority.get("paths"))
    if (type(authority.get("source_pins")) is not dict
            or set(authority["source_pins"]) != set(paths)):
        raise ValueError("native source pin set differs")
    for row in authority["source_pins"].values():
        if (type(row) is not dict or set(row) != {"bytes", "sha256"}
                or type(row["bytes"]) is not int or not 0 <= row["bytes"] <= 64 << 20
                or not digest(row["sha256"])):
            raise ValueError("invalid native source pin")
    if (m.get("continuation_runtime") != list(NATIVE_CONTINUATION_RUNTIME)
            or m.get("runtime_files") != [p for p in paths if PurePosixPath(p).suffix in SOURCE_SUFFIXES]):
        raise ValueError("native source domains differ")
    required = set(m["continuation_resources"]) | set(NATIVE_CONTINUATION_RUNTIME)
    required.update(h["source"] for h in m["helpers"])
    required.update(r["source"] for r in m["reports"])
    required.update(f["abi_source"] for f in m["families"])
    required.update(u["source"] for f in m["families"] for u in f["units"])
    if not required <= set(paths):
        raise ValueError("native manifest model omits required implementation inputs")
    if any(m.get(key) is not False for key in (
            "complete_worker_authority", "worker_release_qualified",
            "installed_execution_qualified", "request_recovery_qualified")):
        raise ValueError("authoring model cannot grant Worker qualification")

from tools.generate_hia_direct_load_plan import LinkerBuilder
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_sha256_stream import source_program
from tools.generate_hia_sha256 import INITIAL, ROUND
from hepta.hia_agent_assembly import render_assembly

@dataclass
class Recipe:
    mode: int
    role: int
    pieces: list[str]
    slots: list[tuple[int, int, bytes]] = field(default_factory=list)
    operations: list[tuple[int, object]] = field(default_factory=list)
    validators: list[tuple[int, int, int, int, bytes]] = field(default_factory=list)
    compiler_slot: int | None = None
    output_path: str = ''

    def slot(self, kind: int, piece: int, extra: bytes = b'') -> str:
        item = (kind, piece, extra)
        if item not in self.slots:
            self.slots.append(item)
        return '__HIA_WMF_SLOT_' + str(self.slots.index(item)) + '__'

    def digest(self, piece: int) -> str:
        return self.slot(1, piece)

    def raw_pin(self, piece: int) -> str:
        return self.slot(2, piece)

    def source_pin(self, piece: int, path: str) -> str:
        return self.slot(3, piece, path.encode('ascii'))

    def streamed_source_pin(self, piece: int, path: str) -> str:
        # The native authority can have more paths than the unchanged 512
        # temporary slots. Read each pin from the admitted inventory at render
        # time instead of storing another copy in a per-field temporary slot.
        return '__HIA_WMF_SOURCE_' + str(piece) + '_' + path.encode('ascii').hex() + '__'

    def bounds(self, piece: int, low: int, high: int) -> None:
        self.validators.append((1, piece, low, high, b''))

    def exact_digest(self, piece: int, digest: str) -> None:
        self.validators.append((2, piece, 0, 0, bytes.fromhex(digest)))

    def child(self, piece: int, mode: int, role: int) -> None:
        self.validators.append((3, piece, mode, role, b''))

    def same_compiler(self, first: int, second: int) -> None:
        self.validators.append((4, first, second, 0, b''))

    def child_exact_slot(self, piece: int, slot: int, digest: str) -> None:
        self.validators.append((5, piece, slot, 0, bytes.fromhex(digest)))

    def child_digest_slot(self, piece: int, slot: int, other: int) -> None:
        self.validators.append((6, piece, slot, other, b''))

    def json(self, value: dict) -> None:
        source = json.dumps(value, sort_keys=True, indent=2) + '\n'
        position = 0
        for match in SUBSTITUTION.finditer(source):
            if match.start() != position:
                self.operations.append((0, source[position:match.start()].encode()))
            if match[1] is not None:
                self.operations.append((1, int(match[1])))
            else:
                self.operations.append((4, struct.pack('<Q', int(match[2])) + bytes.fromhex(match[3])))
            position = match.end()
        if position != len(source):
            self.operations.append((0, source[position:].encode()))

    def encode(self) -> bytes:
        slots = b''.join(struct.pack('<3Q', kind, piece, len(extra)) + extra
                         for kind, piece, extra in self.slots)
        operations = b''
        for kind, value in self.operations:
            if kind in (0, 4):
                assert isinstance(value, bytes) and value
                operations += struct.pack('<2Q', kind, len(value)) + value
            else:
                operations += struct.pack('<2Q', kind, value)
        tests = b''.join(struct.pack('<5Q', tag, a, b, c, len(data)) + data
                         for tag, a, b, c, data in self.validators)
        body = slots + operations + tests
        flags = 0 if self.compiler_slot is None else self.compiler_slot + 1
        return struct.pack('<8Q', self.mode, self.role, len(self.pieces),
                           len(self.slots), len(self.operations), len(self.validators),
                           64 + len(body), flags) + body



def image_recipe(mode: int, role: int, schema: str, image: str, output: str) -> Recipe:
    r = Recipe(mode, role, ['source', 'image', 'compiler'], output_path=output)
    for i in range(3):
        r.bounds(i, 1, 1 << 20)
    compiler, image_pin, source = r.digest(2), r.digest(1), r.digest(0)
    r.compiler_slot = 0
    r.json(dict(compiler_sha256=compiler, image_path=image, image_sha256=image_pin,
                schema=schema, source_sha256=source))
    return r



def recipes(m: dict) -> list[Recipe]:
    result = []
    for h in m['helpers']:
        result.append(image_recipe(1, h['role'], h['schema'], h['image_path'],
                                   h['name'] + '/manifest.json'))
    r = Recipe(2, 0, ['package_sha256_raw32', *[h['name'] + '_manifest' for h in m['helpers']]],
               output_path='helpers.json')
    r.bounds(0, 32, 32)
    package = r.raw_pin(0)
    helpers = []
    for i, h in enumerate(m['helpers'], 1):
        r.bounds(i, 1, 8192)
        r.child(i, 1, h['role'])
        if i != 1:
            r.same_compiler(i, 1)
        helpers.append(dict(selector=h['selector'],
            manifest_path=('store/' + package + '/' + h['name'] + '-manifest.json')
                if h['installed'] else h['name'] + '/manifest.json',
            manifest_sha256=r.digest(i)))
    r.json(dict(schema=m['helpers_schema'], target=m['target'], abi=m['abi'], helpers=helpers))
    result.append(r)

    for report in m['reports']:
        result.append(image_recipe(3, report['role'], report['schema'],
                                   report['image_path'], 'report/' + report['name'] + '/manifest.json'))
    r = Recipe(4, 0, ['policy_manifest', 'wire_manifest'], output_path='report/manifest.json')
    for i in range(2):
        r.bounds(i, 1, 8192)
        r.child(i, 3, i + 1)
    r.same_compiler(0, 1)
    r.json(dict(schema='hepta.hia.worker-report-bundle.v1',
        policy_manifest='policy/manifest.json', policy_manifest_sha256=r.digest(0),
        wire_manifest='wire/manifest.json', wire_manifest_sha256=r.digest(1)))
    result.append(r)

    r = Recipe(5, 0, ['helpers_json', 'report_manifest'], output_path='report.json')
    r.bounds(0, 1, 1 << 20)
    r.bounds(1, 1, 8192)
    r.child(0, 2, 0)
    r.child(1, 4, 0)
    r.json(dict(schema='hepta.hia.native-helpers.v2', target=m['target'], abi=m['abi'],
        helpers_bundle='helpers.json', helpers_bundle_sha256=r.digest(0),
        report_bundle='report/manifest.json', report_bundle_sha256=r.digest(1)))
    result.append(r)

    for f in m['families']:
        for unit in f['units']:
            result.append(image_recipe(6, unit['role'], unit['schema'], unit['image_path'],
                f['name'] + '/policy/' + unit['name'] + '/manifest.json'))
        r = Recipe(7, f['role'], ['abi', 'compiler', *[u['name'] + '_manifest' for u in f['units']]],
            output_path=f['name'] + '/policy/manifest.json')
        r.bounds(0, 1, 1 << 20)
        r.bounds(1, 1, 1 << 20)
        r.exact_digest(0, f['abi_sha256'])
        for i, unit in enumerate(f['units'], 2):
            r.bounds(i, 1, 8192)
            r.child(i, 6, unit['role'])
            r.child_digest_slot(i, 0, 1)
        abi, compiler = r.digest(0), r.digest(1)
        r.compiler_slot = 1
        r.json(dict(schema=f['schema'], abi_sha256=abi, compiler_sha256=compiler,
            unit_manifests={u['name']: u['name'] + '/manifest.json' for u in f['units']}))
        result.append(r)

        r = Recipe(8, f['role'], ['policy_manifest', 'compiler', 'inprocess_image', 'source_inventory_HIASPI01'],
            output_path=f['name'] + '/inprocess-manifest.json')
        r.bounds(0, 1, 1 << 20)
        r.bounds(1, 1, 1 << 20)
        r.bounds(2, 177, 64 << 20)
        r.bounds(3, 16, 1 << 20)
        r.child(0, 7, f['role'])
        r.child_exact_slot(0, 0, f['abi_sha256'])
        r.child_digest_slot(0, 1, 1)
        r.validators.append((7, 2, 0, 0, b''))
        compiler, image, policy = r.digest(1), r.digest(2), r.digest(0)
        r.compiler_slot = 0
        r.json(dict(schema=f.get('continuation_schema', 'hepta.hia.native-continuation-inprocess.v1'), kind=f['name'],
            compiler_sha256=compiler, image_path='continuation.image.bin', image_sha256=image,
            policy_bundle='policy/manifest.json', policy_bundle_sha256=policy,
            resource_sha256={p: r.source_pin(3, p) for p in f.get('continuation_resources', m['continuation_resources'])},
            runtime_sha256={p: r.source_pin(3, p) for p in f.get('continuation_runtime', m['continuation_runtime'])}))
        result.append(r)

    r = Recipe(9, 0, ['report_json', *[f['name'] + '_manifest' for f in m['families']], 'source_inventory_HIASPI01'],
        output_path='schedulers.json')
    for i in range(6):
        r.bounds(i, 1, 1 << 20)
    r.bounds(6, 16, 1 << 20)
    r.child(0, 5, 0)
    for i, f in enumerate(m['families'], 1):
        r.child(i, 8, f['role'])
        if i != 1:
            r.same_compiler(i, 1)
    value = dict(schema='hepta.hia.native-helpers.v3', target=m['target'], abi=m['abi'],
        base_bundle='report.json', base_bundle_sha256=r.digest(0),
        runtime_sha256={p: (r.streamed_source_pin(6, p) if 'native_source_authority' in m else r.source_pin(6, p)) for p in m['runtime_files']},
        schedulers=[dict(kind=f['name'], manifest_path=f['name'] + '/inprocess-manifest.json',
            manifest_sha256=r.digest(i)) for i, f in enumerate(m['families'], 1)])
    r.json(value)
    result.append(r)

    for f in m['families']:
        abi = f['abi']
        r = Recipe(10, f['role'], ['abi', 'continuation_policy', *[u['name'] + '_image' for u in f['units']]],
            output_path='HIACTPK1 aggregate frame')
        for i in range(len(r.pieces)):
            r.bounds(i, 1, 1 << 20)
        r.exact_digest(0, f['abi_sha256'])
        modes = sorted(abi['modes'].values(), key=lambda row: row['number'])
        r.operations.extend([(0, f.get('continuation_pack_magic', 'HIACTPK1').encode('ascii')), (3, 1),
            (0, struct.pack('<6Q', len(f['units']) - 1, abi['workspace_bytes'], abi['output_bytes'],
                            abi['pool_bytes'], abi['literal_count'], len(modes))), (3, 2)])
        for i in range(3, len(r.pieces)):
            r.operations.append((3, i))
        r.operations.append((0, b''.join(struct.pack('<2Q', row['number'], row['arity']) for row in modes)))
        for i in range(1, len(r.pieces)):
            r.operations.append((2, i))
        result.append(r)
    assert len({(r.mode, r.role) for r in result}) == len(result)
    return result



def sha_source() -> str:
    nodes = [n for n in ast.parse(source_program()).body if n.name != 'stream']
    names = {n.name: 'sha_' + n.name for n in nodes}
    class RenameSHA(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            node = copy.deepcopy(node)
            node.name = names[node.name]
            return self.generic_visit(node)
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in ('byte', 'store', 'word_load') and isinstance(node.args[0], ast.Name) and node.args[0].id == 'w':
                    node.args[1] = ast.BinOp(left=ast.Constant(value=524288), op=ast.Add(), right=node.args[1])
                if name in names:
                    node.func.id = names[name]
            return node
    helpers = '\n\n'.join(ast.unparse(ast.fix_missing_locations(RenameSHA().visit(n))) for n in nodes)
    init = 'def digest_init(w:mutbuf) -> u64:\n'
    for i, value in enumerate(ROUND):
        init += f'    sha_put(w, {i * 8}, {value})\n'
    for i, value in enumerate(INITIAL):
        init += f'    sha_put(w, {1024 + i * 8}, {value})\n'
    init += '    return 0\n'
    return '\n' + helpers + '\n' + init + '''
def digest_feed(s:readbuf, w:mutbuf, start:u64, count:u64) -> u64:
    used = 0
    i = 0
    while i < count:
        store(w, 525400 + used, byte(s, start + i))
        used = used + 1
        if used == 64:
            sha_compress(w)
            used = 0
        i = i + 1
    return 0

def digest_finish(o:mutbuf, w:mutbuf, count:u64) -> u64:
    used = count & 63
    store(w, 525400 + used, 128)
    used = used + 1
    while used != 56:
        if used == 64:
            sha_compress(w)
            used = 0
        else:
            store(w, 525400 + used, 0)
            used = used + 1
    bits = count << 3
    i = 0
    while i < 8:
        store(w, 525456 + i, (bits >> ((7 - i) * 8)) & 255)
        i = i + 1
    sha_compress(w)
    i = 0
    while i < 8:
        value = sha_get(w, 1024 + i * 8)
        j = 0
        while j < 4:
            store(o, i * 4 + j, (value >> ((3 - j) * 8)) & 255)
            j = j + 1
        i = i + 1
    return 0

def digest(s:readbuf, o:mutbuf, w:mutbuf, start:u64, count:u64) -> u64:
    digest_init(w)
    digest_feed(s, w, start, count)
    return digest_finish(o, w, count)
'''



def native_source_policy(source: str) -> str:
    """Add an inventory-backed pin output operation without changing budgets.

    The existing child-manifest shape validator intentionally retains its
    original accepted operation set. The source-map stream is only the final
    mode-9 schedulers output, never an unvalidated child-manifest passthrough.
    """
    layout_old = '''        elif kind == 2 or kind == 3:
            if value >= uint(s, record + 16, 8):
                return 0
        else:
            return 0'''
    layout_new = '''        elif kind == 2 or kind == 3:
            if value >= uint(s, record + 16, 8):
                return 0
        elif kind == 4:
            if value < 9 or value > 4103 or value > limit - cursor:
                return 0
            if uint(s, cursor, 8) >= uint(s, record + 16, 8) or relative(s, cursor + 8, value - 8) == 0:
                return 0
            cursor = cursor + value
        else:
            return 0'''
    render_old = '''        elif kind == 2:
            n = piece_size(w, value)
            if n > length(o) - out:
                return 0
            copy(s, o, out, piece(w, value), n)
            out = out + n
        else:
            if 8 > length(o) - out:'''
    render_new = '''        elif kind == 2:
            n = piece_size(w, value)
            if n > length(o) - out:
                return 0
            copy(s, o, out, piece(w, value), n)
            out = out + n
        elif kind == 4:
            pin = source_pin(s, w, uint(s, cursor, 8), cursor + 8, value - 8)
            if pin == 0 or 64 > length(o) - out:
                return 0
            j = 0
            while j < 32:
                ch = byte(s, pin + j)
                store(o, out + j * 2, hex_digit(ch >> 4))
                store(o, out + j * 2 + 1, hex_digit(ch & 15))
                j = j + 1
            out = out + 64
            cursor = cursor + value
        else:
            if 8 > length(o) - out:'''
    for old, new in ((layout_old, layout_new), (render_old, render_new)):
        if source.count(old) != 1:
            raise ValueError('native source stream transformation does not match the frozen manifest owner')
        source = source.replace(old, new)
    return source




def encode_table(m):
    validate_model(m)
    entries = recipes(m)
    expected = len(m["helpers"]) + 6 + sum(len(f["units"]) for f in m["families"]) + 3 * len(m["families"])
    if len(entries) != expected or not 1 <= len(entries) <= 256:
        raise ValueError("complete current recipe domain exceeds the original table budget")
    for item in entries:
        if (not 1 <= len(item.pieces) <= 63 or len(item.slots) > 512
                or not 1 <= len(item.operations) <= 4096 or len(item.validators) > 512):
            raise ValueError("current recipe exceeds the original native bounds")
    payload = b"".join(r.encode() for r in entries)
    table = struct.pack("<8s3Q", TABLE_MAGIC, 1, len(entries), 32 + len(payload)) + payload
    if len(table) > 1 << 20:
        raise ValueError("current manifest table exceeds the original 1 MiB budget")
    return table, entries


def source_inventory(m):
    validate_model(m)
    source = m["native_source_authority"]
    paths = checked_paths(source["paths"])
    result = bytearray(struct.pack("<8sQ", b"HIASPI01", len(paths)))
    for name in paths:
        encoded = name.encode("ascii")
        result += struct.pack("<Q", len(encoded)) + bytes.fromhex(source["source_pins"][name]["sha256"]) + encoded
    if len(result) > 1 << 20:
        raise ValueError("source inventory exceeds the original bound")
    return bytes(result)


def request_frame(spec, table, mode, role, pieces):
    if (type(spec) is not dict or spec.get("schema") != SPEC_SCHEMA or spec.get("protocol") != PROTOCOL
            or spec.get("request") != REQUEST_MAGIC.decode("ascii")
            or type(table) is not bytes or len(table) != spec.get("table_bytes")
            or sha256(table).hexdigest() != spec.get("table_sha256")):
        raise ValueError("current manifest table is not the generated pinned table")
    if type(mode) is not int or type(role) is not int or type(pieces) not in (tuple, list):
        raise ValueError("current manifest request identity or pieces differ")
    rows = [r for r in spec["records"] if (r["mode"], r["role"]) == (mode, role)]
    if len(rows) != 1 or len(pieces) != len(rows[0]["pieces"]) - 1:
        raise ValueError("current manifest request role or complete input count differs")
    if any(type(p) is not bytes or not p for p in pieces):
        raise ValueError("manifest pieces must be nonempty captured bytes")
    complete = (*pieces, table)
    if not 2 <= len(complete) <= 64:
        raise ValueError("manifest request exceeds its original piece count")
    size = 32 + sum(8 + len(piece) for piece in complete)
    if size > 64 << 20:
        raise ValueError("manifest request exceeds its original 64 MiB budget")
    return struct.pack("<8s3Q", REQUEST_MAGIC, mode, role, len(complete)) + b"".join(
        struct.pack("<Q", len(piece)) + piece for piece in complete)


def render(capture, context):
    m = current_model(capture, context)
    root, rows, _ = core_inputs(capture, context)
    deps = (
        "tools.generate_hia_direct_load_plan", "tools.generate_hia_selfhost",
        "tools.generate_hia_sha256_stream", "tools.generate_hia_sha256",
        "hepta.hia_agent_assembly",
    )
    for name in deps:
        _current_import(capture, root, rows, name, m["authoring_source_pins"])
    table, entries = encode_table(m)
    pin = sha256(table).digest()
    source = native_source_policy(POLICY_SOURCE)
    for name, value in dict(MAGIC_REQUEST=REQUEST_MAGIC, MAGIC_TABLE=TABLE_MAGIC,
                            MAGIC_SPI=b"HIASPI01", MAGIC_INPROCESS=b"HIAINP01").items():
        source = source.replace(name, str(int.from_bytes(value, "little")))
    source += "\ndef table_pin(o:mutbuf) -> u64:\n"
    for offset in range(0, 32, 8):
        source += f"    if get(o, {offset}) != {int.from_bytes(pin[offset:offset + 8], 'little')}:\n        return 0\n"
    from tools.hia_current_worker_continuation_frontend import WORD_LOAD_SOURCE
    source += "    return 1\n" + sha_source() + WORD_LOAD_SOURCE
    nodes = ast.parse(source).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    if len(names) != len(nodes):
        raise ValueError("native manifest function names collide")
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = LinkerBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append(dict(name=names[node.name], params=[builder.param(a) for a in builder.params],
            returns=[builder.returns], effects=["read", "write", "trap"], entry="b0", blocks=builder.blocks))
    document = compact_authoring_cfg(dict(schema="hepta.hia.program.v9",
        module="source_current_worker_manifest", functions=functions))
    assembly = render_assembly(document)
    spec = dict(schema=SPEC_SCHEMA, protocol=PROTOCOL, request=REQUEST_MAGIC.decode("ascii"),
        table_path=TABLE_PATH, table_sha256=pin.hex(), table_bytes=len(table),
        source_path=SOURCE_PATH, source_sha256=sha256(assembly.encode()).hexdigest(),
        table_piece="Append the exact tables bytes as the last length-prefixed piece.",
        sources=m, records=[dict(mode=r.mode, role=r.role, pieces=[*r.pieces, "tables"],
            output=r.output_path, slot_count=len(r.slots), validator_count=len(r.validators)) for r in entries],
        native_execution=False, worker_release_qualified=False,
        installed_execution_qualified=False, request_recovery_qualified=False)
    stats = dict(functions=len(functions), blocks=sum(len(f["blocks"]) for f in document["functions"]),
        instructions=sum(len(b["ops"]) for f in document["functions"] for b in f["blocks"]),
        max_blocks=max(len(f["blocks"]) for f in document["functions"]),
        max_parameters=max(len(b["params"]) for f in document["functions"] for b in f["blocks"]),
        source_bytes=len(assembly.encode()), table_bytes=len(table), recipes=len(entries),
        table_sha256=pin.hex(), current_helper_count=len(m["helpers"]),
        current_family_count=len(m["families"]), current_unit_count=sum(len(f["units"]) for f in m["families"]))
    from tools import hia_current_worker_continuation_frontend as frontend
    generated_raw, generated_record = frontend.render(capture, root, rows)
    if generated_record != m["generated_continuation"]:
        raise ValueError("current continuation generation changed")
    return assembly, table, spec, stats, {frontend.SOURCE_PATH: generated_raw}


POLICY_SOURCE = r"""
def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 1114112 or length(o) < 1048576:
        return 17
    phase = get(w, 0)
    mode = get(w, 16)
    if phase == 0 and mode == 0:
        if length(s) != 21 or uint(s, 0, 8) != 1 or uint(s, 8, 8) != 5 or uint(s, 16, 5) != 431315580258:
            return 16
        put(w, 16, 1)
        return 0
    if phase == 2 and mode == 3:
        return 3
    if phase != 1 or mode != 1:
        return 16
    if request(s, o, w) == 0:
        return 16
    n = render(s, o, w)
    if n == 0:
        return 16
    put(w, 88, n)
    put(w, 16, 3)
    return 0

def request(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if length(s) < 40 or length(s) > 67108864 or uint(s, 0, 8) != MAGIC_REQUEST:
        return 0
    count = uint(s, 24, 8)
    if count < 2 or count > 64:
        return 0
    put(w, 128, count - 1)
    cursor = 32
    i = 0
    while i < count:
        if cursor + 8 > length(s):
            return 0
        n = uint(s, cursor, 8)
        cursor = cursor + 8
        if n == 0 or n > length(s) - cursor:
            return 0
        put(w, 1024 + i * 16, cursor)
        put(w, 1032 + i * 16, n)
        put(w, 3072 + i * 8, 0)
        cursor = cursor + n
        i = i + 1
    if cursor != length(s):
        return 0
    table = piece(w, count - 1)
    size = piece_size(w, count - 1)
    if size < 32 or size > 1048576:
        return 0
    digest(s, o, w, table, size)
    if table_pin(o) == 0:
        return 0
    if uint(s, table, 8) != MAGIC_TABLE or uint(s, table + 8, 8) != 1 or uint(s, table + 24, 8) != size:
        return 0
    put(w, 136, table)
    put(w, 144, size)
    put(w, 232, 0)
    put(w, 248, 0)
    record = lookup(s, w, uint(s, 8, 8), uint(s, 16, 8))
    if record == 0 or uint(s, record + 16, 8) != count - 1:
        return 0
    put(w, 152, record)
    if layout(s, w, record, 512) == 0:
        return 0
    if validators(s, o, w) == 0:
        return 0
    return slots(s, o, w)

def lookup(s:readbuf, w:mutbuf, mode:u64, role:u64) -> u64:
    start = get(w, 136)
    limit = start + get(w, 144)
    count = uint(s, start + 16, 8)
    if count == 0 or count > 256:
        return 0
    cursor = start + 32
    i = 0
    while i < count:
        if cursor + 64 > limit:
            return 0
        n = uint(s, cursor + 48, 8)
        if n < 64 or n > limit - cursor:
            return 0
        if uint(s, cursor, 8) == mode and uint(s, cursor + 8, 8) == role:
            return cursor
        cursor = cursor + n
        i = i + 1
    return 0

def layout(s:readbuf, w:mutbuf, record:u64, base:u64) -> u64:
    slots_n = uint(s, record + 24, 8)
    ops_n = uint(s, record + 32, 8)
    tests_n = uint(s, record + 40, 8)
    limit = record + uint(s, record + 48, 8)
    if slots_n > 512 or ops_n == 0 or ops_n > 4096 or tests_n > 512:
        return 0
    cursor = record + 64
    put(w, base, cursor)
    put(w, base + 24, slots_n)
    put(w, base + 32, ops_n)
    put(w, base + 40, tests_n)
    put(w, base + 48, limit)
    put(w, base + 56, uint(s, record + 56, 8))
    i = 0
    while i < slots_n:
        if cursor + 24 > limit:
            return 0
        kind = uint(s, cursor, 8)
        n = uint(s, cursor + 16, 8)
        if kind < 1 or kind > 3 or n > 4095 or n > limit - cursor - 24:
            return 0
        if uint(s, cursor + 8, 8) >= uint(s, record + 16, 8):
            return 0
        if (kind == 3 and n == 0) or (kind != 3 and n != 0):
            return 0
        cursor = cursor + 24 + n
        i = i + 1
    put(w, base + 8, cursor)
    i = 0
    while i < ops_n:
        if cursor + 16 > limit:
            return 0
        kind = uint(s, cursor, 8)
        value = uint(s, cursor + 8, 8)
        cursor = cursor + 16
        if kind == 0:
            if value == 0 or value > limit - cursor:
                return 0
            cursor = cursor + value
        elif kind == 1:
            if value >= slots_n:
                return 0
        elif kind == 2 or kind == 3:
            if value >= uint(s, record + 16, 8):
                return 0
        else:
            return 0
        i = i + 1
    put(w, base + 16, cursor)
    i = 0
    while i < tests_n:
        if cursor + 40 > limit:
            return 0
        n = uint(s, cursor + 32, 8)
        if n > 4095 or n > limit - cursor - 40:
            return 0
        cursor = cursor + 40 + n
        i = i + 1
    return choose(cursor == limit, 1, 0)

def validators(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    cursor = get(w, 528)
    i = 0
    while i < get(w, 552):
        kind = uint(s, cursor, 8)
        a = uint(s, cursor + 8, 8)
        b = uint(s, cursor + 16, 8)
        c = uint(s, cursor + 24, 8)
        n = uint(s, cursor + 32, 8)
        if a >= get(w, 128):
            return 0
        if kind == 1:
            if n != 0 or piece_size(w, a) < b or piece_size(w, a) > c:
                return 0
        elif kind == 2:
            if n != 32:
                return 0
            digest(s, o, w, piece(w, a), piece_size(w, a))
            if equal_output(s, o, cursor + 40, 0, 32) == 0:
                return 0
        elif kind == 3:
            child = lookup(s, w, b, c)
            if n != 0 or child == 0 or shape(s, w, a, child) == 0:
                return 0
        elif kind == 4:
            if n != 0 or b >= get(w, 128):
                return 0
            left = get(w, 3072 + a * 8)
            right = get(w, 3072 + b * 8)
            if left == 0 or right == 0 or equal(s, left, right, 64) == 0:
                return 0
        elif kind == 5 or kind == 6:
            if get(w, 248) != a + 1 or b >= get(w, 256):
                return 0
            at = get(w, 24576 + b * 8)
            if at == 0:
                return 0
            if kind == 5:
                if n != 32 or equal_hex_source(s, at - 1, cursor + 40) == 0:
                    return 0
            else:
                if n != 0 or c >= get(w, 128):
                    return 0
                digest(s, o, w, piece(w, c), piece_size(w, c))
                if equal_hex_output(s, o, at - 1) == 0:
                    return 0
        elif kind == 7:
            if n != 0 or inprocess(s, w, a) == 0:
                return 0
        else:
            return 0
        cursor = cursor + 40 + n
        i = i + 1
    return 1

def shape(s:readbuf, w:mutbuf, part:u64, record:u64) -> u64:
    if layout(s, w, record, 640) == 0:
        return 0
    i = 0
    while i < get(w, 664):
        put(w, 24576 + i * 8, 0)
        i = i + 1
    start = piece(w, part)
    end = start + piece_size(w, part)
    at = start
    cursor = get(w, 648)
    i = 0
    while i < get(w, 672):
        kind = uint(s, cursor, 8)
        value = uint(s, cursor + 8, 8)
        cursor = cursor + 16
        if kind == 0:
            if value > end - at or equal(s, at, cursor, value) == 0:
                return 0
            at = at + value
            cursor = cursor + value
        elif kind == 1:
            if 64 > end - at or hex_string(s, at) == 0:
                return 0
            old = get(w, 24576 + value * 8)
            if old != 0 and equal(s, old - 1, at, 64) == 0:
                return 0
            put(w, 24576 + value * 8, at + 1)
            at = at + 64
        else:
            return 0
        i = i + 1
    if at != end:
        return 0
    compiler = get(w, 696) & 65535
    if compiler != 0:
        if compiler > get(w, 664):
            return 0
        position = get(w, 24576 + (compiler - 1) * 8)
        if position == 0:
            return 0
        put(w, 3072 + part * 8, position - 1)
    put(w, 248, part + 1)
    put(w, 256, get(w, 664))
    return 1

def inprocess(s:readbuf, w:mutbuf, part:u64) -> u64:
    start = piece(w, part)
    size = piece_size(w, part)
    if size <= 176 or size > 67108864:
        return 0
    i = 0
    while i < 176:
        value = 0
        if i < 8:
            value = (MAGIC_INPROCESS >> (i * 8)) & 255
        elif i == 8:
            value = 1
        elif i == 16:
            value = 176
        elif i >= 96 and i < 104:
            value = (size >> ((i - 96) * 8)) & 255
        elif i >= 104 and i < 112:
            value = (size >> ((i - 104) * 8)) & 255
        if byte(s, start + i) != value:
            return 0
        i = i + 1
    return 1

def slots(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    cursor = get(w, 512)
    i = 0
    while i < get(w, 536):
        kind = uint(s, cursor, 8)
        part = uint(s, cursor + 8, 8)
        n = uint(s, cursor + 16, 8)
        target = 4096 + i * 32
        if kind == 1:
            digest(s, o, w, piece(w, part), piece_size(w, part))
            j = 0
            while j < 32:
                store(w, target + j, byte(o, j))
                j = j + 1
        elif kind == 2:
            if piece_size(w, part) != 32:
                return 0
            copy(s, w, target, piece(w, part), 32)
        else:
            at = source_pin(s, w, part, cursor + 24, n)
            if at == 0:
                return 0
            copy(s, w, target, at, 32)
        cursor = cursor + 24 + n
        i = i + 1
    return 1

def source_pin(s:readbuf, w:mutbuf, part:u64, name:u64, n:u64) -> u64:
    if get(w, 232) != part + 1:
        if source_index(s, w, part) == 0:
            return 0
    low = 0
    high = get(w, 240)
    while low < high:
        middle = low + ((high - low) >> 1)
        row = 32768 + middle * 24
        order = compare(s, get(w, row), get(w, row + 8), name, n)
        if order == 1:
            low = middle + 1
        elif order == 2:
            high = middle
        else:
            return get(w, row + 16)
    return 0

def source_index(s:readbuf, w:mutbuf, part:u64) -> u64:
    start = piece(w, part)
    size = piece_size(w, part)
    if size < 16 or size > 1048576 or uint(s, start, 8) != MAGIC_SPI:
        return 0
    count = uint(s, start + 8, 8)
    if count == 0 or count > 4096:
        return 0
    cursor = start + 16
    end = start + size
    i = 0
    while i < count:
        if cursor + 40 > end:
            return 0
        n = uint(s, cursor, 8)
        if n == 0 or n > 4095 or n > end - cursor - 40:
            return 0
        path = cursor + 40
        if relative(s, path, n) == 0:
            return 0
        if i != 0:
            previous = 32768 + (i - 1) * 24
            if compare(s, get(w, previous), get(w, previous + 8), path, n) != 1:
                return 0
        row = 32768 + i * 24
        put(w, row, path)
        put(w, row + 8, n)
        put(w, row + 16, cursor + 8)
        cursor = path + n
        i = i + 1
    if cursor != end:
        return 0
    put(w, 232, part + 1)
    put(w, 240, count)
    return 1

def relative(s:readbuf, at:u64, n:u64) -> u64:
    i = 0
    start = 0
    while i <= n:
        ch = choose(i == n, 47, byte(s, at + choose(i == n, 0, i)))
        if ch == 47:
            width = i - start
            if width == 0 or (width == 1 and byte(s, at + start) == 46):
                return 0
            if width == 2 and byte(s, at + start) == 46 and byte(s, at + start + 1) == 46:
                return 0
            start = i + 1
        elif ch < 32 or ch > 126 or ch == 92:
            return 0
        i = i + 1
    return 1

def render(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    cursor = get(w, 520)
    i = 0
    out = 0
    while i < get(w, 544):
        kind = uint(s, cursor, 8)
        value = uint(s, cursor + 8, 8)
        cursor = cursor + 16
        if kind == 0:
            if value > length(o) - out:
                return 0
            copy(s, o, out, cursor, value)
            cursor = cursor + value
            out = out + value
        elif kind == 1:
            if 64 > length(o) - out:
                return 0
            j = 0
            while j < 32:
                ch = byte(w, 4096 + value * 32 + j)
                store(o, out + j * 2, hex_digit(ch >> 4))
                store(o, out + j * 2 + 1, hex_digit(ch & 15))
                j = j + 1
            out = out + 64
        elif kind == 2:
            n = piece_size(w, value)
            if n > length(o) - out:
                return 0
            copy(s, o, out, piece(w, value), n)
            out = out + n
        else:
            if 8 > length(o) - out:
                return 0
            put(o, out, piece_size(w, value))
            out = out + 8
        i = i + 1
    return out

def equal(s:readbuf, left:u64, right:u64, n:u64) -> u64:
    i = 0
    while i < n:
        if byte(s, left + i) != byte(s, right + i):
            return 0
        i = i + 1
    return 1

def equal_output(s:readbuf, o:mutbuf, left:u64, right:u64, n:u64) -> u64:
    i = 0
    while i < n:
        if byte(s, left + i) != byte(o, right + i):
            return 0
        i = i + 1
    return 1

def equal_hex_source(s:readbuf, text:u64, raw:u64) -> u64:
    i = 0
    while i < 32:
        ch = byte(s, raw + i)
        if byte(s, text + i * 2) != hex_digit(ch >> 4) or byte(s, text + i * 2 + 1) != hex_digit(ch & 15):
            return 0
        i = i + 1
    return 1

def equal_hex_output(s:readbuf, o:mutbuf, text:u64) -> u64:
    i = 0
    while i < 32:
        ch = byte(o, i)
        if byte(s, text + i * 2) != hex_digit(ch >> 4) or byte(s, text + i * 2 + 1) != hex_digit(ch & 15):
            return 0
        i = i + 1
    return 1

def hex_string(s:readbuf, at:u64) -> u64:
    i = 0
    while i < 64:
        ch = byte(s, at + i)
        if (ch < 48 or ch > 57) and (ch < 97 or ch > 102):
            return 0
        i = i + 1
    return 1

def hex_digit(n:u64) -> u64:
    return choose(n < 10, 48 + n, 87 + n)

def compare(s:readbuf, left:u64, ln:u64, right:u64, rn:u64) -> u64:
    i = 0
    while i < ln and i < rn:
        a = byte(s, left + i)
        b = byte(s, right + i)
        if a < b:
            return 1
        if a > b:
            return 2
        i = i + 1
    return choose(ln == rn, 0, choose(ln < rn, 1, 2))

def piece(w:mutbuf, index:u64) -> u64:
    return get(w, 1024 + index * 16)

def piece_size(w:mutbuf, index:u64) -> u64:
    return get(w, 1032 + index * 16)

def uint(s:readbuf, at:u64, n:u64) -> u64:
    i = 0
    value = 0
    while i < n:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def get(w:mutbuf, at:u64) -> u64:
    return word_load(w, at)

def put(w:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(w, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def copy(s:readbuf, o:mutbuf, at:u64, source:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o, at + i, byte(s, source + i))
        i = i + 1
    return 0

"""

