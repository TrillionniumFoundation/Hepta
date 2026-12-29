# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check native HIA demand masks and physical links against a separate Core worklist."""
from collections import defaultdict, deque
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rename import LIMIT, digest, invoke, pinned, require

IMAGE = "fc04d9509303bbdfa6162c3675b0d7c8719afbde7068797503c6bb6ccdcfd793"
SOURCE = "12f3dd7f565496f91ecf9b389ccf7eb25839a07a4960a154e355db7db2fe478a"
MAGIC = b"HIASLC1\n"
ROOT = -1
ROLES = {3: "function", 4: "block", 11: "formal", 12: "block_parameter", 13: "result",
         14: "arg", 15: "return", 16: "jump", 17: "then", 18: "else", 19: "condition",
         20: "callee", 21: "jump_target", 22: "then_target", 23: "else_target", 24: "contract"}


class Graph:
    """Record structural identities once. Each query starts a fresh least closure."""

    def __init__(self, raw, program, locations):
        self.raw = raw
        self.program = program
        self.core = core = program.as_dict()
        self.functions = {fn["name"]: fn for fn in core["functions"]}
        self.nodes = {n["path"]: n for n in locations["nodes"]}
        self.index, self.roles, self.defs, self.params, self.ops = {}, {}, {}, {}, {}
        self.pred, self.returns = defaultdict(list), defaultdict(list)
        self.fn_path = {}
        self.types = {}
        self.symbols = {}
        for fi, fn in enumerate(core["functions"]):
            name = fn["name"]
            fp = f"/functions/{fi}"
            self.fn_path[name] = fp
            self.add(fp, 3, fp)
            for j, param in enumerate(fn["params"]):
                path = f"{fp}/params/{j}"
                self.define(path, name, param, 11, j)
                self.params[path] = j
            for j, loan in enumerate(fn.get("return_loans", ())):
                if loan is not None:
                    self.use(f"{fp}/return_loans/{j}", name, loan, 24, j)
            for bi, block in enumerate(fn["blocks"]):
                label = block["id"]
                bp = f"{fp}/blocks/{bi}"
                self.symbols[name, label] = bp
                self.add(bp, 4, bp)
                for j, param in enumerate(block["params"]):
                    path = f"{bp}/params/{j}"
                    if label == fn["entry"]:
                        if self.nodes[path]["kind"] == "expanded_value_definition":
                            continue
                        self.use(path, name, param["name"], 12, j)
                    else:
                        self.define(path, name, param, 12, j)
                        self.params[path] = (name, label, j)
                for oi, op in enumerate(block["ops"]):
                    path = f"{bp}/ops/{oi}"
                    self.ops[path] = op
                    for j, value in enumerate(op["out"]):
                        self.define(f"{path}/out/{j}", name, value, 13, j)
                    for j, value in enumerate(op["args"]):
                        self.use(f"{path}/args/{j}", name, value, 14, j)
                    if op["op"] == "call":
                        self.add(path + "/attrs/function", 20, ("fn", op["attrs"]["function"]))
                tp, term = bp + "/term", block["term"]
                if term["op"] == "ret":
                    for j, value in enumerate(term["values"]):
                        path = f"{tp}/values/{j}"
                        self.use(path, name, value, 15, j)
                        self.returns[name, j].append(path)
                elif term["op"] == "branch":
                    self.use(tp + "/cond", name, term["cond"], 19)
                    for arm, role in (("then", 17), ("else", 18)):
                        self.edge(name, tp + "/" + arm, term[arm], role)
                elif term["op"] == "jump":
                    self.edge(name, tp, term, 16)
                else:
                    require(term["op"] == "trap", "terminator")
        require(len(self.index) <= 61438, "slice position budget")
        self.links = {}
        descriptors = []
        for path, (role, slot, target) in self.roles.items():
            if role == 20:
                target = self.fn_path[target[1]]
            elif 21 <= role <= 23:
                target = self.symbols[target]
            self.links[path] = target
            n = self.nodes[path]
            a, b = n["byte_start"], n["byte_end"]
            if role in (3, 4):
                match = re.match(rb"(?:fn|block)\s+([_A-Za-z][_A-Za-z0-9]*)\(", raw[a:b])
                name = n["function" if role == 3 else "block"]
                require(match and match[1].decode("ascii") == name, "label spelling")
                a, b = a + match.start(1), a + match.end(1)
            if role in (13, 15):
                require(slot < 63, "summary slot limit")
            descriptors.append(a | ((b-a) << 20) | (role << 30) | (slot << 35) |
                               (self.index[target] << 43))
        self.layout = struct.Struct("<" + str(len(descriptors)) + "Q")
        self.positions = self.layout.pack(*descriptors)

    def add(self, path, role, target, slot=0):
        require(path in self.nodes and path not in self.index, "source path")
        self.index[path] = len(self.index) + 1
        self.roles[path] = (role, slot, target)

    def define(self, path, fn, value, role, slot):
        name = value["name"]
        require((fn, name) not in self.defs and self.nodes[path]["value"] == name, "definition")
        self.defs[fn, name] = path
        self.types[path] = value["type"]
        self.add(path, role, path, slot)

    def use(self, path, fn, name, role, slot=0):
        require(self.nodes[path]["value"] == name, "operand")
        self.add(path, role, self.defs[fn, name], slot)

    def edge(self, fn, base, edge, role):
        key = fn, edge["target"]
        self.add(base + "/target", role+5, key)
        for slot, actual in enumerate(edge["args"]):
            path = f"{base}/args/{slot}"
            self.use(path, fn, actual, role, slot)
            self.pred[fn, edge["target"], slot].append(path)


