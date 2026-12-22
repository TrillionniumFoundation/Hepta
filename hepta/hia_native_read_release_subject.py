"""Closed native Read subject bindings for a private release journal.

This is a data projection of an operator-admitted subject. It never captures an
installation, authenticates component reports, launches a Worker, or authorizes
release. The complete original subject bytes remain the journal identity. A
retained journal uses those bytes rather than a new ambient catalog selection.
"""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json

SCHEMA = "hepta.hia.worker-release-subject.v2"
PROFILE = "linux-x86_64-native-read-word-operator-snapshot-v2"
TARGET = "linux-x86_64-lp64"
PLATFORM_SHA256 = "3f0463c32d607c007e3367662f0f813df604bf95ae5dd3aadf1dfa90edf3f8b2"
COMPONENTS = ("artifact", "business", "carrier", "launcher", "request", "store")
ROLE_NAMES = (
    "hia-worker-admit", "hia-worker-journal-call", "hia-agent-worker-arguments",
    "hia-agent-mcp-input-schema", "hia-agent-journal-read-workflow",
    "hia-agent-journal", "hia-agent-read-carrier", "hia-agent-store",
    "hia-agent-store-ready", "hia-agent-read-effect", "hia-agent-read-request",
    "hia-agent-read-page", "hia-worker-data", "hia-artifact", "hia-agent-store-unique",
    "hia-worker-response", "hia-agent-mcp-response-schema", "hia-agent-journal-cost",
    "hia-worker-terminal",
)
PHYSICAL_NAMES = (
    "hia-agent-batch-commit", "hia-agent-journal", "hia-agent-journal-cost",
    "hia-agent-journal-read-workflow", "hia-agent-mcp-input-schema",
    "hia-agent-mcp-response-schema", "hia-agent-read-carrier", "hia-agent-read-effect",
    "hia-agent-read-launcher", "hia-agent-read-page", "hia-agent-read-request",
    "hia-agent-store", "hia-agent-store-init", "hia-agent-store-ready",
    "hia-agent-store-unique", "hia-agent-worker-arguments", "hia-artifact",
    "hia-sqlite-agent-cost-sequence", "hia-worker-admit", "hia-worker-data",
    "hia-worker-journal-call", "hia-worker-response", "hia-worker-terminal",
    "module-0.bin", "module-1.bin", "module-2.bin", "module-3.bin",
)
OUTER_ARGV = ["launcher", "absolute_state_root", "absolute_release_root",
              "absolute_capsule_path", "lowercase_capsule_sha256"]
LIMITS = {
    "native_process_seconds": 3, "wall_seconds": 20, "cleanup_seconds": 3,
    "CPU_seconds": 10, "address_bytes": 2 << 30, "stack_bytes": 8 << 20,
    "core_bytes": 0, "file_bytes": 67112960, "output_bytes": 8 << 20,
    "stderr_bytes": 1 << 16, "request_bytes": 512 << 10, "nofile": "inherit-and-check",
}
SUBJECT_FIELDS = {
    "schema", "profile", "selection_kind", "implementation", "target", "source",
    "collection", "installation", "roles", "capsule", "native_identity", "identity",
    "capsule_authority", "launcher_platform", "evidence", "limits",
}


def canonical(value, *, newline=True):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return raw + (b"\n" if newline else b"")


def _closed(value, fields, label):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError("closed native Read " + label + " required")
    return value


