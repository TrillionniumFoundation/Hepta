"""Private fixed-domain selections around complete retained programs.

Historical source buffers have an explicitly named reader. Physical readers,
callback comparisons and C6 owner types remain distinct. The fixed registry
is UNBOUND until actual current supplier and component data are frozen.
"""
from __future__ import annotations
import ast
from copy import deepcopy
from pathlib import Path
import sys
from types import CodeType, FunctionType, SimpleNamespace
from tools import hia_current_composition_ordinary_binding as admission

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_composition_ordinary_views.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
CURRENT = "tools.hia_current_constructor_release_binding"
GENERATION = "tools.hia_current_prepare_c6_source_generation"
SOURCE_OWNER = "tools.hia_current_prepare_c6_source_generation_binding"
REPLAY = "tools.hia_current_constructor_component_replay"
PHYSICAL = "tools.hia_current_constructor_physical_evidence"
OUTER = "tools.hia_native_final_proof_consumer_prepare"
CONSTRUCTOR = "tools.build_hia_current_publication_root"
COMPONENTS = "tools.build_hia_current_prepare_products"
ENGINE = "tools.build_hia_current_generation_depots"
CORE_MODULES = (CURRENT, GENERATION, SOURCE_OWNER, REPLAY, PHYSICAL,
                OUTER, CONSTRUCTOR, COMPONENTS, ENGINE)
PROGRAM_PINS = {
    CURRENT: (107126, "6fc0a0df2c4667149b144b116c84525f18728d1854260b47360757db4b825318"),
    GENERATION: (43039, "61b2929c148223ea00ab3dba6a993e4cb619323a65ca8ca1c43ea1793733cc6f"),
    SOURCE_OWNER: (43978, "9b0e034050ccbe2e49a55e4c67bb5821b2e078f336681826cd29a22c4340f80e"),
    REPLAY: (57887, "a3f98b0b68fb784be478a448299b688d65d42c4272150057c2d98c37c38298d2"),
    PHYSICAL: (7259, "1e7887dac2c2b782995fe82f6a617db34fe3dcaf1bd2b1a3d87621408bf58c63"),
    CONSTRUCTOR: (20082, "f2032457884bdc84e3cd24797f3da7ba843d235ba573881c94f73b7793e013c1"),
    COMPONENTS: (12990, "b4c939816066a540de64710f3a2534e8cf43ea368832a9bbb76165fb4b17c4c1"),
    ENGINE: (30108, "26d3b0a1284acf06daf266d7c311d486b7da602aabeec797c5d4f836679685e7"),
}
RUNTIME_ENGINE_FIELDS = frozenset(("SOURCE", "OUT", "started", "captured", "PINS",
                                   "report", "compiler", "builder"))
EXPORTED_VIEWS = ("current_view", "generation_view", "engine_view", "constructor_view",
                  "component_view", "replay_view", "physical_view", "source_view")
require, pin = admission.require, admission.pin


def selected_source(raw, edits):
    """Unique byte edits with a complete retained source and AST inverse."""
    require(type(raw) is bytes and type(edits) is tuple, "complete program and fixed selections required")
    text, pairs = raw.decode("utf-8"), []
    for before, after in edits:
        require(type(before) is str and type(after) is str and before and before != after
                and text.count(before) == 1 and after not in text,
                "one complete registered selection preimage required")
        text = text.replace(before, after, 1)
        pairs.append((before, after))
    inverse = text
    for before, after in reversed(pairs):
        require(inverse.count(after) == 1, "one complete inverse selection required")
        inverse = inverse.replace(after, before, 1)
    require(inverse.encode("utf-8") == raw
            and ast.dump(ast.parse(inverse), include_attributes=False)
                == ast.dump(ast.parse(raw), include_attributes=False),
            "complete retained source/AST inverse differs")
    ast.parse(text)
    return text.encode("utf-8")


def _definition(raw, name, owner=None):
    tree = ast.parse(raw)
    if owner is not None:
        classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == owner]
        require(len(classes) == 1, "one complete retained class required")
        tree = classes[0]
    found = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(found) == 1, "one complete retained definition required: " + name)
    return found[0]


def _function(code, namespace, original):
    require(type(code) is CodeType and type(original) is FunctionType
            and code.co_freevars == original.__code__.co_freevars,
            "retained complete function closure shape differs")
    result = FunctionType(code, namespace, original.__name__, original.__defaults__, original.__closure__)
    result.__kwdefaults__ = original.__kwdefaults__
    result.__annotations__ = dict(original.__annotations__)
    result.__dict__.update(original.__dict__)
    return result


