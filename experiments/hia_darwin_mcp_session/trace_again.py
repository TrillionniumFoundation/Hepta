# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare a single native process against one reviewed command per frame, without the adapter."""
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack_from
import json
import lzma
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from adapter import HOST,checked

OLD = "f4f1009b4b2d4ac52a25144e3806ece5635647a2ea74bb8eb5d8d9b41ed7a9fe"
TRACE = "270c841f122358da3cf495eda93e547358658b0ed82a22ee8360c0a3650ef4c8"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def line(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()+b"\n"


def phrase(method,params,tag):
    return line(dict(jsonrpc="2.0",method=method,id=tag,params=params))


def conduit(exe,data):
    p = subprocess.run([exe,"--pipes"],input=data,capture_output=True,timeout=90)
    need(p.returncode == 0 and not p.stderr,"native session")
    return p.stdout


def old(previous,state,body):
    frame = b"@rpc-v1\n"+bytes([state])+body
    p = subprocess.run([previous],input=frame,capture_output=True,timeout=20)
    need(p.returncode == 0 and not p.stderr and len(p.stdout) >= 88,"old frame")
    return pack("<Q",len(p.stdout))+p.stdout


def interactive(exe,hello,note,ping,start,packet):
    # Hold back the rest of each request until the previous response is fully received.
    import os
    import select
    import time

    with subprocess.Popen([exe,"--pipes"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,bufsize=0) as p:

        def batch(data,reference):
            sent = p.stdin.write(data)
            need(sent == len(data),"short write")
            stop = time.monotonic()+15
            out = bytearray()
            while len(out) < len(reference):
                timeout = max(0,stop-time.monotonic())
                need(select.select([p.stdout],[],[],timeout)[0],"response timeout")
                chunk = os.read(p.stdout.fileno(),len(reference)-len(out))
                need(chunk,"early EOF")
                out.extend(chunk)
            need(out == reference,"incremental reply")

        try:
            batch(hello+note,start)
            for i in range(1,len(ping)):
                batch(ping+ping[:i],packet)
                batch(ping[i:],packet)
            p.stdin.close()
            need(p.wait(timeout=15) == 0 and not p.stdout.read() and not p.stderr.read(),"terminal")
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=10)
    return len(ping)-1


def trace_again(exe,previous,trace):
    checked(exe,HOST)
    checked(previous,OLD)
    for f in (exe,previous):
        subprocess.run(["/usr/bin/codesign","--verify","--strict",f],check=True,timeout=20)
    blob = lzma.decompress(trace.read_bytes())
    need(sha256(blob).hexdigest() == TRACE,"fixture")
    hello = phrase("initialize",{"protocolVersion":"2025-03-26"},1)
    note = line(dict(jsonrpc="2.0",method="notifications/initialized"))
    listing = phrase("tools/list",{},2)
    ping = phrase("ping",{},"原生😀")
    corpus = [phrase("tools/call",dict(name=name,arguments=args),i+3)
              for i,(name,args,_) in enumerate(json.loads(blob)["trace"])]
    # Build independent one-shot responses. Feed exactly each returned phase into its successor.
    inputs = [listing,hello,listing,note,listing,ping]+corpus
    data = b"".join(inputs)
    actual = conduit(exe,data)
    expected,phase,kinds = bytearray(),0,[0]*6
    for index,body in enumerate(inputs):
        item = old(previous,phase,body)
        phase,kind = unpack_from("<QQ",item,8)
        kinds[kind] += 1
        off = len(expected)
        need(actual[off:off+len(item)] == item,("packet",index,kind))
        expected.extend(item)
    need(actual == expected and phase == 2,"transcript")
    # Orders that mix prior success, rejection, a different command and repeated input.
    groups = [corpus[i] for i in (0,1,2,59,60,97,210,307,309,396,401,402,403,408,411)]
    needs = {}
    for i,raw in enumerate(inputs):
        if i >= 4 and (raw in groups or raw == ping):
            needs[raw] = old(previous,2,raw)
    start = old(previous,0,hello)+old(previous,1,note)
    for series in (groups+groups[::-1],groups[::-1]+groups):
        got = conduit(exe,hello+note+b"".join(series))
        need(got == start+b"".join(needs[t] for t in series),"state contamination")
    # Large frames must cross read boundaries, regardless of the host pipe capacity.
    sizes = [65535,65536,65537,131071,131072,131073,262143,262144]
    padded = [b" "*(n-len(ping))+ping for n in sizes]
    got = conduit(exe,hello+note+b"".join(padded))
    need(got == start+len(padded)*needs[ping],"long frames")
    tail = ping[:-1]
    got = conduit(exe,hello+note+ping+tail)
    need(got == start+needs[ping]+old(previous,2,tail),"unfinished final request")
    oversized = b" "*(262145-len(ping))+ping
    need(conduit(exe,hello+note+oversized+ping) == start+old(previous,2,oversized),"terminal limit")
    need(not conduit(exe,b""),"empty input")
    split_points = interactive(exe,hello,note,ping,start,needs[ping])
    for args in (["--pipe"],["--pipes","?"],["--pipes!"],[""]):
        p = subprocess.run([exe,*args],input=ping,capture_output=True,timeout=20)
        need(p.returncode == 64 and not p.stdout and not p.stderr,"argv")
    return dict(native=HOST,previous=OLD,requests=len(corpus),frames=len(inputs),kinds=kinds,
                bytes_in=len(data),bytes_out=len(actual),packets_sha256=sha256(actual).hexdigest(),
                source_sha256=sha256(data).hexdigest(),frame_sizes=sizes,interactive_splits=split_points,empty_eof=True,
                partial_eof=True,terminal_limit=True,interleaved=len(groups)*4,argc_refusals=4,
                application_executions=0)


if __name__ == "__main__":
    print(json.dumps(trace_again(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),
                     sort_keys=True,indent=2))
