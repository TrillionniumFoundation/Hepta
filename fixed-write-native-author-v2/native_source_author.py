"""Author current-only fixed writes from exact F26; no cold qualification is inherited."""
import argparse
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys
import time
import traceback
import zlib

HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
REFERENCE_SOURCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1/frozen-source')
TASK_ROOT = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2')
ROOT_NAMES = ("hia-seed-assembly", "hia-seed-projector", "hia-seed-backend",
              "hia-seed-filter-pack", "hia-cold-qualification-driver",
              "hia-independent-subprocess", "hia-cold-process-owner")
EXTRAS = ("examples/hia_bootstrap/cold_build_plans/build-plan.json",
          "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json")
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
POLICY = 'examples/hia_bootstrap/cold_qualification_driver.hepta'
REFERENCE_HEAD = HEAD
REFERENCE_TREE = TREE
NEW_PATHS = {'tools/hia_cold_fixed_write_groups.py'}
OVERLAY_PATHS = {'MANIFEST.in', 'tests/test_hia_agent_installed_resources.py', 'tests/test_hia_cold_codec_loops.py', 'tools/generate_hia_cold_qualification_driver.py', 'tools/hia_cold_fixed_write_groups.py', 'tools/hia_selfhost_contract.py'}
ALLOWED = OVERLAY_PATHS | {CONTRACT, POLICY}
NATIVE_LEAVES = {POLICY}
REFERENCE_BLOBS = {
    "tools/hia_native_cold_preseed.py": "2a72f0c92743235d63f1ce045e3074cfc42d16bb",
    "tools/hia_native_cold_prepare.py": "7dda23ae8fcf0b851824c547a359d4e3db29d2c9",
    "tools/hia_selfhost_process_owner.py": "6f600ab75894859b9840c0311cc8891a67b6c53a",
    "tests/hia_hosted_contract_source_fixture.py": "1bd1f24da19c8a6742e8e60b765102883ec3ac5a",
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json": "00d211523e5998e2f942d48e83772a731d2ce167",
    "docs/HIA_COLD_PLAN_CATALOG.json": "a57e2217dd35339db03d71ff9ba224d4f18bf59f",
    "docs/HIA_NATIVE_SELFHOST_METADATA.json": "8ac8cb06da978720e72bab5517159e95f23d7678",
    "examples/hia_bootstrap/cold_master_archive.hepta": "f52413159b6a34a965bab49b504e515ede2e40d1",
}
PAYLOAD_PIN = {'bytes': 1498814, 'sha256': '011a9faaabfe06acf4a935da120a1a579bcd4cda30911e79b346baf0b7bd9329', 'git_blob': '045c600b369328724c98f3ed02d8b1cee4193546'}
COMPRESSED_PIN = {'bytes': 324525, 'sha256': 'e139912d287841baa89caa11897089feb315eec523a28737d14fd368084b5822', 'git_blob': '42ce9865b178c4c34d8e220e3ac1b8da4184708b'}
CARRIER_PIN = {'bytes': 433187, 'sha256': '6517e1774c81fef550ad30595c216774b0bf9c1bd36d8d79bbc5021605f20ee7', 'git_blob': '60750fe843555f6a364470a568be550c1752d829'}
EXPECTED_CONTRACT_PIN = {'bytes': 371448, 'sha256': '225c46da8b55676d865bbd669cc2a5158427e60dab702ea81f1997a783811078', 'git_blob': 'ca8a76d4edfb7a5d49dfcdb8a67cfe43e4145de1'}


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert path.read_bytes() == raw
    return pin(raw)


def physical(path):
    a = path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1 and not path.is_symlink(), str(path)
    raw = path.read_bytes()
    b = path.lstat()
    identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid,
                          s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert identity(a) == identity(b) and len(raw) == a.st_size, str(path)
    return raw, a


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        assert name not in result, ("duplicate JSON key", name)
        result[name] = value
    return result


def reject_constant(value):
    raise ValueError("non-JSON number: " + value)


def data_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)


