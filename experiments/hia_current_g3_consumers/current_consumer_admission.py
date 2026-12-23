"""Read-only current-G3 consumer and source-packer admission.

The compiler repository is an explicit, unchanged input. These four driver
files are captured separately; they never alter its compiler source inventory.
A CurrentG3 context independently admits all G0/G1/G2/G3 stages once, retains
their actual bytes/custody, and rechecks that custody at each consumer boundary.
It is not a cold/default/whole-product qualification or a target execution.
"""
from __future__ import annotations
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import threading

HERE = Path(__file__).resolve().parent
DRIVER_FILES = (
    "current_consumer_admission.py", "run_current_consumer.py",
    "run_current_source_slot_bridge.py", "test_current_consumer_bindings.py",
)
REQUEST_SCHEMA = "hepta.audit.current-G3-consumer-request.v1"
CHILD_SCHEMA = "hepta.audit.current-G3-consumer-child.v1"
REPORT_SCHEMA = "hepta.audit.current-G3-consumer.v1"
STATUS = "CURRENT_G3_COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
BRIDGE_REQUEST_SCHEMA = "hepta.audit.current-G3-source-bridge-request.v1"
BRIDGE_CHILD_SCHEMA = "hepta.audit.current-G3-source-bridge-child.v1"
BRIDGE_REPORT_SCHEMA = "hepta.audit.current-G3-source-bridge.v1"
BRIDGE_STATUS = "CURRENT_G3_HIA_BRIDGED_CONSUMER_UNEXECUTED"
BUDGETS = {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3}
LIMIT = 1 << 20
BINDING_FIELDS = (
    "source_map_sha256", "driver_source_map_sha256", "corpus_sha256",
    "selection_sha256", "baseline_selection_sha256",
    "baseline_chain_report_sha256", "generations_report_sha256",
    "source_sha256", "workspace_sha256", "partition_sha256",
)
BRIDGE_BINDING_FIELDS = (
    "source_map_sha256", "driver_source_map_sha256", "baseline_chain_report_sha256",
    "generations_report_sha256", "consumer_report_sha256", "packer_report_sha256",
    "packer_selection_sha256", "packer_image_sha256", "bridge_source_sha256",
    "bridge_metadata_sha256", "target_image_sha256", "packet_sha256",
)
BRIDGE_REQUEST_KEYS = frozenset(("schema", "source_root", "driver_root", "budgets",
    "target_image_bytes", "target_entry_offset", *BRIDGE_BINDING_FIELDS))
REQUEST_KEYS = frozenset((
    "schema", "source_root", "driver_root", "namespace", "parts", "entry", "budgets",
    *BINDING_FIELDS,
))

def require(value, message):
    if not value:
        raise ValueError(message)

def digest(raw):
    return sha256(raw).hexdigest()

