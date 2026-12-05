"""Index the three existing generations from a completed current native chain.

This is only a location adapter for component builders. It does not execute a
cold replay, rewrite its original report, or grant a qualification. Both before
publication and through the ordinary public reader afterwards, the unchanged
complete cold admission gate must accept the original bytes and current source.
"""
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.hia_cold_compiler import (
    INDEX_SCHEMA, MAX_COMPILER_BYTES, MAX_REPORT_BYTES, _path, _regular,
    read_cold_build_inputs, read_native_locations,
)
from tools.hia_component_input_custody import _git, _head
from tools.hia_native_cold_admission import read_json


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _same_pin(value, raw, *, path=None):
    fields = {"bytes", "sha256"} if path is None else {"path", "bytes", "sha256"}
    return (type(value) is dict and set(value) == fields
            and type(value["bytes"]) is int and value["bytes"] == len(raw)
            and type(value["sha256"]) is str and value["sha256"] == sha256(raw).hexdigest()
            and (path is None or value["path"] == str(path)))


def _source_head(expected):
    _require(type(expected) is str and re.fullmatch(r"[0-9a-f]{40}", expected),
             "an exact original source commit is required")
    _require(_head(ROOT) == expected, "current source commit differs from the original cold chain")
    _require(not _git(ROOT, "status", "--porcelain=v1", "--untracked-files=all"),
             "current source tree must be clean")


def _capture(path, maximum):
    """Reuse the public reader's descriptor walk and retain regular-file identity."""
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and before.st_uid == os.geteuid(), "original input must be an owned, unaliased regular file")
    raw = _regular(path, maximum)
    after = path.lstat()
    identity = lambda row: (row.st_dev, row.st_ino, row.st_mode, row.st_uid,
                            row.st_nlink, row.st_size, row.st_mtime_ns, row.st_ctime_ns)
    _require(identity(before) == identity(after), "original input changed during capture")
    return raw, identity(after)


def _publish(path, raw):
    """Create only the standard sibling index, without following any parent."""
    parent = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            os.close(parent)
            parent = child
        directory = os.fstat(parent)
        _require(directory.st_uid == os.geteuid() and not stat.S_IMODE(directory.st_mode) & 0o022,
                 "native cold output directory must be owned and not writable by others")
        descriptor = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             0o400, dir_fd=parent)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(parent)
    finally:
        os.close(parent)


def index_generations(chain_report, *, head):
    """Return a location index only after unchanged public admission succeeds."""
    _source_head(head)
    chain_path = _path(str(Path(chain_report).absolute()))
    captured = {}

    def capture(path, maximum):
        value = _capture(path, maximum)
        captured[path] = (maximum, value)
        return value[0]

    def unchanged():
        for path, (maximum, expected) in captured.items():
            _require(_capture(path, maximum) == expected, "original cold-chain input changed: " + str(path))
        _source_head(head)

    chain_raw = capture(chain_path, MAX_REPORT_BYTES)
    chain = read_json(chain_raw)
    _require(type(chain) is dict
             and chain.get("schema") == "hepta.hia.current-native-production-chain.v1"
             and chain.get("passed") is True and chain.get("whole_cold_qualified") is True,
             "a completed current native cold chain is required")
    _require(chain.get("source_head") == head and chain.get("source") == str(ROOT)
             and type(chain.get("qualification_wall_limit_seconds")) is int
             and chain["qualification_wall_limit_seconds"] == 180
             and type(chain.get("cleanup_wall_limit_seconds")) is int
             and chain["cleanup_wall_limit_seconds"] == 3,
             "original cold chain source or fixed limits differ")
    cold_path = _path(chain.get("cold_storage")) / "cold/final-cold.json"
    index_path = cold_path.with_suffix(".generations.json")
    _require(not os.path.lexists(index_path), "native generation index already exists; preserve original evidence")
    cold_raw = capture(cold_path, MAX_REPORT_BYTES)
    _require(_same_pin(chain.get("cold"), cold_raw, path=cold_path),
             "chain does not bind the original cold report bytes and path")
    generations = chain.get("generations")
    _require(type(generations) is dict and set(generations) == {"B0", "B1", "B2", "B3", "M1", "M2", "M3"},
             "chain does not retain the complete original generation inventory")
    rows = []
    for number in range(1, 4):
        name = "B" + str(number)
        path = cold_path.parent / "qualification/base" / (name + ".flat")
        raw = capture(path, MAX_COMPILER_BYTES)
        _require(_same_pin(generations[name], raw), "physical generation differs from the chain: " + name)
        rows.append({"name": name, "produced_image": str(path),
                     "produced_bytes": len(raw), "produced_sha256": sha256(raw).hexdigest()})
    index = {"schema": INDEX_SCHEMA, "source_head": head,
             "native_report": {"path": str(cold_path), **_pin(cold_raw)},
             "generations": rows, "location_index_only": True,
             "hosted_qualification_claimed": False}
    index_raw = (json.dumps(index, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
    images = read_native_locations(cold_path, cold_raw, index_raw)
    # This is the existing complete native/legacy gate, not a weaker index test.
    from tools.build_hia_json_preflight import admit_cold_build
    sources = admit_cold_build(images[-1][1], cold_raw)
    unchanged()
    _publish(index_path, index_raw)
    # A failed post-publication readback never prints success or admits a build.
    # Leave actual bytes for diagnosis; the public reader always re-admits them.
    admitted = read_cold_build_inputs(cold_path)
    _require(admitted.native and admitted.source_head == head
             and admitted.report_bytes == cold_raw and admitted.location_bytes == index_raw
             and admitted.generations == tuple(images) and admitted.sources == sources,
             "published location index differs from complete public admission")
    admitted.unchanged()
    unchanged()
    return index_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain-report", type=Path, required=True)
    parser.add_argument("--head", required=True)
    args = parser.parse_args()
    index = index_generations(args.chain_report, head=args.head)
    print(json.dumps({"location_index": str(index), "location_index_only": True,
                      "hosted_qualification_claimed": False}, sort_keys=True))


if __name__ == "__main__":
    main()
