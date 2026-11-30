"""Admit explicitly versioned current proof qualification without rewriting history.

This is an authoring-time reader. Native release execution consumes the checked
HIASTD graph and declaration; no reference oracle is installed as its executor.
The retained v1 admission remains in generate_hia_proof_native_release.
"""
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import stat
import tarfile

SCHEMA = "hepta.hia.current-proof-native-release.v2"
EVIDENCE_SCHEMA = "hepta.hia.proof-current-evidence.v2"
ORIGINAL_SCRIPTS = (
    ('qualify-facade-typed-public-v9.py', 14003, '265bd083d88cd15a5fefdd81df9c135e69ed49f54728f27565e173d2f8c4eae1'),
    ('qualify-facade-primitive-semantics-v8.py', 5459, '2ec3a6c4fc0851deaf2431a14fd2d54645bb45baca47823d563414a9234905e1'),
    ('qualify-facade-call-semantics-v8.py', 11037, '38e82b82948f1c3267850b39d315a70870d071b9cb22e6b2d76a1ff77b756078'),
    ('qualify-facade-call-profile-v8.py', 10973, '663f440d5841d9559022a40bc75265895f4fceebcf375f5512b5716f34e6b9d2'),
    ('qualify-facade-call-normalization-v8.py', 3950, '961b94a8ba100612a3b2c41d59d1d8208b8b42f1b911945bcc3ce36e3476da61'),
    ('qualify-facade-call-signals-v8.py', 5446, '84b8a165ec5322e3375db8eebc53cd2d4a7c3174d2e462c37a07607e0b92fdad'),
    ('qualify-bounded-public-facade-v8.py', 7783, '2e0032db176916dfe7ab9a342a7af4519db658c0763503607ae4d8cfdb762199'),
    ('qualify-bounded-concentrated-facade-v8.py', 2997, '1c662926b475d11843fbe0799ca69867597af0c7bbb27509c268628d21841ae2'),
    ('qualify-call-receipt-v8.py', 15959, 'b85eff0b2f26db4035c579888799aed053b1bfc3dd7c1243cddab21f2fac4623'),
    ('qualify-native-call-proof-owner-semantics-v2.py', 10698, 'adb56e14176b6d7f53d6944895049e5ac7ccb72b67d9107d035cfe50475e4015'),
    ('qualify-native-call-proof-owner-private-api-v1.py', 5817, '76c7323f15a2e7360743d2a954df9f2f43bbf6a95c21bb1ce2b3eab1179eb77a'),
    ('qualify-native-call-proof-owner-faults-v1.py', 6303, 'cef3da1b4c7c52801b4340efd6127c1364b038f6aadc200d0a6f93d53ac0ebaf'),
    ('qualify-native-call-proof-owner-general-faults-v1.py', 10093, '1f2713d6ca3d075cc8b5dc89b72e330632328365cd27fdf3eb8d0570702af389'),
    ('qualify-native-call-proof-owner-profile-v1.py', 9285, '9162aa014883813dd7fedaefdc872cefb9238c8dc6fc16f60a3bbee66a60b21a'),
    ('qualify-native-call-proof-owner-summary-faults-v1.py', 10563, 'd075250474975df1821fba94c806d7961ddffa7a86edfd19160a4ee28e91eb44'),
    ('qualify-semantics.py', 5540, '97c4250eab5bffe14b9c6026cd39fe8538f702f6f8757151a536d0db8b74162e'),
    ('qualify-order.py', 6612, '9e4bb3178f3581326817cfaf29c2323f2a05c09ca8998a34696932fed5b9be50'),
    ('qualify-private.py', 5127, 'd0bf57d886315c16d5bb1f5d1df8faa73629128f84de052936dec0e82a9d08e2'),
    ('qualify-expired-order.py', 6616, '56447948c7ae0675810fb5dc7388da2ef70ad74dff9d1224108d1cb1bf1fb0a4'),
    ('qualify-primitive-absolute-endpoints-v3.py', 3903, 'cd1874a283fc7f8e09c4fb59f4134d921b9cebce022390cbc7836bd5e662d4e7'),
)
EXPECTED_COUNTS = (130, None, 20, 60, 337, 9, 85, None, 185, 20, 73, 188, 74, 35, 180, None, 100, 68, 100, 43)
CURRENT_INPUT_SHA256 = "d023130bd0fe38c2a3b9bbe232af65f335443d89fbefe5892310f4b1b2886bb9"
HISTORICAL_INPUT_SHA256 = "decec11267eedba2b5d6a2ffc877f93754f61c814ba0e3daf311ad3573e58066"
OLD_PREFIX = "/tmp/hia-bg-enospc-620a-current-proof-original-v2"
OLD_GENERAL = "/home/qian-qi/.local/state/hia-azi5-b843-qa/slot-strict-lifetime-20261124/cold-native-qa-v1"
RECOVERY_PIN = (45657, "5ff3789b38da7780b4f001fca790359f36c9018b1ca8c686a3feddaba51ae1c9")


