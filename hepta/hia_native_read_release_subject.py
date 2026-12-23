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
DECLARED_PROFILE = "linux-x86_64-native-read-word-declared-operator-snapshot-v2"
DECLARED_SELECTION_KIND = "operator-pinned-native-read-declared-v2"
DECLARED_DOMAIN_SCHEMA = "hepta.hia.native-read-evidence-domain.v1"
DECLARED_DOMAIN_PROFILE = "native-read-word-declared-source-domain-v1"
DECLARED_SOURCE_PREFIX = "experiments/hia_native_worker_read_declared_v1/"
MAX_DECLARED_DOMAIN_BYTES = 65536
DECLARED_REPORT_CONTRACTS = {
    "installation": ("hepta.hia.declared-word-read-set-install-development.v1",
                     "declared-native-word-read-set-install-development-v1"),
    "capsule": ("hepta.hia.declared-native-word-read-capsule.v1",
                "declared-native-word-read-capsule-development-v1"),
    "ordinary_read": ("hepta.hia.declared-word-read-worker-development.v1",
                      "declared-native-word-read-worker-development-v1"),
}


# A component evidence domain is selected as one complete tuple. This
# projection does not authenticate report bytes or claim execution. The
# consumer must still capture each original report, check its profile,
# source, owner, limits and results, and bind the complete materials.
EVIDENCE_ORDER = ("installation", "capsule", "ordinary_read")
EVIDENCE_DOMAINS = ({'name': 'c245',
  'schemas': ('hepta.hia.c245-word-read-set-install-development.v1',
              'hepta.hia.c245-native-word-read-capsule.v1',
              'hepta.hia.c245-word-read-worker-development.v1'),
  'core': {'commit': 'c245535dbccdc304c5076f36157d069c8d9952cf',
           'tree': '8ac44bc4ca4cffba97bae50fc0190a9b3bfaa3ac'},
  'core_snapshot': {'bytes': 738699,
                    'sha256': '1caa84202467efde6e876d5fe3847ac5f0dc9f42cdef378b0e6f33a956116291'},
  'source_profiles': {'artifact': {'commit': '465c8fef592ab19ceb5cc4c3dd5a135b5fcf69e6',
                                   'tree': '89a4746a4148c9d766c86fc7d752a8cc04a9d8af'},
                      'business': {'commit': '1c9de0dd077c404d4e1d31ba012d41569ae504d2',
                                   'tree': 'cec0780a75dd08e0e66c0f633b3b2991942420e5'},
                      'carrier': {'commit': '465c8fef592ab19ceb5cc4c3dd5a135b5fcf69e6',
                                  'tree': '89a4746a4148c9d766c86fc7d752a8cc04a9d8af'},
                      'launcher': {'commit': '57d4dae7d874cc095a3a786f4e41c61f6ddfa98e',
                                   'tree': '15fc3ef32307d49eeffe817f842b7b0e7c767d65'},
                      'request': {'commit': '8ba0b294f75415a160ab7dfd623f2f5398d9e28a',
                                  'tree': '049c50c198549be4ea7924f6d9468d66ec10da44'},
                      'store': {'commit': '029e4d3af1c75b5b24e3f7898e78f39fe1818b26',
                                'tree': '0cce632338474bf7162810a52072d62d814dabda'}}},
 {'name': 'core82624',
  'schemas': ('hepta.hia.core82624-word-read-set-install-development.v1',
              'hepta.hia.core82624-native-word-read-capsule.v1',
              'hepta.hia.core82624-word-read-worker-development.v1'),
  'core': {'commit': '82624c4070a947982595e49b49d1a428675f6dd0',
           'tree': 'd1ad8a28295df6368492e01a6e08bb251c6fe998'},
  'core_snapshot': {'bytes': 788011,
                    'sha256': '624a42ff4f5e29836628f198a008e314c5d16b8503e941f418e6ecd15250760c'},
  'source_profiles': {'artifact': {'commit': 'dd414ac33e2d2461da93e7da83f19711899731a8',
                                   'tree': '466df4afd3e66ba4c31be3fe180c4c3d61a88dba'},
                      'business': {'commit': '8602d05305aeabbf35fc09b37a60ab1278262a18',
                                   'tree': '4870551ce7027427c9b14b52c6ed277684c894ba'},
                      'carrier': {'commit': 'dd414ac33e2d2461da93e7da83f19711899731a8',
                                  'tree': '466df4afd3e66ba4c31be3fe180c4c3d61a88dba'},
                      'launcher': {'commit': 'cecbfa8e0200979c5e14d5515ca597df6f4fec66',
                                   'tree': '28a98612d97135204f8331bec08262c843544e83'},
                      'request': {'commit': 'be1034f2eec1097b224a3450b2e6236c25cf0cd3',
                                  'tree': '29762a02bd7d74723dbc6544ffc236148709a8dd'},
                      'store': {'commit': '95edccf1cd7c0ee8a09e188ae600327fb539632d',
                                'tree': 'e844f60e63782c52010317e702b7fc8bd9926534'}}})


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


def _evidence_domain(source, evidence):
    schemas = tuple(evidence[name]["schema"] for name in EVIDENCE_ORDER)
    for domain in EVIDENCE_DOMAINS:
        if schemas == domain["schemas"]:
            if any(source[name] != domain[name]
                   for name in ("core", "core_snapshot", "source_profiles")):
                raise ValueError("native Read evidence source domain differs")
            return domain["name"]
    raise ValueError("native Read complete evidence schema domain differs")


