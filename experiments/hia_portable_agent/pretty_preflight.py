"""An offline optimization of the existing Python JSON preflight's compact ASCII path.

This classifier only confirms syntax and value budgets. All submitted-value decoding,
canonical accounting, detachment and typed Core checks still run. A miss delegates
to the original scanner, including for every format or budget refusal.
"""
from contextlib import contextmanager
import re

_SPECIAL = re.compile(r"[\x00-\x1f\\]")
_DECIMAL = re.compile(r"[1-9][0-9]*")


def confirms(text, max_nodes, max_depth):
    if (type(text) is not str or type(max_nodes) is not int or type(max_depth) is not int
            or not 0 < max_nodes <= 262144 or not 0 <= max_depth <= 64
            or not 0 < len(text) <= 262144 or not text.isascii() or _SPECIAL.search(text)):
        return False
    # One active frame per nonempty container. None means array, a set tracks
    # the exact decoded keys of an object (backslashes were excluded above).
    frames = []
    field = False
    size = len(text)
    i = nodes = 0
    while i < size:
        if field:
            if text[i] != '"':
                return False
            end = text.find('"', i+1)
            if end < 0 or end+2 >= size or text[end+1] != ":":
                return False
            key = text[i+1:end]
            keys = frames[-1]
            if key in keys:
                return False
            keys.add(key)
            i = end+2
            field = False

        # Exactly one value starts here, root at depth zero. Keys cost no node.
        nodes += 1
        if nodes > max_nodes or len(frames) > max_depth:
            return False
        c = text[i]
        if c == '"':
            end = text.find('"', i+1)
            if end < 0:
                return False
            i = end+1
        elif c == "[" or c == "{":
            i += 1
            if i == size:
                return False
            if text[i] == ("]" if c == "[" else "}"):
                i += 1
            else:
                field = c == "{"
                frames.append(set() if field else None)
                continue
        elif c == "t" and text.startswith("true", i):
            i += 4
        elif c == "f" and text.startswith("false", i):
            i += 5
        elif c == "n" and text.startswith("null", i):
            i += 4
        else:
            if c == "-":
                i += 1
                if i == size:
                    return False
            if text[i] == "0":
                i += 1
            else:
                digits = _DECIMAL.match(text, i)
                if digits is None:
                    return False
                i = digits.end()

        # A finished value can close zero or more containing objects/arrays.
        # A comma mandates another element or key. No trailing comma accepted.
        while frames:
            if i == size:
                return False
            sep = text[i]
            i += 1
            keys = frames[-1]
            if sep == ",":
                field = keys is not None
                break
            if sep != ("]" if keys is None else "}"):
                return False
            frames.pop()
        else:
            return i == size
    return False


def accelerated(reference):
    def verify(text, *, max_nodes, max_depth):
        if confirms(text, max_nodes, max_depth):
            return None
        return reference(text, max_nodes=max_nodes, max_depth=max_depth)
    return verify


@contextmanager
def installed():
    """Short-lived change in the single-threaded benchmark process only."""
    from hepta import hia_json_preflight as preflight
    old = preflight._preflight_hia_json_reference
    preflight._preflight_hia_json_reference = accelerated(old)
    try:
        yield
    finally:
        preflight._preflight_hia_json_reference = old
