"""Select one approved, pre-link weighted object for voluntary local review only."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import struct
import sys
import time
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
PAIR = HERE.parent / "platform-contract"
FIX = PAIR / "fixtures"
MATRIX = HERE.parent / "six-linked-summary" / "observed.json"
HEAD = "3a3ccca949ca6e4bf3a42240af62d63968a984bb"
MATRIX_PIN = "131bc298b30af04fc66ed27641614642afc703f69c31188098801b44e5796b65"
GATE_PIN = "a7ce0111b6a8c5586efafb58a4434a4b875d1aa8d7c369a12feff4016bc7a5cb"
ANDROID = "aarch64-linux-android"
WIN = "x86_64-pc-windows-msvc"
TTL = 20
LIMIT = 65536


def digest(raw):
    return sha256(raw).hexdigest()


class Refused(ValueError):
    def __init__(self, code, **context):
        super().__init__(code)
        self.detail = dict(ok=False, code=code, **context)


def require(condition, code, **context):
    if not condition:
        raise Refused(code, **context)


def natural(x, upper=(1 << 63) - 1):
    return type(x) is int and 0 <= x <= upper


def deny_external(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.exec",
        "os.system",
        "os.posix_spawn",
    ):
        raise RuntimeError("local data only")


if not sys.flags.isolated or not sys.flags.dont_write_bytecode or not sys.flags.no_site:
    raise RuntimeError("use python3 -I -S -B")
sys.pycache_prefix = os.devnull
if digest((PAIR / "prelink.py").read_bytes()) != GATE_PIN:
    raise RuntimeError("unapproved prelink checker")
sys.path.insert(0, str(PAIR))
try:
    import prelink as gate
finally:
    sys.path.pop(0)


def pinned(path, sha, limit=LIMIT):
    raw = gate.capture(path, "local", limit)
    require(digest(raw) == sha, "local_identity")
    return raw


def inputs(checkout, pin):
    raw = gate.capture(HERE / "approval.json", "local", LIMIT)
    require(pin == digest(raw), "approval_pin")
    policy = gate.document(raw, "approval")
    matrix = gate.document(pinned(MATRIX, MATRIX_PIN, 4 * LIMIT), "matrix")
    tools = policy["tools"]
    require(
        policy["schema"] == "hia.offline.object-policy.v1"
        and policy["scope"] == "review-only"
        and tools["protocol"] == "hia.zip-review.v1"
        and tools["hepta"] == matrix["hepta"] == HEAD
        and tools["matrix_sha256"] == MATRIX_PIN
        and tools["prelink_sha256"] == GATE_PIN
        and policy["archives"] == matrix["archives"]
        and set(policy["profiles"]) == set(matrix["targets"]),
        "approval",
    )
    pinned(Path(checkout) / "tools" / "build_hia_portable_scalar.py", tools["builder_sha256"])
    checkers = gate.official(checkout)
    contract = pinned(FIX / "weighted.json", policy["contract_sha256"])
    return Review(pin, policy, matrix, contract, checkers)


def capability(offer, grant, policy, pin, revision, now, units):
    """Derive the unique target from the declaration. None is inferred from the machine."""
    require(
        set(offer)
        == {
            "slot",
            "epoch",
            "volunteer",
            "scope",
            "issued",
            "expires",
            "device",
            "tools",
            "capacity",
            "busy",
            "review_floor",
            "review_ceiling",
            "policy_sha256",
        },
        "fields",
    )
    require(offer["volunteer"] is True and offer["scope"] == "review-only", "consent")
    require(offer["policy_sha256"] == pin, "local_approval")
    require(offer["tools"] == policy["tools"], "tools")
    require(natural(offer["epoch"]) and offer["epoch"] == grant["epoch"], "epoch")
    start, end = offer["issued"], offer["expires"]
    require(
        natural(start)
        and natural(end)
        and policy["valid_from"] <= start <= now < end == start + TTL
        and end <= policy["valid_until"],
        "lease",
    )
    lo, hi = offer["review_floor"], offer["review_ceiling"]
    require(natural(lo) and natural(hi) and grant["review_floor"] <= lo <= revision <= hi, "version")
    dev = offer["device"]
    shape = {"os", "cpu", "abi", "format", "bits", "endian", "version_kind"}
    require(
        type(dev) is dict and set(dev) == shape | {"version", "page_bytes", "provides"}, "device_fields"
    )
    claims = {k: dev[k] for k in shape}
    require(type(dev["bits"]) is int, "platform")
    candidates = [t for t, p in policy["profiles"].items() if p["profile"] == claims]
    require(len(candidates) == 1, "platform")
    target = candidates[0]
    require(target == grant["target"], "slot_target")
    rule = policy["profiles"][target]
    require(natural(dev["version"], 65535) and dev["version"] >= rule["minimum"], "os_version")
    page = dev["page_bytes"]
    require(natural(page) and page in rule["page_bytes"] and page == grant["page_bytes"], "page")
    require(dev["provides"] == rule["imports"], "imports")
    busy, capacity = offer["busy"], offer["capacity"]
    require(
        natural(busy, 16)
        and natural(capacity, 16)
        and capacity == grant["capacity"]
        and busy + units <= capacity,
        "capacity",
    )
    return target, Fraction(busy + units, capacity)


def candidates(registrations, policy, pin, revision, now, units, target=None):
    doc = gate.document(registrations, "registrations")
    offers = doc.get("offers")
    require(
        set(doc) == {"schema", "offers"}
        and doc["schema"] == "hia.offline.volunteers.v1"
        and type(offers) is list
        and len(offers) <= 32,
        "registrations",
    )
    require(natural(units, 16) and units > 0, "units")
    require(target is None or type(target) is str and target in policy["profiles"], "target")
    seen = set()
    selected = []
    excluded = {}
    for offer in offers:
        slot = offer.get("slot") if type(offer) is dict else None
        require(
            type(slot) is str and re.fullmatch("slot-[0-9]{2}", slot) and slot in policy["slots"],
            "slot",
        )
        require(slot not in seen, "duplicate_slot")
        seen.add(slot)
        try:
            t, fraction = capability(offer, policy["slots"][slot], policy, pin, revision, now, units)
            require(target is None or t == target, "requested_target")
            selected.append((fraction, slot, t, offer))
        except Refused as error:
            excluded[slot] = str(error)
    require(selected, "no_candidate", excluded=excluded)
    require(len({row[2] for row in selected}) == 1, "ambiguous_target")
    _, slot, t, offer = min(selected)
    return (
        t,
        offer,
        dict(chosen=slot, projected={k: str(f) for f, k, _, _ in selected}, excluded=excluded),
    )


@dataclass(frozen=True)
class Selection:
    path: str
    provider: bytes
    caller: bytes | None
    receipt: bytes

    def packet(self):
        out = BytesIO()
        with ZipFile(out, "w") as z:
            z.writestr(ZipInfo(self.path), self.provider)
            if self.caller is not None:
                z.writestr(ZipInfo("caller.o"), self.caller)
            z.writestr(ZipInfo("review.json"), self.receipt)
        return out.getvalue()


@dataclass(frozen=True)
class Review:
    pin: str
    policy: dict
    matrix: dict
    contract: bytes
    checkers: tuple

    def authorized_bundle(self, raw):
        require(type(raw) is bytes and 0 < len(raw) <= gate.MAX_BUNDLE, "bundle_size")
        identities = self.matrix["archives"]
        num = next((n for n, sha in identities.items() if sha == digest(raw)), None)
        require(num in ("6", "7"), "bundle_not_approved")
        name = "weighted-six.zip" if num == "6" else "weighted-seven.zip"
        require(raw == pinned(FIX / name, identities[num], gate.MAX_BUNDLE), "bundle_bytes")
        files = gate.read_bundle(raw)
        doc = gate.document(files["manifest.json"], "manifest")
        require(
            doc["schema"] == "hepta.hia.portable-scalar-object-set.v3"
            and doc["export"] == "weighted"
            and digest(files["source.hepta"]) == doc["source"]["sha256"] == self.matrix["source_sha256"]
            and digest(files["program.core.hepta"]) == doc["core_sha256"] == self.matrix["core_sha256"]
            and doc["hosted_source"]["builder_sha256"] == self.policy["tools"]["builder_sha256"],
            "source",
        )
        expected = {t for t, r in self.matrix["targets"].items() if int(num) in r["bundles"]}
        require(set(doc["objects"]) == expected and len(expected) == int(num), "bundle_inventory")
        for t, row in doc["objects"].items():
            rule = self.policy["profiles"][t]
            record = self.matrix["targets"][t]
            path = t + (".obj" if t == WIN else ".o")
            require(
                row["path"] == path
                and path in files
                and row["format"] == rule["profile"]["format"]
                and row["backend"] == record["backend"]
                and row["imports"] == rule["imports"]
                and row["bytes"] == len(files[path]) == record["object_bytes"]
                and row["sha256"]
                == digest(files[path])
                == rule["object_sha256"]
                == record["object_sha256"],
                "object_inventory",
            )
        return int(num), files, doc

    def verify_object(self, t, provider, caller):
        rule = self.policy["profiles"][t]
        record = self.matrix["targets"][t]
        profile = rule["profile"]
        bind, inventory = self.checkers
        require(type(provider) is bytes and 20 <= len(provider) <= LIMIT, "object_size")
        if t in gate.TARGETS:
            require(caller is not None, "apple_caller")
            pair = gate.check_pair(t, self.contract, provider, caller, self.checkers)
            header = json.loads(pair.receipt)["inputs"]["provider"]
            require(
                header["minimum_os"] == f"{rule['minimum']}.0.0"
                and header["text_sha256"] == record["text_sha256"],
                "apple_profile",
            )
            details = dict(
                apple_pair_receipt_sha256=digest(pair.receipt),
                caller_sha256=digest(pair.caller),
                platform_id=header["platform_id"],
                minimum_os=header["minimum_os"],
            )
        else:
            require(caller is None, "unexpected_caller")
            fmt = profile["format"]
            machine = 0x8664 if t == WIN else 62 if profile["cpu"] == "x86_64" else 183
            if fmt == "ELF64":
                require(
                    provider[:7] == b"\x7fELF\x02\x01\x01"
                    and struct.unpack_from("<HHI", provider, 16) == (1, machine, 1),
                    "elf",
                )
            else:
                require(fmt == "COFF" and struct.unpack_from("<H", provider)[0] == machine, "coff")
            require(
                digest(provider) == rule["object_sha256"] == record["object_sha256"], "object_identity"
            )
            try:
                found = inventory(provider, fmt, machine)
                require(found == dict(defined={"weighted"}, undefined=set(rule["imports"])), "symbols")
                if t == ANDROID:
                    require(
                        bind(provider, "weighted", t).binding["text_sha256"] == record["text_sha256"],
                        "android",
                    )
            except Refused:
                raise
            except (ValueError, struct.error):
                raise Refused("object_format") from None
            details = dict(machine=machine, imports=rule["imports"])
        require(digest(provider) == rule["object_sha256"] == record["object_sha256"], "object_identity")
        return details

    def select(self, bundle, registrations, *, now, revision, units=1, target=None):
        require(
            natural(now) and self.policy["valid_from"] <= now < self.policy["valid_until"],
            "approval_time",
        )
        require(natural(revision) and revision == self.policy["revision"], "revision")
        require(type(registrations) is bytes and 0 < len(registrations) <= LIMIT, "registrations")
        count, files, manifest = self.authorized_bundle(bundle)
        t, offer, decision = candidates(
            registrations, self.policy, self.pin, revision, now, units, target
        )
        require(t in manifest["objects"], "missing_target")
        path = manifest["objects"][t]["path"]
        provider = files[path]
        caller = None
        if t in gate.TARGETS:
            caller = gate.capture(FIX / (gate.TARGETS[t][0] + ".o"), "caller", LIMIT)
        details = self.verify_object(t, provider, caller)
        report = dict(
            schema="hia.offline.prelink-selection.v1",
            ok=True,
            scope="review-only",
            approval_sha256=self.pin,
            review_revision=revision,
            tools=self.policy["tools"],
            source_sha256=self.matrix["source_sha256"],
            core_sha256=self.matrix["core_sha256"],
            bundle_sha256=digest(bundle),
            bundle_count=count,
            object_path=path,
            target=t,
            object_sha256=digest(provider),
            object_bytes=len(provider),
            object_checks=details,
            registrations_sha256=digest(registrations),
            requested_target=target,
            units=units,
            decision=decision,
            epoch=offer["epoch"],
            issued=offer["issued"],
            expires=offer["expires"],
            device=offer["device"],
            signed_release=False,
            installed=False,
            execution_authorized=False,
        )
        return Selection(
            path, provider, caller, json.dumps(report, sort_keys=True, indent=2).encode() + b"\n"
        )

    def recheck(self, packet, local_slot, *args, **kwargs):
        """Rebuild from trusted local inputs. Never unpack a received packet."""
        expected = self.select(*args, **kwargs)
        require(json.loads(expected.receipt)["decision"]["chosen"] == local_slot, "wrong_recipient")
        require(type(packet) is bytes and packet == expected.packet(), "packet_mismatch")
        return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--approval-sha256", required=True)
    parser.add_argument("--revision", type=int, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--registrations", type=Path, required=True)
    parser.add_argument("--target")
    parser.add_argument("--units", type=int, default=1)
    parser.add_argument("--fixture-time", type=int, help="Historical replay only, Unix seconds")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--output-zip", action="store_true")
    mode.add_argument("--recheck", type=Path)
    parser.add_argument("--local-slot")
    args = parser.parse_args()
    if (args.local_slot is None) != (args.recheck is None):
        parser.error("--local-slot and --recheck must be used together")
    sys.addaudithook(deny_external)
    try:
        broker = inputs(args.checkout, args.approval_sha256)
        bundle = gate.capture(args.bundle, "bundle", gate.MAX_BUNDLE)
        registrations = gate.capture(args.registrations, "registrations", LIMIT)
        params = dict(
            now=int(time.time()) if args.fixture_time is None else args.fixture_time,
            units=args.units,
            revision=args.revision,
            target=args.target,
        )
        if args.recheck:
            packet = (
                sys.stdin.buffer.read(LIMIT + 1)
                if args.recheck == Path("-")
                else gate.capture(args.recheck, "packet", LIMIT)
            )
            require(0 < len(packet) <= LIMIT, "packet_size")
            if args.fixture_time is None:
                params["now"] = int(time.time())
            choice = broker.recheck(packet, args.local_slot, bundle, registrations, **params)
        else:
            choice = broker.select(bundle, registrations, **params)
    except (gate.Rejected, Refused) as err:
        print(json.dumps(err.detail, sort_keys=True), file=sys.stderr)
        return 2
    sys.stdout.buffer.write(choice.packet() if args.output_zip else choice.receipt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
