"""Export verified native preparation bytes for a later frozen source commit.

This reads an exact clean checkout and the unchanged source-derivation workflow's
preparation artifacts. It neither edits the checkout nor creates a commit. A
new distribution and all original cold/installation gates must run on the later
frozen commit. Preparation receipts are observations, not execution proofs.
"""
from pathlib import Path
from hashlib import sha1
import argparse
import json
import re
import stat
import struct
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import capture_hia_native_preparation_products as capture

CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
METADATA = "docs/HIA_NATIVE_SELFHOST_METADATA.json"
PROTECTED = ("examples/hia_bootstrap/agent_journal.hepta",) + tuple(
    "examples/hia_bootstrap/release_stage_" + name + ".hiastd"
    for name in (
        "background_core", "background_rank", "generation_frontend",
        "generation_prepare", "generation_root", "generation_sidecar",
        "llvm_budget", "llvm_engine", "llvm_public", "proof",
        "service_slot_lease", "service_slot_lease_entry", "value", "value_extension",
    )
)
require = capture.require
pin = capture.pin


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def checked_path(value):
    require(type(value) is str, "source path must be a string")
    capture.relative_parts(value)
    return value


def freeze(source, derivation, expected_head, output):
    source, derivation, output = map(Path, (source, derivation, output))
    require(re.fullmatch("[0-9a-f]{40}", expected_head) is not None, "exact base commit required")
    for path in (source, derivation, output):
        require(path.is_absolute() and ".." not in path.parts, "absolute directory required")
    require(not output.is_relative_to(source) and not output.is_relative_to(derivation),
            "freeze output must be outside both input directories")
    identity = capture._identity(source, expected_head)
    require(identity["tracked_status"] == "", "freeze requires a clean source checkout")
    products = derivation / "preparation-products"
    preparation = derivation / "preparation"
    with capture.SourceTree(source) as base, capture.SourceTree(products) as saved, \
            capture.SourceTree(preparation) as prep:
        authority_raw = base.read(capture.AUTHORITY)[0]
        require(pin(authority_raw) == capture.AUTHORITY_PIN, "complete reviewed authority differs")
        paths = capture._json(authority_raw)["paths"]
        require(len(paths) == 1910 and paths == sorted(set(paths)), "native authority inventory differs")
        names = sorted([*paths, *capture.DEVELOPMENT])
        report_raw = saved.read("report.json", capture.MAXIMUM_RECEIPT_BYTES)[0]
        report = capture._json(report_raw)
        require(report["schema"] == capture.SCHEMA and report["status"] == "captured"
                and report["complete_preparation_snapshot"] is True
                and report["base_commit"] == expected_head and not report["missing_paths"]
                and not report["mode_changed_sources"], "incomplete or foreign preparation capture")
        for field in ("source_identity_before", "source_identity_after"):
            require(report[field]["head"] == identity["head"]
                    and report[field]["tree"] == identity["tree"], "captured source identity differs")
        require(report["source_identity_before"] == report["source_identity_after"],
                "source changed during preparation capture")
        receipts = {}
        for name in capture.RECEIPTS:
            raw = saved.read("preparation-" + name, capture.MAXIMUM_RECEIPT_BYTES)[0]
            require(pin(raw) == report["receipts"][name]
                    and raw == prep.read(name, capture.MAXIMUM_RECEIPT_BYTES)[0],
                    "preparation receipt bytes differ")
            receipts[name] = raw
        before = capture._pin_map(receipts["before-source-pins.json"], names, allow_missing=())
        after = capture._pin_map(receipts["after-source-pins.json"], names, allow_missing=())
        observed = saved.read("observed-source-pins.json", capture.MAXIMUM_RECEIPT_BYTES)[0]
        require(pin(observed) == report["observed_source_pins"]
                and capture._json(observed) == after, "observed source pins differ")
        prepared = capture._json(receipts["report.json"])
        require(prepared["schema"] == "hepta.hia.current-native-source-preparation.v1"
                and prepared["passed"] is True and prepared["base_commit"] == expected_head
                and prepared["frontend_vm_profile"] == "inline-read-guarded-word-c2-v1"
                and prepared["source_count"] == 1910 and prepared["phase_count"] == 60
                and prepared["qualification_nodes"] == 479890
                and prepared["plan_regeneration_twice_exact"] is True
                and prepared["development_authoring"] is True
                and prepared["whole_cold_qualified"] is False
                and prepared["whole_native_delivery_qualified"] is False,
                "preparation does not match the original current author profile")
        _, _, tracked = capture._committed_inputs(
            source, derivation / "source-input", identity, paths, before, authority_raw)

        def read_committed(name):
            # Git status can hide changes through index flags or core.filemode.
            # Bind every base read actually used below to the selected HEAD,
            # rather than trusting an observation's independent SHA/blob fields.
            raw, info = base.read(name)
            mode = "100755" if info.st_mode & stat.S_IXUSR else "100644"
            entry = tracked.get(name)
            require(entry is not None and entry[1] == "blob"
                    and entry[0] == mode and entry[2] == blob(raw),
                    "committed base bytes or Git mode differ: " + name)
            return raw, info

        require(read_committed(capture.AUTHORITY)[0] == authority_raw,
                "committed source authority differs")
        changes = {name for name in names if before[name] != after[name]}
        for field, domain in (("changed_sources", paths),
                              ("changed_development_artifacts", capture.DEVELOPMENT)):
            require(set(prepared[field]) == changes.intersection(domain)
                    and set(report["actual_" + field]) == changes.intersection(domain),
                    "declared changes differ from complete source pins")
        require(CONTRACT in changes, "preparation did not produce a new native contract")
        require(not changes.intersection(PROTECTED), "preparation changed a retained journal or release repair")
        expected_products = changes | set(capture.DEVELOPMENT) | {capture.DEVELOPMENT_ALIAS}
        rows = report["files"]
        require(type(rows) is list and len(rows) == len(expected_products)
                and {checked_path(row["path"]) for row in rows} == expected_products,
                "captured products differ from the exact author domain")
        payloads, members, modes = {}, set(), {}
        for row in rows:
            name, member = row["path"], row["member"]
            require(type(member) is str and re.fullmatch("product-[0-9]{6}\\.bin", member)
                    and member not in members, "invalid or duplicate flat product member")
            members.add(member)
            raw = saved.read(member)[0]
            old_raw, info = read_committed(name)
            mode = "100755" if info.st_mode & stat.S_IXUSR else "100644"
            require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")}
                    and blob(raw) == row["git_blob"] and row["git_mode"] == mode
                    and row["mode_changed"] is False and row["before"] == pin(old_raw)
                    and row["changed"] is (raw != old_raw), "captured product bytes or mode differ")
            require(row["kind"] == ("development_alias" if name == capture.DEVELOPMENT_ALIAS
                    else "development" if name in capture.DEVELOPMENT else "native"),
                    "captured product kind differs")
            payloads[name], modes[name] = raw, mode
        require(payloads[capture.DEVELOPMENT_ALIAS] == payloads.get(
                capture.ALIAS_NATIVE_SOURCE, read_committed(capture.ALIAS_NATIVE_SOURCE)[0]),
                "admission-policy alias differs from native source")
        candidate = {}
        for name in names:
            raw = read_committed(name)[0]
            require(pin(raw) == before[name], "committed source differs from the complete before snapshot")
            chosen = payloads.get(name, raw)
            require(pin(chosen) == after[name], "candidate differs from the complete after snapshot")
            candidate[name] = after[name]["sha256"]
        old_contract = capture._json(read_committed(CONTRACT)[0])
        new_contract = capture._json(payloads[CONTRACT])
        expected_contract = json.loads(json.dumps(old_contract))
        expected_contract["source_identity"]["files"] = {
            name: candidate[name] for name in paths if name != CONTRACT}
        require(new_contract == expected_contract, "native contract changed metadata or does not bind actual sources")
        native = prep.read("native-contract-producer.stdout", capture.MAXIMUM_RECEIPT_BYTES)[0]
        require(native == payloads[CONTRACT] and pin(native) == prepared["native_contract"],
                "frozen contract is not the captured native producer output")
        calls = [row for row in prepared["calls"] if row.get("label") == "native-contract-producer"]
        require(len(calls) == 1 and calls[0]["returncode"] == 0 and calls[0]["stdout"] == pin(native),
                "native producer observation is absent or failed")
        wire = prep.read("contract-producer-input.hiascg")[0]
        metadata = payloads.get(METADATA, read_committed(METADATA)[0])
        inventory = b"HIASPI01" + struct.pack("<Q", len(paths)) + b"".join(
            struct.pack("<Q", len(name.encode("ascii")))
            + bytes.fromhex(before[name]["sha256"] if name == CONTRACT else candidate[name])
            + name.encode("ascii") for name in paths)
        expected_wire = b"HIASCG01" + struct.pack("<3Q", len(metadata), len(inventory), 0) + metadata + inventory
        require(wire == expected_wire and calls[0]["input"] == pin(wire),
                "native producer input does not bind the actual candidate inventory")
        changed = sorted(name for name, raw in payloads.items() if raw != read_committed(name)[0])
        require(set(report["tracked_changed_paths"]) == set(changed), "tracked source changes differ from export")
        publications, output_rows = [], []
        for index, name in enumerate(changed):
            member, raw = f"source-{index:06d}.bin", payloads[name]
            publications.append((member, raw))
            output_rows.append({"path": name, "member": member, "git_mode": modes[name],
                                "git_blob": blob(raw), **pin(raw)})
        for reader in (base, saved, prep):
            reader.verify()
    require(capture._identity(source, expected_head) == identity, "source changed during freeze review")
    result = {"schema": "hepta.hia.native-source-freeze-inputs.v1", "passed": True,
              "base": identity, "preparation_capture": pin(report_raw), "files": output_rows,
              "native_contract": pin(native), "source_count": len(paths),
              "source_modified": False, "commit_created": False,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "scope": "observed native preparation bytes; freeze and independently derive a new distribution"}
    capture.publish_new(output, [*publications, ("freeze.json", encoded(result))])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--derivation", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(freeze(args.source, args.derivation, args.expected_head, args.output), sort_keys=True))


if __name__ == "__main__":
    main()
