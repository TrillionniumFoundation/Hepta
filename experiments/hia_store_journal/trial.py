"""Independent packet oracle and original sealed Store replay. Run from ROOT."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

from tests.test_hia_agent_store_runtime import text_bindings, command


def digest(b):
    return sha256(b).hexdigest()


def need(ok, what):
    if not ok:
        raise ValueError(what)


def run(binary, packet, code=0, args=()):
    p = subprocess.run([binary, *args], input=packet, capture_output=True,
                       timeout=10, env={"PATH":""})
    need((p.returncode,p.stderr) == (code,b"") and (not code or not p.stdout),
         (binary.name, p.returncode, len(p.stdout)))
    return p.stdout


def frame(mode, fields):
    key, request, tool, response, tick = [s.encode("ascii") for s in fields]
    return (mode.encode("ascii") + struct.pack("<BBQ", len(tool), len(tick), len(response)) +
            key+request+tool+response+tick)


def oracle(cmd, fields):
    key, request, tool, response, tick = fields
    row = (key, request, tool, "completed", response, tick)
    put = text_bindings(b"HIAINS01", row, insert_table=6)
    query = text_bindings(b"HIAQPA01", (key,))
    if cmd == "Q":
        return command(1,27,12,query) + command(2,3)
    return command(1,27,1,put) + command(2,27,12,query) + command(3,2 if cmd=="I" else 3)


def state(folder):
    return {p.name:digest(p.read_bytes()) for p in (folder/"store").iterdir() if p.is_file()}


def controls(binary, fields, samples):
    transcript = []
    def refuse(packet):
        run(binary, packet, 2)
        transcript.append(digest(packet))
    packet = frame("WI",fields)
    for k in (0,1,2,3,4,11,12,139,140,len(packet)-1):
        refuse(packet[:k])
    for i in range(12,140):
        refuse(packet[:i]+b"G"+packet[i+1:])
    for i in (0,1,2,3,4,5,6,7,8,9,10,11,140,144,len(packet)-2,len(packet)-1):
        refuse(packet[:i]+b"\xff"+packet[i+1:])
    refuse(packet+b"!")
    refuse(packet[:1]+b"U"+packet[2:])
    for u in samples:
        n = 140+u[2]+u[3]+struct.unpack_from("<Q",u,4)[0]
        refuse(u[:-1])
        refuse(u+b"!")
        for at in (n,n+8,n+16,n+24,n+32,n+40,n+56,n+64,n+72,len(u)-80,
                   len(u)-72,len(u)-64,len(u)-56,len(u)-48,len(u)-40,len(u)-32,
                   len(u)-24,len(u)-16,len(u)-8):
            refuse(u[:at]+bytes([u[at]^1])+u[at+1:])
        at = u.find(b"HIAROW01",n)
        if at > 0:
            for i in list(range(0,176,8))+[176,239,240,303,304]:
                refusal = bytearray(u)
                refusal[at+i] ^= 1
                refuse(refusal)
        receipt = u.find(b"HIAWTA01",n)
        if receipt > 0:
            for i in (0,8,16,24):
                refuse(u[:receipt+i]+bytes([u[receipt+i]^1])+u[receipt+i+1:])
    # Generated directory entries and complete reads at both admitted extrema.
    for case in (["0"*64,"f"*64,"hia_x","x","0"],
                 ["f"*64,"0"*64,"hia_"+"x"*36,"~"*2048,"9"*19]):
        for cmd in ("Q","I","R"):
            need(run(binary,frame("W"+cmd,case)) == oracle(cmd,case), "boundary frame")
    return dict(refused=len(transcript),accepted=6,
                sha256=digest(json.dumps(transcript,separators=(",",":")).encode()))


def check(binary, release, corpus, out):
    out.mkdir(mode=0o700)
    owner = release/"hia-agent-store"
    args = (out,"store",release)
    counts = Counter()
    messages = []
    records = []
    for member in ("cross_worker", "local_worker"):
        path = corpus/(member+".json")
        need(digest(path.read_bytes()) == {
            "cross_worker":"0f507f64c2addcf5b9fb77a0002be2c3b50783064ce2806115eb19f9024c649d",
            "local_worker":"5ebbba8faba10ae901b1b7820fe093b1559be4df7c5b07ace6a045fe0f00f66b",
        }[member], "SSH report")
        report = json.loads(path.read_bytes())
        need(report["terminal_jobs"] == 28 and len(report["sequence"]) == 29, "inputs")
        ids = {}
        for row in report["sequence"]:
            record = json.dumps(row, sort_keys=True, separators=(",",":"))
            key = row["report_sha256"]
            tick = ids.setdefault(key, str(len(ids)+1))
            records.append((key, digest(record.encode()), row["tool"], record, tick))
    need(len(set(records)) == 56 and len({r[0] for r in records}) == 56, "coverage")
    initial = run(release/"hia-agent-store-init", b"", args=(out,"store"))
    need(initial[:8] == b"HIAWNA01", "init")
    retained = set()
    evidence = out/"observer"
    evidence.mkdir()

    def exchange(cmd, fields, expect, delta=0):
        packet = frame("W"+cmd, fields)
        request = run(binary, packet)
        need(request == oracle(cmd, fields), "request")
        before = state(out)
        reply = run(owner, request, args=args)
        verify = b"V"+packet[1:]+reply
        if expect == 0:
            run(binary, verify, 2)
            verdict = b""
        else:
            verdict = run(binary, verify)
            need(struct.unpack("<3Q",verdict) == (expect,len(retained),len(retained)+delta),
                 (cmd, expect, struct.unpack("<3Q", verdict)))
        label = f"{len(messages):03}"
        (evidence/(label+".request")).write_bytes(request)
        (evidence/(label+".reply")).write_bytes(reply)
        (evidence/(label+".verdict")).write_bytes(verdict)
        after = state(out)
        need((before != after) == bool(delta), "transaction side effect")
        counts[("conflict","insert","duplicate","rollback","found","absent")[expect]] += 1
        messages.append([digest(packet),digest(request),digest(reply),digest(verdict)])
        return packet,verify

    a = records[0]
    _, missing = exchange("Q",a,5)
    _, undone = exchange("R",a,3)
    exchange("Q",a,5)
    saved = []
    for fields in records:
        novel = fields[0] not in retained
        packet, verified = exchange("I",fields,1 if novel else 2,int(novel))
        if len(saved) == 0 or not novel:
            saved.append(verified)
        retained.add(fields[0])
    for fields in sorted(set(records)):
        _, q = exchange("Q",fields,4)
    for i in range(1,5):
        other = list(a)
        other[i] = (None, "0"*64, "hia_verify", "changed", "99")[i]
        need(other != list(a),"altered case")
        exchange("I", other, 0)
        exchange("Q", a, 4)
    need(not (out/"state.sqlite3").exists(), "unwanted database")
    need(counts == dict(insert=56,rollback=1,absent=2,found=60,conflict=4,duplicate=2), "runs")
    print(json.dumps(dict(checks=controls(binary,a,[missing,undone,saved[0],saved[1],q]),
                          client_sha256=digest(binary.read_bytes()),owner_sha256=digest(owner.read_bytes()),
                          counts=dict(counts), frames=len(messages), records=len(retained),
                          transcript_sha256=digest(json.dumps(messages,separators=(",",":")).encode())),
                     sort_keys=True,indent=2))


check(*(Path(x).resolve() for x in sys.argv[1:]))
