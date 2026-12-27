"""Additional actual stdio checks. Run with -I -S -B and an external checkout."""
import argparse
import json
from pathlib import Path
import runpy
import signal
import sys

r = runpy.run_path(str(Path(__file__).resolve().with_name("replay.py")))
need, digest, wire = r["need"], r["digest"], r["wire"]


def send(c, *frames):
    c.proc.stdin.write(b"".join(wire(item).encode()+b"\n" for item in frames))
    c.proc.stdin.flush()


def read(c):
    signal.alarm(65)
    try:
        raw = c.proc.stdout.readline(2*1024*1024)
    finally:
        signal.alarm(0)
    need(raw.endswith(b"\n"), "response truncated")
    return json.loads(raw, object_pairs_hook=r["unique"])


def call(n, name, args, **extra):
    return {"id": n, "jsonrpc": "2.0", "method": "tools/call",
            "params": {"name": name, "arguments": args, **extra}}


def check(c):
    c.start()
    ctx = c.call("discover", r["CONTEXT"], {})
    ex = ctx["example"]["arguments"]
    tool = r["EXPAND"]

    def edit(text):
        return {**ex, "source": text, "expected_source_sha256": digest(text)}

    c.call("reject-nul", tool, edit(ex["source"]+"\0"), "E_AUTHORED_SYNTAX")
    c.call("reject-utf8-over-budget", tool, edit("#"+"汉"*11000), "E_SOURCE_SIZE")
    fresh = ex["source"]+("#"+("a"*99)+"\n")*321
    fresh += "#" + "b"*(32767-len(fresh))
    need(len(fresh.encode()) == 32768, "byte budget fixture")
    c.call("reject-expanded-over-budget", tool, edit(fresh), "E_EXPANDED_SIZE")
    c.call("invalid-pin", tool, {**ex, "expected_core_sha256": 0}, -32602)
    c.call("reject-null-input", tool, None, -32602)
    c.call("reject-execution", r["CONTEXT"], {"execute": True}, -32602)
    c.call("reject-object", tool, {**ex, "object_hex": "00"}, -32602)
    c.call("reject-edits", tool, {**ex, "proposal": {}}, -32602)
    c.call("reject-array", tool, [ex], -32602)

    # Send all frames in a single flush before waiting on either worker.
    send(c, call(100, tool, ex), call(101, r["CONTEXT"], {}), call(102, tool, ex))
    group = {item["id"]: item for item in [read(c), read(c), read(c)]}
    need(group[102]["error"]["code"] == -32001 and
         group[100]["result"]["structuredContent"]["result"]["mapping"]["core_sha256"] == r["CORE"]
         and group[101]["result"]["structuredContent"]["result"] == ctx, "worker accounting")

    # The first progress event is emitted after actual isolated admission. A cancel racing
    # an already-committed result must not be silently counted as a passed cancellation.
    send(c, call(103, tool, ex, _meta={"progressToken": "cancel-this"}))
    note = read(c)
    need(note["method"] == "notifications/progress" and
         note["params"]["progressToken"] == "cancel-this", "worker never admitted")
    send(c, {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 103}},
         {"jsonrpc": "2.0", "id": 104, "method": "ping"})
    need(read(c) == {"jsonrpc": "2.0", "id": 104, "result": {}}, "result already committed")
    result = c.call("after-cancel", tool, ex)
    need(result == group[100]["result"]["structuredContent"]["result"], "post-cancel mismatch")
    return {"schema": "hia.context-transport-controls.v1", "hepta": r["HEAD"],
            "negative": c.controls, "capacity_code": -32001,
            "separate_concurrent_calls": 2, "cancel_after_admission": True,
            "post_cancel_expansion_equal": True, "executed": False}


if __name__ == "__main__":
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__, "use -I -S -B")
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--checkout", required=True, type=Path)
    args = parser.parse_args()
    signal.signal(signal.SIGALRM, r["timeout"])
    c = r["Client"](args.checkout)
    try:
        doc = check(c)
    finally:
        c.close()
    print(json.dumps(doc, indent=2, sort_keys=True))
