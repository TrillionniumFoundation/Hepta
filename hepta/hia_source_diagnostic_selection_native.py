"""Explicit bounded HIA structural-source diagnostic selector.

The bridge serializes exact ordinary row/context fields and returns only the
native-selected row indices. No source/path matching or fallback occurs here.
"""
from __future__ import annotations
from copy import deepcopy
import json
import struct
from pathlib import Path

from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path

SELECTOR = "HEPTA_HIA_SOURCE_DIAGNOSTIC_SELECTION_MANIFEST"
SCHEMA = "hepta.hia.source-diagnostic-selection-native.v1"
SOURCE = _source_resource_path("examples/hia_bootstrap/source_diagnostic_selection.hepta")
MAGIC = int.from_bytes(b"HIALOC01", "little")
MAX_ROWS = 1024
MAX_WIRE = 1 << 20
MAX_FIELD = 4096
MAX_ROW = 8192
CONTEXT_FIELDS = ("function", "block", "kind", "path", "previous_path", "relative_path",
                  "previous_relative_path", "function_index", "definition_list",
                  "definition_index", "previous_definition_index", "operation",
                  "block_index", "previous_block_index", "previous_function_index", "value")
INDEX_FIELDS = frozenset(("function_index", "definition_index", "previous_definition_index",
                          "operation", "block_index", "previous_block_index", "previous_function_index"))
ROW_FIELDS = ("path", "kind", "function", "block", "value")
MISSING = object()


class DiagnosticSelectionUnsupported(ValueError):
    """The selected finite native relay cannot represent the original input."""


def _plain_flat(record):
    return type(record) is dict and all(type(k) is str and
        (type(v) is str or type(v) is int or v is None) for k,v in record.items())


def _encode(error, locations):
    """Mechanical bounded UTF-8 string records; never derive structural paths."""
    context = getattr(error, "location", None)
    if context is not None and not _plain_flat(context):
        raise DiagnosticSelectionUnsupported("native diagnostic context must be an ordinary flat record")
    if type(locations) not in (list, tuple) or len(locations)>MAX_ROWS:
        raise DiagnosticSelectionUnsupported("native diagnostic row bound exceeded")
    related = getattr(error, "related_values", ())
    if type(related) not in (list,tuple,set,frozenset) or len(related)>MAX_ROWS:
        raise DiagnosticSelectionUnsupported("native diagnostic related-value bound exceeded")
    # Freeze the exact ordinary records once before transport. No semantic
    # choices are applied by the bridge. Retain record order and duplicates.
    if not all(_plain_flat(row) for row in locations):
        raise DiagnosticSelectionUnsupported("native diagnostic rows must be ordinary flat records")
    rows = tuple(deepcopy(row) for row in locations)
    context = deepcopy(context)
    related = tuple(related)
    n,m=len(rows),len(related);rb=320+n*96;db=rb+m*16
    wire=bytearray(db)
    struct.pack_into("<8Q",wire,0,MAGIC,n,m,int(bool(context)),0,0,rb,db)
    def descriptor(at,value,limit=MAX_FIELD):
        if value is MISSING:
            struct.pack_into("<2Q",wire,at,0,0);return
        if value is None:
            struct.pack_into("<2Q",wire,at,0,1);return
        if type(value) is not str:
            raise DiagnosticSelectionUnsupported("native diagnostic string field has unsupported kind")
        try:raw=value.encode("utf-8","strict")
        except UnicodeError as exc:
            raise DiagnosticSelectionUnsupported("native diagnostic field is not Unicode scalar text") from exc
        if len(raw)>limit or len(wire)+len(raw)>MAX_WIRE:
            raise DiagnosticSelectionUnsupported("native diagnostic byte bound exceeded")
        struct.pack_into("<2Q",wire,at,len(wire),len(raw));wire.extend(raw)
    for i,k in enumerate(CONTEXT_FIELDS):
        value=context.get(k,MISSING) if context is not None else MISSING
        if k in INDEX_FIELDS and value is not MISSING:
            if type(value) is not int or not 0<=value<=0xffffffff:
                raise DiagnosticSelectionUnsupported("native diagnostic index is outside u32")
            value=str(value)
        descriptor(64+i*16,value)
    for i,row in enumerate(rows):
        if type(row.get("path")) is not str or type(row.get("kind")) is not str:
            raise DiagnosticSelectionUnsupported("native diagnostic path and kind required")
        if type(row.get("line")) is not int or type(row.get("column")) is not int:
            raise DiagnosticSelectionUnsupported("native diagnostic line and column required")
        for j,k in enumerate(ROW_FIELDS):
            descriptor(320+i*96+j*16,row.get(k,MISSING))
        # Canonical ordinary flat row equality, not a host equality decision.
        # No bool/float/subclass values are admitted (Python cross-kind
        # equality would not be identical to canonical JSON equality).
        raw=json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
        descriptor(320+i*96+80,raw,MAX_ROW)
    for i,value in enumerate(related):
        descriptor(rb+i*16,value)
    struct.pack_into("<Q",wire,32,len(wire))
    return bytes(wire),rows,context


class NativeDiagnosticSelection(NativeHiaJsonImage):
    def indices(self, wire, rows):
        # Existing pinned native executable and private buffers per invocation.
        from .hia_json_preflight_native import ctypes
        if type(wire) is not bytes or not 320<=len(wire)<=MAX_WIRE or type(rows) is not int or not 0<=rows<=MAX_ROWS:
            raise DiagnosticSelectionUnsupported("native diagnostic wire outside bounded profile")
        inp=ctypes.create_string_buffer(wire)
        capacity=24+8*rows
        out=ctypes.create_string_buffer(capacity)
        work=ctypes.create_string_buffer(41088)
        code=self._checked_default_entry(inp,len(wire),out,capacity,work,41088)
        if code in (0xffffffff,0xfffffffe):
            raise DiagnosticSelectionUnsupported("native diagnostic selector refused its wire")
        if type(code) is not int or not 24<=code<=capacity or (code-24)%8:
            raise ValueError("invalid native diagnostic result extent")
        status,primary,count=struct.unpack_from("<3Q",out,0)
        if code!=24+8*count or count>rows:
            raise ValueError("invalid native diagnostic result count")
        indices=struct.unpack_from("<"+("Q"*count),out,24) if count else ()
        if (status not in (0,1,2) or
                (status!=2 and (primary or count)) or
                (status==2 and not 1<=primary<=rows) or
                any(x>=rows for x in indices) or any(a>=b for a,b in zip(indices,indices[1:]))):
            raise ValueError("invalid native diagnostic result indices")
        return status,primary,indices


def installed_diagnostic_selection(manifest):
    return _installed_json_image(manifest,SOURCE,SCHEMA,NativeDiagnosticSelection)


def locate_selected(error, locations, source_name, manifest):
    """Explicit selection owns every row choice; no ordinary reference retry."""
    if type(manifest) is not str or not manifest:
        raise DiagnosticSelectionUnsupported("native diagnostic selector requires a manifest")
    wire,rows,context=_encode(error,locations)
    status,primary,related=installed_diagnostic_selection(manifest).indices(wire,len(rows))
    if status==0:
        return {}
    if status==1:
        return {"core_location":deepcopy(context)}
    from .hia_source_map import _source_name
    row=rows[primary-1]
    return {"source_name":_source_name(source_name),"line":row["line"],"column":row["column"],
            "span":deepcopy(row),"related":[deepcopy(rows[i]) for i in related],
            "core_location":deepcopy(context)}