def _validate_declared_domain(raw, expected_sha256):
    """Admit only canonical declaration bytes under an independent expected pin."""
    _pin(expected_sha256)
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_DECLARED_DOMAIN_BYTES:
        raise ValueError("complete bounded native Read declaration bytes required")
    if sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("native Read independently pinned declaration differs")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate native Read declaration field")
            result[key] = value
        return result

    def invalid(_):
        raise ValueError("non-finite native Read declaration number")

    try:
        domain = json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)
    except (ValueError, UnicodeError, RecursionError) as error:
        raise ValueError("complete native Read declaration JSON required") from error
    _closed(domain, ("schema", "profile", "source_prefix", "source_files", "source", "evidence"), "declaration")
    _uint(domain["source_files"], 100000, minimum=1)
    if (canonical(domain) != raw or domain["schema"] != DECLARED_DOMAIN_SCHEMA
            or domain["profile"] != DECLARED_DOMAIN_PROFILE
            or domain["source_prefix"] != DECLARED_SOURCE_PREFIX):
        raise ValueError("canonical native Read declared source protocol required")
    source = _closed(domain["source"],
        ("core", "core_snapshot", "retained_b3", "catalog", "source_profiles"), "declared source")
    _git(source["core"])
    for name, maximum in (("core_snapshot", 8 << 20), ("retained_b3", 1 << 20), ("catalog", 1 << 20)):
        _digest(source[name], maximum)
    _closed(source["source_profiles"], COMPONENTS, "declared producer closure")
    for value in source["source_profiles"].values():
        _git(value)
    evidence = _closed(domain["evidence"], EVIDENCE_ORDER, "declared evidence")
    for name in EVIDENCE_ORDER:
        value = _closed(evidence[name], ("schema", "profile", "producer"), "declared evidence slot")
        if (value["schema"], value["profile"]) != DECLARED_REPORT_CONTRACTS[name]:
            raise ValueError("native Read declared report protocol differs")
        _git(value["producer"])
    return domain


def _check_declared_subject(subject, domain, domain_raw, expected_sha256):
    reference = _closed(subject["evidence_domain"], ("bytes", "sha256", "declaration"),
                        "subject declaration reference")
    _uint(reference["bytes"], MAX_DECLARED_DOMAIN_BYTES, minimum=1)
    _pin(reference["sha256"])
    if (reference["bytes"] != len(domain_raw) or reference["sha256"] != expected_sha256
            or canonical(reference["declaration"]) != domain_raw):
        raise ValueError("native Read subject differs from the independently captured declaration")
    if canonical(subject["source"]) != canonical(domain["source"]):
        raise ValueError("native Read complete declared source differs")
    for name in EVIDENCE_ORDER:
        value, expected = subject["evidence"][name], domain["evidence"][name]
        if value["schema"] != expected["schema"] or canonical(value["producer"]) != canonical(expected["producer"]):
            raise ValueError("native Read declared evidence source differs: " + name)


def _validate_subject(raw, declared=None):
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
    _closed(subject, SUBJECT_FIELDS if declared is None else SUBJECT_FIELDS | {"evidence_domain"}, "subject")
    profile = PROFILE if declared is None else DECLARED_PROFILE
    selection = "operator-pinned-native-read-v2" if declared is None else DECLARED_SELECTION_KIND
    if (canonical(subject) != raw or subject["schema"] != SCHEMA or subject["profile"] != profile
            or subject["selection_kind"] != selection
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
    outside = [subject["capsule"], subject["native_identity"]]
    for name in EVIDENCE_ORDER:
        value = _closed(evidence[name], ("schema", "producer", "report"), "evidence reference")
        _git(value["producer"])
        _external(value["report"], 16 << 20)
        outside.append(value["report"])
    if declared is None:
        _evidence_domain(source, evidence)
    else:
        _check_declared_subject(subject, *declared)
    for index, left in enumerate(outside):
        if _overlap(left["path"], root) or any(_overlap(left["path"], right["path"]) for right in outside[index + 1:]):
            raise ValueError("native Read immutable external inputs overlap")
    material = _native_identity(subject)
    encoded = canonical(material, newline=False)
    if (material["bindings"] != identity or len(encoded) != subject["native_identity"]["bytes"]
            or sha256(encoded).hexdigest() != subject["native_identity"]["sha256"]):
        raise ValueError("native Read complete acyclic native identity differs")
    return subject


def validate_subject(raw):
    """Retain the two original closed domains without a declared-domain fallback."""
    return _validate_subject(raw)


def validate_subject_in_domain(raw, domain_raw, expected_domain_sha256):
    """Project the complete subject under separately captured operator declaration bytes.

    The expected pin must come from independent operator configuration. Subject
    fields and component reports cannot supply it. This pure validation does not
    authenticate those reports, inspect installed files or authorize execution.
    """
    domain = _validate_declared_domain(domain_raw, expected_domain_sha256)
    return _validate_subject(raw, (domain, domain_raw, expected_domain_sha256))


@dataclass(frozen=True)
class NativeReadJournalBinding:
    subject_sha256: str
    collection_sha256: str
    inventory_sha256: str


def journal_binding(raw):
    subject = validate_subject(raw)
    return NativeReadJournalBinding(sha256(raw).hexdigest(), subject["collection"]["sha256"],
                                    subject["installation"]["inventory_sha256"])


def journal_binding_in_domain(raw, domain_raw, expected_domain_sha256):
    subject = validate_subject_in_domain(raw, domain_raw, expected_domain_sha256)
    return NativeReadJournalBinding(sha256(raw).hexdigest(), subject["collection"]["sha256"],
                                    subject["installation"]["inventory_sha256"])