def document(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate retained JSON member")
            result[key] = value
        return result
    def constant(value):
        raise ValueError("nonfinite retained JSON number: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)

def check_digest(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None

def driver_snapshot(selection, observer):
    names = tuple(sorted(path.name for path in HERE.iterdir() if path.suffix == ".py"))
    require(names == tuple(sorted(DRIVER_FILES)), "closed current consumer driver inventory required")
    require(not any(path.suffix in (".pyc", ".pyo", ".so", ".pyd")
                    or path.name == "__pycache__" for path in HERE.rglob("*")),
            "driver cache or import shadow is not a source identity")
    captures = tuple(selection.capture_file(HERE / name, LIMIT) for name in DRIVER_FILES)
    raw = observer.canonical({"schema": "hepta.audit.current-G3-driver-source-map.v1",
        "root": str(HERE), "files": {item.path.name: {
            "bytes": len(item.raw), "sha256": digest(item.raw)} for item in captures}})
    return raw, captures

def bootstrap(compiler_root, output):
    compiler_root = Path(compiler_root).resolve(strict=True)
    require(compiler_root.is_dir() and not (compiler_root / "experiments/hia_compiler_owners_modular").samefile(HERE),
            "separate immutable compiler repository required")
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode is True,
            "isolated Python without bytecode writes required")
    require(not any(key.startswith("HEPTA_HIA_") for key in os.environ),
            "current consumer refuses ambient native selectors")
    sys.path.insert(0, str(compiler_root))
    chain = importlib.import_module("experiments.hia_compiler_owners_modular.run_recursive_bool_chain")
    require(Path(chain.__file__).resolve() == compiler_root /
            "experiments/hia_compiler_owners_modular/run_recursive_bool_chain.py",
            "compiler import did not originate in the explicit compiler repository")
    observer, transport, selection, _old = chain.bootstrap(Path(output))
    pipeline = importlib.import_module("experiments.hia_compiler_owners_modular.bool_pipeline")
    behavior = importlib.import_module("experiments.hia_compiler_owners_modular.run_behavior")
    require(chain.BUDGETS == BUDGETS and chain.TOTAL_NATIVE_CALLS == 160
            and chain.GENERATIONS == (0, 1, 2, 3)
            and chain.FIXED_POINT_GENERATIONS == (1, 2, 3),
            "original current-G3 lineage and owner budgets required")
    return compiler_root, observer, transport, selection, pipeline, chain, behavior

def validate_request(value, compiler_root):
    require(type(value) is dict and set(value) == REQUEST_KEYS
            and value["schema"] == REQUEST_SCHEMA
            and value["source_root"] == str(compiler_root) and value["driver_root"] == str(HERE)
            and value["entry"] == "f0" and value["budgets"] == BUDGETS
            and type(value["parts"]) is int and 1 <= value["parts"] <= 64
            and type(value["namespace"]) is str and 0 < len(value["namespace"]) <= 80
            and re.fullmatch("[A-Za-z_][A-Za-z_0-9]*", value["namespace"]) is not None
            and all(check_digest(value[key]) for key in BINDING_FIELDS),
            "closed current-G3 consumer source/request/lineage required")

def validate_bridge_request(value, compiler_root):
    require(type(value) is dict and set(value) == BRIDGE_REQUEST_KEYS
            and value["schema"] == BRIDGE_REQUEST_SCHEMA
            and value["source_root"] == str(compiler_root) and value["driver_root"] == str(HERE)
            and value["budgets"] == BUDGETS
            and all(check_digest(value[key]) for key in BRIDGE_BINDING_FIELDS)
            and type(value["target_image_bytes"]) is int
            and 256 <= value["target_image_bytes"] < LIMIT
            and type(value["target_entry_offset"]) is int
            and 256 <= value["target_entry_offset"] <= value["target_image_bytes"] - 13,
            "closed current-G3 source-packer request and slot extent required")

def bind_owner(folder, declared, observer, selection, *, command_tail=None):
    """A successful summary cannot override the original supervisor receipt."""
    receipt = selection.capture_file(folder / "owner.json", 1 << 20)
    request = selection.capture_file(folder / "owner.json.request.json", 65536)
    implementation = selection.capture_file(observer.ROOT / "tools/hia_selfhost_process_owner.py", LIMIT)
    raw, wanted = document(receipt.raw), document(request.raw)
    require(type(raw) is dict and type(wanted) is dict
            and declared == {**raw, "receipt_sha256": digest(receipt.raw), "supervisor_returncode": 0}
            and observer.owner_completed(declared)
            and raw["request_sha256"] == digest(request.raw)
            and raw["implementation_sha256"] == wanted["implementation_sha256"] == digest(implementation.raw)
            and raw["schema"] == wanted["schema"]
            and wanted["cwd"] == str(folder)
            and wanted["qualification_seconds"] == 20 and wanted["cleanup_seconds"] == 3
            and wanted["receipt_path"] == str(folder / "owner.json")
            and wanted["stdout_path"] == str(folder / "child.stdout.raw")
            and wanted["stderr_path"] == str(folder / "child.stderr.raw")
            and type(wanted["started_ns"]) is int and type(wanted["deadline_ns"]) is int
            and wanted["deadline_ns"] - wanted["started_ns"] == 20_000_000_000,
            "actual original owner receipt/request differs from its successful summary")
    if command_tail is not None:
        require(type(wanted["command"]) is list and len(wanted["command"]) == 10
                and wanted["command"][1:3] == ["-I", "-B"]
                and wanted["command"][3:] == list(command_tail),
                "owner command does not select the pinned current driver and request")
    for item in (receipt, request, implementation):
        item.recheck()
    return (receipt, request, implementation)

class EvidenceTree:
    """Digest-only physical custody for all original files, including mutable backings."""
    def __init__(self, root, selection):
        self.root, self.selection = Path(root).resolve(strict=True), selection
        self.files = {}
        for path in self._paths():
            item = selection.capture_file(path, (64 << 20) + 96)
            self.files[path.relative_to(self.root).as_posix()] = (
                item.identity, len(item.raw), digest(item.raw))
        self.recheck()

    def _paths(self):
        import stat
        paths = []
        for path in self.root.rglob("*"):
            mode = path.lstat().st_mode
            require(stat.S_ISDIR(mode) or stat.S_ISREG(mode),
                    "nonordinary member in admitted generation evidence")
            if stat.S_ISREG(mode):
                paths.append(path)
        require(0 < len(paths) <= 8192, "bounded complete generation evidence inventory required")
        return tuple(sorted(paths))

    def recheck(self):
        paths = self._paths()
        require({path.relative_to(self.root).as_posix() for path in paths} == set(self.files),
                "admitted generation evidence file inventory changed")
        for path in paths:
            identity, size, expected = self.files[path.relative_to(self.root).as_posix()]
            item = self.selection.capture_file(path, size)
            require(item.identity == identity and len(item.raw) == size and digest(item.raw) == expected,
                    "original generation file bytes or custody changed: " + str(path))

class CurrentG3:
    """One strict 160-stage admission, reusable only while every capture is stable."""
    def __init__(self, compiler_root, baseline, baseline_sha, generations, generations_sha, scratch):
        self.root, self.observer, self.transport, self.selection, self.pipeline, self.chain, self.behavior = \
            bootstrap(compiler_root, scratch)
        require(check_digest(baseline_sha) and check_digest(generations_sha),
                "explicit complete baseline and generation report digests required")
        self.baseline = Path(baseline).resolve(strict=True)
        self.generations = Path(generations).resolve(strict=True)
        self.baseline_sha, self.generations_sha = baseline_sha, generations_sha
        trees = (EvidenceTree(self.baseline, self.selection), EvidenceTree(self.generations, self.selection))
        self.pins, source_captures = self.chain.snapshot(self.observer, self.selection)
        self.driver_pins, driver_captures = driver_snapshot(self.selection, self.observer)
        from experiments.hia_compiler_owners_modular.recursive_bool_generations import admit
        self.corpus, self.selected, images, captures = admit(self.generations, generations_sha,
            self.baseline, baseline_sha, self.pins, self.observer, self.transport, self.selection, self.chain)
        self.images = dict(images)
        self._bound_state = (self.root, self.baseline, self.generations, baseline_sha, generations_sha,
            self.pins, self.driver_pins, self.corpus, self.selected, tuple(sorted(self.images.items())))
        extra = []
        for generation in self.chain.GENERATIONS:
            for role in self.selection.ROLES:
                folder = self.generations / ("G" + str(generation) + "-" + role)
                stage = self.selection.capture_file(folder / "report.json", 2 << 20)
                extra.extend(bind_owner(folder, document(stage.raw)["owner"],
                    self.observer, self.selection))
                extra.append(stage)
        self.captures = (*source_captures, *driver_captures, *captures, *extra, *trees)
        self.recheck()

    def recheck(self):
        require((self.root, self.baseline, self.generations, self.baseline_sha, self.generations_sha,
            self.pins, self.driver_pins, self.corpus, self.selected, tuple(sorted(self.images.items()))) == self._bound_state,
            "shared current-G3 context lineage or image bytes changed")
        for capture in self.captures:
            capture.recheck()
        require(self.chain.snapshot(self.observer, self.selection)[0] == self.pins,
                "admitted compiler inventory changed")
        require(driver_snapshot(self.selection, self.observer)[0] == self.driver_pins,
                "current consumer driver inventory changed")

    def handoff(self):
        self.recheck()
        return {"source-map.json": self.pins, "driver-source-map.json": self.driver_pins,
            "corpus.json": self.corpus, "selected-owners.json": self.selected, **self.images}


class _PreparationReader:
    """Read the scope's retained shared bytes, without replacing selection."""
    def __init__(self, admission):
        self.admission = admission

    def __getattr__(self, name):
        return getattr(self.admission.context.selection, name)

    def capture_file(self, path, maximum):
        return self.admission.capture_file(path, maximum)


class _PreparationAdmission:
    """One synchronous prepare, with full admission before and after reuse.

    No serialized request or path/digest can assert this authority. Original
    consumer admissions, physical captures and every native owner stay intact.
    """
    def __init__(self, context):
        require(type(context) is CurrentG3, "actual current-G3 preparation context required")
        self.context, self.state = context, "new"
        self.reader = _PreparationReader(self)
        self.files, self.origins, self.records = {}, {}, []
        self.record_ids = set()

    def _active(self):
        require(self.state == "active" and self.pid == os.getpid()
            and self.thread == threading.get_ident()
            and getattr(self.context, "_preparation_admission", None) is self
            and type(self.reader) is _PreparationReader and self.reader.admission is self,
            "preparation admission is inactive, nested or belongs to another owner")

    def _record(self, item):
        if item is self.context or id(item) in self.record_ids:
            return
        selection = self.context.selection
        if type(item) is selection.FrozenFile:
            require(type(item.raw) is bytes and type(item.identity) is tuple
                and all(type(value) is int for value in item.identity),
                "exact retained byte/custody types required")
            previous = self.files.get(item.path)
            if previous is not None:
                require(previous.raw == item.raw and previous.identity == item.identity,
                        "two captures disagree on the original shared input")
            self.files.setdefault(item.path, item)
            record = ("file", item, item.path, item.raw, item.identity)
        elif type(item) is EvidenceTree:
            require(type(item.files) is dict and all(type(name) is str and type(value) is tuple
                and len(value) == 3 and type(value[0]) is tuple
                and all(type(part) is int for part in value[0])
                and type(value[1]) is int and value[1] >= 0 and check_digest(value[2])
                for name, value in item.files.items()), "closed original evidence custody table required")
            record = ("tree", item, item.root, item.selection, item.files, tuple(sorted(item.files.items())))
        else:
            raise ValueError("UNKNOWN retained capture type in preparation admission")
        self.records.append(record)
        self.record_ids.add(id(item))

    def retain(self, captures):
        self._active()
        for item in captures:
            self._record(item)

    def _check_records(self):
        for record in self.records:
            kind, item = record[:2]
            if kind == "file":
                require(type(item) is self.context.selection.FrozenFile
                    and item.path is record[2] and item.raw is record[3] and item.identity is record[4],
                    "retained immutable shared file was replaced")
            else:
                require(type(item) is EvidenceTree and item.root is record[2]
                    and item.selection is record[3] and item.files is record[4]
                    and len(item.files) == len(record[5])
                    and all(name in item.files and item.files[name] is value for name, value in record[5]),
                    "original shared evidence custody table was replaced or edited")

    def check_context(self, context):
        self._active()
        require(context is self.context and type(context) is CurrentG3,
                "preparation admission used with a different context")
        require(all(getattr(context, name) is value for name, value in self.references.items())
            and context.images is self.images_object and len(context.images) == len(self.images)
            and all(name in context.images and context.images[name] is value for name, value in self.images),
            "preparation lineage, modules, images or capture objects changed")
        for name, module, module_name, filename, spec, origin in self.modules:
            require(getattr(context, name) is module and module.__name__ == module_name
                and sys.modules.get(module_name) is module
                and module.__file__ == filename and module.__spec__ is spec
                and (None if spec is None else spec.origin) == origin,
                "preparation source module identity changed")
        require(context.selection.capture_file is self.capture_implementation
            and type(context).recheck is self.context_recheck
            and type(context).handoff is self.context_handoff
            and context.selection.FrozenFile is self.frozenfile_type
            and self.frozenfile_type.recheck is self.frozenfile_recheck
            and EvidenceTree.recheck is self.tree_recheck and EvidenceTree._paths is self.tree_paths
            and admit_consumer is self.consumer_admission,
            "preparation admission implementation changed")
        self._check_records()

    def __enter__(self):
        require(self.state == "new" and getattr(self.context, "_preparation_admission", None) is None,
                "preparation admission cannot be nested or reused")
        self.context.recheck()
        self.pid, self.thread = os.getpid(), threading.get_ident()
        names = ("root", "baseline", "generations", "baseline_sha", "generations_sha",
                 "pins", "driver_pins", "corpus", "selected", "_bound_state", "captures",
                 "observer", "transport", "selection", "pipeline", "chain", "behavior")
        self.references = {name: getattr(self.context, name) for name in names}
        require(type(self.context.captures) is tuple, "original immutable capture roster required")
        self.images_object, self.images = self.context.images, tuple(sorted(self.context.images.items()))
        require(type(self.context.images) is dict
            and all(type(name) is str and type(value) is bytes for name, value in self.images),
            "immutable admitted image bytes required")
        self.capture_implementation = self.context.selection.capture_file
        self.context_recheck, self.context_handoff = type(self.context).recheck, type(self.context).handoff
        self.consumer_admission = admit_consumer
        self.frozenfile_type = self.context.selection.FrozenFile
        self.frozenfile_recheck = self.frozenfile_type.recheck
        self.tree_recheck, self.tree_paths = EvidenceTree.recheck, EvidenceTree._paths
        self.modules = []
        self.context._preparation_admission, self.state = self, "active"
        try:
            self.retain(self.context.captures)
            for name in ("observer", "transport", "selection", "pipeline", "chain", "behavior"):
                module = getattr(self.context, name)
                filename, spec = module.__file__, module.__spec__
                require(type(filename) is str and sys.modules.get(module.__name__) is module,
                        "actual registered source module required")
                path = Path(filename).resolve(strict=True)
                require(path.is_relative_to(self.context.root), "source module outside current compiler root")
                self._record(self.capture_implementation(path, LIMIT))
                self.modules.append((name, module, module.__name__, filename, spec, None if spec is None else spec.origin))
            self.initial_handoff = {"source-map.json": self.context.pins,
                "driver-source-map.json": self.context.driver_pins, "corpus.json": self.context.corpus,
                "selected-owners.json": self.context.selected, **dict(self.images)}
            self.check_context(self.context)
            return self
        except BaseException:
            self.state = "closed"
            if getattr(self.context, "_preparation_admission", None) is self:
                del self.context._preparation_admission
            raise

    def capture_file(self, path, maximum):
        self.check_context(self.context)
        require(isinstance(path, Path) and path.is_absolute() and path.resolve(strict=True) == path
            and type(maximum) is int and maximum >= 0, "original bounded absolute capture required")
        previous = self.files.get(path)
        if previous is not None:
            require(len(previous.raw) <= maximum, "shared input exceeds the original caller bound")
            previous.recheck()
            return previous
        item = self.capture_implementation(path, maximum)
        # Earlier tree admission pins identity as well as bytes. Newly consistent
        # metadata or an equal-byte replacement inode cannot become a new origin.
        shared = False
        for record in self.records:
            if record[0] == "tree" and path.is_relative_to(record[2]):
                name = path.relative_to(record[2]).as_posix()
                old = dict(record[5]).get(name)
                require(old is not None and item.identity == old[0]
                    and len(item.raw) == old[1] and digest(item.raw) == old[2],
                    "shared origin changed after its complete admission")
                shared = True
        if shared or path.is_relative_to(self.context.root):
            self._record(item)
        self.check_context(self.context)
        return item

    def handoff(self):
        self.check_context(self.context)
        return dict(self.initial_handoff)

    def current_origin(self, folder, expected_sha):
        self.check_context(self.context)
        require(check_digest(expected_sha), "explicit original consumer digest required")
        folder = Path(folder).resolve(strict=True)
        key = (folder, expected_sha)
        if key not in self.origins:
            require(len(self.origins) < 186, "complete package origin domain exceeded")
            image, abi, captures = self.consumer_admission(self.context, folder, expected_sha)
            require(type(image) is bytes and type(abi) is dict and type(captures) is tuple,
                    "actual immutable origin image, ABI and capture roster required")
            abi_raw = (json.dumps(abi, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
            self.retain(captures)
            self.origins[key] = (image, abi_raw, captures)
        image, abi_raw, captures = self.origins[key]
        for capture in captures:
            recheck_capture(self.context, capture, admission=self)
        self.check_context(self.context)
        return image, document(abi_raw), captures

    def __exit__(self, kind, value, traceback):
        try:
            self.check_context(self.context)
            seen = set()
            for record in self.records:
                item = record[1]
                if id(item) not in seen:
                    seen.add(id(item))
                    item.recheck()
        finally:
            self.state = "closed"
            if getattr(self.context, "_preparation_admission", None) is self:
                del self.context._preparation_admission
            # The caller returns only after this original full byte, inode,
            # source-inventory and lineage check also succeeds.
            self.context.recheck()
        return False


def prepare_admission(context):
    return _PreparationAdmission(context)


def admission_selection(context, admission=None):
    if admission is None:
        return context.selection
    check_context(context, admission=admission)
    return admission.reader


def admission_handoff(context, admission=None):
    if admission is None:
        return context.handoff()
    check_context(context, admission=admission)
    return admission.handoff()


def admit_current_origin(context, folder, expected_sha, admission=None):
    if admission is None:
        return admit_consumer(context, folder, expected_sha)
    check_context(context, admission=admission)
    return admission.current_origin(folder, expected_sha)


def recheck_capture(context, capture, admission=None):
    if admission is not None and capture is context:
        check_context(context, admission=admission)
    else:
        if admission is not None:
            check_context(context, admission=admission)
        capture.recheck()


def check_context(context, *, admission=None):
    require(type(context) is CurrentG3, "actual independently admitted current-G3 context required")
    if admission is None:
        context.recheck()
    else:
        require(type(admission) is _PreparationAdmission, "exact preparation admission required")
        admission.check_context(context)

def validate_child(observed, request, request_raw, observer):
    require(type(observed) is dict and observed["schema"] == CHILD_SCHEMA
            and observed["status"] == STATUS and observed["error"] is None
            and observed["request_sha256"] == digest(request_raw)
            and all(observed[key] == request[key] for key in BINDING_FIELDS)
            and observed["retained_inputs_unchanged"] is True
            and observed["target_image_loaded"] is False and observed["target_image_executed"] is False
            and type(observed["completed_native_calls"]) is int
            and observed["completed_native_calls"] == len(observed["observations"]) == 2 * request["parts"] + 2,
            "complete current-G3 child input/count/custody binding differs")

def reconcile_compile(folder, observed, selected, workspace, observer, transport, selection, behavior):
    from experiments.hia_compiler_owners_modular.run_recursive_bool_behavior import check_slots
    from experiments.hia_compiler_owners_modular.bool_products import reconcile_compiled_result
    metadata = document(selected)["owners"]
    calls = behavior.call_selection(selection, {row["role"]: row["image_sha256"] for row in metadata})
    mutable = observer.reconcile_mutable_files(folder, observed, calls)
    check_slots(observed, selected, observer)
    products = reconcile_compiled_result(folder, observed, calls, transport, "f0", workspace)
    return mutable, products

def admit_consumer(context, folder, expected_sha, *, require_slot_abi=True):
    """Return the exact internal-slot image, original ABI and recheckable captures."""
    check_context(context)
    require(check_digest(expected_sha), "explicit consumer report digest required")
    folder = Path(folder).resolve(strict=True)
    observer, selection = context.observer, context.selection
    captures = [EvidenceTree(folder, selection)]
    def take(name, limit):
        value = selection.capture_file(folder / name, limit)
        captures.append(value)
        return value
    report_file = take("report.json", 2 << 20)
    require(digest(report_file.raw) == expected_sha, "selected consumer report differs")
    report = document(report_file.raw)
    request_file, child_file = take("request.json", 65536), take("native-result.json", 2 << 20)
    request, observed = document(request_file.raw), document(child_file.raw)
    validate_request(request, context.root)
    validate_child(observed, request, request_file.raw, observer)
    require(report["schema"] == REPORT_SCHEMA and report["status"] == STATUS
            and report["source_root"] == str(context.root) and report["driver_root"] == str(HERE)
            and report["whole_product_native_complete"] is False
            and report["ordinary_compiler_profile_changed"] is False
            and report["child"] == observed
            and report["request_sha256"] == digest(request_file.raw)
            and report["native_report_sha256"] == digest(child_file.raw)
            and all(report[key] == request[key] for key in BINDING_FIELDS)
            and report["baseline_chain_report_sha256"] == context.baseline_sha
            and report["generations_report_sha256"] == context.generations_sha
            and report["budgets_per_owned_process"] == BUDGETS
            and report["target_image_loaded"] is False and report["target_image_executed"] is False
            and report["classic_six_argument_entry_provided"] is False
            and report["completed_native_calls"] == observed["completed_native_calls"],
            "current consumer original report differs")
    tail = [str(HERE / "run_current_consumer.py"), "--compiler-root", str(context.root),
        "--child", str(folder / "request.json"), "--request-sha256", digest(request_file.raw)]
    captures.extend(bind_owner(folder, report["owner"], observer, selection, command_tail=tail))
    for name, expected in context.handoff().items():
        bound = observer.MAX_PIN_BYTES if name == "source-map.json" else 8 << 20
        require(take(name, bound).raw == expected, "current consumer actual predecessor handoff differs: " + name)
    source, workspace, facts = take("input.hepta", LIMIT), take("workspace.json", 8 << 20), take("partition.json", 2 << 20)
    require(digest(source.raw) == request["source_sha256"]
            and digest(workspace.raw) == request["workspace_sha256"]
            and digest(facts.raw) == request["partition_sha256"],
            "retained complete consumer bytes differ")
    from experiments.hia_compiler_owners_modular import run_bool_consumer as consumer
    exact_workspace, exact_facts = consumer.partition(source.raw, request["namespace"], request["parts"])
    require((workspace.raw, facts.raw) == (exact_workspace, exact_facts),
            "complete original consumer source no longer derives its workspace")
    consumer.bind_partition(workspace.raw, facts.raw, request["namespace"], request["parts"])
    mutable, products = reconcile_compile(folder, observed, context.selected, workspace.raw,
        observer, context.transport, selection, context.behavior)
    require(report["mutable_files_reconciled"] == mutable
            and report["native_products_bound_to_actual_outputs"] == products,
            "consumer original product reconciliation differs")
    image, linked, descriptor = take("compiled.elf", LIMIT), take("compiled.linked", 8 << 20), take("compiled.abi", 65536)
    abi = observed["result"]["entry"]
    require(abi == report["entry"] and abi["image_sha256"] == digest(image.raw)
            and abi["payload_sha256"] == digest(linked.raw)
            and abi["descriptor_sha256"] == digest(descriptor.raw)
            and report["linked_image_sha256"] == digest(image.raw)
            and report["linked_payload_sha256"] == digest(linked.raw),
            "actual consumer image, payload and ABI descriptor differ")
    if require_slot_abi:
        from experiments.hia_compiler_owners_modular import generate_slot_bridge as bridge
        require(abi["parameters"] == ["readbuf", "mutbuf", "mutbuf"] and abi["returns"] == ["u32"]
                and abi["effects"] == ["read", "write", "trap"]
                and 256 <= len(image.raw) <= bridge.MAX_IMAGE_BYTES
                and type(abi["callable_offset"]) is int and 256 <= abi["callable_offset"] <= len(image.raw) - 13,
                "exact three-buffer/u32 slot target ABI required")
    for item in captures:
        item.recheck()
    context.recheck()
    return image.raw, abi, (context, *captures)

def packer_metadata(report, report_sha):
    return {"role": "slot_packer", "kind": "modular_successor",
        "image_sha256": report["entry"]["image_sha256"],
        "image_bytes": report["child"]["result"]["linked_image_bytes"],
        "entry_offset": report["entry"]["callable_offset"],
        "source_sha256": report["source_sha256"], "origin_report_sha256": report_sha,
        "workspace_sha256": report["workspace_sha256"]}

def packed_bytes(target, abi, bridge):
    require(type(target) is bytes and 256 <= len(target) <= bridge.MAX_IMAGE_BYTES,
            "complete bounded admitted target required")
    prefix, hole = bridge.template()
    prefix = bytearray(prefix)
    struct.pack_into("<I", prefix, hole, bridge.PREFIX_BYTES + abi["callable_offset"] - hole - 4)
    return bytes(prefix) + target

def reconcile_packer(folder, observed, request, packed, selected, packer_abi, suite, observer, selection, behavior):
    require(observed["schema"] == BRIDGE_CHILD_SCHEMA and observed["status"] == BRIDGE_STATUS
            and observed["error"] is None and observed["retained_inputs_unchanged"] is True
            and observed["target_image_loaded"] is False and observed["target_image_executed"] is False
            and observed["completed_native_calls"] == len(observed["observations"]) == len(suite) == 25
            and observed["outcomes"] == [{"name": name, "result": result, "output_capacity": capacity}
                for name, _raw, capacity, result in suite]
            and all(observed[key] == request[key] for key in (
                "source_map_sha256", "driver_source_map_sha256", "baseline_chain_report_sha256",
                "generations_report_sha256", "consumer_report_sha256", "packer_report_sha256",
                "packer_selection_sha256", "bridge_source_sha256", "target_image_sha256", "packet_sha256")),
            "complete source-packer child lineage and all 25 outcomes required")
    metadata = document(selected)
    calls = behavior.call_selection(selection, {"slot_packer": metadata["image_sha256"]})
    count = observer.reconcile_mutable_files(folder, observed, calls)
    captures = []
    for index, (row, case) in enumerate(zip(observed["observations"], suite, strict=True)):
        name, raw, capacity, wanted = case
        output = selection.capture_file(folder / row["output_storage"], LIMIT + 32)
        workspace = selection.capture_file(folder / row["workspace_storage"], LIMIT + 32)
        source = selection.capture_file(folder / ("call-" + str(index).zfill(3) + ".input.bin"), LIMIT)
        expected = packed + b"\xa5" * (capacity - wanted) if wanted < 0xfffffffe else b"\xa5" * capacity
        require(row["sequence"] == index and row["role"] == "slot_packer"
                and row["owner_selection_sha256"] == digest(selected)
                and row["entry_offset"] == packer_abi["callable_offset"] and row["C_status"] == 0
                and row["ABI"] == "three-logical-16-byte-slots-and-result"
                and row["RAX_meaning"] == "C_wrapper_status"
                and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                    "slots_unchanged", "result_slot_guards_unchanged", "actual_backings_disjoint"))
                and row["source_sha256"] == digest(raw) and row["source_bytes"] == len(raw)
                and source.raw == raw and row["output_bytes"] == capacity
                and row["workspace_bytes"] == LIMIT
                and row["output_initial_sha256"] == digest(b"\xa5" * capacity)
                and row["workspace_initial_sha256"] == digest(bytes(LIMIT))
                and workspace.raw[16:-16] == bytes(LIMIT)
                and row["core_u32"] == wanted and output.raw[16:-16] == expected,
                "source-packer control differs from its actual guarded bytes: " + name)
        captures.extend((output, workspace, source))
    for item in captures:
        item.recheck()
    return count, tuple(captures)

def admit_bridge(context, folder, expected_sha, consumer_folder, consumer_sha, packer_folder, packer_sha):
    """Return classic entry-zero bytes, original f0/lineage metadata and captures."""
    check_context(context)
    target, abi, consumer_captures = admit_consumer(context, consumer_folder, consumer_sha)
    packer, packer_abi, packer_captures = admit_consumer(context, packer_folder, packer_sha)
    folder, packer_folder = Path(folder).resolve(strict=True), Path(packer_folder).resolve(strict=True)
    observer, selection = context.observer, context.selection
    from experiments.hia_compiler_owners_modular import generate_slot_bridge as bridge
    from experiments.hia_compiler_owners_modular.run_source_slot_bridge import cases
    captures = [*consumer_captures, *packer_captures, EvidenceTree(folder, selection)]
    def take(name, limit):
        value = selection.capture_file(folder / name, limit)
        captures.append(value)
        return value
    report_file, request_file, child_file = take("bridge.json", 2 << 20), take("request.json", 65536), take("native-result.json", 2 << 20)
    report, request, observed = map(document, (report_file.raw, request_file.raw, child_file.raw))
    validate_bridge_request(request, context.root)
    require(check_digest(expected_sha) and digest(report_file.raw) == expected_sha
            and report["schema"] == BRIDGE_REPORT_SCHEMA and report["status"] == BRIDGE_STATUS
            and report["child"] == observed
            and report["request_sha256"] == digest(request_file.raw) == observed["request_sha256"]
            and report["native_report_sha256"] == digest(child_file.raw)
            and all(report[key] == request[key] for key in BRIDGE_BINDING_FIELDS)
            and report["source_root"] == str(context.root) and report["driver_root"] == str(HERE)
            and report["whole_product_native_complete"] is False
            and request["schema"] == BRIDGE_REQUEST_SCHEMA and request["source_root"] == str(context.root)
            and request["driver_root"] == str(HERE) and request["budgets"] == BUDGETS
            and report["budgets_per_owned_process"] == BUDGETS
            and request["baseline_chain_report_sha256"] == context.baseline_sha
            and request["generations_report_sha256"] == context.generations_sha
            and request["consumer_report_sha256"] == consumer_sha and request["packer_report_sha256"] == packer_sha
            and report["target_image_loaded"] is False and report["target_image_executed"] is False,
            "current source bridge original lineage/report differs")
    tail = [str(HERE / "run_current_source_slot_bridge.py"), "--compiler-root", str(context.root),
        "--child", str(folder / "request.json"), "--request-sha256", digest(request_file.raw)]
    captures.extend(bind_owner(folder, report["owner"], observer, selection, command_tail=tail))
    require(take("source-map.json", observer.MAX_PIN_BYTES).raw == context.pins
            and take("driver-source-map.json", 65536).raw == context.driver_pins,
            "bridge compiler/driver source inventory differs")
    origin = selection.capture_file(packer_folder / "report.json", 2 << 20)
    captures.append(origin)
    packer_report = document(origin.raw)
    selected = observer.canonical(packer_metadata(packer_report, packer_sha))
    require(take("packer-origin-report.json", 2 << 20).raw == origin.raw
            and digest(packer) == request["packer_image_sha256"]
            and take("packer.selected.bin", LIMIT).raw == packer
            and take("packer-selection.json", 65536).raw == selected
            and digest(selected) == request["packer_selection_sha256"],
            "source bridge actual packer product/selection differs")
    source, metadata = bridge.document()
    packer_input = selection.capture_file(packer_folder / "input.hepta", LIMIT)
    captures.append(packer_input)
    require(take("slot_bridge.hepta", LIMIT).raw == source
            and document(take("slot_bridge.json", 65536).raw) == metadata
            and digest(take("slot_bridge.json", 65536).raw) == request["bridge_metadata_sha256"]
            and packer_report["source_sha256"] == digest(source)
            and packer_input.raw == source
            and request["bridge_source_sha256"] == digest(source),
            "complete source-compiled HIA packer required")
    packet = struct.pack("<4Q", bridge.MAGIC, 1, len(target), abi["callable_offset"]) + target
    require(take("input.packet", LIMIT + 32).raw == packet
            and request["packet_sha256"] == digest(packet)
            and request["target_image_sha256"] == digest(target)
            and request["target_image_bytes"] == len(target)
            and request["target_entry_offset"] == abi["callable_offset"],
            "bridge target does not equal its admitted complete consumer")
    packed = take("consumer.classic.bin", LIMIT)
    require(packed.raw == packed_bytes(target, abi, bridge)
            and report["image_sha256"] == digest(packed.raw) and report["image_bytes"] == len(packed.raw)
            and report["classic_entry_offset"] == 0 and report["completed_native_calls"] == 25
            and report["all_target_image_bytes_preserved"] is True
            and report["actual_HIA_packer_emitted_prefix_and_copy"] is True,
            "published classic image is not the actual complete prefix and target")
    count, mutable_captures = reconcile_packer(folder, observed, request, packed.raw, selected,
        packer_abi, cases(packet, bridge), observer, selection, context.behavior)
    require(report["owned_mutable_files_reconciled"] == count, "bridge original mutable file count differs")
    captures.extend(mutable_captures)
    for item in captures:
        item.recheck()
    context.recheck()
    consumer_origin = selection.capture_file(Path(consumer_folder).resolve(strict=True) / "report.json", 2 << 20)
    require(digest(consumer_origin.raw) == consumer_sha, "consumer origin changed before ABI publication")
    captures.append(consumer_origin)
    consumer_report = document(consumer_origin.raw)
    metadata = {"classic_entry_offset": 0,
        "classic_parameters": ["pointer", "u64", "pointer", "u64", "pointer", "u64"],
        "original_f0_ABI": abi, "source_sha256": consumer_report["source_sha256"],
        "workspace_sha256": consumer_report["workspace_sha256"],
        "partition_sha256": consumer_report["partition_sha256"],
        "consumer_report_sha256": consumer_sha, "packer_report_sha256": packer_sha,
        "bridge_report_sha256": expected_sha, "image_sha256": digest(packed.raw),
        "baseline_chain_report_sha256": context.baseline_sha,
        "generations_report_sha256": context.generations_sha,
        "compiler_selection_sha256": digest(context.selected), "driver_source_map_sha256": digest(context.driver_pins),
        "all_160_predecessor_calls_admitted": True, "target_executed_by_admission": False}
    return packed.raw, metadata, (context, *captures)

