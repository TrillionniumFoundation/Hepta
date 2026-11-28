"""Independent data-only readback of retained constant-access component evidence."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def verify(report_path, archive_path):
    report = json.loads(Path(report_path).read_bytes())
    raw = Path(archive_path).read_bytes()
    assert pin(raw) == report["archive"]
    expected = {row["path"]: row for row in report["members"]}
    assert len(expected) == len(report["members"])
    found = set(); local = None
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as archive:
        for member in archive:
            assert member.isfile() and member.name in expected and member.name not in found
            body = archive.extractfile(member).read()
            assert pin(body) == {k: expected[member.name][k] for k in ("bytes", "sha256")}
            found.add(member.name)
            if member.name == "local-current-evidence.tar.xz":
                local = body
    assert found == set(expected) and pin(local) == report["local_archive"]
    expected = {row["path"]: row for row in report["local_members"]}
    found = set()
    with tarfile.open(fileobj=io.BytesIO(local), mode="r:xz") as archive:
        for member in archive:
            assert member.isfile() and member.name in expected and member.name not in found
            body = archive.extractfile(member).read()
            assert pin(body) == {k: expected[member.name][k] for k in ("bytes", "sha256")}
            found.add(member.name)
    assert found == set(expected)
    component = report["reports"]["local-component"]
    assert component["passed"] and component["entry_programs"] == 49
    assert component["entry_controls"] == 441 and component["alias_controls"] == 878
    assert component["entire_alias_dispatch_and_fallback_unchanged"]
    corpus = report["reports"]["sha-corpus"]
    assert corpus["passed"] and corpus["files"] == 1293 and corpus["state_comparisons"] == 7125
    phase = report["reports"]["phase"]
    assert phase["passed"] and phase["entire_original_journal_archive_and_receipt_equal"]
    assert all(row["complete_native_phase_and_archive_passed"] for row in phase["runs"])
    assert not report["whole_cold_qualified"] and not report["qualification_budgets_changed"]
    print(json.dumps({"passed": True, "data_only": True, "archive": report["archive"],
                      "members": len(report["members"]), "local_members": len(found),
                      "whole_cold_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    verify(args.report, args.archive)
