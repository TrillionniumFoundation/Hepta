"""Faster string tokens in the optional single-pass ASCII intake.

Use the stdlib token scanner only after budget checks. An invalid string is
diagnosed with the pinned grammar at that token. Never restart the document.
"""
from contextlib import contextmanager
from json.decoder import scanstring
import re

from pretty_intake_single import eligible, fail, special_end, _STRING, _BLANKS, _DIGITS, _WS

_SURROGATE = re.compile(r"[\ud800-\udfff]")


def diagnose(text, first, size):
    mark = _STRING.search(text, first)
    if mark is None:
        fail("unterminated JSON string")
    special_end(text, mark.start(), size)
    raise AssertionError("stdlib string scanner disagreed with the preflight grammar")


def accelerated(reference):
    scan = scanstring

    def verify(text, *, max_nodes, max_depth):
        if not eligible(text, max_nodes, max_depth):
            return reference(text, max_nodes=max_nodes, max_depth=max_depth)
        frames = []
        field = False
        size = len(text)
        i = nodes = 0
        while True:
            if field:
                if i >= size or text[i] != '"':
                    fail("expected object field name")
                first = i+1
                try:
                    key, i = scan(text, first)
                except ValueError:
                    key = None
                if key is None or (not key.isascii() and _SURROGATE.search(key)):
                    diagnose(text, first, size)
                keys = frames[-1]
                if key in keys:
                    fail("duplicate decoded object key")
                keys.add(key)
                if i >= size or text[i] != ":":
                    if i < size and text[i] in _WS:
                        i = _BLANKS.match(text, i).end()
                    if i >= size or text[i] != ":":
                        fail("expected object colon")
                i += 1
                field = False
            if i >= size:
                fail("missing JSON value")
            c = text[i]
            if c in _WS:
                i = _BLANKS.match(text, i).end()
                if i >= size:
                    fail("missing JSON value")
                c = text[i]
            nodes += 1
            if nodes > max_nodes or len(frames) > max_depth:
                raise OverflowError("HIA JSON exceeds node/depth budget before decoding")
            if c == '"':
                first = i+1
                try:
                    value, i = scan(text, first)
                except ValueError:
                    value = None
                if value is None or (not value.isascii() and _SURROGATE.search(value)):
                    diagnose(text, first, size)
                del value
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

            while frames:
                sep = text[i] if i < size else None
                if sep and sep in _WS:
                    i = _BLANKS.match(text, i).end()
                    sep = text[i] if i < size else None
                container = frames[-1]
                i += 1
                if sep == ",":
                    field = container is not None
                    if field and i < size and text[i] in _WS:
                        i = _BLANKS.match(text, i).end()
                    break
                if container is None:
                    if sep != "]":
                        fail("expected array separator/end")
                elif sep != "}":
                    fail("expected object separator/end")
                frames.pop()
            else:
                if i < size and text[i] in _WS:
                    i = _BLANKS.match(text, i).end()
                if i != size:
                    fail("extra JSON data")
                return None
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
