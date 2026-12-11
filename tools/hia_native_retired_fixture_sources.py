"""Read complete retired source bytes as explicitly historical fixture data.

The archive contains the 58 immutable blobs named by the existing retirement
document. It neither restores native source files nor changes a capture reader.
Current physical inputs and a historical fixture must retain separate custody.
"""
from __future__ import annotations

import base64
import gzip
from hashlib import sha1, sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_retired_fixture_sources.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
ARCHIVE = "tests/fixtures/hia_native_retired_sources_v1.json"
ARCHIVE_PIN = (1807579, "2a381293d97e85ba81018c4a9ed6dee92b5239a40400e3c1a15c464c71036568")
DOCUMENT = "docs/HIA_CORE_NATIVE_RETIREMENT.json"
DOCUMENT_PIN = (152793, "e9a4b0dec3b52dab75a1780718ee37b74d97ddd1fa9336b013a2fa30bb964935")
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
AUTHORITY_PIN = (112859, "f9ee94c7937c40ef68aacac70bcebd9a799ea920e22d99f90fced558f2d380ec")
COMMITS = (
    ("cc7edff0f9a79455a87b25fd57d2c0da7e65cc88", "1db55b4097d0d355ec32aa6c39292780bc70b438"),
    ("186975db45e6f5472b5453ff8265b8308591f796", "05d3e8bb3af0cad207858c2deb8e378df1d1f298"),
)
SOURCE_COUNT, SOURCE_BYTES = 58, 6123032
PAYLOAD_PIN = (8182320, "ff41dddba4bd321f14f026ffc8d7837b848ad4cf58a14d85b0f08f1ff185e8f5")
COMPRESSED_PIN = (1354822, "ff8c8ecb202da299f7b1a14110fb66c707f4c1d3414d1b56e7f049d4a2724e71")
FALSE_FLAGS = (
    "current_native_sources_restored", "current_physical_capture_rewritten",
    "historical_qualification_transferred", "native_execution_claimed",
    "whole_cold_qualified", "whole_native_delivery_qualified",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _checked(read=None):
    read = read or (lambda name: (ROOT / name).read_bytes())
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE
            and read(SELF) == EXECUTED_SOURCE,
            "executing historical archive reader differs")
    document_raw, authority_raw, archive_raw = (read(name) for name in (DOCUMENT, AUTHORITY, ARCHIVE))
    for raw, expected, name in ((document_raw, DOCUMENT_PIN, DOCUMENT),
                                (authority_raw, AUTHORITY_PIN, AUTHORITY),
                                (archive_raw, ARCHIVE_PIN, ARCHIVE)):
        require(type(raw) is bytes and pin(raw) == expected,
                "complete historical archive input differs: " + name)
    document, authority, archive = map(json.loads, (document_raw, authority_raw, archive_raw))
    require(document["schema"] == "hepta.hia.native-custody-retirement.v1"
            and (document["base_commit"], document["candidate_parent"]) == tuple(row[0] for row in COMMITS),
            "original retirement document provenance differs")
    rows = document["deleted_native_sources"]
    paths = [row["path"] for row in rows]
    require(len(rows) == SOURCE_COUNT and paths == sorted(set(paths))
            and sum(row["bytes"] for row in rows) == SOURCE_BYTES
            and all(set(row) == {"path", "bytes", "sha256", "git_blob"} for row in rows),
            "complete original retired source inventory differs")
    require(set(authority) == {"schema", "paths"}
            and authority["schema"] == "hepta.hia.native-source-authority.v1"
            and len(authority["paths"]) == 1878
            and authority["paths"] == sorted(set(authority["paths"]))
            and not set(paths).intersection(authority["paths"]),
            "historical files must be disjoint from the declared current source domain")
    require(set(archive) == {"schema", "retirement_document", "source_commits", "source_count",
                             "source_bytes", "payload", *FALSE_FLAGS}
            and encoded(archive) == archive_raw
            and archive["schema"] == "hepta.hia.retired-native-source-fixture.v1"
            and archive["retirement_document"] == {"path": DOCUMENT, "bytes": DOCUMENT_PIN[0],
                                                     "sha256": DOCUMENT_PIN[1]}
            and archive["source_commits"] == [{"commit": commit, "tree": tree} for commit, tree in COMMITS]
            and archive["source_count"] == SOURCE_COUNT and archive["source_bytes"] == SOURCE_BYTES
            and all(archive[name] is False for name in FALSE_FLAGS),
            "closed historical archive metadata differs")
    payload = archive["payload"]
    require(set(payload) == {"encoding", "bytes", "sha256", "compressed_bytes", "compressed_sha256", "data"}
            and payload["encoding"] == "base64-gzip-canonical-json"
            and (payload["bytes"], payload["sha256"]) == PAYLOAD_PIN
            and (payload["compressed_bytes"], payload["compressed_sha256"]) == COMPRESSED_PIN,
            "complete archive payload metadata differs")
    compressed = base64.b64decode(payload["data"], validate=True)
    require(pin(compressed) == COMPRESSED_PIN, "complete compressed historical payload differs")
    payload_raw = gzip.decompress(compressed)
    require(pin(payload_raw) == PAYLOAD_PIN, "complete uncompressed historical payload differs")
    payload_value = json.loads(payload_raw)
    require(set(payload_value) == {"schema", "files"}
            and payload_value["schema"] == "hepta.hia.retired-native-source-payload.v1"
            and encoded(payload_value) == payload_raw
            and len(payload_value["files"]) == SOURCE_COUNT,
            "closed canonical historical payload differs")
    historical = {}
    for original, row in zip(rows, payload_value["files"]):
        require(set(row) == {*original, "git_mode", "content_base64"}
                and {name: row[name] for name in original} == original
                and row["git_mode"] == "100644",
                "whole historical source row differs from retirement document")
        raw = base64.b64decode(row["content_base64"], validate=True)
        require(pin(raw) == (original["bytes"], original["sha256"])
                and sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == original["git_blob"],
                "complete historical source bytes differ: " + original["path"])
        historical[original["path"]] = raw
    require(tuple(historical) == tuple(paths), "complete historical source order differs")
    return historical, archive, rows


def load(read=None):
    """Return historical bytes; do not write paths or alter a physical reader."""
    return _checked(read)[0]


def observation(read=None):
    """Describe historical identities without claiming a current physical read."""
    historical, archive, rows = _checked(read)
    return {
        "schema": "hepta.hia.retired-native-source-fixture-observation.v1",
        "archive": {"path": ARCHIVE, "bytes": ARCHIVE_PIN[0], "sha256": ARCHIVE_PIN[1]},
        "retirement_document": archive["retirement_document"],
        "source_commits": archive["source_commits"],
        "historical_files": [dict(row, git_mode="100644") for row in rows],
        "historical_source_count": len(historical),
        "historical_source_bytes": sum(map(len, historical.values())),
        "declared_current_source_count": 1878,
        "historical_paths_disjoint_from_declared_current_domain": True,
        "current_physical_capture_claimed": False,
        **{name: False for name in FALSE_FLAGS},
    }
