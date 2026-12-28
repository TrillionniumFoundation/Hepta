"""Independent complete-output oracles and borrowed-buffer controls."""
from collections import Counter
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import struct
import sys

LIMIT = 1048576
STRIDES = {"histogram": LIMIT, "json_marks": 8191}
MASK = (1 << 64) - 1


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def bins(raw):
    counts = Counter(raw)
    return [counts[v] for v in range(256)]


def markers(raw, step):
    # Match each whole quoted string in one token. No forward state machine.
    tokens = re.compile(rb'"(?:[^"\\]++|\\.)*+"|[\[\]{},:]')
    out = bytearray(len(raw))
    states = [0]*((len(raw)+step-1)//step)
    for match in tokens.finditer(raw):
        start, end = match.span()
        if raw[start] == 34:
            out[start], out[end-1] = 1, 2
            for boundary in range((start//step+1)*step, end, step):
                position = boundary
                while raw[position-1] == 92:
                    position -= 1
                states[boundary//step-1] = 1 + ((boundary-position) & 1)
        else:
            out[start] = raw[start]
    require(out.count(1) == out.count(2) and states[-1] == 0, "complete string spans")
    return out, states


def datasets(root, manifest, work):
    files = sorted(manifest)
    documents = [name for name in files if name.endswith(".json")]
    info = {}
    for task, names in (("histogram", files), ("json_marks", documents)):
        step = STRIDES[task]
        path = work / (task + ".in")
        with path.open("xb") as stream:
            for name in names:
                data = (root / name).read_bytes()
                require(digest(data) == manifest[name], "source changed " + name)
                if task == "json_marks":
                    # All selected documents must independently decode.
                    json.loads(data.decode("utf-8"))
                stream.write(data)
        raw = path.read_bytes()
        details = {}
        if task == "histogram":
            groups = [bins(raw[i:i+step]) for i in range(0, len(raw), step)]
            total = [sum(counts) for counts in zip(*groups)]
            require(sum(total) == len(raw), "all bytes accounted for")
            details["totals"] = total
            states = [0]*len(groups)
            expected = b"".join(struct.pack("<256Q", *row) for row in groups)
        else:
            expected, states = markers(raw, step)
            details["symbols"] = {str(k): v for k, v in Counter(expected).items()}
            details["boundary_states"] = {str(k): v for k, v in Counter(states).items()}
        expected += struct.pack("<" + "Q"*len(states), *states)
        (work / (task + ".ref")).write_bytes(expected)
        info[task] = dict(files=len(names), bytes=len(raw), sha256=digest(raw), chunk=step,
                          chunks=len(states), reference_bytes=len(expected),
                          reference_sha256=digest(expected), **details)
        del raw, expected
    return info


def controls(library):
    # Exact ABI status precedence, no write on rejection, unaligned mutable
    # windows, all input bytes, wrapping counts, split quotes and escapes.
    lib = ct.CDLL(str(library))
    total = 0
    for task in STRIDES:
        fn = getattr(lib, task)
        fn.argtypes = ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_uint32
        fn.restype = ct.c_uint64
        p = ct.create_string_buffer(bytes(range(256))*16)
        q = ct.create_string_buffer(b"q"*4096)
        addr = ct.addressof(p)
        for args, expected in (
            ((None, LIMIT+1, q, 1, 0), 1 << 32), ((None, 1, q, 1, 0), 2 << 32),
            ((MASK, 1, q, 1, 0), 3 << 32), ((p, 1, q, LIMIT+1, 0), 1 << 32),
            ((p, 1, None, 1, 0), 2 << 32), ((p, 1, MASK, 1, 0), 3 << 32),
            ((p, 2, addr+1, 2, 0), 4 << 32), ((addr+1, 2, p, 2, 0), 4 << 32),
            ((p, 2, q, 1, 0), 8), ((p, 1, q, 2048 if task == "histogram" else 1, 3), 8),
        ):
            require(fn(*args) == expected and p.raw == bytes(range(256))*16 + b"\0" and
                    q.raw == b"q"*4096 + b"\0", "ABI rejection or mutation")
            total += 1
        if task == "histogram":
            rng = random.Random(917)
            for raw in (b"", bytes(range(256))*3, rng.randbytes(65537), b"\xff"*LIMIT):
                initial = [MASK-i for i in range(256)]
                target = ct.create_string_buffer(b"X" + struct.pack("<256Q", *initial) + b"Y")
                result = fn(raw or None, len(raw), ct.addressof(target)+1, 2048, 0)
                expected = [(v+c) & MASK for v, c in zip(initial, bins(raw))]
                require(result == 0 and target.raw == b"X" + struct.pack("<256Q", *expected) + b"Y\0",
                        "unaligned histogram and wrap")
                total += 1
        else:
            for state in range(3):
                require(fn(None, 0, None, 0, state) == state, "empty carry")
                total += 1
                for byte in range(256):
                    value = bytes([byte])
                    target = ct.create_string_buffer(b"XXX")
                    end = fn(value, 1, ct.addressof(target)+1, 1, state)
                    if state == 2:
                        pair = 0, 1
                    elif state == 1:
                        pair = {34: (2, 0), 92: (0, 2)}.get(byte, (0, 1))
                    elif byte == 34:
                        pair = 1, 1
                    else:
                        pair = (byte if byte in b"{}[]:," else 0), 0
                    require((target.raw[1], end) == pair and target.raw[::2] == b"XX", "transition")
                    total += 1
            raw = json.dumps({"key": ['escaped"[,]', "\\", "%", "汉字"], "n": 2}, ensure_ascii=False).encode()
            for width in range(1, len(raw)+1):
                expected, states = markers(raw, width)
                offset, state = 0, 0
                for next_state in states:
                    part = raw[offset:offset+width]
                    target = ct.create_string_buffer(len(part))
                    state = fn(part, len(part), target, len(part), state)
                    require(target.raw == expected[offset:offset+len(part)] and state == next_state,
                            "split string or escape")
                    offset += len(part)
                    total += 1
    return total


if __name__ == "__main__":
    print(controls(Path(sys.argv[1]).resolve()))
