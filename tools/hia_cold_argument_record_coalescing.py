"""Independent full-argument journal profile for the private cold driver.

The predecessor's complete author and its 1..32-byte profile remain unchanged.
Only the existing journal coalescing threshold changes, from 32 to 1024. The
node admission already limits arguments to 128 u64 values, so every nonempty
argument-only body fits. Payload records keep their exact old transitions.

62064..63088 is temporary scratch. The complete guarded driver has a 4 MiB
workspace; its next live archive buffer starts at 65537. archive_memory copies
the record to 700000 before encoding, and every encode/decode/whole-byte and
physical back-reference check is retained. A later result header at 62064 is
read only after this archive finishes. No execution or result is cached.
"""
from __future__ import annotations

import ast
from hashlib import sha256


PROFILE = "current-full-argument-journal-v1"
PARENT_SOURCE = (70608, "a055d27ad4652c8a8941be31b8b8e7a9204b0e07576c7a5ba6b80fc1a1b561fc")
PARENT_JOURNAL = "191020563446fe4bb04d56f8e458f7741fbd1e769c47cc3d818e788278ba3831"
BEFORE = "journal_body_size <= 32:"
AFTER = "journal_body_size <= 1024:"
FUNCTION_COUNT = 74
SCRATCH_START, SCRATCH_END, NEXT_ARCHIVE_BUFFER = 62064, 63088, 65537


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def functions(source):
    require(type(source) is str, "complete author text required")
    tree = ast.parse(source)
    require(all(isinstance(node, ast.FunctionDef) for node in tree.body),
            "complete private author must contain only functions")
    result = {node.name: ast.get_source_segment(source, node) for node in tree.body}
    require(len(result) == len(tree.body) == FUNCTION_COUNT,
            "complete original function inventory differs")
    return result


def parent_source(source):
    require(type(source) is str and pin(source.encode()) == PARENT_SOURCE,
            "complete current 32-byte journal author differs")
    items = functions(source)
    require(sha256(items["journal"].encode()).hexdigest() == PARENT_JOURNAL
            and items["journal"].count(BEFORE) == 1 and AFTER not in source,
            "exact predecessor journal threshold differs")
    require("if op == 0 or op > 17 or n > 128 or (size > 1048576):" in items["node"],
            "original 128-argument admission differs")
    require("if length(o) != 128 or length(w) != 4194304:" in items["advance"],
            "complete original workspace guard differs")
    require("count = minimum(16384, remaining)" in items["archive_count"],
            "original archive chunk bound differs")
    require(SCRATCH_START + 128 * 8 == SCRATCH_END < NEXT_ARCHIVE_BUFFER,
            "complete argument scratch span overlaps archive buffer")
    return source


def restore(source):
    items = functions(source)
    journal = items["journal"]
    require(journal.count(AFTER) == 1 and BEFORE not in source
            and source.count(journal) == 1,
            "exact complete argument-journal inverse differs")
    result = source.replace(journal, journal.replace(AFTER, BEFORE, 1), 1)
    return parent_source(result)


def transform(source):
    source = parent_source(source)
    items = functions(source)
    journal = items["journal"]
    require(source.count(journal) == 1, "journal author occurrence differs")
    result = source.replace(journal, journal.replace(BEFORE, AFTER, 1), 1)
    require(restore(result) == source, "whole predecessor author inverse differs")
    current = functions(result)
    require(list(items) == list(current)
            and [name for name in items if items[name] != current[name]] == ["journal"],
            "an unrelated original function changed")
    return result
