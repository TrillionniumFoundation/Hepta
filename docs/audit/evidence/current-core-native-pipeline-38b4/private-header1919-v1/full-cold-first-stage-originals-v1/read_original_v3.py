"""Standard-library-only full original ZIP reader; original product FAIL stays FAIL."""
import hashlib
import json
import pathlib
import stat
import time
import traceback
import zipfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parent
ARCHIVE = ROOT / "original.zip"
OUT = ROOT / "full-readback-v3"
SOURCE = "352d4edc034859c31fc18eb33c47b36e7d79ee65"
TREE = "6af70ab8737fd0326fb34ca4b0a5728c84902939"
RUNNER = "33159db330d73d9477ca18a9ae307f66de2222c8"
RUNNER_TREE = "c1751c8df89a9aa1e9bc59e5d40fce08b00f11b1"
ARCHIVE_PIN = dict(bytes=239584296,
    sha256="d088eb8d51943872e50c68bdd3c7282d18f51593960de882586dd457aca7a7ca",
    git_blob="5b38dfa82210db94c2f8114370fd9d3d17606623")
OLD_ARCHIVE_PIN = dict(bytes=111495575,
    sha256="4a30feab898b3b38bd45d228c84d85fc8ebd0c3c7331c533ce96219f2a29eb8a",
    git_blob="bc2adca859ca28cfd5a6b6d2a34a53b2340d65e8")
PIN_KEYS = ("bytes", "sha256", "git_blob")


def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())


def file_pin(path):
    size = path.stat().st_size
    h = hashlib.sha256()
    g = hashlib.sha1(b"blob " + str(size).encode() + b"\0")
    n = 0
    with path.open("rb") as f:
        while block := f.read(1048576):
            n += len(block)
            h.update(block)
            g.update(block)
    assert n == size
    return dict(bytes=n, sha256=h.hexdigest(), git_blob=g.hexdigest())


def same_pin(actual, expected, keys=PIN_KEYS):
    assert all(actual[k] == expected[k] for k in keys), (actual, expected, keys)


def physical(path):
    s = path.stat(follow_symlinks=False)
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_mode, s.st_uid, s.st_nlink]


