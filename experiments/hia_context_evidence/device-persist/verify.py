"""Repeat the historical local two-target signing and SQLite restart experiment."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
import json
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import state as s  # noqa: E402 (explicit local source above)

d = s.d
PIN = "f11669674afeb8f47fd73abb28e9475cd94f631c6bbdc6e42860add8211562f5"
PUBLIC = "6aa90c1cd3aaf4ccf37702578fea0de11edad915422c191bd120f8f19ccf9400"


def ensure(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def read_db(folder, name):
    path = folder / name
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
    try:
        ensure(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), "database integrity")
    finally:
        db.close()
    ensure(not Path(str(path) + "-journal").exists(), "open journal")
    return path.read_bytes()


def snapshot(folder):
    return read_db(folder, "review.db"), read_db(folder, "witness.db")


@contextmanager
def restored(pair):
    with tempfile.TemporaryDirectory(prefix=".run-", dir=HERE) as tmp:
        folder = Path(tmp)
        for name, raw in zip(("review.db", "witness.db"), pair):
            if raw is not None:
                (folder / name).write_bytes(raw)
        yield folder


def counts(folder):
    values = []
    for table, name in [("count(*) FROM events", "review.db"), ("seq FROM anchor", "witness.db")]:
        db = sqlite3.connect((folder / name).as_uri() + "?mode=rw", uri=True)
        try:
            values.append(db.execute("SELECT " + table).fetchone()[0])
        finally:
            db.close()
    return values


class Run:
    def __init__(self, checkout, target, appr):
        self.checkout = checkout
        self.target = target
        self.alt = next(t for t in s.MOBILE if t != target)
        self.raw = {k: d.wire(v) for k, v in appr[target].items()}
        self.other = d.wire(appr[self.alt]["first"])
        self.events = []
        self.failures = {}
        self.crashes = {}

    def invoke(self, folder, offset, *, request=b"", op=None, target=None, pin=PIN, crash=None):
        op = op or ("approve" if request else "status")
        command = [
            sys.executable,
            "-I",
            "-B",
            HERE / "state.py",
            "--checkout",
            self.checkout,
            "--root-sha256",
            pin,
            "--target",
            target or self.target,
            "--fixture-time",
            str(s.START + offset),
            "--operation",
            op,
        ]
        if crash:
            command.extend(["--crash", crash])
        result = subprocess.run(command, input=request, capture_output=True, timeout=30, cwd=folder)
        ensure(not result.stderr, "worker emitted unexpected diagnostics")
        if crash:
            code = {"before_witness": 71, "after_witness": 72, "before_reply": 73}[crash]
            ensure(result.returncode == code and not result.stdout, "fault injection did not stop")
            return code
        reply = d.parse(result.stdout.rstrip(b"\n"))
        ensure(result.returncode == (0 if reply["ok"] else 2), "worker status")
        return reply

    def expect(self, folder, offset, label, outcome, seq, version, highest, **kwargs):
        reply = self.invoke(folder, offset, **kwargs)
        ensure(
            reply.get("outcome") == outcome and reply["ok"] and not reply["executed"], label + str(reply)
        )
        state = reply["state"]
        ensure(
            [state[k] for k in ("sequence", "current_version", "highest_version")]
            == [seq, version, highest],
            label,
        )
        ensure(counts(folder) == [seq, seq], label + " stores")
        self.events.append(dict(name=label, clock_offset=offset, outcome=outcome, state=state))
        return state

    def reject(self, folder, offset, label, reason, **kwargs):
        ensure(label not in self.failures, "duplicate negative")
        reply = self.invoke(folder, offset, **kwargs)
        ensure(reply == dict(ok=False, reason=reason), label + str(reply))
        self.failures[label] = reason

    def interrupt(self, folder, offset, stage, key, expected):
        code = self.invoke(folder, offset, request=self.raw[key], crash=stage)
        before = counts(folder)
        ensure(before == expected, stage)
        self.crashes[stage] = dict(exit_code=code, local_count=before[0], witness_count=before[1])

    def replay(self, folder):
        q = self.raw
        self.reject(folder, 0, "absent_store", "store")
        self.reject(folder, 0, "untrusted_root", "root_pin", pin="0" * 64, op="provision")
        self.expect(folder, 0, "explicit_bootstrap", "observed", 0, None, 0, op="provision")
        self.reject(folder, 0, "no_reprovision", "store", op="provision")
        self.reject(folder, 0, "other_target_store", "identity", target=self.alt)
        self.reject(folder, 0, "wrong_target_signed_request", "subject", request=self.other)
        self.reject(folder, 0, "start_from_second", "sequence", request=q["second"])
        self.interrupt(folder, 1, "before_witness", "first", [0, 0])
        self.expect(folder, 2, "uncommitted_after_restart", "observed", 0, None, 0)
        # Independent clients submit the identical signed approval without a shared connection.
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self.invoke(folder, 3, request=q["first"]), [0, 1]))
        ensure(
            sorted(v["outcome"] for v in results) == ["already_committed", "committed"]
            and results[0]["state"] == results[1]["state"],
            "concurrent duplicates",
        )
        one = self.expect(folder, 3, "first_committed_once", "observed", 1, 1, 1)
        snap1 = snapshot(folder)
        self.reject(folder, 4, "second_approval_same_content", "same_content", request=q["duplicate"])
        self.reject(folder, 4, "expired_grant", "release_time", request=q["short_lived"])
        self.reject(folder, 3, "clock_after_refusal", "clock", request=q["short_lived"])
        self.interrupt(folder, 5, "after_witness", "second", [1, 2])
        two = self.expect(folder, 6, "restore_from_durable_witness", "recovered", 2, 2, 2)
        again = self.expect(
            folder, 6, "repeat_exact_second", "already_committed", 2, 2, 2, request=q["second"]
        )
        ensure(two == again and one["current"] != two["current"], "exact retry")
        snap2 = snapshot(folder)
        for name, reason in [
            ("silent", "version_floor"),
            ("stale_rollback", "sequence"),
            ("gap_rollback", "sequence"),
            ("wrong_role", "role"),
            ("wrong_previous", "binding"),
            ("wrong_original_permit", "binding"),
            ("wrong_arithmetic", "baseline_equivalence"),
        ]:
            self.reject(folder, 7, name, reason, request=q[name])
        bad = d.parse(q["rollback"])
        bad["body"]["version"] = 3
        self.reject(folder, 7, "altered_grant", "signature", request=d.wire(bad))
        self.reject(folder, 7, "receipt_suffix", "noncanonical", request=q["rollback"] + b" ")
        self.reject(folder, 7, "missing_authority", "fields", request=d.wire({"action": "rollback"}))
        self.interrupt(folder, 8, "before_reply", "rollback", [3, 3])
        three = self.expect(folder, 9, "confirmed_despite_lost_reply", "observed", 3, 1, 2)
        after = self.expect(
            folder, 9, "repeat_exact_rollback", "already_committed", 3, 1, 2, request=q["rollback"]
        )
        ensure(
            three == after
            and one["current"] == three["current"]
            and one["watermark"] != three["watermark"],
            "rollback watermark",
        )
        self.reject(folder, 10, "repeat_stale_first", "sequence", request=q["first"])
        self.reject(folder, 10, "reapprove_old_highest", "version_floor", request=q["same_release"])
        self.reject(folder, 10, "older_second", "sequence", request=q["second"])
        snap3 = snapshot(folder)
        with restored((snap2[0], snap3[1])) as copy:
            healed = self.expect(copy, 11, "one_behind_healed", "recovered", 3, 1, 2)
            ensure(healed == three, "recovered head")
        for label, pair, reason in [
            ("local_two_behind", (snap1[0], snap3[1]), "history_gap"),
            ("external_behind", (snap3[0], snap2[1]), "witness_behind"),
            ("witness_missing", (snap3[0], None), "store"),
            ("history_missing", (None, snap3[1]), "store"),
        ]:
            with restored(pair) as copy:
                self.reject(copy, 11, label, reason)
        for label, db_name, sql, reason in [
            (
                "history_corrupted",
                "review.db",
                "UPDATE events SET record=zeroblob(192) WHERE seq=1",
                "history_record",
            ),
            ("same_count_wrong_head", "witness.db", "UPDATE anchor SET head='wrong'", "witness_head"),
            (
                "recovery_corrupted",
                "witness.db",
                "UPDATE anchor SET record=zeroblob(192)",
                "recovery_binding",
            ),
        ]:
            with restored((snap2[0], snap3[1]) if label == "recovery_corrupted" else snap3) as copy:
                db = sqlite3.connect(copy / db_name)
                try:
                    db.execute(sql)
                    db.commit()
                finally:
                    db.close()
                self.reject(copy, 11, label, reason)
        # Deliberately demonstrate the limitation. A matching old pair contains no independent
        # evidence that a newer state has ever existed.
        with restored(snap1) as pair:
            old = self.expect(pair, 11, "matched_snapshot_limit", "observed", 1, 1, 1)
            ensure(old == one, "matched snapshot")
        self.reject(folder, 20, "lease_expired", "lease")
        self.reject(folder, 19, "lease_rewind", "clock", request=q["rollback"])
        ensure(counts(folder) == [3, 3], "final count")
        return dict(
            slot=s.MOBILE[self.target][0],
            baseline_packet_sha256=s.MOBILE[self.target][1],
            crashes=self.crashes,
            events=self.events,
            negative_controls=self.failures,
            independent_duplicate_clients=2,
            recovered_final=three,
            matched_pair_rewind_detected=False,
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout", type=Path, required=True)
    p.add_argument("--root-sha256", required=True)
    args = p.parse_args()
    checkout = args.checkout.resolve()
    approval_data = (HERE / "approvals.json").read_bytes()
    root = (HERE / "public-root.json").read_bytes()
    ensure(args.root_sha256 == PIN == d.sha(root) and d.sha(approval_data) == PUBLIC, "fixture identity")
    approvals = json.loads(approval_data)

    def run_target(target):
        policy = s.Policy(checkout, target, root, PIN)
        versions = {}
        for v in (1, 2, 3):
            pkt = policy.past["packets"][str(v)]
            item, files = s.u.authenticate(policy.owner, target, v, pkt, s.START)
            versions[v] = dict(
                package_sha256=item.digest,
                object_sha256=d.sha(files[target + ".o"]),
                source_sha256=d.sha(files["source.hepta"]),
                core_sha256=d.sha(files["program.core.hepta"]),
            )
        ensure(
            versions[1]["object_sha256"] == policy.report["object_sha256"]
            and versions[1]["object_sha256"] != versions[2]["object_sha256"],
            "versions",
        )
        with tempfile.TemporaryDirectory(prefix=".run-", dir=HERE) as folder:
            outcome = Run(checkout, target, approvals).replay(Path(folder))
        outcome["historical_artifacts"] = versions
        return target, outcome

    with ThreadPoolExecutor(max_workers=2) as pool:
        evidence = dict(pool.map(run_target, s.MOBILE))
    print(
        json.dumps(
            dict(
                schema="hia.persist-offline.v1",
                fixture_origin=s.START,
                selector_commit=s.HEAD,
                payload_owner=s.u.OWNER,
                policy=s.POLICY,
                selector_sha256=s.SELECT,
                approval_root_sha256=PIN,
                approval_file_sha256=PUBLIC,
                historical_root_sha256=s.OLD_PIN,
                prior_proofs_sha256=s.w.EVIDENCE,
                historical_candidates_sha256=s.w.PUBLIC,
                scripts={
                    name: d.sha((HERE / name).read_bytes())
                    for name in ("state.py", "verify.py", "issue.py")
                },
                targets=evidence,
                negative_checks=sum(len(v["negative_controls"]) for v in evidence.values()),
                selector_revision=1,
                authorization_order=[1, 2, 3],
                artifact_order=[1, 2, 1],
                highest_seen=[1, 2, 2],
                prior_proofs_reused=True,
                external_witness_is_local_simulation=True,
                simultaneous_snapshot_restoration_detected=False,
                network=False,
                device=False,
                installation=False,
                target_execution=False,
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
