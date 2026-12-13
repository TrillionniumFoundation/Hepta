"""Select c6 physical component evidence around the complete retained reader.

This is the explicitly allowed current preparation selection. Historical
readers, frozen comparisons and records remain unchanged in their own modules.
"""
from __future__ import annotations

from pathlib import Path
import sys
from types import FunctionType

from tools import hia_current_prepare_source_generation_binding as historical
from tools import hia_current_prepare_c6_source_generation as generation
from tools import hia_current_constructor_physical_evidence as physical_evidence
from tools import hia_current_constructor_release_binding as constructor

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_c6_source_generation_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
HISTORICAL_PIN = {"bytes": 8950,
    "sha256": "54d4d8359ef4cb8763da92ac80e959949cfccd98e44270c8aceb33b5d0391a4a"}
previous, retained, products = historical.previous, historical.retained, historical.products
NATIVE_PATHS = tuple(historical.NATIVE_PATHS)
OVERLAPPING_PATHS = tuple(historical.OVERLAPPING_PATHS)
ADDITIONAL_PATHS = tuple(historical.ADDITIONAL_PATHS)
SOURCES = tuple(dict.fromkeys((SELF, *historical.SOURCES, *generation.SOURCES,
                              *physical_evidence.SOURCES, constructor.SELF)))
require = previous.require


def _input_class():
    raw = Path(historical.__file__).read_bytes()
    require(products.pin(raw) == HISTORICAL_PIN and raw == historical.EXECUTED_SOURCE,
            "complete retained source-generation selector differs")
    chosen = constructor._selected(raw, (
        ('schema="hepta.hia.current-prepare-source-generation-binding.v1"',
         'schema="hepta.hia.current-prepare-source-generation-binding.c6-v1"'),
        ('generation.source_predecessors(self.read)',
         'generation.source_predecessors(self.read, _author_memo=_source_author_memo)'),
        ('physical_evidence.checked_record(self.read)',
         'physical_evidence.checked_record(self.read, _author_memo=_source_author_memo)'),
        ('generation.capture_source_generation(self.read, selection)',
         'generation.capture_source_generation(self.read, selection, _author_memo=_source_author_memo)'),
    ))
    namespace = dict(vars(historical), __name__=__name__, SELF=SELF,
        EXECUTED_SOURCE=EXECUTED_SOURCE, generation=generation,
        physical_evidence=physical_evidence)
    code = previous._class_code(chosen, historical.__file__,
                                "CurrentPrepareSourceGenerationInputs")
    selected = __build_class__(FunctionType(code, namespace),
        "CurrentPrepareSourceGenerationInputs", previous.CurrentPrepareInputs)

    class CurrentPrepareSourceGenerationInputs(selected):
        def __init__(self, root=ROOT, read=None, *, physical=None):
            # This local owner spans exactly this initializer, including its
            # nested physical readback.  It is never stored on the reader.
            memo = generation._SourceAuthorMemo()
            try:
                original = selected.__init__
                private = dict(original.__globals__, _source_author_memo=memo)
                initialize = FunctionType(original.__code__, private, original.__name__,
                                          original.__defaults__, original.__closure__)
                initialize.__kwdefaults__ = original.__kwdefaults__
                initialize(self, root, read, physical=physical)
            finally:
                memo.close()
    return CurrentPrepareSourceGenerationInputs


def _retained_namespace():
    namespace = dict(vars(retained),
                     CurrentPrepareProductInputs=CurrentPrepareSourceGenerationInputs)
    for name, value in vars(retained).items():
        if type(value) is FunctionType and value.__globals__ is vars(retained):
            selected = FunctionType(value.__code__, namespace, name, value.__defaults__, value.__closure__)
            selected.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = selected
    return namespace


def _selection_namespace(*, rebase_class=None):
    selected = _retained_namespace()["_selection_namespace"]()
    require(selected["CurrentPrepareInputs"] is CurrentPrepareSourceGenerationInputs,
            "complete c6 current input class was not selected")
    if rebase_class is not None:
        require(type(rebase_class) is FunctionType, "an explicit complete rebase is required")
        selected["_rebase_class"] = rebase_class
    return selected


def make_reader(outer=None, *, base=None, rebase_class=None):
    namespace = _retained_namespace()
    namespace["_selection_namespace"] = lambda: _selection_namespace(rebase_class=rebase_class)
    return namespace["make_reader"](outer, base=base)


def checked_preimages(current, old, read=None, *, base_paths=None, base_check=None):
    return _selection_namespace()["checked_preimages"](
        current, old, read, base_paths=base_paths, base_check=base_check)


CurrentPrepareSourceGenerationInputs = _input_class()