def write_json(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    assert not path.exists(), str(path)
    path.write_bytes(raw)
    return pin(raw)


def tree_hash(rows):
    root = {}
    for row in rows:
        parts = pathlib.PurePosixPath(row["path"]).parts
        assert parts and all(p not in ("", ".", "..") for p in parts)
        branch = root
        for part in parts[:-1]:
            branch = branch.setdefault(part, {})
        assert parts[-1] not in branch
        branch[parts[-1]] = (row["mode"], row["git_blob"])
    def digest(node):
        contents = []
        order = sorted(node, key=lambda k: (k + ("/" if isinstance(node[k], dict) else "")).encode())
        for name in order:
            item = node[name]
            mode, sha = ("40000", digest(item)) if isinstance(item, dict) else item
            contents.append(mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(sha))
        raw = b"".join(contents)
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return digest(root)


def main():
    start = time.monotonic_ns()
    OUT.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.audit.cold1919-original-data-readback.v1", "status": "READBACK_FAIL",
              "run_id": 49869637611, "job_id": 153676067273, "run_attempt": 1,
              "artifact_id": 17034424864, "source_head": SOURCE, "source_tree": TREE,
              "original_product_result": "FAIL", "product_executed": False,
              "post_installed_stages_executed": False}
    try:
        before = physical(ARCHIVE)
        archive_pin = file_pin(ARCHIVE)
        assert archive_pin == ARCHIVE_PIN
        report["archive"] = archive_pin
        manifest, selected = [], []
        with zipfile.ZipFile(ARCHIVE) as z:
            infos = z.infolist()
            names = [x.filename for x in infos]
            assert len(names) == len(set(names)) == 2043
            assert sum(x.file_size for x in infos) == 997019822
            for info in infos:
                path = pathlib.PurePosixPath(info.filename)
                assert not path.is_absolute() and ".." not in path.parts
                assert not info.is_dir() and not info.flag_bits & 1
                mode = info.external_attr >> 16
                assert not stat.S_ISLNK(mode)
                h = hashlib.sha256()
                g = hashlib.sha1(b"blob " + str(info.file_size).encode() + b"\0")
                n = crc = 0
                keep = (info.filename.startswith(("inputs/", "observation/"))
                        or info.filename in ["chain/qualification.json", "chain/full-cold.exec.trace",
                            "chain/full-cold.resources.jsonl", "chain/cold/process-owner.receipt",
                            "chain/cold/source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
                            "chain/cold/source/docs/HIA_COLD_PLAN_CATALOG.json"])
                destination = OUT / "selected" / info.filename
                if keep:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                output = destination.open("xb") if keep else None
                try:
                    with z.open(info) as f:
                        while block := f.read(1048576):
                            h.update(block); g.update(block)
                            crc = zlib.crc32(block, crc); n += len(block)
                            if output is not None:
                                output.write(block)
                finally:
                    if output is not None:
                        output.close()
                assert n == info.file_size and crc == info.CRC, info.filename
                item = dict(path=info.filename, bytes=n, sha256=h.hexdigest(), git_blob=g.hexdigest(),
                            crc32=f"{crc:08x}", compressed_bytes=info.compress_size,
                            archive_mode=mode, mode=stat.S_IMODE(mode))
                manifest.append(item)
                if keep:
                    assert file_pin(destination) == {k: item[k] for k in PIN_KEYS}
                    selected.append(item)
            by_name = {x["path"]: x for x in manifest}
            def data(name):
                raw = z.read(name)
                same_pin(pin(raw), by_name[name])
                return raw
            def obj(name):
                return json.loads(data(name))
            def compressed(name):
                d = zlib.decompressobj(31)
                expanded = d.decompress(data(name)) + d.flush()
                assert d.eof and not d.unused_data and not d.unconsumed_tail
                return expanded
            original = obj("observation/RESULT.json")
            chain = obj("chain/qualification.json")
            assert original["schema"] == "hepta.audit.exact-native-cold-first-stage-actions.v1"
            assert original["status"] == "FAIL" and original["source_head"] == SOURCE
            assert original["source_tree"] == TREE
            assert original["state_before"] == original["state_after"]
            assert original["state_before"]["head"] == SOURCE and original["state_before"]["tree"] == TREE
            assert original["state_before"]["status"] == ""
            assert original["runner_before"] == original["runner_after"]
            assert original["runner_before"]["head"] == RUNNER
            assert original["runner_before"]["tree"] == RUNNER_TREE
            assert original["postflight_errors"] == [] and original["changed_sources"] == []
            for key in ["source_unchanged", "source_physical_unchanged", "source_state_unchanged",
                        "runner_unchanged", "all_captured_inputs_attempted", "restoration_complete",
                        "restored_all_members_and_directories_unchanged"]:
                assert original[key] is True, key
            for key in ["source_modified", "whole_cold_qualified", "whole_native_delivery_qualified",
                        "prior_qualification_transferred", "preseed_reexecuted", "preparation_reexecuted",
                        "construction_reexecuted", "export_reexecuted",
                        "ordinary_native_release_install_verify_rebuild_passed"]:
                assert original[key] is False, key
            source_data, physical_data = [], []
            for which in ("before", "after"):
                declaration = original[f"source_{which}"]
                raw = compressed("observation/" + declaration["path"])
                same_pin(pin(raw), declaration, ("bytes", "sha256"))
                rows = json.loads(raw)
                assert len(rows) == declaration["files"] == 11465
                assert sum(x["bytes"] for x in rows) == declaration["source_bytes"] == 727659582
                assert declaration["errors"] == declaration["unknown"] == []
                assert len({x["path"] for x in rows}) == len(rows)
                for row in rows:
                    assert row["matches_git"] is True and row["git_blob"] == row["expected_git_blob"]
                    assert row["mode"] in ("100644", "100755")
                    assert row["actual_mode"] == int(row["mode"], 8) & 0o7777
                assert tree_hash(rows) == TREE
                source_data.append({x["path"]: x for x in rows})
                pd = declaration["physical_source"]
                p_name = "observation/" + pd["path"]
                same_pin(by_name[p_name], pd["compressed"], ("bytes", "sha256"))
                p_raw = compressed(p_name)
                same_pin(pin(p_raw), pd, ("bytes", "sha256"))
                p_rows = json.loads(p_raw)
                assert len(p_rows) == pd["files"] == 11465 and set(p_rows) == set(source_data[-1])
                for path, stamp in p_rows.items():
                    assert len(stamp) == 8 and all(type(x) is int for x in stamp)
                    assert stat.S_ISREG(stamp[5]) and stamp[7] == 1
                    assert stamp[2] == source_data[-1][path]["bytes"]
                    assert stat.S_IMODE(stamp[5]) == source_data[-1][path]["actual_mode"]
                physical_data.append(p_rows)
            assert source_data[0] == source_data[1] and physical_data[0] == physical_data[1]
            report["source_maps"] = dict(files=11465, bytes=727659582, tree=TREE,
                complete_content_before_after_equal=True, complete_physical_before_after_equal=True,
                original_physical_identity_transferred=False)
            capture = original["captured_inputs_before"]
            assert capture == original["captured_inputs_after"] and len(capture) == 3982
            source_prefix = original["source"].rstrip("/") + "/"
            captured_sources = 0
            for path, row in capture.items():
                stamp = row["physical_stamp"]
                assert len(stamp) == 8 and all(type(x) is int for x in stamp)
                assert stat.S_ISREG(stamp[5]) and stamp[7] == 1
                assert stamp[2] == row["bytes"] and stat.S_IMODE(stamp[5]) == row["mode"]
                if path.startswith(source_prefix):
                    rel = path[len(source_prefix):]
                    same_pin(row, source_data[0][rel])
                    assert stamp == physical_data[0][rel]
                    captured_sources += 1
            assert captured_sources == 1922
            restoration = obj("observation/RESTORATION.json")
            same_pin(by_name["observation/RESTORATION.json"], original["restoration"], ("bytes", "sha256"))
            original_manifest = obj("inputs/ORIGINAL_MEMBER_MANIFEST.json")
            assert restoration["artifact"] == original_manifest["archive"] == OLD_ARCHIVE_PIN
            assert restoration["original_run_id"] == original_manifest["run_id"] == 49852873575
            assert original_manifest["artifact_id"] == 17027807379
            assert len(restoration["files"]) == original_manifest["member_count"] == 2051
            assert restoration["bytes"] == original_manifest["expanded_bytes"] == 466899580
            original_members = {x["path"]: x for x in original_manifest["members"]}
            assert len(original_members) == 2051
            assert restoration["directories"] == original["restored_directories_after"]
            for row in restoration["files"]:
                old = original_members[row["path"]]
                same_pin(row, old)
                assert row["mode"] == old["mode"]
                actual = capture[restoration["root"] + "/" + row["path"]]
                assert all(actual[k] == row[k] for k in (*PIN_KEYS, "mode", "physical_stamp"))
            assert restoration["explicit_new_physical_identity"] is True
            for key in ["native_executed", "source_reexecuted", "old_physical_identity_reused",
                        "original_report_bytes_changed"]:
                assert restoration[key] is False
            report["capture_and_restoration"] = dict(captured_files=len(capture), captured_source_files=captured_sources,
                before_after_full_entries_equal=True, original_supplier_members=2051,
                original_supplier_bytes=466899580, original_supplier_manifest_matched=True,
                restored_physical_capture_and_directories_unchanged=True,
                original_supplier_zip_reread_in_this_reader=False)
            authority = obj("chain/cold/source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json")
            authority_paths = authority["paths"]
            assert authority["schema"] == "hepta.hia.native-source-authority.v1"
            assert len(authority_paths) == len(set(authority_paths)) == 1919
            prefix = "chain/cold/source/"
            native_members = {x["path"][len(prefix):]: x for x in manifest if x["path"].startswith(prefix)}
            assert set(native_members) == set(authority_paths)
            native_bytes = 0
            for path, row in native_members.items():
                same_pin(row, source_data[0][path]); native_bytes += row["bytes"]
            assert native_bytes == 352285107
            report["actual_cold_native_source"] = dict(paths=1919, bytes=native_bytes,
                every_actual_file_fully_read=True, every_actual_file_matches_source_map=True)
            phases = obj("chain/cold/source/docs/HIA_COLD_PLAN_CATALOG.json")
            assert len(phases) == 60 and len({x["id"] for x in phases}) == 60
            assert sum(x["node_count"] for x in phases) == 479890
            phase_rows = []
            for phase in phases:
                path = "examples/hia_bootstrap/cold_plans/" + phase["id"] + ".hiacases"
                assert native_members[path]["sha256"] == phase["plan_sha256"]
                name = "chain/cold/qualification/" + phase["id"]
                phase_rows.append(dict(phase=phase, plan=native_members[path],
                    journal=by_name.get(name + "/evidence.hiaqj"), archive=by_name.get(name + ".hiaqar"),
                    semantic_completion_verified=False))
            journal_n = sum(x["journal"] is not None for x in phase_rows)
            archive_n = sum(x["archive"] is not None for x in phase_rows)
            report["phase_file_presence"] = dict(plans=60, planned_nodes=479890, journals=journal_n,
                archives=archive_n, no_journal=60-journal_n,
                scope="Presence and complete file pins only; archive existence is not proof of a successful seal or complete planned nodes.")
            report["phase_files_manifest"] = write_json(OUT / "PHASE_FILES.json", phase_rows)
            images = {key: by_name["chain/cold/qualification/base/" + key + ".flat"]
                      for key in ["B0", "B1", "B2", "B3", "M1", "M2", "M3"]}
            equality = dict(B1_equals_B2_equals_B3=all(images[k]["sha256"] == images["B3"]["sha256"] for k in ["B1", "B2"]),
                M2_equals_M3=images["M2"]["sha256"] == images["M3"]["sha256"],
                M1_differs_M2=images["M1"]["sha256"] != images["M2"]["sha256"],
                M2_differs_B3=images["M2"]["sha256"] != images["B3"]["sha256"])
            assert all(equality.values())
            report["base_image_pins"] = write_json(OUT / "BASE_IMAGES.json", dict(images=images, equality=equality))
            assert chain["passed"] is False and chain["whole_cold_qualified"] is False
            assert chain["source_head"] == SOURCE and len(chain["commands"]) == 1
            command = chain["commands"][0]
            assert command["label"] == "full-cold" and command["returncode"] == 1
            assert command["observer_timeout_seconds"] == 360
            assert command["observer_deadline_ns"] - command["observer_started_ns"] == 360000000000
            assert all(command[k] is True for k in ["terminal", "leader_terminal", "observed_entry_process_terminal", "process_group_terminal"])
            assert command["stdout"]["bytes"] == command["stderr"]["bytes"] == 0
            same_pin(by_name["chain/full-cold.resources.jsonl"], command["read_only_resource_observation"], ("bytes", "sha256"))
            assert len(original["calls"]) == 1
            outer = original["calls"][0]
            assert outer["returncode"] == 1 and outer["observer_timeout_seconds"] == 660
            assert "--stop-after-cold" in outer["argv"]
            for role in ["stdout", "stderr"]:
                same_pin(by_name["observation/original-full-cold-only-chain." + role], outer[role], ("bytes", "sha256"))
            owner = json.loads((ROOT / "OWNER_DECODE.json").read_text())
            same_pin(by_name["chain/cold/process-owner.receipt"], owner["receipt"])
            assert owner["header"]["status"] == 2 and owner["header"]["deadline_expired"] == 1
            assert owner["header"]["leader_returncode"] == 124
            report["original_failure"] = dict(native_owner=owner["header"], timing=owner["derived"],
                full_cold_call_elapsed_ns=command["elapsed_ns"], outer_call_elapsed_ns=outer["elapsed_ns"],
                whole_observer_wall_seconds=original["wall_seconds"], exact_error=chain["error"],
                native_descendants_only_not_certified=True, original_product_result="FAIL", timeout_budget_changed=False)
            report["recorded_environment"] = original["environment"]
            report["member_manifest"] = write_json(OUT / "MEMBER_MANIFEST.json", dict(
                schema="hepta.audit.original-artifact-members.v1", archive=archive_pin,
                run_id=49869637611, artifact_id=17034424864, member_count=len(manifest),
                expanded_bytes=sum(x["bytes"] for x in manifest), members=manifest))
            report["selected_manifest"] = write_json(OUT / "SELECTED_MANIFEST.json", selected)
        assert file_pin(ARCHIVE) == archive_pin and physical(ARCHIVE) == before
        report["archive_full_readback_before_after_equal"] = True
        report["archive_physical_before_after_equal"] = True
        report["status"] = "READBACK_PASS_ORIGINAL_PRODUCT_FAILED"
    except BaseException:
        report["reader_error"] = traceback.format_exc()
        raise
    finally:
        report["reader_elapsed_ns"] = time.monotonic_ns() - start
        report["reader_source"] = file_pin(pathlib.Path(__file__).resolve())
        write_json(OUT / "RESULT.json", report)
        print(json.dumps({k: report[k] for k in ["status", "original_product_result", "reader_elapsed_ns"]}, sort_keys=True))


if __name__ == "__main__":
    main()
