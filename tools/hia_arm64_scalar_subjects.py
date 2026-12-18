"""Strict retained six-owner objects for the two finite ARM64 CPU observers.

This consumer never maps an HIA image, builds an object, or runs an SMT query.
The caller must independently review the original producer request/terminal
and explicitly pin this complete manifest. Receipt checks bind retained
observations; they are not a fresh native-entry or semantic proof.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat

SCHEMA = "hepta.hia.arm64-six-owner-platform-subjects.v1"
PROFILE = "hepta.hia.program.arm64-scalar-hia-lowering-object.v3"
TARGETS = ("arm64-apple-macos13", "aarch64-linux-android")
FORMATS = ("MACHO64", "ELF64")
SCALAR_PROFILES = ("hepta.hia.program.macos-arm64-scalar-object-hosted.v1",
                   "hepta.hia.program.android-arm64-scalar-object-hosted.v1")
MAX_FILE = 8 << 20
MAX_TOTAL = 32 << 20
OWNER_SOURCES = {
    "json_decode_identity": ("json-decode", "json_decode"),
    "json_canonical_identity": ("json-canonical", "json_canonical"),
    "core_admission_identity": ("core-admission", "core_admission"),
    "packet_identity": ("arm64-scalar-packet", "arm64_scalar_packet"),
    "lowering_identity": ("arm64-scalar-lowering", "arm64_scalar_lowering"),
    "container_identity": ("arm64-object-container", "arm64_object_container"),
}
REF_FIELDS = {"path", "bytes", "sha256"}
ROW_FIELDS = {"name", "target", "raw_core", "cases", "canonical_core", "object",
              "import_diagnostics", "import_request", "import_report",
              "build_receipt", "worker_request", "worker_report"}


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_RETAINED_ARM64_SUBJECTS: " + message)


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def digest(value, width=64):
    return type(value) is str and re.fullmatch("[0-9a-f]{" + str(width) + "}", value) is not None


def document(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def constant(_value):
        raise ValueError("nonfinite JSON is not a retained record")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def _identity(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_nlink,
            value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def _read(path, limit):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
            and before.st_nlink == 1 and not before.st_mode & 0o022
            and 0 < before.st_size <= limit, "owned bounded ordinary input")
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(_identity(os.fstat(descriptor)) == _identity(before), "input changed before open")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(limit + 1)
        require(len(raw) == before.st_size
                and _identity(os.fstat(descriptor)) == _identity(before)
                and _identity(path.lstat()) == _identity(before), "input changed while reading")
    finally:
        os.close(descriptor)
    return raw, _identity(before)


def _tree(records):
    nodes = {}
    for name, row in records.items():
        require(type(name) is str, "ordinary source-map member")
        parts = PurePosixPath(name).parts
        require(type(name) is str and parts and not name.startswith("/")
                and name == "/".join(parts) and all(part not in ("", ".", "..") for part in parts),
                "ordinary source-map member")
        require(type(row) is dict and set(row) == {"mode", "size", "sha256", "git_blob"}
                and row["mode"] in ("100644", "100755")
                and type(row["size"]) is int and row["size"] >= 0
                and digest(row["sha256"]) and digest(row["git_blob"], 40), "complete source-map row")
        node = nodes
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            require(type(node) is dict, "source-map path collision")
        require(parts[-1] not in node, "source-map path collision")
        node[parts[-1]] = (row["mode"], bytes.fromhex(row["git_blob"]))
    def encoded(node):
        data = bytearray()
        for name, value in sorted(node.items(), key=lambda item:
                                 item[0].encode() + (b"/" if type(item[1]) is dict else b"")):
            mode, value = ("40000", encoded(value)) if type(value) is dict else value
            data.extend(mode.encode() + b" " + name.encode() + b"\0" + value)
        return sha1(b"tree " + str(len(data)).encode() + b"\0" + data).digest()
    return encoded(nodes).hex()


def _installation_sources():
    # These are the actual installed-worker authority lists. Importing their
    # declarations does not construct a selected native owner or call an entry.
    from hepta import hia_agent_contract as contract
    names = tuple("docs/" + name for name in contract.DISCOVERY_FILES)
    for symbol in ("NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES", "COMPILER_BUILD_FILES",
                   "SCALAR_LEAF_BUILD_FILES",
                   "PUBLICATION_BUILD_FILES", "BACKEND_BUILD_FILES", "EMITTER_BUILD_FILES",
                   "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES",
                   "EXECUTION_OBSERVATION_BUILD_FILES", "CONTINUATION_BUILD_FILES",
                   "OBJECT_VALIDATION_FILES"):
        names += getattr(contract, symbol)
    return names


def _source_pins(source_map):
    from hepta.hia_agent_store import wire as request_wire
    package = {name: row["sha256"] for name, row in source_map.items()
               if name.startswith("hepta/") and name.endswith(".py")
               and not name.startswith("hepta/_data/")}
    entries = dict(package)
    for name in _installation_sources():
        require(name in source_map, "complete installed-worker source authority")
        entries[name] = source_map[name]["sha256"]
    snapshot = {name[len("hepta/"):]: value for name, value in package.items()}
    return {"worker_sha256": sha256(request_wire(entries)).hexdigest(),
            "catalog_sha256": entries["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"],
            "source_snapshot_sha256": sha256(json.dumps(
                snapshot, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}


@dataclass(frozen=True)
class RetainedScalarObject:
    object_bytes: bytes
    text_bytes: bytes
    receipt: dict


class RetainedScalarSubjects:
    """One pinned 22-object input; both target tables are checked before commands."""

    def __init__(self, path, expected_sha256, *, target, consumer_source, workload, fixtures):
        # This entry is also used independently of either platform qualifier.
        # Refuse selections before any read, wire rendering or Core validation:
        # those otherwise pure-looking calls may consult selected native owners.
        from hepta.hia_arm64_scalar import _require_hosted_selection
        from hepta.hia_native_helpers import require_no_raw_core_intake
        _require_hosted_selection()
        require_no_raw_core_intake()
        require(target in TARGETS and digest(expected_sha256), "explicit target and manifest SHA256")
        path = Path(path).absolute()
        require(not path.is_symlink(), "ordinary manifest file")
        self.root = path.parent.resolve(strict=True)
        path = self.root / path.name
        parent = self.root.lstat()
        require(stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.geteuid()
                and not parent.st_mode & 0o022, "owned ordinary manifest parent")
        self._retained = {}
        self._total = 0
        self._manifest_name = path.name
        raw, identity = _read(path, MAX_FILE)
        require(sha256(raw).hexdigest() == expected_sha256, "manifest SHA256 differs")
        self._remember(path.name, raw, identity)
        value = document(raw)
        require(type(value) is dict and set(value) == {
            "schema", "owner_profile", "producer_source", "owner_binding",
            "owner_manifests", "producer_anchors", "subjects"}, "closed subjects manifest")
        require(value["schema"] == SCHEMA and value["owner_profile"] == PROFILE,
                "explicit six-owner subject profile required")
        source = value["producer_source"]
        require(type(source) is dict and set(source) == {
            "commit", "tree", "files", "bytes", "manifest", "source_snapshot_sha256"}
            and digest(source["commit"], 40) and digest(source["tree"], 40)
            and digest(source["source_snapshot_sha256"])
            and type(source["files"]) is int and 1 <= source["files"] <= 10000
            and type(source["bytes"]) is int and source["bytes"] > 0,
            "complete producer source identity")
        source_raw = self.read(source["manifest"])
        source_map = document(source_raw)
        require(type(source_map) is dict and len(source_map) == source["files"]
                and _tree(source_map) == source["tree"]
                and sum(row["size"] for row in source_map.values()) == source["bytes"],
                "retained full source-map tree/denominator differs")
        require(type(consumer_source) is dict, "actual consumer source map required")
        producer_package = {name: row["sha256"] for name, row in source_map.items()
                            if name.startswith("hepta/") and name.endswith(".py")}
        consumer_package = {name: digest_value for name, digest_value in consumer_source.items()
                            if name.startswith("hepta/") and name.endswith(".py")}
        require(producer_package and producer_package == consumer_package,
                "consumer validation package differs from producer source")
        self._source_identity = _source_pins(source_map)
        require(source["source_snapshot_sha256"] == self._source_identity["source_snapshot_sha256"],
                "producer snapshot differs from its actual package source map")
        owners = value["owner_binding"]
        require(type(owners) is dict and set(owners) == {*OWNER_SOURCES, "compiler_sha256"}
                and digest(owners["compiler_sha256"])
                and type(value["owner_manifests"]) is dict
                and set(value["owner_manifests"]) == set(OWNER_SOURCES), "six complete owner pins")
        paths, pins = set(), set()
        for role, (protocol, source_name) in OWNER_SOURCES.items():
            selected = owners[role]
            require(type(selected) is dict and set(selected) == {
                "schema", "host", "manifest_path", "manifest_sha256", "source_sha256",
                "image_path", "image_sha256", "compiler_sha256"}, "closed owner identity")
            require(selected["schema"] == "hepta.hia." + protocol + "-native.v1"
                    and selected["host"] == "linux-x86_64-lp64"
                    and selected["compiler_sha256"] == owners["compiler_sha256"]
                    and all(digest(selected[key]) for key in
                            ("manifest_sha256", "image_sha256", "source_sha256"))
                    and all(type(selected[key]) is str and selected[key].startswith("/")
                            for key in ("manifest_path", "image_path")), "original owner identity")
            source_name = "examples/hia_bootstrap/" + source_name + ".hepta"
            require(source_name in source_map and
                    source_map[source_name]["sha256"] == selected["source_sha256"],
                    "owner source does not belong to producer source tree")
            manifest_raw = self.read(value["owner_manifests"][role])
            manifest = document(manifest_raw)
            require(sha256(manifest_raw).hexdigest() == selected["manifest_sha256"]
                    and type(manifest) is dict and set(manifest) == {
                        "schema", "source_sha256", "image_path", "image_sha256", "compiler_sha256"}
                    and all(manifest[key] == selected[key] for key in
                            ("schema", "source_sha256", "image_sha256", "compiler_sha256")),
                    "original owner manifest bytes/pins differ")
            # The native image is retained on the producer. This consumer does
            # not resolve its Linux path, copy/map it, or claim a fresh read.
            require(type(manifest["image_path"]) is str and manifest["image_path"],
                    "original image location required")
            declared_image = PurePosixPath(manifest["image_path"])
            if not declared_image.is_absolute():
                declared_image = PurePosixPath(selected["manifest_path"]).parent / declared_image
            require(".." not in declared_image.parts
                    and str(declared_image) == selected["image_path"],
                    "original manifest and selected image locations differ")
            paths.add(selected["manifest_path"]); pins.add(selected["manifest_sha256"])
        require(len(paths) == 6 and len(pins) == 6, "distinct six owner selections")
        expected = [(item["name"], selected_target) for selected_target in TARGETS for item in workload]
        rows = value["subjects"]
        require(len(workload) == 11 and sum(len(item["cases"]) for item in workload) == 868
                and type(rows) is list and len(rows) == 22
                and all(type(row) is dict for row in rows)
                and [(row.get("name"), row.get("target")) for row in rows] == expected,
                "exact ordered eleven-program/two-target inventory")
        self._objects = {}
        for row in rows:
            require(type(row) is dict and set(row) == ROW_FIELDS, "closed subject row")
            fixture = next(item for item in workload if item["name"] == row["name"])
            input_raw = self.read(row["raw_core"])
            cases_raw = self.read(row["cases"])
            require(input_raw == fixtures[row["name"] + ".core.json"]
                    and cases_raw == fixtures[row["name"] + ".cases.json"],
                    "original portable Core/case bytes differ")
            canonical = self.read(row["canonical_core"])
            obj = self.read(row["object"], limit=65536)
            original_build_raw = self.read(row["build_receipt"])
            original_build = document(original_build_raw)
            request = document(self.read(row["worker_request"]))
            report = document(self.read(row["worker_report"]))
            imported_raw = self.read(row["import_diagnostics"])
            imported = document(imported_raw)
            import_request = document(self.read(row["import_request"]))
            import_report = document(self.read(row["import_report"]))
            self._check_record(row, fixture, input_raw, canonical, obj, original_build_raw,
                               original_build, request, report, imported_raw, imported,
                               import_request, import_report, owners, source)
        self._check_anchors(value["producer_anchors"], rows, source, source_raw)
        self.target = target
        self.manifest_sha256 = expected_sha256
        self.producer_source = source
        self.owner_binding = owners
        self.check()

    def _remember(self, name, raw, identity):
        previous = self._retained.get(name)
        item = (sha256(raw).hexdigest(), len(raw), identity)
        require(previous is None or previous == item, "one path has conflicting retained identities")
        if previous is None:
            self._total += len(raw)
            require(self._total <= MAX_TOTAL and len(self._retained) < 512,
                    "bounded complete subject bundle")
            self._retained[name] = item

    def read(self, record, *, limit=MAX_FILE):
        require(type(record) is dict and set(record) == REF_FIELDS
                and type(record["path"]) is str and type(record["bytes"]) is int
                and 0 < record["bytes"] <= limit and digest(record["sha256"]), "exact retained file descriptor")
        name = record["path"]
        parts = PurePosixPath(name).parts
        require(parts and name == "/".join(parts) and not name.startswith("/")
                and all(re.fullmatch("[A-Za-z0-9_.-]+", part) and part not in (".", "..")
                        for part in parts) and name != self._manifest_name, "ordinary relative retained path")
        path = self.root
        for part in parts[:-1]:
            path = path / part
            parent = path.lstat()
            require(stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.geteuid()
                    and not parent.st_mode & 0o022, "owned ordinary retained parent")
        path = path / parts[-1]
        raw, identity = _read(path, limit)
        require(len(raw) == record["bytes"] and sha256(raw).hexdigest() == record["sha256"],
                "retained raw bytes differ")
        self._remember(name, raw, identity)
        return raw

    def _check_record(self, row, fixture, raw, canonical, obj, build_raw, build,
                      request, report, imported_raw, imported, import_request, import_report, owners, source):
        from hepta.hia_agent_store import wire as request_wire
        from hepta.hia_arm64_object_format import bind_arm64_scalar_object
        from hepta.hia_arm64_scalar_core_json_native import validate_retained_json_intake
        from hepta.hia_arm64_scalar_core_native import validate_retained_core_admission
        from hepta.hia_program import verify_program
        checked = verify_program(raw)  # Independent host reference; no selected scope.
        require(checked.canonical_bytes == canonical, "canonical Core differs from portable input")
        require(type(request) is dict and set(request) == {
            "schema", "tool", "arguments", "profile_sha256", "catalog_sha256", "request_sha256"}
            and request["schema"] == "hia-agent-worker-request-v1" and request["tool"] == "hia_emit"
            and digest(request["profile_sha256"]) and digest(request["catalog_sha256"]), "original emit request")
        request_body = {key: value for key, value in request.items() if key != "request_sha256"}
        require(request["request_sha256"] == sha256(request_wire(request_body)).hexdigest(),
                "original request digest differs")
        arguments = request["arguments"]
        require(type(arguments) is dict and arguments.get("output_kind") == "object"
                and arguments.get("codegen", {}).get("kind") == "canonical"
                and arguments.get("candidate", {}).get("sha256") == sha256(canonical).hexdigest()
                and type(arguments.get("request_key")) is str and arguments["request_key"],
                "original object request/candidate")
        require(type(report) is dict and report.get("schema") == "hia-agent-worker-report-v1"
                and report.get("complete") is True and all(report.get(key) == request[key] for key in
                    ("tool", "request_sha256", "profile_sha256", "catalog_sha256"))
                and all(digest(report.get(key)) for key in ("worker_sha256", "backend_sha256")),
                "complete original worker report and exact request")
        require("native_helpers_sha256" not in report, "no unrelated helper selection")
        require(type(import_request) is dict and set(import_request) == set(request)
                and import_request["schema"] == request["schema"]
                and import_request["tool"] == "hia_candidate"
                and import_request["profile_sha256"] == request["profile_sha256"]
                and import_request["catalog_sha256"] == request["catalog_sha256"]
                and import_request["request_sha256"] == sha256(request_wire({
                    key: value for key, value in import_request.items()
                    if key != "request_sha256"})).hexdigest(), "original raw import request")
        change = import_request.get("arguments", {}).get("change", {})
        require(change.get("kind") == "import" and change.get("format") == "core-json"
                and change.get("source", {}).get("sha256") == sha256(raw).hexdigest(),
                "original imported raw artifact differs")
        require(type(import_report) is dict and import_report.get("schema") == report["schema"]
                and import_report.get("complete") is True
                and all(import_report.get(key) == import_request[key] for key in
                        ("tool", "request_sha256", "profile_sha256", "catalog_sha256"))
                and all(import_report.get(key) == report[key] for key in
                        ("worker_sha256", "backend_sha256", "catalog_sha256"))
                and import_report.get("response", {}).get("status") == "completed",
                "original import worker terminal response")
        imported_result = import_report["response"].get("result", {})
        require(imported_result.get("candidate") == arguments["candidate"]
                and imported_result.get("diagnostics", {}).get("sha256") == sha256(imported_raw).hexdigest(),
                "original import candidate/diagnostic artifacts differ")
        response = report.get("response")
        require(type(response) is dict and response.get("status") == "completed"
                and type(response.get("result")) is dict, "original worker completed emit")
        result = response["result"]
        index = TARGETS.index(row["target"])
        require(result.get("hosted_scalar_object_owner_profile") == PROFILE
                and result.get("codegen_backend") == "hia-native-arm64"
                and result.get("target_triple") == row["target"]
                and result.get("object_format") == FORMATS[index]
                and result.get("linker_used") is False
                and result.get("native_execution_observed") is False
                and result.get("native_artifact", {}).get("sha256") == sha256(obj).hexdigest()
                and result.get("build_receipt", {}).get("sha256") == sha256(build_raw).hexdigest(),
                "actual object and typed worker receipt binding")
        require(type(build) is dict and build.get("schema") == "hepta.hia.agent.build.native-arm64-object.v3"
                and type(build.get("native_build")) is dict
                and build["native_build"].get("schema") == "hepta.hia.agent.native-arm64-object-build.v3",
                "six-owner original build receipt")
        native_build = build["native_build"]
        installation = {key: report[key] for key in
                        ("worker_sha256", "backend_sha256", "catalog_sha256")}
        require(all(key in arguments for key in
                    ("context", "backend_profile", "verification_receipts"))
                and type(arguments["context"]) is dict
                and type(arguments["backend_profile"]) is dict
                and type(arguments["verification_receipts"]) is list
                and arguments["verification_receipts"]
                and type(arguments["codegen"].get("lowering_profile")) is dict
                and import_request["arguments"].get("context") == arguments["context"],
                "actual context/profiles/Core-admission receipt references")
        require(all(key in result for key in
                    ("candidate", "backend_profile", "target_profile", "native_artifact"))
                and result["candidate"] == arguments["candidate"]
                and result["backend_profile"] == arguments["backend_profile"]
                and result.get("adopted") is False
                and result.get("llvm_codegen_used") is False
                and result.get("external_assembler_used") is False,
                "actual completed result scope differs")
        require(all(key in build for key in
                    ("context", "candidate", "codegen", "verification_receipts", "backend_profile",
                     "target_profile", "installation", "native_artifact", "object_artifact",
                     "object_sha256", "core_sha256", "output_kind", "machine_plan",
                     "foreign_buffer_exports", "producer"))
                and all(build[key] == arguments[key] for key in
                        ("context", "candidate", "codegen", "verification_receipts", "backend_profile"))
                and build["target_profile"] == result["target_profile"]
                and build["installation"] == installation
                and build["native_artifact"] == result["native_artifact"]
                and build["core_sha256"] == sha256(canonical).hexdigest()
                and build["object_sha256"] == sha256(obj).hexdigest()
                and build["output_kind"] == "object" and build["machine_plan"] is None
                and build["foreign_buffer_exports"] == []
                and build["object_artifact"] == native_build.get("object_artifact")
                and build["object_artifact"].get("sha256") == sha256(obj).hexdigest(),
                "typed build receipt differs from original request/result/source")
        require(native_build.get("kind") == "object"
                and native_build.get("core_sha256") == sha256(canonical).hexdigest()
                and native_build.get("implementation_sha256") == report["backend_sha256"]
                and native_build.get("object_sha256") == sha256(obj).hexdigest()
                and native_build.get("artifact_sha256") == sha256(obj).hexdigest()
                and native_build.get("machine_plan_sha256", "missing") is None
                and native_build.get("foreign_buffer_exports") == []
                and native_build.get("commands") == []
                and native_build.get("target_execution_observed") is False
                and native_build.get("producer") == build["producer"],
                "inner build object/backend/no-execution binding")
        producer = build["producer"]
        require(type(producer) is dict
                and producer.get("schema") == "hepta.hia.agent.native-arm64-object-producer.v3"
                and producer.get("profile") == SCALAR_PROFILES[index]
                and producer.get("hosted_scalar_object_owner_profile") == PROFILE
                and producer.get("target") == row["target"] and producer.get("format") == FORMATS[index]
                and producer.get("compiler_sha256") == owners["compiler_sha256"]
                and all(producer.get(role) == owners[role] for role in OWNER_SOURCES)
                and producer.get("native_owner_count") == 6
                and producer.get("owner_selection_implies_execution_or_proof") is False
                and producer.get("verification_claims") == ["core_admission"]
                and all(producer.get(key) is False for key in
                        ("encoding_check_supported", "behavior_equivalence_supported",
                         "lowering_refinement_supported", "evaluate_supported",
                         "adopt_supported", "rollback_supported"))
                and all("hosted_scalar_object_proof_profile" not in value
                        for value in (result, build, native_build, producer))
                and all(value.get("hosted_scalar_object_profile") == producer.get("profile")
                        and value.get("hosted_scalar_object_owner_profile") == PROFILE
                        and value.get("target_triple") == row["target"]
                        and value.get("object_format") == FORMATS[index]
                        for value in (result, build, native_build)),
                "six-owner producer description and Core-only selection differ")
        produced = native_build.get("producer_receipt")
        parsed = bind_arm64_scalar_object(obj, row["name"], row["target"])
        require(type(produced) is dict and produced.get("schema") ==
                "hepta.hia.arm64-scalar-native-lowering-object-build.v3"
                and produced.get("profile") == PROFILE and produced.get("target") == row["target"]
                and produced.get("format") == FORMATS[index] and produced.get("ok") is True
                and produced.get("source_files_stable") is True and produced.get("fallback_used") is False
                and produced.get("core_sha256") == sha256(canonical).hexdigest()
                and produced.get("artifact_sha256") == sha256(obj).hexdigest()
                and produced.get("artifact_bytes") == len(obj)
                and produced.get("text_sha256") == sha256(parsed.text).hexdigest()
                and produced.get("text_bytes") == len(parsed.text)
                and produced.get("source_snapshot_sha256") == source["source_snapshot_sha256"]
                and produced.get("exports") == [row["name"]]
                and produced.get("compiler_sha256") == owners["compiler_sha256"]
                and produced.get("native_owners_share_compiler_sha256") is True
                and all(produced.get(role) == owners[role] for role in OWNER_SOURCES),
                "retained native producer/Core/target/whole object differs")
        require(produced.get("status") == "native_core_json_selected_arm64_scalar_object_published"
                and produced.get("publication_receipt") == {
                    "sha256": sha256(obj).hexdigest(), "bytes": len(obj)},
                "original supplied object publication observation")
        require(produced.get("packet_input_core_sha256") == sha256(canonical).hexdigest()
                and produced.get("packet_input_bytes") == len(canonical)
                and digest(produced.get("packet_sha256"))
                and type(produced.get("packet_bytes")) is int
                and produced["packet_bytes"] == 192 + 432 * (
                    len(fixture["document"]["functions"][0]["params"]) +
                    len(fixture["document"]["functions"][0]["blocks"][0]["ops"])),
                "original packet observation differs")
        # No packet re-generation or independent packet-byte proof is implied.
        validate_retained_core_admission(produced.get("core_admission_observation"), canonical, owners)
        original = imported.get("raw_core_intake_observation") if type(imported) is dict else None
        require(type(original) is dict and original.get("caller_kind") == "agent_candidate_import"
                and original.get("original_artifact_reference") == change["source"],
                "original raw-artifact import intake required")
        validate_retained_json_intake(original, raw, canonical,
                                     original["original_artifact_reference"], owners)
        current = build.get("raw_core_intake_observation")
        require(type(current) is dict and current.get("caller_kind") == "agent_program",
                "actual emit's raw-artifact caller required")
        validate_retained_json_intake(current, canonical, canonical, arguments["candidate"], owners)
        self._objects[(row["name"], row["target"])] = RetainedScalarObject(obj, parsed.text, build)

    def _check_anchors(self, anchors, rows, source, source_raw):
        require(type(anchors) is list and len(anchors) == 2
                and all(type(row) is dict for row in anchors)
                and [row.get("target") for row in anchors] == list(TARGETS),
                "two original target producer qualifications")
        for anchor in anchors:
            require(type(anchor) is dict and set(anchor) == {
                "target", "summary", "owner", "installation", "profile_sha256"},
                "closed original producer anchor")
            installation = anchor["installation"]
            require(type(installation) is dict and set(installation) == {
                "worker_sha256", "backend_sha256", "catalog_sha256"}
                and all(digest(value) for value in installation.values())
                and digest(anchor["profile_sha256"]), "original selected worker installation")
            require(all(installation[key] == self._source_identity[key]
                        for key in ("worker_sha256", "catalog_sha256")),
                    "worker/catalog pins differ from the complete source map")
            summary = document(self.read(anchor["summary"]))
            owner_raw = self.read(anchor["owner"])
            owner = document(owner_raw)
            target_rows = [row for row in rows if row["target"] == anchor["target"]]
            require(type(summary) is dict and summary.get("schema") ==
                    "hepta.audit.six-owner-platform-producer.v1" and summary.get("status") == "PASS"
                    and summary.get("target") == anchor["target"]
                    and summary.get("source_tree") == source["tree"]
                    and summary.get("source_manifest_sha256") == sha256(source_raw).hexdigest()
                    and summary.get("subject_records_sha256") == sha256(wire(target_rows)).hexdigest()
                    and summary.get("owned_result_sha256") == sha256(owner_raw).hexdigest()
                    and summary.get("objects") == 11 and summary.get("target_native_calls") == 0
                    and summary.get("installation") == installation
                    and summary.get("profile_sha256") == anchor["profile_sha256"],
                    "original producer terminal summary/subject table binding")
            for row in target_rows:
                report = document(self.read(row["worker_report"]))
                require(all(report.get(key) == value for key, value in installation.items())
                        and report.get("profile_sha256") == anchor["profile_sha256"],
                        "worker differs from original target installation")
            require(type(owner) is dict and owner.get("status") == "OWNED_PROCESS_COMPLETED"
                    and owner.get("returncode") == 0 and owner.get("supervisor_returncode") == 0
                    and owner.get("timed_out") is False and owner.get("exit_observed_before_deadline") is True
                    and owner.get("qualification_seconds") == 180 and owner.get("cleanup_seconds") == 3
                    and owner.get("cleanup", {}).get("complete") is True
                    and owner.get("cleanup", {}).get("leader_reaped") is True
                    and owner.get("cleanup", {}).get("observed_echild") is True,
                    "original producer owner terminal not accepted")

    def object(self, name):
        return self._objects[(name, self.target)]

    def check(self):
        observed = set()
        for path in self.root.rglob("*"):
            item = path.lstat()
            require(stat.S_ISDIR(item.st_mode) or stat.S_ISREG(item.st_mode),
                    "retained bundle contains a nonordinary member")
            if stat.S_ISREG(item.st_mode):
                observed.add(path.relative_to(self.root).as_posix())
        require(observed == set(self._retained), "exact retained file inventory changed")
        for name, (expected_sha, expected_size, expected_identity) in self._retained.items():
            raw, identity = _read(self.root / name, MAX_FILE)
            require(len(raw) == expected_size and sha256(raw).hexdigest() == expected_sha
                    and identity == expected_identity, "retained raw bytes/custody changed")
        return {"schema": SCHEMA, "manifest_sha256": getattr(self, "manifest_sha256", None),
                "retained_files": len(self._retained), "retained_bytes": self._total,
                "producer_source": getattr(self, "producer_source", None),
                "target": getattr(self, "target", None), "objects_checked": 22,
                "native_images_mapped_here": False, "object_production_here": False,
                "packet_bytes_independently_checked": False, "producer_entry_executed_here": False,
                "historical_continuous_raw_custody_proved": False,
                "original_producer_terminal_independent_review_required": True}
