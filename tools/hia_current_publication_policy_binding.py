"""Compose three complete publication policy generations with current Root4.

The original composite input checks receive their exact named predecessors.
Physical captures and the complete Root4 reader keep actual current bytes.
Each of the three source paths has three independently checked author edges;
none of these source relations grants native execution authority.
"""
from __future__ import annotations

import ast
import contextlib
from copy import deepcopy
from pathlib import Path
import sys
from types import CodeType, FunctionType, SimpleNamespace

from tools import hia_current_publication_root_binding as root_binding
from tools import generate_hia_publication_env_admission as admission
from tools import generate_hia_publication_loader_admission as loader
from tools import generate_hia_publication_frame_policy as frame
from tools import generate_hia_core_register_bindings as wrappers
from tools import generate_hia_relocatable_templates as templates
from hepta import hia_agent_assembly as assembly
from hepta import hia_program as program

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_publication_policy_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
NATIVE_PATHS = tuple(admission.NATIVE_PATHS)
CONTROL_PINS = {
    'hepta/hia_program.py': {'bytes': 51946, 'sha256': 'cde910805097c0d12bd198be5c69d8bbb453185b25f4f476fe063cfd94f8f096'},
    'tools/generate_hia_publication_env_admission.py': {'bytes': 18229, 'sha256': '3a031fe244cde10e0769a3f45d882204a4f9984bf5752587b54f5bdbda57e12c'},
    'tools/generate_hia_publication_loader_admission.py': {'bytes': 9457, 'sha256': 'fc0ca3117f91b3c2c683b3206a809a5aecf38260a38d1fb65df833cff4ee67c6'},
    'tools/generate_hia_publication_frame_policy.py': {'bytes': 14284, 'sha256': '6ad2d47d3ddda7521c34e31723c723db2211e0fa03b67ad163f5b24724014934'},
    'tests/fixtures/hia_publication_env_admission_predecessor.json': {'bytes': 448261, 'sha256': '95c60076b9e5ff8c138686af5c2893e49156908d92baad85010a3c1899038dbd'},
    'tests/fixtures/hia_publication_loader_admission_predecessor.json.gz': {'bytes': 82198, 'sha256': 'bc3b3c9a70713215f003dc7b22fe818310904dfbcf8f7597825d80bec0a3ca73'},
    'tests/fixtures/hia_publication_frame_policy_predecessor.json.gz': {'bytes': 83285, 'sha256': '64fea63b67ca0ca848521a06ff9a58392311b041e0b0ae27381905c0518738cb'},
}
CURRENT_PINS = {
    admission.SOURCE: {'bytes': 70608, 'sha256': 'd1eb4de3eb34d07072f4d16f466278c1598b7ff7ec6478f8795ae790794fb2e1'},
    admission.PACKER: {'bytes': 339321, 'sha256': '31b59a0b53a3ad0b17772638f7e522205c285009bc2b3c8c22dcda6bf971da38'},
    admission.ADAPTER: {'bytes': 51153, 'sha256': '94400d159050d655cad2773d561044323bbec026a793c9a423eca10f1cbb5970'},
}
MODULES = (admission, loader, frame, wrappers, templates, assembly, program)
SOURCES = tuple(dict.fromkeys((SELF, *CONTROL_PINS, *NATIVE_PATHS,
    *(Path(module.__file__).relative_to(ROOT).as_posix() for module in MODULES))))
require, pin, canonical = root_binding.require, root_binding.pin, root_binding.canonical


def _mutable_author_controls():
    # The older namespace guard retains binding identities. These explicitly
    # named dictionaries also need value snapshots to reject in-place edits.
    return repr((CONTROL_PINS, CURRENT_PINS, admission.BASE_BYTES, admission.BASE_SHA,
                 admission.MAGICS, loader.BASE, frame.BASE, frame.MAGICS))


