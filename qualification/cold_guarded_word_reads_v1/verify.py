"""Independently verify every retained native component artifact."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile


def verify(archive, manifest):
    record = json.loads(Path(manifest).read_bytes())
    assert record["schema"] == "hepta.guarded-word-reads.component-evidence.v1"
    raw = Path(archive).read_bytes()
    assert {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} == record["archive"]
    expected = {row["path"]: row for row in record["members"]}
    assert len(expected) == len(record["members"])
    seen = set()
    total = 0
    with tarfile.open(archive, "r:xz") as stream:
        for member in stream:
            assert member.isfile() and member.name in expected and member.name not in seen
            value = stream.extractfile(member).read()
            row = expected[member.name]
            assert len(value) == row["bytes"] and sha256(value).hexdigest() == row["sha256"], member.name
            seen.add(member.name)
            total += len(value)
    assert seen == set(expected)
    assert record["whole_cold_qualified"] is False
    assert record["whole_native_delivery_qualified"] is False
    assert record["original_budgets_changed"] is False
    return {"passed": True, "members_verified": len(seen), "raw_member_bytes": total,
            "archive_bytes": len(raw), "archive_sha256": sha256(raw).hexdigest(),
            "new_native_execution_performed": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--manifest", type=Path,
                        default=Path(__file__).with_name("verification.json"))
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, args.manifest), sort_keys=True))
