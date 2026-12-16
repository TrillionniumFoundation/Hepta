"""Control data for owned-input admission; never execute an installed product.

All successful records made here are synthetic unit data. They are not native
production, installation or qualification receipts. Native launch functions
are forbidden throughout every test, including the positive data readbacks.
"""
import ast
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("hia_native_owned_inputs_under_test", ROOT / "tools/hia_native_owned_inputs.py")
owned = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(owned)
HEAD = "a" * 40


def control_package(members, *, collection=True):
    """Build two tiny protocol records as inert bytes, not executable fixtures."""
    volume = bytearray(b"HIAREL01" + struct.pack("<2Q", len(members), 0))
    records = []
    for name, mode, raw in sorted(members):
        encoded = name.encode()
        volume += struct.pack("<3Q", len(encoded), mode, len(raw)) + encoded
        records.append((encoded, mode, raw, len(volume)))
        volume += raw
    if not collection:
        return bytes(volume)
    manifest_size = 128 + sum(72 + len(name) for name, unused_mode, unused_raw, unused_offset in records)
    header = bytearray(b"HIASET01" + struct.pack("<7Q", 1, 1, len(records), manifest_size,
                                               manifest_size + len(volume), sum(len(row[2]) for row in records), 0))
    header += struct.pack("<4Q", manifest_size, len(volume), 0, len(records)) + sha256(volume).digest()
    for name, mode, raw, offset in records:
        header += struct.pack("<5Q", len(name), mode, len(raw), 0, offset) + sha256(raw).digest() + name
    return bytes(header + volume)