def _require(condition, message):
    if not condition:
        raise ValueError("current proof qualification: " + message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _identity(record):
    size, digest = record["bytes"], record["sha256"]
    _require(type(size) is int and size >= 0 and type(digest) is str
             and len(digest) == 64 and all(c in "0123456789abcdef" for c in digest),
             "invalid complete-byte identity")
    return {"bytes": size, "sha256": digest}


def _relative(name):
    _require(type(name) is str and name.isascii() and "\\" not in name,
             "noncanonical fixture path")
    path = PurePosixPath(name)
    _require(not path.is_absolute() and str(path) == name
             and all(part not in ("", ".", "..") for part in name.split("/")),
             "fixture path escapes its root")
    return name


def _read(path):
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode) and not path.is_symlink()
             and 0 < before.st_size <= 64 << 20, "fixture is not a bounded regular file")
    raw = path.read_bytes()
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
    _require(len(raw) == before.st_size
             and all(getattr(before, field) == getattr(after, field) for field in fields),
             "fixture changed during its read")
    return raw, stat.S_IMODE(before.st_mode)


def archive_members(raw):
    """Read bounded regular members, without extracting or following any path."""
    members, total = {}, 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        for member in archive:
            name = _relative(member.name)
            _require(member.isfile() and name not in members
                     and 0 <= member.size <= 32 << 20,
                     "nonregular, duplicate or oversized evidence member")
            total += member.size
            _require(total <= 128 << 20 and len(members) < 4096,
                     "evidence archive exceeds its independent QA bound")
            stream = archive.extractfile(member)
            _require(stream is not None, "missing evidence member stream")
            body = stream.read(member.size + 1)
            _require(len(body) == member.size, "truncated evidence member")
            members[name] = body
    _require("manifest.json" in members, "evidence manifest is absent")
    manifest = json.loads(members["manifest.json"])
    _require(manifest["schema"] == EVIDENCE_SCHEMA, "unknown evidence archive schema")
    files = manifest["files"]
    _require(set(files) == set(members) - {"manifest.json"}, "evidence member inventory differs")
    for name, expected in files.items():
        _require(pin(members[name]) == _identity(expected), "evidence member bytes differ: " + name)
    return members


def _member(members, descriptor):
    name = _relative(descriptor["member"])
    _require(name in members and pin(members[name]) == _identity(descriptor),
             "bound evidence member differs: " + name)
    return members[name]


def _restore_script(index, current, original, manifest, recovery, binding):
    if index == 7:
        relations = binding["relations"]
        prefix = manifest["current_prefix"]
        expected = (
            ("/home/qian-qi/.local/state/hia-azi5-b843-qa/native-release-closeout-20261124T0740Z", prefix + "/call"),
            ("/home/qian-qi/.local/state/hia-native-final-custody-20261125", prefix + "/facade"),
            ("native-bounded-generated-byte-budget-v1", "native-bounded-generated-byte-budget-current-v1"),
            ("bounded-concentrated-facade-v8", "bounded-concentrated-current-fixture-v1"),
            (HISTORICAL_INPUT_SHA256, CURRENT_INPUT_SHA256),
            ("744900be77472942723f0f9b3d640825cb48a75ae5bcb4a166092a0ddf0dc4f6",
             manifest["products"]["hia-rank-public-proof.bin"]["sha256"]),
        )
        _require(relations == [{"old": old, "new": new, "occurrences": 1}
                                for old, new in expected],
                 "current concentrated identity adaptation differs")
        restored = current.decode()
        for relation in reversed(relations):
            _require(restored.count(relation["new"]) == 1,
                     "current concentrated inverse is ambiguous")
            restored = restored.replace(relation["new"], relation["old"])
    else:
        prefix = manifest["current_prefix"]
        restored = current.decode().replace(prefix + "/oracle-general", OLD_GENERAL).replace(prefix, OLD_PREFIX)
        prior = recovery["records"][index]
        _require(pin(restored.encode()) == _identity(prior["candidate"]),
                 "current script is not the complete retained candidate")
        for relation in reversed(prior["replacements"]):
            _require(restored.count(relation["new"]) == relation["occurrences"],
                     "retained original script inverse is ambiguous")
            restored = restored.replace(relation["new"], relation["old"])
    _require(restored.encode() == original, "whole original script inverse differs")


