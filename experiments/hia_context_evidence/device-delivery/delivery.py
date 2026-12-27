"""Offline, non-executing delivery of pinned weighted objects only.

The caller supplies a trusted platform profile, independent root pin, local
clock and private local state. A packet cannot select any of these.
"""
from base64 import b64decode, b64encode
from binascii import Error as Base64Error
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct
import time
from zipfile import ZipFile

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
ZIP = "a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7"
SIX = "5d38fa7b78fbbb9869ac4035d3773f6045b96738b8c583f8b3ba492aa45c09a4"
CHANNEL = "hia-weighted-offline-object-review-v1"
MAX_PACKET = 32768
MAX_PACKAGE = 16384
LIMIT = 16
ANDROID = "aarch64-linux-android"
# Exact compatibility labels, with a minimum OS major only where LC_BUILD_VERSION supplies one.
PLATFORMS = {
    "x86_64-unknown-linux-gnu": ("linux", "x86_64", "sysv-amd64-gnu", "ELF64", None),
    "aarch64-unknown-linux-gnu": ("linux", "aarch64", "aapcs64-gnu", "ELF64", None),
    ANDROID: ("android", "aarch64", "arm64-v8a", "ELF64", None),
    "arm64-apple-macos13": ("macos", "aarch64", "apple-arm64", "MACHO64", 13),
    "arm64-apple-ios16": ("ios-device", "aarch64", "apple-arm64", "MACHO64", 16),
    "x86_64-pc-windows-msvc": ("windows", "x86_64", "ms-x64", "COFF", None),
}


class Refused(ValueError):
    pass


def require(condition, code):
    if not condition:
        raise Refused(code)


def sha(raw):
    return sha256(raw).hexdigest()


