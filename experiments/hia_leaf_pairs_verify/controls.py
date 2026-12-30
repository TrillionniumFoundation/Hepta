"""Negative controls. All changes are in memory and are never executed."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify import Reader, image, inputs, prove, require, tables, verify


def changed(data, pos, value=None):
    raw = bytearray(data)
    raw[pos] = (raw[pos] ^ 1) if value is None else value
    require(raw != data, "ineffective mutation")
    return bytes(raw)


def run(folder):
    source, record, obj, shared = inputs(folder)
    text, base = image(obj, False)
    _, so_base = image(shared, True)
    refused = []

    def reject(label, reason, fn, *args):
        try:
            fn(*args)
        except ValueError as error:
            require(reason in str(error), (label, str(error)))
            refused.append(label)
        else:
            raise ValueError("accepted modified " + label)

    # Exercise the semantic checks before, and independently of, whole-image hashes.
    modified = source.replace(b'quote:u8 = const() {"value":34}', b'quote:u8 = const() {"value":39}')
    reject("source constant", "scalar byte", tables, modified, text)
    for label, pos, value, reason in (
        ("scalar mark", 0x840, 1, "scalar byte"),
        ("wrong class", 0x1040, 1, "pair word"),
        ("class outside table", 0x1040, 255, "pair key range"),
        ("first mark", 0x11040, 1, "pair word"),
        ("second mark", 0x11041, 1, "pair word"),
        ("carry", 0x11042, 4, "pair word"),
        ("upper bits", 0x11047, 128, "pair word"),
    ):
        reject(label, reason, tables, source, changed(text, pos, value))
    for label, pos, value, reason in (
        ("guard condition", 0x2A8, 0x82, "instruction"),
        ("row address", 0x2D3, None, "relative target"),
        ("key address", 0x2DD, None, "relative target"),
        ("word width", 0x2E3, 0xB6, "instruction"),
        ("register", 0x2F4, None, "instruction"),
        ("backedge", 0x395, None, "relative target"),
    ):
        reject(label, reason, Reader(changed(text, pos, value)).decode)
    for label, pos, value, reason in (
        ("wrong subtraction", 0x2C6, 6, "bulk guard counterexample"),
        ("wrong class stride", 0x2EE, 4, "addressing counterexample"),
        ("wrong store", 0x306, 0, "eight-byte footprint"),
        ("wrong mark shift", 0x301, 9, "scalar steps counterexample"),
        ("wrong carry shift", 0x30A, 15, "scalar steps counterexample"),
        ("wrong loop step", 0x38F, 9, "backedge counterexample"),
        ("wrong tail step", 0x4F2, 2, "carry counterexample"),
    ):
        reject(label, reason, prove, Reader(changed(text, pos, value)).decode())
    reloc = bytearray(obj)
    reloc[0x11AA0:0x11AA8] = (0x2E1).to_bytes(8, "little")
    reject("relocation in loop", "relocation intersects", image, bytes(reloc), False)
    reject("linked wrapper call", "call target", image, changed(shared, so_base + 0x7D4), True)
    reject("truncated file", "section bounds", image, obj[:-1], False)
    reject("stale measurement", "measurement identity", verify, source, changed(record, 0), obj, shared)
    reject("different linked loop", "linked code", verify, source, record, obj,
           changed(shared, so_base + 0x2C6))
    reject("same bad table in both", "pair word", verify, source, record,
           changed(obj, base + 0x11047), changed(shared, so_base + 0x11047))
    reject("change outside loop", "whole object", verify, source, record, changed(obj, base), shared)
    print(f"{len(refused)} mutations rejected")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: controls.py EXISTING_DIRECTORY")
    run(Path(sys.argv[1]))
