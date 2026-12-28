"""Serialize old and proposed managed records for the standalone HIA verifier."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess

MAGIC = b"HIAOWN01"
TOOL = "98c87c551dd9fef240c7539383924beafbca2fc03b2ea865b803ec1edbe58e43"
IMAGE = Path(__file__).resolve().with_name("gate")
STATES = ("open", "closing", "closed")
NAMES = ("initialize", "open", "unmanaged", "acquire", "invoke", "complete", "release", "closing", "closed")


def words(*n):
    return struct.pack("<" + "Q" * len(n), *n)


def packed(groups, schema=1):
    head = bytearray(words(schema, *map(len, groups)))
    body = bytearray()
    for rows in groups:
        for state, parent, link, key, receipt in rows:
            head.extend(words(state, parent, link, len(key), len(receipt)))
            body.extend(key)
            body.extend(receipt)
    return bytes(head + body)


def pair(old, new):
    return MAGIC + words(len(old) + 16) + old + new


def projection(data):
    from owner import OWNERS, LEASES, CALLS, encode, validate
    validate(data)
    official = {name: i for i, name in enumerate(data["official"], 1)}
    owners = {r["owner"]: i for i, r in enumerate(data[OWNERS], 1)}
    leases = {(r["owner"], r["request_id"]): i for i, r in enumerate(data[LEASES], 1)}

    def fields(row, keys):
        return encode([row[k] for k in keys.split()]).encode("ascii")

    groups = [[(1, 0, 0, encode(lid).encode("ascii"), b"") for lid in data["official"]], [], [], []]
    for r in data[OWNERS]:
        groups[1].append((STATES.index(r["state"]) + 1, 0, 0, fields(r, "owner binding"), b""))
    for r in data[LEASES]:
        active = r["state"] == "active"
        groups[2].append((1 if active else 2, owners[r["owner"]], official[r["lease_id"]],
                          fields(r, "owner request_id request lease_id lease acquired_ns"),
                          b"" if active else fields(r, "release_result released_ns")))
    for r in data[CALLS]:
        pending = r["state"] == "pending"
        groups[3].append((1 if pending else 2, leases[r["owner"], r["acquire_request_id"]], 0,
                          fields(r, "owner request_id acquire_request_id request started_ns"),
                          b"" if pending else fields(r, "result completed_ns")))
    return packed(groups, int(bool(data["schema"])))


def run(packet):
    if IMAGE.is_symlink() or sha256(IMAGE.read_bytes()).hexdigest() != TOOL:
        raise ValueError("wrong transition tool")
    reply = subprocess.run([str(IMAGE)], input=packet, capture_output=True, timeout=5)
    if reply.stderr:
        raise RuntimeError("unexpected transition diagnostic")
    if reply.returncode == 2 and reply.stdout == b"":
        return 0
    if reply.returncode != 0 or len(reply.stdout) != 8:
        raise RuntimeError(("transition protocol", reply.returncode, len(reply.stdout)))
    opcode, = struct.unpack("<Q", reply.stdout)
    if not 1 <= opcode <= len(NAMES):
        raise RuntimeError("unknown transition")
    return opcode


def guarded_store(base, counts, work):
    from owner import KEY, managed_store
    parent = managed_store(base, counts, work)

    class Store(parent):
        def __init__(self, root):
            super().__init__(root)
            raw = self.db.raw
            commit = raw.journal_complete

            def verify(key, proposed):
                if key == KEY:
                    before = raw.journal_lookup(key)[4]
                    packet = pair(projection(json.loads(before)), projection(json.loads(proposed)))
                    action = run(packet)
                    if not action:
                        raise ValueError("HIA refused owner transition")
                    counts["guard_" + NAMES[action - 1]] += 1
                return commit(key, proposed)
            raw.journal_complete = verify

    return Store