def decode_payload(carrier_raw):
    assert pin(carrier_raw) == CARRIER_PIN, "carrier identity"
    carrier = data_json(carrier_raw)
    assert set(carrier) == {"schema", "compression", "payload", "compressed", "base64"}
    assert carrier["schema"] == "hepta.f26-cold-fixed-write-source-authoring.data-carrier.v2"
    assert carrier["compression"] == "gzip"
    assert carrier["payload"] == PAYLOAD_PIN and carrier["compressed"] == COMPRESSED_PIN
    compressed = base64.b64decode(carrier["base64"], validate=True)
    assert pin(compressed) == COMPRESSED_PIN, "compressed identity"
    decompressor = zlib.decompressobj(31)
    raw = decompressor.decompress(compressed, PAYLOAD_PIN["bytes"] + 1)
    assert decompressor.eof and not decompressor.unused_data and not decompressor.unconsumed_tail
    assert pin(raw) == PAYLOAD_PIN, "complete decoded identity"
    payload = data_json(raw)
    assert payload["schema"] == "hepta.f26-cold-fixed-write-source-authoring.payload.v2"
    assert payload["base_commit"] == HEAD and payload["base_tree"] == TREE
    assert payload["before_files"] == 8602 and payload["before_bytes"] == 563875787
    assert payload["after_files"] == 8603
    rows = payload["overlays"]
    assert len(rows) == 6 and {r["path"] for r in rows} == OVERLAY_PATHS
    assert len({r["path"] for r in rows}) == len(rows)
    assert CONTRACT not in {r["path"] for r in rows}
    assert {r["path"] for r in rows if r["before"] is None} == NEW_PATHS
    for row in rows:
        assert row["mode"] == "100644"
        assert pin(row["content"].encode("utf-8")) == row["candidate"]
    comparison = payload["expected_contract_comparison_only"]
    assert comparison["path"] == CONTRACT and comparison["candidate"] == EXPECTED_CONTRACT_PIN
    assert pin(comparison["content"].encode("utf-8")) == EXPECTED_CONTRACT_PIN
    assert comparison["write_to_source_permitted"] is False
    assert set(payload["contract_changed_leaves"]) == NATIVE_LEAVES
    policy = payload["expected_policy_comparison_only"]
    assert policy["path"] == POLICY and policy["write_to_source_permitted"] is False
    assert policy["encoding"] == "utf-8" and pin(comparison_bytes(policy)) == policy["candidate"]
    assert {CONTRACT, POLICY}.isdisjoint(OVERLAY_PATHS)
    return raw, payload


