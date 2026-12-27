"""Replay the floor protocol, including an explicitly failing three-store rollback model."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import floor as f  # noqa: E402

s, d = f.s, f.d
ORIGIN = s.START
RECEIPTS = "b743c8faaad4dfed4929f7fc7d01f22f512b9d934f9ffc41cad684f3d7dad62d"


class Local:
    """The original two-file journal is only a local mirror, never an independent approval."""

    def __init__(self, ctx, path, provision):
        # Relocate the existing experiment's private-directory guard for this constructor
        # only. Its reviewed code, other files and path restrictions remain unchanged.
        old = s.HERE
        try:
            s.HERE = HERE
            self.db = s.Journal(ctx.policy, path, provision)
        finally:
            s.HERE = old
        self.ctx = ctx

    def peek(self, now):
        self.db.local.execute("BEGIN IMMEDIATE")
        self.db.witness.execute("BEGIN IMMEDIATE")
        try:
            cur, missing = self.db.read(now)
            d.require(not missing, "incomplete_local_transaction")
            return cur
        finally:
            self.db.local.rollback()
            self.db.witness.rollback()

    def apply(self, req, reply):
        old = self.peek(req["stamp"])
        d.require((old.state.sequence, old.marker) == (req["sequence"], req["head"]), "local_changed")
        for event in reply["log"][old.state.sequence :]:
            self.db.operate(event["stamp"], self.ctx.grants[event["grant"]])
        result = self.db.operate(req["stamp"])["state"]
        d.require(result == reply["state"], "mirror_mismatch")
        return result


class Service:
    def __init__(self, ctx, checkout, path, *, new=False, fault=None):
        self.ctx = ctx
        cmd = [
            sys.executable,
            "-I",
            "-B",
            HERE / "floor.py",
            "--target",
            ctx.policy.target,
            "--checkout",
            checkout,
        ]
        if new:
            cmd.append("--provision")
        if fault:
            cmd.extend(["--crash", fault])
        self.proc = subprocess.Popen(cmd, cwd=path, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        hello = d.parse(self.proc.stdout.readline(d.MAX_PACKET + 2).rstrip(b"\n"))
        d.require(hello["subject"] == ctx.policy.identity, "boot")
        self.key = hello["key"]
        self.fault = fault
        self.pending = None

    def exchange(self, req):
        data = d.wire(req)
        d.require(len(data) <= d.MAX_PACKET, "frame")
        self.proc.stdin.write(data + b"\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline(d.MAX_PACKET + 2)
        if not line:
            d.require(self.fault is not None, "lost")
            return None
        d.require(line.endswith(b"\n"), "frame")
        return d.parse(line[:-1])

    def begin(self, local, offset, op="status", name=None):
        d.require(self.pending is None, "pending")
        now = ORIGIN + offset
        tag = None if name is None else self.ctx.by_name[name]
        req = f.request(self.ctx, local.peek(now), op, now, tag)
        self.pending = d.wire(req)
        return req

    def finish(self, local, req, receipt):
        pending, self.pending = self.pending, None
        d.require(pending is not None, "no_pending_challenge")
        d.require(pending == d.wire(req), "changed_request")
        reply = f.verify(self.ctx, self.key, req, receipt)
        return local.apply(req, reply)

    def call(self, local, offset, op="status", name=None):
        req = self.begin(local, offset, op, name)
        return self.finish(local, req, self.exchange(req))

    def __enter__(self):
        return self

    def __exit__(self, kind, *args):
        self.proc.stdin.close()
        code = self.proc.wait(timeout=10)
        self.proc.stdout.close()
        if kind is None:
            d.require(code == {None: 0, "before": 71, "after": 72}[self.fault], "unexpected_exit")


@contextmanager
def run_local(ctx, snapshot=None):
    with tempfile.TemporaryDirectory(prefix=".run-", dir=HERE) as work:
        path = Path(work)
        if snapshot:
            for name, raw in snapshot.items():
                (path / name).write_bytes(raw)
        local = Local(ctx, path, snapshot is None)
        try:
            yield local, path
        finally:
            local.db.close()


def run(checkout, ctx, archived):
    failed = {}

    def rejects(label, code, fn, *args):
        try:
            fn(*args)
        except d.Refused as error:
            d.require(str(error) == code and label not in failed, label + " " + str(error))
            failed[label] = code
        else:
            raise RuntimeError("unexpected success: " + label)

    def peer(path, **options):
        return Service(ctx, checkout, path, **options)

    if archived is not None:
        req = archived["request"]
        report = f.verify(ctx, archived["key"], req, archived["receipt"])
        d.require(req["operation"] == "status" and report["state"]["sequence"] == 3, "retained_receipt")

    with (
        run_local(ctx) as (local, local_path),
        tempfile.TemporaryDirectory(prefix=".floor-", dir=HERE) as tmp,
    ):
        path = Path(tmp)
        with peer(path, new=True, fault="before") as service:
            req = service.begin(local, 1, "advance", "first")
            d.require(service.exchange(req) is None, "crash_before")
        with peer(path) as service:
            rejects(
                "old_challenge_before",
                "used_challenge",
                f.verify,
                ctx,
                service.key,
                req,
                service.exchange(req),
            )
            zero = service.call(local, 2)
            d.require(zero["sequence"] == 0, "absent_precommit")
            one = service.call(local, 2, "advance", "first")
        # All connections to the external DB are closed. The local journal has no open transaction.
        first = {name: (local_path / name).read_bytes() for name in ("review.db", "witness.db")}
        floor_one = (path / "floor.db").read_bytes()
        with peer(path, fault="after") as service:
            lost = service.begin(local, 3, "advance", "second")
            d.require(service.exchange(lost) is None, "crash_after")
        d.require(local.peek(ORIGIN + 4).summary() == one, "lost_reply_local")
        with peer(path) as service:
            rejects(
                "old_challenge_after",
                "used_challenge",
                f.verify,
                ctx,
                service.key,
                lost,
                service.exchange(lost),
            )
            rejects("lost_reply_mismatch", "local_behind", service.call, local, 4)
            two = service.call(local, 4, "restore")
            rejects(
                "signed_arithmetic_control",
                "baseline_equivalence",
                service.call,
                local,
                4,
                "advance",
                "wrong_arithmetic",
            )
            rejects(
                "old_rollback_sequence", "sequence", service.call, local, 4, "advance", "stale_rollback"
            )
            rejects("silent_downgrade", "version_floor", service.call, local, 4, "advance", "silent")
            three = service.call(local, 5, "advance", "rollback")
            req = service.begin(local, 6)
            receipt = service.exchange(req)
            final = service.finish(local, req, receipt)
            saved = dict(key=service.key, request=req, receipt=receipt)
            d.require(
                final == three
                and three["current"] == one["current"]
                and three["watermark"] != one["watermark"]
                and three["highest_version"] == 2,
                "final",
            )
            if archived is not None:
                d.require(report["state"] == three, "historical_state")
            rejects("twice_delivered", "no_pending_challenge", service.finish, local, req, receipt)
            fresh = service.begin(local, 6)
            rejects("old_receipt", "challenge", service.finish, local, fresh, receipt)
            rejects(
                "substituted_request",
                "request_binding",
                f.verify,
                ctx,
                service.key,
                dict(req, operation="restore"),
                receipt,
            )
            altered = dict(receipt, body=dict(receipt["body"], result={"ok": False}))
            rejects("changed_receipt", "signature", f.verify, ctx, service.key, req, altered)
            rejects(
                "not_current_version", "version_floor", service.call, local, 6, "advance", "same_release"
            )
            earlier = f.request(ctx, local.peek(ORIGIN + 6), "status", ORIGIN + 5)
            rejects("clock_rewind", "clock", f.verify, ctx, service.key, earlier, service.exchange(earlier))
            foreign = next(t for t in s.MOBILE if t != ctx.policy.target)
            other = json.loads((f.OLD / "approvals.json").read_bytes())[foreign]["first"]
            wrong = f.request(ctx, local.peek(ORIGIN + 6), "advance", ORIGIN + 6, d.sha(d.wire(other)))
            rejects(
                "other_target_grant", "grant", f.verify, ctx, service.key, wrong, service.exchange(wrong)
            )
            with run_local(ctx, first) as (stale, _):
                # The original verifier alone accepts both mutually consistent older files.
                d.require(stale.db.operate(ORIGIN + 2)["state"] == one, "prior_limit")
                rejects("matched_pair_status", "local_behind", service.call, stale, 7)
                rejects(
                    "matched_pair_new_write", "local_behind", service.call, stale, 7, "advance", "second"
                )
                d.require(stale.peek(ORIGIN + 7).summary() == one, "no_silent_merge")
                diverged = f.request(ctx, stale.peek(ORIGIN + 7), "restore", ORIGIN + 7)
                diverged["head"] = "0" * 64
                rejects(
                    "wrong_prefix",
                    "not_prefix",
                    f.verify,
                    ctx,
                    service.key,
                    diverged,
                    service.exchange(diverged),
                )
                healed = service.call(stale, 8, "restore")
                d.require(healed == three, "healed")
                d.require(service.call(stale, 9) == three, "fresh_read")
            # Stop an explicit two-event repair after the first durable event.
            # Reopen the real files and require a fresh endorsement for the suffix.
            with run_local(ctx, first) as (partial, local_copy):
                req2 = f.request(ctx, partial.peek(ORIGIN + 9), "restore", ORIGIN + 9)
                plan = f.verify(ctx, service.key, req2, service.exchange(req2))
                missing = plan["log"][1]
                recovered = partial.db.operate(missing["stamp"], ctx.grants[missing["grant"]])
                d.require(recovered["state"] == two, "repair_breakpoint")
                partial_files = {name: (local_copy / name).read_bytes() for name in first}
            with run_local(ctx, partial_files) as (resumed, _):
                rejects("partial_restore_status", "local_behind", service.call, resumed, 9)
                d.require(service.call(resumed, 9, "restore") == three, "repair_resume")
        with peer(path) as service:
            rejects("old_session_key", "signature", f.verify, ctx, service.key, req, receipt)
            d.require(service.call(local, 9) == three, "durable_restart")
        # Deliberate counterexample. Discard all newer evidence in the control copy.
        with tempfile.TemporaryDirectory(prefix=".floor-", dir=HERE) as spare:
            restored = Path(spare)
            (restored / "floor.db").write_bytes(floor_one)
            with peer(restored) as svc, run_local(ctx, first) as (stale, _):
                rejects("floor_only_rewound", "floor_behind", svc.call, local, 10)
                old = svc.call(stale, 10)
                d.require(old == one, "three_store_limit")
        result = dict(
            approved_states=[one, two, three],
            faults=[
                dict(when="before_external_commit", exit=71, local=0, external=zero["sequence"]),
                dict(
                    when="after_external_commit_before_reply",
                    exit=72,
                    local=one["sequence"],
                    external=two["sequence"],
                ),
            ],
            stale_pair_detected=True,
            matched_current_package=one["current"] == three["current"],
            explicit_restore_from_sequence=1,
            explicit_restore_to_sequence=healed["sequence"],
            repair_reopened_after_sequence=recovered["state"]["sequence"],
            triple_rewind_detected=False,
            triple_rewind_accepted_sequence=old["sequence"],
            negative=failed,
        )
        return saved, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--capture-public", action="store_true")
    args = parser.parse_args()
    root = args.checkout.resolve()
    archived = {}
    if not args.capture_public:
        raw = (HERE / "receipts.json").read_bytes()
        d.require(d.sha(raw) == RECEIPTS, "receipt_file")
        archived = json.loads(raw)
        d.require(set(archived) == set(s.MOBILE), "targets")
    public, results = {}, {}
    for target in s.MOBILE:
        public[target], results[target] = run(root, f.Context(root, target), archived.get(target))
    report = dict(
        schema=f.SCOPE,
        fixture_origin=ORIGIN,
        prior_state_sha256=f.STATE,
        source_root=f.ROOT,
        prior_public_approvals_sha256=f.GRANTS,
        retained_receipts_sha256=RECEIPTS,
        scripts={x: d.sha((HERE / x).read_bytes()) for x in ("floor.py", "verify.py")},
        negative_checks=sum(len(x["negative"]) for x in results.values()),
        targets=results,
        external_process=True,
        separate_directory=True,
        independent_hardware=False,
        device_execution=False,
        network=False,
    )
    print(json.dumps(public if args.capture_public else report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