def _private(module, raw, *, edits=(), overrides=None, rebuild=(), destination=None):
    """Clone full functions/classes without mutating a canonical module."""
    require(type(raw) is bytes and Path(module.__file__).read_bytes() == raw,
            "private selection lost its complete physical source")
    chosen = selected_source(raw, tuple(edits))
    compiled = compile(chosen, module.__file__, "exec", dont_inherit=True, optimize=sys.flags.optimize)
    codes = {item.co_name: item for item in compiled.co_consts if type(item) is CodeType}
    namespace = {} if destination is None else destination
    require(type(namespace) is dict and not namespace, "new private namespace required")
    namespace.update(vars(module))
    overrides = {} if overrides is None else dict(overrides)
    namespace.update(overrides)
    for name, value in vars(module).items():
        if type(value) is FunctionType and value.__globals__ is vars(module) and name not in overrides:
            require(name in codes, "complete retained function disappeared")
            namespace[name] = _function(codes[name], namespace, value)
    for name in rebuild:
        require(name in codes and type(vars(module).get(name)) is type,
                "complete retained class disappeared")
        original = vars(module)[name]
        bases = tuple(namespace.get(base.__name__, base)
                      if base.__module__ == module.__name__ else base for base in original.__bases__)
        namespace[name] = __build_class__(FunctionType(codes[name], namespace), name, *bases)
    return namespace


class _NamedComparison:
    """Retained data is never returned by the actual capture reader."""
    def __init__(self, owner, read):
        require(type(owner) is admission.Session and callable(read), "one real operation owner required")
        self.owner, self.read_current, self.rows = owner, read, {}

    def read(self, name):
        actual = self.read_current(name)
        require(type(actual) is bytes and self.owner.capture.read(name) == actual,
                "named comparison did not start with complete physical bytes")
        old = self.owner.predecessor(name, actual)
        require(self.rows.setdefault(name, (actual, old)) == (actual, old),
                "complete named comparison changed")
        return old

    def verify(self):
        for name, (actual, old) in tuple(self.rows.items()):
            require(self.read_current(name) == actual == self.owner.capture.read(name)
                    and self.owner.predecessor(name, actual) == old,
                    "terminal named comparison differs from physical source")


def _constructor_slice(raw):
    """Entire original 1889 selection block, including every old guard."""
    node = _definition(raw, "__init__", "ConstructorInputs")
    text = raw.decode()
    first = [row for row in node.body if isinstance(row, ast.Assign)
             and ast.get_source_segment(text, row.targets[0]) == "self.profile"]
    last = [row for row in node.body if isinstance(row, ast.Expr)
            and isinstance(row.value, ast.Call)
            and any(isinstance(item, ast.Constant)
                    and item.value == "complete eleven-source constructor domain differs"
                    for item in row.value.args)]
    require(len(first) == len(last) == 1, "complete constructor selection boundaries differ")
    return "".join(text.splitlines(keepends=True)[first[0].lineno - 1:last[0].end_lineno])


def _export_state(value, engine, seen=None):
    """Full live view state; only the one engine's eight runtime values vary."""
    if seen is None:
        seen = set()
    kind = type(value)
    if kind in (type(None), bool, int, str, bytes):
        return kind, value
    identity = id(value)
    if identity in seen:
        return "cycle", value
    seen.add(identity)
    if value is engine:
        require(kind is SimpleNamespace and RUNTIME_ENGINE_FIELDS <= vars(value).keys(),
                "complete private engine runtime field domain changed")
        fields = vars(value)
        return ("selected-engine", value, tuple(fields),
                _export_state({key: item for key, item in fields.items()
                               if key not in RUNTIME_ENGINE_FIELDS}, engine, seen))
    if kind in (tuple, list):
        return kind, tuple(_export_state(item, engine, seen) for item in value)
    if kind is dict:
        return kind, tuple((_export_state(key, engine, seen), _export_state(item, engine, seen))
                           for key, item in value.items())
    if kind is FunctionType:
        return (kind, value, value.__code__, value.__globals__,
                _export_state(value.__defaults__, engine, seen),
                _export_state(value.__kwdefaults__, engine, seen),
                None if value.__closure__ is None else tuple(
                    _export_state(cell.cell_contents, engine, seen) for cell in value.__closure__))
    if kind is SimpleNamespace:
        return kind, value, _export_state(vars(value), engine, seen)
    if kind is type:
        return kind, value, value.__mro__, _export_state(dict(vars(value)), engine, seen)
    if kind in (staticmethod, classmethod):
        return kind, value, _export_state(value.__func__, engine, seen)
    if kind is property:
        return kind, value, tuple(_export_state(item, engine, seen)
                                 for item in (value.fget, value.fset, value.fdel))
    return "identity", value


