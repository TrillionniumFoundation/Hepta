"""Explicit export profile with a final per-file durability traversal.

Every file and directory is fsynced before the first success-receipt byte.
The retained exporter is unchanged. Partial files are not resumable receipts.
"""
from __future__ import annotations
import ast
from hashlib import sha256

PROFILE = "current-source-export-batched-sync-v1"
PARENT_SOURCE = (21392, "7fab4d2fa11517c5b512f2ad400d2739b8850a622980ee5b65ae704772acf28d")
PARENT_HIA = (125601, "62f6644f4dd101bd7269d3b04154e620f4230bb2fce47b37f8912b7ab5759f9b")
CHANGED_FUNCTIONS = ("files", "walk")
EDITS = (
    ("    if phase == 47:\n        return call(o, w, 48, 74, get(w, 1600152), 0, 0, 0, 0, 0, 0)\n",
     "    if phase == 47:\n        return resume(s, o, w, 48)\n"),
    ("            return call(o, w, 1004, 3, get(w, 1600456), 0, 0, 0, 0, 0, 0)\n",
     "            if word_load(s, 8) == 0:\n                return call(o, w, 1009, 74, get(w, 1600456), 0, 0, 0, 0, 0, 0)\n"
     "            return call(o, w, 1004, 3, get(w, 1600456), 0, 0, 0, 0, 0, 0)\n"),
    ("    if phase == 1004:\n        return resume(s, o, w, 1000)\n",
     "    if phase == 1009:\n        return call(o, w, 1004, 3, get(w, 1600456), 0, 0, 0, 0, 0, 0)\n"
     "    if phase == 1004:\n        return resume(s, o, w, 1000)\n"),
)

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def pin(raw):
    return len(raw), sha256(raw).hexdigest()

def functions(source):
    require(type(source) is str, "complete source text required")
    nodes = ast.parse(source).body
    require(len(nodes) == 30 and all(isinstance(node, ast.FunctionDef) for node in nodes),
            "all thirty original functions required")
    values = {node.name: ast.get_source_segment(source, node) for node in nodes}
    require(len(values) == len(nodes), "duplicate source function")
    return values

def parent_source(source):
    require(type(source) is str and pin(source.encode()) == PARENT_SOURCE,
            "complete original exporter source differs")
    values = functions(source)
    require("    if phase == 1009:" not in source
            and "if length(o) != 128 or length(w) != 4194304:" in values["advance"],
            "original state domain or memory bound differs")
    return source

def restore(source):
    functions(source)
    for old, new in reversed(EDITS):
        require(source.count(new) == 1, "whole source inverse edit differs")
        source = source.replace(new, old, 1)
    return parent_source(source)

def transform(source):
    source = parent_source(source)
    original = functions(source)
    result = source
    for old, new in EDITS:
        require(result.count(old) == 1, "complete original durability edge differs")
        result = result.replace(old, new, 1)
    current = functions(result)
    require(list(current) == list(original)
            and tuple(name for name in original if original[name] != current[name]) == CHANGED_FUNCTIONS,
            "unrelated original source changed")
    require(restore(result) == source, "whole original source inverse differs")
    return result
