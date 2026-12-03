"""Normal native construction and full-state controls for one private decoder inline.

This is a component observer, not whole cold qualification. It keeps all four
original construction roots and the original 30-second limit per construction
call. No result from this script changes any cold phase or 180+3 limit.
"""
from pathlib import Path
import argparse
import ast
import ctypes
import hashlib
import importlib.util
import json
import os
import random
import stat
import struct
import subprocess
import sys
import time
import traceback
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BASE = "b58405d7742b7f132a28ed4a63209724acd85dbc"
BASE_TREE = "dc539c850b1f93a195c61864f49145c72d8df635"
OLD_HELPER_BLOB = "5370387cef547eb3849965c32bdb91bb9253799e"
WORK = 4194304
WINDOW = 940000
MAX_RAW = 65504
GUARD = bytes.fromhex("d3a17b5e004296ffa3c0587e19d46b82")
SAFE_ENV = {"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"}

sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.hia_native_seed_test_support import NativeSeeds, PINS
from tools.generate_hia_cold_document import bulk_word_document
from tools import generate_hia_cold_master_archive as archive
from tools import generate_hia_cold_qualification_driver as driver
from tools.qualify_hia_cold_qualification_codec_lz import decode
from tests.test_hia_cold_decoder_inline import selected, cases


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def physical(path):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        a = os.fstat(fd)
        assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1 and a.st_uid == os.getuid(), str(path)
        assert a.st_mode & 0o022 == 0, str(path)
        chunks = []
        while True:
            data = os.read(fd, 1 << 20)
            if not data:
                break
            chunks.append(data)
        raw = b"".join(chunks)
        b = os.fstat(fd)
        named = path.lstat()
        fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_uid",
                  "st_gid", "st_nlink", "st_mtime_ns", "st_ctime_ns")
        assert all(getattr(a, n) == getattr(b, n) == getattr(named, n) for n in fields), str(path)
        assert len(raw) == a.st_size
        return raw, {"path": str(path), "bytes": len(raw), "sha256": digest(raw),
                     "stat": {n: getattr(a, n) for n in fields}}
    finally:
        os.close(fd)


def save_new(path, raw):
    path = Path(path)
    with path.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    path.chmod(0o400)
    return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def source_inventory():
    assert git("rev-parse", BASE + "^{tree}").decode().strip() == BASE_TREE
    assert not (ROOT / ".git/objects/info/alternates").exists()
    assert not list((ROOT / ".git/objects/pack").glob("*.promisor"))
    names = [x.decode() for x in git("ls-files", "-z").split(b"\0") if x]
    names += [x.decode() for x in git("ls-files", "--others", "--exclude-standard", "-z").split(b"\0") if x]
    assert not any(Path(x).name == "AGENTS.md" for x in names)
    rows = []
    for name in sorted(set(names)):
        raw, row = physical(ROOT / name)
        row["path"] = name
        row["git_blob"] = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        rows.append(row)
    return {"head": git("rev-parse", "HEAD").decode().strip(),
            "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
            "status": git("status", "--porcelain=v1", "--untracked-files=all").decode(),
            "files": rows}


class RecordedSeeds(NativeSeeds):
    def __init__(self, source, bootstrap, output):
        super().__init__(source, bootstrap, output)
        self.call_root = self.output / "calls"
        self.call_root.mkdir(mode=0o700)
        self.call_stream = (self.output / "calls.jsonl").open("x", buffering=1)

    def invoke(self, tool, raw, *args):
        ordinal = len(self.calls)
        folder = self.call_root / f"{ordinal:03d}"
        folder.mkdir(mode=0o700)
        tool_raw, before = physical(tool)
        save_new(folder / "stdin.bin", raw)
        request = {"tool": before, "argv": [str(tool), *args], "environment": SAFE_ENV,
                   "timeout_seconds": 30, "input_bytes": len(raw), "input_sha256": digest(raw)}
        save_new(folder / "request.json", json_bytes(request))
        started = time.monotonic_ns()
        row = {"ordinal": ordinal, "request": request, "passed": False}
        try:
            result = subprocess.run([str(tool), *args], input=raw, capture_output=True,
                                    timeout=30, env=SAFE_ENV)
            row.update(returncode=result.returncode, stdout=save_new(folder / "stdout.bin", result.stdout),
                       stderr=save_new(folder / "stderr.bin", result.stderr))
            assert result.returncode == 0 and result.stdout and not result.stderr, row
            after_raw, after = physical(tool)
            assert tool_raw == after_raw and before == after
            row["tool_unchanged"] = True
            row["passed"] = True
            return result.stdout
        except subprocess.TimeoutExpired as exc:
            row.update(timed_out=True, stdout=save_new(folder / "stdout.bin", exc.stdout or b""),
                       stderr=save_new(folder / "stderr.bin", exc.stderr or b""))
            raise
        finally:
            row["elapsed_ns"] = time.monotonic_ns() - started
            self.calls.append(row)
            save_new(folder / "receipt.json", json_bytes(row))
            self.call_stream.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
            self.call_stream.flush()
            os.fsync(self.call_stream.fileno())