def _checked_author_module(module, read):
    outer = root_binding._outer()
    if module is not program:
        return outer._checked_ndu_module(module, read)
    # The unchanged NDU validator handles its own plain methods. The current
    # reference verifier additionally declares a read-only property; validate
    # its actual getter and all other complete source-defined bodies here.
    name = "hepta/hia_program.py"
    raw = read(name)
    require(sys.modules.get(program.__name__) is program
            and Path(program.__file__).resolve(strict=True) == ROOT / name
            and pin(raw) == CONTROL_PINS[name],
            "complete current publication source verifier differs")
    parsed = ast.parse(raw)
    compiled = compile(raw, str(ROOT / name), "exec", dont_inherit=True, optimize=sys.flags.optimize)
    codes = {item.co_name: item for item in compiled.co_consts if type(item) is CodeType}
    def checked(function, code):
        require(type(function) is FunctionType and function.__globals__ is vars(program)
                and outer.LOADED._code_shape(function.__code__) == outer.LOADED._code_shape(code),
                "complete publication source verifier function or method differs: " + code.co_name)
    for node in parsed.body:
        if isinstance(node, ast.FunctionDef):
            actual = vars(program).get(node.name)
            if node.decorator_list:
                require(len(node.decorator_list) == 1
                        and isinstance(node.decorator_list[0], ast.Name)
                        and node.decorator_list[0].id == "contextmanager"
                        and type(actual) is FunctionType
                        and actual.__globals__ is vars(contextlib)
                        and actual.__code__.co_freevars == ("func",)
                        and len(actual.__closure__) == 1
                        and actual.__closure__[0].cell_contents is actual.__wrapped__
                        and actual.__code__ == contextlib.contextmanager(actual.__wrapped__).__code__,
                        "complete source verifier context manager wrapper differs")
                actual = actual.__wrapped__
            checked(actual, codes[node.name])
        elif isinstance(node, ast.ClassDef):
            current_class = vars(program).get(node.name)
            require(type(current_class) is type, "complete publication source verifier class differs")
            methods = {item.co_name: item for item in codes[node.name].co_consts if type(item) is CodeType}
            for method in node.body:
                if not isinstance(method, ast.FunctionDef):
                    continue
                actual = vars(current_class).get(method.name)
                if isinstance(actual, (staticmethod, classmethod)):
                    actual = actual.__func__
                elif type(actual) is property:
                    require(len(method.decorator_list) == 1
                            and isinstance(method.decorator_list[0], ast.Name)
                            and method.decorator_list[0].id == "property"
                            and actual.fset is None and actual.fdel is None,
                            "complete publication source verifier property differs")
                    actual = actual.fget
                checked(actual, methods[method.name])
    return raw


class CurrentPublicationPolicyInputs:
    """Capture current files and retain all nine complete predecessor edges."""

    def __init__(self, root=ROOT, read=None, *, custody=None):
        outer = root_binding._outer()
        self.custody = root_binding.CurrentPublicationRootInputs(root, read) \
            if custody is None else custody
        require(type(self.custody) is root_binding.CurrentPublicationRootInputs
                and self.custody.root == Path(root).absolute() == ROOT
                and (read is None or self.custody.take is read),
                "publication policy requires the same complete physical source owner")
        self.root, self.physical, self.take = self.custody.root, self.custody.physical, self.custody.take
        self.modules = (sys.modules[__name__], *MODULES)
        require(self.read(SELF) == EXECUTED_SOURCE, "executing publication policy binding differs")
        for module in self.modules:
            _checked_author_module(module, self.read)
        self.namespaces = [(module, outer.HISTORY._namespace(module)) for module in self.modules]
        self._author_controls = _mutable_author_controls()
        for name in SOURCES:
            self.read(name)
        for name, expected in CONTROL_PINS.items():
            require(pin(self.read(name)) == expected,
                    "complete publication policy author or predecessor fixture differs: " + name)
        require(tuple(loader.NATIVE_PATHS) == tuple(frame.NATIVE_PATHS) == NATIVE_PATHS
                and len(NATIVE_PATHS) == len(set(NATIVE_PATHS)) == 3,
                "all three complete publication policy source domains must agree")
        frame_old, frame_current = frame.transform(self.root)
        loader_old, loader_current = loader.transformed(self.root)
        require(frame_old == loader_current,
                "complete publication loader-to-frame source endpoints differ")
        original = {name: admission.predecessor(name, loader_old[name], self.root)
                    for name in NATIVE_PATHS}
        self.current = {name: self.read(name) for name in NATIVE_PATHS}
        require(self.current == frame_current
                and {name: pin(raw) for name, raw in self.current.items()} == CURRENT_PINS
                and all(pin(original[name]) == {'bytes': admission.BASE_BYTES[name],
                                               'sha256': admission.BASE_SHA[name]}
                        for name in NATIVE_PATHS),
                "complete actual publication endpoints or original predecessors differ")
        self.previous = original
        self.generations = (dict(original), dict(loader_old), dict(frame_old), dict(frame_current))
        require(all(set(row) == set(NATIVE_PATHS) for row in self.generations)
                and all(before[name] != after[name]
                        for before, after in zip(self.generations, self.generations[1:])
                        for name in NATIVE_PATHS),
                "nine nonempty complete publication policy source edges are required")
        self._maps = (dict(self.current), dict(self.previous))
        self._generations = tuple(dict(row) for row in self.generations)
        self._owners = (self.custody, self.root, self.physical, self.take, self.modules)
        self.verify()

    def read(self, name):
        return self.custody.read(name)

    def verify(self):
        outer = root_binding._outer()
        require((self.custody, self.root, self.physical, self.take, self.modules) == self._owners
                and (self.current, self.previous) == self._maps
                and self.generations == self._generations
                and _mutable_author_controls() == self._author_controls,
                "complete publication policy source owner or inverse chain changed")
        for module, namespace in self.namespaces:
            require(sys.modules.get(module.__name__) is module,
                    "publication policy author module was replaced")
            outer.HISTORY._verify_namespace(module, namespace)
        for name, expected in self.current.items():
            require(self.read(name) == expected,
                    "actual complete publication policy source changed: " + name)
        self.custody.verify()

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-publication-policy-source-selection.v1",
            "complete_unique_paths": 3, "complete_relation_edges": 9,
            "ordered_generations": ["publication_env_admission", "publication_loader_admission",
                                    "publication_frame_policy"],
            "relations": [
                {name: {"historical_predecessor": pin(before[name]),
                        "complete_successor": pin(after[name])} for name in NATIVE_PATHS}
                for before, after in zip(self.generations, self.generations[1:])],
            "actual_current_sources": {name: pin(raw) for name, raw in self.current.items()},
            "complete_original_predecessors": {name: pin(raw) for name, raw in self.previous.items()},
            "physical_capture_rewritten": False, "historical_source_published": False,
            "historical_qualification_transferred": False, "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
            "installed_worker_qualified": False,
        }


