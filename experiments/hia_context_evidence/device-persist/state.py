"""Offline approval journal for two existing, signed weighted mobile object histories."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "device-loopback"
SELECTOR = HERE.parent / "device-target-selection"
OLD_PIN = "ce1ce0fd60842525b96de37e36fd506130d8da7448a9a50da5023d2359cd9465"
POLICY = "e9fa4035e8bc47a979ffd3c2624b80d7703f8bf11a963b578f7311a7993e01d9"
WORKER = "ed505dda2c389cfca6dd9242c838ec471650ce43f98c9cfc81ee092953522bc0"
SELECT = "acc5da54531994a92fe77cfa83671c512c1298ed31b2c3217ff53027f60e47db"
HEAD = "3a3ccca949ca6e4bf3a42240af62d63968a984bb"
DOMAIN = "hia.offline.signed-review.v1"
if not (sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__):
    raise RuntimeError("use python3 -I -B")
sys.pycache_prefix = os.devnull
for path, pin in [(OLD / "worker.py", WORKER), (SELECTOR / "select_review.py", SELECT)]:
    if path.is_symlink() or sha256(path.read_bytes()).hexdigest() != pin:
        raise RuntimeError("unapproved local code")
sys.path.insert(0, str(OLD))
import worker as w  # noqa: E402 (explicit local source above)

d, u = w.d, w.u
sys.addaudithook(w.no_network)
START = u.NOW
MOBILE = {
    w.ANDROID: ("slot-05", "5340e28b850d794e289d368fb8c1d0418a9a7c2890823f609a2f61350234ec91"),
    w.IOS: ("slot-08", "6fd83a13d64ddaaa35b538760021b4c6cbe56bab45d01732ce2d02187dd1f282"),
}
ROLES = {"activate": "release", "rollback": "rollback"}


def selected(checkout, target):
    """Regenerate the prior pre-link choice in its isolated standard-library process."""
    slot, pin = MOBILE[target]
    cmd = [
        sys.executable,
        "-I",
        "-S",
        "-B",
        SELECTOR / "select_review.py",
        "--checkout",
        checkout,
        "--approval-sha256",
        POLICY,
        "--revision",
        "1",
        "--registrations",
        SELECTOR / "registrations.json",
        "--bundle",
        HERE.parent / "six-qual" / "weighted-seven.zip",
        "--target",
        target,
        "--fixture-time",
        str(START + 1),
        "--output-zip",
    ]
    p = subprocess.run(cmd, capture_output=True, timeout=10)
    d.require(p.returncode == 0 and not p.stderr and d.sha(p.stdout) == pin, "selector")
    with ZipFile(BytesIO(p.stdout)) as z:
        report = json.loads(z.read("review.json"))
        obj = z.read(target + ".o")
    d.require(
        report["target"] == target
        and report["decision"]["chosen"] == slot
        and report["tools"]["hepta"] == HEAD
        and report["approval_sha256"] == POLICY
        and report["object_sha256"] == d.sha(obj)
        and report["execution_authorized"] is False,
        "baseline",
    )
    return report, obj


@dataclass(frozen=True)
class Cursor:
    state: d.State
    last: bytes
    marker: str

    def summary(self):
        return dict(
            **self.state.summary(),
            approval_sha256=d.sha(self.last) if self.last else None,
            watermark=self.marker,
        )


class Policy:
    def __init__(self, checkout, target, root, pin):
        d.require(target in MOBILE, "target")
        self.target = target
        self.review = d.Trust(root, pin)
        self.owner, proofs = w.evidence(OLD_PIN)
        self.proofs = proofs[target]
        raw = (w.UPGRADE / "public.json").read_bytes()
        d.require(d.sha(raw) == w.PUBLIC, "signatures")
        self.past = d.parse(raw)["records"][target]
        self.report, baseline = selected(checkout, target)
        item, files = u.authenticate(self.owner, target, 1, self.past["packets"]["1"], START)
        u.proof_gate(target, item, files, self.proofs["1"])
        d.require(
            baseline == files[target + ".o"]
            and self.report["source_sha256"] == d.sha(files["source.hepta"])
            and self.report["core_sha256"] == d.sha(files["program.core.hepta"]),
            "baseline_payload",
        )
        slot, packet = MOBILE[target]
        self.context = dict(
            domain=DOMAIN,
            root=pin,
            owner_root=OLD_PIN,
            owner_commit=u.OWNER,
            target=target,
            slot=slot,
            baseline_commit=HEAD,
            selector_packet=packet,
            approval_policy=POLICY,
            proof_inventory=w.EVIDENCE,
            execute=False,
        )
        self.identity = d.sha(d.wire(self.context))

    def initial(self):
        return Cursor(d.State(), b"", self.identity)

    def live(self, now):
        self.review.valid(now)
        self.owner.valid(now)
        d.require(self.report["issued"] <= now < self.report["expires"], "lease")

    def subject(self, prior, action, v, issued, expires):
        role = ROLES[action]
        packet = self.past["packets"][str(v)]
        old = prior.state
        return dict(
            schema=role + ".v1",
            channel=d.CHANNEL,
            issued=issued,
            expires=expires,
            subject=self.context,
            action=action,
            sequence=old.sequence + 1,
            predecessor=d.sha(prior.last) if prior.last else None,
            from_package=old.cursor()[1],
            highest_seen=old.highest,
            version=v,
            package_sha256=packet["signed"]["body"]["package_sha256"],
            historical_envelope=d.sha(d.wire(packet)),
            historical_permit=d.sha(d.wire(self.past["permit"])) if action == "rollback" else None,
        )

    def advance(self, prior, raw, stamp):
        self.live(stamp)
        request = d.parse(raw)
        d.keys(request, "role", "body", "signature")
        d.require(type(request["body"]) is dict, "body")
        action = request["body"].get("action")
        d.require(type(action) is str and action in ROLES, "action")
        claim = self.review.check(request, ROLES[action], stamp)
        d.require(claim.get("subject") == self.context, "subject")
        v = d.number(claim.get("version"))
        d.require(v in (1, 2, 3), "version")
        old = prior.state
        d.require(d.number(claim.get("sequence")) == old.sequence + 1, "sequence")
        d.require(old.last_time <= stamp, "backwards")
        expected = self.subject(prior, action, v, claim["issued"], claim["expires"])
        d.require(d.wire(claim) == d.wire(expected), "binding")
        d.require(claim["package_sha256"] != old.cursor()[1], "same_content")
        packet = self.past["packets"][str(v)]
        permit = self.past["permit"] if action == "rollback" else None
        new = u.select(
            self.owner,
            self.target,
            old,
            old.cursor(),
            action,
            v,
            packet,
            self.proofs[str(v)],
            permit,
            stamp,
        )
        marker = d.sha(
            d.wire(
                dict(previous=prior.marker, approval=d.sha(raw), record=d.sha(new.record), stamp=stamp)
            )
        )
        return Cursor(new, raw, marker)

    def current(self, cursor, stamp):
        self.live(stamp)
        if cursor.last:
            request = d.parse(cursor.last)
            self.review.check(request, ROLES[request["body"]["action"]], stamp)
            v = cursor.state.current.version
            item, _ = u.authenticate(self.owner, self.target, v, self.past["packets"][str(v)], stamp)
            d.require(cursor.state.current == item, "current")


class Journal:
    """The external witness is assumed durable and independent. Here it is a separate local file."""

    def __init__(self, policy, folder, provision=False):
        self.policy = policy
        d.require(folder.parent == HERE and folder.name.startswith(".run-"), "folder")
        paths = [folder / name for name in ("review.db", "witness.db")]
        for path in paths:
            d.require(
                not path.is_symlink() and (not path.exists() if provision else path.is_file()), "store"
            )
        if provision:
            for path in paths:
                with path.open("xb"):
                    pass
        self.local, self.witness = [
            sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=4, isolation_level=None)
            for path in paths
        ]
        for db in (self.local, self.witness):
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA trusted_schema=OFF")
        if provision:
            self.local.execute("CREATE TABLE meta(id TEXT)")
            self.local.execute("INSERT INTO meta VALUES(?)", (policy.identity,))
            self.local.execute(
                "CREATE TABLE events(seq INTEGER PRIMARY KEY,stamp INTEGER,approval BLOB,record BLOB)"
            )
            self.witness.execute(
                "CREATE TABLE anchor(id TEXT,seq INTEGER,head TEXT,seen INTEGER,stamp INTEGER,approval BLOB,record BLOB)"
            )
            self.witness.execute(
                "INSERT INTO anchor VALUES(?,0,?,?,0,NULL,NULL)",
                (policy.identity, policy.identity, START),
            )

    def read(self, now):
        p = self.policy
        d.require(
            self.local.execute("SELECT * FROM meta LIMIT 2").fetchall() == [(p.identity,)], "identity"
        )
        rows = self.witness.execute("SELECT * FROM anchor LIMIT 2").fetchall()
        d.require(len(rows) == 1 and rows[0][0] == p.identity, "witness_identity")
        _, count, head, seen, stamp, raw, record = rows[0]
        d.require(
            d.number(count) <= d.LIMIT and d.number(stamp) <= d.number(seen) <= d.number(now), "clock"
        )
        current = p.initial()
        events = self.local.execute("SELECT * FROM events ORDER BY seq LIMIT 17").fetchall()
        d.require(len(events) <= d.LIMIT and len(events) <= count, "witness_behind")
        d.require(count - len(events) <= 1, "history_gap")
        for seq, at, approval, selection in events:
            d.require(current.state.sequence + 1 == seq and d.number(at) <= seen, "history_order")
            current = p.advance(current, approval, at)
            d.require(current.state.record == selection, "history_record")
        recovered = len(events) < count
        if recovered:
            # The witness contains one committed signed event, never an arbitrary local candidate.
            current = p.advance(current, raw, stamp)
            d.require(current.state.record == record and current.marker == head, "recovery_binding")
            self.local.execute("INSERT INTO events VALUES(?,?,?,?)", (count, stamp, raw, record))
        if count:
            d.require(
                current.last == raw
                and current.state.record == record
                and current.state.last_time == stamp,
                "witness_event",
            )
        else:
            d.require((stamp, raw, record) == (0, None, None), "empty_witness")
        d.require(current.state.sequence == count and current.marker == head, "witness_head")
        return current, recovered

    def operate(self, now, raw=None, crash=None):
        # Acquire locks in the same order in every process. Make the witness durable first.
        local, witness = self.local, self.witness
        try:
            local.execute("BEGIN IMMEDIATE")
            witness.execute("BEGIN IMMEDIATE")
            cur, recovered = self.read(now)
            witness.execute("UPDATE anchor SET seen=?", (now,))
            try:
                self.policy.current(cur, now)
                if raw is None:
                    status = "recovered" if recovered else "observed"
                elif cur.last and cur.last == raw:
                    status = "already_committed"
                else:
                    d.require(not recovered, "recover_first")
                    cur = self.policy.advance(cur, raw, now)
                    status = "committed"
            except d.Refused:
                witness.commit()
                local.commit()
                raise
            if status == "committed":
                row = (cur.state.sequence, now, raw, cur.state.record)
                local.execute("INSERT INTO events VALUES(?,?,?,?)", row)
                witness.execute(
                    "UPDATE anchor SET seq=?,head=?,stamp=?,approval=?,record=?",
                    (cur.state.sequence, cur.marker, now, raw, cur.state.record),
                )
                if crash == "before_witness":
                    os._exit(71)
            witness.commit()
            if crash == "after_witness":
                os._exit(72)
            local.commit()
            if crash == "before_reply":
                os._exit(73)
            return dict(ok=True, outcome=status, state=cur.summary(), executed=False)
        finally:
            for db in (witness, local):
                if db.in_transaction:
                    db.rollback()

    def close(self):
        self.local.close()
        self.witness.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--checkout", required=True, type=Path)
    parser.add_argument("--root-sha256", required=True)
    parser.add_argument("--target", choices=MOBILE, required=True)
    parser.add_argument("--fixture-time", required=True, type=int)
    parser.add_argument("--operation", choices=("provision", "status", "approve"), required=True)
    parser.add_argument("--crash", choices=("before_witness", "after_witness", "before_reply"))
    args = parser.parse_args()
    try:
        d.require(not args.crash or args.operation == "approve", "fault_mode")
        raw = sys.stdin.buffer.read(d.MAX_PACKET + 1)
        d.require((args.operation == "approve") == bool(raw) and len(raw) <= d.MAX_PACKET, "input")
        root = (HERE / "public-root.json").read_bytes()
        policy = Policy(args.checkout, args.target, root, args.root_sha256)
        if args.operation == "provision":
            policy.live(args.fixture_time)
        journal = Journal(policy, Path.cwd(), args.operation == "provision")
        try:
            reply = journal.operate(args.fixture_time, raw or None, args.crash)
        finally:
            journal.close()
    except d.Refused as err:
        reply = dict(ok=False, reason=str(err))
    except sqlite3.Error:
        reply = dict(ok=False, reason="storage")
    print(d.wire(reply).decode())
    return 0 if reply["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
