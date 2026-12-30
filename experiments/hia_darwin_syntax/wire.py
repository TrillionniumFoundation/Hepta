# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Full raw responses including all intermediate Core and native receipts."""
from collections import Counter
from hashlib import sha256
from struct import pack, unpack_from
from agent import compact, need, parse, WIN, X64, MAC


class Capture:
    def __init__(self, native):
        self.native = native
        self.calls = Counter()
        self.hashes = {}
        self.host = None

    def invoke(self, name, wire):
        data = self.native(name, wire)
        if name == "hia-cross" and wire == b"targets":
            self.host = parse(data)["host"]
            need(self.host in (X64, MAC), "expected host")
            # Keep all bytes, including the LF, except the documented host value.
            before = b'"host":'+compact(self.host)
            need(data.count(before) == 1, "host field")
            data = data.replace(before, b'"host":"HOST"')
        self.calls[name] += 1
        stream = self.hashes.setdefault(name, sha256())
        stream.update(pack("<QQ", len(wire), len(data)) + wire + data)
        return data

    def summary(self):
        return dict(calls=self.calls, hashes={k: h.hexdigest() for k, h in self.hashes.items()})


def replay(session, trace, plans, host):
    capture = Capture(session.invoke)
    session.invoke = capture.invoke
    try:
        for method, args, result in trace:
            if result is not None:
                session.call(method, args)
        for line in plans:
            plan = line.encode("ascii")
            header = plan.splitlines(keepends=True)[0]
            obj = session.emit("reg", WIN, plan)
            receipt = session.invoke("wcheck", header+obj)
            need(receipt[64:] == obj and unpack_from("<8s", receipt)[0] == b"HIAOKR01", "COFF")
        need(capture.host == host, "local host declaration")
        return capture.summary()
    finally:
        session.invoke = capture.native
