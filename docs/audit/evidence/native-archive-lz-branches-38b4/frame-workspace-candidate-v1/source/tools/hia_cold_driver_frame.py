"""Guard one complete syscall frame in the native cold qualification driver.

The full original helper remains the fallback. Checking both extents before
the fast path permits its nine word stores to keep their original order even
when the output and work views overlap. A short view must reach the original
helper, including all writes before its first failing byte-store operation.
"""
import ast
from hashlib import sha256


CALL_SHA256 = "f18e0a5f59e7d5fadf3c298878d8d38a0f71f6b3488c17be12541a1d00c8ef94"
PUT_SHA256 = "8b85fc37872b0f9d1e0318bce0e1c9babc4d1f6a8d5a1eead9df507c38af03d7"


def guarded_driver_frame(source):
    """Specialize only the exact current driver call and guarded put pair."""
    nodes = ast.parse(source).body
    selected = {}
    for name, expected in (("call", CALL_SHA256), ("put", PUT_SHA256)):
        matches = [node for node in nodes
                   if isinstance(node, ast.FunctionDef) and node.name == name]
        if len(matches) != 1:
            raise ValueError("cold driver frame requires one original " + name)
        text = ast.get_source_segment(source, matches[0])
        if sha256(text.encode()).hexdigest() != expected:
            raise ValueError("cold driver " + name + " changed or was already specialized")
        selected[name] = text
    original = selected["call"]
    lines = original.splitlines()
    # Scalar arguments were captured on entry. In particular, do not reload
    # arguments from a view after writing another possibly overlapping view.
    ordered = "\n".join("    " + line.replace("put(", "word_store(", 1)
                        for line in lines[1:])
    updated = (lines[0] + "\n"
               "    if length(w) >= 8 and length(o) >= 64:\n" + ordered +
               "\n" + "\n".join(lines[1:]))
    return source.replace(original, updated, 1)
