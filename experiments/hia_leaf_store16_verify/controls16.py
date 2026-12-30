"""Mutate supplied images and model projections in memory, without executing them."""
from dataclasses import replace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify16 import Reader16, check_tables, image16, inputs, prove, prove_store, require, verify16
from controls import changed


def run(folder):
    source, receipt, obj, shared = inputs(folder)
    text, base = image16(obj, False)
    _, linked = image16(shared, True)
    refused = []

    def reject(label, reason, fn, *args):
        try:
            fn(*args)
        except ValueError as exc:
            require(reason in str(exc), (label, str(exc)))
            refused.append(label)
        else:
            raise ValueError("accepted " + label)

    for label, pos, value, message in (
        ("operand prefix", 0x2F6, 0x67, "instruction"),
        ("REX.W", 0x2F7, 0x4F, "instruction"),
        ("byte opcode", 0x318, 0x88, "instruction"),
        ("different source", 0x339, 0x4C, "instruction"),
        ("different index", 0x35A, 0x35, "instruction"),
        ("guard", 0x2A8, 0x82, "instruction"),
        ("row base", 0x2D3, None, "relative target"),
        ("class base", 0x2DD, None, "relative target"),
        ("tail base", 0x384, None, "relative target"),
        ("backedge", 0x369, None, "relative target"),
        ("result register", 0x4DF, None, "instruction"),
    ):
        reject(label, message, Reader16(changed(text, pos, value)).decode)

    for label, pos, value, message in (
        ("negative displacement", 0x2FB, 255, "eight-byte footprint"),
        ("duplicate store", 0x31B, 0, "eight-byte footprint"),
        ("ninth byte", 0x35B, 7, "eight-byte footprint"),
        ("guard bias", 0x2C6, 6, "bulk guard counterexample"),
        ("class stride", 0x2EE, 4, "addressing counterexample"),
        ("carry shift", 0x2FF, 15, "scalar steps counterexample"),
        ("loop step", 0x363, 9, "backedge counterexample"),
        ("tail step", 0x4C6, 2, "carry counterexample"),
    ):
        reject(label, message, prove, Reader16(changed(text, pos, value)).decode())

    # Swapping two whole lanes preserves the footprint but changes the marks.
    swapped = changed(changed(text, 0x2FB, 2), 0x31B, 0)
    reject("wrong order", "scalar steps counterexample", prove, Reader16(swapped).decode())
    loop = Reader16(text).decode()
    for label, bad in (
        ("second byte projection", replace(loop.lanes[0], high_shift=9)),
        ("second byte address", replace(loop.lanes[0], high=0)),
    ):
        reject(label, "word store counterexample", prove_store,
               replace(loop, lanes=(bad,) + loop.lanes[1:]))

    for label, pos, value, message in (
        ("scalar mark", 0x800, 1, "scalar byte"),
        ("class", 0x1000, 255, "pair key range"),
        ("second mark", 0x11001, 1, "pair word"),
        ("carry", 0x11002, 4, "pair word"),
    ):
        reject(label, message, check_tables, source, changed(text, pos, value))
    relocation = bytearray(obj)
    relocation[0x11A60:0x11A68] = (0x2F6).to_bytes(8, "little")
    reject("relocation over store", "relocation intersects", image16, bytes(relocation), False)
    reject("linked call", "call target", image16, changed(shared, linked + 0x7A8), True)
    reject("source", "workload identity", verify16, changed(source, 0), receipt, obj, shared)
    reject("receipt", "measurement identity", verify16, source, changed(receipt, 0), obj, shared)
    reject("linked only", "linked code", verify16, source, receipt, obj, changed(shared, linked + 0x2F6))
    for label, pos, reason in (
        ("both store opcodes", 0x2F8, "instruction"),
        ("both packed entries", 0x11007, "pair word"),
        ("both displacements", 0x35B, "eight-byte footprint"),
    ):
        reject(label, reason, verify16, source, receipt,
               changed(obj, base + pos), changed(shared, linked + pos))
    reject("outside loop", "whole object", verify16, source, receipt, changed(obj, base), shared)
    print(f"{len(refused)} mutations rejected")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: controls16.py EXISTING_DIRECTORY")
    run(Path(sys.argv[1]))