def control_producers(*, release_format="collection"):
    """Small complete data shapes to exercise rejection and binding rules."""
    payload_name = "examples/hia_bootstrap/control.hepta"
    source_bytes = {payload_name: b"UNIT CONTROL DATA; NOT AN EXECUTABLE HIA PROGRAM\n"}
    names = sorted((owned.AUTHORITY, owned.CONTRACT, payload_name))
    source_bytes[owned.AUTHORITY] = owned.json_bytes({"schema": "hepta.hia.native-source-authority.v1", "paths": names})
    catalog = []
    for index in range(60):
        catalog.append({"id": "unit-" + str(index), "kind": "reference" if index == 0 else "base" if index == 1 else "qualification",
                        "family": "", "label": "", "node_count": index + 1,
                        "plan_sha256": sha256(("UNIT PLAN " + str(index)).encode()).hexdigest()})
    scheduler = {"archive_workers": 1, "max_pending_archives": 2, "max_unsealed_phases": 4, "phase_workers": 2}
    contract = {"profile": "unit-control-only-never-production",
                "source_identity": {"files": {name: sha256(raw).hexdigest() for name, raw in source_bytes.items()}},
                "native_cold_qualification": {"schema": "hepta.hia.selfhost-cold-replay.v2", "checks": sorted(owned.COLD_CHECKS),
                    "qualification_wall_limit_seconds": 180, "cleanup_wall_limit_seconds": 3,
                    "phase_plan_catalog": catalog, "scheduler": scheduler}}
    source_bytes[owned.CONTRACT] = owned.json_bytes(contract)
    rows = {name: owned.pin(raw) for name, raw in source_bytes.items()}
    packet = owned.make_source_manifest(rows)
    compiler = b"UNIT INERT B3 DATA; NOT NATIVE CODE"
    b3 = owned.pin(compiler)
    generations = {"B0": owned.pin(b"UNIT B0"), "B1": b3, "B2": b3, "B3": b3,
                   "M1": owned.pin(b"UNIT M1"), "M2": owned.pin(b"UNIT M2"), "M3": owned.pin(b"UNIT M2")}
    phases = [dict(row, returncode=0, nodes_retained=row["node_count"], cleanup_complete=True, sealed=True,
                   archive_sha256=sha256(b"UNIT ARCHIVE").hexdigest(), journal_sha256=sha256(b"UNIT JOURNAL").hexdigest())
              for row in catalog]
    cold = {"schema": "hepta.hia.selfhost-cold-replay.v2", "status": "NATIVE_COLD_SELFHOST_REPLAY_PASS", "returncode": 0,
            "profile": contract["profile"], "source_manifest": {name: row["sha256"] for name, row in rows.items()},
            "checks": {name: True for name in owned.COLD_CHECKS}, "qualification_wall_limit_seconds": 180,
            "cleanup_wall_limit_seconds": 3, "nested_wall_elapsed_ns": 1, "cleanup_wall_elapsed_ns": 0,
            "qualification_families": {name: {"original": True, "modified": True} for name in owned.COLD_FAMILIES},
            "phases": phases, "scheduler": dict(scheduler, peak_phase_workers=1, peak_archive_workers=1,
                peak_pending_archives=0, peak_unsealed_phases=1), "seed_sha256": generations["B0"]["sha256"],
            "generation_sha256": [b3["sha256"]] * 3,
            "modified_generation_sha256": [generations[name]["sha256"] for name in ("M1", "M2", "M3")]}
    members = [("hia-release-build", 0o500, b"UNIT INERT RELEASE ENTRY"),
               ("hia-source-build", 0o500, b"UNIT INERT SOURCE BUILDER")]
    package = control_package(members, collection=release_format == "collection")
    exporter = b"UNIT INERT EXPORTER"
    post_receipt = b"HIASBOK1" + struct.pack("<7Q", 1, 1, len(rows), 2, len(packet), 1, 0) + sha256(packet).digest() + sha256(b"UNIT TOOL MANIFEST").digest()
    chain = {"schema": "hepta.hia.current-native-production-chain.v1", "source_head": HEAD,
             "passed": True, "whole_cold_qualified": True, "native_product_construction_installation_and_rebuild": True,
             "installed_whole_source_rebuild_passed": True, "source_pins_preserved": True,
             "qualification_wall_limit_seconds": 180, "cleanup_wall_limit_seconds": 3,
             "ordinary_release_timeout_seconds": 1800, "release_format": release_format,
             "source_count": len(rows), "cold": owned.pin(owned.json_bytes(cold)), "generations": generations,
             "post_bootstrap": {"source_manifest": owned.pin(packet), "receipt": owned.pin(post_receipt),
                                "installed": {name: owned.pin(raw) for name, mode, raw in members}},
             "ordinary_release": dict(owned.pin(package), files=len(members), source_attested=True, receipt=owned.pin(b"UNIT OUTPUT")),
             "installation": {"member_count": len(members), "all_member_bytes_modes_and_identities_match": True,
                              "receipts": {"install": owned.pin(b"UNIT OUTPUT"), "verify": owned.pin(b"UNIT OUTPUT")}},
             "installed_rebuild": dict(owned.pin(package), receipt=owned.pin(b"UNIT OUTPUT")),
             "commands": [{"label": label, "returncode": 0, "observer_timeout_seconds": seconds,
                 "leader_terminal": True, "process_group_terminal": True, "terminal": True, "native_descendants_only": True,
                 "stdout": owned.pin(b"UNIT OUTPUT"), "stderr": owned.pin(b"")} for label, seconds in owned.CHAIN_STAGES]}
    chain["commands"][0]["stdout"] = chain["cold"]
    chain["commands"][1]["stdout"] = owned.pin(post_receipt)
    construction = {"schema": "hepta.hia.public-native-production-construction.v1", "source_head": HEAD,
                    "passed": True, "current_source_hashes_preserved": True, "no_python_or_host_compiler_descendant": True,
                    "leader_terminal": True, "process_group_terminal": True, "terminal": True,
                    "target_or_successor_compiler_used": False, "returncode": 0,
                    "stdout": owned.pin(b"UNIT" + bytes(124)), "stderr": owned.pin(b""),
                    "native_qualification_limit_seconds": 180, "native_cleanup_limit_seconds": 3,
                    "native_nested_ns": 1, "native_cleanup_ns": 0, "source_count": len(rows),
                    "source_manifest": owned.pin(packet), "installed": {"hia-cold-source-export": owned.pin(exporter)},
                    "stages": [{"id": i, "nodes": i + 1, "plan_sha256": sha256(b"UNIT PLAN").hexdigest(),
                                "receipt": owned.pin(bytes(64)), "journal": owned.pin(b"UNIT JOURNAL")} for i in range(7)],
                    "total_nodes": 28}
    return {"chain": chain, "construction": construction, "sources": source_bytes, "packet": packet,
            "cold": cold, "compiler": compiler, "members": members, "package": package, "exporter": exporter}


