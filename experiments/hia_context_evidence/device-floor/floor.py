"""Separate, offline review witness. Only fixed public approvals, no native execution."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import sqlite3
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "device-persist"
ROOT = "f11669674afeb8f47fd73abb28e9475cd94f631c6bbdc6e42860add8211562f5"
GRANTS = "6aa90c1cd3aaf4ccf37702578fea0de11edad915422c191bd120f8f19ccf9400"
STATE = "289c2623222c6f492a138c74081330b78e27fca86cc70e62be25cdde536cf4ce"
SCOPE = "hia.offline-floor.v1"
DOMAIN = SCOPE.encode() + b"\0"
if sha256((OLD / "state.py").read_bytes()).hexdigest() != STATE:
    raise RuntimeError("unapproved history checker")
sys.path.insert(0, str(OLD))
import state as s  # noqa: E402

d = s.d


class Context:
    def __init__(self, checkout, target):
        self.policy = s.Policy(checkout, target, (OLD / "public-root.json").read_bytes(), ROOT)
        raw = (OLD / "approvals.json").read_bytes()
        d.require(d.sha(raw) == GRANTS, "grants")
        self.by_name = {k: d.sha(d.wire(v)) for k, v in json.loads(raw)[target].items()}
        self.grants = {d.sha(d.wire(v)): d.wire(v) for v in json.loads(raw)[target].values()}

    def chain(self, log, now):
        """Validate the original signed history, not just the witness's signature."""
        d.require(type(log) is list and len(log) <= d.LIMIT, "history")
        states = [self.policy.initial()]
        for event in log:
            d.keys(event, "stamp", "grant")
            grant = event["grant"]
            d.require(
                type(grant) is str and grant in self.grants and d.number(event["stamp"]) <= now, "event"
            )
            states.append(self.policy.advance(states[-1], self.grants[grant], event["stamp"]))
        self.policy.current(states[-1], now)
        return states


def request(ctx, cur, op, now, grant=None):
    return dict(
        scope=SCOPE,
        subject=ctx.policy.identity,
        operation=op,
        stamp=now,
        grant=grant,
        sequence=cur.state.sequence,
        head=cur.marker,
        challenge=secrets.token_hex(32),
    )


def opened(key, req, receipt):
    """The public key comes from the privately launched process, never a receipt field."""
    d.keys(receipt, "body", "signature")
    body = receipt["body"]
    try:
        Ed25519PublicKey.from_public_bytes(d.hex_bytes(key, 32)).verify(
            d.hex_bytes(receipt["signature"], 64), DOMAIN + d.wire(body)
        )
    except InvalidSignature as exc:
        raise d.Refused("signature") from exc
    d.keys(body, "scope", "challenge", "request_sha256", "subject", "result")
    d.require(body["challenge"] == req["challenge"], "challenge")
    d.require(
        body["request_sha256"] == d.sha(d.wire(req))
        and body["scope"] == SCOPE == req["scope"]
        and body["subject"] == req["subject"],
        "request_binding",
    )
    return body["result"]


def verify(ctx, key, req, receipt):
    result = opened(key, req, receipt)
    if result.get("ok") is False:
        raise d.Refused(result["reason"])
    d.keys(result, "ok", "log", "state")
    d.require(result["ok"] is True and req["subject"] == ctx.policy.identity, "subject")
    states = ctx.chain(result["log"], req["stamp"])
    n = d.number(req["sequence"])
    d.require(n < len(states) and states[n].marker == req["head"], "not_prefix")
    op = req["operation"]
    if op == "advance":
        d.require(
            len(states) == n + 2 and result["log"][-1] == dict(stamp=req["stamp"], grant=req["grant"]),
            "advance",
        )
    else:
        d.require(
            (op == "restore" or op == "status" and len(states) == n + 1) and req["grant"] is None,
            "operation",
        )
    d.require(d.wire(result["state"]) == d.wire(states[-1].summary()), "receipt_state")
    return result