class NativeView:
    def __init__(self, raw):
        self.image = NativeHiaJsonImage(raw, digest(raw))
        self.buffer = ctypes.create_string_buffer(GUARD + bytes(WORK + 1) + GUARD, WORK + 33)
        self.address = ctypes.addressof(self.buffer) + 16

    def call(self, initial, encoded, workspace=WORK, source_size=8):
        assert len(initial) == WORK + 1 and len(encoded) <= 65537
        ctypes.memmove(self.address, initial, len(initial))
        ctypes.memmove(self.address + 800000, encoded, len(encoded))
        wire = struct.pack("<Q", len(encoded))
        source = ctypes.create_string_buffer(GUARD + wire + GUARD, 40)
        output = ctypes.create_string_buffer(GUARD + b"preserve" + GUARD, 40)
        rc = int(self.image._entry(ctypes.byref(source, 16), source_size,
                                   ctypes.byref(output, 16), 8, self.address, workspace))
        assert source.raw == GUARD + wire + GUARD
        assert output.raw == GUARD + b"preserve" + GUARD
        assert ctypes.string_at(self.address - 16, 16) == GUARD
        assert ctypes.string_at(self.address + WORK + 1, 16) == GUARD
        return rc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    report = {"schema": "hepta.hia.cold-private-decoder-inline-native.v1", "passed": False,
              "scope": "private decoder component; not complete cold or installation qualification",
              "base": BASE, "base_tree": BASE_TREE, "roots": PINS,
              "construction_limit_seconds": 30, "cold_limits_unchanged": [180, 3],
              "products": {}, "controls": {}}
    began = time.monotonic_ns()
    seeds = None
    before = source_inventory()
    save_new(out / "SOURCE-BEFORE.json", json_bytes(before))
    cases_log = None
    try:
        old_helper = git("cat-file", "blob", OLD_HELPER_BLOB)
        assert hashlib.sha1(b"blob " + str(len(old_helper)).encode() + b"\0" + old_helper).hexdigest() == OLD_HELPER_BLOB
        original = out / "original_codec_loops.py"
        save_new(original, old_helper)
        spec = importlib.util.spec_from_file_location("original_codec_loops", original)
        old_loops = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old_loops)
        actor_sources = {}
        for label, author, function, relative in (
            ("archive", archive, archive.source, "examples/hia_bootstrap/cold_master_archive.hepta"),
            ("driver", driver, driver.policy_source, "examples/hia_bootstrap/cold_qualification_driver.hepta"),
        ):
            with patch.object(author, "specialize", old_loops.specialize):
                source_old = function()
                old_document = author.document(source_old, "cold_master_archive" if label == "archive"
                                                else "cold_qualification_driver")
            # The driver's current normal author explicitly uses bulk_word_document.
            if label == "driver":
                old_document = bulk_word_document(source_old, "cold_qualification_driver")
            source_new = function()
            full_old = git("show", BASE + ":" + relative)
            assert render_assembly(old_document).encode() == full_old, label
            full_new, physical_new = physical(ROOT / relative)
            generated = render_assembly(bulk_word_document(source_new,
                "cold_master_archive" if label == "archive" else "cold_qualification_driver")).encode()
            assert generated == full_new, label
            actor_sources[label] = (source_old, source_new, full_old, full_new, physical_new)
        seeds = RecordedSeeds(ROOT, args.bootstrap, out / "construction")
        images = {}
        for label, (source_old, source_new, full_old, full_new, physical_new) in actor_sources.items():
            for variant, source, full in (("old", source_old, full_old), ("new", source_new, full_new)):
                name = label + "-" + variant
                full_source = save_new(out / (name + "-actor.hepta"), full)
                full_flat = seeds.compile(full, "cold-bulk-word")
                full_product = save_new(out / (name + "-actor.flat"), full_flat)
                policy = selected(source)
                policy_item = save_new(out / (name + "-probe.py"), policy.encode())
                body = render_assembly(bulk_word_document(policy, "cold_decoder_inline_probe")).encode()
                source_item = save_new(out / (name + "-probe.hepta"), body)
                flat = seeds.compile(body, "cold-bulk-word")
                image_item = save_new(out / (name + "-probe.flat"), flat)
                report["products"][name] = {"actor_source": full_source, "actor_flat": full_product,
                                           "probe_policy": policy_item, "probe_source": source_item,
                                           "probe_flat": image_item}
                images[name] = NativeView(flat)
        initial = (bytes(range(256)) * ((WORK + 1 + 255) // 256))[:WORK + 1]
        save_new(out / "workspace-before.bin", initial)
        blobs = out / "blobs"
        blobs.mkdir(mode=0o700)
        saved = set()

        def keep(raw):
            key = digest(raw)
            if key not in saved:
                save_new(blobs / key, raw)
                saved.add(key)
            return {"bytes": len(raw), "sha256": key}

        all_cases = [(name, raw[:65537], WORK, 8) for name, raw in cases()]
        valid = []
        for name, raw, _, _ in all_cases:
            try:
                decode(raw)
            except ValueError:
                continue
            valid.append(raw)
        assert valid
        rng = random.Random(0x230411)
        for i in range(2000):
            raw = bytearray(rng.choice(valid))
            action = rng.randrange(4)
            if action == 0:
                raw = raw[:rng.randrange(len(raw) + 1)]
            elif action == 1:
                raw.extend(rng.randbytes(rng.randrange(1, 9)))
            else:
                at = rng.randrange(len(raw))
                raw[at] ^= rng.randrange(1, 256)
            all_cases.append((f"original-fixed-mutation-{i}", bytes(raw[:65537]), WORK, 8))
        ordinary = struct.pack("<8s3Q", b"HIAQAZ02", 8, 8, 0) + b"abcdefgh"
        for workspace, source_size in ((WORK - 1, 8), (WORK + 1, 8), (WORK, 0), (WORK, 7)):
            all_cases.append((f"outer-{workspace}-{source_size}", ordinary, workspace, source_size))
        cases_log = (out / "cases.jsonl").open("x", buffering=1)
        compare = ctypes.CDLL(None).memcmp
        compare.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
        compare.restype = ctypes.c_int
        names = tuple(images)
        counts = {"accepted": 0, "refused": 0, "outer_view_refused": 0, "native_calls": 0}
        for ordinal, (name, encoded, workspace, source_size) in enumerate(all_cases):
            rows = {}
            for label, image in images.items():
                rows[label] = image.call(initial, encoded, workspace, source_size)
            assert len(set(rows.values())) == 1, (name, rows)
            first = images[names[0]]
            assert all(compare(first.address, images[label].address, WORK + 1) == 0 for label in names[1:]), name
            rc = rows[names[0]]
            window = ctypes.string_at(first.address + WINDOW, MAX_RAW)
            reconstructed = bytearray(initial)
            reconstructed[800000:800000 + len(encoded)] = encoded
            reconstructed[WINDOW:WINDOW + MAX_RAW] = window
            expected_buffer = ctypes.create_string_buffer(bytes(reconstructed), WORK + 1)
            assert compare(first.address, expected_buffer, WORK + 1) == 0, (name, "changed outside decoder target")
            if workspace != WORK or source_size != 8:
                assert rc == 0xffffffff
                counts["outer_view_refused"] += 1
            else:
                try:
                    wanted = decode(encoded)
                except ValueError:
                    assert rc == 0, (name, rc)
                    counts["refused"] += 1
                else:
                    assert rc == len(wanted) and window[:rc] == wanted, (name, rc, len(wanted))
                    counts["accepted"] += 1
            row = {"ordinal": ordinal, "name": name, "encoded": keep(encoded),
                   "workspace": workspace, "source_size": source_size, "results": rows,
                   "output_window": keep(window), "workspace_after_bytes": WORK + 1,
                   "workspace_after_sha256": digest(reconstructed),
                   "whole_workspace_equal": True, "outside_window_unchanged": True,
                   "source_output_canaries_unchanged": True}
            cases_log.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
            counts["native_calls"] += len(images)
        cases_log.flush()
        os.fsync(cases_log.fileno())
        cases_log.close()
        cases_log = None
        report["controls"] = dict(counts, cases=len(all_cases), retained_unique_blobs=len(saved),
                                  actual_full_workspace_bytes_compared_per_call=WORK + 1)
        after = source_inventory()
        save_new(out / "SOURCE-AFTER.json", json_bytes(after))
        assert before == after
        report["source_inputs_unchanged"] = True
        report["construction_calls"] = len(seeds.calls)
        assert all(row["passed"] for row in seeds.calls)
        report["passed"] = True
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        if cases_log is not None:
            cases_log.flush()
            os.fsync(cases_log.fileno())
            cases_log.close()
        if seeds is not None:
            seeds.save()
            seeds.call_stream.close()
        report["elapsed_ns"] = time.monotonic_ns() - began
        item = save_new(out / "REPORT.json", json_bytes(report))
        print(json.dumps({"report": item, "passed": report["passed"],
                          "construction_calls": report.get("construction_calls"),
                          "controls": report["controls"], "seconds": report["elapsed_ns"] / 1e9},
                         sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
