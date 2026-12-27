"""Static regressions for prelink.py. No linking, emulation or native code execution."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"
GATE = HERE / "prelink.py"
REV = "3a3ccca949ca6e4bf3a42240af62d63968a984bb"
WRITER = "dfec5b7a97c3dbce35b82cf329570b54fbcf7c5ffad8d224c0b61d57e317294a"
BUILDER = "09428df02fc5bf4c1699db30fbf432dcfb81071947e56af3da9273ca8902209a"
PRIOR = "94ea3b3565c2b66c0dfa02d2d23fa5590d2f8311281d06bce67408f2337e581c"
CONTRACT = "4d25cf52d7e4295615c4f50d6e4fc96692a687c0f99f6e171afc7955619fb7bd"
MAC = "arm64-apple-macos13"
DEVICE = "arm64-apple-ios16"
SIM = "arm64-apple-ios16-simulator"


def ensure(ok, label):
    if not ok:
        raise RuntimeError(label)


def digest(data):
    return sha256(data).hexdigest()


def pin(path, expected):
    raw = path.read_bytes()
    ensure(digest(raw) == expected, "fixture or tool identity mismatch")
    return raw


def patched(data, offset, value):
    out = bytearray(data)
    struct.pack_into("<I", out, offset, value)
    return bytes(out)


def encode(value):
    return json.dumps(value, sort_keys=True).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    checkout = parser.parse_args().checkout.resolve()
    sys.path.insert(0, str(HERE))
    try:
        import prelink as gate
    finally:
        sys.path.pop(0)
    checker = gate.official(checkout)
    pin(checkout / "tools/build_hia_portable_scalar.py", BUILDER)
    writer_path = checkout / "hepta/hia_machine_aarch64_macho.py"
    pin(writer_path, WRITER)
    write_object = runpy.run_path(str(writer_path))["write_macho_object"]
    prior = json.loads(pin(FIX / "prior-apple.json", PRIOR))
    ensure(prior["hepta"] == REV and prior["linker"] == "LLD 20.1.8", "wrong historical reference")
    six = pin(FIX / "weighted-six.zip", prior["archives"]["6"])
    seven = pin(FIX / "weighted-seven.zip", prior["archives"]["7"])
    contract = pin(FIX / "weighted.json", CONTRACT)
    files = gate.read_bundle(seven)
    providers = {}
    callers = {}
    results = {}
    negatives = {}
    earlier_acceptances = 0

    def reject(name, code, role, func, *args):
        ensure(name not in negatives, "duplicate check")
        try:
            func(*args)
        except gate.Rejected as e:
            detail = e.detail
            ensure(
                (detail["code"], detail["role"], detail["ok"], detail["linker_invoked"])
                == (code, role, False, False),
                f"{name} wrong rejection {detail}",
            )
            negatives[name] = dict(code=code, role=role)
        else:
            raise RuntimeError("failed open on " + name)

    def raw(t, policy, p, c):
        return gate.check_pair(t, policy, p, c, checker)

    def bundle(t, data, c):
        return gate.check_bundle(t, contract, data, c, checker)

    def cli(t, caller, archive, *options, direct=False):
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-B",
                GATE,
                "--checkout",
                checkout,
                "--target",
                t,
                "--contract",
                FIX / "weighted.json",
                "--caller",
                caller,
                "--provider" if direct else "--bundle",
                archive,
                *options,
            ],
            capture_output=True,
            timeout=15,
            check=False,
        )

    # Two independent caller layouts, one already reviewed in the historical link proof.
    for platform, row in sorted(prior["targets"].items()):
        t = row["target"]
        p = providers[t] = files[t + ".o"]
        c = callers[t] = pin(FIX / (platform + ".o"), row["caller_obj_sha256"])
        ensure(row["object_sha256"] == digest(p), "object mismatch")
        obj = raw(t, contract, p, c)
        provider_path = FIX / (platform + "-provider.o")
        ensure(provider_path.read_bytes() == p, "raw fixture mismatch")
        run = cli(t, FIX / (platform + ".o"), provider_path, direct=True)
        ensure(run.returncode == 0 and run.stdout == obj.receipt and not run.stderr, "raw CLI")
        pair = bundle(t, seven, c)
        receipt = json.loads(pair.receipt)
        selected = receipt.pop("bundle")
        ensure(
            selected["core_sha256"] == prior["core_sha256"]
            and selected["source_sha256"] == prior["source_sha256"]
            and selected["sha256"] == prior["archives"]["7"]
            and receipt == json.loads(obj.receipt),
            "selection mismatch",
        )
        ensure(
            receipt["ok"]
            and not any(
                receipt[k] for k in ("linker_invoked", "semantic_proof", "execution_authorized")
            ),
            "wrong scope",
        )
        for record in receipt["inputs"].values():
            ensure(
                record["platform_id"] == row["platform"]
                and record["minimum_os"] == str(row["minimum_os"]) + ".0.0",
                "platform",
            )
        ensure(
            receipt["inputs"]["caller"]["call"]
            == dict(offset=8, kind="ARM64_RELOC_BRANCH26", symbol="weighted"),
            "call site",
        )
        ensure(
            receipt["inputs"]["provider"]["text_sha256"] == row["object_text_sha256"], "provider text"
        )
        if t != SIM:
            ensure(bundle(t, six, c).provider == p, "six-target bundle differs")
        z = pair.zip_bytes()
        ensure(z == bundle(t, seven, c).zip_bytes(), "non-deterministic snapshots")
        with ZipFile(BytesIO(z)) as archive:
            ensure(
                archive.namelist() == ["provider.o", "caller.o", "receipt.json"]
                and archive.read("provider.o") == p
                and archive.read("caller.o") == c
                and archive.read("receipt.json") == pair.receipt,
                "snapshot mismatch",
            )
        for flags, expected in [((), pair.receipt), (("--pair-zip",), z)]:
            run = cli(t, FIX / (platform + ".o"), FIX / "weighted-seven.zip", *flags)
            ensure(run.returncode == 0 and run.stdout == expected and not run.stderr, "CLI positive")
        alt = write_object(
            c[312:332],
            [{"name": "hia_probe", "offset": 0, "size": 20, "global": True}],
            [dict(offset=8, symbol="weighted", kind="branch26", addend=0)],
            platform=platform,
        )
        policy = json.loads(contract)
        policy["targets"][t]["caller"]["sha256"] = digest(alt)
        ensure(alt != c and raw(t, encode(policy), p, alt).caller == alt, "writer acceptance")
        reject(t + "/writer_needs_own_digest", "HASH", "caller", raw, t, contract, p, alt)
        results[t] = dict(
            inputs=receipt["inputs"],
            pair_zip_sha256=digest(z),
            receipt_sha256=digest(pair.receipt),
            hepta_writer_caller_sha256=digest(alt),
            six_bundle=t != SIM,
            seven_bundle=True,
        )

    # Repeat all historical cross-platform substitutions. Even a matching repinned
    # digest cannot override the LC_BUILD_VERSION check on either role.
    crossed = []
    for event in prior["controls"]["crossed_inputs"]:
        platform, other = event["requested"], event["substitute"]
        t = prior["targets"][platform]["target"]
        u = prior["targets"][other]["target"]
        role = {"weighted.o": "provider", "probe.o": "caller"}[event["file"]]
        p = providers[u if role == "provider" else t]
        c = callers[u if role == "caller" else t]
        label = "/".join(("cross", platform, role, other))
        reject(label, "PLATFORM", role, raw, t, contract, p, c)
        policy = json.loads(contract)
        policy["targets"][t][role]["sha256"] = digest(p if role == "provider" else c)
        reject(label + "/repinned", "PLATFORM", role, raw, t, encode(policy), p, c)
        accepted = event["darwin_lld"] == "accepted_identical_output"
        ensure(accepted == ({t, u} == {SIM, DEVICE}), "prior acceptance pattern")
        earlier_acceptances += int(accepted)
        crossed.append(
            dict(
                target=t,
                substitute=u,
                role=role,
                previous_lld=event["darwin_lld"],
                current_gate="PLATFORM",
            )
        )
    ensure(len(crossed) == 12 and earlier_acceptances == 4, "historical cases")

    for t, row in results.items():
        major = int(row["inputs"]["provider"]["minimum_os"].split(".")[0])
        for role in ("provider", "caller"):
            data = (providers if role == "provider" else callers)[t]
            for label, code, offset, value in [
                ("lower", "MINIMUM_OS", 196, (major - 1) << 16),
                ("higher", "MINIMUM_OS", 196, (major + 1) << 16),
                ("patch", "MINIMUM_OS", 196, (major << 16) + 1),
                ("missing_platform", "PLATFORM", 192, 0),
                ("sdk_too_low", "SDK", 200, (major - 1) << 16),
                ("ntools", "BUILD_VERSION", 204, 1),
                ("duplicate_platform_command", "COMMANDS", 208, 50),
                ("wrong_arch", "CPU", 4, 0x01000007),
                ("arm64e", "CPU", 8, 2),
                ("not_relocatable", "MH_OBJECT", 12, 6),
            ]:
                bad = patched(data, offset, value)
                policy = json.loads(contract)
                policy["targets"][t][role]["sha256"] = digest(bad)
                reject(
                    "/".join((t, role, label)),
                    code,
                    role,
                    raw,
                    t,
                    encode(policy),
                    bad if role == "provider" else providers[t],
                    bad if role == "caller" else callers[t],
                )
            policy = json.loads(contract)
            policy["targets"][t][role]["target"] = DEVICE if t == SIM else SIM
            reject(
                t + "/" + role + "/wrong_declaration",
                "DECLARATION",
                role,
                raw,
                t,
                encode(policy),
                providers[t],
                callers[t],
            )

    p, c = providers[DEVICE], callers[DEVICE]
    for label, code, bad in [
        ("no_bl", "CALL", patched(c, 320, 0xD503201F)),
        ("branch_addend", "CALL", patched(c, 320, 0x94000001)),
        ("wrong_symbol_index", "CALL", patched(c, 340, 0x2D000001)),
        ("wrong_reloc_site", "CALL", patched(c, 336, 0)),
        ("wrong_import", "SYMBOL", c.replace(b"_weighted", b"_unlisted")),
        ("wrong_export", "SYMBOL", c.replace(b"_hia_probe", b"_bad_probe")),
        ("second_reloc", "CALLER_LAYOUT", patched(c, 164, 2)),
        ("overlap", "CALLER_LAYOUT", patched(c, 160, 312)),
        ("changed_caller", "HASH", patched(c, 312, 0xD503201F)),
    ]:
        reject("caller/" + label, code, "caller", raw, DEVICE, contract, p, bad)
    reject("provider/changed", "HASH", "provider", raw, DEVICE, contract, patched(p, 320, 0xD503201F), c)
    reject(
        "provider/wrong_export",
        "BINDER",
        "provider",
        raw,
        DEVICE,
        contract,
        p.replace(b"_weighted", b"_unlisted"),
        c,
    )
    reject("provider/short", "INPUT", "provider", raw, DEVICE, contract, p[:5], c)
    reject("target/unsupported", "DECLARATION", "target", raw, "aarch64-linux-android", contract, p, c)
    reject(
        "contract/duplicate",
        "DUPLICATE_KEY",
        "contract",
        raw,
        DEVICE,
        b'{"schema":"duplicate",' + contract[1:],
        p,
        c,
    )
    for key, value in [("minimum_os", "15.0"), ("platform", "ios-simulator")]:
        policy = json.loads(contract)
        policy["targets"][DEVICE][key] = value
        reject("contract/" + key, "DECLARATION", "contract", raw, DEVICE, encode(policy), p, c)

    reject("bundle/no_simulator", "BUNDLE_TARGET", "bundle", bundle, SIM, six, callers[SIM])
    reject("bundle/truncated", "BUNDLE", "bundle", bundle, DEVICE, seven[:-1], c)
    reject("bundle/trailing_byte", "BUNDLE", "bundle", bundle, DEVICE, seven + b"x", c)
    duplicate = seven.replace(b"x86_64-pc-windows-msvc.obj", b"x86_64-unknown-linux-gnu.o")
    reject("bundle/duplicate_name", "BUNDLE", "bundle", bundle, DEVICE, duplicate, c)
    # Central directory first entry flags the content as compressed. Reject before any data read.
    cd = struct.unpack_from("<I", seven, len(seven) - 6)[0]
    modified = bytearray(seven)
    struct.pack_into("<H", modified, cd + 10, 8)
    reject("bundle/compression", "BUNDLE", "bundle", bundle, DEVICE, bytes(modified), c)
    for name in ("source.hepta", "program.core.hepta"):
        reject(
            "bundle/" + name,
            "SOURCE",
            "bundle",
            bundle,
            DEVICE,
            gate.canonical_bundle({**files, name: files[name] + b" "}),
            c,
        )
    for name, code in [
        ("backend", "MANIFEST"),
        ("path", "MANIFEST"),
        ("sha256", "MANIFEST_HASH"),
        ("common_text", "COMMON_TEXT"),
        ("object_substitution", "PLATFORM"),
    ]:
        changed = dict(files)
        manifest = json.loads(files["manifest.json"])
        row = manifest["objects"][DEVICE]
        if name == "common_text":
            manifest["common_text"]["sha256"] = "0" * 64
        elif name == "object_substitution":
            changed[DEVICE + ".o"] = providers[SIM]
            row["sha256"] = digest(providers[SIM])
        else:
            row[name] = manifest["objects"][SIM][name]
        changed["manifest.json"] = encode(manifest)
        reject(
            "bundle/" + name,
            code,
            "provider" if code == "PLATFORM" else "bundle",
            bundle,
            DEVICE,
            gate.canonical_bundle(changed),
            c,
        )

    for label, caller, archive, code, role in [
        ("bad_caller", "ios-simulator.o", "weighted-seven.zip", "PLATFORM", "caller"),
        ("missing_input", "missing.o", "weighted-seven.zip", "INPUT", "caller"),
        ("not_bundle", "ios.o", "ios.o", "BUNDLE", "bundle"),
    ]:
        run = cli(DEVICE, FIX / caller, FIX / archive, "--pair-zip")
        err = json.loads(run.stderr)
        ensure(
            run.returncode == 2
            and not run.stdout
            and (err["code"], err["role"]) == (code, role)
            and not err["ok"]
            and not err["linker_invoked"],
            "CLI fail closed",
        )
        negatives["cli/" + label] = dict(code=code, role=role)

    report = dict(
        schema="hia.apple-prelink-regression.v1",
        reference_revision=REV,
        prior_apple_sha256=PRIOR,
        prior_archives=prior["archives"],
        contract_sha256=CONTRACT,
        gate_sha256=digest(GATE.read_bytes()),
        sources_checked={
            **gate.CHECKERS,
            "hia_machine_aarch64_macho.py": WRITER,
            "tools/build_hia_portable_scalar.py": BUILDER,
        },
        targets=results,
        crossed=crossed,
        previous_linker=prior["linker"],
        previous_accepted_identical_output=earlier_acceptances,
        negative_count=len(negatives),
        counts_by_code=dict(Counter(r["code"] for r in negatives.values())),
        controls=negatives,
        linker_invoked=False,
        execution=False,
        semantic_proof=False,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
