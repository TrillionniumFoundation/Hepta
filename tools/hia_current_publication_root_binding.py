"""Four physical root edges around complete retained preparation readers.

Current captures retain actual source bytes. Historical comparisons receive
separately named complete predecessors. The 9453 replay remains evidence for
its exact source state and grants no later execution qualification.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import importlib
import os
from pathlib import Path
import stat
import sys
from types import CodeType, FunctionType, ModuleType, SimpleNamespace

from tools import hia_current_publication_root_release as release
from tools import hia_current_prepare_compiler_binding as compiler

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_publication_root_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
NATIVE_PATHS = tuple(release.NATIVE_PATHS)
OVERLAPPING_PATHS = tuple(release.previous.NATIVE_PATHS)
ADDITIONAL_PATHS = (release.METADATA,)
SOURCES = tuple(dict.fromkeys((SELF, *release.SOURCES)))
STAGE = "generation_root"
require, pin, canonical = release.require, release.pin, release.canonical


def _outer():
    return importlib.import_module("tools.hia_native_final_proof_consumer_prepare")


def _prepare(preparation=None):
    # Missing current evidence is an error; the old 37-edge reader is separate.
    selected = importlib.import_module("tools.hia_current_prepare_source_generation_binding") \
        if preparation is None else preparation
    require(type(selected) is ModuleType and selected.__name__ in (
                "tools.hia_current_prepare_source_generation_binding",
                "tools.hia_current_prepare_c6_source_generation_binding")
            and sys.modules.get(selected.__name__) is selected,
            "an explicitly named complete prepare source generation is required")
    _outer()._checked_ndu_module(selected, lambda name: (ROOT / name).read_bytes())
    return selected


def _base_paths(outer):
    names = getattr(outer, "PREPARE_PRODUCT_CURRENT_PATHS", outer.COMPONENT_CURRENT_PATHS)
    require(len(names) == len(set(names)) == 33
            and set(names) & set(NATIVE_PATHS) == set(OVERLAPPING_PATHS)
            and len(set(names) | set(NATIVE_PATHS)) == 34,
            "complete root and retained prepare path union differs")
    return tuple(names)


class CurrentPublicationRootInputs:
    """Own the actual four sources and their complete named inverse buffers."""

    def __init__(self, root=ROOT, read=None, *, physical=None):
        outer = _outer()
        self.root = Path(root).absolute()
        require(self.root == ROOT == self.root.resolve(strict=True),
                "current root inputs require the executing physical checkout")
        self.physical = outer.Capture(self.root) if physical is None else physical
        require(type(self.physical) is outer.Capture and self.physical.root == self.root,
                "current root capture belongs to a different source owner")
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        self.captures = {}
        self._captured = {}
        self.identities = {}
        self.modules = (sys.modules[__name__], release, release.previous,
                        release.previous.constructor, outer.NDU_BINDING.toolchain)
        require(self.read(SELF) == EXECUTED_SOURCE, "executing complete root binding differs")
        for module in self.modules:
            outer._checked_ndu_module(module, self.read)
        self.namespaces = [(module, outer.HISTORY._namespace(module)) for module in self.modules]
        for name in SOURCES:
            self.read(name)
        generated, old, record = release.generated(self.read)
        self.current = {name: self.read(name) for name in NATIVE_PATHS}
        self.previous = dict(old)
        require(len(NATIVE_PATHS) == 4 and len(OVERLAPPING_PATHS) == 3
                and set(OVERLAPPING_PATHS).isdisjoint(ADDITIONAL_PATHS)
                and set(self.current) == set(self.previous) == set(NATIVE_PATHS)
                and self.current == generated
                and all(self.current[name] != self.previous[name] for name in NATIVE_PATHS),
                "four complete actual publication root edges are required")
        require(pin(self.previous[release.METADATA]) == release.METADATA_BEFORE,
                "complete root metadata predecessor differs")
        self.recorded = record
        self._recorded = canonical(record)
        self._current, self._previous = dict(self.current), dict(self.previous)
        self._root, self._physical, self._take = self.root, self.physical, self.take
        self._captures = self.captures
        self.verify()

    def read(self, name):
        raw = self.physical.read(name)
        require(self.take(name) == raw, "root callback differs from actual complete bytes: " + name)
        self._read9(name, raw)
        require(name not in self.captures or self.captures[name] == raw,
                "complete current root source changed: " + name)
        self.captures[name] = raw
        require(self._captured.setdefault(name, raw) == raw,
                "complete retained root capture changed: " + name)
        return raw

    def _read9(self, name, expected):
        path = self.root / name
        before = path.lstat()
        require(path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode)
                and before.st_nlink == 1 and before.st_uid == os.geteuid()
                and 0 <= before.st_size <= 64 << 20,
                "current root input is not a bounded owned single-link file")
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                  'st_size', 'st_mtime_ns', 'st_ctime_ns')
        stamp = lambda info: tuple(getattr(info, field) for field in fields)
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, 'rb') as stream:
            opened = os.fstat(stream.fileno())
            raw = stream.read(before.st_size + 1)
            after = os.fstat(stream.fileno())
        require(raw == expected and len(raw) == before.st_size
                and stamp(before) == stamp(opened) == stamp(after) == stamp(path.lstat()),
                "complete root bytes or nine descriptor fields changed during read")
        observed = (pin(raw), stamp(before))
        require(self.identities.setdefault(name, observed) == observed,
                "complete current root nine-field identity changed: " + name)

    def historical_read(self, name):
        actual = self.read(name)
        return self.previous.get(name, actual)

    def verify(self):
        outer = _outer()
        require(self.root == self._root and self.physical is self._physical
                and self.take is self._take and self.captures is self._captures,
                "current root capture owner changed")
        require(self.captures == self._captured,
                "complete current root capture map changed")
        require(set(self.identities) == set(self.captures),
                "complete current root nine-field capture domain changed")
        require(self.current == self._current and self.previous == self._previous
                and canonical(self.recorded) == self._recorded,
                "complete root source selection or retained record changed")
        for module, namespace in self.namespaces:
            require(sys.modules.get(module.__name__) is module, "root source module was replaced")
            outer.HISTORY._verify_namespace(module, namespace)
        for name, raw in tuple(self.captures.items()):
            require(self.take(name) == raw, "terminal root callback differs from actual bytes: " + name)
            self._read9(name, raw)
        self.physical.verify()

    def forward_graph(self, retained):
        require(retained == self.previous[release.previous.GRAPH],
                "root graph did not start at its complete named depot predecessor")
        intermediate, old, candidate = release.previous.generated(self.read)
        require(old[release.previous.GRAPH] == retained,
                "complete retained root graph differs from its original native author")
        graph = release.metadata_graph(intermediate[release.previous.GRAPH],
                                       self.current[release.METADATA])
        require(graph == self.current[release.previous.GRAPH]
                and release.metadata_graph(graph, self.current[release.METADATA], inverse=True)
                    == intermediate[release.previous.GRAPH]
                and release.previous.transform_graph(intermediate[release.previous.GRAPH],
                    candidate, inverse=True) == retained,
                "complete current root graph forward and inverse differ")
        self.verify()
        return graph

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-publication-root-source-selection.v1",
            "complete_source_edges": 4,
            "overlapping_paths": list(OVERLAPPING_PATHS),
            "additional_paths": list(ADDITIONAL_PATHS),
            "relations": {name: {"actual_current": pin(self.current[name]),
                                 "historical_predecessor": pin(self.previous[name])}
                          for name in NATIVE_PATHS},
            "physical_inputs": {name: dict(pin(raw), identity=list(self.identities[name][1]))
                                for name, raw in sorted(self.captures.items())},
            "complete_metadata_predecessor_named": True,
            "complete_source_inverse_and_graph_forward_verified": True,
            "recorded_root_construction": {
                "source": deepcopy(release.SOURCE_STATE), "report": release.REPORT,
                "compressed": deepcopy(release.REPORT_PIN),
                "expanded": deepcopy(release.EXPANDED_PIN), "native_calls": 264,
                "current_source_execution_claimed": False},
            "physical_capture_rewritten": False, "historical_source_published": False,
            "historical_qualification_transferred": False, "native_execution_claimed": False,
            "current_root_execution_qualified": False, "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False, "installed_worker_qualified": False,
        }


def _inputs(owner):
    selected = getattr(owner, "_publication_root_inputs", None)
    if selected is None:
        selected = CurrentPublicationRootInputs(owner.root, owner.take, physical=owner.physical)
        owner._publication_root_inputs = selected
    require(type(selected) is CurrentPublicationRootInputs
            and selected.root == owner.root and selected.physical is owner.physical,
            "root comparison belongs to another actual capture")
    return selected


def _root4_depot_inputs(owner):
    selected = _inputs(owner)
    try:
        return _outer().depots.predecessors(selected.historical_read)
    finally:
        selected.verify()


def _root4_depot_preimages(read):
    selected = CurrentPublicationRootInputs(ROOT, read)
    try:
        return _outer().depots.predecessors(selected.historical_read)
    finally:
        selected.verify()


def _root4_stage24_comparison(owner, name, actual):
    """Keep actual stage-24 captures and name only the metadata predecessor."""
    if name != release.METADATA:
        return actual
    selected = _inputs(owner)
    require(actual == selected.current[name]
            and pin(selected.previous[name]) == release.METADATA_BEFORE,
            "complete current root metadata or its named stage24 predecessor differs")
    selected.verify()
    return selected.previous[name]


def _root4_verify(owner):
    if getattr(owner, "_publication_root_inputs", None) is not None:
        _inputs(owner).verify()


def _root4_forward_graph(owner, retained):
    return _inputs(owner).forward_graph(retained)


def _root4_depot_record(owner):
    outer = _outer()
    selected = _inputs(owner)
    retained = outer.depots.observation(selected.historical_read)
    value = {
        "schema": "hepta.hia.current-publication-root-depot-selection.v1",
        "retained_depot_observation": retained,
        "current_depot_source_pins": {name: pin(selected.read(name)) for name in outer.DEPOT_PATHS},
        "publication_root_selection": selected.record(),
        "complete_depot_predecessors": 5, "complete_relation_edges": 9,
        "complete_unique_paths": 6,
        "physical_capture_rewritten": False, "historical_qualification_transferred": False,
        "native_execution_claimed": False, "whole_cold_qualified": False,
        "whole_native_delivery_qualified": False,
    }
    selected.verify()
    return value


def _dump(node):
    return ast.dump(node, include_attributes=False)


def _call_selection(node, before, after):
    old, new = ast.parse(before, mode="eval").body, ast.parse(after, mode="eval").body
    class Replace(ast.NodeTransformer):
        hits = 0
        def visit_Call(self, current):
            if _dump(current) == _dump(old):
                self.hits += 1
                return ast.copy_location(deepcopy(new), current)
            return self.generic_visit(current)
    selected = Replace()
    selected.visit(node)
    require(selected.hits == 1, "one complete root comparison/author call is required")


def _stage24_selection(node, before, after):
    old, new = ast.parse(before, mode="eval").body, ast.parse(after, mode="eval").body
    class Replace(ast.NodeTransformer):
        hits = 0
        def visit_Compare(self, current):
            if _dump(current) == _dump(old):
                self.hits += 1
                return ast.copy_location(deepcopy(new), current)
            return self.generic_visit(current)
    selected = Replace()
    selected.visit(node)
    require(selected.hits == 1, "one complete sidecar stage24 comparison is required")


def _node(program, name, kind):
    found = [node for node in program.body if isinstance(node, kind) and node.name == name]
    require(len(found) == 1, "one complete root selection source body required: " + name)
    return found[0]


def selected_program(raw):
    """Select labelled calls and prove an inverse of the entire outer AST."""
    original = ast.parse(raw)
    selected = deepcopy(original)
    changes = (
        ("DepotReader", "__init__", "depots.predecessors(self.physical.read)",
         "_root4_depot_inputs(self)"),
        ("DepotReader", "forward_graph", "depots.bind_graph(raw, stage, profile=self.depot_profile)",
         "_root4_forward_graph(self, depots.bind_graph(raw, stage, profile=self.depot_profile))"),
        ("DepotReader", "depot_record", "depots.observation(self.physical.read)",
         "_root4_depot_record(self)"),
        ("CurrentSidecarInputs", "__init__", "depots.predecessors(self.read)",
         "_root4_depot_inputs(self)"),
        (None, "checked_depot_preimages", "depots.predecessors(selected_read)",
         "_root4_depot_preimages(selected_read)"),
    )
    def method(program, owner, name):
        parent = program if owner is None else _node(program, owner, ast.ClassDef)
        return _node(parent, name, ast.FunctionDef)
    for owner, name, before, after in changes:
        _call_selection(method(selected, owner, name), before, after)
    stage24_before = "SIDECAR.pin(actual) != old_pin"
    stage24_after = "SIDECAR.pin(_root4_stage24_comparison(self, name, actual)) != old_pin"
    _stage24_selection(method(selected, "CurrentSidecarInputs", "__init__"),
                       stage24_before, stage24_after)
    verify = method(selected, "DepotReader", "verify")
    addition = ast.parse("_root4_verify(self)").body[0]
    require(not any(_dump(node) == _dump(addition) for node in ast.walk(original)),
            "root terminal selection already exists")
    verify.body.append(deepcopy(addition))
    restored = deepcopy(selected)
    verify = method(restored, "DepotReader", "verify")
    require(_dump(verify.body.pop()) == _dump(addition), "complete terminal selection inverse differs")
    for owner, name, before, after in reversed(changes):
        _call_selection(method(restored, owner, name), after, before)
    _stage24_selection(method(restored, "CurrentSidecarInputs", "__init__"),
                       stage24_after, stage24_before)
    require(_dump(restored) == _dump(original), "complete retained outer source AST inverse differs")
    return ast.fix_missing_locations(selected)


def _cell(value):
    return (lambda: value).__closure__[0]


class RootRebase:
    """Retain original methods around explicit pure comparison choices."""

    def __init__(self, outer):
        require(outer is _outer(), "root factory selected another outer module")
        self.outer = outer
        raw = (ROOT / outer.SELF).read_bytes()
        require(raw == outer.EXECUTED_SOURCE, "complete executing outer selector differs")
        self.program = selected_program(raw)
        namespace = outer._ndu_namespace(outer.checked_depot_preimages)
        namespace.update(_root4_depot_inputs=_root4_depot_inputs,
                         _root4_depot_preimages=_root4_depot_preimages,
                         _root4_verify=_root4_verify,
                         _root4_forward_graph=_root4_forward_graph,
                         _root4_depot_record=_root4_depot_record,
                         _root4_stage24_comparison=_root4_stage24_comparison)
        module = compile(self.program, str(outer.__file__), "exec", dont_inherit=True,
                         optimize=sys.flags.optimize)
        functions = [code for code in module.co_consts
                     if type(code) is CodeType and code.co_name == "checked_depot_preimages"]
        require(len(functions) == 1, "complete selected depot checker is ambiguous")
        namespace["checked_depot_preimages"] = FunctionType(functions[0], namespace,
                                                             "checked_depot_preimages", (None,))
        code = compiler._class_code(self.program, outer.__file__, "CurrentSidecarInputs")
        namespace["CurrentSidecarInputs"] = __build_class__(
            FunctionType(code, namespace), "CurrentSidecarInputs")
        self.namespace = namespace

    def _checker(self, wrapped):
        require(type(wrapped) is FunctionType and wrapped.__code__.co_freevars == ("original",),
                "complete retained prepare checker closure differs")
        original = wrapped.__closure__[0].cell_contents
        if original.__globals__ is not vars(self.outer):
            return wrapped
        require(vars(self.outer).get(original.__name__) is original,
                "complete retained checker function identity differs")
        chosen = self.namespace[original.__name__]
        result = FunctionType(wrapped.__code__, wrapped.__globals__, wrapped.__name__,
                              wrapped.__defaults__, (_cell(chosen),))
        result.__kwdefaults__ = wrapped.__kwdefaults__
        require(self.outer.LOADED._code_shape(result.__code__) ==
                self.outer.LOADED._code_shape(wrapped.__code__),
                "complete prepare checker method code changed")
        return result

    def __call__(self, original, base, namespace, outer):
        require(outer is self.outer, "root rebase selected a different outer owner")
        selected = dict(namespace)
        for name in compiler.CHECKERS:
            if name in selected:
                selected[name] = self._checker(selected[name])
        selected.update({name: self.namespace[name] for name in
                         ("_root4_depot_inputs", "_root4_depot_preimages", "_root4_verify",
                          "_root4_forward_graph", "_root4_depot_record", "CurrentSidecarInputs")})
        selected["_root4_stage24_comparison"] = self.namespace["_root4_stage24_comparison"]
        if original is not outer.DepotReader:
            return compiler._rebase_class(original, base, selected, outer)
        require(vars(sys.modules[original.__module__]).get(original.__name__) is original,
                "complete original depot class identity differs")
        code = compiler._class_code(self.program, outer.__file__, "DepotReader")
        result = __build_class__(FunctionType(code, selected), "DepotReader", base)
        for name, function in vars(original).items():
            if type(function) is FunctionType and name not in (
                    "__init__", "verify", "forward_graph", "depot_record"):
                require(outer.LOADED._code_shape(vars(result)[name].__code__) ==
                        outer.LOADED._code_shape(function.__code__),
                        "unselected complete depot method changed: " + name)
        return result


class CurrentPublicationRootReader:
    """Keep the sealed 33-path owner and publish separate 34-path maps."""

    def __init__(self, base):
        outer = _outer()
        self._base = base
        self.root, self.take, self.physical = base.root, base.take, base.physical
        self.root_inputs = _inputs(base)
        self.base_paths = _base_paths(outer)
        require(set(base.current_files) == set(base.previous_files) == set(self.base_paths)
                and all(base.current_files[name] == self.root_inputs.current[name]
                        for name in OVERLAPPING_PATHS),
                "retained preparation maps lost the actual current root sources")
        self.current_files = dict(base.current_files,
                                  **{name: self.root_inputs.current[name] for name in ADDITIONAL_PATHS})
        self.previous_files = dict(base.previous_files,
                                   **{name: self.root_inputs.previous[name] for name in ADDITIONAL_PATHS})
        self._base_maps = (dict(base.current_files), dict(base.previous_files))
        self._maps = (dict(self.current_files), dict(self.previous_files))
        self._owners = (base, self.root, self.take, self.physical, self.root_inputs, self.base_paths)
        self.verify()

    def __getattr__(self, name):
        base = vars(self).get("_base")
        if base is None:
            raise AttributeError(name)
        return getattr(base, name)

    def verify(self):
        require((self._base, self.root, self.take, self.physical, self.root_inputs, self.base_paths)
                    == self._owners
                and self._base.physical is self.physical
                and _inputs(self._base) is self.root_inputs,
                "current root composition owner changed")
        require((self._base.current_files, self._base.previous_files) == self._base_maps
                and (self.current_files, self.previous_files) == self._maps
                and set(self.current_files) == set(self.previous_files)
                    == set(self.base_paths) | set(NATIVE_PATHS)
                and len(self.current_files) == 34,
                "complete current root or retained preparation maps changed")
        self._base.verify()
        self.root_inputs.verify()

    def read(self, name):
        if name not in ADDITIONAL_PATHS:
            return self._base.read(name)
        actual = self.physical.read(name)
        require(actual == self.current_files[name] == self.root_inputs.current[name]
                and self.take(name) == actual
                and self.previous_files[name] == self.root_inputs.previous[name],
                "complete actual root metadata or its named comparison changed")
        return self.previous_files[name]

    def forward_graph(self, stage, raw):
        value = self._base.forward_graph(stage, raw)
        require(stage != STAGE or value == self.current_files[release.previous.GRAPH],
                "complete current publication root graph differs from its physical capture")
        self.verify()
        return value

    def publication_root_record(self):
        self.verify()
        value = self.root_inputs.record()
        value.update(retained_preparation_unique_paths=len(self.base_paths),
                     retained_preparation_relation_edges=37,
                     complete_unique_paths=len(self.current_files),
                     complete_relation_edges=41,
                     complete_original_outer_ast_inverse_verified=True,
                     retained_preparation_maps_changed=False,
                     composed_historical_predecessors={
                         name: pin(self.previous_files[name]) for name in NATIVE_PATHS})
        return value


def make_reader(outer=None, *, base=None, preparation=None):
    outer = _outer() if outer is None else outer
    _base_paths(outer)
    rebase = RootRebase(outer)
    def rebase_class(original, selected_base, namespace, selected_outer):
        return rebase(original, selected_base, namespace, selected_outer)
    selected = _prepare(preparation).make_reader(outer, base=base or outer.CurrentSidecarReader,
                                                rebase_class=rebase_class)

    class CurrentRootReader(CurrentPublicationRootReader):
        def __init__(self, root=ROOT, read=None):
            super().__init__(selected(root, read))

    return CurrentRootReader


def checked_preimages(current, old, read=None, *, preparation=None):
    outer = _outer()
    base = _base_paths(outer)
    require(type(current) is dict and type(old) is dict
            and set(current) == set(old) == set(base) | set(NATIVE_PATHS)
            and len(current) == 34, "complete current root fixture domain differs")
    selected = CurrentPublicationRootInputs(ROOT, read)
    try:
        require(all(current[name] == selected.current[name] for name in NATIVE_PATHS)
                and old[release.METADATA] == selected.previous[release.METADATA],
                "root fixture differs from actual sources or the complete metadata predecessor")
        rebased = RootRebase(outer)
        _prepare(preparation).checked_preimages(
            {name: current[name] for name in base}, {name: old[name] for name in base}, read,
            base_paths=outer.SIDECAR_CURRENT_PATHS,
            base_check=rebased.namespace["checked_sidecar_preimages"])
        return True
    finally:
        selected.verify()


def current_bridge_profile(old, selected):
    outer = _outer()
    require(type(selected) is CurrentPublicationRootInputs,
            "current root bridge requires its complete physical selection")
    outer._retained_sidecar_bridge_profile(old)
    require(old["graphs"][STAGE]["current"] == pin(selected.previous[release.previous.GRAPH]),
            "complete retained sidecar/depot root graph endpoint differs")
    value = deepcopy(old)
    value["schema"] = "hepta.hia.current-publication-root-bridge-selection.v1"
    value["graphs"][STAGE]["current"] = pin(selected.current[release.previous.GRAPH])
    value["retained_publication_root_bridge_profile"] = old
    value["root_metadata_selection"] = {
        "path": release.METADATA, "actual_current": pin(selected.current[release.METADATA]),
        "historical_predecessor": pin(selected.previous[release.METADATA])}
    value["publication_root_relations"] = {
        name: {"actual_current": pin(selected.current[name]),
               "historical_predecessor": pin(selected.previous[name])} for name in NATIVE_PATHS}
    value["historical_qualification_transferred"] = False
    value["whole_cold_qualified"] = False
    value["whole_native_delivery_qualified"] = False
    selected.verify()
    return value


def retained_bridge_profile(value):
    require(type(value) is dict and "retained_publication_root_bridge_profile" in value,
            "explicit current publication root bridge selection required")
    selected = CurrentPublicationRootInputs(ROOT)
    try:
        old = value["retained_publication_root_bridge_profile"]
        require(value == current_bridge_profile(old, selected),
                "complete current publication root bridge selection differs")
        return old
    finally:
        selected.verify()


def bridge_view(base, reader):
    def load_profile(root=ROOT, *, read=None):
        selected = reader(root, read)
        try:
            return current_bridge_profile(base.load_profile(root, read=read), selected.root_inputs)
        finally:
            selected.verify()

    def retained_reader(read, *, profile):
        return base.retained_reader(read, profile=retained_bridge_profile(profile))

    def retained_graph(raw, stage, *, profile):
        return base.retained_graph(raw, stage, profile=retained_bridge_profile(profile))

    def bind_graph(raw, stage, *, profile):
        return base.bind_graph(raw, stage, profile=retained_bridge_profile(profile))

    def predecessors(read, *, profile):
        selected = reader(ROOT, read)
        try:
            return base.predecessors(read, profile=retained_bridge_profile(profile))
        finally:
            selected.verify()

    return SimpleNamespace(**dict(vars(base), load_profile=load_profile,
        retained_reader=retained_reader, retained_graph=retained_graph,
        bind_graph=bind_graph, predecessors=predecessors))


def namespaces(outer=None, *, preparation=None):
    outer = _outer() if outer is None else outer
    selected = _prepare(preparation)
    rows = outer._compiler_admission_namespaces()
    modules = (selected, selected.retained, selected.products, selected.generation,
               selected.generation.retained_physical, selected.generation.support,
               selected.physical_evidence,
               selected.physical_evidence.replay,
               sys.modules[__name__], release, release.previous, release.previous.constructor)
    for module in modules:
        outer._checked_ndu_module(module, lambda name: (ROOT / name).read_bytes())
        if not any(current is module for current, _ in rows):
            rows.append((module, outer.HISTORY._namespace(module)))
    return rows


def view(outer=None, *, preparation=None):
    """Choose one explicit complete preparation epoch around the original view."""
    outer = _outer() if outer is None else outer
    selected_preparation = _prepare(preparation)
    reader = make_reader(outer, preparation=selected_preparation)
    source_paths = tuple(dict.fromkeys((*outer.SIDECAR_SOURCES,
                                       *selected_preparation.SOURCES, *SOURCES)))
    namespace = outer._ndu_namespace(outer._sidecar_view)

    def checked(current, old, read=None):
        return checked_preimages(current, old, read, preparation=selected_preparation)

    def selected_namespaces():
        return namespaces(outer, preparation=selected_preparation)

    namespace.update(CurrentSidecarReader=reader, SIDECAR_SOURCES=source_paths,
                     checked_sidecar_preimages=checked,
                     _sidecar_namespaces=selected_namespaces)
    original_sidecar_factory = namespace["_current_sidecar_factory"]

    def current_root_factory(base):
        sidecar = original_sidecar_factory(base)
        selected = outer._ndu_namespace(sidecar.binding_view)
        original_bridge = sidecar.bridge_view
        selected["bridge_view"] = lambda: bridge_view(original_bridge(), reader)
        return SimpleNamespace(**selected)

    # Preserve ordering: both original NDU loader calls capture this bridge.
    namespace["_current_sidecar_factory"] = current_root_factory
    return namespace["_sidecar_view"]()
