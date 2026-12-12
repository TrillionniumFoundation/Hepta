"""Bind a new physical source generation around complete retained readers.

Old product selectors and old capture contracts remain unchanged. This explicit
selection uses new physical execution evidence and keeps earlier native
construction only as the complete graph/source predecessor reference.
"""
from __future__ import annotations
from pathlib import Path
import sys
from types import FunctionType
from tools import hia_current_prepare_compiler_binding as previous
from tools import hia_current_prepare_product_binding as retained
from tools import hia_prepare_compiler_release_successor as products
from tools import hia_current_prepare_source_generation as generation
from tools import hia_current_publication_root_physical_evidence as physical_evidence

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_source_generation_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
NATIVE_PATHS = tuple(generation.NATIVE_PATHS)
OVERLAPPING_PATHS = tuple(retained.OVERLAPPING_PATHS)
ADDITIONAL_PATHS = tuple(retained.ADDITIONAL_PATHS)
SOURCES = tuple(dict.fromkeys((SELF, *previous.SOURCES, *retained.SOURCES,
                              *generation.SOURCES, *physical_evidence.SOURCES)))
require = previous.require


class CurrentPrepareSourceGenerationInputs(previous.CurrentPrepareInputs):
    """Keep actual buffers, full native inverses and new physical evidence."""

    def __init__(self, root=ROOT, read=None, *, physical=None):
        self.production_report = None
        self._production_bytes = None
        self.physical_report = None
        self._physical_bytes = None
        self.current_source_generation = None
        self._source_generation_bytes = None
        super().__init__(root, read, physical=physical)
        outer = previous._outer()
        require(self.read(SELF) == EXECUTED_SOURCE, "executing current source-generation binding differs")
        for module in (sys.modules[__name__], retained, products, generation,
                       generation.retained_physical, generation.support,
                       physical_evidence, physical_evidence.replay):
            outer._checked_ndu_module(module, self.read)
            require(module not in self.modules, "current source-generation module was already selected")
            self.modules.append(module)
            self.namespaces.append((module, outer.HISTORY._namespace(module)))
        old, reference = generation.source_predecessors(self.read)
        require(set(old) == set(NATIVE_PATHS)
                and all(old[name] == self.previous[name] for name in previous.NATIVE_PATHS),
                "complete native predecessors changed under current source generation")
        self.current.update({name: self.read(name) for name in (products.METADATA, products.GRAPH)})
        self.previous.update(old)
        self._current, self._previous = dict(self.current), dict(self.previous)
        # Retained complete graph code consumes this native predecessor record;
        # it is not qualification of the new host input generation.
        self.production_report = reference
        self._production_bytes = products._REPORT_BYTES
        self.physical_report = physical_evidence.checked_record(self.read)
        self._physical_bytes = physical_evidence._REPORT_BYTES
        selection = {}
        generation.capture_source_generation(self.read, selection)
        self.current_source_generation = selection["source_generation"]
        self._source_generation_bytes = products.canonical(self.current_source_generation)
        self.verify()

    def verify(self):
        super().verify()
        if self.production_report is not None:
            require(products.canonical(self.production_report) == self._production_bytes
                    and self._production_bytes == products._REPORT_BYTES,
                    "complete historical native predecessor reference changed")
        if self.physical_report is not None:
            require(products.canonical(self.physical_report) == self._physical_bytes
                    and self._physical_bytes == physical_evidence._REPORT_BYTES,
                    "complete actual current source-generation replay changed")
        if self.current_source_generation is not None:
            require(products.canonical(self.current_source_generation) == self._source_generation_bytes,
                    "complete actual current source-generation comparison changed")

    def comparison_current(self, current):
        require(type(current) is dict, "complete current source-generation mapping required")
        result = dict(current)
        for name in set(current) & set(NATIVE_PATHS):
            require(current[name] == self.current[name],
                    "source-generation map differs from actual complete bytes: " + name)
            result[name] = self.previous[name]
        self.verify()
        return result

    def record(self):
        result = super().record()
        result.update(
            schema="hepta.hia.current-prepare-source-generation-binding.v1",
            relations={name: {"actual_current": products.pin(self.current[name]),
                              "historical_predecessor": products.pin(self.previous[name])}
                       for name in NATIVE_PATHS},
            complete_source_edges=6,
            overlapping_paths=list(OVERLAPPING_PATHS),
            historical_native_construction_reference={
                "report": {"path": products.REPORT, "compressed": products.REPORT_PIN,
                           "expanded": products.EXPANDED_PIN},
                "native_calls": 156, "six_complete_native_source_relations": True,
                "current_host_input_qualification": False,
                "current_physical_execution_qualification": False},
            complete_physical_graph_construction={
                "report": {"path": physical_evidence.REPORT, "compressed": physical_evidence.REPORT_PIN,
                           "expanded": physical_evidence.EXPANDED_PIN},
                "compiler": products.COMPILER_PIN, "source_builder": products.BUILDER_PIN,
                "native_calls": 368, "complete_actual_source_captures": physical_evidence.SOURCE_CAPTURE_COUNT,
                "source": physical_evidence.SOURCE_STATE, "strict_replays_per_graph": 2,
                "prepare_nodes": 768, "prepare_comparisons": 246,
                "sidecar_nodes": 1250, "sidecar_comparisons": 392,
                "actual_current_metadata_and_graphs_bound": True,
                "complete_current_source_generation_bound": True},
            current_source_generation=self.current_source_generation,
            recorded_physical_source_generation={
                "source": physical_evidence.SOURCE_STATE,
                "complete_captured_source_inputs": physical_evidence.SOURCE_CAPTURE_COUNT,
                "current_captured_inputs_match_recorded_bytes": True,
                "whole_current_source_execution_qualified": False,
                "historical_qualification_transferred": False},
            composed_generation_library_binding_verified=True,
            remaining_product_binding="four-source root composition is selected by its separate reader",
        )
        return result


def _retained_namespace():
    """Rebind complete product functions privately; original modules stay intact."""
    namespace = dict(vars(retained), CurrentPrepareProductInputs=CurrentPrepareSourceGenerationInputs)
    for name, value in vars(retained).items():
        if type(value) is FunctionType and value.__globals__ is vars(retained):
            selected = FunctionType(value.__code__, namespace, name, value.__defaults__, value.__closure__)
            selected.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = selected
    return namespace


def _selection_namespace(*, rebase_class=None):
    """Expose a static reader-rebase hook for the separate complete Root4 layer."""
    selected = _retained_namespace()["_selection_namespace"]()
    require(selected["CurrentPrepareInputs"] is CurrentPrepareSourceGenerationInputs,
            "complete current source-generation input class was not selected")
    if rebase_class is not None:
        require(type(rebase_class) is FunctionType, "an explicit complete reader-rebase function is required")
        selected["_rebase_class"] = rebase_class
    return selected


def make_reader(outer=None, *, base=None, rebase_class=None):
    """Preserve all original factory/forward method code with current inputs."""
    namespace = _retained_namespace()
    namespace["_selection_namespace"] = lambda: _selection_namespace(rebase_class=rebase_class)
    return namespace["make_reader"](outer, base=base)


def checked_preimages(current, old, read=None, *, base_paths=None, base_check=None):
    return _selection_namespace()["checked_preimages"](
        current, old, read, base_paths=base_paths, base_check=base_check)
