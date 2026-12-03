"""Admitted reference-wire controls for literal-access backend lowering.

These programs intentionally enter a cast or resource without executing the
physically preceding constant.  The expected value is the caller's index, and
the optimized backend must emit the exact original image for each bypass.
"""
import struct


class Wire:
    def __init__(self):
        self.commands = []
        self.functions = [0]

    def add(self, op, *args):
        self.commands.append((op, args))
        return len(self.commands) - 1

    def const(self, slot, value):
        return self.add("plain", 32, slot, value)

    def cast(self, target, source, width=64, typ=11):
        return self.add("plain", 25, target, source, 0, 0, width, 0, typ)

    def load(self, code=24, index=4, result=5):
        return self.add("load", code, index, result)

    def ret(self, slot=6):
        return self.add("return", slot)

    def jump(self, target, slots):
        return self.add("jump", target, slots)

    def branch(self, condition, first, second, slots):
        return self.add("branch", condition, first, second, slots)

    def call(self, function, slots, result=6):
        return self.add("call", function, slots, result)

    def image(self):
        start = 64 + 8 * len(self.functions)
        data_at = start + 64 * len(self.commands)
        data = bytearray()

        def words(values):
            pointer = data_at + len(data)
            data.extend(struct.pack("<" + "Q" * len(values), *values))
            return pointer

        def edge(target, slots):
            record = words((0, 0, 0))
            args = words(slots)
            struct.pack_into('<3Q', data, record - data_at, start + 64 * target, args, len(slots))
            return record

        commands = []
        for op, args in self.commands:
            if op == "plain":
                command = args
            elif op == "load":
                code, index, result = args
                site = words((code, 3, 2, 1))
                inputs = words((0, index))
                outputs = words((result,))
                command = (38, site, inputs, 2, outputs, 1)
            elif op == "store":
                view, index, value = args
                site = words((26, 4, 3, 0))
                inputs = words((view, index, value))
                outputs = words(())
                command = (38, site, inputs, 3, outputs, 0)
            elif op == "return":
                command = (34, words(args), 1)
            elif op == "jump":
                target, slots = args
                command = (36, edge(target, slots))
            elif op == "branch":
                condition, first, second, slots = args
                command = (37, condition, edge(first, slots), edge(second, slots))
            elif op == "call":
                function, slots, result = args
                command = (33, function, words(slots), len(slots), words((result,)), 1)
            else:
                raise ValueError(op)
            commands.append(struct.pack("<8Q", *(tuple(command) + (0,) * (8 - len(command)))))
        end = data_at + len(data)
        header = struct.pack("<8Q", int.from_bytes(b"HIAERW02", "little"), 10, 10, end, 1, 1, 0, 0)
        entries = struct.pack("<" + "Q" * len(self.functions), *(start + 64 * x for x in self.functions))
        return header + entries + b"".join(commands) + data + struct.pack("<Q", 8)


def cases(profile='endian-shift'):
    if profile not in ('endian-shift', 'bulk-word'):
        raise ValueError('unknown constant-access profile')
    rows = []

    def add(name, w, index, *, code=24, fallback=True, trap=False):
        if profile == 'bulk-word':
            if code == 25:
                return  # Big-endian resource is not admitted by the bulk profile.
            if name.startswith("fallthrough-"):
                rows.append({"name": "no-word-store-" + name, "wire": w.image(), "index": index, "code": code,
                             "original_image_required": True, "trap": trap})
            # Select the cached bulk path with an unreachable original store.
            # It has no preceding cast and must retain its original emitter.
            w.const(7, 0); w.const(8, 0); w.add("store", 2, 7, 8)
        rows.append({"name": name, "wire": w.image(), "index": index, "code": code,
                     "original_image_required": fallback, "trap": trap})

    for code in (4, 24, 25):
        w = Wire()
        w.const(3, 7); w.cast(4, 3); w.load(code); w.cast(6, 5, 32, 8); w.ret()
        add("fallthrough-" + str(code), w, 7, code=code, fallback=False)

    w = Wire()
    w.const(3, 2); w.jump(3, (0, 1, 2, 3)); w.const(3, 7)
    w.cast(4, 3); w.load(); w.cast(6, 5, 32, 8); w.ret()
    add("forward-cast-entry", w, 2)

    w = Wire()
    w.const(4, 2); w.jump(4, (0, 1, 2, 4, 4)); w.const(3, 7)
    w.cast(4, 3); w.load(); w.cast(6, 5, 32, 8); w.ret()
    add("forward-resource-entry", w, 2)

    for bit in (0, 1):
        w = Wire()
        w.const(3, 2); w.const(4, 2); w.const(7, bit)
        w.branch(7, 5, 6, (0, 1, 2, 3, 4)); w.const(3, 7)
        w.cast(4, 3); w.load(); w.cast(6, 5, 32, 8); w.ret()
        add("conditional-entry-" + str(bit), w, 2)

    w = Wire()
    w.const(3, 2); w.call(1, (0, 1, 2, 3)); w.ret(); w.const(3, 7)
    w.functions.append(4)
    w.cast(4, 3); w.load(); w.cast(6, 5, 32, 8); w.ret()
    add("function-cast-entry", w, 2)

    w = Wire()
    w.const(4, 2); w.call(1, (0, 1, 2, 4, 4)); w.ret()
    w.const(3, 7); w.cast(4, 3)
    w.functions.append(5)
    w.load(); w.cast(6, 5, 32, 8); w.ret()
    add("function-resource-entry", w, 2)

    w = Wire()
    w.const(3, 2); w.jump(7, (0, 1, 2, 3)); w.const(3, 7)
    w.cast(4, 3); w.load(); w.cast(6, 5, 32, 8); w.ret()
    w.jump(3, (0, 1, 2, 3))
    add("backward-cast-entry", w, 2)

    w = Wire()
    w.const(4, 2); w.jump(7, (0, 1, 2, 4, 4)); w.const(3, 7)
    w.cast(4, 3); w.load(); w.cast(6, 5, 32, 8); w.ret()
    w.jump(4, (0, 1, 2, 4, 4))
    add("backward-resource-entry", w, 2)

    w = Wire()
    w.const(3, 7); w.cast(4, 3, 32, 8); w.load(); w.cast(6, 5, 32, 8); w.ret()
    add("other-cast-width", w, 7)

    w = Wire()
    w.const(3, 2); w.const(7, 7); w.cast(4, 3); w.load(); w.cast(6, 5, 32, 8); w.ret()
    add("other-constant-destination", w, 2)

    w = Wire()
    w.const(7, 2); w.const(3, 7); w.cast(4, 3); w.load(index=7)
    w.cast(6, 5, 32, 8); w.ret()
    add("other-resource-index", w, 2)

    for index in (2147483639, 2147483640, (1 << 64) - 8, (1 << 64) - 1):
        for code in (4, 24, 25):
            w = Wire()
            w.const(3, index); w.cast(4, 3); w.load(code)
            w.cast(6, 5, 32, 8); w.ret()
            add("large-" + str(code) + "-" + str(index), w, index, code=code,
                fallback=index > 2147483639, trap=True)
    return rows


if __name__ == "__main__":
    import hashlib, json
    print(json.dumps([{**{k: v for k, v in row.items() if k != "wire"},
                       "wire_bytes": len(row["wire"]),
                       "wire_sha256": hashlib.sha256(row["wire"]).hexdigest()}
                      for row in cases()], indent=2))
