"""Bounded HIA commands from assembly to workspace. Only transport headers are hosted."""
from hashlib import sha256
from pathlib import Path
import re
import struct
import subprocess

READER = "5991f1fedfa9c249f2812dcde5be0ac75b6a5c11e2143e86e6a2779c3ea47631"
BATCH = "918a9ce4b2201fa618a305a0c7bb58620e78b4fa5c8a549a2c6b1f22da54e135"
PLANNER = "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f"
WRITER = "f50a33c484fe5aaf5580334900dbb5da45da70ef8618a8f78c5cbc29e34fbef9"


def sha(raw):
    return sha256(raw).hexdigest()


def need(test, label):
    if not test:
        raise ValueError(label)


def command(path, digest, data):
    need(isinstance(path, Path) and path.resolve(strict=True) == path
         and sha(path.read_bytes()) == digest and 0 < len(data) <= 1048576, "command identity")
    result = subprocess.run([path], input=data, capture_output=True, timeout=20,
                            cwd=path.parent, env={"PATH": "", "LANG": "C"})
    need(result.returncode == 0 and not result.stderr and 0 < len(result.stdout) <= 1048576
         and sha(path.read_bytes()) == digest, "command failed " + digest)
    return result.stdout


def slices(raw, graph):
    n, groups, parts = struct.unpack_from("<3Q", graph)
    need(4 == parts <= groups <= n <= 256 and len(graph) == 24 + 40*n + n*n, "partition header")
    header = raw[:raw.index(b"\n")+1]
    need(re.fullmatch(rb"hia-asm\.v1 hepta\.hia\.program\.v[89] [a-z][a-z0-9_]{0,63}\n", header),
         "MCP profile")
    pos, body, start = len(header), bytearray(header), 0
    for i in range(n):
        begin, end = struct.unpack_from("<2Q", graph, 32+i*40)
        need(pos <= begin < end <= len(raw) and not raw[pos:begin].strip() and
             raw[begin:end].startswith(b"fn f%d(" % i) and raw[begin:end].endswith(b"\nend\n"),
             "function extent")
        if len(body) + end-begin > 275000:
            need(start < i and len(header) + end-begin <= 275000, "source frame")
            yield start, i, bytes(body)
            body = bytearray(header)
            start = i
        body.extend(raw[begin:end])
        pos = end
    need(not raw[pos:].strip(), "unconsumed input")
    yield start, n, bytes(body)


def produce(raw, namespace, planner, reader, batch, writer):
    need(type(raw) is bytes and 0 < len(raw) < 1048576 and
         re.fullmatch("[a-z][a-z0-9_]{0,47}", namespace), "MCP input")
    plan = command(planner, PLANNER, b"\x04" + raw)
    name = namespace.encode()
    cap = 900000 - len(plan) - 33 - len(name)
    version = int(raw.partition(b"\n")[0].split()[1][-1:])
    first, pending = 0, bytearray()
    frames, sources = [], []
    for start, stop, source in slices(raw, plan):
        parsed = command(reader, READER, source)
        packet = command(batch, BATCH, parsed)
        sources.append([start, stop, sha(source), sha(parsed), sha(packet), len(packet)])
        cursor = 0
        for i in range(start, stop):
            need(cursor+8 <= len(packet), "short record")
            size = struct.unpack_from("<Q", packet, cursor)[0]
            end = cursor + 8 + size
            need(2 <= size <= cap-8 and end <= len(packet), "record extent")
            if len(pending)+8+size > cap:
                need(i > first, "empty writer frame")
                frames.append((first, i, bytes(pending)))
                first = i
                pending.clear()
            pending.extend(packet[cursor:end])
            cursor = end
        need(cursor == len(packet), "unconsumed records")
    frames.append((first, stop, bytes(pending)))
    output, observed = bytearray(), []
    for part in range(4):
        for lo, hi, records in frames:
            msg = plan + struct.pack("<4QB", part, lo, hi, len(name), version) + name + records
            need(len(msg) <= 900000, "writer request")
            reply = command(writer, WRITER, msg)
            need(reply[0] == 1 and len(output)+len(reply)-1 <= 8 << 20, "writer response")
            output.extend(reply[1:])
            observed.append([part, lo, hi, sha(msg), sha(reply[1:]), len(reply)-1])
    return bytes(output), plan, sources, observed
