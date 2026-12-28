"""Real corpus, arithmetic and malformed inputs. Never execute unverified text."""
import json
from struct import pack, pack_into, unpack_from

from author import INVALID, NO_SPACE, source
from device import Case
from packet import LIMIT, need, pin


EXERCISE = r'''
def transfer(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    mode = byte(s, 0)
    if mode == 1:
        store(o, 0, byte(s, 1))
        return 1
    if mode == 2:
        store_word(o, 0, load_word(s, 1))
        return 8
    if mode == 3:
        store_word(o, 0, 1 << byte(s, 1))
        return 8
    fill_range(o, byte(s, 1), byte(s, 2), byte(s, 3))
    return 16
'''


def program():
    return source(text=EXERCISE, module="native64_checks")


def exercise(batch, image):
    batch(image, [Case("exact-byte", b"\1Q", b"Q", cap=1), Case("exact-word", b"\2abcdefgh", b"abcdefgh", cap=8),
                  Case("shift-63", b"\3?", pack("<Q", 1 << 63), cap=8),
                  Case("fill-last", bytes([4, 12, 4, 42]), b"\xa5"*12+b"****", cap=16),
                  Case("empty-at-end", bytes([4, 16, 0, 42]), b"\xa5"*16, cap=16)])
    for name, src, cap in (("byte-outside", b"\1", 1), ("word-read", b"\2abcdefg", 8),
                           ("word-write", b"\2abcdefgh", 7), ("shift-64", b"\3@", 8),
                           ("fill-overrun", bytes([4, 12, 5, 42]), 16), ("fill-offset", bytes([4, 17, 0, 42]), 16)):
        batch(image, [Case(name, src, cap=cap, trap=True)])


def bad_source(sample):
    rows = {"empty": b"", "truncated": sample[:-3], "schema": sample.replace(b"program.v8", b"program.v7", 1),
            "bad-number": sample.replace(b'"value":5381', b'"value":18446744073709551616', 1),
            "bad-op": sample.replace(b"int.mul.wrap(", b"int.unsupported(", 1),
            "bad-type": sample.replace(b"v0:readbuf", b"v0:unknown", 1),
            "leading-zero": sample.replace(b"fn f0(", b"fn f00(", 1),
            "bad-id": sample.replace(b"fn f1(", b"fn f3(", 1)}
    need(all(v != sample for v in rows.values()), "reader control inputs")
    return [Case("reader-"+k, v, rc=INVALID) for k, v in rows.items()]+[
        Case("reader-short", sample, cap=52, rc=NO_SPACE), Case("reader-work", sample, area=23, rc=NO_SPACE)]


def bad_packets(raw):
    locations = {}
    pos = 40
    while pos < len(raw):
        tag, _, _, _, count = unpack_from("<5Q", raw, pos)
        locations.setdefault(tag, pos)
        pos += 40+8*count
    need(pos == len(raw), "record boundaries")

    def edit(at, value):
        bad = bytearray(raw)
        pack_into("<Q", bad, at, value)
        need(bad != raw, "distinct packet control")
        return bytes(bad)
    rows = {"truncated": raw[:-1], "magic": edit(0, 0), "length": edit(8, 40),
            "count": edit(16, 0), "functions": edit(24, 129), "version": edit(32, 7),
            "entry": edit(48, 2), "arity": edit(56, 4), "opcode": edit(locations[6], 32),
            "call-entry": edit(locations[13]+16, 0), "slot": edit(locations[6]+8, 1984),
            "zero-bits": edit(locations[6]+24, 0), "absent": edit(locations[4]+8, 127),
            "edge-arity": edit(locations[4]+8, 0), "untrusted-count": edit(locations[5]+32, (1 << 64)-1)}
    return [Case("ssa-"+k, v, rc=INVALID) for k, v in rows.items()]+[
        Case("ssa-short", raw, cap=16, rc=NO_SPACE), Case("ssa-work", raw, area=LIMIT-1, rc=NO_SPACE)]


def bytesums(program):
    cases = []
    for i, payload in enumerate((b"", b"\0", b"\xff", bytes(range(256)), program,
                                 bytes(range(256))*4096)):
        value = 5381
        for v in payload:
            value = (value*33 ^ v) & 0xffffffff
        low = bytes([value & 255])
        cases.append(Case("bytesum-"+str(i), payload, low+low+b"\x5a"*7,
                          rc=value, cap=1, area=8, fill=90, full=True))
    return cases


def planner(root, folder):
    records = json.loads((folder/"records.json").read_bytes())
    roles = json.loads((root/"docs/evidence/hia-native-f94386a/roles.json").read_bytes())
    rows = []
    for item in sorted(roles["cases"], key=lambda r: -r["source_bytes"]):
        path = (root/item["path"]).resolve(strict=True)
        need(path.is_relative_to(root), "input path")
        src, record = path.read_bytes(), records[path.stem]
        need(pin(src) == item["source_sha256"] == record["source"] and
             len(src) == item["source_bytes"] == record["bytes"], "planner input")
        n = record["functions"]
        rows.append(Case(path.stem, b"\4"+src, rc=24+40*n+n*n, cap=80000, area=131072, digest=record["native"]))
    need(len(records) == len(rows) == 62 and sum(len(r.src)-1 for r in rows) == 8209909, "planner workload")
    return rows


def cross(batch, image, source, sample, q, pins):
    values = [Case("flat-m3", source, rc=628108, digest=pins["selfhost"]),
              Case("exec-m3", q.profile_source(source, "selfhost_exec"), rc=628650, digest=pins["compiler"]),
              Case("rel-m3", q.profile_source(source, "selfhost_elf"), rc=628688, digest=pins["object"]),
              Case("edit-m3", q.mutate_compiler(source), rc=628108, digest=pins["edited"])]
    values.extend(Case("reject-"+k, src, rc=INVALID) for k, src in q.invalid_sources(sample).items())
    out = batch(image, values)
    inventory = q.inspect_selfhost_object(out["rel-m3"])
    need(inventory["text_sha256"] == pins["selfhost"] and out["rel-m3"][64:64+628108] == out["flat-m3"],
         "compiler ET_REL complete text")
    return inventory