def admit(data, *, head=HEAD, chain_sha=None, construction_sha=None, refresh_cold_commitment=True):
    chain = deepcopy(data["chain"])
    if refresh_cold_commitment:
        chain["cold"] = owned.pin(owned.json_bytes(data["cold"]))
        chain["commands"][0]["stdout"] = chain["cold"]
    chain_raw, construction_raw = map(owned.json_bytes, (chain, data["construction"]))
    return owned.admit_producers(chain_raw, construction_raw, data["packet"], owned.json_bytes(data["cold"]),
        data["compiler"], data["sources"][owned.AUTHORITY], data["sources"][owned.CONTRACT], expected_head=head,
        chain_sha256=owned.pin(chain_raw)["sha256"] if chain_sha is None else chain_sha,
        construction_sha256=owned.pin(construction_raw)["sha256"] if construction_sha is None else construction_sha)


def inert_owned_tree(parent, data):
    """Write only synthetic non-ELF control bytes for the read-only verifier."""
    root = Path(parent) / "owned"
    root.mkdir(mode=0o700)
    source_prefix = "project/source/"
    controls_raw = {"compiler": data["compiler"], "cold": owned.json_bytes(data["cold"]),
                    "source_manifest": data["packet"], "chain_receipt": owned.json_bytes(data["chain"]),
                    "construction_receipt": owned.json_bytes(data["construction"]), "exporter": data["exporter"]}
    native_root = "depot/" + sha256(data["package"]).hexdigest()
    files = {source_prefix + name: (raw, 0o400) for name, raw in data["sources"].items()}
    files.update({owned.CONTROL_PATHS[role]: (raw, 0o500 if role == "exporter" else 0o400)
                  for role, raw in controls_raw.items()})
    files.update({native_root + "/" + name: (raw, mode) for name, mode, raw in data["members"]})
    directories = {".": 0o700}
    for relative, (raw, mode) in sorted(files.items()):
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        for directory in target.parents:
            if directory == root:
                break
            directory.chmod(0o700)
            directories[directory.relative_to(root).as_posix()] = 0o700
        with target.open("xb") as handle:
            handle.write(raw)
        target.chmod(mode)
    controls = {role: dict(path=owned.CONTROL_PATHS[role], mode=0o500 if role == "exporter" else 0o400, **owned.pin(raw))
                for role, raw in controls_raw.items()}
    value = {"schema": owned.SCHEMA, "profile": owned.PROFILE, "release_format": data["chain"]["release_format"],
             "basis": {"source_head": HEAD, "chain_receipt": owned.pin(controls_raw["chain_receipt"]),
                       "construction_receipt": owned.pin(controls_raw["construction_receipt"])},
             "native_root": native_root, "source_root": "project/source", "controls": controls,
             "source_count": len(data["sources"]), "package": dict(owned.pin(data["package"]), members=len(data["members"]), volumes=1),
             "members": {name: dict(mode=mode, **owned.pin(raw)) for name, mode, raw in data["members"]},
             "directories": directories, "ordinary_collection_member_limit": 384,
             "worker_package_byte_limit": owned.MAX_PACKAGE, "qualification_seconds": 1830, "cleanup_seconds": 3,
             "owned_rebuild_qualified": False, "production_activated": False}
    raw = owned.json_bytes(value)
    (root / owned.MANIFEST_NAME).write_bytes(raw)
    (root / owned.MANIFEST_NAME).chmod(0o400)
    return root, sha256(raw).hexdigest(), value


