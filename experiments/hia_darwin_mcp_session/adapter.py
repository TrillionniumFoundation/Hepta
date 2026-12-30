# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Create a new private stdio directory with one exact native command and two Python files."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HOST = "0f3c41a91f39da67f55e7652842a6f409635fe2c45e4f57ba3588bf058f17f28"
HELPER = "addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a"
ADAPTER = "6cfeba222227ac8995c2b102efc025d71a18c0fecb83180f6f2de61762393c70"
NAME = "hia-session"


WIRE = r'''
def material(session, kind, fields, native):
    tag, query, raw, target, profile, plan = fields
    need(0 < len(native) <= LINE, "native rejection")
    if kind == 2:
        value = native.decode("ascii") if query == b"demo" else parse(native)
        return dict(query=query.decode("ascii"), result=value)
    if kind == 3:
        return session.core(raw, native)
    target = target.decode("ascii")
    if kind == 4:
        _, result = text_of(native, target)
        return dict(target=target, profile=profile.decode("ascii"), artifact=result,
                    source_sha256=digest(raw), execution=False)
    need(kind == 5, "kind")
    return session.pair(raw, target, plan, native)


def answer(session, data):
    phase, kind, n, *lengths, offset, size = struct.unpack_from("<11Q", data)
    need(phase <= 2 and kind <= 5 and 88+n <= len(data), "packet")
    if kind < 2:
        need(88+n == len(data) and (kind == 1) == (n == 0), "control")
        return data[88:]
    need(sum(lengths) == n and offset == 88+n and offset+size <= len(data), "fields")
    at, fields = 88, []
    for count in lengths:
        fields.append(data[at:at+count])
        at += count
    try:
        value = material(session, kind, fields, data[offset+size:])
        result = dict(isError=False, content=[dict(type="text", text=compact(value).decode())])
    except CAUGHT:
        result = dict(isError=True, content=[dict(type="text", text=
                      "Request rejected. Check the ABI, source, target, lengths and native tools.")])
    return b'{"id":'+fields[0]+b',"jsonrpc":"2.0","result":'+compact(result)+b'}\n'


def stdio(session, stream, out):
    # Pass the pipe itself to a single native process. It owns framing and the protocol phase.
    tool = pin(session.root, "hia-session", PINS["hia-session"])
    with subprocess.Popen([tool, "--pipes"], stdin=stream, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, cwd=session.root, env={"LC_ALL":"C", "PATH":""}) as p:
        try:
            while True:
                size = p.stdout.read(8)
                if not size:
                    break
                need(len(size) == 8, "packet prefix")
                n, = struct.unpack("<Q", size)
                need(88 <= n <= 2*LINE, "packet length")
                packet = p.stdout.read(n)
                need(len(packet) == n, "truncated packet")
                raw = answer(session, packet)
                if raw:
                    out.write(raw)
                    out.flush()
            need(p.wait(timeout=15) == 0 and p.stderr.read(1) == b"", "session")
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=10)


'''


def checked(path,key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != key:
        raise ValueError(path.name)
    return raw


def source(syntax):
    old = checked(syntax/"agent.py",ADAPTER).decode()
    start = old.index("PINS = {")
    stop = old.index("\nX64, ARM",start)
    pins = {NAME:HOST,"mobile_check.py":HELPER}
    tags = {"hia-cross":b"","frontend":b"@front1\n","mobile-reg":b"@m-reg1\n","wcheck":b"@wcheck\n"}
    spec = "PINS = "+repr(pins)+"\nINPUTS = "+repr(tags)
    changed = old[:start]+spec+old[stop:]
    route = "        tool = pin(self.root, name, PINS[name])"
    if changed.count(route) != 1:
        raise ValueError("native call")
    changed = changed.replace(route,"""        need(name in INPUTS and len(raw) <= 1 << 20, "native request")
        if name == "hia-cross":
            need(not raw.startswith((b"@", b"HIAPIP09")), "reserved command")
        raw = INPUTS[name]+raw
        tool = pin(self.root, "hia-session", PINS["hia-session"])""")
    updates = [
        ('def core(self, raw):\n        data = self.invoke("frontend", raw)',
         'def core(self, raw, data=None):\n        if data is None:\n            data = self.invoke("frontend", raw)'),
        ('def pair(self, source, target, plan):\n        core = self.core(source)',
         'def pair(self, source, target, plan, native=None):\n        core = self.core(source, native)')]
    for prior,after in updates:
        if changed.count(prior) != 1:
            raise ValueError("native handoff")
        changed = changed.replace(prior,after)
    # Keep the one-shot compatibility API. Only --stdio uses the HIA parser.
    start = changed.index("def tool(session, request):")
    stop = changed.index("def main():",start)
    return (changed[:start]+WIRE+changed[stop:]).encode()


def install(host,syntax,helper,out):
    checked(host,HOST)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",host],check=True,timeout=30)
    body = source(syntax)
    mobile = checked(helper,HELPER)
    out.mkdir(mode=0o700)
    shutil.copyfile(host,out/NAME)
    (out/NAME).chmod(0o700)
    checked(out/NAME,HOST)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",out/NAME],check=True,timeout=30)
    (out/"agent.py").write_bytes(body)
    (out/"mobile_check.py").write_bytes(mobile)
    return dict(native=HOST,helper=HELPER,agent=sha256(body).hexdigest())


if __name__ == "__main__":
    print(json.dumps(install(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