def wire(record):
    return json.dumps(record, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def parse(raw):
    # Canonical round-trip also disallows duplicate names, suffixes, noncanonical
    # escaping and ambiguous whitespace. Only unsigned integers may be numbers.
    def number(text):
        require(text.isdigit() and len(text) <= 19, "number")
        return int(text)

    def reject(_):
        raise Refused("number")

    require(type(raw) is bytes and 0 < len(raw) <= MAX_PACKET, "size")
    try:
        value = json.loads(raw.decode("ascii"), parse_int=number, parse_float=reject,
                           parse_constant=reject)
        require(wire(value) == raw, "noncanonical")
    except Refused:
        raise
    except (ValueError, RecursionError) as exc:
        raise Refused("json") from exc
    return value


def keys(obj, *names):
    require(type(obj) is dict and set(obj) == set(names), "fields")


def number(value):
    require(type(value) is int and 0 <= value < (1 << 63), "number")
    return value


def hex_bytes(text, length):
    require(type(text) is str and len(text) == length*2
            and re.fullmatch("[0-9a-f]+", text), "hex")
    return bytes.fromhex(text)


def platform(target):
    os_name, cpu, abi, fmt, floor = PLATFORMS[target]
    return dict(os=os_name, cpu=cpu, abi=abi, bits=64, endian="little", format=fmt,
                minimum_os_major=floor)


def choose(device):
    """Only out-of-band local configuration selects the target."""
    keys(device, "os", "cpu", "abi", "bits", "endian", "format", "os_major")
    for target in PLATFORMS:
        row = platform(target)
        floor = row.pop("minimum_os_major")
        if all(wire(row[k]) == wire(device[k]) for k in row):
            major = device["os_major"]
            require(major is None or type(major) is int and 1 <= major <= 65535, "os_version")
            require(floor is None or major is not None and major >= floor, "os_version")
            return target
    raise Refused("platform")


def assets():
    folder = Path(__file__).resolve().parent.parent/"six-targets"
    if not folder.is_dir():
        folder = folder.parent/"release-evidence"/"six-targets"
    inputs = {}
    for name, pin in [("weighted-five.zip", ZIP), ("six.json", SIX)]:
        with (folder/name).open("rb") as handle:
            raw = handle.read(MAX_PACKET+1)
        require(len(raw) <= MAX_PACKET and sha(raw) == pin, "asset")
        inputs[name] = raw
    evidence = json.loads(inputs["six.json"])
    require(set(evidence["targets"]) == set(PLATFORMS)
            and evidence["five_bundle_sha256"] == ZIP, "inventory")
    with ZipFile(BytesIO(inputs["weighted-five.zip"])) as z:
        source, core = z.read("source.hepta"), z.read("program.core.hepta")
        require(sha(source) == SOURCE and sha(core) == CORE, "core")
        objects = {}
        for target, row in evidence["targets"].items():
            data = bytes.fromhex(row["object_hex"]) if "object_hex" in row else z.read(target+".o")
            profile = platform(target)
            require(len(data) == row["bytes"] and sha(data) == row["sha256"]
                    and profile["format"] == row["format"], "object")
            if row["format"] == "ELF64":
                machine = 62 if profile["cpu"] == "x86_64" else 183
                require(data[:6] == b"\x7fELF\x02\x01" and
                        struct.unpack_from("<HH", data, 16) == (1, machine), "elf")
            elif row["format"] == "COFF":
                require(struct.unpack_from("<H", data)[0] == 0x8664, "coff")
            else:
                require(struct.unpack_from("<4I", data) == (0xfeedfacf, 0x100000c, 0, 1), "mach")
                pos, builds = 32, []
                for _ in range(struct.unpack_from("<I", data, 16)[0]):
                    kind, size = struct.unpack_from("<II", data, pos)
                    if kind == 50:
                        builds.append(struct.unpack_from("<II", data, pos+8))
                    pos += size
                require(builds == [(2 if profile["os"] == "ios-device" else 1,
                                    profile["minimum_os_major"] << 16)], "apple_platform")
            objects[target] = data
    return dict(objects=objects, source=source, core=core)


def members(pinned, target, version):
    require(type(version) is int and 1 <= version <= 3, "version")
    release = dict(channel=CHANNEL, target=target, platform=platform(target), version=version,
                   source_sha256=SOURCE, core_sha256=CORE, export="weighted", execute=False)
    data = {"release.json": wire(release), "source.hepta": pinned["source"],
            target+".o": pinned["objects"][target]}
    if version >= 2:
        data["program.core.hepta"] = pinned["core"]
    if version >= 3:
        data["provenance.json"] = wire(dict(five_zip_sha256=ZIP, six_json_sha256=SIX))
    return data


def pack(data):
    """Canonical, narrower subset of HIAREL01. There are no executable entries."""
    require(1 <= len(data) <= 256, "entry_count")
    result = bytearray(struct.pack("<8sQQ", b"HIAREL01", len(data), 0))
    for name, payload in sorted(data.items()):
        require(re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_.-]{0,126}", name), "filename")
        result += struct.pack("<QQQ", len(name), 0o400, len(payload))+name.encode("ascii")+payload
    require(len(result) <= MAX_PACKAGE, "package_size")
    return bytes(result)


def inventory(data):
    return [dict(name=k, sha256=sha(v), bytes=len(v), mode=0o400) for k,v in sorted(data.items())]


def claims(target, version, data, raw, issued, expires):
    return dict(schema="release.v1", channel=CHANNEL, target=target, version=version,
                issued=issued, expires=expires, files=inventory(data),
                platform=platform(target), package_bytes=len(raw), package_sha256=sha(raw))


def signed_bytes(role, body):
    return b"hia-weighted-offline-v1\0"+role.encode("ascii")+b"\0"+wire(body)


class Trust:
    """An operator pins the whole offline role map, outside any delivery packet."""
    def __init__(self, raw, pin):
        require(sha(raw) == pin, "root_pin")
        doc = parse(raw)
        keys(doc, "schema", "channel", "algorithm", "roles", "issued", "expires")
        require((doc["schema"],doc["channel"], doc["algorithm"]) ==
                ("root.v1", CHANNEL, "Ed25519"), "root_scope")
        roles = doc["roles"]
        keys(roles, "release", "rollback")
        require(roles["release"] != roles["rollback"], "role_separation")
        self.keys = {role: Ed25519PublicKey.from_public_bytes(hex_bytes(value,32))
                     for role,value in roles.items()}
        self.pin = pin
        self.start, self.end = number(doc["issued"]), number(doc["expires"])
        require(0 < self.end-self.start <= 30*86400, "root_time")

    def valid(self, now):
        require(self.start <= number(now) < self.end, "root_time")

    def check(self, signed, role, now):
        self.valid(now)
        keys(signed, "role", "body", "signature")
        require(role == signed["role"], "role")
        body = signed["body"]
        require(type(body) is dict, "fields")
        try:
            self.keys[role].verify(hex_bytes(signed["signature"], 64), signed_bytes(role, body))
        except InvalidSignature as exc:
            raise Refused("signature") from exc
        require(body.get("schema") == role+".v1" and body.get("channel") == CHANNEL, "scope")
        start, end = number(body.get("issued")), number(body.get("expires"))
        ttl = 86400 if role == "release" else 300
        require(self.start <= start <= now < end <= self.end and end-start <= ttl, role+"_time")
        return body


@dataclass(frozen=True)
class Artifact:
    version: int
    digest: str
    raw: bytes


def receive(pinned, trust, target, packet, now):
    envelope = parse(packet)
    keys(envelope, "signed", "package")
    claim = trust.check(envelope["signed"], "release", now)
    require(claim.get("target") == target, "target")
    version = number(claim.get("version"))
    data = members(pinned, target, version)
    encoded = envelope["package"]
    require(type(encoded) is str, "encoding")
    try:
        raw = b64decode(encoded, validate=True)
    except (ValueError, Base64Error) as exc:
        raise Refused("encoding") from exc
    require(b64encode(raw).decode() == encoded and len(raw) <= MAX_PACKAGE, "encoding")
    # Check every byte against a fresh local reconstruction. No path from the
    # incoming archive is ever interpreted, extracted or dispatched.
    require(sha(raw) == claim.get("package_sha256"), "package_digest")
    require(raw == pack(data), "package_bytes")
    expected = claims(target, version, data, raw, claim["issued"], claim["expires"])
    require(wire(claim) == wire(expected), "file_inventory")
    return Artifact(version, sha(raw), raw)


def selection(sequence, action, current, previous):
    """Exactly 192 bytes as in HIASEL01, with an additional local anti-downgrade policy."""
    require(action in ("activate","rollback") and 1 <= sequence <= LIMIT, "transition")
    fields = struct.pack("<8sQQQ", b"HIASEL01", sequence, 1 if action=="activate" else 2, 0)
    fields += current.encode("ascii") + (previous.encode("ascii") if previous else bytes(64))
    require(len(fields) == 160, "selection")
    return fields + sha256(fields).digest()


@dataclass(frozen=True)
class State:
    sequence: int = 0
    current: Artifact = None
    previous: Artifact = None
    highest: int = 0
    last_time: int = 0
    record: bytes = b""

    def cursor(self):
        return self.sequence, self.current.digest if self.current else None

    def summary(self):
        return dict(sequence=self.sequence, current=self.cursor()[1],
                    current_version=self.current.version if self.current else None,
                    previous=self.previous.digest if self.previous else None,
                    highest_version=self.highest, selection_sha256=sha(self.record) if self.record else None)


def permission(target, old, item, issued, expires):
    return dict(schema="rollback.v1", channel=CHANNEL, target=target,
                expected_sequence=old.sequence, from_sha256=old.current.digest,
                from_version=old.current.version, to_sha256=item.digest, to_version=item.version,
                issued=issued, expires=expires)


def advance(trust, pinned, target, old, action, packet, permit, now):
    require(number(now) >= old.last_time, "clock_backwards")
    require(old.sequence < LIMIT, "limit")
    require(action in ("activate","rollback"), "action")
    item = receive(pinned, trust, target, packet, now)
    if action == "activate":
        require(permit is None, "unexpected_permit")
        require(item.version > old.highest, "version_floor")
    else:
        require(permit is not None, "permit_required")
        require(item == old.previous and item.version < old.current.version, "previous_only")
        auth = trust.check(parse(permit), "rollback", now)
        expected = permission(target, old, item, auth["issued"], auth["expires"])
        require(wire(auth) == wire(expected), "permit_subject")
    raw = selection(old.sequence+1, action, item.digest, old.cursor()[1])
    return State(old.sequence+1, item, old.current, max(item.version,old.highest), now, raw)


class Receiver:
    """Local append-only review store. SQLite is a trusted local assumption.

    Bootstrapping and reopening are deliberately separate. An absent, damaged,
    or mismatched store is never reinitialized by a receive operation.
    """
    def __init__(self, db, root, root_pin, device, *, provision=False, clock=time.time):
        self.target, self.trust, self.clock = choose(device), Trust(root, root_pin), clock
        self.pinned = assets()
        self.identity = wire(dict(root=root_pin, profile=device, target=self.target))
        self.db = db
        db.execute("PRAGMA synchronous=FULL")
        if provision:
            stamp = self.now()
            self.trust.valid(stamp)
            with db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE anchor (identity BLOB NOT NULL, count INTEGER NOT NULL, "
                           "seen INTEGER NOT NULL)")
                db.execute("INSERT INTO anchor VALUES (?,0,?)", (self.identity,stamp))
                db.execute("CREATE TABLE events (seq INTEGER PRIMARY KEY, action TEXT, at_time INTEGER, "
                           "packet BLOB, permit BLOB, selection BLOB)")
        self._history()

    def now(self):
        return number(int(self.clock()))

    def _history(self):
        anchors = self.db.execute("SELECT * FROM anchor LIMIT 2").fetchall()
        require(len(anchors) == 1 and anchors[0][0] == self.identity, "store_identity")
        count = number(anchors[0][1])
        require(count <= LIMIT, "store_count")
        state = State()
        for seq,act,when,pkt,grant,raw in self.db.execute("SELECT * FROM events ORDER BY seq LIMIT 17"):
            require(seq == state.sequence+1, "store_sequence")
            state = advance(self.trust, self.pinned, self.target, state, act, pkt, grant, when)
            require(state.record == raw, "store_selection")
        require(state.sequence == count, "store_count")
        require(state.last_time <= number(anchors[0][2]), "store_time")
        return state

    @contextmanager
    def _transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            current = self._history()
            now = self.now()
            seen, = self.db.execute("SELECT seen FROM anchor").fetchone()
            require(now >= seen, "clock_backwards")
            self.db.execute("UPDATE anchor SET seen=?", (now,))
            # A rejected packet cannot change a selection. Persist the local
            # time observation even on refusal, so a rewind cannot revive it.
            self.db.execute("SAVEPOINT candidate")
            try:
                self.trust.valid(now)
                yield current, now
            except Refused:
                self.db.execute("ROLLBACK TO candidate")
                self.db.commit()
                raise
            self.db.commit()
        finally:
            if self.db.in_transaction:
                self.db.rollback()

    def verify_current(self):
        with self._transaction() as (current,now):
            if current.current:
                packet, = self.db.execute("SELECT packet FROM events WHERE seq=?",
                                           (current.sequence,)).fetchone()
                require(receive(self.pinned, self.trust, self.target, packet, now)
                        == current.current, "verify")
            return current

    def review(self, expected, action, packet, permit=None):
        # The expected cursor and action come from the local operator, never a packet.
        with self._transaction() as (old,now):
            require(type(expected) is tuple and wire(expected) == wire(old.cursor()), "stale_cursor")
            new = advance(self.trust, self.pinned, self.target, old, action, packet, permit, now)
            self.db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)",
                            (new.sequence,action,now,packet,permit,new.record))
            self.db.execute("UPDATE anchor SET count=?", (new.sequence,))
            require(self._history() == new, "readback")
            return new