class Closure:
    """Queue data facts and notify only callers of the demanded return slot."""

    def __init__(self, graph, function, name):
        self.graph = g = graph
        self.function, self.name = function, name
        self.root = g.defs[function, name]
        self.masks = defaultdict(int)
        self.queue = deque()
        self.subscribers = defaultdict(list)
        self.formals = defaultdict(set)
        self.edges = []
        self.mark(self.root, ROOT)
        while self.queue:
            context, path = self.queue.popleft()
            self.expand(context, path)

    def mark(self, path, context):
        bit = 1 << (context + 1)
        if not self.masks[path] & bit:
            self.masks[path] |= bit
            if path in self.graph.types:
                self.queue.append((context, path))

    def need(self, consumer, source_ctx, path, target_ctx, reason, formal=None):
        target = self.graph.links[path]
        self.mark(path, target_ctx)
        self.mark(target, target_ctx)
        self.edges.append((consumer, source_ctx, path, target, target_ctx, reason, formal))

    def actual(self, ticket, formal):
        op, consumer, ctx = ticket
        j = self.graph.params[formal]
        self.need(consumer, ctx, f"{op}/args/{j}", ctx, "call_argument", formal)

    def expand(self, ctx, path):
        g = self.graph
        role, slot, _ = g.roles[path]
        if role == 11:
            if ctx != ROOT:
                key = g.nodes[path]["function"], ctx
                self.formals[key].add(path)
                for ticket in self.subscribers[key]:
                    self.actual(ticket, path)
        elif role == 12:
            for incoming in g.pred[g.params[path]]:
                self.need(path, ctx, incoming, ctx, "incoming")
        else:
            require(role == 13, "unexpected live declaration")
            op_path = path.rsplit("/out/", 1)[0]
            op = g.ops[op_path]
            if op["op"] != "call":
                for j in range(len(op["args"])):
                    self.need(path, ctx, f"{op_path}/args/{j}", ctx, "operand")
                return
            key = callee, index = op["attrs"]["function"], slot
            self.mark(op_path + "/attrs/function", ctx)
            self.mark(g.fn_path[callee], index)
            ticket = op_path, path, ctx
            self.subscribers[key].append(ticket)
            for returned in g.returns[key]:
                self.need(path, ctx, returned, index, "call_return")
            for formal in sorted(self.formals[key]):
                self.actual(ticket, formal)

    def encode(self):
        g = self.graph
        return MAGIC + g.layout.pack(*(self.masks.get(p, 0) for p in g.index)) + g.positions

    def verify(self, tool):
        pinned(tool, IMAGE)
        packet = f"slice {self.function} {self.name}\n".encode("ascii") + self.graph.raw
        require(len(packet) <= LIMIT, "slice byte limit")
        observed = invoke(tool, packet)
        expected = self.encode()
        if expected != observed:
            require(len(expected) == len(observed) and observed.startswith(MAGIC), "slice envelope")
            for label, offset in (("link", 8+self.graph.layout.size), ("mask", 8)):
                for path, idx in self.graph.index.items():
                    pos = offset + (idx-1)*8
                    a, b = (struct.unpack_from("<Q", data, pos)[0] for data in (expected, observed))
                    require(a == b, f"{label} mismatch on {path} at {idx}: expected {a}, observed {b}")
            raise ValueError("slice mismatch")
        return digest(observed)
