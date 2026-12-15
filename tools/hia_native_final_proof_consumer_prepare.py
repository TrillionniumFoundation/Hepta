"""Select the current proof consumer around complete retained preparation.

The existing eleven policy predecessors remain unchanged. Three additional,
named complete buffers retain the old consumer graph and the two public
entrypoint sources. Current descriptors always describe actual current bytes.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import CodeType, FunctionType, ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_final_policy_prepare as previous
from tools import hia_proof_consumer_successor as consumer

SELF = "tools/hia_native_final_proof_consumer_prepare.py"
MODULE = "tools.hia_native_final_proof_consumer_prepare"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (32661, "40bfdaf8d7e0a5d226e7bd09f0cb9437e47d41f062ccd6ba0637fd76c14227db")
ENTRYPOINT_BEFORE = {
    "tools/hia_native_final_native_prepare.py": (6852, "a50b51fad3f0329958e67673d800e12616315a3af4f2f0c97167b9802790e5ef"),
    "tools/hia_native_final_source_derivation.py": (11089, "3f95ada547bc5c26119c5a68739c176b6724f80f51f24cab0de7d79178f72304"),
}
ENTRYPOINT_AFTER = {'tools/hia_native_final_native_prepare.py': (6860, 'fc92887d2d6b46d721c002e2ce13991082f65a5821088e79da0249158e784f9f'), 'tools/hia_native_final_source_derivation.py': (11097, 'd321e78e99f94254ae7c1a18f19a1d1904d3b34199dc06997b00d0490b38eef2')}
ENTRYPOINT_EDIT = (
    b"from tools import hia_native_final_policy_prepare as release",
    b"from tools import hia_native_final_proof_consumer_prepare as release",
)
ADDITIONAL_PATHS = tuple(sorted((consumer.GRAPH, *ENTRYPOINT_BEFORE)))
CURRENT_PATHS = tuple(sorted((*previous.CURRENT_PATHS, *ADDITIONAL_PATHS)))
GRAPH_PATHS = dict(previous.GRAPH_PATHS, **{consumer.STAGE: consumer.GRAPH})
SOURCES = tuple(dict.fromkeys((*previous.SOURCES, SELF, *consumer.SOURCES)))
PROOF_SOURCES = SOURCES
PROOF = previous.PROOF
Capture, HISTORY, LOADED = previous.Capture, previous.HISTORY, previous.LOADED
require, pin = previous.require, previous.pin


def checked_previous():
    raw = Path(previous.__file__).read_bytes()
    require(pin(raw) == PREVIOUS_PIN and previous.EXECUTED_SOURCE == raw,
            "complete eleven-policy preparer differs")
    previous.checked_previous()
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            "executing proof-consumer selector differs")
    require(set(ADDITIONAL_PATHS).isdisjoint(previous.CURRENT_PATHS)
            and len(ADDITIONAL_PATHS) == 3 and len(CURRENT_PATHS) == 14,
            "explicit consumer and public-entrypoint domain differs")
    return raw


def entrypoint_input_predecessor(name, raw):
    require(name in ENTRYPOINT_BEFORE and type(raw) is bytes
            and pin(raw) == tuple(ENTRYPOINT_AFTER[name]),
            "complete current proof-consumer entrypoint differs")
    before, after = ENTRYPOINT_EDIT
    require(raw.count(after) == 1 and raw.count(before) == 0,
            "one explicit current proof-consumer selection required")
    restored = raw.replace(after, before, 1)
    require(pin(restored) == ENTRYPOINT_BEFORE[name]
            and restored.count(before) == 1
            and restored.replace(before, after, 1) == raw,
            "complete public entrypoint inverse or replay differs")
    return restored


def entrypoint_predecessor(name, raw):
    # Run every existing canonical/idempotent/policy-to-proof preimage check
    # against the independently named complete public entrypoint predecessor.
    return previous.entrypoint_predecessor(name, entrypoint_input_predecessor(name, raw))


def _retained_policy_class():
    raw = checked_previous().decode("utf-8")
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.ClassDef) and node.name == "PolicyReader"]
    require(len(nodes) == 1, "complete original policy reader class missing")
    body = ast.get_source_segment(raw, nodes[0])
    require(body is not None, "complete original policy reader source missing")
    namespace = dict(vars(previous), entrypoint_predecessor=entrypoint_predecessor)
    # Compile the complete original module: module-level import knowledge can
    # affect method-call bytecode. Execute only its unchanged class code, with
    # the original base and a private entrypoint binding.
    module_code = compile(raw, str(previous.__file__), "exec",
                          dont_inherit=True, optimize=sys.flags.optimize)
    classes = [code for code in module_code.co_consts
               if type(code) is CodeType and code.co_name == "PolicyReader"]
    require(len(classes) == 1, "complete original policy class code differs")
    selected = __build_class__(FunctionType(classes[0], namespace),
                               "PolicyReader", previous.previous.ProofReader)
    for name, value in vars(previous.PolicyReader).items():
        if type(value) is FunctionType:
            require(LOADED._code_shape(vars(selected)[name].__code__)
                    == LOADED._code_shape(value.__code__),
                    "an original policy-reader method changed: " + name)
    return selected


class ConsumerReader(_retained_policy_class()):
    """Actual source custody plus fourteen separately named whole preimages."""

    def __init__(self, root=ROOT, read=None):
        self.consumer_captures = {}
        self.consumer_namespaces = []
        super().__init__(root, read)
        for name in (SELF, *consumer.SOURCES):
            raw = self.physical.read(name)
            require(self.take(name) == raw,
                    "consumer callback differs from actual physical bytes: " + name)
            self.consumer_captures[name] = raw
        require(self.consumer_captures[SELF] == EXECUTED_SOURCE
                and self.consumer_captures[consumer.SELF] == consumer.EXECUTED_SOURCE,
                "current consumer relationship source differs")
        raw = self.consumer_captures[consumer.GRAPH]
        self.current_files[consumer.GRAPH] = raw
        self.previous_files[consumer.GRAPH] = consumer.predecessor(raw, self.physical.read)
        for name in ENTRYPOINT_BEFORE:
            current = self.physical.read(name)
            self.current_files[name] = current
            self.previous_files[name] = entrypoint_input_predecessor(name, current)
        checked_preimages(self.current_files, self.previous_files)
        self.consumer_namespaces = [
            (previous, HISTORY._namespace(previous)),
            (consumer, HISTORY._namespace(consumer)),
        ]
        self.verify()

    def verify(self):
        super().verify()
        for module, before in self.consumer_namespaces:
            require(sys.modules.get(module.__name__) is module,
                    "consumer relationship module was replaced")
            HISTORY._verify_namespace(module, before)
        for name, raw in self.consumer_captures.items():
            require(self.take(name) == raw,
                    "terminal consumer callback differs from complete current bytes: " + name)
        self.physical.verify()

    def forward_graph(self, stage, raw):
        if stage != consumer.STAGE:
            return super().forward_graph(stage, raw)
        require(raw == self.previous_files[consumer.GRAPH],
                "retained author did not reproduce the complete previous proof consumer")
        result = consumer.forward(raw, self.physical.read)
        require(result == self.current_files[consumer.GRAPH],
                "author did not reproduce the complete current proof consumer")
        self.verify()
        return result

    def consumer_record(self):
        self.verify()
        record = consumer.observation(self.current_files[consumer.GRAPH], self.physical.read)
        return dict(record,
            additional_whole_predecessors={
                name: {"actual_current": consumer.pin(self.current_files[name]),
                       "historical_predecessor": consumer.pin(self.previous_files[name])}
                for name in ADDITIONAL_PATHS},
            complete_original_policy_predecessors=11,
            complete_additional_predecessors=3,
            current_physical_capture_rewritten=False)


def checked_preimages(current, old):
    require(type(current) is dict and type(old) is dict
            and set(current) == set(old) == set(CURRENT_PATHS),
            "copied fixture requires eleven policy and three consumer preimages")
    previous.checked_preimages(
        {name: current[name] for name in previous.CURRENT_PATHS},
        {name: old[name] for name in previous.CURRENT_PATHS})
    require(consumer.predecessor(current[consumer.GRAPH]) == old[consumer.GRAPH],
            "complete consumer fixture inverse differs")
    for name in ENTRYPOINT_BEFORE:
        require(entrypoint_input_predecessor(name, current[name]) == old[name],
                "complete public entrypoint fixture inverse differs")
    return True


def _policy_namespaces():
    rows = previous._policy_namespaces()
    rows.extend((module, HISTORY._namespace(module)) for module in (previous, consumer))
    return rows


def _previous_view():
    checked_previous()
    namespace = dict(vars(previous), MODULE=MODULE, PolicyReader=ConsumerReader,
                     SOURCES=SOURCES, GRAPH_PATHS=GRAPH_PATHS,
                     checked_preimages=checked_preimages,
                     _policy_namespaces=_policy_namespaces)
    original = previous._previous_view
    selected = FunctionType(original.__code__, namespace, original.__name__,
                            original.__defaults__, original.__closure__)
    selected.__kwdefaults__ = original.__kwdefaults__
    require(LOADED._code_shape(selected.__code__) == LOADED._code_shape(original.__code__),
            "complete original preparation factory changed")
    return selected()


def historical_reader(read, *, root=ROOT):
    selected = ConsumerReader(root, read)
    selected.verify()
    return selected.read


def historical_buffers(capture):
    """Keep extra current-source relationships separate from the old 18 rows."""
    selected = ConsumerReader(capture.root, capture.read)
    return selected, {name: selected.previous_files[name] for name in ADDITIONAL_PATHS}



# Keep the preceding fourteen-input API as an explicit historical domain.
# Normal preparation additionally binds five current generation-depot inputs.
from tools import hia_current_generation_depot_successor as depots

DEPOT_PATHS = tuple(sorted(depots.PATHS))
DEPOT_CURRENT_PATHS = tuple(sorted((*CURRENT_PATHS, *DEPOT_PATHS)))
DEPOT_GRAPH_PATHS = dict(GRAPH_PATHS, **{depots.STAGE: depots.GRAPH})
DEPOT_SOURCES = tuple(dict.fromkeys((*SOURCES, *depots.SOURCES)))
SOURCES = DEPOT_SOURCES
PROOF_SOURCES = DEPOT_SOURCES


class DepotReader(ConsumerReader):
    """Actual input custody plus nineteen named complete source preimages."""

    def __init__(self, root=ROOT, read=None):
        self.depot_captures = {}
        self.depot_namespaces = []
        self.depot_profile = None
        super().__init__(root, read)
        require(len(DEPOT_PATHS) == 5 and len(DEPOT_CURRENT_PATHS) == 19
                and set(DEPOT_PATHS).isdisjoint(CURRENT_PATHS),
                "complete depot predecessor inventory differs")
        for name in depots.SOURCES:
            raw = self.physical.read(name)
            require(self.take(name) == raw,
                    "depot callback differs from actual complete bytes: " + name)
            self.depot_captures[name] = raw
        old, self.depot_profile = depots.predecessors(self.physical.read)
        for name in DEPOT_PATHS:
            self.current_files[name] = self.depot_captures[name]
            self.previous_files[name] = old[name]
        checked_depot_preimages(self.current_files, self.previous_files, self.physical.read)
        self.depot_namespaces = [(module, HISTORY._namespace(module))
                                for module in (depots, depots.depots, depots.catalog_author)]
        self.verify()

    def verify(self):
        super().verify()
        for module, before in self.depot_namespaces:
            require(sys.modules.get(module.__name__) is module,
                    "depot relation module was replaced")
            HISTORY._verify_namespace(module, before)
        for name, raw in self.depot_captures.items():
            require(self.take(name) == raw,
                    "terminal depot callback differs from physical bytes: " + name)
        self.physical.verify()

    def forward_graph(self, stage, raw):
        if stage != depots.STAGE:
            return super().forward_graph(stage, raw)
        require(raw == self.previous_files[depots.GRAPH],
                "retained author did not reproduce the whole previous root graph")
        result = depots.bind_graph(raw, stage, profile=self.depot_profile)
        require(result == self.current_files[depots.GRAPH],
                "depot author did not reproduce the complete current root graph")
        self.verify()
        return result

    def depot_record(self):
        self.verify()
        return depots.observation(self.physical.read)


def checked_depot_preimages(current, old, read=None):
    require(type(current) is dict and type(old) is dict
            and set(current) == set(old) == set(DEPOT_CURRENT_PATHS),
            "copied fixture requires fourteen consumer and five depot preimages")
    checked_preimages({name: current[name] for name in CURRENT_PATHS},
                      {name: old[name] for name in CURRENT_PATHS})
    selected_read = read or (lambda name: current[name] if name in current else (ROOT / name).read_bytes())
    expected, _ = depots.predecessors(selected_read)
    require(all(expected[name] == old[name] for name in DEPOT_PATHS),
            "complete five-source depot inverse differs")
    return True


def _depot_namespaces():
    rows = _policy_namespaces()
    rows.extend((module, HISTORY._namespace(module))
                for module in (depots, depots.depots, depots.catalog_author))
    return rows



def _current_depot_bridge_profile(old, profile):
    # This is a separately named current selection; the complete retained
    # profile remains nested and is passed unchanged to every original reader.
    original = previous.previous.BRIDGE.checked_profile(old)
    require(original == old
            and old["graphs"][depots.STAGE]["current"] == profile["relations"][depots.GRAPH]["before"],
            "complete historical bridge/root endpoint differs")
    selected = json.loads(json.dumps(old))
    selected["schema"] = "hepta.hia.current-generation-depot-bridge-selection.v1"
    selected["graphs"][depots.STAGE]["current"] = dict(profile["relations"][depots.GRAPH]["after"])
    selected["retained_bridge_profile"] = old
    selected["generation_depot_profile"] = dict(depots.PROFILE_PIN)
    selected["historical_qualification_transferred"] = False
    selected["whole_cold_qualified"] = False
    selected["whole_native_delivery_qualified"] = False
    return selected


def _retained_depot_bridge_profile(value):
    require(type(value) is dict and "retained_bridge_profile" in value,
            "explicit current depot bridge selection required")
    old = value["retained_bridge_profile"]
    profile = depots.load_profile()
    require(value == _current_depot_bridge_profile(old, profile),
            "complete current depot bridge selection differs")
    return old


def _current_depot_bridge_view(base):
    def load_profile(root=ROOT, *, read=None):
        selected = DepotReader(root, read)
        try:
            old = base.load_profile(root, read=read)
            return _current_depot_bridge_profile(old, selected.depot_profile)
        finally:
            selected.verify()

    def retained_reader(read, *, profile):
        return base.retained_reader(read, profile=_retained_depot_bridge_profile(profile))

    def retained_graph(raw, stage, *, profile):
        return base.retained_graph(raw, stage, profile=_retained_depot_bridge_profile(profile))

    def bind_graph(raw, stage, *, profile):
        return base.bind_graph(raw, stage, profile=_retained_depot_bridge_profile(profile))

    def predecessors(read, *, profile):
        selected = DepotReader(ROOT, read)
        try:
            old = _retained_depot_bridge_profile(profile)
            return previous.previous.BRIDGE.predecessors(selected.read, profile=old)
        finally:
            selected.verify()

    return SimpleNamespace(**dict(vars(base), load_profile=load_profile,
        retained_reader=retained_reader, retained_graph=retained_graph,
        bind_graph=bind_graph, predecessors=predecessors))


def _current_depot_factory(base):
    # Rebind complete existing functions into one private namespace. Only the
    # bridge selection changes; its old profile and all old algorithms remain.
    before = base.binding_view.__globals__
    namespace = dict(before)
    original_bridge = base.bridge_view
    for name, value in before.items():
        if type(value) is FunctionType and value.__globals__ is before:
            selected = FunctionType(value.__code__, namespace, value.__name__,
                                    value.__defaults__, value.__closure__)
            selected.__kwdefaults__ = value.__kwdefaults__
            selected.__annotations__ = value.__annotations__.copy()
            require(LOADED._code_shape(selected.__code__) == LOADED._code_shape(value.__code__),
                    "complete current depot factory method changed: " + name)
            namespace[name] = selected
    namespace["bridge_view"] = lambda: _current_depot_bridge_view(original_bridge())
    return SimpleNamespace(**namespace)



def _depot_view():
    checked_previous()
    namespace = dict(vars(previous), MODULE=MODULE, PolicyReader=DepotReader,
                     SOURCES=DEPOT_SOURCES, GRAPH_PATHS=DEPOT_GRAPH_PATHS,
                     checked_preimages=checked_depot_preimages,
                     _policy_namespaces=_depot_namespaces)
    original = previous._previous_view
    selected = FunctionType(original.__code__, namespace, original.__name__,
                            original.__defaults__, original.__closure__)
    selected.__kwdefaults__ = original.__kwdefaults__
    require(LOADED._code_shape(selected.__code__) == LOADED._code_shape(original.__code__),
            "complete original depot preparation factory changed")
    return _current_depot_factory(selected())


def depot_historical_buffers(capture):
    selected = DepotReader(capture.root, capture.read)
    return selected, {name: selected.previous_files[name] for name in DEPOT_PATHS}



from tools import hia_borrowed_u64_release_binding as NDU_BINDING
from tools import hia_ndu_binding_successor as NDU_STRICT
from tools import hia_ndu_constructor_successor as NDU_CONSTRUCTOR

NDU_BINDING_SOURCE = "tools/hia_borrowed_u64_release_binding.py"
NDU_BINDING_PIN = (12997, "a96414490ef19dcc15b0586b4625318475faa4c2f0d032b3b2ad69bbc49bd369")
NDU_PATHS = tuple(sorted((NDU_CONSTRUCTOR.RANK, NDU_CONSTRUCTOR.GRAPH,
                         NDU_CONSTRUCTOR.PACKAGE_POLICY, *NDU_CONSTRUCTOR.HOST_SOURCES)))
NDU_CURRENT_PATHS = tuple(sorted((*DEPOT_CURRENT_PATHS, *NDU_PATHS)))
NDU_SOURCES = tuple(dict.fromkeys((*DEPOT_SOURCES, *NDU_PATHS,
    NDU_BINDING_SOURCE, NDU_BINDING.PROFILE_PATH, NDU_STRICT.SELF,
    NDU_STRICT.PROFILE, NDU_CONSTRUCTOR.SELF, NDU_CONSTRUCTOR.PROFILE,
    NDU_CONSTRUCTOR.CONSTRUCTION, NDU_CONSTRUCTOR.OBSERVER)))
PROOF_SOURCES = NDU_SOURCES
NDU_RANK_READ = (
    "            from tools.hia_ndu_binding_successor import retained_contract\n"
    "            raw_source = retained_contract(raw_source, read=lambda path: (root / path).read_bytes())\n"
)
NDU_SELECTED_RANK_READ = "            raw_source = _current_ndu_rank(raw_source)\n"

def _checked_ndu_module(module, read):
    """Bind actual source and every defined function without changing a module."""
    require(type(module) is ModuleType and sys.modules.get(module.__name__) is module,
            "current NDU module identity differs")
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    raw = read(name)
    require(path == ROOT / name, "current NDU module belongs to another checkout")
    if hasattr(module, "EXECUTED_SOURCE"):
        require(module.EXECUTED_SOURCE == raw, "executing NDU source differs: " + name)
    if module is NDU_BINDING:
        require(pin(raw) == NDU_BINDING_PIN, "complete original u64 loader differs")
    parsed = ast.parse(raw)
    compiled = compile(raw, str(path), "exec", dont_inherit=True, optimize=sys.flags.optimize)
    codes = {item.co_name: item for item in compiled.co_consts if type(item) is CodeType}
    for node in parsed.body:
        if isinstance(node, ast.FunctionDef):
            actual = vars(module).get(node.name)
            require(type(actual) is FunctionType and actual.__globals__ is vars(module)
                    and LOADED._code_shape(actual.__code__) == LOADED._code_shape(codes[node.name]),
                    "complete NDU function differs: " + name + ":" + node.name)
        elif isinstance(node, ast.ClassDef):
            current_class = vars(module).get(node.name)
            require(type(current_class) is type, "complete NDU class differs: " + node.name)
            methods = {item.co_name: item for item in codes[node.name].co_consts
                       if type(item) is CodeType}
            for method in node.body:
                if isinstance(method, ast.FunctionDef):
                    actual = vars(current_class).get(method.name)
                    if isinstance(actual, (staticmethod, classmethod)):
                        actual = actual.__func__
                    require(type(actual) is FunctionType and actual.__globals__ is vars(module)
                            and LOADED._code_shape(actual.__code__) ==
                                LOADED._code_shape(methods[method.name]),
                            "complete NDU method differs: " + node.name + ":" + method.name)
    return raw


class CurrentNduInputs:
    """Current descriptors and seven separately labelled whole preimages."""
    def __init__(self, root=ROOT, read=None, *, physical=None):
        self.root = Path(root).absolute()
        require(self.root == ROOT and self.root == self.root.resolve(strict=True),
                "current NDU inputs require their actual executing checkout")
        self.physical = Capture(self.root) if physical is None else physical
        require(type(self.physical) is Capture and self.physical.root == self.root,
                "current NDU physical capture owner differs")
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        self.captures = {}
        self.loader_checks = 0
        self.modules = (sys.modules[__name__], NDU_BINDING, NDU_STRICT,
                        NDU_CONSTRUCTOR, NDU_BINDING.toolchain)
        for module in self.modules:
            _checked_ndu_module(module, self.read)
        self.namespaces = [(module, HISTORY._namespace(module)) for module in self.modules]
        self.previous, self.constructor_profile = NDU_CONSTRUCTOR.predecessors(self.read)
        require(set(self.previous) == set(NDU_PATHS) and len(self.previous) == 7,
                "complete current constructor predecessor domain differs")
        self.current = {name: self.read(name) for name in NDU_PATHS}
        self._current, self._previous = dict(self.current), dict(self.previous)
        self._constructor_profile = NDU_CONSTRUCTOR.canonical(self.constructor_profile)
        require(NDU_CONSTRUCTOR.pin(self.previous[NDU_CONSTRUCTOR.RANK]) == NDU_STRICT.CURRENT_RANK,
                "constructor does not recover the complete strict contract")
        self.pre_strict_rank = NDU_STRICT.retained_contract(
            self.previous[NDU_CONSTRUCTOR.RANK], read=self.historical_read)
        require(NDU_STRICT.pin(self.pre_strict_rank) == NDU_STRICT.PREVIOUS_RANK,
                "strict relation does not recover its complete original contract")
        profile_raw = self.read(NDU_BINDING.PROFILE_PATH)
        require(sha256(profile_raw).hexdigest() == NDU_BINDING.PROFILE_SHA256,
                "complete retained u64 profile differs")
        self.profile_data = json.loads(profile_raw)
        names = {self.profile_data["construction_evidence"]["path"]}
        for field in ("retained_authors", "current_sources", "retained_profiles"):
            names.update(self.profile_data[field])
        for name in sorted(names):
            self.read(name)
        self.verify()

    def read(self, name):
        actual = self.physical.read(name)
        require(self.take(name) == actual, "NDU callback differs from actual physical bytes: " + name)
        require(name not in self.captures or self.captures[name] == actual,
                "current NDU physical bytes changed: " + name)
        self.captures[name] = actual
        return actual

    def historical_read(self, name):
        actual = self.read(name)
        return self.previous.get(name, actual)

    def verify(self):
        require(self.current == self._current and self.previous == self._previous
                and NDU_CONSTRUCTOR.canonical(self.constructor_profile) == self._constructor_profile,
                "complete NDU historical selection changed")
        require(self.profile_data == json.loads(self.captures[NDU_BINDING.PROFILE_PATH]),
                "complete retained loader profile data changed")
        for module, namespace in self.namespaces:
            require(sys.modules.get(module.__name__) is module, "current NDU module was replaced")
            HISTORY._verify_namespace(module, namespace)
        for name, raw in tuple(self.captures.items()):
            require(self.take(name) == raw, "terminal NDU callback differs: " + name)
        self.physical.verify()

    def retained_rank(self, physical_raw):
        require(physical_raw == self.read(NDU_CONSTRUCTOR.RANK),
                "loader did not read the actual complete current rank contract")
        selected = self.previous[NDU_CONSTRUCTOR.RANK]
        require(NDU_STRICT.pin(selected) == NDU_STRICT.CURRENT_RANK,
                "complete strict constructor predecessor differs")
        result = NDU_STRICT.retained_contract(selected, read=self.historical_read)
        require(result == self.pre_strict_rank, "complete original rank comparison changed")
        return result


    def load_profile(self, root=ROOT):
        require(Path(root).absolute() == self.root, "NDU loader selected another root")
        self.verify()
        raw = self.read(NDU_BINDING_SOURCE)
        require(pin(raw) == NDU_BINDING_PIN, "complete retained loader source differs")
        original = ModuleType("tools._hia_original_ndu_release_profile")
        original.__file__, original.__package__ = str(self.root / NDU_BINDING_SOURCE), "tools"
        exec(compile(raw, original.__file__, "exec"), vars(original))
        require(original.load_profile.__code__ == NDU_BINDING.load_profile.__code__,
                "original complete loader body differs from its physical source")
        text = raw.decode("utf-8")
        require(text.count(NDU_RANK_READ) == 1 and NDU_SELECTED_RANK_READ not in text,
                "complete original rank-read inventory differs")
        chosen = text.replace(NDU_RANK_READ, NDU_SELECTED_RANK_READ)
        require(chosen.count(NDU_SELECTED_RANK_READ) == 1 and
                chosen.replace(NDU_SELECTED_RANK_READ, NDU_RANK_READ).encode("utf-8") == raw,
                "complete original loader source inverse differs")
        selected = ModuleType("tools._hia_current_ndu_release_profile")
        selected.__file__, selected.__package__ = original.__file__, "tools"
        selected._current_ndu_rank = self.retained_rank
        exec(compile(chosen, selected.__file__, "exec"), vars(selected))
        try:
            result = selected.load_profile(self.root)
            require(result == self.profile_data, "current selection changed the original profile")
            self.loader_checks += 1
            return result
        finally:
            self.verify()

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-ndu-release-selection.v1",
            "actual_rank": NDU_CONSTRUCTOR.pin(self.current[NDU_CONSTRUCTOR.RANK]),
            "strict_predecessor": NDU_STRICT.pin(self.previous[NDU_CONSTRUCTOR.RANK]),
            "pre_strict_comparison": NDU_STRICT.pin(self.pre_strict_rank),
            "historical_predecessors": {name: NDU_CONSTRUCTOR.pin(self.previous[name]) for name in NDU_PATHS},
            "physical_inputs": {name: dict(NDU_CONSTRUCTOR.pin(raw),
                identity=list(self.physical.rows[name][1])) for name, raw in sorted(self.captures.items())},
            "retained_loader_checks": self.loader_checks,
            "complete_constructor_and_strict_inverse_forward_verified": True,
            "physical_capture_rewritten": False, "historical_source_published": False,
            "historical_qualification_transferred": False, "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        }


def _profile_call_program(original, old, new, count):
    """Select exact complete calls and prove the whole original AST inverse."""
    before, after = ast.parse(old, mode="eval").body, ast.parse(new, mode="eval").body
    dump = lambda value: ast.dump(value, include_attributes=False)
    require(not any(dump(node) == dump(after) for node in ast.walk(original)),
            "current NDU profile call was already selected")
    class Replace(ast.NodeTransformer):
        def __init__(self, source, target):
            self.source, self.target, self.hits = source, target, 0
        def visit_Call(self, node):
            if dump(node) == dump(self.source):
                self.hits += 1
                return ast.copy_location(deepcopy(self.target), node)
            return self.generic_visit(node)
    forward = Replace(before, after)
    chosen = forward.visit(deepcopy(original))
    reverse = Replace(after, before)
    restored = reverse.visit(deepcopy(chosen))
    require(forward.hits == reverse.hits == count and dump(restored) == dump(original),
            "complete original NDU profile-call AST inverse differs")
    return chosen


def _ndu_function(function, namespace):
    chosen = FunctionType(function.__code__, namespace, function.__name__,
                          function.__defaults__, function.__closure__)
    chosen.__kwdefaults__ = function.__kwdefaults__
    chosen.__annotations__ = function.__annotations__.copy()
    require(LOADED._code_shape(chosen.__code__) == LOADED._code_shape(function.__code__),
            "complete current NDU private function changed")
    return chosen


def _ndu_namespace(function):
    before = function.__globals__
    namespace = dict(before)
    for name, value in before.items():
        if type(value) is FunctionType and value.__globals__ is before:
            namespace[name] = _ndu_function(value, namespace)
    return namespace


def _current_ndu_binding_view(base):
    """Preserve complete bridge functions around both original loader calls."""
    selected = CurrentNduInputs(ROOT)
    namespace = _ndu_namespace(base.prepare)
    original_selected, original_prepare = namespace["_selected"], namespace["prepare"]

    def selected_function(raw, name):
        original = base.selected_function(raw, name)
        if name != "prepare":
            return original
        return _profile_call_program(original, "retained.load_profile(root)",
                                     "_current_ndu_profile(root)", 2)

    def select(root, name):
        selected_root, capture, profile, function, runtime_verify = original_selected(root, name)
        require(selected_root == selected.root, "current binding selected another source")
        current = _ndu_function(function,
            dict(function.__globals__, _current_ndu_profile=selected.load_profile))
        def verify():
            runtime_verify()
            selected.verify()
        verify()
        return selected_root, capture, profile, current, verify

    def prepare(root=ROOT, *, write=False):
        before_checks = selected.loader_checks
        try:
            result = original_prepare(root, write=write)
            require(result["retained_preparation"]["retained_graphs_replayed"] == 14
                    and selected.loader_checks - before_checks == 2,
                    "current NDU selection omitted an original binding or terminal loader check")
            return dict(result, native_final_ndu_binding_selection=selected.record())
        finally:
            selected.verify()

    namespace.update(selected_function=selected_function, _selected=select, prepare=prepare)
    return SimpleNamespace(**namespace)


def checked_ndu_preimages(current, old, read=None):
    require(type(current) is dict and type(old) is dict
            and set(current) == set(old) == set(NDU_CURRENT_PATHS)
            and len(NDU_CURRENT_PATHS) == 26 and set(NDU_PATHS).isdisjoint(DEPOT_CURRENT_PATHS),
            "copied fixture requires nineteen original and seven constructor preimages")
    checked_depot_preimages({name: current[name] for name in DEPOT_CURRENT_PATHS},
                            {name: old[name] for name in DEPOT_CURRENT_PATHS}, read)
    selected = CurrentNduInputs(ROOT, read)
    try:
        require({name: current[name] for name in NDU_PATHS} == selected.current
                and {name: old[name] for name in NDU_PATHS} == selected.previous,
                "complete constructor fixture differs from actual current inputs")
    finally:
        selected.verify()
    return True


class CurrentNduReader(DepotReader):
    """Keep all original nineteen rows and separately bind seven NDU rows."""
    def __init__(self, root=ROOT, read=None):
        self.ndu_inputs = None
        super().__init__(root, read)
        self.ndu_inputs = CurrentNduInputs(root, self.take, physical=self.physical)
        self.current_files.update(self.ndu_inputs.current)
        self.previous_files.update(self.ndu_inputs.previous)
        checked_ndu_preimages(self.current_files, self.previous_files, self.physical.read)
        self.verify()

    def verify(self):
        super().verify()
        if self.ndu_inputs is not None:
            self.ndu_inputs.verify()

    def ndu_record(self):
        self.verify()
        return self.ndu_inputs.record()


def _ndu_namespaces():
    rows = _depot_namespaces()
    for module in (sys.modules[__name__], NDU_BINDING, NDU_STRICT, NDU_CONSTRUCTOR,
                   NDU_BINDING.toolchain):
        _checked_ndu_module(module, lambda name: (ROOT / name).read_bytes())
        rows.append((module, HISTORY._namespace(module)))
    return rows


def _current_ndu_factory(base):
    namespace = _ndu_namespace(base.binding_view)
    original_binding = base.binding_view
    def binding_view(selected_bridge=None):
        selected_bridge = namespace["bridge_view"]() if selected_bridge is None else selected_bridge
        return _current_ndu_binding_view(original_binding(selected_bridge))
    namespace["binding_view"] = binding_view
    return SimpleNamespace(**namespace)


def _ndu_view():
    checked_previous()
    namespace = dict(globals(), DepotReader=CurrentNduReader, DEPOT_SOURCES=NDU_SOURCES,
                     checked_depot_preimages=checked_ndu_preimages,
                     _depot_namespaces=_ndu_namespaces)
    factory = _ndu_function(_depot_view, namespace)
    return _current_ndu_factory(factory())


def proof_generated(read=None, *, include_selection=False):
    """Run the complete sealed proof author with the explicit current profile."""
    selected = CurrentNduInputs(ROOT, read)
    from tools import hia_native_final_source_profile as tables_author
    for name in tables_author.SOURCES:
        selected.read(name)
    table_source = selected.read(tables_author.SELF)
    require(pin(table_source) == (16473, "d3c5d9fdc5e8c5da995384590fa14a6d96ed0cf2c42c52523d9743f9d2cca196")
            and table_source == tables_author.EXECUTED_SOURCE,
            "complete final stage-table author differs")
    compiled = compile(table_source, str(tables_author.__file__), "exec",
                       dont_inherit=True, optimize=sys.flags.optimize)
    codes = {item.co_name: item for item in compiled.co_consts if type(item) is CodeType}
    for name in ("checked_previous", "checked_document", "_group", "_replace_group",
                 "stage_tables", "inverse_stage_table", "compose_stage_table"):
        function = vars(tables_author).get(name)
        require(type(function) is FunctionType and function.__globals__ is vars(tables_author)
                and LOADED._code_shape(function.__code__) == LOADED._code_shape(codes[name]),
                "complete stage-table function differs: " + name)
    table_namespace = HISTORY._namespace(tables_author)
    tables = tables_author.stage_tables()
    physical_table = selected.read(PROOF.SOURCE_TABLE)
    require(physical_table == tables["combined_36_proof_register"]
            and tables_author.inverse_stage_table(physical_table) == tables["retained_37"]
            and tables_author.compose_stage_table(tables["retained_37"]) == physical_table,
            "complete current stage-table inverse and forward replay differ")

    def historical_read(name):
        actual = selected.read(name)
        if name == PROOF.SOURCE_TABLE:
            require(actual == physical_table, "actual current stage table changed")
            return tables["proof_37"]
        return actual

    raw, _ = previous.previous._checked_module(PROOF, selected.read)
    functions = [node for node in ast.parse(raw).body
                 if isinstance(node, ast.FunctionDef) and node.name == "generated"]
    require(len(functions) == 1, "complete original proof author inventory differs")
    program = _profile_call_program(ast.Module(body=functions, type_ignores=[]),
        "u64.load_profile(ROOT)", "_current_ndu_profile(ROOT)", 1)
    namespace = dict(vars(PROOF), _current_ndu_profile=selected.load_profile)
    exec(compile(ast.fix_missing_locations(program), "<current-ndu-complete-proof-author>", "exec"),
         namespace)
    try:
        result = namespace["generated"](historical_read)
        require(result[PROOF.SOURCE_TABLE] == tables["proof_37"],
                "complete original proof author did not reproduce its own table")
        original_table = PROOF.source_table_predecessor(result[PROOF.SOURCE_TABLE])
        require(original_table == tables["retained_37"],
                "complete original proof table inverse differs")
        result[PROOF.SOURCE_TABLE] = tables_author.compose_stage_table(original_table)
        require(set(result) == {PROOF.RECIPE, PROOF.SOURCE_TABLE}
                and all(raw == selected.read(name) for name, raw in result.items())
                and selected.loader_checks == 1,
                "complete current proof author did not reproduce actual source")
        record = dict(selected.record(), proof_table_selection={
            "actual_current": PROOF.pin(physical_table),
            "historical_proof": PROOF.pin(tables["proof_37"]),
            "historical_original": PROOF.pin(original_table),
            "returned_current": PROOF.pin(result[PROOF.SOURCE_TABLE]),
            "complete_inverse_and_forward_verified": True})
        return (result, record) if include_selection else result
    finally:
        HISTORY._verify_namespace(tables_author, table_namespace)
        selected.verify()



from tools import hia_sidecar_callback_release_binding as SIDECAR

SIDECAR_STAGE = "generation_sidecar"
SIDECAR_PATHS = tuple(sorted(SIDECAR.NATIVE_PATHS))
SIDECAR_CURRENT_PATHS = tuple(sorted((*NDU_CURRENT_PATHS, *SIDECAR_PATHS)))
SIDECAR_GRAPH_PATHS = dict(DEPOT_GRAPH_PATHS, **{SIDECAR_STAGE: SIDECAR.RECIPE})


def _sidecar_dependencies():
    raw = (ROOT / SIDECAR.PROFILE).read_bytes()
    require(SIDECAR.pin(raw) == SIDECAR.PROFILE_PIN,
            "complete sidecar dependency profile differs")
    record = json.loads(raw)
    names = (SIDECAR.SELF, SIDECAR.AUTHOR, SIDECAR.PROFILE,
             SIDECAR.admission.FIXTURE, *SIDECAR_PATHS,
             *record["source_files"], *record["stage24_unchanged"],
             *(row["path"] for row in record["evidence"].values()))
    require(all(type(name) is str and name and not name.startswith("/")
                and "\\" not in name and ".." not in Path(name).parts for name in names),
            "sidecar dependency paths differ")
    return tuple(dict.fromkeys(names))


SIDECAR_SOURCES = tuple(dict.fromkeys((*NDU_SOURCES, *_sidecar_dependencies())))
PROOF_SOURCES = SIDECAR_SOURCES


def _sidecar_constants():
    return SIDECAR.encoded({
        "profile": SIDECAR.PROFILE_PIN, "old_pins": SIDECAR.OLD_PINS,
        "paths": SIDECAR.NATIVE_PATHS, "roles": SIDECAR.ROLES,
        "author_base": SIDECAR.admission.BASE,
        "author_base_carrier": SIDECAR.admission.BASE_CARRIER,
    })


class CurrentSidecarInputs:
    """Actual sidecar inputs with five separately named complete preimages."""

    def __init__(self, root=ROOT, read=None, *, physical=None):
        self.root = Path(root).absolute()
        require(self.root == ROOT and self.root == self.root.resolve(strict=True),
                "sidecar selection requires its actual executing checkout")
        self.physical = Capture(self.root) if physical is None else physical
        require(type(self.physical) is Capture and self.physical.root == self.root,
                "sidecar physical capture owner differs")
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        self.captures = {}
        self.modules = (sys.modules[__name__], SIDECAR, SIDECAR.admission, NDU_BINDING.toolchain)
        for module in self.modules:
            _checked_ndu_module(module, self.read)
        require(SIDECAR.parse_graph is NDU_BINDING.toolchain.parse_graph
                and SIDECAR.encode_graph is NDU_BINDING.toolchain.encode_graph,
                "sidecar graph codec source binding differs")
        self.namespaces = [(module, HISTORY._namespace(module)) for module in self.modules]
        self.constants = _sidecar_constants()
        for name in _sidecar_dependencies():
            self.read(name)
        context = SIDECAR.context(self.root, read=self.read)
        self.profile = context[0]
        self.previous = {**context[1], **context[3]}
        authored = SIDECAR._endpoints(context)
        self.current = {name: self.read(name) for name in SIDECAR_PATHS}
        require(set(self.previous) == set(self.current) == set(SIDECAR_PATHS)
                and len(self.current) == 5 and self.current == authored,
                "five actual sidecar endpoints are not the complete registered successor")
        self._current, self._previous = dict(self.current), dict(self.previous)
        self._profile = SIDECAR.encoded(self.profile)
        self.stage24 = {}
        depot_old = None
        for name, old_pin in self.profile["stage24_unchanged"].items():
            actual = self.read(name)
            if SIDECAR.pin(actual) != old_pin:
                require(name == depots.GRAPH, "sidecar stage24 changed outside the reviewed depot graph")
                if depot_old is None:
                    depot_old, _ = depots.predecessors(self.read)
                require(SIDECAR.pin(depot_old[name]) == old_pin,
                        "depot graph does not recover the complete sidecar stage24 predecessor")
            self.stage24[name] = {"historical": old_pin, "physical_current": SIDECAR.pin(actual)}
        self._stage24 = SIDECAR.encoded(self.stage24)
        self.verify()

    def read(self, name):
        actual = self.physical.read(name)
        require(self.take(name) == actual,
                "sidecar callback differs from actual physical bytes: " + name)
        require(name not in self.captures or self.captures[name] == actual,
                "complete current sidecar input changed: " + name)
        self.captures[name] = actual
        return actual

    def verify(self):
        require(self.current == self._current and self.previous == self._previous
                and SIDECAR.encoded(self.profile) == self._profile
                and SIDECAR.encoded(self.stage24) == self._stage24
                and _sidecar_constants() == self.constants,
                "complete sidecar source selection or constants changed")
        for module, namespace in self.namespaces:
            require(sys.modules.get(module.__name__) is module, "sidecar source module was replaced")
            HISTORY._verify_namespace(module, namespace)
        for name, raw in tuple(self.captures.items()):
            require(self.take(name) == raw, "terminal sidecar callback differs: " + name)
        self.physical.verify()

    def graph_forward(self, raw):
        require(raw == self.previous[SIDECAR.RECIPE],
                "retained author did not reproduce the complete previous sidecar graph")
        generated = SIDECAR.outputs(self.root, read=self.read)
        require(generated == self.current,
                "sidecar author did not reproduce all five actual current endpoints")
        self.verify()
        return generated[SIDECAR.RECIPE]

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-sidecar-release-selection.v1",
            "complete_predecessors": 5,
            "paths": {name: {"actual_current": SIDECAR.pin(self.current[name]),
                             "historical_predecessor": SIDECAR.pin(self.previous[name])}
                      for name in SIDECAR_PATHS},
            "current_stage24_selection": self.stage24,
            "physical_inputs": {name: dict(SIDECAR.pin(raw),
                identity=list(self.physical.rows[name][1])) for name, raw in sorted(self.captures.items())},
            "complete_inverse_and_forward_verified": True,
            "physical_capture_rewritten": False, "historical_source_published": False,
            "historical_qualification_transferred": False, "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        }


def checked_sidecar_preimages(current, old, read=None):
    require(type(current) is dict and type(old) is dict
            and set(current) == set(old) == set(SIDECAR_CURRENT_PATHS)
            and len(SIDECAR_CURRENT_PATHS) == 31
            and set(SIDECAR_PATHS).isdisjoint(NDU_CURRENT_PATHS),
            "copied fixture requires twenty-six original and five sidecar preimages")
    checked_ndu_preimages({name: current[name] for name in NDU_CURRENT_PATHS},
                         {name: old[name] for name in NDU_CURRENT_PATHS}, read)
    selected = CurrentSidecarInputs(ROOT, read)
    try:
        require({name: current[name] for name in SIDECAR_PATHS} == selected.current
                and {name: old[name] for name in SIDECAR_PATHS} == selected.previous,
                "complete sidecar fixture differs from actual current inputs")
    finally:
        selected.verify()
    return True


class CurrentSidecarReader(CurrentNduReader):
    """Preserve all twenty-six rows and append five complete sidecar rows."""

    def __init__(self, root=ROOT, read=None):
        self.sidecar_inputs = None
        super().__init__(root, read)
        self.sidecar_inputs = CurrentSidecarInputs(root, self.take, physical=self.physical)
        self.current_files.update(self.sidecar_inputs.current)
        self.previous_files.update(self.sidecar_inputs.previous)
        checked_sidecar_preimages(self.current_files, self.previous_files, self.physical.read)
        self.verify()

    def verify(self):
        super().verify()
        if self.sidecar_inputs is not None:
            self.sidecar_inputs.verify()

    def forward_graph(self, stage, raw):
        if stage != SIDECAR_STAGE:
            return super().forward_graph(stage, raw)
        return self.sidecar_inputs.graph_forward(raw)

    def sidecar_record(self):
        self.verify()
        return self.sidecar_inputs.record()


def _sidecar_namespaces():
    rows = _ndu_namespaces()
    for module in (SIDECAR, SIDECAR.admission):
        _checked_ndu_module(module, lambda name: (ROOT / name).read_bytes())
        rows.append((module, HISTORY._namespace(module)))
    return rows


def _current_sidecar_bridge_profile(old):
    _retained_depot_bridge_profile(old)
    relation = SIDECAR.checked_relations(ROOT)[SIDECAR.RECIPE]
    require(SIDECAR_STAGE not in old["graphs"],
            "sidecar selection must remain outside the original two bridge graph rows")
    selected = deepcopy(old)
    selected["schema"] = "hepta.hia.current-sidecar-bridge-selection.v1"
    selected["sidecar_graph_selection"] = {
        "stage": SIDECAR_STAGE, "path": SIDECAR.RECIPE,
        "previous": dict(relation["before"]), "current": dict(relation["after"])}
    selected["retained_sidecar_bridge_profile"] = old
    selected["sidecar_callback_profile"] = dict(SIDECAR.PROFILE_PIN)
    selected["historical_qualification_transferred"] = False
    selected["whole_cold_qualified"] = False
    selected["whole_native_delivery_qualified"] = False
    return selected


def _retained_sidecar_bridge_profile(value):
    require(type(value) is dict and "retained_sidecar_bridge_profile" in value,
            "explicit current sidecar bridge selection required")
    old = value["retained_sidecar_bridge_profile"]
    require(value == _current_sidecar_bridge_profile(old),
            "complete current sidecar bridge selection differs")
    return old


def _current_sidecar_bridge_view(base):
    def load_profile(root=ROOT, *, read=None):
        selected = CurrentSidecarReader(root, read)
        try:
            return _current_sidecar_bridge_profile(base.load_profile(root, read=read))
        finally:
            selected.verify()

    def retained_reader(read, *, profile):
        return base.retained_reader(read, profile=_retained_sidecar_bridge_profile(profile))

    def retained_graph(raw, stage, *, profile):
        return base.retained_graph(raw, stage, profile=_retained_sidecar_bridge_profile(profile))

    def bind_graph(raw, stage, *, profile):
        return base.bind_graph(raw, stage, profile=_retained_sidecar_bridge_profile(profile))

    def predecessors(read, *, profile):
        selected = CurrentSidecarReader(ROOT, read)
        try:
            return base.predecessors(read, profile=_retained_sidecar_bridge_profile(profile))
        finally:
            selected.verify()

    return SimpleNamespace(**dict(vars(base), load_profile=load_profile,
        retained_reader=retained_reader, retained_graph=retained_graph,
        bind_graph=bind_graph, predecessors=predecessors))


def _current_sidecar_factory(base):
    namespace = _ndu_namespace(base.binding_view)
    original_bridge = base.bridge_view
    namespace["bridge_view"] = lambda: _current_sidecar_bridge_view(original_bridge())
    return SimpleNamespace(**namespace)


def _sidecar_view():
    # Keep all helper functions in the same private scope. In particular, the
    # older depot bridge must use the selected current reader for overlapping
    # later source relations, while its original profile stays nested intact.
    namespace = _ndu_namespace(_depot_view)
    namespace.update(DepotReader=CurrentSidecarReader,
        CurrentSidecarReader=CurrentSidecarReader,
        DEPOT_SOURCES=SIDECAR_SOURCES, DEPOT_GRAPH_PATHS=SIDECAR_GRAPH_PATHS,
        checked_depot_preimages=checked_sidecar_preimages,
        _depot_namespaces=_sidecar_namespaces)
    base = namespace["_depot_view"]()
    # Select graph custody before adding the NDU loader closure. That closure
    # then captures the explicit sidecar bridge instead of an earlier factory.
    base = namespace["_current_sidecar_factory"](base)
    return namespace["_current_ndu_factory"](base)


from tools import hia_current_prepare_compiler_binding as PREPARE_COMPILER
from tools import hia_current_prepare_product_binding as PREPARE_PRODUCTS

COMPILER_ADMISSION_CURRENT_PATHS = tuple(sorted(set(SIDECAR_CURRENT_PATHS) | set(PREPARE_COMPILER.NATIVE_PATHS)))
COMPILER_ADMISSION_SOURCES = tuple(dict.fromkeys((*SIDECAR_SOURCES, *PREPARE_COMPILER.SOURCES)))
COMPONENT_CURRENT_PATHS = tuple(sorted(set(SIDECAR_CURRENT_PATHS) | set(PREPARE_PRODUCTS.NATIVE_PATHS)))
COMPONENT_SOURCES = tuple(dict.fromkeys((*SIDECAR_SOURCES, *PREPARE_PRODUCTS.SOURCES)))
PROOF_SOURCES = COMPONENT_SOURCES


def compiler_admission_reader(root=ROOT, read=None):
    """Explicit earlier 35-relation domain; its original guards stay strict."""
    reader = PREPARE_COMPILER.make_reader(sys.modules[__name__], base=CurrentSidecarReader)
    return reader(root, read)


def checked_compiler_admission_preimages(current, old, read=None):
    require(len(COMPILER_ADMISSION_CURRENT_PATHS) == 33 and len(SIDECAR_CURRENT_PATHS) == 31,
            "complete earlier compiler-admission component path union differs")
    return PREPARE_COMPILER.checked_preimages(current, old, read,
        base_paths=SIDECAR_CURRENT_PATHS, base_check=checked_sidecar_preimages)


def _compiler_admission_namespaces():
    rows = _sidecar_namespaces()
    _checked_ndu_module(PREPARE_COMPILER, lambda name: (ROOT / name).read_bytes())
    rows.append((PREPARE_COMPILER, HISTORY._namespace(PREPARE_COMPILER)))
    return rows


def compiler_admission_view():
    """Retain the earlier complete selection as an explicit physical scope."""
    reader = PREPARE_COMPILER.make_reader(sys.modules[__name__], base=CurrentSidecarReader)
    namespace = _ndu_namespace(_sidecar_view)
    namespace.update(CurrentSidecarReader=reader, SIDECAR_SOURCES=COMPILER_ADMISSION_SOURCES,
                     checked_sidecar_preimages=checked_compiler_admission_preimages,
                     _sidecar_namespaces=_compiler_admission_namespaces)
    return namespace["_sidecar_view"]()


def component_reader(root=ROOT, read=None):
    """Select all 37 current relations, including actual native product custody."""
    reader = PREPARE_PRODUCTS.make_reader(sys.modules[__name__], base=CurrentSidecarReader)
    return reader(root, read)


def checked_component_preimages(current, old, read=None):
    require(len(COMPONENT_CURRENT_PATHS) == 33 and len(SIDECAR_CURRENT_PATHS) == 31
            and len(PREPARE_PRODUCTS.NATIVE_PATHS) == 6,
            "complete current production component path union differs")
    return PREPARE_PRODUCTS.checked_preimages(current, old, read,
        base_paths=SIDECAR_CURRENT_PATHS, base_check=checked_sidecar_preimages)


def _component_namespaces():
    rows = _compiler_admission_namespaces()
    for module in (PREPARE_PRODUCTS, PREPARE_PRODUCTS.products, PREPARE_PRODUCTS.physical_evidence):
        _checked_ndu_module(module, lambda name: (ROOT / name).read_bytes())
        rows.append((module, HISTORY._namespace(module)))
    return rows


def _component_view():
    reader = PREPARE_PRODUCTS.make_reader(sys.modules[__name__], base=CurrentSidecarReader)
    namespace = _ndu_namespace(_sidecar_view)
    namespace.update(CurrentSidecarReader=reader, SIDECAR_SOURCES=COMPONENT_SOURCES,
                     checked_sidecar_preimages=checked_component_preimages,
                     _sidecar_namespaces=_component_namespaces)
    return namespace["_sidecar_view"]()



from tools import hia_current_publication_root_binding as PUBLICATION_ROOT
from tools import hia_current_prepare_source_generation_binding as PREPARE_GENERATION
from tools import hia_current_publication_policy_binding as PUBLICATION_POLICY

PUBLICATION_ROOT_CURRENT_PATHS = tuple(sorted(set(COMPONENT_CURRENT_PATHS) | set(PUBLICATION_ROOT.NATIVE_PATHS)))
PUBLICATION_ROOT_SOURCES = tuple(dict.fromkeys((*SIDECAR_SOURCES, *PREPARE_GENERATION.SOURCES,
                                               *PUBLICATION_ROOT.SOURCES)))
PUBLICATION_POLICY_CURRENT_PATHS = tuple(sorted(set(PUBLICATION_ROOT_CURRENT_PATHS)
                                                 | set(PUBLICATION_POLICY.NATIVE_PATHS)))
PUBLICATION_POLICY_SOURCES = tuple(dict.fromkeys((*PUBLICATION_ROOT_SOURCES,
                                                 *PUBLICATION_POLICY.SOURCES)))
PROOF_SOURCES = PUBLICATION_POLICY_SOURCES


def publication_root_reader(root=ROOT, read=None):
    """Select the complete current 34-path, 41-relation publication scope."""
    return PUBLICATION_ROOT.make_reader(sys.modules[__name__])(root, read)


def checked_publication_root_preimages(current, old, read=None):
    return PUBLICATION_ROOT.checked_preimages(current, old, read)


def _publication_root_view():
    return PUBLICATION_ROOT.view(sys.modules[__name__])


def publication_policy_reader(root=ROOT, read=None):
    """Select all 37 physical paths and 50 complete source relations."""
    from tools import hia_current_constructor_release_binding as constructors
    return constructors.make_reader(sys.modules[__name__])(root, read)


def checked_publication_policy_preimages(current, old, read=None):
    return PUBLICATION_POLICY.checked_preimages(current, old, read)


def _publication_policy_view():
    from tools import hia_current_constructor_release_binding as constructors
    return constructors.view(sys.modules[__name__])


def bridge_view():
    return _publication_policy_view().bridge_view()


def binding_view(selected_bridge=None):
    return _publication_policy_view().binding_view(selected_bridge)


def native_bridge_view():
    return _publication_policy_view().native_bridge_view()


def common_native_view():
    return _publication_policy_view().common_native_view()


def bridge_derivation_view():
    return _publication_policy_view().bridge_derivation_view()


def prepare(root=ROOT, *, write=False):
    selected = publication_policy_reader(root)
    try:
        result = _publication_policy_view().prepare(root, write=write)
        return dict(result, native_final_policy_selection=selected.record(),
                    native_final_proof_consumer_selection=selected.consumer_record(),
                    native_final_generation_depot_selection=selected.depot_record(),
                    native_final_ndu_source_selection=selected.ndu_record(),
                    native_final_sidecar_source_selection=selected.sidecar_record(),
                    native_final_prepare_compiler_selection=selected.prepare_compiler_record(),
                    native_final_publication_root_selection=selected.publication_root_record(),
                    native_final_publication_policy_selection=selected.publication_policy_record())
    finally:
        selected.verify()


def prepare_current_composition(root=ROOT, *, write=False):
    """Explicit registered current1913 entry; absent complete bindings refuse."""
    from tools import hia_current_composition_ordinary_profile as composition
    return composition.prepare(root, write=write)


def run_borrowed(root=ROOT, *, suite="borrowed"):
    selected = publication_policy_reader(root)
    try:
        result = _publication_policy_view().run_borrowed(root, suite=suite)
        require(result["copied_fixture_custody"]["changed_paths"] == list(PUBLICATION_POLICY_CURRENT_PATHS),
                "complete borrowed fixture differs from the current thirty-seven-path union")
        return dict(result, native_final_policy_selection=selected.record(),
                    native_final_proof_consumer_selection=selected.consumer_record(),
                    native_final_generation_depot_selection=selected.depot_record(),
                    native_final_ndu_source_selection=selected.ndu_record(),
                    native_final_sidecar_source_selection=selected.sidecar_record(),
                    native_final_prepare_compiler_selection=selected.prepare_compiler_record(),
                    native_final_publication_root_selection=selected.publication_root_record(),
                    native_final_publication_policy_selection=selected.publication_policy_record())
    finally:
        selected.verify()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--suite", choices=("borrowed",))
    parser.add_argument("--native-source-profile",
                        choices=("native-current-composition-1913-v1",))
    args = parser.parse_args()
    require(not (args.write and args.suite), "historical controls never write current sources")
    require(not (args.native_source_profile and args.suite),
            "current composition selection cannot run a historical suite")
    if args.native_source_profile:
        result = prepare_current_composition(args.root, write=args.write)
    else:
        result = run_borrowed(args.root, suite=args.suite) if args.suite else prepare(args.root, write=args.write)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    # Root4 accepts the real canonical module, not a second __main__ instance.
    from tools import hia_native_final_proof_consumer_prepare as _canonical
    _canonical.main()