def _passed_report(index, report, product):
    _require(report.get("passed") is True or report.get("status") == "passed",
             "actual original control report did not pass")
    count = EXPECTED_COUNTS[index]
    if count is not None:
        counts = [report.get(key) for key in ("cases", "count", "checks", "rows_count")
                  if type(report.get(key)) is int]
        counts += [len(report[key]) for key in ("cases", "rows")
                   if type(report.get(key)) is list]
        _require(count in counts, "complete original control count differs")
    for key in ("image_sha256", "parent_sha256", "public_image_sha256"):
        if key in report:
            _require(report[key] == product["sha256"], "actual current product differs")
    if index in (1, 15):
        _require(report["tests"] == 16 and report["calls_count"] > 0
                 and not any(report[key] for key in ("skipped", "failures", "errors")),
                 "retained semantic methods were not all consumed")
    if index == 7:
        _require(report["parameters"] == 53749 and report["source_bytes"] == 8386496
                 and report["source_sha256"] == CURRENT_INPUT_SHA256,
                 "current concentrated input identity or domain differs")
        _require(report["rc"] == 0 and report["elapsed_ns"] < 135 * 10**9
                 and report["stderr_sha256"] == sha256(b"").hexdigest(),
                 "current concentrated native boundary failed")
        _require(report["result"] == {"status": "error", "error": {
            "code": "E_HIA_LIMIT", "message": "program exceeds byte budget before encoding"}},
            "current concentrated complete error differs")
        _require(report["original"]["code"] == "E_HIA_LIMIT"
                 and report["original"]["message"] == "E_HIA_LIMIT: program exceeds byte budget before encoding",
                 "current concentrated independent original proposal differs")


