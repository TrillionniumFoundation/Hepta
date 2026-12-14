"""Capture current c6 inputs while retaining the complete frozen comparison.

Historical bytes are explicit data buffers. They are never substituted into a
physical capture and do not qualify current Python semantics or native execution.
The current native contract is checked by its original source-domain validator.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import gzip
import json
from pathlib import Path, PurePosixPath
import sys
from types import CodeType, FunctionType, ModuleType, SimpleNamespace

from tools import hia_current_prepare_source_generation as retained
from tools import hia_release_contract as release_contract

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_c6_source_generation.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
HISTORY = "docs/hia_current_constructor_prepare_evidence/source-history.json.gz"
HISTORY_SCHEMA = "hepta.hia.current-prepare-c6-frozen-source-history.v1"
PATHS = (
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "hepta/hia_core_admission_sources.py",
    "hepta/hia_nominal_program_native.py",
    "hepta/hia_nominal_program_observation.py",
    "hepta/hia_verified_input_identity.py",
    "tools/hia_selfhost_contract.py",
)
FROZEN = {
    "docs/HIA_SELFHOST_CORE_SUPPORT.json": {"bytes": 371742, "sha256": "996012f5734fab2d0ab9816aab7afe24eda6c6122ae618fd34b71ba1da8c0051"},
    "hepta/hia_core_admission_sources.py": {"bytes": 2109, "sha256": "ebec5fd12a6031bf90dae9081b0c053c821a67b8fcd5561a3ef1ed9b811f4e1b"},
    "hepta/hia_nominal_program_native.py": {"bytes": 30668, "sha256": "dff758e6b0aa2d96b2609e16dbdafe839591dd688a4506985bc28f3f309b196b"},
    "hepta/hia_nominal_program_observation.py": {"bytes": 8721, "sha256": "8782cf7052e18510336cc46724bb5d458cd337ea0d58e02aad3f76937bf9bea5"},
    "hepta/hia_verified_input_identity.py": {"bytes": 8949, "sha256": "88da8fef5671913cf9bdce47a1751e1cfdb0d8790f597ffb743c27420938ccd0"},
    "tools/hia_selfhost_contract.py": {"bytes": 399812, "sha256": "d9727456b7f0abbb303cf1dc479fcc6cd518761b087599ec816e80cd1f642014"},
}
# The old six native admission/metadata relations and all their guards remain.
NATIVE_PATHS = retained.NATIVE_PATHS
products = retained.products
retained_physical = retained.retained_physical
support = retained.support
require, pin, canonical = products.require, products.pin, products.canonical
HISTORY_AUTHOR = "tools/generate_hia_current_prepare_c6_source_history.py"
CAPTURE_SOURCE = "tests/hia_current_caller_input_profile.py"
CAPTURE_PIN = {"bytes": 18504,
               "sha256": "d592c7453e429858be8dcae5c3b6e04dc4572fc1942aadefa520d39e0306bf41"}
NATIVE_CHECK_SOURCES = (
    "tools/hia_release_contract.py", "tools/hia_native_worker_source_authority.py",
    "tools/generate_hia_source_release_cold_admit.py", "tools/hia_selfhost_contract.py",
    "tools/hia_enum_workspace_native_profile.py",
    "tools/hia_enum_workspace_source_successor.py",
    "tests/fixtures/hia_enum_workspace_source_successor_v1.json")
UNIFIED_NATIVE_CHECK_SOURCES = (*NATIVE_CHECK_SOURCES,
    "tools/hia_unified_runtime_native_profile.py",
    "tools/hia_unified_runtime_source_successor.py",
    "tests/fixtures/hia_unified_runtime_source_successor_v1.json")
SOURCES = tuple(dict.fromkeys((SELF, HISTORY, HISTORY_AUTHOR, CAPTURE_SOURCE, *UNIFIED_NATIVE_CHECK_SOURCES,
    release_contract.NATIVE_AUTHORITY, *retained.SOURCES)))



def _author_value(value, seen, held):
    """Snapshot mutable author data without invoking user equality methods."""
    kind = type(value)
    if kind in (type(None), bool, int, str, bytes):
        return (kind, value)
    if kind is float:
        return (kind, value.hex())
    held.append(value)
    if id(value) in seen:
        return ("recursive", kind, id(value))
    seen = seen | {id(value)}
    if kind in (tuple, list):
        return (kind, tuple(_author_value(item, seen, held) for item in value))
    if kind is dict:
        return (kind, tuple((_author_value(key, seen, held),
                             _author_value(item, seen, held)) for key, item in value.items()))
    if kind in (set, frozenset):
        rows = [_author_value(item, seen, held) for item in value]
        return (kind, tuple(sorted(rows, key=repr)))
    if kind is FunctionType:
        return (kind, id(value), id(value.__code__), value.__code__,
                _author_value(value.__defaults__, seen, held),
                _author_value(value.__kwdefaults__, seen, held),
                tuple(_author_value(cell.cell_contents, seen, held)
                      for cell in (value.__closure__ or ())))
    if kind is type:
        return (kind, id(value), tuple(id(item) for item in value.__mro__),
                tuple((name, _author_value(item, seen, held))
                      for name, item in vars(value).items()))
    if kind in (staticmethod, classmethod):
        return (kind, id(value), _author_value(value.__func__, seen, held))
    if kind is property:
        return (kind, id(value),
                _author_value(value.fget, seen, held),
                _author_value(value.fset, seen, held),
                _author_value(value.fdel, seen, held),
                _author_value(value.__doc__, seen, held))
    # Modules, immutable code/regex objects and external types retain their
    # actual object identity. Strong references above prohibit id reuse.
    return ("identity", kind, id(value))


def _observed_author_value(original, value, seen, held, _operations=(
        type, id, tuple, list, dict, set, frozenset, type(None), bool, int,
        str, bytes, float, FunctionType, staticmethod, classmethod, property,
        vars, NameError, _author_value, _author_value.__code__, _author_value.__defaults__,
        _author_value.__kwdefaults__, _author_value.__closure__)):
    """Build the full current snapshot; leave the caller's equality intact.

    The original callable is selected before the value expression. No frozen
    operand is inspected here. All live fields and strong references keep
    their order. Reflective children use the retained callable; subsequent
    fields resolve changed globals at their original evaluation points.
    Nothing is retained beyond this one invocation.
    """
    (kind_of, identity, tuple_kind, list_kind, dict_kind, set_kind,
     frozenset_kind, none_kind, bool_kind, int_kind, str_kind, bytes_kind,
     float_kind, function_kind, static_kind, class_kind, property_kind,
     attributes, name_error, retained, code, defaults, kwdefaults, closure) = _operations
    if original is not retained or kind_of(seen) is not set_kind \
            or kind_of(held) is not list_kind:
        return original(value, seen, held)
    namespace, builtins = original.__globals__, original.__builtins__
    if kind_of(namespace) is not dict_kind or kind_of(builtins) is not dict_kind:
        return original(value, seen, held)
    lookups = (
        ("type", kind_of), ("id", identity), ("tuple", tuple_kind),
        ("list", list_kind), ("dict", dict_kind), ("set", set_kind),
        ("frozenset", frozenset_kind), ("bool", bool_kind), ("int", int_kind),
        ("str", str_kind), ("bytes", bytes_kind), ("float", float_kind),
        ("FunctionType", function_kind), ("staticmethod", static_kind),
        ("classmethod", class_kind), ("property", property_kind),
        ("vars", attributes), ("_author_value", retained))

    def reflection_current():
        if original.__code__ is not code or original.__defaults__ is not defaults \
                or original.__kwdefaults__ is not kwdefaults \
                or original.__closure__ is not closure:
            return False
        for name, expected in lookups:
            actual = namespace[name] if name in namespace else builtins.get(name)
            if actual is not expected:
                return False
        return True

    if not reflection_current():
        return original(value, seen, held)
    live = True

    def resolve(name):
        if name in namespace:
            return namespace[name]
        if name in builtins:
            return builtins[name]
        raise name_error("name '" + name + "' is not defined", name=name)

    def visit(actual, ancestors, keep):
        nonlocal live
        kind = kind_of(actual)
        if kind_of(kind) is not kind_of or kind is float_kind \
                or kind is set_kind or kind is frozenset_kind:
            result = retained(actual, ancestors, keep)
            live = reflection_current()
            return result
        if kind is none_kind or kind is bool_kind or kind is int_kind \
                or kind is str_kind or kind is bytes_kind:
            return (kind, actual)
        keep.append(actual)
        if identity(actual) in ancestors:
            return ("recursive", kind, identity(actual))
        nested = ancestors | {identity(actual)}
        if kind is tuple_kind or kind is list_kind:
            # The original tuple callable is selected before its generator
            # starts, including when a later child changes the global binding.
            pack, rows = tuple_kind, []
            for item in actual:
                item_kind = kind_of(item)
                if live and (item_kind is none_kind or item_kind is bool_kind
                        or item_kind is int_kind or item_kind is str_kind
                        or item_kind is bytes_kind):
                    result = (item_kind, item)
                else:
                    selected = visit if live else resolve("_author_value")
                    result = selected(item, nested, keep)
                    if selected is not visit:
                        live = reflection_current()
                rows.append(result)
            return (kind, pack(rows))
        if kind is dict_kind:
            pack, rows = tuple_kind, []
            for key, item in actual.items():
                key_kind = kind_of(key)
                if live and (key_kind is none_kind or key_kind is bool_kind
                        or key_kind is int_kind or key_kind is str_kind
                        or key_kind is bytes_kind):
                    observed_key = (key_kind, key)
                else:
                    selected = visit if live else resolve("_author_value")
                    observed_key = selected(key, nested, keep)
                    if selected is not visit:
                        live = reflection_current()
                item_kind = kind_of(item)
                if live and (item_kind is none_kind or item_kind is bool_kind
                        or item_kind is int_kind or item_kind is str_kind
                        or item_kind is bytes_kind):
                    observed_item = (item_kind, item)
                else:
                    selected = visit if live else resolve("_author_value")
                    observed_item = selected(item, nested, keep)
                    if selected is not visit:
                        live = reflection_current()
                rows.append((observed_key, observed_item))
            return (kind, pack(rows))
        if kind is function_kind:
            actual_id = identity(actual)
            code_id = identity(actual.__code__)
            actual_code = actual.__code__
            selected = visit if live else resolve("_author_value")
            observed_defaults = selected(actual.__defaults__, nested, keep)
            if selected is not visit:
                live = reflection_current()
            selected = visit if live else resolve("_author_value")
            observed_kwdefaults = selected(actual.__kwdefaults__, nested, keep)
            if selected is not visit:
                live = reflection_current()
            pack = tuple_kind if live else resolve("tuple")
            cells = actual.__closure__ or ()
            if live and pack is tuple_kind:
                rows = []
                for cell in cells:
                    # Resolve before reading a cell: a missing global must
                    # not be masked by the later empty-cell ValueError.
                    selected = visit if live else resolve("_author_value")
                    row = selected(cell.cell_contents, nested, keep)
                    if selected is not visit:
                        live = reflection_current()
                    rows.append(row)
                observed_cells = pack(rows)
            else:
                observed_cells = pack(resolve("_author_value")(
                    cell.cell_contents, nested, keep) for cell in cells)
                live = reflection_current()
            return (kind, actual_id, code_id, actual_code,
                    observed_defaults, observed_kwdefaults, observed_cells)
        if kind is kind_of:
            actual_id = identity(actual)
            mro = tuple_kind(identity(item) for item in actual.__mro__)
            pack, rows = tuple_kind, []
            for name, item in attributes(actual).items():
                item_kind = kind_of(item)
                if live and (item_kind is none_kind or item_kind is bool_kind
                        or item_kind is int_kind or item_kind is str_kind
                        or item_kind is bytes_kind):
                    observed_item = (item_kind, item)
                else:
                    selected = visit if live else resolve("_author_value")
                    observed_item = selected(item, nested, keep)
                    if selected is not visit:
                        live = reflection_current()
                rows.append((name, observed_item))
            return (kind, actual_id, mro, pack(rows))
        if kind is static_kind or kind is class_kind:
            actual_id = identity(actual)
            selected = visit if live else resolve("_author_value")
            result = selected(actual.__func__, nested, keep)
            if selected is not visit:
                live = reflection_current()
            return (kind, actual_id, result)
        if kind is property_kind:
            actual_id = identity(actual)
            selected = visit if live else resolve("_author_value")
            observed_get = selected(actual.fget, nested, keep)
            if selected is not visit:
                live = reflection_current()
            selected = visit if live else resolve("_author_value")
            observed_set = selected(actual.fset, nested, keep)
            if selected is not visit:
                live = reflection_current()
            selected = visit if live else resolve("_author_value")
            observed_del = selected(actual.fdel, nested, keep)
            if selected is not visit:
                live = reflection_current()
            selected = visit if live else resolve("_author_value")
            observed_doc = selected(actual.__doc__, nested, keep)
            if selected is not visit:
                live = reflection_current()
            return (kind, actual_id, observed_get, observed_set, observed_del, observed_doc)
        return ("identity", kind, identity(actual))

    return visit(value, seen, held)


def _capture_owner(read, outer):
    """Bind the retained physical reader before invoking any of its methods."""
    from tools import hia_current_prepare_compiler_binding as compiler
    module = sys.modules.get("tests.hia_current_caller_input_profile")
    capture = outer.Capture
    require(type(module) is ModuleType and type(capture) is type
            and capture is vars(module).get("Capture")
            and capture.__module__ == module.__name__
            and capture.__mro__ == (capture, object),
            "complete source author Capture owner differs")
    path = Path(module.__file__).resolve(strict=True)
    raw = read(CAPTURE_SOURCE)
    require(path == ROOT / CAPTURE_SOURCE and module.ROOT == ROOT
            and module._EXECUTED_PATH == path and raw == module._EXECUTED_SOURCE
            and pin(raw) == CAPTURE_PIN,
            "complete source author Capture defining source differs")
    # Only this pinned plain class body is executed to form a comparison class.
    # The retained module, its decorated unrelated functions and all real reader
    # objects remain untouched. No reference class is used for physical I/O.
    code = compiler._class_code(raw, path, "Capture")
    reference = __build_class__(FunctionType(code, vars(module)), "Capture")
    actual, expected = vars(capture), vars(reference)
    require(actual.keys() == expected.keys(),
            "complete source author Capture attribute domain differs")
    for name, value in expected.items():
        observed = actual[name]
        if type(value) is FunctionType:
            require(type(observed) is FunctionType
                    and observed.__globals__ is vars(module)
                    and outer.LOADED._code_shape(observed.__code__) ==
                        outer.LOADED._code_shape(value.__code__)
                    and observed.__defaults__ == value.__defaults__
                    and observed.__kwdefaults__ == value.__kwdefaults__
                    and observed.__closure__ is value.__closure__ is None,
                    "complete source author Capture method differs: " + name)
        elif name in ("__dict__", "__weakref__"):
            require(type(observed) is type(value)
                    and observed.__objclass__ is capture,
                    "complete source author Capture descriptor differs: " + name)
        else:
            require(_author_value(observed, set(), []) ==
                    _author_value(value, set(), []),
                    "complete source author Capture attribute differs: " + name)
    require(compiler._function_code(module._read, read, outer) is module
            and module._read.__defaults__ is None
            and module._read.__kwdefaults__ is None
            and module._read.__closure__ is None,
            "complete source author physical-read function differs")
    return module


class _SourceAuthorMemo:
    """One caller's two immutable author strings, never a verified result.

    Every borrower owns its own physical Capture and read callback.  Shared
    entries are accepted only under the same complete source and executing
    author identity; a different identity is refused instead of starting a new
    cache epoch.  No callback, Capture or admitted program is stored here.
    """
    def __init__(self):
        self._closed = False
        self._cache = {}
        self._binding = None
        self._held = []
        self._outer = None
        self._capture_type = None
        self._sources = ()
        self._namespaces = ()
        self._values = ()

    def is_closed(self):
        return self._closed

    def _require_open(self):
        require(self._closed is False, "source author memo is closed")

    @staticmethod
    def _identity(scope):
        return (id(scope.outer), id(type(scope.physical)),
                tuple((name, raw, scope.physical.rows[name][1])
                      for name, raw in scope.sources.items()),
                tuple((id(module), value) for module, value in scope.values))

    def _bind(self, scope):
        self._require_open()
        identity = self._identity(scope)
        if self._binding is None:
            self._binding = identity
            self._outer = scope.outer
            self._capture_type = type(scope.physical)
            self._sources = tuple((name, raw, scope.physical.rows[name][1])
                                  for name, raw in scope.sources.items())
            self._namespaces = tuple(scope.namespaces)
            self._values = tuple(scope.values)
            self._held.extend(scope.held)
            self._held.extend((self._outer, self._capture_type,
                               *(module for module, _ in self._values)))
        else:
            require(identity == self._binding,
                    "source author memo belongs to another complete capture/author domain")
        self.verify()

    def _verify_scope(self, scope):
        self._require_open()
        require(self._binding is not None and self._identity(scope) == self._binding,
                "source author memo capture or author identity changed")

    def verify(self):
        self._require_open()
        if self._binding is None:
            require(not self._cache and not self._held,
                    "unbound source author memo has retained entries")
            return
        require(sys.modules.get(self._outer.__name__) is self._outer
                and self._outer.Capture is self._capture_type,
                "source author memo capture owner changed")
        # This includes the complete Capture class/MRO/method snapshots and
        # executes before constructing a new Capture or calling its I/O.
        for module, before in self._namespaces:
            require(sys.modules.get(module.__name__) is module,
                    "source author memo module identity changed")
            self._outer.HISTORY._verify_namespace(module, before)
        for module, before in self._values:
            require(_author_value(dict(vars(module)), set(), []) == before,
                    "source author memo complete author data/defaults/closure changed")
        physical = self._capture_type(ROOT)
        for name, raw, stamp in self._sources:
            require(physical.read(name) == raw and physical.rows[name][1] == stamp,
                    "source author memo physical source changed: " + name)
        physical.verify()

    def close(self):
        self._require_open()
        try:
            self.verify()
        finally:
            self._closed = True
            self._cache.clear()
            self._held.clear()
            self._binding = None
            self._outer = self._capture_type = None
            self._sources = self._namespaces = self._values = ()


class _SourceAuthorScope:
    """Reuse authored strings inside one relation, never admission/custody.

    Every original wrap still checks its complete base and freshly admits its
    complete output. The only reused value is the immutable string returned by
    the unchanged wrappers author, keyed by all three complete string arguments.
    """
    def __init__(self, read, *, memo=None):
        require(memo is None or type(memo) is _SourceAuthorMemo,
                "one explicit source author memo is required")
        if memo is not None:
            memo._require_open()
        self._memo = None
        from tools import hia_current_prepare_compiler_binding as compiler
        self.read = read
        self.outer = compiler._outer()
        capture_module = _capture_owner(read, self.outer)
        self._capture_type = capture_module.Capture
        self.physical = self._capture_type(ROOT)
        admission = products.admission
        author = sys.modules[admission.wrappers.__module__]
        functions = (admission.wrap, admission.wrappers,
            author.render_assembly, author._parse_assembly_document,
            author.compact_authoring_cfg, author.total_scalar_functions,
            admission.verify_program)
        modules = {sys.modules[__name__], products, retained, admission, author, capture_module}
        for function in functions:
            modules.add(compiler._function_code(function, read, self.outer))
        for cls in author.RequestBuilder.__mro__:
            if cls is object:
                continue
            module = sys.modules.get(cls.__module__)
            require(module is not None and vars(module).get(cls.__name__) is cls,
                    "complete source author class identity differs")
            self.outer._checked_ndu_module(module, read)
            modules.add(module)
        # The retained function bodies, including their own reads and guards,
        # are copied only after full source/executed-body checks.
        for module in (products, retained, admission):
            self.outer._checked_ndu_module(module, read)
        self.sources = {}
        ordered = sorted(modules, key=lambda item: item.__name__)
        for module in ordered:
            name = Path(module.__file__).resolve(strict=True).relative_to(ROOT).as_posix()
            raw = self.physical.read(name)
            require(read(name) == raw, "source author callback is not physical: " + name)
            self.sources[name] = raw
        self.namespaces = [(module, self.outer.HISTORY._namespace(module)) for module in ordered]
        self.held = []
        self.values = [(module, _author_value(dict(vars(module)), set(), self.held))
                       for module in ordered]
        self._counts = {"generated": 0, "reused": 0, "uncached": 0}
        cache = {} if memo is None else memo._cache

        def wrappers(text, source, module):
            require(type(text) is str and type(source) is str and type(module) is str,
                    "complete immutable source-author arguments required")
            self.verify()
            key = (text, source, module)
            if key in cache:
                result = cache[key]
                self._counts["reused"] += 1
            else:
                result = admission.wrappers(text, source, module)
                require(type(result) is str, "source author returned mutable output")
                self._counts["generated"] += 1
                if len(cache) < 2 and sum(map(len, key)) <= 2 << 20 and len(result) <= 1 << 20:
                    cache[key] = result
                else:
                    self._counts["uncached"] += 1
            self.verify()
            return result

        def namespace(module, **overrides):
            chosen = dict(vars(module), **overrides)
            for name, value in vars(module).items():
                if type(value) is FunctionType and value.__globals__ is vars(module):
                    selected = FunctionType(value.__code__, chosen, name,
                                            value.__defaults__, value.__closure__)
                    selected.__kwdefaults__ = value.__kwdefaults__
                    chosen[name] = selected
            return chosen

        admitted = namespace(admission, wrappers=wrappers)
        admitted["TRANSFORMS"] = {name: admitted[function.__name__]
                                  for name, function in admission.TRANSFORMS.items()}
        product_namespace = namespace(products, admission=SimpleNamespace(**admitted))
        self.products = SimpleNamespace(**product_namespace)
        retained_namespace = namespace(retained, products=self.products)
        self.retained = SimpleNamespace(**retained_namespace)
        self.verify()
        if memo is not None:
            memo._bind(self)
            self._memo = memo
            self.verify()

    def verify(self):
        if self._memo is not None:
            self._memo._require_open()
        require(sys.modules.get(self.outer.__name__) is self.outer
                and self.outer.Capture is self._capture_type
                and type(self.physical) is self._capture_type,
                "complete source author Capture owner changed")
        # Check complete loaded owners, especially same-class method mutations,
        # before trusting any physical.read/verify call on this scope.
        for module, before in self.namespaces:
            require(sys.modules.get(module.__name__) is module,
                    "complete source author module identity changed")
            self.outer.HISTORY._verify_namespace(module, before)
        for module, before in self.values:
            require(_observed_author_value(_author_value,
                        dict(vars(module)), set(), []) == before,
                    "complete source author data/defaults/closure changed")
        for name, raw in self.sources.items():
            require(self.physical.read(name) == raw and self.read(name) == raw,
                    "complete source author bytes changed: " + name)
        self.physical.verify()
        if self._memo is not None:
            self._memo._verify_scope(self)

    def counts(self):
        self.verify()
        return dict(self._counts)


def source_predecessors(read=None, *, _author_memo=None):
    read = retained.default_read if read is None else read
    author = _SourceAuthorScope(read, memo=_author_memo)
    try:
        return author.retained.source_predecessors(read)
    finally:
        author.verify()


def project(name, raw, relation, *, inverse):
    require(name in PATHS and type(raw) is bytes and type(inverse) is bool,
            "one explicit whole c6 source relation is required")
    require(type(relation) is dict and set(relation) == {"before", "after", "splices"}
            and relation["before"] == FROZEN[name],
            "complete frozen c6 source identity differs")
    before, after = ("after", "before") if inverse else ("before", "after")
    require(pin(raw) == relation[before], "complete c6 source preimage differs: " + name)
    pieces, end, previous_other_end = [], 0, 0
    require(type(relation["splices"]) is list and relation["splices"],
            "complete c6 source edit inventory is empty")
    for row in relation["splices"]:
        require(type(row) is dict and set(row) == {"before_at", "after_at", "before_hex", "after_hex"},
                "closed c6 source edit shape required")
        at, other_at = row[before + "_at"], row[after + "_at"]
        old, new = bytes.fromhex(row[before + "_hex"]), bytes.fromhex(row[after + "_hex"])
        require(type(at) is int and type(other_at) is int
                and 0 <= end <= at <= len(raw) and raw[at:at + len(old)] == old
                and previous_other_end <= other_at
                and other_at - previous_other_end == at - end,
                "complete ordered c6 source edit or unchanged span differs")
        pieces.extend((raw[end:at], new))
        end, previous_other_end = at + len(old), other_at + len(new)
    result = b"".join((*pieces, raw[end:]))
    require(pin(result) == relation[after], "complete c6 source projection differs: " + name)
    return result


def _complete_ast_dump(node):
    """Use the complete field representation originally pinned on Python 3.12."""
    options = {"include_attributes": False}
    if "show_empty" in (ast.dump.__kwdefaults__ or {}):
        options["show_empty"] = True
    return ast.dump(node, **options)


def checked_frozen_reader(read):
    """Keep every old guard while selecting only its complete AST serialization."""
    module = retained.support
    raw = read(module.SELF)
    require(raw == module.EXECUTED_SOURCE
            and pin(raw) == {"bytes": 13899,
                "sha256": "092498ad1e9248d115e782b33d29edd357eef2e2ba3625c724adbe7db46f0ede"}
            and pin(read(retained.SELF)) == {"bytes": 8109,
                "sha256": "f7b265de98641429592dcbe0cef060932742a15159f0da1ce0e1c6e3c344b125"},
            "complete original frozen reader/checker source differs")
    original = module.checked_frozen_reader
    before = "ast.dump(original, include_attributes=False)"
    after = "_complete_ast_dump(original)"
    text = raw.decode()
    require(text.count(before) == 1 and after not in text,
            "one complete frozen AST serialization selection required")
    chosen = text.replace(before, after, 1)
    require(chosen.replace(after, before, 1).encode() == raw,
            "complete frozen AST serialization source inverse differs")
    def code(source):
        compiled = compile(source, module.__file__, "exec", dont_inherit=True,
                           optimize=sys.flags.optimize)
        rows = [item for item in compiled.co_consts
                if type(item) is CodeType and item.co_name == "checked_frozen_reader"]
        require(len(rows) == 1, "one complete frozen checker body required")
        return rows[0]
    require(type(original) is FunctionType and original.__globals__ is vars(module)
            and sys.modules.get(module.__name__) is module
            and code(raw) == original.__code__,
            "executing complete original frozen checker differs")
    selected = FunctionType(code(chosen), dict(vars(module), _complete_ast_dump=_complete_ast_dump))
    return selected(retained.capture_frozen_source_generation, read)


def current_native_source_map(read):
    """Check the actual 1888 authority and complete retained 1885 source edge."""
    from tools import hia_current_constructor_release_binding as binding
    for name in NATIVE_CHECK_SOURCES:
        read(name)
    relation = binding.enum_source_relation(read)
    require(relation["native_sources"] == list(binding.enum_source.NATIVE_SOURCES)
            and len(relation["native_sources"]) == 3,
            "complete three-owner enum source relation differs")
    contract = release_contract.validate_release_contract(ROOT)
    contract_raw = read(support.SUPPORT)
    authority_raw = read(release_contract.NATIVE_AUTHORITY)
    names = tuple(release_contract.load_native_source_authority(ROOT / release_contract.NATIVE_AUTHORITY))
    files = contract["source_identity"]["files"]
    require(release_contract.source_domain(contract) == "native"
            and json.loads(contract_raw) == contract
            and tuple(json.loads(authority_raw)["paths"]) == names
            and len(names) == len(set(names)) == 1888
            and type(files) is dict and len(files) == 1887
            and set(names) == set(files) | {support.SUPPORT}
            and support.SUPPORT not in files,
            "complete native authority/cold source distinction differs")
    actual = {name: pin(read(name))["sha256"] for name in names}
    require({name: digest for name, digest in actual.items() if name != support.SUPPORT} == files
            and actual[support.SUPPORT] == pin(contract_raw)["sha256"]
            and read(support.SUPPORT) == contract_raw
            and read(release_contract.NATIVE_AUTHORITY) == authority_raw,
            "actual complete native source bytes differ from the original validator")
    return actual, contract


def unified_native_source_map(read):
    """The explicit 1889 domain; the retained 1888 entry remains unchanged."""
    from tools import hia_current_constructor_release_binding as binding
    for name in UNIFIED_NATIVE_CHECK_SOURCES:
        read(name)
    selected, historical = binding.unified_source_relation(read)
    require(selected["native_addition"] == binding.unified_source.NATIVE_ADDITION
            and selected["native_changes"] == list(binding.unified_source.NATIVE_CHANGES)
            and historical["native_sources"] == list(binding.enum_source.NATIVE_SOURCES)
            and len(historical["native_sources"]) == 3,
            "complete unified ledger/wire/enum source relation differs")
    contract = release_contract.validate_release_contract(ROOT)
    contract_raw = read(support.SUPPORT)
    authority_raw = read(release_contract.NATIVE_AUTHORITY)
    names = tuple(release_contract.load_native_source_authority(ROOT / release_contract.NATIVE_AUTHORITY))
    files = contract["source_identity"]["files"]
    require(release_contract.source_domain(contract) == "native"
            and json.loads(contract_raw) == contract
            and tuple(json.loads(authority_raw)["paths"]) == names
            and len(names) == len(set(names)) == 1889
            and type(files) is dict and len(files) == 1888
            and set(names) == set(files) | {support.SUPPORT}
            and support.SUPPORT not in files
            and binding.unified_source.NATIVE_ADDITION in files
            and set(binding.unified_source.NATIVE_CHANGES) <= set(files),
            "complete unified native authority/cold source distinction differs")
    actual = {name: pin(read(name))["sha256"] for name in names}
    require({name: digest for name, digest in actual.items() if name != support.SUPPORT} == files
            and actual[support.SUPPORT] == pin(contract_raw)["sha256"]
            and read(support.SUPPORT) == contract_raw
            and read(release_contract.NATIVE_AUTHORITY) == authority_raw,
            "actual complete unified native bytes differ from the original validator")
    return actual, contract


def capture_source_generation(read, report, *, _author_memo=None):
    """Run the full frozen reader on named history, then bind actual new inputs."""
    require(read(SELF) == EXECUTED_SOURCE, "executing c6 source-generation reader differs")
    checked_frozen_reader(read)
    for name in SOURCES:
        read(name)
    packed = read(HISTORY)
    raw = gzip.decompress(packed)
    history = json.loads(raw)
    require(canonical(history) == raw and history["schema"] == HISTORY_SCHEMA
            and set(history) == {"schema", "scope", "origins", "relations",
                                 "physical_capture_rewritten", "execution_qualified"}
            and history["scope"] == "COMPLETE_FROZEN_SOURCE_DATA_COMPARISON_ONLY"
            and history["physical_capture_rewritten"] is False
            and history["execution_qualified"] is False
            and set(history["relations"]) == set(PATHS)
            and set(history["origins"]) == set(PATHS),
            "complete c6 frozen-source history domain differs")
    actual = {name: read(name) for name in PATHS}
    previous = {}
    for name in PATHS:
        row = history["relations"][name]
        previous[name] = project(name, actual[name], row, inverse=True)
        require(project(name, previous[name], row, inverse=False) == actual[name],
                "complete current c6 source replay differs")
        origin = history["origins"][name]
        require(type(origin) is dict and set(origin) == {"commit", "path"}
                and origin["path"] == name and type(origin["commit"]) is str
                and len(origin["commit"]) == 40
                and all(c in "0123456789abcdef" for c in origin["commit"]),
                "complete public historical source identity differs")
    captures = {}

    def comparison_read(name):
        value = read(name)
        require(captures.setdefault(name, value) == value,
                "physical c6 comparison input changed")
        return previous.get(name, value)

    author = _SourceAuthorScope(read, memo=_author_memo)
    historical = {}
    author.retained.capture_frozen_source_generation(comparison_read, historical)
    frozen = json.loads(read(retained.FREEZE))
    domains = {}
    for field, count in (("production_files", 18), ("native_qualification_inputs", 57),
                         ("source_control_files", 4)):
        require(type(frozen[field]) is dict and len(frozen[field]) == count,
                "complete retained nominal input inventory differs")
        domains[field] = {}
        for name in frozen[field]:
            path = PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name,
                    "canonical current source name required")
            value = read(name)
            domains[field][name] = pin(value)
            if name not in PATHS:
                require(domains[field][name] == frozen[field][name],
                        "an unregistered frozen input changed: " + name)
    native_sources, contract = unified_native_source_map(read)
    require(pin(read(support.SUPPORT)) == pin(actual[support.SUPPORT]),
            "complete current native source contract differs")
    # The unchanged validator excludes the contract itself from its 1888-entry
    # files map. The explicit 1889 authority binds it separately. Its complete
    # 1888/1887 enum and 1885/1884 encoder domains remain named comparisons.
    # This does not transfer the old Python or native execution qualification.
    for name, value in captures.items():
        require(read(name) == value, "terminal c6 physical comparison input changed")
    require(read(HISTORY) == packed
            and all(read(name) == raw for name, raw in actual.items()),
            "complete c6 current/history buffers changed")
    report["source_generation"] = {
        "schema": "hepta.hia.current-prepare-source-generation-inputs.c6-v1",
        "actual_current_inputs": domains,
        "frozen_reader_serialization": {
            "original_complete_ast_sha256": retained.support.FROZEN_READER_AST,
            "empty_fields_preserved": True, "whole_old_checker_source_inverse": True,
            "old_reader_and_checker_files_changed": False,
            "old_reader_execution_code_checked": True},
        "selfhost_contract": {"path": retained.CONTRACT, "identity": pin(actual[retained.CONTRACT])},
        "native_contract": {"path": support.SUPPORT, "identity": pin(actual[support.SUPPORT]),
            "authority": {"path": release_contract.NATIVE_AUTHORITY,
                          "identity": pin(read(release_contract.NATIVE_AUTHORITY))},
            "source_files": 1888, "authority_paths": 1889,
            "source_profile": "native-unified-runtime-1889-stage37-v1",
            "retained_enum_domain": {"source_files": 1887, "authority_paths": 1888},
            "retained_encoder_domain": {"source_files": 1884, "authority_paths": 1885},
            "unified_source_relation": {
                "path": "tests/fixtures/hia_unified_runtime_source_successor_v1.json",
                "identity": pin(read("tests/fixtures/hia_unified_runtime_source_successor_v1.json")),
                "historical_qualification_transferred": False},
            "enum_source_relation": {
                "path": "tests/fixtures/hia_enum_workspace_source_successor_v1.json",
                "identity": pin(read("tests/fixtures/hia_enum_workspace_source_successor_v1.json")),
                "historical_qualification_transferred": False},
            "complete_native_source_map": pin(canonical(native_sources)),
            "separately_bound_contract": pin(actual[support.SUPPORT]),
            "normal_source_domain_check_passed": True},
        "history": {"path": HISTORY, "compressed": pin(packed), "expanded": pin(raw)},
        "complete_history_relations": deepcopy(history["relations"]),
        "retained_complete_frozen_comparison": {
            "record": historical, "actual_current_capture": False,
            "current_python_semantics_qualified": False,
            "current_physical_execution_qualification": False},
        "reference_comparisons": {
            "original_construction": retained._capture_comparison(
                read, author.products.construction(read), products.RECORDED_SOURCE, 158),
            "previous_physical_replay": retained._capture_comparison(
                read, retained_physical._REPORT_VALUE, retained_physical.RECORDED_SOURCE, 162)},
        "historical_records_requalified": False,
        "nominal_native_qualification_transferred": False,
        "nominal_source_controls_reexecuted": False,
        "physical_capture_rewritten": False,
        "predecessor_buffers_used_only_for_named_comparison": True,
    }
    report["historical_reference_role"] = historical["historical_reference_role"]
    author.verify()
