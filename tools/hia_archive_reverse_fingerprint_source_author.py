"""Run the unchanged normal archive author under the existing 120+3 owner.

Only the archive source may change; its companion packer must remain exact.
This developer step does not create a native contract or qualify cold replay.
"""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.hia_selfhost_process_owner import run_owned

ARCHIVE = "examples/hia_bootstrap/cold_master_archive.hepta"
PACKER = "examples/hia_bootstrap/cold_master_archive_packer.hepta"
ORIGINAL_ARCHIVE = {"bytes": 218654,
                    "sha256": "60ba22fc9b3171279eb5d61b85bfa8be228f432a16ca6a3f8c7a98dcfaa426b8"}
SOURCE_OIDS = {
    "tools/hia_cold_archive_reverse_fingerprint.py": "2b76696cc5f25ce30bbc18591e3dc4f3df368175",
    "tests/test_hia_cold_archive_reverse_fingerprint.py": "d11ee5f91b09f54638409ed680927cf1edd25594",
    "tests/fixtures/hia_cold_archive_reverse_fingerprint_original.py.txt": "0c5b5e3f3da1130d899061bd3070be40bdf36930",
    "tests/fixtures/hia_cold_archive_validated_backref_original.py.txt": "b68a8f9fca2a69b9e6ed68b082785dde0a71d298",
    "tests/test_hia_cold_archive_validated_backref.py": "2b4bdfe6d94a6261dc2a73cb734d96b7e53a9098",
    "tools/generate_hia_cold_master_archive.py": "b35dce6243cf5819d0f5578090e6ce4f469e5c0a",
    "tools/generate_hia_cold_master_common.py": "a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2",
    "tools/generate_hia_release_owner.py": "022855709d5ac3e1a2ffe6f7644f346ba0c1d65b",
    "tools/hia_cold_archive_lz_word.py": "1b99ae855d2bf28c0e9666f7852938eb23cddcc1",
    "tools/hia_cold_archive_payload.py": "210edef908a0b2f2d1e8bfaf563b5927fa94d823",
    "tools/hia_cold_archive_payload_readback.py": "6ca2b4601e0ec7c38b7f38a728c6d5ac44525cb4",
    "tools/hia_cold_archive_validated_backref.py": "282a96f7f302022cdb000b6592706e1a40f0b45e",
    "tools/hia_cold_byte_loops.py": "b6c5c59c996a47ba19e0318a8ea18993096cb57f",
    "tools/hia_cold_codec_loops.py": "5370387cef547eb3849965c32bdb91bb9253799e",
    "tools/hia_cold_journal_backrefs.py": "761ff13fb2517dc0598c4a43c9a81ba6780b91d2",
    "tests/test_hia_cold_archive_component_projection.py": "873adf6eb50e3c9e240447588ba0d0548ac4de64",
    "tools/hia_selfhost_process_owner.py": "6f600ab75894859b9840c0311cc8891a67b6c53a"
}