def verify_current_record(record, members):
    """Bind all twenty current domains to full retained scripts and real reports."""
    _require(record["schema"] == SCHEMA, "unknown current qualification schema")
    _require(record["component_qualified"] is True
             and record["current_source_native_construction"] is True
             and record["native_filter_construction_passed"] is True,
             "current native construction did not pass")
    _require(record["current_control_algorithms_and_timeouts_unchanged"] is True
             and record["original_assertions_domains_timeouts_unchanged"] is False,
             "current and historical input identities are mixed")
    _require(record["current_groups_passed"] == 20
             and record["retained_original_script_replays"] == 19
             and record["historical_group7_replayed"] is False
             and record["all_historical_inputs_recovered"] is False,
             "historical replay was improperly promoted")
    _require(record["whole_native_release"] is False and record["production_activation"] is False,
             "component evidence cannot authorize a whole release")
    groups, original_groups = record["current_groups"], record["original_groups"]
    _require(len(groups) == len(original_groups) == 20
             and [row["index"] for row in groups] == list(range(20))
             and [row["index"] for row in original_groups] == list(range(20)),
             "current or retained group inventory differs")
    manifest = json.loads(members["bindings/fixture-manifest.json"])
    recovery_raw = members["bindings/recovery-manifest.json"]
    _require((len(recovery_raw), sha256(recovery_raw).hexdigest()) == RECOVERY_PIN,
             "original script recovery authority differs")
    recovery = json.loads(recovery_raw)
    _require(len(manifest["scripts"]) == len(recovery["records"]) == 20,
             "retained script authority inventory differs")
    binding = json.loads(members["bindings/concentrated-current.json"])
    expected_scopes = {6: "current-bounded-fault-correspondence-v1",
                       7: "current-concentrated-fixture-v1",
                       12: "current-general-fault-fixtures-v1"}
    for index, row in enumerate(groups):
        script, size, digest = ORIGINAL_SCRIPTS[index]
        original_row = original_groups[index]
        expected_original = {"bytes": size, "sha256": digest}
        _require(row["script"] == original_row["script"] == script
                 and _identity(row["original_script"]) == expected_original
                 and _identity(original_row["original_script"]) == expected_original,
                 "original control identity differs")
        _require(row["passed"] is True and row["current_products_bound"] is True
                 and row["input_pins_unchanged"] is True
                 and row["algorithm_assertions_and_timeouts_unchanged"] is True
                 and row["whole_script_inverse_identical"] is True,
                 "current control was not completely qualified")
        _require(row["fixture_scope"] == expected_scopes.get(index, "retained-controls-v1"),
                 "unreviewed current fixture scope")
        _require(original_row["passed"] is (index != 7)
                 and original_row["current_products_bound"] is (index != 7),
                 "current concentrated case was credited to historical group 7")
        product_name = ("hia-rank-public-proof.bin" if index < 9 else
                        "hia-native-call-proof" if index < 15 else "hia-native-scalar-proof")
        product = record["products"][product_name]
        _require(row["product"]["name"] == product_name
                 and _identity(row["product"]) == _identity(product)
                 and _identity(manifest["products"][product_name]) == _identity(product),
                 "qualification refers to another native product")
        original = _member(members, row["original_script"])
        current = _member(members, row["current_script"])
        _restore_script(index, current, original, manifest, recovery, binding)
        execution = json.loads(_member(members, row["execution"]))
        actual = json.loads(_member(members, row["report"]))
        _require(execution["passed"] is True and execution["returncode"] == 0
                 and _identity(execution["report"]) == _identity(row["report"]),
                 "actual execution or its complete report differs")
        if index == 12:
            _require(execution["source_stable"] is True
                     and execution["source_before"] == execution["source_after"]
                     and execution["original_script_unchanged"] is True
                     and execution["original_74_cases_all_assertions_budgets_unchanged"] is True
                     and execution["original_raw_fixture_identity_claimed"] is False,
                     "current general fixture custody differs")
            scope = execution["current_semantic_fixture_scope"]
            _require(scope["historical_raw_json_bytes_recovered"] is False
                     and scope["original_clock_and_50000_iterations_unchanged"] is True
                     and scope["wide32_complete_original_native_packet_restored"] is True,
                     "current general fixtures were promoted to historical raw inputs")
            _require(actual["cases"] == 74 and len(actual["rows"]) == 74
                     and all(item["passed"] is True for item in actual["rows"]),
                     "not all original general faults were consumed")
        else:
            _require(execution["input_pins_unchanged"] is True
                     and _identity(execution["script"]) == _identity(row["current_script"]),
                     "executed script or terminal custody differs")
            if index == 7:
                _require(execution["historical_group7_replayed"] is False
                         and execution["historical_decec_input_recovered"] is False
                         and execution["current_concentrated_fixture_qualified"] is True,
                         "current input cannot claim historical replay")
            else:
                _require(execution["all_original_assertions_domains_timeouts_unchanged"] is True,
                         "retained original control was changed")
        _passed_report(index, actual, product)
    _verify_fixture_correspondence(record, members, binding)
    _verify_native_construction(record, members)