def _uint(value, maximum, *, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("bounded native Read unsigned integer required")
    return value


def _hex(value, size):
    if (type(value) is not str or len(value) != size or value == "0" * size
            or any(c not in "0123456789abcdef" for c in value)):
        raise ValueError("nonzero lowercase native Read identity required")
    return value


def _pin(value):
    return _hex(value, 64)


def _git(value):
    _closed(value, ("commit", "tree"), "Git source")
    _hex(value["commit"], 40)
    _hex(value["tree"], 40)


def _digest(value, maximum):
    _closed(value, ("bytes", "sha256"), "byte digest")
    _uint(value["bytes"], maximum, minimum=1)
    _pin(value["sha256"])


def _path(value):
    if (type(value) is not str or not value.startswith("/") or value == "/"
            or len(value.encode("utf-8")) > 4095 or "\0" in value
            or any(part in ("", ".", "..") for part in value.split("/")[1:])):
        raise ValueError("canonical native Read operator path required")
    return value


def _overlap(left, right):
    return left == right or left.startswith(right + "/") or right.startswith(left + "/")


def _external(value, maximum):
    _closed(value, ("path", "bytes", "mode", "sha256"), "external file")
    _path(value["path"])
    _uint(value["bytes"], maximum, minimum=1)
    _pin(value["sha256"])
    if type(value["mode"]) is not int or value["mode"] not in (0o400, 0o600):
        raise ValueError("native Read external file mode differs")


def _kind(name):
    if name.startswith("module-"):
        return "Store-module", "store", 0o400
    if name == "hia-artifact":
        component = "artifact"
    elif name == "hia-agent-read-carrier":
        component = "carrier"
    elif name == "hia-agent-read-launcher":
        component = "launcher"
    elif name in ("hia-agent-store", "hia-agent-store-init", "hia-agent-batch-commit",
                  "hia-sqlite-agent-cost-sequence"):
        component = "store"
    elif name in ("hia-agent-journal", "hia-agent-journal-cost", "hia-agent-journal-read-workflow",
                  "hia-agent-read-effect", "hia-agent-read-page", "hia-agent-read-request",
                  "hia-agent-store-ready", "hia-agent-store-unique"):
        component = "business"
    else:
        component = "request"
    return ("Store-cost-ELF" if name == "hia-sqlite-agent-cost-sequence" else "ELF",
            component, 0o500)


def _native_identity(subject):
    source, installation = subject["source"], subject["installation"]
    backend = {
        "schema": "hepta.hia.native-read.backend.v1", "core": source["core"],
        "core_snapshot": source["core_snapshot"], "retained_B3": source["retained_b3"],
        "target": TARGET, "integer_decimal_limit": 4300,
        "source_profiles": source["source_profiles"], "fresh_cold_qualification_inherited": False,
    }
    helpers = {
        "schema": "hepta.hia.native-read.helpers.v1",
        "physical_files": {row["path"]: {"bytes": row["bytes"], "component": row["component"],
                           "kind": row["kind"], "mode": format(row["mode"], "04o"),
                           "sha256": row["sha256"]} for row in installation["inventory"]["files"]},
        "logical_roles": list(ROLE_NAMES), "outer_argv": OUTER_ARGV,
        "capsule_authority": subject["capsule_authority"],
        "launcher_platform": subject["launcher_platform"],
    }
    backend_sha = sha256(canonical(backend, newline=False)).hexdigest()
    helpers_sha = sha256(canonical(helpers, newline=False)).hexdigest()
    worker = {
        "schema": "hepta.hia.native-read.worker.v1",
        "release_set": {"bytes": subject["collection"]["bytes"],
                        "sha256": subject["collection"]["sha256"]},
        "backend_sha256": backend_sha, "native_helpers_sha256": helpers_sha,
        "catalog_sha256": source["catalog"]["sha256"], "capsule_outside_collection": True,
    }
    bindings = {"worker_sha256": sha256(canonical(worker, newline=False)).hexdigest(),
                "backend_sha256": backend_sha, "native_helpers_sha256": helpers_sha,
                "catalog_sha256": source["catalog"]["sha256"]}
    return {
        "schema": "hepta.hia.native-read.installation.v1", "implementation": "native-hia-read",
        "backend": backend, "helpers": helpers, "worker": worker, "bindings": bindings,
        "python_installation_identity_used": False, "cold_qualified": False,
        "final_release_pair_qualified": False, "installed_worker_qualified": False,
        "ordinary_mcp_worker_qualified": False, "release_or_recovery_qualified": False,
        "subject_publication_authorized": False, "whole_worker_release_qualified": False,
    }


def validate_subject(raw):
    """Validate data relationships only, without filesystem or current-catalog I/O."""
    if type(raw) is not bytes or not 0 < len(raw) <= 1 << 20:
        raise ValueError("complete bounded native Read subject bytes required")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate native Read subject field")
            result[key] = value
        return result

    def invalid(_):
        raise ValueError("non-finite native Read subject number")

    subject = json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)
    _closed(subject, SUBJECT_FIELDS, "subject")
    if (canonical(subject) != raw or subject["schema"] != SCHEMA or subject["profile"] != PROFILE
            or subject["selection_kind"] != "operator-pinned-native-read-v2"
            or subject["implementation"] != "native-hia-read" or subject["target"] != TARGET):
        raise ValueError("original canonical native Read v2 subject required")
    _closed(subject["limits"], LIMITS, "resource limits")
    for key, value in LIMITS.items():
        if type(subject["limits"][key]) is not type(value) or subject["limits"][key] != value:
            raise ValueError("native Read original resource contract differs")
    source = _closed(subject["source"], ("core", "core_snapshot", "retained_b3", "catalog", "source_profiles"), "source")
    _git(source["core"])
    for name, maximum in (("core_snapshot", 8 << 20), ("retained_b3", 1 << 20), ("catalog", 1 << 20)):
        _digest(source[name], maximum)
    _closed(source["source_profiles"], COMPONENTS, "producer closure")
    for value in source["source_profiles"].values():
        _git(value)
    identity = _closed(subject["identity"], ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256"), "identity")
    for value in identity.values():
        _pin(value)
    if source["catalog"]["sha256"] != identity["catalog_sha256"]:
        raise ValueError("native Read original catalog identities differ")
    collection = _closed(subject["collection"], ("format", "bytes", "sha256", "volumes", "members", "manifest_bytes", "manifest_sha256"), "collection")
    for name in ("sha256", "manifest_sha256"):
        _pin(collection[name])
    for name in ("bytes", "volumes", "members", "manifest_bytes"):
        _uint(collection[name], 64 << 20, minimum=1)
    installation = _closed(subject["installation"], ("root", "inventory", "inventory_sha256", "launcher"), "installation")
    root = _path(installation["root"])
    _pin(installation["inventory_sha256"])
    inventory = _closed(installation["inventory"], ("files", "directories"), "inventory")
    if (type(inventory["files"]) is not list or len(inventory["files"]) != len(PHYSICAL_NAMES)
            or inventory["directories"] != [{"path": "", "mode": 0o500}]
            or type(inventory["directories"]) is not list
            or type(inventory["directories"][0]["mode"]) is not int
            or root.rsplit("/", 1)[1] != collection["sha256"]):
        raise ValueError("complete flat digest-named native Read installation required")
    table, manifest_bytes, volume_bytes = {}, 128, 24
    for row, name in zip(inventory["files"], PHYSICAL_NAMES):
        _closed(row, ("path", "bytes", "mode", "sha256", "kind", "component"), "physical row")
        kind, component, mode = _kind(name)
        if (row["path"] != name or row["kind"] != kind or row["component"] != component
                or type(row["mode"]) is not int or row["mode"] != mode):
            raise ValueError("native Read physical row differs")
        _uint(row["bytes"], 8 << 20, minimum=64)
        _pin(row["sha256"])
        table[name] = row
        manifest_bytes += 72 + len(name)
        volume_bytes += 24 + len(name) + row["bytes"]
    if (installation["launcher"] != table["hia-agent-read-launcher"]
            or sha256(canonical(inventory)).hexdigest() != installation["inventory_sha256"]):
        raise ValueError("native Read complete launcher/inventory binding differs")
    if (collection["format"] != "HIASET01" or collection["volumes"] != 1
            or collection["members"] != len(PHYSICAL_NAMES)
            or collection["manifest_bytes"] != manifest_bytes
            or collection["bytes"] != manifest_bytes + volume_bytes):
        raise ValueError("native Read one-volume collection extent differs")
    if type(subject["roles"]) is not list or len(subject["roles"]) != len(ROLE_NAMES):
        raise ValueError("native Read exact logical role closure required")
    for ordinal, (role, name) in enumerate(zip(subject["roles"], ROLE_NAMES), 1):
        _closed(role, ("ordinal", "name", "bytes", "sha256"), "role")
        _uint(role["ordinal"], 19, minimum=1)
        _uint(role["bytes"], 8 << 20, minimum=64)
        if (role["ordinal"] != ordinal or role["name"] != name or role["bytes"] != table[name]["bytes"]
                or role["sha256"] != table[name]["sha256"]):
            raise ValueError("native Read role order or full image identity differs")
    _external(subject["capsule"], 1 << 20)
    _external(subject["native_identity"], 65536)
    _digest(subject["capsule_authority"], 1 << 20)
    _digest(subject["launcher_platform"], 6192)
    if (subject["launcher_platform"] != {"bytes": 6192, "sha256": PLATFORM_SHA256}
            or installation["launcher"]["bytes"] != 176 + 6192 + subject["capsule_authority"]["bytes"]):
        raise ValueError("native Read complete launcher/platform/authority relation differs")
    evidence = _closed(subject["evidence"], ("installation", "capsule", "ordinary_read"), "evidence references")
    schemas = {"installation": "hepta.hia.c245-word-read-set-install-development.v1",
               "capsule": "hepta.hia.c245-native-word-read-capsule.v1",
               "ordinary_read": "hepta.hia.c245-word-read-worker-development.v1"}
    outside = [subject["capsule"], subject["native_identity"]]
    for name, schema in schemas.items():
        value = _closed(evidence[name], ("schema", "producer", "report"), "evidence reference")
        if value["schema"] != schema:
            raise ValueError("native Read evidence schema differs")
        _git(value["producer"])
        _external(value["report"], 16 << 20)
        outside.append(value["report"])
    for index, left in enumerate(outside):
        if _overlap(left["path"], root) or any(_overlap(left["path"], right["path"]) for right in outside[index + 1:]):
            raise ValueError("native Read immutable external inputs overlap")
    material = _native_identity(subject)
    encoded = canonical(material, newline=False)
    if (material["bindings"] != identity or len(encoded) != subject["native_identity"]["bytes"]
            or sha256(encoded).hexdigest() != subject["native_identity"]["sha256"]):
        raise ValueError("native Read complete acyclic native identity differs")
    return subject


@dataclass(frozen=True)
class NativeReadJournalBinding:
    subject_sha256: str
    collection_sha256: str
    inventory_sha256: str


def journal_binding(raw):
    subject = validate_subject(raw)
    return NativeReadJournalBinding(sha256(raw).hexdigest(), subject["collection"]["sha256"],
                                    subject["installation"]["inventory_sha256"])