class Witness:
    def __init__(self, ctx, path, new):
        d.require(
            path.parent.parent == HERE
            and path.parent.name.startswith(".floor-")
            and not path.is_symlink()
            and (not path.exists() if new else path.is_file()),
            "floor_path",
        )
        self.ctx = ctx
        if new:
            with path.open("xb"):
                pass
        self.db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, isolation_level=None)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA trusted_schema=OFF")
        if new:
            self.db.execute("CREATE TABLE identity(subject TEXT,seen INTEGER)")
            self.db.execute("INSERT INTO identity VALUES(?,?)", (ctx.policy.identity, s.START))
            self.db.execute("CREATE TABLE challenges(token TEXT PRIMARY KEY)")
            self.db.execute(
                "CREATE TABLE events(seq INTEGER PRIMARY KEY,stamp INTEGER,grant TEXT,head TEXT)"
            )

    def answer(self, req, crash):
        d.keys(req, "scope", "subject", "operation", "stamp", "grant", "sequence", "head", "challenge")
        d.require(req["scope"] == SCOPE and req["subject"] == self.ctx.policy.identity, "subject")
        now = d.number(req["stamp"])
        d.hex_bytes(req["challenge"], 32)
        db = self.db
        # Burn the challenge before changing the approval log. Even a crash before
        # the second commit cannot make this request usable again.
        try:
            db.execute("BEGIN IMMEDIATE")
            meta = db.execute("SELECT * FROM identity LIMIT 2").fetchall()
            d.require(len(meta) == 1 and meta[0][0] == req["subject"], "identity")
            d.require(db.execute("SELECT count(*) FROM challenges").fetchone()[0] < 128, "fixture_limit")
            used = db.execute("INSERT OR IGNORE INTO challenges VALUES(?)", (req["challenge"],))
            d.require(used.rowcount == 1, "used_challenge")
            db.execute("UPDATE identity SET seen=max(seen,?)", (now,))
            db.commit()
            d.require(now >= meta[0][1], "clock")
            db.execute("BEGIN IMMEDIATE")
            d.require(db.execute("SELECT seen FROM identity").fetchone() == (now,), "clock")
            rows = db.execute("SELECT * FROM events ORDER BY seq LIMIT 17").fetchall()
            log = [dict(stamp=at, grant=tag) for _, at, tag, _ in rows]
            states = self.ctx.chain(log, now)
            d.require(
                [(i, h) for i, _, _, h in rows] == [(c.state.sequence, c.marker) for c in states[1:]],
                "floor_history",
            )
            n = d.number(req["sequence"])
            d.require(n < len(states), "floor_behind")
            d.require(states[n].marker == req["head"], "not_prefix")
            op = req["operation"]
            d.require(op in ("advance", "restore", "status"), "operation")
            d.require(op == "restore" or len(states) == n + 1, "local_behind")
            cur = states[-1]
            if op == "advance":
                tag = req["grant"]
                d.require(type(tag) is str and tag in self.ctx.grants, "grant")
                cur = self.ctx.policy.advance(cur, self.ctx.grants[tag], now)
                db.execute("INSERT INTO events VALUES(?,?,?,?)", (n + 1, now, tag, cur.marker))
                log.append(dict(stamp=now, grant=tag))
                if crash == "before":
                    os._exit(71)
            else:
                d.require(req["grant"] is None, "unexpected_grant")
            db.commit()
            if op == "advance" and crash == "after":
                os._exit(72)
            return dict(ok=True, state=cur.summary(), log=log)
        finally:
            if db.in_transaction:
                db.rollback()


def send(data):
    raw = d.wire(data)
    d.require(len(raw) <= d.MAX_PACKET, "reply_size")
    sys.stdout.buffer.write(raw + b"\n")
    sys.stdout.buffer.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", required=True, type=Path)
    parser.add_argument("--target", required=True, choices=s.MOBILE)
    parser.add_argument("--provision", action="store_true")
    parser.add_argument("--crash", choices=("before", "after"))
    args = parser.parse_args()
    ctx = Context(args.checkout, args.target)
    witness = Witness(ctx, Path.cwd() / "floor.db", args.provision)
    signer = Ed25519PrivateKey.generate()
    send(
        dict(
            key=signer.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex(),
            subject=ctx.policy.identity,
        )
    )
    while True:
        line = sys.stdin.buffer.readline(d.MAX_PACKET + 2)
        if not line:
            break
        d.require(line.endswith(b"\n"), "frame")
        req = d.parse(line[:-1])
        try:
            result = witness.answer(req, args.crash)
        except d.Refused as err:
            result = dict(ok=False, reason=str(err))
        body = dict(
            subject=ctx.policy.identity,
            scope=SCOPE,
            challenge=req["challenge"],
            request_sha256=d.sha(d.wire(req)),
            result=result,
        )
        send(dict(body=body, signature=signer.sign(DOMAIN + d.wire(body)).hex()))
    witness.db.close()


if __name__ == "__main__":
    main()
