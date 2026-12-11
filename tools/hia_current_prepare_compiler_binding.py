"""Complete current prepare inputs around the retained release readers.

The four compiler-admission sources have a second, explicit historical edge.
Two edges compose with the first admission's existing historical edges. Every
physical capture and published current map continues to contain actual bytes.
Component compilation evidence does not qualify a composed prepare library.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys
from types import CodeType, FunctionType

from tools import generate_hia_prepare_compiler_admission as admission

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_compiler_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
GENERATOR = "tools/generate_hia_prepare_compiler_admission.py"
QUALIFIER = "tools/qualify_hia_prepare_compiler_admission.py"
COMPONENT = "docs/evidence/hia-prepare-compiler-admission-20261211/component-report.json"
NATIVE_PATHS = tuple(admission.NATIVE_PATHS)
OVERLAPPING_PATHS = (admission.PACKER, admission.PLUMBING)
ADDITIONAL_PATHS = (admission.ADAPTER, admission.BRIDGE)
SUPPORT_PINS = {
    GENERATOR: (16971, "48f487da7792353c3c945760800eef1089fa19976b7acd7569602149e4313df7"),
    QUALIFIER: (9759, "93e1d1de3ac7a8f69426a6a7a05a79fc000e095abee0a5ae3d6cbf6a52e4d176"),
    COMPONENT: (27819, "38d428ec2f5b1238b8991cf103006bfb118b35801f2701c7588f2a13801bc6f1"),
}
RECORDED_ROOT = "/var/tmp/hia-prepare-compiler-admission-873998/source/"
RECORDED_COMPILER = "/var/tmp/hia-prepare-compiler-admission-873998/retained-B3.image.bin"
COMPILER_PIN = {"bytes": 673413,
                "sha256": "bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0"}
IMAGE_PINS = {
    admission.ADAPTER: {"bytes": 222669,
                       "sha256": "597792e3aa3715214bbaed42ebb2be872f2d5f227151f5558e76ef25d5b11f8b"},
    admission.PACKER: {"bytes": 214629,
                      "sha256": "0a5ff3f0a8d9fe419d6185fa44a7317463e6afaa0300cea72d4ad914e9308e23"},
}
AUTHOR_MODULES = (
    "tools.generate_hia_core_register_bindings",
    "tools.generate_hia_relocatable_templates",
    "tools.build_hia_sqlite_pager",
    "hepta.hia_agent_assembly",
    "hepta.hia_program",
)
SOURCES = tuple(dict.fromkeys((SELF, *SUPPORT_PINS, *NATIVE_PATHS,
    "tools/generate_hia_prepare_admission.py",
    *(name.replace(".", "/") + ".py" for name in AUTHOR_MODULES))))
CHECKERS = ("checked_preimages", "checked_depot_preimages",
            "checked_ndu_preimages", "checked_sidecar_preimages")


def require(condition, message):
    if not condition:
        raise ValueError("current prepare compiler binding: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _outer():
    # Keep the module usable by the outer selector without an import cycle.
    return importlib.import_module("tools.hia_native_final_proof_consumer_prepare")


def _function_code(function, read, outer):
    require(type(function) is FunctionType, "a complete source-defined author is required")
    module = sys.modules.get(function.__module__)
    require(module is not None and function.__globals__ is vars(module)
            and vars(module).get(function.__name__) is function,
            "source author module or function identity differs")
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    raw = read(name)
    code = compile(raw, str(path), "exec", dont_inherit=True, optimize=sys.flags.optimize)
    candidates = [item for item in code.co_consts
                  if type(item) is CodeType and item.co_name == function.__name__]
    require(len(candidates) == 1 and outer.LOADED._code_shape(candidates[0]) ==
            outer.LOADED._code_shape(function.__code__),
            "complete source author function differs: " + name + ":" + function.__name__)
    return module


class CurrentPrepareInputs:
    """Bind the four actual sources, full inverses and actual compile receipts."""

    def __init__(self, root=ROOT, read=None, *, physical=None):
        outer = _outer()
        self.root = Path(root).absolute()
        require(self.root == ROOT and self.root == self.root.resolve(strict=True),
                "inputs require the executing checkout")
        self.physical = outer.Capture(self.root) if physical is None else physical
        require(type(self.physical) is outer.Capture and self.physical.root == self.root,
                "actual capture belongs to another checkout")
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        self.captures = {}
        require(self.read(SELF) == EXECUTED_SOURCE, "executing selection source differs")
        for name, expected in SUPPORT_PINS.items():
            require(outer.pin(self.read(name)) == expected, "complete support input differs: " + name)
        self.modules = [sys.modules[__name__], admission, admission.first]
        for module in self.modules:
            outer._checked_ndu_module(module, self.read)
        for name in AUTHOR_MODULES:
            module = importlib.import_module(name)
            self.read(name.replace(".", "/") + ".py")
            if module not in self.modules:
                self.modules.append(module)
        for function in (admission._parse_assembly_document, admission.verify_program,
                         admission.wrappers, admission.assemble):
            _function_code(function, self.read, outer)
        self.namespaces = [(module, outer.HISTORY._namespace(module)) for module in self.modules]
        self.current = {name: self.read(name) for name in NATIVE_PATHS}
        self.previous = {name: admission.predecessor(name, raw)
                         for name, raw in self.current.items()}
        require(set(self.current) == set(self.previous) == set(NATIVE_PATHS)
                and len(NATIVE_PATHS) == 4 and set(OVERLAPPING_PATHS).isdisjoint(ADDITIONAL_PATHS),
                "four complete source edges are required")
        for name in NATIVE_PATHS:
            require(self.current[name] != self.previous[name]
                    and sha256(self.previous[name]).hexdigest() == admission.BASE_SHA[name]
                    and admission.TRANSFORMS[name](self.previous[name]) == self.current[name],
                    "complete source inverse or replay differs: " + name)
        self._current, self._previous = dict(self.current), dict(self.previous)
        self.report = json.loads(self.captures[COMPONENT])
        self._check_component()
        self.verify()

    def read(self, name):
        raw = self.physical.read(name)
        require(self.take(name) == raw, "callback differs from actual complete bytes: " + name)
        require(name not in self.captures or self.captures[name] == raw,
                "captured source changed: " + name)
        self.captures[name] = raw
        return raw

    def historical_read(self, name):
        actual = self.read(name)
        return self.previous.get(name, actual)

    def _check_component(self):
        report = self.report
        require(report["schema"] == "hepta.hia.prepare-compiler-admission-component.v1"
                and report["passed"] is True and report["actual_native_compiles"] == 4
                and report["double_native_compilation_identical"] is True
                and report["source_and_compiler_unchanged"] is True
                and report["compiler"] == COMPILER_PIN,
                "complete actual component construction scope differs")
        for name in ("complete_generation_semantics_qualified", "whole_native_release_qualified",
                     "installed_worker_qualified"):
            require(report[name] is False, "component evidence broadened qualification: " + name)
        sources = report["sources"]
        names = (*NATIVE_PATHS, GENERATOR, QUALIFIER)
        require(set(sources) == {RECORDED_ROOT + name for name in names} | {RECORDED_COMPILER},
                "complete recorded component source domain differs")
        require(sources[RECORDED_COMPILER]["content"] == COMPILER_PIN,
                "actual retained compiler descriptor differs")
        for name in names:
            row = sources[RECORDED_ROOT + name]
            require(row["content"] == pin(self.read(name))
                    and len(row["identity"]) == 9 and row["identity"][6] == row["content"]["bytes"],
                    "actual component input differs: " + name)
        compiles = report["native_compiles"]
        require(len(compiles) == 4
                and {(row["source"], row["run"]) for row in compiles} ==
                    {(name, run) for name in IMAGE_PINS for run in (1, 2)},
                "both actual native compilations of both sources are required")
        for row in compiles:
            name, receipt = row["source"], row["receipt"]
            source, image = pin(self.current[name]), IMAGE_PINS[name]
            require(row["image"] == image and row["stats"] == admission.check_program(self.current[name]),
                    "current source limits or actual native image differs")
            require(receipt["status"] == "returned" and receipt["abi_status"] == 0
                    and receipt["source_unchanged"] is True
                    and receipt["source_sha256"] == receipt["input_sha256"] == source["sha256"]
                    and receipt["input_bytes"] == source["bytes"]
                    and receipt["produced_bytes"] == receipt["result_u64"] ==
                        receipt["core_u32"] == image["bytes"]
                    and receipt["produced_sha256"] == image["sha256"]
                    and receipt["artifact_sha256"] == receipt["image_sha256"] == COMPILER_PIN["sha256"]
                    and receipt["forbidden_compiler_modules_loaded"] == [],
                    "actual compiler/source/image receipt chain differs")
        positives, probes = report["positive_observations"], report["bridge_probe_observations"]
        require(len(positives) == report["positive_request_count"] == 21
                and len(probes) == report["positive_bridge_probe_count"] == 42
                and len({row["name"] for row in positives}) == 21
                and {(row["name"], row["version"]) for row in probes} ==
                    {(row["name"], version) for row in positives for version in ("before", "after")}
                and report["bridge_workspace_unchanged"] is True,
                "complete ordinary observation domain differs")
        require(all(row["result_u64"] == 0 and row["input_unchanged"] is True
                    and row["output_unchanged"] is True for row in (*positives, *probes))
                and all(row["frame_unchanged"] is True for row in positives),
                "recorded ordinary observation buffers or results differ")

    def verify(self):
        outer = _outer()
        require(self.current == self._current and self.previous == self._previous,
                "complete historical source selection changed")
        require(self.report == json.loads(self.captures[COMPONENT]),
                "complete component evidence data changed")
        for module, before in self.namespaces:
            require(sys.modules.get(module.__name__) is module, "author module was replaced")
            outer.HISTORY._verify_namespace(module, before)
        for name, raw in tuple(self.captures.items()):
            require(self.take(name) == raw, "terminal callback differs from actual bytes: " + name)
        self.physical.verify()

    def comparison_current(self, current):
        """Name the intermediate four inputs separately from physical maps."""
        require(type(current) is dict, "complete current mapping required")
        result = dict(current)
        for name in set(current) & set(NATIVE_PATHS):
            require(current[name] == self.current[name], "current map differs from actual source: " + name)
            result[name] = self.previous[name]
        self.verify()
        return result

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-prepare-compiler-binding.v1",
            "relations": {name: {"actual_current": pin(self.current[name]),
                                  "historical_predecessor": pin(self.previous[name])}
                          for name in NATIVE_PATHS},
            "physical_inputs": {name: dict(pin(raw), identity=list(self.physical.rows[name][1]))
                                for name, raw in sorted(self.captures.items())},
            "complete_source_edges": 4, "overlapping_paths": list(OVERLAPPING_PATHS),
            "additional_paths": list(ADDITIONAL_PATHS),
            "component_report": pin(self.captures[COMPONENT]),
            "recorded_compiler": dict(COMPILER_PIN),
            "recorded_current_images": deepcopy(IMAGE_PINS),
            "recorded_native_compiles": 4,
            "source_and_recorded_product_binding_verified": True,
            "composed_generation_library_binding_verified": False,
            "remaining_product_binding": "current prepare packet, object, library, graph and depot products",
            "physical_capture_rewritten": False, "historical_source_published": False,
            "historical_qualification_transferred": False, "native_execution_claimed": False,
            "complete_generation_semantics_qualified": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        }


def _selected_policy_program(raw):
    """Change only labelled comparison/actual choices, with a full AST inverse."""
    original = ast.parse(raw)
    selected = deepcopy(original)
    classes = [node for node in selected.body
               if isinstance(node, ast.ClassDef) and node.name == "PolicyReader"]
    require(len(classes) == 1, "one complete retained policy class is required")
    methods = [node for node in classes[0].body
               if isinstance(node, ast.FunctionDef) and node.name == "__init__"]
    require(len(methods) == 1, "complete retained policy initializer missing")
    expected_read = ast.dump(ast.parse("self.policy_captures[name]", mode="eval").body,
                             include_attributes=False)
    expected_target = ast.dump(ast.parse("self.current_files[name], self.previous_files[name] = raw, old").body[0],
                               include_attributes=False)

    class Select(ast.NodeTransformer):
        def __init__(self):
            self.reads = self.writes = 0

        def visit_Subscript(self, node):
            if ast.dump(node, include_attributes=False) == expected_read:
                self.reads += 1
                return ast.copy_location(ast.Call(func=ast.Name(id="_prepare_retained_source", ctx=ast.Load()),
                    args=[ast.Name(id="self", ctx=ast.Load()), ast.Name(id="name", ctx=ast.Load()), node],
                    keywords=[]), node)
            return self.generic_visit(node)

        def visit_Assign(self, node):
            if ast.dump(node, include_attributes=False) == expected_target:
                self.writes += 1
                node.value.elts[0] = ast.Call(func=ast.Name(id="_prepare_actual_source", ctx=ast.Load()),
                    args=[ast.Name(id="self", ctx=ast.Load()), ast.Name(id="name", ctx=ast.Load()),
                          ast.Name(id="raw", ctx=ast.Load())], keywords=[])
                return node
            return self.generic_visit(node)

    edit = Select()
    edit.visit(methods[0])
    require((edit.reads, edit.writes) == (3, 1), "complete policy comparison/assignment domain differs")

    class Restore(ast.NodeTransformer):
        def __init__(self):
            self.reads = self.writes = 0

        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id in (
                    "_prepare_retained_source", "_prepare_actual_source"):
                require(not node.keywords and len(node.args) == 3
                        and ast.dump(node.args[0], include_attributes=False) ==
                            ast.dump(ast.Name(id="self", ctx=ast.Load()), include_attributes=False)
                        and ast.dump(node.args[1], include_attributes=False) ==
                            ast.dump(ast.Name(id="name", ctx=ast.Load()), include_attributes=False),
                        "complete comparison call inverse differs")
                if node.func.id == "_prepare_retained_source":
                    self.reads += 1
                else:
                    self.writes += 1
                return node.args[2]
            return self.generic_visit(node)

    inverse = Restore()
    restored = inverse.visit(deepcopy(selected))
    require((inverse.reads, inverse.writes) == (3, 1)
            and ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False),
            "complete original policy module AST inverse differs")
    return ast.fix_missing_locations(selected)


def _retained_source(reader, name, raw):
    if reader.prepare_inputs is None:
        reader.prepare_inputs = CurrentPrepareInputs(reader.root, reader.take, physical=reader.physical)
    require(raw == reader.policy_captures[name] == reader.physical.read(name),
            "policy comparison did not start with actual complete bytes")
    return reader.prepare_inputs.previous.get(name, raw)


def _actual_source(reader, name, raw):
    inputs = reader.prepare_inputs
    require(inputs is not None, "current policy mapping precedes source comparison")
    if name in NATIVE_PATHS:
        require(raw == inputs.previous[name], "policy predecessor is not the selected complete intermediate")
        return inputs.current[name]
    return raw


def _selected_checker(original):
    def checked(current, old, *args, **kwargs):
        read = args[0] if args else kwargs.get("read")
        selected = CurrentPrepareInputs(ROOT, read)
        try:
            return original(selected.comparison_current(current), old, *args, **kwargs)
        finally:
            selected.verify()
    return checked


def _class_code(raw, path, name):
    code = compile(raw, str(path), "exec", dont_inherit=True, optimize=sys.flags.optimize)
    candidates = [item for item in code.co_consts if type(item) is CodeType and item.co_name == name]
    require(len(candidates) == 1, "complete class code is ambiguous: " + name)
    return candidates[0]


def _rebase_class(original, base, namespace, outer):
    module = sys.modules.get(original.__module__)
    require(module is not None and vars(module).get(original.__name__) is original,
            "complete outer reader class identity differs")
    path = Path(module.__file__).resolve(strict=True)
    raw = path.read_bytes()
    require(path.is_relative_to(ROOT), "outer reader source belongs to another checkout")
    selected = __build_class__(FunctionType(_class_code(raw, path, original.__name__), namespace),
                               original.__name__, base)
    for name, value in vars(original).items():
        if type(value) is FunctionType:
            require(type(vars(selected).get(name)) is FunctionType
                    and outer.LOADED._code_shape(vars(selected)[name].__code__) ==
                        outer.LOADED._code_shape(value.__code__),
                    "complete outer reader method changed: " + original.__name__ + "." + name)
    return selected


def make_reader(outer=None, *, base=None):
    """Compose the four relations without changing any retained reader module."""
    outer = _outer() if outer is None else outer
    require(outer is _outer(), "a different outer preparation module was supplied")
    base = outer.CurrentNduReader if base is None else base
    require(outer.CurrentNduReader in base.__mro__, "current NDU reader ancestry is required")
    policy = outer.previous
    raw = outer.checked_previous()
    namespace = dict(vars(policy), entrypoint_predecessor=outer.entrypoint_predecessor,
        checked_preimages=_selected_checker(policy.checked_preimages),
        _prepare_retained_source=_retained_source, _prepare_actual_source=_actual_source)
    program = _selected_policy_program(raw)
    retained = __build_class__(FunctionType(_class_code(program, policy.__file__, "PolicyReader"), namespace),
                               "PolicyReader", policy.previous.ProofReader)
    for name, value in vars(policy.PolicyReader).items():
        if type(value) is FunctionType and name != "__init__":
            require(outer.LOADED._code_shape(vars(retained)[name].__code__) ==
                    outer.LOADED._code_shape(value.__code__),
                    "a nonselection policy method changed: " + name)
    ancestors = list(base.__mro__)
    stops = [index for index, cls in enumerate(ancestors)
             if cls.__name__ == "PolicyReader" and cls.__module__ == policy.__name__]
    require(len(stops) == 1 and ancestors[stops[0] + 1] is policy.previous.ProofReader,
            "complete retained policy reader ancestry differs")
    for original in reversed(ancestors[:stops[0]]):
        module = sys.modules[original.__module__]
        namespace = dict(vars(module))
        for name in CHECKERS:
            if name in namespace:
                namespace[name] = _selected_checker(namespace[name])
        retained = _rebase_class(original, retained, namespace, outer)

    class CurrentPrepareReader(retained):
        """The exact original reader chain plus four explicit source edges."""

        def __init__(self, root=ROOT, read=None):
            self.prepare_inputs = None
            self._prepare_maps = None
            super().__init__(root, read)
            require(self.prepare_inputs is not None, "complete prepare comparison scope was not used")
            before = set(self.current_files)
            require(before == set(self.previous_files)
                    and before & set(NATIVE_PATHS) == set(OVERLAPPING_PATHS),
                    "prepare source overlap with retained history differs")
            for name in ADDITIONAL_PATHS:
                self.current_files[name] = self.prepare_inputs.current[name]
                self.previous_files[name] = self.prepare_inputs.previous[name]
            require(set(self.current_files) == before | set(NATIVE_PATHS)
                    and len(self.current_files) == len(before) + 2,
                    "two additional complete source buffers required")
            self.prepare_base_paths = tuple(sorted(before))
            self._prepare_maps = (dict(self.current_files), dict(self.previous_files))
            self.verify()

        def verify(self):
            super().verify()
            if self.prepare_inputs is not None:
                self.prepare_inputs.verify()
            if self._prepare_maps is not None:
                require((self.current_files, self.previous_files) == self._prepare_maps,
                        "complete composed current/historical maps changed")

        def prepare_compiler_record(self):
            self.verify()
            result = self.prepare_inputs.record()
            result.update(retained_unique_paths=len(self.prepare_base_paths),
                          complete_relation_edges=len(self.prepare_base_paths) + 4,
                          complete_unique_paths=len(self.current_files),
                          complete_policy_ast_inverse_verified=True,
                          complete_outer_reader_method_codes_preserved=True,
                          composed_historical_predecessors={
                              name: pin(self.previous_files[name]) for name in NATIVE_PATHS})
            return result

    return CurrentPrepareReader


def checked_preimages(current, old, read=None, *, base_paths=None, base_check=None):
    """Keep the complete old domain intact and account for the two overlaps."""
    outer = _outer()
    base_paths = outer.NDU_CURRENT_PATHS if base_paths is None else tuple(base_paths)
    base_check = outer.checked_ndu_preimages if base_check is None else base_check
    require(type(current) is dict and type(old) is dict
            and set(current) == set(old) == set(base_paths) | set(NATIVE_PATHS)
            and set(base_paths) & set(NATIVE_PATHS) == set(OVERLAPPING_PATHS)
            and len(current) == len(base_paths) + 2,
            "complete composed prepare fixture domain differs")
    selected = CurrentPrepareInputs(ROOT, read)
    try:
        normalized = selected.comparison_current(current)
        base_check({name: normalized[name] for name in base_paths},
                   {name: old[name] for name in base_paths}, read)
        require(all(old[name] == selected.previous[name] for name in ADDITIONAL_PATHS),
                "complete additional source predecessors differ")
        for name in OVERLAPPING_PATHS:
            require(outer.previous.prepare_admission.predecessor(name, selected.previous[name]) == old[name],
                    "complete two-edge prepare inverse differs: " + name)
    finally:
        selected.verify()
    return True