class CurrentPublicationPolicyReader:
    """Keep the sealed Root4 maps and add three physical policy source paths."""

    def __init__(self, base):
        self._base = base
        self.root, self.take, self.physical = base.root, base.take, base.physical
        self.policy_inputs = CurrentPublicationPolicyInputs(self.root, self.take, custody=base.root_inputs)
        require(len(base.current_files) == 34 and set(base.current_files) == set(base.previous_files)
                and set(base.current_files).isdisjoint(NATIVE_PATHS),
                "complete Root4 and publication policy path domains must be disjoint")
        self.current_files = dict(base.current_files, **self.policy_inputs.current)
        self.previous_files = dict(base.previous_files, **self.policy_inputs.previous)
        self._base_maps = (dict(base.current_files), dict(base.previous_files))
        self._maps = (dict(self.current_files), dict(self.previous_files))
        self._owners = (base, self.root, self.take, self.physical, self.policy_inputs)
        record = base.prepare_inputs.physical_report
        require(all(record["source_inputs"][name] == pin(raw)
                    for name, raw in self.policy_inputs.current.items()),
                "current publication sources lack the complete physical construction capture")
        self.verify()

    def __getattr__(self, name):
        base = vars(self).get("_base")
        if base is None:
            raise AttributeError(name)
        return getattr(base, name)

    def verify(self):
        require((self._base, self.root, self.take, self.physical, self.policy_inputs) == self._owners
                and (self._base.current_files, self._base.previous_files) == self._base_maps
                and (self.current_files, self.previous_files) == self._maps
                and set(self.current_files) == set(self.previous_files)
                    == set(self._base.current_files) | set(NATIVE_PATHS)
                and len(self.current_files) == 37,
                "complete publication policy or retained Root4 reader changed")
        self._base.verify()
        self.policy_inputs.verify()

    def read(self, name):
        if name not in NATIVE_PATHS:
            return self._base.read(name)
        require(self.policy_inputs.read(name) == self.current_files[name]
                and self.previous_files[name] == self.policy_inputs.previous[name],
                "actual publication source or its complete historical comparison changed")
        return self.previous_files[name]

    def publication_policy_record(self):
        self.verify()
        result = self.policy_inputs.record()
        result.update(retained_root_unique_paths=34, retained_root_relation_edges=41,
                      retained_root_maps_changed=False, complete_unique_paths=37,
                      complete_relation_edges=50,
                      captured_by_complete_physical_graph_construction=True,
                      current_whole_source_execution_qualified=False)
        return result