class OwnedInputControls(unittest.TestCase):
    def setUp(self):
        self.blockers = [patch.object(owned, "run_small", side_effect=AssertionError("unit data must never launch a native product")),
                         patch.object(owned, "native_export", side_effect=AssertionError("unit data must never run source export")),
                         patch.object(owned.subprocess, "Popen", side_effect=AssertionError("unit data must never spawn a process")),
                         patch.object(owned.subprocess, "run", side_effect=AssertionError("unit data must never spawn a process"))]
        self.calls = [block.start() for block in self.blockers]
        for block in self.blockers:
            self.addCleanup(block.stop)
        self.addCleanup(self.no_native_calls)

    def no_native_calls(self):
        for call in self.calls:
            self.assertEqual(call.call_count, 0)

    def rejected(self, data):
        with self.assertRaises((ValueError, KeyError, TypeError)):
            admit(data)

    def test_complete_synthetic_admission_never_grants_native_qualification(self):
        for release_format in ("collection", "package"):
            with self.subTest(release_format=release_format):
                data = control_producers(release_format=release_format)
                result = admit(data)
                self.assertEqual(result["sources"], {name: owned.pin(raw) for name, raw in data["sources"].items()})
                self.assertIs(result["new_native_qualification_granted"], False)

    def test_external_head_and_each_receipt_pin_are_required(self):
        data = control_producers()
        for head in (None, "", "b" * 40, "0" * 40, "A" * 40, True):
            with self.subTest(head=head), self.assertRaises(ValueError):
                admit(data, head=head)
        for kwargs in ({"chain_sha": "b" * 64}, {"construction_sha": "b" * 64}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                admit(data, **kwargs)

    def test_matching_claimed_heads_do_not_replace_the_external_head(self):
        data = control_producers()
        data["chain"]["source_head"] = data["construction"]["source_head"] = "b" * 40
        self.rejected(data)

    def test_rewriting_a_receipt_cannot_replace_its_retained_original_commitment(self):
        for role, argument in (("chain", "chain_sha"), ("construction", "construction_sha")):
            with self.subTest(role=role):
                data = control_producers()
                original = sha256(owned.json_bytes(data[role])).hexdigest()
                data[role]["changed_after_external_capture"] = True
                with self.assertRaises(ValueError):
                    admit(data, **{argument: original})

    def test_every_ordinary_success_flag_is_required(self):
        for key in ("passed", "whole_cold_qualified", "native_product_construction_installation_and_rebuild",
                    "installed_whole_source_rebuild_passed", "source_pins_preserved"):
            for value in (False, 1, None):
                with self.subTest(key=key, value=value):
                    data = control_producers(); data["chain"][key] = value; self.rejected(data)

    def test_ordinary_command_cleanup_and_bounds_cannot_be_shortened(self):
        for index in range(len(owned.CHAIN_STAGES)):
            for key, value in (("returncode", 65), ("returncode", False), ("terminal", False),
                               ("process_group_terminal", False), ("native_descendants_only", False),
                               ("observer_timeout_seconds", 999999)):
                with self.subTest(index=index, key=key, value=value):
                    data = control_producers(); data["chain"]["commands"][index][key] = value; self.rejected(data)
        data = control_producers(); data["chain"]["commands"].pop(); self.rejected(data)

    def test_terminal_stage_flags_cannot_replace_the_actual_product_receipt_links(self):
        for index in range(1, len(owned.CHAIN_STAGES)):
            with self.subTest(index=index):
                data = control_producers(); data["chain"]["commands"][index]["stdout"] = owned.pin(b"UNRELATED OUTPUT"); self.rejected(data)
        data = control_producers(); data["chain"]["installed_rebuild"]["sha256"] = "b" * 64; self.rejected(data)
        data = control_producers(); data["chain"]["ordinary_release"]["source_attested"] = False; self.rejected(data)

    def test_derived_owned_report_cannot_replace_frozen_ordinary_receipt(self):
        for key in ("ordinary_chain_receipt", "owned_inputs", "owned_inputs_prepared", "owned_rebuild_qualified"):
            with self.subTest(key=key):
                data = control_producers(); data["chain"][key] = False; self.rejected(data)

    def test_construction_must_be_complete_and_same_source(self):
        for key, value in (("source_head", "b" * 40), ("passed", False), ("terminal", False),
                           ("current_source_hashes_preserved", False), ("target_or_successor_compiler_used", True),
                           ("returncode", 1), ("native_nested_ns", 180000000001), ("native_cleanup_ns", 3000000001),
                           ("total_nodes", 27), ("source_count", 2)):
            with self.subTest(key=key):
                data = control_producers(); data["construction"][key] = value; self.rejected(data)
        data = control_producers(); data["construction"]["stages"].pop(); self.rejected(data)
        data = control_producers(); data["construction"]["stages"][1]["id"] = 0; self.rejected(data)

    def test_every_cold_check_is_strictly_true(self):
        for key in sorted(owned.COLD_CHECKS):
            for value in (False, 1):
                with self.subTest(key=key, value=value):
                    data = control_producers(); data["cold"]["checks"][key] = value; self.rejected(data)

    def test_cold_deadlines_and_actual_fixed_points_remain_required(self):
        for key, value in (("qualification_wall_limit_seconds", 181), ("cleanup_wall_limit_seconds", 4),
                           ("nested_wall_elapsed_ns", 180000000001), ("cleanup_wall_elapsed_ns", 3000000001),
                           ("returncode", False), ("status", "PARTIAL")):
            with self.subTest(key=key):
                data = control_producers(); data["cold"][key] = value; self.rejected(data)
        data = control_producers(); data["compiler"] += b"CHANGED"; self.rejected(data)
        data = control_producers(); data["chain"]["generations"]["M3"] = data["chain"]["generations"]["B3"]; self.rejected(data)

    def test_all_sixty_phases_and_nineteen_families_are_required(self):
        data = control_producers(); data["cold"]["phases"].pop(); self.rejected(data)
        data = control_producers(); data["cold"]["phases"][1]["id"] = data["cold"]["phases"][0]["id"]; self.rejected(data)
        data = control_producers(); data["cold"]["qualification_families"].pop("capacity"); self.rejected(data)
        data = control_producers(); data["cold"]["qualification_families"]["capacity"]["original"] = 1; self.rejected(data)
        data = control_producers(); data["cold"]["phases"][0]["node_count"] = True; self.rejected(data)
        for key, value in (("nodes_retained", 0), ("returncode", 65), ("sealed", False), ("cleanup_complete", False)):
            with self.subTest(key=key):
                data = control_producers(); data["cold"]["phases"][-1][key] = value; self.rejected(data)

    def test_scheduler_bound_cannot_be_replaced_by_a_boolean_or_larger_limit(self):
        for key, value in (("archive_workers", True), ("peak_phase_workers", True), ("peak_phase_workers", 3), ("peak_archive_workers", 2),
                           ("peak_pending_archives", 3), ("peak_unsealed_phases", 5)):
            with self.subTest(key=key):
                data = control_producers(); data["cold"]["scheduler"][key] = value; self.rejected(data)

    def test_source_map_is_complete_and_receipt_bound(self):
        data = control_producers(); data["packet"] += b"trailing"; self.rejected(data)
        data = control_producers(); data["chain"]["source_count"] = 2; self.rejected(data)
        data = control_producers(); data["sources"][owned.AUTHORITY] += b" "; self.rejected(data)
        data = control_producers(); data["sources"][owned.CONTRACT] += b" "; self.rejected(data)
        data = control_producers(); data["cold"]["source_manifest"].pop(owned.AUTHORITY); self.rejected(data)

    def test_external_cold_commitment_is_not_replaced_during_admission(self):
        data = control_producers(); data["chain"]["cold"]["sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            admit(data, refresh_cold_commitment=False)

    def test_duplicate_json_keys_are_rejected(self):
        with self.assertRaises(ValueError):
            owned.read_json(b'{"passed":false,"passed":true}')
        with self.assertRaises(ValueError):
            owned.read_json(b'{"value":NaN}')

    def test_collection_and_legacy_package_read_complete_members(self):
        for release_format in ("package", "collection"):
            with self.subTest(release_format=release_format):
                data = control_producers(release_format=release_format)
                rows, description = owned.release_members(data["package"], sha256(data["package"]).hexdigest(), release_format)
                self.assertEqual(description["volumes"], 1)
                self.assertEqual({name: {key: row[key] for key in ("bytes", "sha256", "mode")} for name, row in rows.items()},
                                 {name: dict(mode=mode, **owned.pin(raw)) for name, mode, raw in data["members"]})

    def test_package_internal_digests_extents_and_tail_are_not_just_whole_hash_checks(self):
        for release_format in ("package", "collection"):
            data = control_producers(release_format=release_format)
            corrupted = [data["package"] + b"tail", data["package"][:-1]]
            if release_format == "collection":
                changed = bytearray(data["package"]); changed[96] ^= 1; corrupted.append(bytes(changed))
            for raw in corrupted:
                with self.subTest(release_format=release_format, bytes=len(raw)), self.assertRaises(ValueError):
                    owned.release_members(raw, sha256(raw).hexdigest(), release_format)

    def test_preparation_refuses_missing_success_before_transport_or_output(self):
        data = control_producers(); data["chain"]["passed"] = False
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); chain = root / "ordinary.json"; construction = root / "construction.json"
            chain.write_bytes(owned.json_bytes(data["chain"])); chain.chmod(0o400)
            construction.write_bytes(owned.json_bytes(data["construction"]))
            with self.assertRaises(ValueError):
                owned.prepare(chain, sha256(chain.read_bytes()).hexdigest(), construction,
                    sha256(construction.read_bytes()).hexdigest(), expected_head=HEAD,
                    output=root / "must-not-exist", evidence=root / "no-evidence")
            self.assertFalse((root / "must-not-exist").exists())
            self.assertFalse((root / "no-evidence").exists())

    def test_positive_owned_readback_is_data_only_and_arguments_stay_owned(self):
        for release_format in ("package", "collection"):
            with self.subTest(release_format=release_format), tempfile.TemporaryDirectory() as directory:
                root, commitment, value = inert_owned_tree(directory, control_producers(release_format=release_format))
                result = owned.verify(root, commitment, expected_head=HEAD)
                self.assertIs(result["full_owned_tree_verified"], True)
                self.assertIs(result["native_source_verified_by_this_call"], False)
                self.assertIs(result["owned_rebuild_qualified"], False)
                command = owned.rebuild_arguments(root, commitment, expected_head=HEAD, output=Path(directory) / "new-output")
                self.assertEqual(command[1::2], ["--output", "--compiler", "--cold-report", "--source", "--timeout-seconds"])
                self.assertEqual(command[-1], "1800")
                for index in (0, 4, 6, 8):
                    self.assertTrue(Path(command[index]).is_relative_to(root))

    def test_native_members_keep_the_original_large_member_domain(self):
        # Exercise the actual verifier's size-policy selection with small inert
        # files, then check exact integer bounds without allocating huge data.
        with tempfile.TemporaryDirectory() as directory:
            data = control_producers()
            root, commitment, value = inert_owned_tree(directory, data)
            with patch.object(owned, "capture", wraps=owned.capture) as capture_spy, \
                    patch.object(owned, "content_pin", wraps=owned.content_pin) as pin_spy:
                owned.verify(root, commitment, expected_head=HEAD)
            native_prefix = str(root / value["native_root"]) + "/"
            source_prefix = str(root / "project/source") + "/"
            native_reads = [call for call in capture_spy.call_args_list if str(call.args[0]).startswith(native_prefix)]
            source_reads = [call for call in capture_spy.call_args_list if str(call.args[0]).startswith(source_prefix)]
            self.assertEqual(len(native_reads), 2 * len(data["members"]))
            self.assertTrue(source_reads)
            self.assertTrue(all(call.args[1] == 268435456 for call in native_reads))
            self.assertTrue(all(call.args[1] == 67108864 for call in source_reads))
            native_pins = [owned.pin(raw) for unused_name, unused_mode, raw in data["members"]]
            member_checks = [call for call in pin_spy.call_args_list if call.args[0] in native_pins]
            self.assertEqual(len(member_checks), len(native_pins))
            self.assertTrue(all(call.kwargs.get("maximum") == 268435456 for call in member_checks))
        for size in (67108864, 67108865, 268435456):
            with self.subTest(size=size):
                declared = {"bytes": size, "sha256": "b" * 64}
                self.assertEqual(owned.content_pin(declared, maximum=268435456), declared)
        with self.assertRaises(ValueError):
            owned.content_pin({"bytes": 268435457, "sha256": "b" * 64}, maximum=268435456)

    def test_owned_manifest_requires_independent_pin_and_expected_head(self):
        with tempfile.TemporaryDirectory() as directory:
            root, commitment, unused = inert_owned_tree(directory, control_producers())
            for pin_value, head in (("b" * 64, HEAD), (commitment, "b" * 40)):
                with self.subTest(pin=pin_value, head=head), self.assertRaises(ValueError):
                    owned.verify(root, pin_value, expected_head=head)

    def test_rewritten_owned_pins_do_not_replace_the_original_producer_tools(self):
        # A caller may select a newly pinned manifest; producer relationships
        # still have to agree. Rewriting a local leaf and its immediate hash
        # cannot relabel another compiler/exporter/builder as the original one.
        for role in ("compiler", "exporter", "source-builder", "chain_receipt"):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as directory:
                root, unused_commitment, value = inert_owned_tree(directory, control_producers())
                if role == "source-builder":
                    leaf = root / value["native_root"] / "hia-source-build"
                    row = value["members"]["hia-source-build"]
                else:
                    row = value["controls"][role]
                    leaf = root / row["path"]
                raw = leaf.read_bytes() + b" "
                leaf.chmod(0o600); leaf.write_bytes(raw); leaf.chmod(row["mode"])
                row.update(owned.pin(raw))
                manifest = root / owned.MANIFEST_NAME
                rewritten = owned.json_bytes(value)
                manifest.chmod(0o600); manifest.write_bytes(rewritten); manifest.chmod(0o400)
                with self.assertRaises(ValueError):
                    owned.verify(root, sha256(rewritten).hexdigest(), expected_head=HEAD)

    def test_owned_role_paths_cannot_escape_the_installation(self):
        for role in ("compiler", "source_root", "native_root"):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as directory:
                root, unused_commitment, value = inert_owned_tree(directory, control_producers())
                if role == "compiler": value["controls"][role]["path"] = "../outside/B3.flat"
                else: value[role] = "../outside"
                raw = owned.json_bytes(value)
                manifest = root / owned.MANIFEST_NAME
                manifest.chmod(0o600); manifest.write_bytes(raw); manifest.chmod(0o400)
                with self.assertRaises(ValueError):
                    owned.verify(root, sha256(raw).hexdigest(), expected_head=HEAD)
        name = b"../outside/source.hepta"
        packet = (b"HIASXM01" + struct.pack("<3Q", 1, 1, 0)
                  + struct.pack("<2Q", len(name), 1) + sha256(b"x").digest() + name)
        with self.assertRaises(ValueError): owned.source_manifest(packet)

    def test_owned_source_bytes_mode_and_complete_inventory_are_verified(self):
        mutations = ("bytes", "mode", "missing", "extra-file", "extra-directory", "symlink", "hardlink")
        for mutation in mutations:
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root, commitment, unused = inert_owned_tree(directory, control_producers())
                leaf = root / "project/source/examples/hia_bootstrap/control.hepta"
                if mutation == "bytes":
                    leaf.chmod(0o600); leaf.write_bytes(b"changed"); leaf.chmod(0o400)
                elif mutation == "mode": leaf.chmod(0o600)
                elif mutation == "missing": leaf.unlink()
                elif mutation == "extra-file": (root / "extra").write_bytes(b"extra")
                elif mutation == "extra-directory": (root / "extra-directory").mkdir()
                elif mutation == "symlink":
                    external = Path(directory) / "elsewhere"; external.write_bytes(leaf.read_bytes()); leaf.unlink(); leaf.symlink_to(external)
                else: os.link(leaf, Path(directory) / "shared-source-inode")
                with self.assertRaises((ValueError, OSError)):
                    owned.verify(root, commitment, expected_head=HEAD)

    def test_rebuild_argument_output_must_be_new_and_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root, commitment, unused = inert_owned_tree(directory, control_producers())
            for output in (root, root / "nested", Path(directory)):
                with self.subTest(output=str(output)), self.assertRaises(ValueError):
                    owned.rebuild_arguments(root, commitment, expected_head=HEAD, output=output)
            alias = Path(directory) / "alias"
            alias.symlink_to(root, target_is_directory=True)
            with self.assertRaises(ValueError):
                owned.rebuild_arguments(root, commitment, expected_head=HEAD, output=alias / "new-output")

    def test_frozen_receipt_is_exclusive_immutable_and_not_a_final_report(self):
        data = control_producers()
        ordinary = owned.json_bytes(data["chain"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ordinary-chain.receipt.json"
            owned.create(path, ordinary)
            data["chain"]["owned_inputs_prepared"] = True
            self.assertEqual(path.read_bytes(), ordinary)
            self.assertEqual(path.stat().st_mode & 0o777, 0o400)
            with self.assertRaises(FileExistsError): owned.create(path, owned.json_bytes(data["chain"]))
        self.assertNotIn(b"owned_inputs", ordinary)

    def test_chain_freezes_original_before_owned_result_and_keeps_rebuild_open(self):
        text = (ROOT / "tools/hia_native_cold_chain.py").read_text()
        nodes = list(ast.walk(ast.parse(text)))
        calls = [node for node in nodes if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
        created = [node for node in calls if isinstance(node.func.value, ast.Name) and node.func.value.id == "owned_inputs"
                   and node.func.attr == "create"]
        prepared = [node for node in calls if isinstance(node.func.value, ast.Name) and node.func.value.id == "owned_inputs"
                    and node.func.attr == "prepare"]
        self.assertEqual(len(created), 1); self.assertEqual(len(prepared), 1)
        self.assertLess(created[0].lineno, prepared[0].lineno)
        self.assertIn("ordinary-chain.receipt.json", text)
        claims = [keyword.value for node in calls for keyword in node.keywords if keyword.arg == "owned_rebuild_qualified"]
        self.assertEqual(len(claims), 1); self.assertIs(ast.literal_eval(claims[0]), False)
        self.assertNotIn("owned_inputs.rebuild(", text)

    def test_extended_chain_cannot_publish_success_before_owned_preparation(self):
        text = (ROOT / "tools/hia_native_cold_chain.py").read_text()
        tree = ast.parse(text)
        cold_only = [node for node in ast.walk(tree) if isinstance(node, ast.If)
                     and isinstance(node.test, ast.Attribute) and node.test.attr == "stop_after_cold"]
        self.assertEqual(len(cold_only), 1)
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
        prepare = [node for node in calls if isinstance(node.func, ast.Attribute)
                   and isinstance(node.func.value, ast.Name) and node.func.value.id == "owned_inputs"
                   and node.func.attr == "prepare"]
        self.assertEqual(len(prepare), 1)
        final_successes = [node for node in calls if isinstance(node.func, ast.Attribute)
                           and isinstance(node.func.value, ast.Name) and node.func.value.id == "report"
                           and node.func.attr == "update"
                           and any(keyword.arg == "passed" and isinstance(keyword.value, ast.Constant)
                                   and keyword.value.value is True for keyword in node.keywords)
                           and not cold_only[0].lineno <= node.lineno <= cold_only[0].end_lineno]
        self.assertEqual(len(final_successes), 1)
        self.assertGreater(final_successes[0].lineno, prepare[0].end_lineno)
        self.assertIn("ordinary_result = dict(report, passed=True)", text)
        self.assertIn("owned_inputs.json_bytes(ordinary_result)", text)
        self.assertIn("CURRENT_NATIVE_ORDINARY_CHAIN_PASS", text)
        self.assertNotIn("CURRENT_NATIVE_COLD_INSTALL_REBUILD_CHAIN_PASS", text)

    def test_owned_module_and_tests_are_in_distribution_manifest(self):
        manifest = (ROOT / "MANIFEST.in").read_text().splitlines()
        for name in ("tools/hia_native_owned_inputs.py", "tests/test_hia_native_owned_inputs.py", "docs/HIA_NATIVE_OWNED_INPUTS.md"):
            self.assertEqual(manifest.count("include " + name), 1)
        tree = ast.parse((ROOT / "tools/hia_native_sdist.py").read_text())
        declarations = [node.value for node in tree.body if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == "FRONTEND_MODULES" for target in node.targets)]
        self.assertEqual(len(declarations), 1)
        self.assertIn("tools/hia_native_owned_inputs.py", ast.literal_eval(declarations[0]))


if __name__ == "__main__":
    unittest.main()
