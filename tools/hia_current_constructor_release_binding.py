"""Compose the current constructor generation with ordinary release preparation.

Physical captures always retain current checkout bytes. The complete v99
inverse, its original 943-node predecessor, and the original 935-node inverse
are distinct buffers. Retained modules and their source pins stay unchanged.
This source relation does not transfer earlier execution qualifications.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import importlib
from pathlib import Path
import sys
from types import CodeType, FunctionType, SimpleNamespace

from tools import hia_current_constructor_consumers as constructors
from tools import hia_scalar_workspace_native_prepare as workspace
from tools import hia_native_encoder_profile as encoders
from tools import hia_current_prepare_compiler_binding as compiler
from tools import hia_current_publication_root_binding as root_binding
from tools import hia_current_publication_policy_binding as policy_binding

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_constructor_release_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-constructor-ordinary-release-v1"
require = constructors.require
pin = constructors.pin


def _outer():
    return importlib.import_module("tools.hia_native_final_proof_consumer_prepare")


def _function(function, namespace):
    selected = FunctionType(function.__code__, namespace, function.__name__,
                            function.__defaults__, function.__closure__)
    selected.__kwdefaults__ = function.__kwdefaults__
    return selected


def _namespace(module, **overrides):
    namespace = dict(vars(module), **overrides)
    for name, value in vars(module).items():
        if type(value) is FunctionType and value.__globals__ is vars(module) and name not in overrides:
            namespace[name] = _function(value, namespace)
    return namespace


def _selected(raw, edits):
    """Retain an exact complete source inverse for every declared selection."""
    require(type(raw) is bytes, "complete retained source bytes required")
    original = raw.decode("utf-8")
    selected = original
    for before, after in edits:
        require(selected.count(before) == 1 and after not in selected,
                "one exact current-constructor selection preimage required")
        selected = selected.replace(before, after, 1)
    restored = selected
    for before, after in reversed(edits):
        require(restored.count(after) == 1, "one complete selection inverse required")
        restored = restored.replace(after, before, 1)
    require(restored.encode("utf-8") == raw
            and ast.dump(ast.parse(restored), include_attributes=False)
                == ast.dump(ast.parse(original), include_attributes=False),
            "complete current-constructor source/AST inverse differs")
    return selected.encode("utf-8")


def _checked_module(module, read):
    """Reuse the complete current encoder loader, including its decorators."""
    outer = _outer()
    if module not in (workspace.catalogs, encoders.source):
        return outer._checked_ndu_module(module, read)
    path = Path(module.__file__).resolve(strict=True)
    require(sys.modules.get(module.__name__) is module and path.is_relative_to(ROOT),
            "complete retained catalog module identity differs")
    raw = read(path.relative_to(ROOT).as_posix())
    expected = ({"bytes": 33039,
        "sha256": "a4c52737f222413335c44472f0f1b7ec8b0bf87cb9fff18fe83b223a5d02b974"}
        if module is workspace.catalogs else {"bytes": 19951, "sha256": "d60e58a9cc5ee67a142de9a15efce629dc5b196e0011efe3ccd8888c63a6d514"})
    require(pin(raw) == expected, "complete retained decorated source differs")
    checker_raw = read(encoders.source.SELF)
    compiled = compile(checker_raw, encoders.source.__file__, "exec",
                       dont_inherit=True, optimize=sys.flags.optimize)
    codes = [value for value in compiled.co_consts
             if type(value) is CodeType and value.co_name == "loaded_functions"]
    checker = encoders.source.loaded_functions
    require(len(codes) == 1 and type(checker) is FunctionType
            and checker.__globals__ is vars(encoders.source)
            and outer.LOADED._code_shape(checker.__code__) == outer.LOADED._code_shape(codes[0]),
            "complete current encoder source loader differs")
    checker(module, raw)
    return raw



# Only these three development registrations changed from the complete cfa0
# encoder epoch. They are named comparison buffers, never physical inputs.
REGISTRATION_BASE = "cfa0afb0dea802671abaed5d10fb637b398dffae"
REGISTRATION_NAMES = [
    "tools/hia_current_constructor_release_binding.py",
    "tools/hia_current_prepare_c6_source_generation.py",
    "tools/generate_hia_current_prepare_c6_source_history.py",
    "tools/hia_current_prepare_c6_source_generation_binding.py",
    "tools/hia_current_constructor_component_replay.py",
    "tools/hia_current_constructor_physical_evidence.py",
    "tools/verify_hia_current_constructor_components.py",
    "tests/test_hia_current_constructor_preparation.py",
    "docs/hia_current_constructor_prepare_evidence/source-history.json.gz",
    "docs/hia_current_constructor_prepare_evidence/physical-manifest.json",
    "docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz",
    "docs/HIA_CURRENT_CONSTRUCTOR_ORDINARY_PREPARATION.md"
]
REGISTRATION_RELATIONS = {
    "MANIFEST.in": {
        "before": {
            "bytes": 239506,
            "sha256": "5bc464d88d202e9431fcb3d274ecfdf2bdeb528723b248ad76d4807c07022458"
        },
        "after": {
            "bytes": 240370,
            "sha256": "f0154b72fcac204eb4582c1006a2eb8bf8fffa09f81e5f35dbcb4b02114627ed"
        },
        "anchor": "include tools/hia_native_final_proof_consumer_prepare.py\n",
        "additions": "# Complete current constructor source relations and bounded component evidence.\ninclude tools/hia_current_constructor_release_binding.py\ninclude tools/hia_current_prepare_c6_source_generation.py\ninclude tools/generate_hia_current_prepare_c6_source_history.py\ninclude tools/hia_current_prepare_c6_source_generation_binding.py\ninclude tools/hia_current_constructor_component_replay.py\ninclude tools/hia_current_constructor_physical_evidence.py\ninclude tools/verify_hia_current_constructor_components.py\ninclude tests/test_hia_current_constructor_preparation.py\ninclude docs/hia_current_constructor_prepare_evidence/source-history.json.gz\ninclude docs/hia_current_constructor_prepare_evidence/physical-manifest.json\ninclude docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz\ninclude docs/HIA_CURRENT_CONSTRUCTOR_ORDINARY_PREPARATION.md\n"
    },
    "tools/hia_selfhost_contract.py": {
        "before": {
            "bytes": 403113,
            "sha256": "80e23290a740e69a96438eac3dd09fda2c541c561651f3faa588e9aa411ec97f"
        },
        "after": {
            "bytes": 403969,
            "sha256": "e22b56abde0a41d888cc360c9235e41c107aa0a39125f7ab70f1208af0e9ad21"
        },
        "anchor": "    'tools/hia_native_final_proof_consumer_prepare.py',\n",
        "additions": "    # Complete current constructor source relations and bounded component evidence.\n    'tools/hia_current_constructor_release_binding.py',\n    'tools/hia_current_prepare_c6_source_generation.py',\n    'tools/generate_hia_current_prepare_c6_source_history.py',\n    'tools/hia_current_prepare_c6_source_generation_binding.py',\n    'tools/hia_current_constructor_component_replay.py',\n    'tools/hia_current_constructor_physical_evidence.py',\n    'tools/verify_hia_current_constructor_components.py',\n    'tests/test_hia_current_constructor_preparation.py',\n    'docs/hia_current_constructor_prepare_evidence/source-history.json.gz',\n    'docs/hia_current_constructor_prepare_evidence/physical-manifest.json',\n    'docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz',\n    'docs/HIA_CURRENT_CONSTRUCTOR_ORDINARY_PREPARATION.md',\n"
    },
    ".github/workflows/hia-core.yml": {
        "before": {
            "bytes": 271250,
            "sha256": "6ca93ff7630263810f00628621423aafd8459160418710216522d42cc81cbad0"
        },
        "after": {
            "bytes": 271307,
            "sha256": "c3cf6e0b44a73e571b9db605a4f2110abc676a548d6b3ce4b8d5d72d67cc320f"
        },
        "anchor": "          tests.test_hia_current_publication_root_ordinary\n",
        "additions": "          tests.test_hia_current_constructor_preparation\n"
    }
}


def registration_project(name, raw, *, inverse):
    require(name in REGISTRATION_RELATIONS and type(raw) is bytes and type(inverse) is bool,
            "one closed complete development registration relation required")
    row = REGISTRATION_RELATIONS[name]
    source, target = ("after", "before") if inverse else ("before", "after")
    anchor, added = row["anchor"].encode(), row["additions"].encode()
    require(pin(raw) == row[source] and raw.count(anchor) == 1,
            "complete development registration preimage differs: " + name)
    if inverse:
        require(raw.count(anchor + added) == 1 and raw.count(added) == 1,
                "complete unique added registration block differs")
        result = raw.replace(anchor + added, anchor, 1)
    else:
        require(added not in raw, "development registration is already present")
        result = raw.replace(anchor, anchor + added, 1)
    require(pin(result) == row[target],
            "complete development registration endpoint differs: " + name)
    if name == "tools/hia_selfhost_contract.py":
        old, current = (result, raw) if inverse else (raw, result)
        tree, before = ast.parse(current), ast.parse(old)
        declarations = [node.value for node in tree.body if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "SOURCE_FILES"
                    for target in node.targets)]
        require(len(declarations) == 1 and isinstance(declarations[0], ast.Tuple),
                "one complete source registration tuple required")
        node = declarations[0]
        selected = [value.value for value in node.elts if isinstance(value, ast.Constant)]
        require(all(selected.count(path) == 1 for path in REGISTRATION_NAMES),
                "complete new source registration inventory differs")
        node.elts = [value for value in node.elts
                     if not (isinstance(value, ast.Constant) and value.value in REGISTRATION_NAMES)]
        require(ast.dump(tree, include_attributes=False) == ast.dump(before, include_attributes=False),
                "whole development registration AST inverse differs")
    return result


class DevelopmentRegistration:
    """Actual captures and an explicit complete cfa0 comparison view."""
    def __init__(self, owner):
        self.owner = owner
        self.current = {name: owner.read(name) for name in REGISTRATION_RELATIONS}
        self.previous = {name: registration_project(name, raw, inverse=True)
                         for name, raw in self.current.items()}
        require(all(registration_project(name, raw, inverse=False) == self.current[name]
                    for name, raw in self.previous.items()),
                "complete development registration forward replay differs")
        self._current, self._previous = dict(self.current), dict(self.previous)
        self.verify()

    def comparison_read(self, name):
        actual = self.owner.read(name)
        if name in self.current:
            require(actual == self.current[name], "current registration changed during comparison")
            return self.previous[name]
        return actual

    def verify(self):
        require(self.current == self._current and self.previous == self._previous
                and all(self.owner.read(name) == raw for name, raw in self.current.items()),
                "actual development registration capture or relation changed")
        self.owner.physical.verify()

    def record(self):
        self.verify()
        return {"schema": "hepta.hia.current-constructor-development-registration.v1",
            "retained_source_commit": REGISTRATION_BASE,
            "actual_current": {name: pin(raw) for name, raw in self.current.items()},
            "explicit_cfa_comparison": {name: pin(raw) for name, raw in self.previous.items()},
            "complete_inverse_and_forward_replay": True,
            "source_registration_additions": list(REGISTRATION_NAMES),
            "physical_capture_rewritten": False,
            "comparison_is_current_physical_source": False,
            "historical_qualification_transferred": False}


class ConstructorInputs:
    """One actual capture and eleven separately named complete predecessors."""

    def __init__(self, root=ROOT, read=None, *, physical=None):
        outer = _outer()
        self.root = Path(root).resolve(strict=True)
        require(self.root == ROOT, "constructor selection belongs to another executing checkout")
        self.physical = outer.Capture(self.root) if physical is None else physical
        require(type(self.physical) is outer.Capture and self.physical.root == self.root,
                "constructor physical capture owner differs")
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        self.captures = {}
        self.modules = (sys.modules[__name__], constructors, workspace,
                        workspace.catalog, workspace.catalogs, encoders, encoders.source)
        for module in self.modules:
            _checked_module(module, self.read)
        require(self.read(SELF) == EXECUTED_SOURCE, "executing constructor selection differs")
        self.namespaces = [(module, outer.HISTORY._namespace(module)) for module in self.modules]
        self.profile = constructors.source_profile(self.read)
        # The normal complete catalog author verifies all 37 stages, 153
        # publications, source membership and the exact 36-stage predecessor.
        self.registration = DevelopmentRegistration(self)
        self.catalog = encoders._catalogs(SimpleNamespace(
            take=self.registration.comparison_read, verify=self.registration.verify))
        table = self.read(constructors.TABLE)
        rows = table.splitlines(keepends=True)
        require(rows[0] == b"stage\t37\t153\n", "complete current catalog header differs")
        self.constructor_table = b"stage\t36\t152\n" + b"".join(
            row for row in rows[1:] if row.split(b"\t")[1] != b"37")
        require(pin(self.constructor_table) == self.catalog["retained_constructor_table"]
                == self.profile["relations"][constructors.TABLE]["after"],
                "normal 37-to-36 catalog relation differs")
        self.previous, selected = constructors.predecessors(self.constructor_read)
        require(selected == self.profile and set(self.previous) == set(constructors.PATHS),
                "complete eleven-source constructor domain differs")
        self.current = {name: self.read(name) for name in (*constructors.PATHS, constructors.METADATA)}
        self._current, self._previous = dict(self.current), dict(self.previous)
        self._profile = constructors.canonical(self.profile)
        self._catalog = constructors.canonical(self.catalog)
        self.verify()

    def read(self, name):
        raw = self.physical.read(name)
        require(self.take(name) == raw, "constructor callback differs from physical bytes: " + name)
        require(self.captures.setdefault(name, raw) == raw,
                "constructor physical input changed: " + name)
        return raw

    def constructor_read(self, name):
        actual = self.read(name)
        # This explicitly named old catalog is never stored in the physical
        # capture and is never described as the current file.
        return self.constructor_table if name == constructors.TABLE else actual

    def historical_read(self, name):
        actual = self.read(name)
        return self.previous.get(name, actual)

    def verify(self):
        require(self.current == self._current and self.previous == self._previous
                and constructors.canonical(self.profile) == self._profile
                and constructors.canonical(self.catalog) == self._catalog,
                "complete constructor maps or source relations changed")
        self.registration.verify()
        outer = _outer()
        for module, namespace in self.namespaces:
            require(sys.modules.get(module.__name__) is module, "constructor relation module changed")
            outer.HISTORY._verify_namespace(module, namespace)
        for name, raw in tuple(self.captures.items()):
            require(self.take(name) == raw, "terminal constructor callback changed: " + name)
        self.physical.verify()

    def forward(self, name, earlier):
        require(name in self.previous and earlier == self.previous[name],
                "complete constructor forward preimage differs: " + name)
        generated = constructors.generate(self.previous, self.constructor_read)
        require(set(generated) == {*constructors.PATHS, constructors.METADATA}
                and all(raw == (self.constructor_table if path == constructors.TABLE else self.current[path])
                        for path, raw in generated.items()),
                "complete current constructor author replay differs")
        require(name != constructors.TABLE, "the catalog has its separate normal author relation")
        self.verify()
        return generated[name]

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-constructor-ordinary-selection.v1",
            "profile": PROFILE,
            "physical_current": {name: pin(raw) for name, raw in self.current.items()},
            "constructor_predecessors": {name: pin(raw) for name, raw in self.previous.items()},
            "development_registration": self.registration.record(),
            "normal_catalog_relation": {
                "actual_current": pin(self.current[constructors.TABLE]),
                "constructor_stage36": pin(self.constructor_table),
                "stages": 37, "publications": 153,
                "normal_complete_author_replayed": True},
            "physical_inputs": {
                name: dict(pin(raw), identity=list(self.physical.rows[name][1]))
                for name, raw in sorted(self.captures.items())},
            "complete_eleven_source_inverse_and_author_replay": True,
            "physical_capture_rewritten": False,
            "historical_buffers_written_to_current_source": False,
            "historical_qualification_transferred": False,
            "native_execution_claimed": False,
            "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False,
        }


def _inputs(owner):
    selected = getattr(owner, "constructor_inputs", None)
    if selected is None:
        selected = ConstructorInputs(owner.root, owner.take, physical=owner.physical)
        owner.constructor_inputs = selected
    require(type(selected) is ConstructorInputs and selected.physical is owner.physical,
            "constructor relation uses another physical owner")
    return selected


def _select_proof(owner):
    proof = _outer().PROOF
    selected = _inputs(owner)
    earlier = selected.previous[proof.RECIPE]
    require(proof.pin(earlier) == proof.CONSTANTS["graph_after"],
            "complete original 943-node graph differs")
    owner.previous = proof.predecessor(earlier, owner.physical.read)
    require(proof.pin(owner.previous) == proof.CONSTANTS["graph_before"]
            and proof.forward(owner.previous, owner.physical.read) == earlier
            and selected.forward(proof.RECIPE, earlier) == owner.current,
            "complete current-to-943-to-935 inverse and forward replay differ")


def _proof_class(original):
    outer = _outer()
    module = outer.previous.previous
    require(original is module.ProofReader, "complete original proof reader class differs")
    raw = Path(module.__file__).read_bytes()
    require(list(module.pin(raw)) == outer.previous.PREVIOUS_PIN
            and raw == module.EXECUTED_SOURCE,
            "complete original proof reader source differs")
    old = """        require(PROOF.pin(self.current) == PROOF.CONSTANTS['graph_after'],
                'current physical proof graph is not the explicit 943-node successor')
        self.previous = PROOF.predecessor(self.current, self.physical.read)
        require(PROOF.pin(self.previous) == PROOF.CONSTANTS['graph_before']
                and PROOF.forward(self.previous, self.physical.read) == self.current,
                'complete proof predecessor and forward replay differ')"""
    chosen = _selected(raw, ((old, "        _constructor_select_proof(self)"),))
    namespace = dict(vars(module), _constructor_select_proof=_select_proof)
    selected = __build_class__(FunctionType(compiler._class_code(chosen, module.__file__, "ProofReader"),
                                            namespace), "ProofReader")
    class CurrentProofReader(selected):
        def verify(self):
            super().verify()
            if getattr(self, "constructor_inputs", None) is not None:
                _inputs(self).verify()
    return CurrentProofReader


def _policy_forward(original):
    class CurrentPolicyReader(original):
        def forward_graph(self, stage, raw):
            if stage != "proof":
                return super().forward_graph(stage, raw)
            proof = _outer().PROOF
            require(raw == self.previous_files[proof.RECIPE],
                    "retained proof author did not reproduce the full 935-node graph")
            earlier = proof.forward(raw, self.physical.read)
            result = _inputs(self).forward(proof.RECIPE, earlier)
            require(result == self.current_files[proof.RECIPE],
                    "current proof graph differs from its actual complete capture")
            self.verify()
            return result
    return CurrentPolicyReader


def _consumer_predecessor(owner, current):
    selected = _inputs(owner)
    consumer = _outer().consumer
    require(current == selected.current[consumer.GRAPH] == owner.physical.read(consumer.GRAPH),
            "consumer inverse did not receive the actual complete graph")
    return consumer.predecessor(selected.previous[consumer.GRAPH], selected.historical_read)


def _consumer_forward(owner, previous):
    selected = _inputs(owner)
    consumer = _outer().consumer
    earlier = consumer.forward(previous, selected.historical_read)
    return selected.forward(consumer.GRAPH, earlier)


def _consumer_record(owner):
    selected = _inputs(owner)
    consumer = _outer().consumer
    retained = consumer.observation(selected.previous[consumer.GRAPH], selected.historical_read)
    return {"schema": "hepta.hia.current-constructor-proof-consumer-selection.v1",
            "retained_consumer_observation": retained,
            "current_constructor_selection": selected.record(),
            "actual_current": pin(owner.current_files[consumer.GRAPH]),
            "historical_predecessor": pin(owner.previous_files[consumer.GRAPH]),
            "historical_qualification_transferred": False,
            "physical_capture_rewritten": False,
            "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False}


def _ndu_predecessors(owner):
    selected = _inputs(owner)
    return _outer().NDU_CONSTRUCTOR.predecessors(selected.historical_read)


class ConstructorRebase(root_binding.RootRebase):
    """Retain original reader methods except named full-source selections."""

    def __init__(self, outer):
        super().__init__(outer)
        rooted = _root_input_namespace()
        self.namespace.update({name: rooted[name] for name in (
            "_root4_depot_inputs", "_root4_depot_preimages", "_root4_verify",
            "_root4_forward_graph", "_root4_depot_record", "_root4_stage24_comparison")})
        raw = (ROOT / outer.SELF).read_bytes()
        edits = (
            ("self.previous_files[consumer.GRAPH] = consumer.predecessor(raw, self.physical.read)",
             "self.previous_files[consumer.GRAPH] = _constructor_consumer_predecessor(self, raw)"),
            ("result = consumer.forward(raw, self.physical.read)",
             "result = _constructor_consumer_forward(self, raw)"),
            ("record = consumer.observation(self.current_files[consumer.GRAPH], self.physical.read)",
             "record = _constructor_consumer_record(self)"),
            ("self.previous, self.constructor_profile = NDU_CONSTRUCTOR.predecessors(self.read)",
             "self.previous, self.constructor_profile = _constructor_ndu_predecessors(self)"),
        )
        # Apply the new selections to the full actual outer source, while the
        # existing Root4 selections independently keep their complete inverse.
        self.constructor_program = _selected(raw, edits)
        additions = dict(_constructor_consumer_predecessor=_consumer_predecessor,
                         _constructor_consumer_forward=_consumer_forward,
                         _constructor_consumer_record=_consumer_record,
                         _constructor_ndu_predecessors=_ndu_predecessors)
        self.namespace.update(additions)
        code = compiler._class_code(self.constructor_program, outer.__file__, "CurrentNduInputs")
        selected = __build_class__(FunctionType(code, self.namespace), "CurrentNduInputs")
        class CurrentNduInputs(selected):
            def verify(self):
                super().verify()
                if getattr(self, "constructor_inputs", None) is not None:
                    _inputs(self).verify()

            def record(self):
                result = super().record()
                result["current_constructor_selection"] = _inputs(self).record()
                return result
        self.namespace["CurrentNduInputs"] = CurrentNduInputs

    def __call__(self, original, base, namespace, outer):
        selected = dict(namespace)
        for name in compiler.CHECKERS:
            if name in selected:
                selected[name] = self._checker(selected[name])
        selected.update({name: value for name, value in self.namespace.items()
                         if name.startswith("_constructor_") or name == "CurrentNduInputs"})
        if original is outer.ConsumerReader:
            code = compiler._class_code(self.constructor_program, outer.__file__, "ConsumerReader")
            return __build_class__(FunctionType(code, selected), "ConsumerReader", base)
        return super().__call__(original, base, selected, outer)


def _prepare_reader(preparation, outer, *, base, rebase_class):
    # Keep the existing source-generation and product-forward factories. Only
    # the selected compiler factory gets an explicit earlier proof class and
    # current graph comparisons. No retained module global is mutated.
    def selection_namespace():
        selected = preparation._selection_namespace(rebase_class=rebase_class)
        original_inputs = selected["CurrentPrepareInputs"]
        class CurrentConstructorComparisons(original_inputs):
            def comparison_current(self, current):
                result = super().comparison_current(current)
                inputs = _inputs(self)
                for name in (_outer().PROOF.RECIPE, _outer().consumer.GRAPH):
                    if name in result:
                        require(current[name] == inputs.current[name],
                                "constructor comparison lost actual complete graph: " + name)
                        result[name] = inputs.previous[name]
                inputs.verify()
                return result
        selected["CurrentPrepareInputs"] = CurrentConstructorComparisons
        raw = Path(compiler.__file__).read_bytes()
        chosen = _selected(raw, (
            ('"PolicyReader", policy.previous.ProofReader)',
             '"PolicyReader", _constructor_proof_class(policy.previous.ProofReader))'),
            ('    ancestors = list(base.__mro__)',
             '    retained = _constructor_policy_forward(retained)\n    ancestors = list(base.__mro__)'),
        ))
        selected.update(_constructor_proof_class=_proof_class,
                        _constructor_policy_forward=_policy_forward)
        code = compile(chosen, compiler.__file__, "exec", dont_inherit=True,
                       optimize=sys.flags.optimize)
        functions = [value for value in code.co_consts
                     if type(value) is CodeType and value.co_name == "make_reader"]
        require(len(functions) == 1, "complete compiler reader factory differs")
        function = FunctionType(functions[0], selected, "make_reader", (None,))
        function.__kwdefaults__ = {"base": None}
        selected["make_reader"] = function
        return selected
    namespace = preparation._retained_namespace()
    namespace["_selection_namespace"] = selection_namespace
    return namespace["make_reader"](outer, base=base)


def _root_namespace():
    original = _root_input_namespace()
    namespace = dict(original, RootRebase=ConstructorRebase)
    for name, value in original.items():
        if type(value) is FunctionType and value.__globals__ is original:
            namespace[name] = _function(value, namespace)
    raw = Path(root_binding.__file__).read_bytes()
    before = """    selected = _prepare(preparation).make_reader(outer, base=base or outer.CurrentSidecarReader,
                                                rebase_class=rebase_class)"""
    after = """    selected = _constructor_prepare_reader(_prepare(preparation), outer,
        base=base or outer.CurrentSidecarReader, rebase_class=rebase_class)"""
    chosen = _selected(raw, ((before, after),))
    code = compile(chosen, root_binding.__file__, "exec", dont_inherit=True,
                   optimize=sys.flags.optimize)
    candidates = [value for value in code.co_consts
                  if type(value) is CodeType and value.co_name == "make_reader"]
    require(len(candidates) == 1, "complete Root4 reader factory differs")
    namespace["_constructor_prepare_reader"] = _prepare_reader
    function = FunctionType(candidates[0], namespace, "make_reader", (None,))
    function.__kwdefaults__ = {"base": None, "preparation": None}
    namespace["make_reader"] = function
    return namespace


def _policy_namespace():
    rooted = SimpleNamespace(**_root_namespace())
    namespace = _namespace(policy_binding, root_binding=rooted)
    raw = Path(policy_binding.__file__).read_bytes()
    require(raw == policy_binding.EXECUTED_SOURCE,
            "complete retained publication policy selector differs")
    # Classes keep their defining globals. Rebuild both complete retained
    # bodies in the same private namespace as the selected factory functions,
    # preserving the exact custody type and physical/callback identity checks.
    for name in ("CurrentPublicationPolicyInputs", "CurrentPublicationPolicyReader"):
        code = compiler._class_code(raw, policy_binding.__file__, name)
        namespace[name] = __build_class__(FunctionType(code, namespace), name)
    return namespace


def make_reader(outer=None, *, preparation=None):
    outer = _outer() if outer is None else outer
    require(outer is _outer(), "current constructor selected another ordinary outer module")
    preparation = _current_preparation(preparation)
    return _policy_namespace()["make_reader"](outer, preparation=preparation)


def view(outer=None, *, preparation=None):
    outer = _outer() if outer is None else outer
    require(outer is _outer(), "current constructor selected another ordinary outer module")
    preparation = _current_preparation(preparation)
    return _policy_namespace()["view"](outer, preparation=preparation)


class ConstructorRootRelation:
    """A complete typed source edge; this does not qualify native execution."""
    GRAPH = "examples/hia_bootstrap/release_stage_generation_root.hiastd"
    BEFORE = {"bytes": 107716,
        "sha256": "c5f20e4523dc59762f5014299ace8281fe0c6cf1ccf1c02fb892bface21f0e8a"}
    AFTER = {"bytes": 107716,
        "sha256": "5afcbcc3ebb247501cb2fd6aef14b59a96396bb6f5d1b58a96775ed7ad6ecefc"}
    CHANGED_FIELDS = frozenset((
        ("proof_catalog_source", "sha256"), ("proof_catalog_source", "bytes"),
        ("proof_catalog_flat", "sha256"),
        ("constructor_catalog_source", "sha256"), ("constructor_catalog_source", "bytes"),
        ("constructor_catalog_flat", "sha256"),
        ("global_packet", "sha256"), ("global_object", "sha256"),
        ("global_capsule_packet", "sha256"), ("global_capsule", "sha256"),
        ("background_packet", "sha256"), ("background_object", "sha256"),
        ("background_capsule_packet", "sha256"), ("background_capsule", "sha256"),
        ("root_packet", "sha256"), ("root_object", "sha256"), ("root_image", "sha256"),
    ))

    def __init__(self, inputs):
        from tools import hia_current_generation_depot_successor as depot_root
        require(type(inputs) is ConstructorInputs, "complete physical constructor inputs required")
        self.inputs = inputs
        self.release, self.depot_root = root_binding.release, depot_root
        self.modules = (self.release, self.release.previous,
                        self.release.previous.constructor, depot_root)
        outer = _outer()
        for module in self.modules:
            _checked_module(module, inputs.read)
        self.namespaces = [(module, outer.HISTORY._namespace(module)) for module in self.modules]
        generated, predecessors, recorded = self.release.generated(inputs.read)
        self.retained_current = dict(generated)
        self.current = {name: inputs.read(name) for name in self.release.NATIVE_PATHS}
        self.original_predecessors = dict(predecessors)
        self.recorded = recorded
        self._recorded = constructors.canonical(recorded)
        require(set(self.current) == set(self.retained_current)
                == set(self.original_predecessors) == set(self.release.NATIVE_PATHS)
                and len(self.current) == 4
                and all(self.current[name] == generated[name]
                        for name in self.current if name != self.GRAPH)
                and pin(generated[self.GRAPH]) == self.BEFORE
                and pin(self.current[self.GRAPH]) == self.AFTER,
                "complete retained/current root endpoints differ")
        before_publications, before = constructors.parse_graph(generated[self.GRAPH])
        after_publications, after = constructors.parse_graph(self.current[self.GRAPH])
        require(before_publications == after_publications == 1
                and len(before) == len(after) == 1867
                and sum(row[0] == 8 for row in before) == 578
                and constructors.encode_graph(before_publications, before) == generated[self.GRAPH]
                and constructors.encode_graph(after_publications, after) == self.current[self.GRAPH],
                "complete canonical root graph domain differs")
        before_bindings, after_bindings = depot_root._bindings(before), depot_root._bindings(after)
        require(before_bindings == after_bindings,
                "typed root identity users or operand topology changed")
        bindings = {row["node"]: row for row in before_bindings.values()}
        self.edits = []
        for index, (old, new) in enumerate(zip(before, after, strict=True)):
            require(old[:3] == new[:3], "root operation, handle or operands changed")
            if old[3] == new[3]:
                continue
            require(index in bindings, "root changed an unregistered complete identity")
            row = bindings[index]
            require((row["role"], row["field"]) in self.CHANGED_FIELDS
                    and old[0] == new[0] == 12 and old[2] == new[2] == ()
                    and len(old[3]) == len(new[3]) == (32 if row["field"] == "sha256" else 8),
                    "root changed a nonidentity payload")
            self.edits.append(dict(row, before_hex=old[3].hex(), after_hex=new[3].hex()))
        require(len(self.edits) == 17
                and {(row["role"], row["field"]) for row in self.edits} == self.CHANGED_FIELDS,
                "complete seventeen-field root relation differs")
        for name, role in ((constructors.depots.PROOF, "proof_catalog_source"),
                           (constructors.depots.CONSTRUCTOR, "constructor_catalog_source")):
            for current, graph in ((False, before), (True, after)):
                expected = inputs.current[name] if current else inputs.previous[name]
                identity = pin(expected)
                for field in ("sha256", "bytes"):
                    row = next(row for row in before_bindings.values()
                               if row["role"] == role and row["field"] == field)
                    payload = graph[row["node"]][3]
                    want = bytes.fromhex(identity[field]) if field == "sha256" else identity[field].to_bytes(8, "little")
                    require(payload == want,
                            "complete Q2 source identity is not bound to its v99 source relation")
        self._maps = (dict(self.current), dict(self.retained_current), dict(self.original_predecessors))
        self._edits = constructors.canonical(self.edits)
        self.verify()
        require(self.forward(generated[self.GRAPH]) == self.current[self.GRAPH]
                and self.predecessor(self.current[self.GRAPH]) == generated[self.GRAPH],
                "complete current root inverse and author replay differ")

    def _transform(self, raw, *, inverse):
        expected = self.AFTER if inverse else self.BEFORE
        target = self.BEFORE if inverse else self.AFTER
        require(type(raw) is bytes and pin(raw) == expected,
                "complete root transformation endpoint differs")
        publications, nodes = constructors.parse_graph(raw)
        result = list(nodes)
        for row in self.edits:
            old = bytes.fromhex(row["after_hex" if inverse else "before_hex"])
            new = bytes.fromhex(row["before_hex" if inverse else "after_hex"])
            index = row["node"]
            require(result[index] == (12, row["handle"], (), old),
                    "complete typed root transformation preimage differs")
            result[index] = (12, row["handle"], (), new)
        value = constructors.encode_graph(publications, result)
        require(pin(value) == target, "complete root transformation result differs")
        self.verify()
        return value

    def predecessor(self, raw):
        return self._transform(raw, inverse=True)

    def forward(self, raw):
        return self._transform(raw, inverse=False)

    def verify(self):
        require((self.current, self.retained_current, self.original_predecessors) == self._maps
                and constructors.canonical(self.edits) == self._edits
                and constructors.canonical(self.recorded) == self._recorded,
                "complete root relation state changed")
        for module, namespace in self.namespaces:
            require(sys.modules.get(module.__name__) is module,
                    "complete root relation module identity changed")
            _outer().HISTORY._verify_namespace(module, namespace)
        self.inputs.verify()

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-constructor-root-source-relation.v1",
            "actual_current": {name: pin(raw) for name, raw in self.current.items()},
            "retained_four_source_current": {
                name: pin(raw) for name, raw in self.retained_current.items()},
            "original_four_source_predecessors": {
                name: pin(raw) for name, raw in self.original_predecessors.items()},
            "typed_identity_edits": deepcopy(self.edits),
            "nodes": 1867, "comparisons": 578, "publications": 1,
            "unrelated_root_sources_unchanged": True,
            "whole_forward_and_inverse_checked": True,
            "physical_capture_rewritten": False,
            "historical_component_record_is_current_execution": False,
            "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        }

def _constructor_root_generated(owner):
    """Replay both complete author relations before selecting current buffers."""
    inputs = ConstructorInputs(owner.root, owner.take, physical=owner.physical)
    selected = ConstructorRootRelation(inputs)
    owner.constructor_root = selected
    return dict(selected.current), dict(selected.original_predecessors), selected.recorded


def _build_root_input_namespace():
    """Keep every original Root4 check around one additional typed root edge."""
    raw = Path(root_binding.__file__).read_bytes()
    chosen = _selected(raw, (
        ("        generated, old, record = release.generated(self.read)",
         "        generated, old, record = _constructor_root_generated(self)"),
        ("        return self.previous.get(name, actual)",
         "        return self.previous.get(name, self.constructor_root.inputs.previous.get(name, actual))"),
        ("        graph = release.metadata_graph(intermediate[release.previous.GRAPH],\n"
         "                                       self.current[release.METADATA])",
         "        retained_current = release.metadata_graph(intermediate[release.previous.GRAPH],\n"
         "                                       self.current[release.METADATA])\n"
         "        graph = self.constructor_root.forward(retained_current)"),
        ("                and release.metadata_graph(graph, self.current[release.METADATA], inverse=True)",
         "                and release.metadata_graph(self.constructor_root.predecessor(graph),\n"
         "                                           self.current[release.METADATA], inverse=True)"),
        ("            self._read9(name, raw)\n        self.physical.verify()",
         "            self._read9(name, raw)\n        self.constructor_root.verify()\n        self.physical.verify()"),
    ))
    namespace = _namespace(root_binding, _constructor_root_generated=_constructor_root_generated)
    code = compiler._class_code(chosen, root_binding.__file__, "CurrentPublicationRootInputs")
    selected = __build_class__(FunctionType(code, namespace), "CurrentPublicationRootInputs")
    namespace["CurrentPublicationRootInputs"] = selected
    code = compiler._class_code(raw, root_binding.__file__, "CurrentPublicationRootReader")
    namespace["CurrentPublicationRootReader"] = __build_class__(
        FunctionType(code, namespace), "CurrentPublicationRootReader")
    return namespace


def _root_input_namespace():
    return _ROOT_INPUT_NAMESPACE


def _current_preparation(selected):
    current = importlib.import_module("tools.hia_current_prepare_c6_source_generation_binding")
    require(selected is None or selected is current,
            "the current constructor requires its complete c6 physical source selection")
    return current


_ROOT_INPUT_NAMESPACE = _build_root_input_namespace()
