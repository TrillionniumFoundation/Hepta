"""Generate direct writes for compact lists on the pinned HIA assembly reader."""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from types import FunctionType

HERE = Path(__file__).resolve().parent
SCAN = HERE.parent / "hia_records_scan"
PREVIOUS = HERE.parent / "hia_records_reader"
AUTHOR = "61720da48627fcde807d0ec4e281f35d0e9b8e44dba8875f7165d7876e297185"
FULL = "3ad78cb817bcdc3acf7cafc18ac8db5bb44ac7d7ebebfc6c59e179a9c84dcf3f"

# Every guard before the direct stores is read-only. Failed recognition,
# enabled source marks and short buffers take the whole original path.
LISTS = """
if start <= end and end <= length(s) and load_word(w, 136) != 1:
    cursor = load_word(w, 0)
    n = end - start
    if n == 0 and cursor <= 8388606 and cursor + 2 <= length(o):
        store(o, cursor, 91)
        store(o, cursor + 1, 93)
        store_word(w, 0, cursor + 2)
        store_word(w, 232, 0)
        return 0
    if n > 0 and n <= 258 and cursor <= 8388608:
        first = name_end(s, start, end)
        if typed == 1:
            if first > start and first + 1 < end and byte(s, first) == 58:
                stop = name_end(s, first + 1, end)
                if stop > first + 1 and (stop == end or (stop + 1 == end and byte(s, stop) == 32)):
                    width = stop - start
                    finish = cursor + width + 22
                    if finish <= 8388608 and finish <= length(o):
                        store_word(o, cursor, PREFIX0)
                        store_word(o, cursor + 2, PREFIX1)
                        transfer(o, s, cursor + 10, start, first - start)
                        mid = cursor + 10 + first - start
                        store_word(o, mid, MIDDLE0)
                        store_word(o, mid + 2, MIDDLE1)
                        transfer(o, s, mid + 10, first + 1, stop - first - 1)
                        store(o, finish - 3, 34)
                        store(o, finish - 2, 125)
                        store(o, finish - 1, 93)
                        store_word(w, 0, finish)
                        store_word(w, 232, width)
                        return 0
        else:
            if first == end and cursor + n + 4 <= 8388608 and cursor + n + 4 <= length(o):
                store(o, cursor, 91)
                store(o, cursor + 1, 34)
                transfer(o, s, cursor + 2, start, n)
                store(o, cursor + n + 2, 34)
                store(o, cursor + n + 3, 93)
                store_word(w, 0, cursor + n + 4)
                store_word(w, 232, n)
                return 0
            if first > start and first + 1 < end and byte(s, first) == 44:
                if name_end(s, first + 1, end) == end:
                    finish = cursor + n + 6
                    if finish <= 8388608 and finish <= length(o):
                        store(o, cursor, 91)
                        store(o, cursor + 1, 34)
                        transfer(o, s, cursor + 2, start, first - start)
                        mid = cursor + 2 + first - start
                        store(o, mid, 34)
                        store(o, mid + 1, 44)
                        store(o, mid + 2, 34)
                        transfer(o, s, mid + 3, first + 1, end - first - 1)
                        store(o, finish - 2, 34)
                        store(o, finish - 1, 93)
                        store_word(w, 0, finish)
                        store_word(w, 232, n)
                        return 0
"""

SIZE = """
pos = start
scanning = True
while pos < end and scanning:
    ch = byte(s, pos)
    if ch <= 32 or ch >= 127 or ch == 92 or ch == 45:
        scanning = False
    else:
        pos = pos + 1
if pos == end:
    return pos - start
"""

SPACE = """
while start < end and byte(s, start) < 128:
    ch = byte(s, start)
    if ch != 32 and ch != 9:
        return start
    start = start + 1
"""


def generate(root, mode):
    path = SCAN / "reader.py"
    if sha256(path.read_bytes()).hexdigest() != AUTHOR:
        raise ValueError("unexpected author")
    scan = runpy.run_path(str(path))
    author = scan["generate"]
    full = author(root, PREVIOUS, "full")
    if sha256(full).hexdigest() != FULL:
        raise ValueError("changed comparison reader")
    if mode == "full":
        return full

    def extend(nodes):
        scan["tokens"](nodes)
        if mode in ("lists", "combined"):
            code = LISTS
            for label, text in (("PREFIX", b'[{"name":"'), ("MIDDLE", b'","type":"')):
                if len(text) != 10:
                    raise ValueError("literal")
                for i in (0, 1):
                    value = int.from_bytes(text[2*i:2*i+8], "little")
                    code = code.replace(label + str(i), str(value))
            nodes["list_json"].body[:0] = ast.parse(code).body
        if mode in ("scalar", "combined"):
            nodes["json_size"].body[:0] = ast.parse(SIZE).body
            nodes["space"].body[:0] = ast.parse(SPACE).body

    if mode not in ("lists", "scalar", "combined"):
        raise ValueError("unknown variant")
    variant = FunctionType(author.__code__, dict(author.__globals__, tokens=extend))
    return variant(root, PREVIOUS, "full")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(), sys.argv[2]))
