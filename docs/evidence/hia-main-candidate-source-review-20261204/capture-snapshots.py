#!/usr/bin/env python3
"""Reconstruct audit inputs from existing immutable Git objects, read-only."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--snapshots", type=Path, required=True)
    parser.add_argument("--authority", type=Path, required=True)
    args = parser.parse_args()
    review = json.loads(args.review.read_bytes())
    rows = []
    for row in review["source_files"]:
        result = subprocess.run(["git", "-C", str(args.repository), "cat-file", "blob", row["git_blob"]],
                                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        raw = result.stdout
        if len(raw) != row["bytes"] or hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("source bytes do not match the reviewed full file: " + row["path"])
        rows.append({k: row[k] for k in ("label", "ref", "path", "git_blob")} | {"content": raw.decode("utf-8")})
    authority = subprocess.run(["git", "-C", str(args.repository), "cat-file", "blob",
                                "78595c55b0b4a558954afc6ac0dcee8136d452fb"], check=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30).stdout
    if hashlib.sha256(authority).hexdigest() != "6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45":
        raise ValueError("native source authority bytes")
    args.authority.write_bytes(authority)
    args.snapshots.write_text(json.dumps({"schema": "hepta.hia.main-candidate-three-way-source-inputs.v1",
                                        "refs": review["refs"], "files": rows}, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