def _verify_fixture_correspondence(record, members, binding):
    _require(binding["historical_group7_replayed"] is False
             and binding["historical_decec_input_recovered"] is False
             and binding["native_timeout_seconds"] == 135
             and binding["complete_script_inverse_identical"] is True
             and binding["algorithm_assertions_error_budget_and_empty_path_unchanged"] is True,
             "current concentrated binding changed")
    _require(pin(members["inputs/concentrated-current.json"]) == {
        "bytes": 8386496, "sha256": CURRENT_INPUT_SHA256}, "current input bytes differ")
    preparation = json.loads(members["fixtures/concentrated-preparation.json"])
    _require(preparation["passed"] is True and preparation["source_stable"] is True
             and preparation["source_before"] == preparation["source_after"]
             and preparation["generated_byte_increase"] == 9510
             and preparation["generated_document"]["json_value_nodes"] == 215943
             and preparation["input_original_core_admitted"] is True
             and preparation["original_verifier_object_restored"] is True,
             "current concentrated independent construction differs")
    fault = json.loads(members["fixtures/bounded-current-faults.json"])
    matrix = json.loads(members["fixtures/bounded-current-fault-plan.json"])
    _require(fault["status"] == "passed" and fault["source_stable"] is True
             and fault["source_before"] == fault["source_after"]
             and fault["all_sealed_rx_bytes_reverified"] is True
             and fault["historical_fault_writer_or_report_recovered"] is False
             and fault["reused_historical_passed_flag"] is False
             and fault["timeout_ms"] == 2000 and fault["general_quantum"] == 1024,
             "current native fault correspondence changed")
    _require(fault["baseline_count"] == len(fault["baselines"]) == 31
             and fault["case_count"] == len(fault["faults"]) == len(matrix) == 60
             and [item["id"] for item in matrix] == list(range(60)),
             "current fault correspondence inventory differs")
    for expected, actual in zip(matrix, fault["faults"], strict=True):
        native = actual["native"]
        _require(actual["plan"] == native["fault"] == expected
                 and native["status"] == 0 and native["fired"] is True
                 and len([item for item in native["trace"] if "injected" in item]) == 1,
                 "current fault did not reach its real native target")
        if expected["fault"] == "clock-late":
            _require(native["reason"] == 12, "original deadline reason changed")
    for actual in fault["baselines"]:
        native = actual["native"]
        _require(native["status"] == {"proved": 1, "disproved": 2}[actual["reference_status"]],
                 "native fault baseline differs from its independent oracle")
        if native["status"] == 2:
            _require(native["independent_marker_replay"]["result"] in ([True], True),
                     "native counterexample was not independently replayed")


def _verify_native_construction(record, members):
    native = json.loads(members["construction/native-products.json"])
    _require(native["native_construction_passed"] is True
             and native["terminal_inputs_unchanged"] is True
             and native["module_count"] == len(native["modules"]) == 37,
             "real native construction did not complete")
    _require(len(native["invocations"]) == 21
             and all(row["returncode"] == row["expected_returncode"]
                     and row["stderr"]["bytes"] == 0 for row in native["invocations"]),
             "native construction calls differ")
    modules = {row["path"]: row for row in record["modules"]}
    _require(len(modules) == 37, "declaration native module inventory differs")
    for row in native["modules"]:
        claimed = modules[row["path"]]
        _require(row["two_compile_identical"] is True
                 and claimed["two_compile_identical"] is True
                 and row["source"] == claimed["source"] == record["source_files"][row["path"]]
                 and row["flat"] == claimed["flat"], "actual double compilation differs")
    for name, product in native["products"].items():
        _require(_identity(product) == _identity(record["products"][name]),
                 "native constructed product identity differs")
    _require(set(native["products"]) == set(record["products"]),
             "native constructed product inventory differs")
    compiler = record["compiler"]
    _require(any(_identity(item) == _identity(compiler)
                 for item in native["input_capabilities"].values()),
             "compiler identity lacks a real construction input")
    _require(pin(members["construction/native-products.json"]) == _identity(record["native_construction"]),
             "native construction receipt differs")


def admit(root, record):
    root = Path(root)
    descriptor = record["current_qualification_evidence"]
    path = root / _relative(descriptor["path"])
    raw, mode = _read(path)
    _require(pin(raw) == _identity(descriptor), "complete evidence archive identity differs")
    assets = [(path, raw, mode)]
    required_assets = {
        "tests/fixtures/hia_proof_reference_oracles_v1.tar.gz",
        "tests/fixtures/hia_proof_original_controls_v1.tar.gz",
        "tests/fixtures/hia_proof_original_inputs_v1.tar.gz",
    }
    _require(len(record["retained_qa_assets"]) == 3
             and {item["path"] for item in record["retained_qa_assets"]} == required_assets,
             "fixed QA source and input inventory differs")
    for item in record["retained_qa_assets"]:
        target = root / _relative(item["path"])
        body, permissions = _read(target)
        _require(pin(body) == _identity(item), "retained QA asset identity differs")
        assets.append((target, body, permissions))
    members = archive_members(raw)
    verify_current_record(record, members)
    for target, body, permissions in assets:
        _require(_read(target) == (body, permissions), "qualification input changed at terminal read")
    return members