def write_exact(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert physical(path)[0] == raw


def leaves(before, after, path=()):
    if type(before) is not type(after):
        return [list(path)]
    if isinstance(before, dict):
        assert set(before) == set(after), path
        return [p for key in before for p in leaves(before[key], after[key], path + (key,))]
    if isinstance(before, list):
        assert len(before) == len(after), path
        return [p for index, value in enumerate(before) for p in leaves(value, after[index], path + (str(index),))]
    return [] if before == after else [list(path)]


def complete_tree(rows):
    top = {}
    for row in rows:
        node = top
        pieces = row["path"].split("/")
        assert not row["path"].startswith("/") and all(part not in ("", ".", "..") for part in pieces)
        for part in pieces[:-1]:
            node = node.setdefault(part, {})
        assert pieces[-1] not in node
        assert row["mode"] in ("100644", "100755")
        node[pieces[-1]] = row["mode"], row["git_blob"]
    def encode(node):
        records = []
        for name, value in node.items():
            if isinstance(value, dict):
                records.append((name.encode() + b"/", b"40000 " + name.encode() + b"\0" + bytes.fromhex(encode(value))))
            else:
                mode, oid = value
                records.append((name.encode(), mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(oid)))
        raw = b"".join(value for _, value in sorted(records))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return encode(top)


def comparison_bytes(row):
    assert row["encoding"] in ("utf-8", "base64")
    raw = row["content"].encode("utf-8") if row["encoding"] == "utf-8" else base64.b64decode(row["content"], validate=True)
    assert pin(raw) == row["candidate"]
    return raw



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--payload-carrier", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.absolute()
    output = args.output.absolute()
    assert source == TASK_ROOT / "source"
    assert output == TASK_ROOT / "source-authoring-v2" / "evidence"
    assert TASK_ROOT.resolve(strict=True) == TASK_ROOT
    assert REFERENCE_SOURCE.resolve(strict=True) == REFERENCE_SOURCE
    assert not source.exists() and not source.is_symlink()
    assert not output.is_relative_to(source) and not output.exists()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    os.umask(0o022)
    env = {"PATH": str(Path(sys.executable).parent) + ":/usr/local/bin:/usr/bin:/bin",
           "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
           "PYTHONDONTWRITEBYTECODE": "1", "GIT_TERMINAL_PROMPT": "0",
           "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1"}
    if "LD_LIBRARY_PATH" in os.environ:
        env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    # Host authoring alone uses this owned temporary directory after the
    # observed default-/tmp EDQUOT. The unchanged original native invocations
    # still use their explicit PATH/LANG child environments.
    host_tmp = output / "host-tmp"
    env["TMPDIR"] = str(host_tmp)
    def git(*parts):
        return subprocess.check_output(["/usr/bin/git", "-C", str(source), *parts],
                                       env=env, timeout=60)
    def inventory(entries, require_git):
        result = []
        for row in entries:
            raw, info = physical(source / row["path"])
            mode = row["mode"]
            assert mode in ("100644", "100755")
            assert stat.S_IMODE(info.st_mode) == (0o755 if mode == "100755" else 0o644), row["path"]
            item = {"path": row["path"], "mode": mode, **pin(raw)}
            if require_git:
                assert item["git_blob"] == row["git_blob"], row["path"]
            result.append(item)
        return result

    report = {"schema": "hepta.cold-fixed-write.actual-native-source-authoring.v2",
              "passed": False, "base_commit": HEAD, "base_tree": TREE,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "installed_package_qualified": False, "target_or_successor_compiler_used": False,
              "authoring_only": True, "stages": [],
              "author_script": pin(Path(__file__).read_bytes()), "python_version": sys.version,
              "original_author_git_blob": "4e81d8601efec121a6f4b861a58f5768cb357a69",
              "direct_reference_author_git_blob": "6188c68d56242fb6968346fa7b68e5ef9afb0fea"}
    try:
        host_tmp.mkdir(mode=0o700, exist_ok=False)
        def storage_snapshot(paths):
            result = []
            for path in paths:
                info = path.stat()
                volume = os.statvfs(path)
                result.append({"path": str(path), "dev": info.st_dev, "uid": info.st_uid,
                               "mode": stat.S_IMODE(info.st_mode), "block_size": volume.f_frsize,
                               "available_bytes": volume.f_bavail * volume.f_frsize,
                               "free_bytes": volume.f_bfree * volume.f_frsize})
            return result
        report["storage_before"] = storage_snapshot([REFERENCE_SOURCE, TASK_ROOT, output, host_tmp])
        report["rlimit_fsize"] = list(resource.getrlimit(resource.RLIMIT_FSIZE))
        report["development_host_tmpdir"] = str(host_tmp)
        report["tmpdir_scope"] = "Host author/source controls only; original native child environments unchanged; no original cold gate qualification."
        report["free_space_is_not_a_quota_guarantee"] = True
        carrier_raw, _ = physical(args.payload_carrier)
        payload_raw, payload = decode_payload(carrier_raw)
        inputs = output / "inputs"
        inputs.mkdir(mode=0o700)
        write_exact(inputs / "payload-carrier.json", carrier_raw)
        write_exact(inputs / "payload.json", payload_raw)
        write_exact(inputs / "native_source_author.py", Path(__file__).read_bytes())
        report["payload_carrier"] = pin(carrier_raw)
        report["payload"] = pin(payload_raw)
        def reference_git(*parts):
            return subprocess.check_output(["/usr/bin/git", "-C", str(REFERENCE_SOURCE), *parts],
                                           env=env, timeout=60)
        reference_before = {
            "head": reference_git("rev-parse", "HEAD").decode().strip(),
            "tree": reference_git("rev-parse", "HEAD^{tree}").decode().strip(),
            "status": reference_git("status", "--porcelain", "--untracked-files=all").decode(),
        }
        assert reference_before == {"head": REFERENCE_HEAD, "tree": REFERENCE_TREE, "status": ""}
        def reference_snapshot():
            rows = []
            for record in reference_git("ls-tree", "-rz", "--full-tree", HEAD).split(b"\0"):
                if not record:
                    continue
                header, path = record.split(b"\t", 1)
                mode, kind, oid = header.decode("ascii").split()
                assert kind == "blob" and mode in ("100644", "100755")
                name = path.decode("utf-8")
                raw, info = physical(REFERENCE_SOURCE / name)
                identity = pin(raw)
                assert identity["git_blob"] == oid
                assert stat.S_IMODE(info.st_mode) == (0o755 if mode == "100755" else 0o644)
                rows.append({"path": name, "mode": mode, **identity,
                             "stamp": {"dev": info.st_dev, "ino": info.st_ino,
                                       "mode": info.st_mode, "uid": info.st_uid, "gid": info.st_gid,
                                       "nlink": info.st_nlink, "size": info.st_size,
                                       "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}})
            assert len(rows) == 8602 and sum(row["bytes"] for row in rows) == 563875787
            assert complete_tree(rows) == TREE
            return rows
        reference_files_before = reference_snapshot()
        report["reference_source_before"] = save(output / "reference-source-before.json", reference_files_before)
        assert reference_git("rev-parse", "HEAD").decode().strip() == REFERENCE_HEAD
        assert reference_git("rev-parse", "HEAD^{tree}").decode().strip() == REFERENCE_TREE
        assert reference_git("status", "--porcelain", "--untracked-files=all") == b""
        command = ["/usr/bin/git", "-C", str(REFERENCE_SOURCE), "worktree", "add", "--detach", str(source), HEAD]
        started = time.monotonic_ns()
        with (output / "worktree.stdout").open("xb") as stdout, (output / "worktree.stderr").open("xb") as stderr:
            process = subprocess.run(command, env=env, stdout=stdout, stderr=stderr, timeout=60)
        report["worktree_creation"] = {"argv": command, "returncode": process.returncode,
                                       "elapsed_ns": time.monotonic_ns() - started,
                                       "stdout": pin((output / "worktree.stdout").read_bytes()),
                                       "stderr": pin((output / "worktree.stderr").read_bytes())}
        assert process.returncode == 0
        assert source.resolve(strict=True) == source
        report["storage_after_worktree"] = storage_snapshot([source, output, host_tmp])
        assert git("rev-parse", "HEAD").decode().strip() == HEAD
        assert git("rev-parse", "HEAD^{tree}").decode().strip() == TREE
        assert git("status", "--porcelain", "--untracked-files=all") == b""
        entries = []
        for record in git("ls-tree", "-rz", "--full-tree", HEAD).split(b"\0"):
            if not record:
                continue
            header, path = record.split(b"\t", 1)
            mode, kind, oid = header.decode("ascii").split()
            assert kind == "blob"
            entries.append({"path": path.decode("utf-8"), "mode": mode, "git_blob": oid})
        before = inventory(entries, True)
        assert len(before) == 8602 and sum(r["bytes"] for r in before) == 563875787
        assert complete_tree(before) == TREE
        report["source_before"] = save(output / "source-before.json", before)
        report["before_files"] = len(before)
        by_name = {row["path"]: row for row in before}
        for name, oid in REFERENCE_BLOBS.items():
            assert by_name[name]["git_blob"] == oid
        authority_raw = physical(source / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json")[0]
        authority = data_json(authority_raw)
        native_paths = authority["paths"]
        assert native_paths == sorted(set(native_paths)) and len(native_paths) == 1897
        assert {CONTRACT, POLICY} <= set(native_paths) and not set(native_paths) & OVERLAY_PATHS
        assert not set(EXTRAS) & set(native_paths)
        assert "tools/hia_selfhost_contract.py" not in native_paths
        old_contract_raw = physical(source / CONTRACT)[0]
        comparison = payload["expected_contract_comparison_only"]
        policy_comparison = payload["expected_policy_comparison_only"]
        old_policy_raw = physical(source / POLICY)[0]
        assert pin(old_policy_raw) == policy_comparison["before"]
        assert pin(old_contract_raw) == comparison["before"]
        assert by_name[CONTRACT]["git_blob"] == comparison["before"]["git_blob"]
        for row in payload["overlays"]:
            name = row["path"]
            assert name != CONTRACT
            path = source / name
            old = row["before"]
            if old is None:
                assert name in NEW_PATHS and name not in by_name and not path.exists() and not path.is_symlink()
            else:
                assert {k: by_name[name][k] for k in ("bytes", "sha256", "git_blob")} == old
                assert pin(physical(path)[0]) == old
            raw = row["content"].encode("utf-8")
            assert pin(raw) == row["candidate"]
            if name.endswith(".py"):
                ast.parse(raw)
            if old is None:
                write_exact(path, raw)
            else:
                with path.open("wb") as stream:
                    stream.write(raw)
                    stream.flush()
                    os.fsync(stream.fileno())
            path.chmod(0o644)
            assert physical(path)[0] == raw
        assert physical(source / CONTRACT)[0] == old_contract_raw

        manifest_path = source / "native/bootstrap/linux-x86_64/manifest.json"
        manifest_raw, _ = physical(manifest_path)
        assert pin(manifest_raw)["git_blob"] == "c73bd2c42d194b5c2f90da10678c98e9a6d83ade"
        manifest = json.loads(manifest_raw)
        roots = []
        for name in ROOT_NAMES:
            row = manifest["executables"][name]
            path = manifest_path.parent / row["path"]
            raw, _ = physical(path)
            assert {k: pin(raw)[k] for k in ("bytes", "sha256")} == {k: row[k] for k in ("bytes", "sha256")}
            roots.append({"name": name, "path": str(path), **{k: row[k] for k in ("bytes", "sha256")}})
        root_receipt = output / "published-root-location-index.json"
        save(root_receipt, {"schema": "hepta.published-root-location-only.v1",
                           "location_only": True, "qualification_claimed": False,
                           "published_manifest": pin(manifest_raw), "bootstrap": roots})
        sys.path.insert(0, str(source))
        from tools.hia_selfhost_process_owner import run_owned
        def module(label, name, arguments=(), seconds=60):
            prelude = ""
            if label == "cold-fixed-write-source-controls":
                assert name == "unittest" and list(arguments) == ["tests.test_hia_cold_codec_loops", "tests.test_hia_cold_driver_frame", 'tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource', "-v"]
                assert seconds == 60
                prelude = ';from pathlib import Path;import json,os;_root=Path(\'/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2/source\');_packer=_root/"examples/hia_bootstrap/cold_qualification_driver_packer.hepta";_old_packer=_packer.read_bytes();from tools.generate_hia_cold_qualification_driver import main as _write_original_documents;_write_original_documents();assert _packer.read_bytes()==_old_packer;from tools.hia_selfhost_contract import file_digests;from tests.hia_hosted_contract_source_fixture import _names;_files=file_digests(_root);_copy_names=_names(_root,{"source_identity":{"files":_files}});assert {"tools/hia_cold_fixed_write_groups.py"}<=set(_files)&_copy_names;_export={"schema":"hepta.f26.fixed-write.actual-hosted-source-export.v1","source_identity":{"files":_files},"fixture_copy_names":sorted(_copy_names),"hosted_contract_generated":False,"native_executed":False,"ordinary_generator_main_used":True,"original_mechanical_adapter_tools_used":True,"packer_source_complete_bytes_unchanged":True};_raw=(json.dumps(_export,indent=2,sort_keys=True)+chr(10)).encode();_path=Path(\'/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2/source-authoring-v2/evidence/hosted-source-export.json\');_stream=_path.open("xb");_stream.write(_raw);_stream.flush();os.fsync(_stream.fileno());_stream.close()'
            code = ("import sys,runpy;sys.path.insert(0," + repr(str(source))
                    + ");sys.argv=[" + repr(name) + "]+" + repr(list(arguments))
                    + prelude + ";runpy.run_module(" + repr(name) + ",run_name='__main__')")
            argv = [sys.executable, "-I", "-B", "-c", code]
            start = time.monotonic_ns()
            result = run_owned(argv, cwd=str(source), env=env,
                               stdout_path=output / (label + ".stdout"),
                               stderr_path=output / (label + ".stderr"),
                               receipt_path=output / (label + ".owner.json"),
                               qualification_seconds=seconds, cleanup_seconds=3)
            stage = {"label": label, "argv": argv, "authoring_only": True,
                     "wrapper_elapsed_ns": time.monotonic_ns() - start, "result": result}
            report["stages"].append(stage)
            save(output / (label + ".stage.json"), stage)
            print("COLD_FIXED_WRITE_SOURCE_AUTHORING_STAGE", label, result["status"], result["returncode"], flush=True)
            assert result["status"] == "OWNED_PROCESS_COMPLETED" and result["returncode"] == 0
            assert not result["timed_out"] and result["qualification_seconds"] == seconds
            cleanup = result["cleanup"]
            assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
            assert not cleanup["deadline_exceeded"] and cleanup["remaining_direct_children"] == []
            assert cleanup["errors"] == [] and cleanup["elapsed_ns"] <= 3_000_000_000

        assert physical(source / POLICY)[0] == old_policy_raw
        module("cold-fixed-write-source-controls", "unittest", ["tests.test_hia_cold_codec_loops", "tests.test_hia_cold_driver_frame", 'tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource', "-v"])
        source_test_raw = physical(source / "tests/test_hia_agent_installed_resources.py")[0]
        source_test_ast = ast.parse(source_test_raw)
        source_method = [node for node in ast.walk(source_test_ast)
                         if isinstance(node, ast.FunctionDef) and node.name == "test_sdist_manifest_explicitly_preserves_every_agent_resource"]
        assert len(source_method) == 1
        method = source_method[0]
        method_raw = b"".join(source_test_raw.splitlines(keepends=True)[method.lineno-1:method.end_lineno])
        assert pin(method_raw) == {'bytes': 544, 'sha256': '043b1c23cfe3b5885af7577a6a35c975061d06557a7ff766fc7dafce4553160c', 'git_blob': 'a85c2e3d33626424fc98c0074d12adefd2acdad4'}
        report["source_control_test_metadata"] = {
            "module_arguments": ["tests.test_hia_cold_codec_loops", "tests.test_hia_cold_driver_frame", 'tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource', "-v"],
            "expected_methods": 9,
            "original_sdist_method": "tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource",
            "original_sdist_method_complete_bytes": pin(method_raw),
            "observer_module_after": pin(source_test_raw),
            "manifest_after": pin(physical(source / "MANIFEST.in")[0]),
            "complete_original_sdist_method_and_assertions_unchanged": True,
            "sdist_support_tuple_explicitly_extended_one_new_helper": True,
        }
        actual_policy_raw = physical(source / POLICY)[0]
        assert actual_policy_raw == comparison_bytes(policy_comparison)
        report["actual_generated_policy"] = pin(actual_policy_raw)
        report["driver_generated_by_original_current_document_author"] = True
        export_raw = physical(output / "hosted-source-export.json")[0]
        exported = data_json(export_raw)
        assert exported["schema"] == "hepta.f26.fixed-write.actual-hosted-source-export.v1"
        assert exported["hosted_contract_generated"] is False and exported["native_executed"] is False
        stage_rows = dict(by_name)
        for row in payload["overlays"]:
            stage_rows[row["path"]] = {"path": row["path"], "mode": row["mode"], **row["candidate"]}
        stage_rows[POLICY] = {"path": POLICY, "mode": "100644", **pin(actual_policy_raw)}
        assert set(exported["fixture_copy_names"]) <= set(stage_rows)
        assert NEW_PATHS <= set(exported["source_identity"]["files"]) & set(exported["fixture_copy_names"])
        for name, digest in exported["source_identity"]["files"].items():
            assert digest == stage_rows[name]["sha256"], name
        report["actual_hosted_source_export"] = pin(export_raw)
        report["new_helper_and_all_original_hosted_sources_bound"] = True
        assert physical(source / CONTRACT)[0] == old_contract_raw
        for row in payload["overlays"]:
            assert physical(source / row["path"])[0] == row["content"].encode("utf-8")
        module("native-preseed", "tools.hia_native_cold_preseed",
               ["--source", str(source), "--output", str(output / "preseed"),
                "--root-receipt", str(root_receipt)], 180)
        preseed = json.loads((output / "preseed/report.json").read_bytes())
        assert preseed["passed"] and preseed["target_or_successor_compiler_used"] is False
        assert len(preseed["sources"]) == 14 and len(preseed["invocations"]) == 53
        derivations = preseed["current_root_derivations"]
        assert set(derivations) == {"hia-cold-qualification-driver"}
        driver_derivation = derivations["hia-cold-qualification-driver"]
        assert driver_derivation["source_path"] == POLICY
        assert driver_derivation["source"] == {k: pin(actual_policy_raw)[k] for k in ("bytes", "sha256")}
        assert driver_derivation["independent_complete_byte_comparison"] is True
        assert driver_derivation["whole_cold_qualification_claimed"] is False
        historical_roots = preseed["historical_bootstrap_inputs"]
        current_roots = preseed["initial_roots"]
        assert [r["name"] for r in historical_roots] == list(ROOT_NAMES)
        assert [r["name"] for r in current_roots] == list(ROOT_NAMES)
        for old_root, current_root, published_root in zip(historical_roots, current_roots, roots):
            old_raw = physical(Path(old_root["path"]))[0]
            assert old_raw == physical(Path(published_root["path"]))[0]
            current_raw = physical(Path(current_root["path"]))[0]
            assert {k: pin(current_raw)[k] for k in ("bytes", "sha256")} == {k: current_root[k] for k in ("bytes", "sha256")}
            if old_root["name"] != "hia-cold-qualification-driver":
                assert current_raw == old_raw
            else:
                assert current_raw != old_raw
                assert driver_derivation["product"] == {k: pin(current_raw)[k] for k in ("bytes", "sha256")}
        selected_labels = {
            "cold_qualification_driver-core", "cold_qualification_driver-project",
            "cold_qualification_driver-flat-cold-bulk-word", "current-qualification-driver",
            "cold_qualification_driver_packer-core", "cold_qualification_driver_packer-project",
            "cold_qualification_driver_packer-flat-v1", "cold_qualification_driver_packer-v1-filter",
        }
        size_chain = []
        for number, call in enumerate(preseed["invocations"]):
            if call["label"] not in selected_labels:
                continue
            row = {"number": number, **call, "raw_files": {}}
            for extension, field in (("stdin", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
                path = output / "preseed/calls" / ("%03d-" % number + call["label"] + "." + extension + ".bin")
                raw = physical(path)[0]
                assert {k: pin(raw)[k] for k in ("bytes", "sha256")} == call[field]
                row["raw_files"][extension] = {"path": str(path), **pin(raw)}
            size_chain.append(row)
        assert {row["label"] for row in size_chain} == selected_labels
        report["actual_native_driver_encoding_projection_codegen_packing"] = size_chain
        report["original_native_size_predicates_unmodified"] = True
        report["complete_native_current_driver_derivation"] = driver_derivation
        report["all_six_unchanged_current_roots_full_bytes_equal"] = True
        assert physical(source / CONTRACT)[0] == old_contract_raw
        report["original_contract_preserved_until_native_prepare"] = True
        assert physical(source / POLICY)[0] == actual_policy_raw
        report["generated_policy_preserved_through_native_preseed"] = True
        module("native-source-prepare", "tools.hia_native_cold_prepare",
               ["--source", str(source), "--base", HEAD, "--preseed", str(output / "preseed"),
                "--output", str(output / "preparation")], 180)
        prepared = json.loads((output / "preparation/report.json").read_bytes())
        assert prepared["passed"] and prepared["source_count"] == 1897
        assert prepared["phase_count"] == 60 and prepared["qualification_nodes"] == 479882
        assert all(prepared[k] is False for k in (
            "whole_cold_qualified", "whole_native_delivery_qualified", "target_or_successor_compiler_used"))
        assert [r["label"] for r in prepared["calls"]] == [
            "release-source-dependencies", "release-stage-recipes", "worker-native-authority",
            "native-contract-producer", "worker-native-authority-check",
            "source_release_cold_admit-check", "cold_report_admit-check",
            "release-stage-recipes-check", "release-contract-check",
        ]
        assert all(r["returncode"] == 0 for r in prepared["calls"])
        actual_contract_raw = physical(source / CONTRACT)[0]
        assert pin(actual_contract_raw) == EXPECTED_CONTRACT_PIN
        assert actual_contract_raw == comparison["content"].encode("utf-8")
        assert (output / "preparation/native-contract-producer.stdout").read_bytes() == actual_contract_raw
        assert prepared["native_contract"] == {k: EXPECTED_CONTRACT_PIN[k] for k in ("bytes", "sha256")}
        assert prepared["changed_sources"] == [CONTRACT]
        assert physical(source / POLICY)[0] == actual_policy_raw
        report["generated_policy_preserved_through_native_prepare"] = True
        assert set(prepared["changed_development_artifacts"]) == set(EXTRAS)
        assert prepared["plan_regeneration_twice_exact"] is True
        producer = preseed["products"]["hia-source-contract"]
        assert prepared["native_producer"] == producer
        assert {k: pin(physical(Path(producer["path"]))[0])[k] for k in ("bytes", "sha256")} == {k: producer[k] for k in ("bytes", "sha256")}
        report["actual_generated_contract"] = pin(actual_contract_raw)
        report["actual_native_contract_producer"] = {"path": producer["path"], **pin(physical(Path(producer["path"]))[0])}
        report["native_contract_generated_and_full_bytes_compared"] = True
        untracked = set(git("ls-files", "--others", "--exclude-standard").decode().splitlines())
        assert untracked == set(EXTRAS) | NEW_PATHS, untracked
        relocations = []
        assert set(prepared["development_plan_artifacts"]) == set(EXTRAS)
        for name in EXTRAS:
            path = source / name
            assert name not in by_name
            raw, _ = physical(path)
            preserved = output / "preparation" / "development-plans" / name
            assert physical(preserved)[0] == raw
            assert prepared["development_plan_artifacts"][name] == {
                "path": str(preserved), **{k: pin(raw)[k] for k in ("bytes", "sha256")}}
            dest = output / "development-metadata" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            assert not dest.exists()
            path.rename(dest)
            assert physical(dest)[0] == raw and not path.exists()
            relocations.append({"from": name, "to": str(dest), "prepare_preserved_path": str(preserved), **pin(raw)})
        report["development_metadata_relocations"] = relocations
        all_entries = entries + [{"path": name, "mode": "100644"} for name in sorted(NEW_PATHS)]
        after = sorted(inventory(all_entries, False), key=lambda r: r["path"])
        assert len(after) == 8603 and sum(r["bytes"] for r in after) == payload["after_bytes"]
        changed = []
        expected = {r["path"]: r for r in payload["overlays"]}
        expected[CONTRACT] = comparison
        expected[POLICY] = policy_comparison
        for row in after:
            old = by_name.get(row["path"])
            if old == row:
                continue
            assert row["path"] in ALLOWED, row["path"]
            oldraw = b"" if old is None else git("cat-file", "blob", old["git_blob"])
            newraw = physical(source / row["path"])[0]
            if old is not None:
                assert pin(oldraw) == {k: old[k] for k in ("bytes", "sha256", "git_blob")}
            assert pin(newraw) == expected[row["path"]]["candidate"]
            assert newraw == comparison_bytes(expected[row["path"]])
            changed.append({"path": row["path"], "mode": row["mode"],
                            "before": old, "after": row,
                            "before_base64": None if old is None else base64.b64encode(oldraw).decode(),
                            "after_base64": base64.b64encode(newraw).decode()})
        assert {r["path"] for r in changed} == ALLOWED
        assert complete_tree(after) == payload["after_tree"]
        after_by_name = {row["path"]: row for row in after}
        for name in payload["preserved_f26_paths"]:
            assert after_by_name[name] == by_name[name]
        report["f26_nominal_and_history_source_pins_preserved"] = {name: after_by_name[name] for name in payload["preserved_f26_paths"]}
        report["actual_complete_source_tree"] = complete_tree(after)
        old_contract = data_json(old_contract_raw)
        new_contract = data_json(actual_contract_raw)
        expected_leaves = [["source_identity", "files", name] for name in sorted(NATIVE_LEAVES)]
        assert sorted(leaves(old_contract, new_contract)) == expected_leaves
        assert len(new_contract["source_identity"]["files"]) == 1896
        assert set(new_contract["source_identity"]["files"]) == set(native_paths) - {CONTRACT}
        for name in sorted(NATIVE_LEAVES):
            assert old_contract["source_identity"]["files"][name] == by_name[name]["sha256"]
            assert new_contract["source_identity"]["files"][name] == pin(physical(source / name)[0])["sha256"]
        report["contract_changed_leaves"] = expected_leaves
        for name, oid in REFERENCE_BLOBS.items():
            assert pin(physical(source / name)[0])["git_blob"] == oid
        assert git("rev-parse", "HEAD").decode().strip() == HEAD
        status = git("status", "--porcelain", "--untracked-files=all").decode()
        assert set(git("diff", "--name-only").decode().splitlines()) == ALLOWED - NEW_PATHS
        assert set(git("ls-files", "--others", "--exclude-standard").decode().splitlines()) == NEW_PATHS
        reference_after = {
            "head": reference_git("rev-parse", "HEAD").decode().strip(),
            "tree": reference_git("rev-parse", "HEAD^{tree}").decode().strip(),
            "status": reference_git("status", "--porcelain", "--untracked-files=all").decode(),
        }
        assert reference_after == reference_before
        reference_files_after = reference_snapshot()
        report["reference_source_after"] = save(output / "reference-source-after.json", reference_files_after)
        assert reference_files_after == reference_files_before
        report["reference_complete_source_and_nine_field_stamps_unchanged"] = True
        report["reference_checkout_before"] = reference_before
        report["reference_checkout_after"] = reference_after
        report["source_after"] = save(output / "source-after.json", after)
        packet = {"schema": "hepta.cold-fixed-write.complete-authoring-before-after.v1",
                  "base_commit": HEAD, "base_tree": TREE,
                  "all_tracked_source_before_after": True,
                  "before_inventory": report["source_before"], "after_inventory": report["source_after"],
                  "changed": changed}
        report["changes_packet"] = save(output / "candidate-source-changes.json", packet)
        report["storage_after_authoring"] = storage_snapshot([source, output, host_tmp])
        report.update(passed=True, after_files=len(after),
                      before_bytes=sum(r["bytes"] for r in before),
                      after_bytes=sum(r["bytes"] for r in after),
                      changed=[{"path": r["path"], "before": r["before"], "after": r["after"]} for r in changed],
                      source_git_status=status, preparation=prepared)
        print("COLD_FIXED_WRITE_NATIVE_SOURCE_AUTHORING_PASS",
              json.dumps({"changes": len(changed), "contract": pin(actual_contract_raw),
                          "whole_cold_qualified": False}, sort_keys=True), flush=True)
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        save(output / "report.json", report)
        records = []
        for path in sorted(output.rglob("*")):
            assert not path.is_symlink(), str(path)
            if path.is_dir():
                continue
            raw, info = physical(path)
            records.append({"path": str(path.relative_to(output)), "mode": stat.S_IMODE(info.st_mode), **pin(raw)})
        save(output / "evidence-index.json", {
            "schema": "hepta.f26-fixed-write-source-authoring.complete-evidence-inventory.v2",
            "index_excludes_only_itself": True, "files": records,
            "file_count": len(records), "bytes": sum(r["bytes"] for r in records),
            "source_authoring_report_passed": report["passed"],
            "whole_cold_qualified": False, "installed_package_qualified": False,
        })


if __name__ == "__main__":
    main()