def make_reader(outer=None, *, preparation=None):
    base = root_binding.make_reader(outer, preparation=preparation)
    class CurrentReader(CurrentPublicationPolicyReader):
        def __init__(self, root=ROOT, read=None):
            super().__init__(base(root, read))
    return CurrentReader


def checked_preimages(current, old, read=None, *, preparation=None):
    outer = root_binding._outer()
    base_paths = set(root_binding._base_paths(outer)) | set(root_binding.NATIVE_PATHS)
    require(type(current) is dict and type(old) is dict
            and set(current) == set(old) == base_paths | set(NATIVE_PATHS)
            and len(current) == 37, "complete publication policy fixture domain differs")
    selected = CurrentPublicationPolicyInputs(ROOT, read)
    try:
        require(all(current[name] == selected.current[name] and old[name] == selected.previous[name]
                    for name in NATIVE_PATHS),
                "complete publication policy fixture endpoints differ")
        root_binding.checked_preimages({name: current[name] for name in base_paths},
                                       {name: old[name] for name in base_paths}, read,
                                       preparation=preparation)
        return True
    finally:
        selected.verify()


def current_bridge_profile(old, selected):
    require(type(selected) is CurrentPublicationPolicyInputs,
            "current publication bridge requires its complete physical policy selection")
    root_binding.retained_bridge_profile(old)
    value = deepcopy(old)
    value["schema"] = "hepta.hia.current-publication-policy-bridge-selection.v1"
    value["retained_publication_policy_bridge_profile"] = old
    value["publication_policy_selection"] = selected.record()
    return value


def retained_bridge_profile(value):
    require(type(value) is dict and "retained_publication_policy_bridge_profile" in value,
            "explicit current publication policy bridge selection required")
    selected = CurrentPublicationPolicyInputs(ROOT)
    try:
        old = value["retained_publication_policy_bridge_profile"]
        require(value == current_bridge_profile(old, selected),
                "complete current publication policy bridge selection differs")
        return old
    finally:
        selected.verify()


def bridge_view(base, reader):
    def original_profile(profile):
        return root_binding.retained_bridge_profile(retained_bridge_profile(profile))

    def load_profile(root=ROOT, *, read=None):
        selected = reader(root, read)
        try:
            rooted = root_binding.current_bridge_profile(base.load_profile(root, read=read),
                                                          selected.root_inputs)
            return current_bridge_profile(rooted, selected.policy_inputs)
        finally:
            selected.verify()

    def retained_reader(read, *, profile):
        return base.retained_reader(read, profile=original_profile(profile))

    def retained_graph(raw, stage, *, profile):
        return base.retained_graph(raw, stage, profile=original_profile(profile))

    def bind_graph(raw, stage, *, profile):
        return base.bind_graph(raw, stage, profile=original_profile(profile))

    def predecessors(read, *, profile):
        selected = reader(ROOT, read)
        try:
            return base.predecessors(read, profile=original_profile(profile))
        finally:
            selected.verify()

    return SimpleNamespace(**dict(vars(base), load_profile=load_profile,
        retained_reader=retained_reader, retained_graph=retained_graph,
        bind_graph=bind_graph, predecessors=predecessors))


def namespaces(outer=None, *, preparation=None):
    outer = root_binding._outer() if outer is None else outer
    rows = root_binding.namespaces(outer, preparation=preparation)
    for module in (sys.modules[__name__], *MODULES):
        _checked_author_module(module, lambda name: (ROOT / name).read_bytes())
        if not any(current is module for current, _ in rows):
            rows.append((module, outer.HISTORY._namespace(module)))
    return rows


def view(outer=None, *, preparation=None):
    """Keep the complete Root4 factory code with an explicit policy reader."""
    outer = root_binding._outer() if outer is None else outer
    namespace = dict(vars(root_binding), make_reader=make_reader,
                     checked_preimages=checked_preimages, namespaces=namespaces,
                     bridge_view=bridge_view,
                     SOURCES=tuple(dict.fromkeys((*root_binding.SOURCES, *SOURCES))))
    original = root_binding.view
    selected = FunctionType(original.__code__, namespace, original.__name__,
                            original.__defaults__, original.__closure__)
    selected.__kwdefaults__ = original.__kwdefaults__
    require(outer.LOADED._code_shape(selected.__code__) == outer.LOADED._code_shape(original.__code__),
            "complete retained Root4 factory method changed")
    return selected(outer, preparation=preparation)
