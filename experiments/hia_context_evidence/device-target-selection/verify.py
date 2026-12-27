"""Replay only pinned local fixtures. Python IPC transports review bytes on anonymous pipes."""

from __future__ import annotations

import argparse
from collections import Counter
from itertools import permutations
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import select_review as s
finally:
    sys.path.pop(0)

PIN = "e9fa4035e8bc47a979ffd3c2624b80d7703f8bf11a963b578f7311a7993e01d9"
REG = "0bd8275193fafa321f14a113ba26307ff83c62369fa824988a74da3846abe7cf"
OLD = "a7e6a78055ff2b3d0a955e97a34d13b08886b68c85a6c67ed022672ee7f9143a"
IOS = "arm64-apple-ios16"
SIM = IOS + "-simulator"
ARM = "aarch64-unknown-linux-gnu"
START = 1798286400


def ensure(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def encode(value):
    return json.dumps(value, sort_keys=True).encode()


def verify_layouts(r):
    """Tie reviewed page policy to retained static-link observations. No linker call."""
    evidence = {}
    for name in ("six-linux-link", "six-android-link", "six-apple-proof", "six-windows-link"):
        proof = json.loads(
            s.pinned(HERE.parent / name / "observed.json", r.matrix["records"][name], 4 * s.LIMIT)
        )
        ensure(proof["hepta"] == s.HEAD and proof["archives"] == r.matrix["archives"], name)
        evidence[name] = proof
    checks = {}
    for t, rec in r.matrix["targets"].items():
        proof = evidence[rec["receipt"]]
        p = r.policy["profiles"][t]
        allowed = p["page_bytes"]
        if t in s.gate.TARGETS:
            platform, n, major = s.gate.TARGETS[t]
            row = proof["targets"][platform]
            ensure(
                row["object_sha256"] == rec["object_sha256"]
                and n == row["platform"]
                and major == p["minimum"] == row["minimum_os"]
                and allowed == [16384],
                "apple floor",
            )
            checks[t] = "exact LC_BUILD_VERSION and local 16 KiB review policy"
        elif t == s.WIN:
            row = proof["pair"]["provider"]
            ensure(
                proof["object_sha256"] == rec["object_sha256"]
                and row["export_rva"] == 4096
                and row["image_bytes"] % 4096 == 0
                and allowed == [4096],
                "PE layout",
            )
            checks[t] = "test DLL section layout and local 4 KiB policy"
        elif t == s.ANDROID:
            ensure(
                proof["object_sha256"] == rec["object_sha256"]
                and proof["probe_triple"] == "aarch64-linux-android" + str(p["minimum"]),
                "Android API",
            )
            for row in proof["layouts"].values():
                ensure(sorted(map(int, row["pages"])) == allowed, "Android page set")
                for page in allowed:
                    ranges = row["pages"][str(page)]
                    ensure(
                        len(ranges) == 3
                        and all(a % page == b % page == 0 and a < b for a, b in ranges)
                        and all(x[1] <= y[0] for x, y in zip(ranges, ranges[1:])),
                        "Android pages",
                    )
            checks[t] = "recorded non-overlapping PT_LOAD ranges in both link modes"
        else:
            target = proof["targets"][t]
            row = target["linked"]
            align = row["page_alignment"]
            ensure(
                target["object_sha256"] == rec["object_sha256"]
                and row["imports"] == p["imports"] == ["abort"]
                and row["relro_covers_rw"]
                and all(align % page == 0 for page in allowed),
                "GNU alignment",
            )
            checks[t] = f"local allowed page sizes divide recorded p_align {align}, host abort required"
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    checkout = parser.parse_args().checkout.resolve()
    r = s.inputs(checkout, PIN)
    receiver = s.inputs(checkout, PIN)
    layout_checks = verify_layouts(r)
    historical = json.loads(s.pinned(HERE.parent / "device-loopback" / "observed.json", OLD))
    ensure(
        historical["clock_origin"] == START and historical["tools"]["hepta"] != s.HEAD,
        "version control",
    )
    raw = s.pinned(HERE / "registrations.json", REG)
    reg = json.loads(raw)
    six_path = HERE.parent / "six-qual" / "weighted-six.zip"
    seven_path = HERE.parent / "six-qual" / "weighted-seven.zip"
    archive = {6: six_path.read_bytes(), 7: seven_path.read_bytes()}
    params = dict(now=START + 1, revision=1)
    profiles = r.policy["profiles"]
    offers = reg["offers"]
    ensure(len(offers) == 10 and len(profiles) == 7, "fixtures")
    chosen = {}
    per_slot = []
    failed = {}

    def reject(label, code, fn, *args, **kwargs):
        ensure(label not in failed, "duplicate control")
        try:
            fn(*args, **kwargs)
        except (s.Refused, s.gate.Rejected) as e:
            got = e.detail["code"]
            if got == "no_candidate" and len(e.detail["excluded"]) == 1:
                got = next(iter(e.detail["excluded"].values()))
            ensure(got == code, f"{label}: wanted {code} got {got}")
            failed[label] = code
        else:
            raise RuntimeError("unrefused control " + label)

    def registration(*rows):
        return encode(dict(reg, offers=list(rows)))

    def alone(t):
        return next(row for row in offers if r.policy["slots"][row["slot"]]["target"] == t)

    # Source ZIP for each job comes from the independent six-qual build, byte-checked
    # against the locally retained approved replica under platform-contract.
    cases = []
    for count, bundle in archive.items():
        with ZipFile(BytesIO(bundle)) as z:
            for t in sorted(profiles):
                if count not in r.matrix["targets"][t]["bundles"]:
                    reject(
                        "missing_simulator", "missing_target", r.select, bundle, raw, target=t, **params
                    )
                    continue
                choice = r.select(bundle, raw, target=t, **params)
                report = json.loads(choice.receipt)
                slot = report["decision"]["chosen"]
                packet = choice.packet()
                direct = z.read(choice.path)
                ensure(
                    choice.provider == direct and choice.path == t + (".obj" if t == s.WIN else ".o"),
                    "path",
                )
                replay = receiver.recheck(
                    packet, slot, bundle, raw, target=t, now=START + 2, revision=1
                )
                ensure(
                    replay == choice
                    and not any(
                        report[k] for k in ("signed_release", "installed", "execution_authorized")
                    ),
                    "recheck",
                )
                with ZipFile(BytesIO(packet)) as pair:
                    expected = {choice.path: direct, "review.json": choice.receipt}
                    if t in s.gate.TARGETS:
                        expected["caller.o"] = (s.FIX / (s.gate.TARGETS[t][0] + ".o")).read_bytes()
                    ensure(
                        len(pair.namelist()) == len(expected)
                        and {k: pair.read(k) for k in pair.namelist()} == expected,
                        "delivery bytes",
                    )
                if count == 7:
                    chosen[t] = choice
                cases.append(
                    dict(
                        bundle=count,
                        target=t,
                        slot=slot,
                        object_sha256=s.digest(direct),
                        path=choice.path,
                        packet_sha256=s.digest(packet),
                    )
                )
            for row in offers:
                t = r.policy["slots"][row["slot"]]["target"]
                if count == 6 and t == SIM:
                    continue
                choice = r.select(bundle, registration(row), **params)
                result = json.loads(choice.receipt)
                ensure(result["target"] == t and result["decision"]["chosen"] == row["slot"], "auto")
                per_slot.append(
                    dict(bundle=count, target=t, slot=row["slot"], page=row["device"]["page_bytes"])
                )
    ensure(len(cases) == 13 and len(per_slot) == 19, "selection count")
    b = archive[7]
    for t, u in permutations(chosen, 2):
        first, second = chosen[t], chosen[u]
        if t in s.gate.TARGETS:
            code = "PLATFORM" if u in s.gate.TARGETS else "CPU"
        elif t == s.WIN:
            code = "coff"
        else:
            code = "object_identity" if {t, u} == {ARM, s.ANDROID} else "elf"
        reject(f"object/{u}/as/{t}", code, r.verify_object, t, second.provider, first.caller)
        slot = json.loads(first.receipt)["decision"]["chosen"]
        reject(
            f"packet/{u}/as/{t}",
            "packet_mismatch",
            receiver.recheck,
            second.packet(),
            slot,
            b,
            raw,
            target=t,
            **params,
        )
    for t, u in permutations(s.gate.TARGETS, 2):
        reject(
            f"caller/{u}/as/{t}", "PLATFORM", r.verify_object, t, chosen[t].provider, chosen[u].caller
        )
    for t, profile in profiles.items():
        row = alone(t)
        device = row["device"]
        for name, code, value in [
            ("abi", "platform", "unsupported"),
            ("os", "platform", "unknown"),
            ("cpu", "platform", "unknown"),
            ("format", "platform", "unknown"),
            ("bits", "platform", 64.0),
            ("endian", "platform", "big"),
            ("version_kind", "platform", "other"),
            ("version", "os_version", profile["minimum"] - 1),
            ("page_bytes", "page", 8192),
            ("provides", "imports", ["other"]),
        ]:
            reject(
                f"device/{t}/{name}",
                code,
                r.select,
                b,
                registration(dict(row, device=dict(device, **{name: value}))),
                **params,
            )
        low = dict(row, device=dict(device, version=profile["minimum"]))
        ensure(r.select(b, registration(low), **params).provider == chosen[t].provider, "OS floor")
        wrong = alone(IOS if t != IOS else SIM)
        reject(
            f"device/{t}/foreign_slot",
            "slot_target",
            r.select,
            b,
            registration(dict(row, device=wrong["device"])),
            **params,
        )
    a = alone(s.ANDROID)
    for name, code, changes in [
        ("declined", "consent", dict(volunteer=False)),
        ("execute", "consent", dict(scope="execute")),
        ("approval", "local_approval", dict(policy_sha256="0" * 64)),
        ("unsigned_hint", "fields", dict(proof=True)),
        ("old_worker", "tools", dict(tools=historical["tools"])),
        ("builder", "tools", dict(tools=dict(a["tools"], builder_sha256="0" * 64))),
        ("replaced_commit", "tools", dict(tools=dict(a["tools"], hepta=historical["tools"]["hepta"]))),
        ("lease_duration", "lease", dict(expires=START + 21)),
        ("obsolete_epoch", "epoch", dict(epoch=0)),
        ("boolean_epoch", "epoch", dict(epoch=True)),
        ("minimum_revision", "version", dict(review_floor=2)),
        ("ceiling", "version", dict(review_ceiling=0)),
        ("full", "capacity", dict(busy=8)),
        ("higher_capacity", "capacity", dict(capacity=16)),
        ("page_change", "page", dict(device=dict(a["device"], page_bytes=16384))),
    ]:
        reject("registration/" + name, code, r.select, b, registration(dict(a, **changes)), **params)
    reject("no_offer", "no_candidate", r.select, b, registration(), **params)
    reject("duplicate", "duplicate_slot", r.select, b, registration(a, a), **params)
    reject("multiple_targets", "ambiguous_target", r.select, b, raw, **params)
    reject("other_target", "requested_target", r.select, b, registration(a), target=IOS, **params)
    reject("bad_approval_pin", "approval_pin", s.inputs, checkout, "0" * 64)
    for name, code, options in [
        ("unsupported", "target", dict(target="anything")),
        ("new_revision", "revision", dict(revision=2)),
        ("old_revision", "revision", dict(revision=0)),
        ("boolean_units", "units", dict(units=True)),
        ("stale_lease", "lease", dict(now=START + 20)),
        ("expired_policy", "approval_time", dict(now=START + 3600)),
        ("early", "approval_time", dict(now=START - 1)),
    ]:
        reject(name, code, r.select, b, registration(a), **{**params, **options})

    android = chosen[s.ANDROID]
    packet = android.packet()
    slot = json.loads(android.receipt)["decision"]["chosen"]
    for name, data in [
        ("truncated", packet[:-1]),
        ("appended", packet + b"x"),
        ("object", packet.replace(android.provider, b"1" * len(android.provider))),
        ("other_zip", r.select(archive[6], raw, target=s.ANDROID, **params).packet()),
    ]:
        reject(
            "received/" + name,
            "packet_mismatch",
            receiver.recheck,
            data,
            slot,
            b,
            raw,
            target=s.ANDROID,
            **params,
        )
    reject(
        "received/other_slot",
        "wrong_recipient",
        receiver.recheck,
        packet,
        "slot-06",
        b,
        raw,
        target=s.ANDROID,
        **params,
    )
    reject(
        "received/expired",
        "no_candidate",
        receiver.recheck,
        packet,
        slot,
        b,
        raw,
        target=s.ANDROID,
        now=START + 20,
        revision=1,
    )
    increased = registration(*(dict(row, busy=7) if row["slot"] == slot else row for row in offers))
    changed = r.select(b, increased, target=s.ANDROID, **params)
    old_choice = json.loads(android.receipt)["decision"]
    new_choice = json.loads(changed.receipt)["decision"]
    ensure(old_choice["chosen"] == "slot-05" and new_choice["chosen"] == "slot-06", "rank")
    reject(
        "received/load_change",
        "wrong_recipient",
        receiver.recheck,
        packet,
        slot,
        b,
        increased,
        target=s.ANDROID,
        **params,
    )
    files = s.gate.read_bundle(b)
    m = json.loads(files["manifest.json"])
    files[IOS + ".o"] = chosen[SIM].provider
    m["objects"][IOS]["sha256"] = s.digest(files[IOS + ".o"])
    files["manifest.json"] = encode(m)
    for name, data in [
        ("reserialized_mislabel", s.gate.canonical_bundle(files)),
        ("truncated", b[:-1]),
        ("trailing", b + b"x"),
        ("review_packet", packet),
        ("changed_source", b.replace(files["source.hepta"], b"0" * len(files["source.hepta"]))),
    ]:
        reject("bundle/" + name, "bundle_not_approved", r.select, data, raw, **params)

    # Two isolated Python interpreters exchange exact packet bytes through stdin/stdout.
    cmd = [
        sys.executable,
        "-I",
        "-S",
        "-B",
        HERE / "select_review.py",
        "--checkout",
        checkout,
        "--approval-sha256",
        PIN,
        "--revision",
        "1",
        "--registrations",
        HERE / "registrations.json",
        "--bundle",
        seven_path,
        "--target",
        s.ANDROID,
        "--fixture-time",
        str(START + 1),
    ]
    sender = subprocess.run([*cmd, "--output-zip"], capture_output=True, timeout=15, check=True)
    ensure(sender.stdout == packet and not sender.stderr, "sender")
    receive = [*cmd, "--local-slot", slot, "--recheck", "-"]
    checked = subprocess.run(receive, input=sender.stdout, capture_output=True, timeout=15, check=True)
    ensure(checked.stdout == android.receipt and not checked.stderr, "receiver")
    bad = subprocess.run(receive, input=sender.stdout + b"x", capture_output=True, timeout=15)
    ensure(
        bad.returncode == 2 and not bad.stdout and json.loads(bad.stderr)["code"] == "packet_mismatch",
        "receiver refused",
    )
    failed["cli/receiver_suffix"] = "packet_mismatch"
    print(
        json.dumps(
            dict(
                schema="hia.offline.selection-regressions.v1",
                hepta=s.HEAD,
                approval_sha256=PIN,
                registrations_sha256=REG,
                matrix_sha256=s.MATRIX_PIN,
                selector_sha256=s.digest((HERE / "select_review.py").read_bytes()),
                archives=r.matrix["archives"],
                historical_registration_control_sha256=OLD,
                fixture_origin=START,
                slots=len(offers),
                cases=cases,
                unambiguous_single_slot=per_slot,
                page_evidence=layout_checks,
                refreshed_load=[old_choice, new_choice],
                ipc=dict(target=s.ANDROID, bytes=len(packet), exact_receipt=True, python_processes=2),
                negative_count=len(failed),
                refusals=dict(Counter(failed.values())),
                controls=failed,
                network=False,
                physical_device=False,
                signature_authorization=False,
                installed=False,
                program_execution=False,
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
