"""Verify every HIA stream fragment and the original Linux process trace."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
FRAMES = "9b439c24196da23c26345862f08dfd267b7ec5e0b75da52d232f264569dbee5a"
TOOLS = {"frame":"fc71884e91dca2b04a6bcf921a5f014cd3176e0c9a5cd84d3d154039f82b6fce",
         "reader":"5991f1fedfa9c249f2812dcde5be0ac75b6a5c11e2143e86e6a2779c3ea47631",
         "records":"918a9ce4b2201fa618a305a0c7bb58620e78b4fa5c8a549a2c6b1f22da54e135"}
RUNS = dict(frame=390, reader=71, records=71, compiler=3, agent=3, planner=62, writer=256)
SYSTEM = ("cat", "chmod", "cmp", "dd", "dirname", "head", "mkdir", "mv", "od", "sha256sum", "stat",
          "tail", "timeout")


def sha(data):
    return sha256(data).hexdigest()


def need(condition, label):
    if not condition:
        raise ValueError(label)


def observe_trace(trace, tools):
    text = trace.read_text()
    need("connect(" not in text and "execveat(" not in text, "unexpected connection or secondary launch")
    paths = {"./frame":"frame", "../frame":"frame", "../reader":"reader", "../records":"records"}
    for k, exe in zip(("agent", "compiler", "planner", "writer"),
                      ("hia-native", "hia-compiler", "hia-planner", "hia-writer"), strict=True):
        paths[str(tools / exe)] = k
    system = {"/usr/bin/" + name:name for name in SYSTEM}
    system["/bin/bash"] = "bash"
    counts, host, unfinished = Counter(), Counter(), set()
    for line in text.splitlines():
        if "execve(" in line:
            found = re.match(r'^\s*(\d+)\s+execve\("([^"]+)",', line)
            need(found and found[1] not in unfinished, "unparsed execve")
            pid, path = found.groups()
            if path in paths:
                counts[paths[path]] += 1
            else:
                need(path in system, "unrecognized executable")
                host[system[path]] += 1
            if line.endswith("<unfinished ...>"):
                unfinished.add(pid)
            else:
                need(line.endswith("= 0"), "failed execve")
        elif "execve resumed>" in line:
            pid = line.split()[0]
            need(pid in unfinished and line.endswith("= 0"), "unmatched continuation")
            unfinished.remove(pid)
        else:
            need(" --- " in line and "SIGCHLD" in line, "unexpected trace event")
    need(not unfinished and counts == RUNS and host["bash"] == 1 and host["timeout"] == sum(RUNS.values()),
         "process tree")
    return dict(native=dict(counts), host=dict(host), connects=0, other_launches=0, trace_sha256=sha(trace.read_bytes()))


def observe(base, tools, ref):
    work = base.with_name(base.name+".out")
    need(sha(ref.read_bytes()) == FRAMES, "frame reference")
    prior = json.loads(ref.read_bytes())["rows"]
    need(not (base/"out.err").read_bytes() and (base/"out.log").read_text().splitlines() ==
         [f"{i} {name} {row['segments']}" for i, (name, row) in enumerate(prior.items(), 1)] +
         ["HIA_WORKSPACE_STREAM_PASS"], "execution status")
    for k, v in TOOLS.items():
        need(sha((work/k).read_bytes()) == v == sha((work/(k+".again")).read_bytes()), "command " + k)
    sizes = {}
    for name, prev in prior.items():
        path = work/name
        plan = (path/"plan").read_bytes()
        workspace = (path/"workspace.json").read_bytes()
        bodies = (path/"bodies").read_bytes()
        need(sha(plan) == prev["plan"] and sha(workspace) == prev["workspace"], "admission " + name)
        n, groups, parts = struct.unpack_from("<3Q", plan)
        start, count, pos = 0, 0, 0
        while pos < len(bodies):
            size, = struct.unpack_from("<Q", bodies, pos)
            need(2 <= size and pos+8+size <= len(bodies), "bad function record")
            pos += size+8
            count += 1
        need(count == n and parts == 4, "number of functions")
        calls, segments = [], bytearray()
        expected = 0
        offset = 0
        for i in range(prev["segments"]):
            raw = (path/f"frame.{i}").read_bytes()
            reply = (path/f"segment.{i}").read_bytes()
            module, lo, hi, width, version = struct.unpack_from("<4QB", raw, len(plan))
            index = len(plan)+33
            payload = raw[index+width:]
            need(raw.startswith(plan) and raw[index:index+width] == name.encode() and version in (8, 9)
                 and (module, lo) == (expected, start) and lo < hi <= n and reply.startswith(b"\x01")
                 and payload and bodies[offset:offset+len(payload)] == payload, "frame " + name)
            offset += len(payload)
            start = hi
            if start == n:
                need(offset == len(bodies), "short module")
                expected += 1
                start = offset = 0
            calls.append([module, lo, hi, sha(raw), sha(reply[1:]), len(reply)-1])
            segments.extend(reply[1:])
        need(segments == workspace and expected == parts and not offset
             and sha(json.dumps(calls, separators=(",", ":")).encode()) == prev["stream"], "stream " + name)
        sizes[name] = [count, len(bodies), len(workspace), len(calls), sha(bodies)]
    trace = observe_trace(base/"evidence", tools)
    scripts = {k:sha((HERE/k).read_bytes()) for k in ("frame.hepta", "generate.py", "stream.sh",
                                                     "domain.txt", "observe.py")}
    print(json.dumps(dict(trace=trace, rows=sizes, reference=FRAMES, commands=TOOLS, scripts=scripts),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    observe(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