class _Views:
    def __init__(self, owner):
        require(type(owner) is admission.Session and owner.phase == "admitted" and not owner.closed,
                "one admitted current1913 session required")
        self.owner = owner
        self.modules, self.raw, self.namespaces, self.guards = {}, {}, {}, []
        self.export_guards = ()
        for name in CORE_MODULES:
            module, _ = owner.code.module(name)
            self.modules[name] = module
            self.raw[name] = owner.capture.read(name.replace(".", "/") + ".py")
            if name in PROGRAM_PINS:
                expected = PROGRAM_PINS[name]
                require(pin(self.raw[name]) == {"bytes": expected[0], "sha256": expected[1]},
                        "complete retained namespace program changed: " + name)
        self.current_original = self.modules[CURRENT]
        self.generation_original = self.modules[GENERATION]
        self.selection = deepcopy(owner.binding["views"])
        self.selection_bytes = admission.canonical(self.selection)
        self.histories = []
        self.physical_consumptions = 0

    def named(self, read):
        selected = _NamedComparison(self.owner, read)
        self.histories.append(selected)
        return selected

    def verify(self):
        require(not self.owner.closed and admission.canonical(self.selection) == self.selection_bytes,
                "closed or changed complete namespace selection")
        for history in self.histories:
            history.verify()
        for namespace, before in self.guards:
            require(set(namespace) == set(before), "private namespace gained or lost a binding")
            for key, value in before.items():
                require(namespace[key] is value, "private namespace identity changed: " + key)
        for name, exported, before in self.export_guards:
            require(getattr(self, name) is exported and type(exported) is SimpleNamespace,
                    "private exported view identity changed: " + name)
        for name, exported, before in self.export_guards:
            require(_export_state(exported, self.engine_view) == before,
                    "private exported view bindings/code/data changed: " + name)

    def freeze_exports(self):
        require(not self.export_guards, "private exported views were frozen twice")
        rows = []
        for name in EXPORTED_VIEWS:
            exported = getattr(self, name)
            require(type(exported) is SimpleNamespace, "complete private exported view required")
            rows.append((name, exported, _export_state(exported, self.engine_view)))
        self.export_guards = tuple(rows)

    def retain(self, name, namespace):
        require(name not in self.namespaces, "private namespace was selected twice")
        self.namespaces[name] = namespace
        return SimpleNamespace(**namespace)

    def constructor_selection(self, current):
        original = self.current_original
        history = self.named(current.read)
        # The old block has an explicitly named data owner. Its terminal
        # physical verifier is still the real Capture; no Capture.read changes.
        class RetainedSelection:
            def constructor_read(this, name):
                actual = this.read(name)
                return this.constructor_table if name == original.constructors.TABLE else actual
        retained = RetainedSelection()
        retained.read, retained.physical = history.read, current.physical
        block = _constructor_slice(self.raw[CURRENT])
        function_source = "def retained_selection(self):\n" + "".join(
            line[4:] if line.startswith("    ") else line for line in block.splitlines(keepends=True))
        code = compile(function_source, "<current1913-complete-retained-selection>", "exec", dont_inherit=True)
        programs = [item for item in code.co_consts if type(item) is CodeType]
        require(len(programs) == 1, "one complete retained selection block required")
        FunctionType(programs[0], dict(vars(original)), "retained_selection")(retained)
        retained.current = {name: history.read(name) for name in
                            (*original.constructors.PATHS, original.constructors.METADATA)}
        require(len(original.constructors.PATHS) == 11,
                "the complete eleven-source retained domain changed")
        current._composition_history, current._composition_retained = history, retained
        current.profile, current.previous = deepcopy(retained.profile), dict(retained.previous)
        current.registration = retained.registration
        current.unified_relation, current.enum_relation = (
            deepcopy(retained.unified_relation), deepcopy(retained.enum_relation))
        # Complete old catalog authors run above. Actual native membership was
        # separately validated by the normal source-domain validator.
        current.catalog = dict(deepcopy(retained.catalog), native_source_count=self.owner.domain[1],
            native_cold_source_count=self.owner.domain[2],
            current_composition_source_relation=self.owner.relation_record())
        table = current.read(original.constructors.TABLE)
        rows = table.splitlines(keepends=True)
        require(rows and rows[0] == b"stage\t37\t153\n"
                and all(len(row.split(b"\t")) >= 2 for row in rows[1:]),
                "complete current stage37/153 table required")
        current.constructor_table = b"stage\t36\t152\n" + b"".join(
            row for row in rows[1:] if row.split(b"\t")[1] != b"37")
        require(pin(current.constructor_table) == self.selection["constructor_table_stage36"],
                "complete fixed current stage36 table differs")
        self.owner.native_map(current.read)
        history.verify()

    def constructor_generated(self, current):
        retained = current._composition_retained
        original = self.current_original.constructors
        generated = original.generate(retained.previous, retained.constructor_read)
        require(set(generated) == {*original.PATHS, original.METADATA}
                and all(raw == (retained.constructor_table if name == original.TABLE
                                else retained.current[name]) for name, raw in generated.items()),
                "entire retained eleven-source author did not reproduce its named endpoints")
        result = {}
        for name, raw in generated.items():
            if name == original.TABLE:
                require(raw == retained.constructor_table, "complete historical stage36 table differs")
                result[name] = current.constructor_table
            else:
                result[name] = self.owner.successor(name, raw)
                require(result[name] == current.read(name), "full current source relation differs")
        current._composition_history.verify()
        return result

    def constructor_record(self, current, old):
        current.verify()
        result = deepcopy(old)
        result["profile"] = self.owner.profile
        result["development_registration"] = {
            "retained_complete_comparison": current.registration.record(),
            "retained_record_describes_current_physical_source": False,
            "current_composition": self.owner.relation_record()}
        result["normal_catalog_relation"].update(native_source_profile=self.owner.profile,
            native_sources=self.owner.domain[1], native_cold_sources=self.owner.domain[2],
            normal_complete_author_replayed=False,
            complete_retained_catalog_author_replayed=True,
            current_native_source_domain_checked=True)
        result["complete_eleven_source_inverse_and_author_replay"] = False
        result["complete_retained_eleven_source_author_and_current_inverse"] = True
        result["current_generation_receipt"] = deepcopy(self.selection["normal_generation"])
        return result

    def retained_root(self, inputs):
        retained, original = inputs._composition_retained, self.current_original
        class NamedConstructorInputs:
            def verify(this):
                retained.registration.verify()
                inputs._composition_history.verify()
                inputs.physical.verify()
        named = NamedConstructorInputs()
        named.read, named.current, named.previous = retained.read, retained.current, retained.previous
        private = _private(original, self.raw[CURRENT], overrides={"ConstructorInputs": NamedConstructorInputs},
                           rebuild=("ConstructorRootRelation",))
        relation = private["ConstructorRootRelation"](named)
        # The original root endpoints, seventeen literals and whole inverse
        # execute on named history before the new current edge is considered.
        relation.verify()
        inputs._composition_root_comparison = relation
        return dict(relation.retained_current), dict(relation.original_predecessors), relation.recorded

    def source_project(self, name, raw, relation, *, inverse):
        original = self.generation_original
        if inverse:
            return original.project(name, self.owner.predecessor(name, raw), relation, inverse=True)
        return self.owner.successor(name, original.project(name, raw, relation, inverse=False))

    def frozen_input(self, read, field, name, expected):
        actual = read(name)
        require(pin(actual) == self.owner.source_pin(name), "actual frozen-domain source differs")
        require(pin(self.owner.predecessor(name, actual)) == expected,
                "unregistered frozen-domain change: " + field + ":" + name)

    def native_map(self, read):
        return self.owner.native_map(read)

    def record_consumed(self, value):
        require(type(value) is dict and value.get("passed") is True,
                "the complete physical consumer did not return an accepted record")
        self.physical_consumptions += 1
        self.owner.record = {"manifest": deepcopy(self.owner.binding["physical"]["current_record"]),
            "source": deepcopy(value["source_before"]), "consumed": True,
            "historical_qualification_transferred": False}
        return value

    def selected_preparation(self, selected):
        require(selected is None or selected is self.source_view,
                "current1913 accepts only its same-owner source-generation view")
        return self.source_view

    def build_current(self):
        original, raw = self.current_original, self.raw[CURRENT]
        block = _constructor_slice(raw)
        edits = ((block, "        _current1913_constructor_selection(self)\n"),
            ("        generated = constructors.generate(self.previous, self.constructor_read)",
             "        generated = _current1913_constructor_generated(self)"),
            ("        generated, predecessors, recorded = self.release.generated(inputs.read)",
             "        generated, predecessors, recorded = _current1913_retained_root(inputs)"))
        namespace = _private(original, raw, edits=edits, overrides={
            "_current1913_constructor_selection": self.constructor_selection,
            "_current1913_constructor_generated": self.constructor_generated,
            "_current1913_retained_root": self.retained_root,
            "_current_preparation": self.selected_preparation}, rebuild=(
                "ConstructorInputs", "_InitializerOwner", "_InitializerComparison",
                "ConstructorRebase", "_BridgeOperationOwner", "_ProfileOperationOwner",
                "ConstructorRootRelation"))
        selected, factory = namespace["ConstructorInputs"], self
        original_record = selected.record
        def record(instance):
            return factory.constructor_record(instance, original_record(instance))
        selected.record = record
        namespace["ConstructorRootRelation"].AFTER = deepcopy(self.selection["root_graph"])
        namespace["_ROOT_INPUT_NAMESPACE"] = namespace["_build_root_input_namespace"]()
        self.current_view = self.retain(CURRENT, namespace)

    def generation_domain_edits(self):
        """Add the current domain only after the complete retained selection."""
        require(self.owner.domain == admission.profile_domain(self.owner.profile),
                "source generation selected another domain")
        if self.owner.profile == admission.SOURCE_PROFILE:
            return ()
        require(self.owner.profile == admission.CURRENT_SOURCE_PROFILE,
                "unregistered source generation domain")
        return (
            ('"source_files": 1912, "authority_paths": 1913,',
             '"source_files": 1922, "authority_paths": 1923,'),
            ('"source_profile": "native-current-composition-1913-v1",',
             '"source_profile": "native-current-composition-1923-v1",'))

    def build_generation(self):
        module, raw = self.generation_original, self.raw[GENERATION]
        edits = (
            ("return author.retained.source_predecessors(read)",
             "return author.retained.source_predecessors(_current1913_named(read).read)"),
            ("        return previous.get(name, value)",
             "        return previous[name] if name in previous else _current1913_comparison_predecessor(name, value)"),
            ("                require(domains[field][name] == frozen[field][name],\n"
             "                        \"an unregistered frozen input changed: \" + name)",
             "                _current1913_frozen(read, field, name, frozen[field][name])"),
            ('"source_files": 1888, "authority_paths": 1889,',
             '"source_files": 1912, "authority_paths": 1913,'),
            ('"source_profile": "native-unified-runtime-1889-stage37-v1",',
             '"source_profile": "native-current-composition-1913-v1",'))
        namespace = _private(module, raw, edits=edits + self.generation_domain_edits(), overrides={
            "_current1913_named": self.named, "_current1913_frozen": self.frozen_input,
            "_current1913_comparison_predecessor": self.owner.predecessor,
            "project": self.source_project, "unified_native_source_map": self.native_map},
            rebuild=("_SourceAuthorMemo", "_SourceAuthorScope"))
        self.generation_view = self.retain(GENERATION, namespace)

    def build_engines(self):
        original = self.modules[ENGINE]
        self.engine_view = SimpleNamespace()
        namespace = _private(original, self.raw[ENGINE], overrides={
            "COMPILER_PIN": deepcopy(self.owner.binding["supplier"]["inputs"]["compiler"]),
            "BUILDER_PIN": deepcopy(self.owner.binding["supplier"]["inputs"]["source_builder"])},
            rebuild=("Registry", "Graph"), destination=vars(self.engine_view))
        require(namespace["LIMIT"] == 1830 and namespace["PER_CALL"] == 120,
                "original component/native deadlines differ")
        self.engine_namespace = namespace
        root = _private(self.modules[CONSTRUCTOR], self.raw[CONSTRUCTOR],
                        overrides={"engine": self.engine_view})
        code = admission._code_index(compile(self.raw[CONSTRUCTOR],
            self.modules[CONSTRUCTOR].__file__, "exec", dont_inherit=True,
            optimize=sys.flags.optimize))
        require(len(code.get("PublicationRootGraph", ())) == 1,
                "complete publication root graph class differs")
        root["PublicationRootGraph"] = __build_class__(
            FunctionType(code["PublicationRootGraph"][0], root),
            "PublicationRootGraph", namespace["Graph"])
        self.constructor_view = self.retain(CONSTRUCTOR, root)
        self.component_view = SimpleNamespace(**vars(self.modules[COMPONENTS]))

    def build_replay(self):
        module, raw = self.modules[REPLAY], self.raw[REPLAY]
        edits = (("            from tools import hia_current_prepare_c6_source_generation_binding as source_binding",
                  "            source_binding = _current1913_source_binding()"),)
        def source_binding():
            return self.source_view
        def check_inputs(args, read, retain):
            require(all(read(Path(self.owner.binding["locations"][key])) == self.owner.supplier[i]
                        for i, key in enumerate(("compiler", "source_builder"))),
                    "component engine changed the admitted executable bytes")
            result = admission.admit_supplier(self.owner.binding, args,
                                              self.owner.capture, self.owner.code)
            for key, identity in result[2].items():
                require(retain(read(Path(self.owner.binding["locations"][key]))) == identity,
                        "complete component supplier capture differs")
            return result
        namespace = _private(module, raw, edits=edits, overrides={
            "current": self.current_view, "generation": self.generation_view,
            "constructor": self.constructor_view, "components": self.component_view,
            "_current1913_source_binding": source_binding, "check_inputs": check_inputs,
            "UNIFIED_INPUT_PROFILE": self.owner.domain[0],
            "_supplier_profile": admission.selected_supplier(self.owner.binding["supplier"]),
            "COMPILER_PIN": deepcopy(self.owner.binding["supplier"]["inputs"]["compiler"]),
            "BUILDER_PIN": deepcopy(self.owner.binding["supplier"]["inputs"]["source_builder"]),
            "PRODUCTS": deepcopy(self.selection["products"])}, rebuild=("RootInputs",))
        self.replay_view = self.retain(REPLAY, namespace)

    def build_physical(self):
        self.physical_view = self.retain(PHYSICAL, admission.physical_namespace(self.owner, self.replay_view))

    def build_source_owner(self):
        module, raw = self.modules[SOURCE_OWNER], self.raw[SOURCE_OWNER]
        edits = (
            ("            for module in (sys.modules[__name__], physical_evidence,\n"
             "                           physical_evidence.replay, previous, _ordinary_release):",
             "            for module in _current1913_guard_modules():"),
            ("                result = physical_evidence.checked_record(read, _author_memo=self.memo)",
             "                result = _current1913_record(physical_evidence.checked_record(\n"
             "                    read, _author_memo=self.memo))"),
            ("            result = function(read, _author_memo=self.memo)",
             "            result = _current1913_record(function(read, _author_memo=self.memo))"))
        def guard_modules():
            return (module, self.modules[PHYSICAL], self.modules[REPLAY],
                    module.previous, module._ordinary_release)
        namespace = _private(module, raw, edits=edits, overrides={
            "generation": self.generation_view, "constructor": self.current_view,
            "physical_evidence": self.physical_view,
            "_current1913_guard_modules": guard_modules,
            "_current1913_record": self.record_consumed}, rebuild=("_SourceGenerationOwner",))
        namespace["CurrentPrepareSourceGenerationInputs"] = namespace["_input_class"]()
        self.source_view = self.retain(SOURCE_OWNER, namespace)

    def build(self):
        self.build_current()
        self.build_generation()
        self.build_engines()
        self.build_replay()
        self.build_physical()
        self.build_source_owner()
        self.guards = [(value, dict(value)) for value in self.namespaces.values()]
        self.freeze_exports()
        self.verify()
        return self


def selected_namespace(operation, owner):
    require(type(owner) is admission.Session and operation == owner.operation,
            "one exact admitted adapter operation required")
    views = _Views(owner).build()
    owner.views = views
    if operation == "component":
        return {"binding": views.replay_view, "constructor": views.constructor_view,
                "component_constructor": views.component_view}
    require(operation == "ordinary" and owner.binding["physical"]["current_record"] is not None,
            "ordinary requires its newly bound current component record")
    outer = views.modules[OUTER]
    def publication_policy_reader(root=ROOT):
        require(owner.capture.root == Path(root).resolve(strict=True),
                "ordinary reader selected another source root")
        views.verify()
        result = views.current_view.make_reader(outer, preparation=views.source_view)(root)
        views.verify()
        return result
    def _publication_policy_view():
        require(not owner.closed, "ordinary factory outlived its physical owner")
        views.verify()
        return views.current_view.view(outer, preparation=views.source_view)
    return {"publication_policy_reader": publication_policy_reader,
            "_publication_policy_view": _publication_policy_view}
