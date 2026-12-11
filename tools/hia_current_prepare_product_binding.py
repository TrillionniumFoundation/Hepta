"""Explicit current production selection around complete retained readers.

Six source relations include the compiler admission's four native inputs and
the actual product metadata/graph. Physical captures always contain current
bytes; complete first-admission preimages are used only by named comparisons.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import sys
from types import CodeType, FunctionType

from tools import hia_current_prepare_compiler_binding as previous
from tools import hia_prepare_compiler_release_successor as products
from tools import hia_current_prepare_physical_evidence as physical_evidence

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_product_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
NATIVE_PATHS = tuple(products.NATIVE_PATHS)
OVERLAPPING_PATHS = (*previous.OVERLAPPING_PATHS, products.METADATA, products.GRAPH)
ADDITIONAL_PATHS = tuple(previous.ADDITIONAL_PATHS)
SOURCES = tuple(dict.fromkeys((SELF, *previous.SOURCES, *products.SOURCES, *physical_evidence.SOURCES)))
require = previous.require


class CurrentPrepareProductInputs(previous.CurrentPrepareInputs):
    """Keep actual six endpoints, full predecessors and actual native evidence."""

    def __init__(self, root=ROOT, read=None, *, physical=None):
        self.production_report = None
        self._production_bytes = None
        self.physical_report = None
        self._physical_bytes = None
        super().__init__(root, read, physical=physical)
        outer = previous._outer()
        require(self.read(SELF) == EXECUTED_SOURCE, "executing production selector source differs")
        for module in (sys.modules[__name__], products, physical_evidence):
            outer._checked_ndu_module(module, self.read)
            require(module not in self.modules, "production module was already selected")
            self.modules.append(module)
            self.namespaces.append((module, outer.HISTORY._namespace(module)))
        old, record = products.predecessors(self.read)
        require(set(old) == set(NATIVE_PATHS)
                and all(old[name] == self.previous[name] for name in previous.NATIVE_PATHS),
                "complete native predecessor edges changed under production selection")
        self.current.update({name: self.read(name) for name in (products.METADATA, products.GRAPH)})
        self.previous.update(old)
        self._current, self._previous = dict(self.current), dict(self.previous)
        self.production_report = record
        self._production_bytes = products._REPORT_BYTES
        self.physical_report = physical_evidence.checked_record(self.read)
        self._physical_bytes = physical_evidence._REPORT_BYTES
        self.verify()

    def verify(self):
        super().verify()
        if self.production_report is not None:
            require(products.canonical(self.production_report) == self._production_bytes
                    and self._production_bytes == products._REPORT_BYTES,
                    "complete recorded production construction changed")
        if self.physical_report is not None:
            require(products.canonical(self.physical_report) == self._physical_bytes
                    and self._physical_bytes == physical_evidence._REPORT_BYTES,
                    "complete actual physical graph construction changed")

    def comparison_current(self, current):
        require(type(current) is dict, "complete current production mapping required")
        result = dict(current)
        for name in set(current) & set(NATIVE_PATHS):
            require(current[name] == self.current[name],
                    "production map differs from actual complete source: " + name)
            result[name] = self.previous[name]
        self.verify()
        return result

    def record(self):
        result = super().record()
        result.update(
            schema="hepta.hia.current-prepare-production-binding.v1",
            relations={name: {"actual_current": products.pin(self.current[name]),
                              "historical_predecessor": products.pin(self.previous[name])}
                       for name in NATIVE_PATHS},
            complete_source_edges=6,
            overlapping_paths=list(OVERLAPPING_PATHS),
            complete_production_construction={
                "report": {"path": products.REPORT, "compressed": products.REPORT_PIN,
                           "expanded": products.EXPANDED_PIN},
                "compiler": products.COMPILER_PIN, "source_builder": products.BUILDER_PIN,
                "native_calls": 156, "prepare_nodes": 768, "prepare_comparisons": 246,
                "strict_product_replays": 2, "products": {products.PRODUCT: products.PRODUCT_PIN}},
            complete_physical_graph_construction={
                "report": {"path": physical_evidence.REPORT, "compressed": physical_evidence.REPORT_PIN,
                           "expanded": physical_evidence.EXPANDED_PIN},
                "native_calls": 104, "complete_actual_source_captures": 162,
                "source": physical_evidence.SOURCE_STATE, "strict_replays_per_graph": 2,
                "actual_current_metadata_and_graphs_bound": True},
            composed_generation_library_binding_verified=True,
            remaining_product_binding="generation root and depot consumers of the current prepare library",
        )
        return result


def _current_graph(reader, retained):
    inputs = reader.prepare_inputs
    require(type(inputs) is CurrentPrepareProductInputs
            and retained == inputs.previous[products.GRAPH],
            "complete first-admission forward graph differs")
    result = products.transform_graph(retained, inputs.production_report,
                                     inputs.current[products.METADATA])
    require(result == inputs.current[products.GRAPH],
            "complete current production graph is not the actual capture")
    inputs.verify()
    return result


def _forward_function(outer):
    """Select one additional full graph edge with a complete module AST inverse."""
    original = ast.parse(outer.checked_previous())
    selected = deepcopy(original)
    classes = [node for node in selected.body
               if isinstance(node, ast.ClassDef) and node.name == "PolicyReader"]
    require(len(classes) == 1, "complete original policy class is ambiguous")
    methods = [node for node in classes[0].body
               if isinstance(node, ast.FunctionDef) and node.name == "forward_graph"]
    require(len(methods) == 1, "complete original policy graph author is ambiguous")
    expected = ast.dump(ast.parse("prepare_admission.graph_forward(raw)", mode="eval").body,
                        include_attributes=False)

    class Select(ast.NodeTransformer):
        count = 0

        def visit_Call(self, node):
            if ast.dump(node, include_attributes=False) == expected:
                self.count += 1
                return ast.copy_location(ast.Call(
                    func=ast.Name(id="_current_prepare_product_graph", ctx=ast.Load()),
                    args=[ast.Name(id="self", ctx=ast.Load()), node], keywords=[]), node)
            return self.generic_visit(node)

    edit = Select()
    edit.visit(methods[0])
    require(edit.count == 1, "one complete additional prepare graph author edge is required")

    class Restore(ast.NodeTransformer):
        count = 0

        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id == "_current_prepare_product_graph":
                require(not node.keywords and len(node.args) == 2
                        and ast.dump(node.args[0], include_attributes=False) ==
                            ast.dump(ast.Name(id="self", ctx=ast.Load()), include_attributes=False)
                        and ast.dump(node.args[1], include_attributes=False) == expected,
                        "complete graph author selection inverse differs")
                self.count += 1
                return node.args[1]
            return self.generic_visit(node)

    inverse = Restore()
    restored = inverse.visit(deepcopy(selected))
    require(inverse.count == 1
            and ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False),
            "complete original policy source AST inverse differs")
    program = ast.fix_missing_locations(selected)
    class_code = previous._class_code(program, outer.previous.__file__, "PolicyReader")
    candidates = [item for item in class_code.co_consts
                  if type(item) is CodeType and item.co_name == "forward_graph"]
    require(len(candidates) == 1 and not candidates[0].co_freevars,
            "complete original policy graph method is not independently bound")
    namespace = dict(vars(outer.previous), _current_prepare_product_graph=_current_graph)
    return FunctionType(candidates[0], namespace, "forward_graph")


def _selection_namespace():
    """Rebind complete previous selection code privately; globals stay intact."""
    namespace = dict(vars(previous), CurrentPrepareInputs=CurrentPrepareProductInputs,
                     NATIVE_PATHS=NATIVE_PATHS, OVERLAPPING_PATHS=OVERLAPPING_PATHS,
                     ADDITIONAL_PATHS=ADDITIONAL_PATHS)
    for name, value in vars(previous).items():
        if type(value) is FunctionType and value.__globals__ is vars(previous):
            selected = FunctionType(value.__code__, namespace, name, value.__defaults__, value.__closure__)
            selected.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = selected
    return namespace


def make_reader(outer=None, *, base=None):
    outer = previous._outer() if outer is None else outer
    retained = _selection_namespace()["make_reader"](outer, base=base)
    forward = _forward_function(outer)

    class CurrentPrepareProductReader(retained):
        def forward_graph(self, stage, raw):
            if stage == "generation_prepare":
                return forward(self, stage, raw)
            return super().forward_graph(stage, raw)

        def prepare_compiler_record(self):
            result = super().prepare_compiler_record()
            result.update(complete_relation_edges=len(self.prepare_base_paths) + 6,
                          complete_current_product_graph_author_inverse_verified=True)
            return result

    return CurrentPrepareProductReader


def checked_preimages(current, old, read=None, *, base_paths=None, base_check=None):
    return _selection_namespace()["checked_preimages"](
        current, old, read, base_paths=base_paths, base_check=base_check)
