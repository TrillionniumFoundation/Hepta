"""Advisory preflight selection from the bytes of this request. Single-process experiment only."""
from contextlib import contextmanager
from dataclasses import dataclass
import re

EDGE = 64
WS = b" \t\r\n"
MAX = 262144


@dataclass(frozen=True, slots=True)
class Context:
    action: str
    length: int
    prefix: bytes
    suffix: bytes


@dataclass(frozen=True, slots=True)
class Decision:
    try_compact: bool
    reason: str


def observe(action, raw):
    if type(raw) is not bytes:
        raise TypeError("expected the bytes returned by the bounded reader")
    return Context(action, len(raw), raw[:EDGE], raw[-EDGE:])


def choose(ctx):
    """The decision is a cost hint. It cannot certify JSON or a Core program."""
    if type(ctx) is not Context or type(ctx.action) is not str or ctx.action != "normalize":
        return Decision(False, "action")
    if type(ctx.length) is not int or not 2 <= ctx.length <= MAX:
        return Decision(False, "length")
    n = min(EDGE, ctx.length)
    if any(type(x) is not bytes or len(x) != n for x in (ctx.prefix, ctx.suffix)):
        return Decision(False, "context")
    left, right = ctx.prefix.lstrip(WS), ctx.suffix.rstrip(WS)
    if not left or not right:
        return Decision(False, "wide_margin")
    if left[0] != 123 or right[-1] != 125:
        return Decision(False, "outer_shape")
    if len(left) < 2 or left[1] not in (34, 125):
        return Decision(False, "other_layout")
    return Decision(True, "compact_object")


_SPECIAL = re.compile(r"[\x00-\x1f\\]")
_DECIMAL = re.compile(r"[1-9][0-9]*")


def confirms(text, max_nodes, max_depth):
    if (type(text) is not str or type(max_nodes) is not int or type(max_depth) is not int
            or not 0 < max_nodes <= 262144 or not 0 <= max_depth <= 64
            or not 2 <= len(text) <= MAX or not text.isascii()):
        return False
    # Derive the bounds again from the actual decoder input. A decision alone
    # cannot identify the text or move either delimiter. Only JSON whitespace.
    i, size = 0, len(text)
    while i < size and text[i] in " \r\n\t":
        i += 1
        if i == EDGE:
            return False
    while size > i and text[size-1] in " \r\n\t":
        size -= 1
        if len(text)-size == EDGE:
            return False
    if (size-i < 2 or text[i] != "{" or text[size-1] != "}" or
            _SPECIAL.search(text, i, size)):
        return False
    # One active frame per nonempty container. None means array, a set tracks
    # the exact decoded keys of an object (backslashes were excluded above).
    frames = []
    field = False
    nodes = 0
    while i < size:
        if field:
            if text[i] != '"':
                return False
            end = text.find('"', i+1, size)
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
            end = text.find('"', i+1, size)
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
        elif c == "t" and text.startswith("true", i, size):
            i += 4
        elif c == "f" and text.startswith("false", i, size):
            i += 5
        elif c == "n" and text.startswith("null", i, size):
            i += 4
        else:
            if c == "-":
                i += 1
                if i == size:
                    return False
            if text[i] == "0":
                i += 1
            else:
                digits = _DECIMAL.match(text, i, size)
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


def main():
    import argparse
    import json
    import sys
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("normalize", "import-assembly"))
    opts = cli.parse_args()
    raw = sys.stdin.buffer.read(MAX+1)
    ctx = observe(opts.action, raw)
    hint = choose(ctx)
    print(json.dumps(dict(action=ctx.action, observed_bytes=ctx.length, over_limit=ctx.length > MAX,
                          try_compact=hint.try_compact, reason=hint.reason, authority=False), sort_keys=True))


if __name__ == "__main__":
    main()
