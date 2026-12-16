"""Preserve existing compiler observation bytes; no product code is imported or run."""
from pathlib import Path
import gzip
import io
import json
import sys
import tarfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import capture, pin, parse_json, save_raw, save_json, snapshot_tree

ROOT = Path("/tmp/hia-current-core-compiler-observation-001")
PEER = Path("/tmp/root-current-core-compiler-peer-38b4")
OUT = HERE / "custody-originals-001"
ROOT_READBACK = "d21943c3311effca58e4981ccbc5abc8b72a64f8"


def main():
    OUT.mkdir(mode=0o700)
    started = time.monotonic_ns()
    peer_raw, peer_before = capture(PEER / "ACTUAL_READBACK.json")
    if pin(peer_raw)["git_blob"] != ROOT_READBACK:
        raise ValueError("fixed independent original-data readback differs")
    peer = parse_json(peer_raw)
    if (peer["status"] != "ALL_ORIGINAL_DATA_PASS" or peer["new_native_calls"] != 0
            or peer["project_imports"] != 0 or peer["members_count"] != 53
            or peer["original_bytes"] != 6337277 or peer["original_native_calls"] != 1):
        raise ValueError("independent readback scope differs")
    before = snapshot_tree(ROOT)
    if before["errors"] or set(before["files"]) != set(peer["members"]):
        raise ValueError("complete original file set differs")
    raws = {}
    for name, expected in peer["members"].items():
        raw, actual = capture(ROOT / name)
        if ({k: actual[k] for k in ("bytes", "sha256", "git_blob", "mode")} != expected
                or actual != before["files"][name]):
            raise ValueError("original bytes or physical identity differ: " + name)
        raws[name] = raw
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, mode="wb", mtime=0, filename="") as gz:
        with tarfile.open(fileobj=gz, mode="w|", format=tarfile.USTAR_FORMAT) as tar:
            for name, raw in sorted(raws.items()):
                info = tarfile.TarInfo(name)
                info.size, info.mode, info.mtime = len(raw), before["files"][name]["mode"], 0
                tar.addfile(info, io.BytesIO(raw))
    archive = stream.getvalue()
    restored = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for member in tar:
            if not member.isfile() or member.name in restored or member.name not in raws:
                raise ValueError("unexpected archive entry")
            restored[member.name] = tar.extractfile(member).read()
            if (restored[member.name] != raws[member.name]
                    or member.mode != before["files"][member.name]["mode"]):
                raise ValueError("full archive member readback differs")
    if restored != raws:
        raise ValueError("complete archive set differs")
    archive_row = save_raw(OUT / "ORIGINALS.tar.gz", archive)
    after = snapshot_tree(ROOT)
    if before != after or after["errors"] or capture(PEER / "ACTUAL_READBACK.json")[1] != peer_before:
        raise ValueError("original or independent readback changed during transport")
    result = {"schema": "hepta.current-core.compiler-original-transport.v1", "passed": True,
              "new_product_calls": 0, "project_code_imported": False,
              "original_root": str(ROOT), "original_files": 53, "original_bytes": 6337277,
              "archive": archive_row, "archive_all_members_exact": True,
              "original_content_and_physical_identity_unchanged": True,
              "original_normal_call_passed": True, "original_native_calls": 1,
              "new_general_compiler_or_release_qualification": False,
              "independent_original_data_reader": pin(peer_raw),
              "before": before, "after": after,
              "elapsed_ns": time.monotonic_ns() - started}
    save_json(OUT / "TRANSPORT_READBACK.json", result)
    print(json.dumps({k: result[k] for k in ("passed", "original_files", "original_bytes",
                                          "archive", "new_product_calls")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
