"""Single traversal of the ASCII JSON preflight grammar for one opt-in context.

This experiment uses the original Python reference outside its domain and
preserves the ordinary decoder, independent budgets and typed admission.
"""
from contextlib import contextmanager
import json
import re

_STRING = re.compile(r'["\\\x00-\x1f]')
_BLANKS = re.compile(r'[ \t\r\n]+')
_DIGITS = re.compile(r'[0-9]+')
_WS = " \t\r\n"
_HEX = "0123456789abcdefABCDEF"


def fail(reason):
    raise ValueError("HIA JSON preflight: "+reason)


def special_end(text, i, size):
    """Enter at an already located control or escape. Return the closing quote."""
    while True:
        if text[i] != "\\":
            fail("unescaped control or isolated Unicode surrogate")
        i += 1
        if i >= size:
            fail("unterminated JSON escape")
        ch = text[i]
        i += 1
        if ch not in '"\\/bfnrt':
            if ch != "u" or i+4 > size:
                fail("invalid JSON escape")
            if any(c not in _HEX for c in text[i:i+4]):
                fail("invalid Unicode escape")
            unit = int(text[i:i+4], 16)
            i += 4
            if 0xd800 <= unit <= 0xdbff:
                if (i+6 > size or text[i:i+2] != "\\u" or
                        any(c not in _HEX for c in text[i+2:i+6]) or
                        not 0xdc00 <= int(text[i+2:i+6], 16) <= 0xdfff):
                    fail("unpaired high Unicode surrogate")
                i += 6
            elif 0xdc00 <= unit <= 0xdfff:
                fail("unpaired low Unicode surrogate")
        boundary = _STRING.search(text, i)
        if boundary is None:
            fail("unterminated JSON string")
        i = boundary.start()
        if text[i] == '"':
            return i


def eligible(text, max_nodes, max_depth):
    return (type(text) is str and type(max_nodes) is int and type(max_depth) is int
            and 0 < max_nodes <= 262144 and 0 <= max_depth <= 64
            and 0 < len(text) <= 262144 and text.isascii())


def accelerated(reference):
    def verify(text, *, max_nodes, max_depth):
        if not eligible(text, max_nodes, max_depth):
            return reference(text, max_nodes=max_nodes, max_depth=max_depth)
        frames = []
        field = False
        size = len(text)
        i = nodes = 0
        while True:
            if i < size and text[i] in _WS:
                i = _BLANKS.match(text, i).end()
            if field:
                if i >= size or text[i] != '"':
                    fail("expected object field name")
                boundary = _STRING.search(text, i+1)
                if boundary is None:
                    fail("unterminated JSON string")
                end = boundary.start()
                if text[end] == '"':
                    key = text[i+1:end]
                else:
                    end = special_end(text, end, size)
                    # Only escaped keys need a decoded spelling for equality.
                    key = json.loads(text[i:end+1])
                keys = frames[-1]
                if key in keys:
                    fail("duplicate decoded object key")
                keys.add(key)
                i = end+1
                if i < size and text[i] in _WS:
                    i = _BLANKS.match(text, i).end()
                if i >= size or text[i] != ":":
                    fail("expected object colon")
                i += 1
                field = False
                if i < size and text[i] in _WS:
                    i = _BLANKS.match(text, i).end()

            if i >= size:
                fail("missing JSON value")
            nodes += 1
            if nodes > max_nodes or len(frames) > max_depth:
                raise OverflowError("HIA JSON exceeds node/depth budget before decoding")
            c = text[i]
            if c == '"':
                boundary = _STRING.search(text, i+1)
                if boundary is None:
                    fail("unterminated JSON string")
                end = boundary.start()
                if text[end] != '"':
                    end = special_end(text, end, size)
                i = end+1
            elif c == "[" or c == "{":
                i += 1
                if i < size and text[i] in _WS:
                    i = _BLANKS.match(text, i).end()
                if i < size and text[i] == ("]" if c == "[" else "}"):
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
                if i >= size or not "0" <= text[i] <= "9":
                    fail("expected JSON integer or literal")
                if text[i] == "0":
                    i += 1
                else:
                    i = _DIGITS.match(text, i).end()

            # A completed value can close any number of containing frames.
            while True:
                if i < size and text[i] in _WS:
                    i = _BLANKS.match(text, i).end()
                if not frames:
                    if i != size:
                        fail("extra JSON data")
                    return None
                container = frames[-1]
                sep = text[i] if i < size else None
                if sep == ",":
                    field = container is not None
                    i += 1
                    break
                if container is None:
                    if sep != "]":
                        fail("expected array separator/end")
                elif sep != "}":
                    fail("expected object separator/end")
                frames.pop()
                i += 1
    return verify


@contextmanager
def installed():
    from hepta import hia_json_preflight as preflight
    old = preflight._preflight_hia_json_reference
    preflight._preflight_hia_json_reference = accelerated(old)
    try:
        yield
    finally:
        preflight._preflight_hia_json_reference = old