CHILD = r"""
from pathlib import Path
import json, runpy, sys
root = Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0, str(root))
runpy.run_module("tools.generate_hia_cold_master_archive", run_name="__main__")
names = {"tools/generate_hia_cold_master_archive.py"}
for module in tuple(sys.modules.values()):
    path = getattr(module, "__file__", None)
    if path:
        try:
            relative = Path(path).resolve(strict=True).relative_to(root)
        except (ValueError, FileNotFoundError):
            continue
        if relative.suffix == ".py":
            names.add(relative.as_posix())
print("HIA_ARCHIVE_NORMAL_IMPORTS " + json.dumps(sorted(names)), flush=True)
"""


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def oid(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def physical(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read(path):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "regular single-link file")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        require(physical(os.fstat(fd)) == physical(before), "open original identity")
        parts = []
        while True:
            raw = os.read(fd, 65536)
            if not raw:
                break
            parts.append(raw)
        require(physical(os.fstat(fd)) == physical(before) == physical(path.lstat()), "read changed")
        return b"".join(parts)
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    started = time.monotonic_ns()
    report = {
        "schema": "hepta.hia.archive-reverse-fingerprint-normal-author.v1", "passed": False,
        "source_head": args.expected_head, "started_ns": started,
        "normal_module": "tools.generate_hia_cold_master_archive",
        "qualification_granted": False, "whole_cold_qualified": False,
        "native_contract_manually_written": False,
        "normal_author_work_seconds": 120, "normal_author_cleanup_seconds": 3,
    }
    def save():
        (output / "RESULT.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    def git(*words):
        return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", *words],
                                       cwd=source, timeout=20)
    try:
        require(git("rev-parse", "HEAD").decode().strip() == args.expected_head, "exact author HEAD")
        require(not git("status", "--porcelain=v1", "--untracked-files=no"), "clean original source")
        report["source_tree"] = git("rev-parse", "HEAD^{tree}").decode().strip()
        inputs = {}
        for name, expected in SOURCE_OIDS.items():
            raw = read(source / name)
            require(oid(raw) == expected == git("rev-parse", "HEAD:" + name).decode().strip(),
                    "complete source OID " + name)
            inputs[name] = raw
        report["explicit_inputs"] = {name: {**pin(raw), "git_blob": oid(raw)}
                                     for name, raw in inputs.items()}
        old = {}
        for name in (ARCHIVE, PACKER):
            raw = read(source / name)
            require(raw == git("show", "HEAD:" + name), "complete original product " + name)
            require(stat.S_IMODE((source / name).lstat().st_mode) == 0o644, "original product mode")
            old[name] = raw
        require(pin(old[ARCHIVE]) == ORIGINAL_ARCHIVE, "original F4 archive exact")
        report["before"] = {name: {**pin(raw), "git_blob": oid(raw)} for name, raw in old.items()}
        save()
        result = run_owned([sys.executable, "-I", "-B", "-c", CHILD, str(source)],
            cwd=source, env={"PATH": os.defpath, "LANG": "C", "LC_ALL": "C",
                            "PYTHONDONTWRITEBYTECODE": "1"},
            stdout_path=output / "normal-author.stdout",
            stderr_path=output / "normal-author.stderr",
            receipt_path=output / "normal-author.owner.json",
            qualification_seconds=120, cleanup_seconds=3)
        report["owner"] = result
        save()
        require(result["status"] == "OWNED_PROCESS_COMPLETED" and result["returncode"] == 0
                and result["supervisor_returncode"] == 0
                and result["exit_observed_before_deadline"] and not result["timed_out"]
                and result["cleanup"]["complete"] and result["cleanup"]["observed_echild"]
                and result["cleanup"]["leader_reaped"]
                and not result["cleanup"]["remaining_direct_children"]
                and not result["cleanup"]["errors"], "normal author original owner incomplete")
        stdout = read(output / "normal-author.stdout")
        stderr = read(output / "normal-author.stderr")
        require(not stderr, "normal author stderr")
        report["stdout"] = pin(stdout)
        report["stderr"] = pin(stderr)
        lines = stdout.decode("ascii").splitlines()
        require(len(lines) == 3 and lines[2].startswith("HIA_ARCHIVE_NORMAL_IMPORTS "),
                "complete normal author output framing")
        imported = json.loads(lines[2].removeprefix("HIA_ARCHIVE_NORMAL_IMPORTS "))
        require(type(imported) is list and imported == sorted(set(imported))
                and len(imported) <= 256, "normal import inventory")
        import_rows = {}
        for name in imported:
            require(type(name) is str and name.startswith(("tools/", "hepta/"))
                    and name.endswith(".py") and ".." not in name.split("/")
                    and "hia_current_native_agent_loaded.py" not in name, "normal import path")
            raw = read(source / name)
            expected = git("rev-parse", "HEAD:" + name).decode().strip()
            require(oid(raw) == expected, "complete normal imported source " + name)
            import_rows[name] = {**pin(raw), "git_blob": expected}
        report["actual_normal_imports_after_execution"] = import_rows
        for index, name in enumerate((ARCHIVE, PACKER)):
            raw = read(source / name)
            words = lines[index].split()
            require(len(words) == 6 and words[0] == Path(name).stem
                    and all(word.isdecimal() for word in words[1:5]), "normal source summary")
            require(int(words[1]) == len(raw) and words[5] == sha256(raw).hexdigest(),
                    "normal summary complete product pin")
            require(stat.S_IMODE((source / name).lstat().st_mode) == 0o644, "normal output mode")
            if name == PACKER:
                require(raw == old[name], "companion packer unchanged")
            else:
                require(raw != old[name], "new archive source must differ")
                target = output / "cold_master_archive.hepta"
                with target.open("xb") as stream:
                    stream.write(raw)
                require(read(target) == raw, "complete authored output readback")
                report["after"] = {**pin(raw), "git_blob": oid(raw), "git_mode": "100644"}
                report["normal_shape"] = {"functions": int(words[2]),
                                          "blocks": int(words[3]), "ops": int(words[4])}
        require(git("status", "--porcelain=v1", "--untracked-files=no").decode().splitlines()
                == [" M " + ARCHIVE], "only archive source may change")
        for name, raw in inputs.items():
            require(read(source / name) == raw, "source changed during normal author")
        report["exact_explicit_inputs_unchanged"] = True
        report["passed"] = True
    except BaseException as error:
        import traceback
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
        raise
    finally:
        report["end_ns"] = time.monotonic_ns()
        report["elapsed_ns"] = report["end_ns"] - started
        save()
        print("HIA_ARCHIVE_NORMAL_AUTHOR_RESULT " + json.dumps(report, sort_keys=True), flush=True)
    import base64
    encoded = base64.b64encode(read(output / "cold_master_archive.hepta")).decode("ascii")
    chunks = [encoded[index:index + 2048] for index in range(0, len(encoded), 2048)]
    for index, chunk in enumerate(chunks):
        print("HIA_ARCHIVE_NORMAL_SOURCE_PART " + str(index) + "/" + str(len(chunks)) + " " + chunk)


if __name__ == "__main__":
    main()
