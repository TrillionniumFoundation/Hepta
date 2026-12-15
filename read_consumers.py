"""Read and retain one original six-consumer artifact; execute no repository or product code."""
from pathlib import Path, PurePosixPath
from hashlib import sha1, sha256
import argparse, base64, binascii, io, json, os, stat, struct, sys, time, traceback
import urllib.parse, urllib.request, zipfile

BRANCH = "audit/hia-current-proof-consumers-readback-38b4-v1"
ARTIFACT_ID = 16836333122
ARCHIVE = {"bytes": 6329841, "sha256": "0ba2689324e7a8ff83685d29cc6dde84acefd3e597334426501dd889efbabb9a"}
SOURCE = "71c50a952343a709ffb2aab74631488ebd627a77"
FACADE = "hia-rank-public-proof.bin"
PRODUCTS = json.loads("{\"hia-native-call-proof\":{\"bytes\":3268627,\"sha256\":\"8794d27a8500c29ef48a5d7dac9b23744f633b65ba60ffda1a06154b4e9d416b\"},\"hia-native-scalar-proof\":{\"bytes\":3483371,\"sha256\":\"702d12b391a6d0083a68b533684bd04023caa0a216918e797401dc1ef674c642\"},\"hia-nominal-constructor\":{\"bytes\":6369993,\"sha256\":\"89f26a2bb68837872d47d4323aee5836d6eabc063f2baa6145026d487c33ed8b\"},\"hia-rank-public-proof.bin\":{\"bytes\":16538812,\"sha256\":\"4cf037d1aba3c66798fff91b42df2bf9f5c07d515825b54631f27ab986501056\"}}")
EXPECTED = json.loads("[{\"name\":\"scalar-identity-totality\",\"family\":1,\"mode\":1,\"expected\":\"proved\",\"reason\":\"native_structural_nontrapping_dag\",\"request\":{\"bytes\":511,\"sha256\":\"0bc27735f21720586657ce51c4309de63624359c32b2c75e9a5cfd8663141ad3\"},\"before\":{\"bytes\":340,\"sha256\":\"53b1d7e045903ffd218d5e47f36c8f71f1352b15f92c99e86b8d14b656240343\"},\"after\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"receipt\":{\"bytes\":4750,\"sha256\":\"34af11b9fa6f66fcb331e50017902777120f0c3c347dc7617b880336501f43e7\"},\"stdout\":{\"bytes\":4814,\"sha256\":\"e0e9d80485aad6df286a38364b91f7faa5499f82a0f6ac2147f8210bc36c6767\"},\"stderr\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"}},{\"name\":\"scalar-wrapping-cancellation\",\"family\":1,\"mode\":2,\"expected\":\"proved\",\"reason\":\"all_input_behavior_difference_unsatisfiable\",\"request\":{\"bytes\":1030,\"sha256\":\"3899b181bc69418cdcefeb5d152fe37daed357c412b813557cadaf2c0d7e92a8\"},\"before\":{\"bytes\":519,\"sha256\":\"43764741712822056c015942fc6ac4073ceaa69a701d4030165d17249147326c\"},\"after\":{\"bytes\":340,\"sha256\":\"53b1d7e045903ffd218d5e47f36c8f71f1352b15f92c99e86b8d14b656240343\"},\"receipt\":{\"bytes\":5414,\"sha256\":\"aeb50b57f9ea0b3697557e8669fe0f397db96480f3dabb3fff4ff5f232d57455\"},\"stdout\":{\"bytes\":5478,\"sha256\":\"9f483cdbfa742993a28e9205deff760b9a0d780e846dc3b8953546c188a6e4d4\"},\"stderr\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"}},{\"name\":\"scalar-distinct-constants\",\"family\":1,\"mode\":2,\"expected\":\"disproved\",\"reason\":\"behavioral_counterexample_replayed\",\"request\":{\"bytes\":829,\"sha256\":\"81d5f4bbf8008a1c51a3ca77edf33385bbfff158df735e06cacf672ffb1635b0\"},\"before\":{\"bytes\":329,\"sha256\":\"aff9f7a39c91a0950c53ed292b5e5d37112877977d95798ba82ecc1caeef2def\"},\"after\":{\"bytes\":329,\"sha256\":\"620c2685f551f506b6c2498ab24c170fe073d966151082df9931d96443e8028a\"},\"receipt\":{\"bytes\":5672,\"sha256\":\"3dd50812ecd2c934d51a31ecfe3cac611fd43edf15630240e9e3dd38bb32787a\"},\"stdout\":{\"bytes\":5736,\"sha256\":\"243b9536234c2cacaeef4f90c0caac55dc002ad6ff398794d4cc0fce58dcab6c\"},\"stderr\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"}},{\"name\":\"scalar-explicit-trap-totality\",\"family\":1,\"mode\":1,\"expected\":\"disproved\",\"reason\":\"nonreturning_counterexample_replayed\",\"request\":{\"bytes\":417,\"sha256\":\"63c9ab6c34803aed7a25fa400aa86e15df3794497c15523eff373afc662b38c1\"},\"before\":{\"bytes\":246,\"sha256\":\"d08641b574eed185007efb22ba2c8c2b8d0730efd49909d99877ebfd3c16214e\"},\"after\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"receipt\":{\"bytes\":4966,\"sha256\":\"494dbdc6d4dce5ad1a99bb58ea7b02edebcb19e445c2e76765aee88541ff7ed1\"},\"stdout\":{\"bytes\":5030,\"sha256\":\"7769eaffc93b8daf10c3753e7cd827926c5dad54d6b2396f6f6705059ae6b878\"},\"stderr\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"}},{\"name\":\"direct-call-totality\",\"family\":2,\"mode\":1,\"expected\":\"proved\",\"reason\":\"nonreturning_call_closure_unsatisfiable\",\"request\":{\"bytes\":962,\"sha256\":\"bed4a4a0fe0099aa8ea619742597f1d05d7328d13dccafb39fbdfcea39a75faa\"},\"before\":{\"bytes\":791,\"sha256\":\"07a0990a693f7e6b59d8412b1a884824006a9b7b723b03fbd620e185586f7329\"},\"after\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"},\"receipt\":{\"bytes\":4888,\"sha256\":\"420e656845a06a9b3c18880ff9d0697c82ce2e2c06f7137fc029509844067a72\"},\"stdout\":{\"bytes\":4952,\"sha256\":\"55a01670d27da75f4e9b9fc6f8c0e68086bb309cd61ac53f4097766a46a713f3\"},\"stderr\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"}},{\"name\":\"direct-call-identity-equivalence\",\"family\":2,\"mode\":2,\"expected\":\"proved\",\"reason\":\"all_input_return_and_first_trap_equivalence_unsatisfiable\",\"request\":{\"bytes\":1753,\"sha256\":\"5d1335b8dbe211d763e3b7b0a3756b4c08fa8e57978b2011950a91cf368dad0c\"},\"before\":{\"bytes\":791,\"sha256\":\"07a0990a693f7e6b59d8412b1a884824006a9b7b723b03fbd620e185586f7329\"},\"after\":{\"bytes\":791,\"sha256\":\"07a0990a693f7e6b59d8412b1a884824006a9b7b723b03fbd620e185586f7329\"},\"receipt\":{\"bytes\":5583,\"sha256\":\"809276a842d66150550f359d6b81156742993c133dcf2049c3b163f69876fb32\"},\"stdout\":{\"bytes\":5647,\"sha256\":\"da388d8a4f6f5808300d0dbccfe536667729f611931444c162c1b2dc2feaeada\"},\"stderr\":{\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"}}]")
DATA_TOKEN = None

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()

def document(raw):
    def pairs(rows):
        out = {}
        for name, value in rows:
            require(name not in out, "duplicate JSON key")
            out[name] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda name: (_ for _ in ()).throw(ValueError(name)))

def check_reply(raw, case, before, after):
    require(64 <= len(raw) <= 1 << 20, "reply exceeds finite-case bound")
    words = struct.unpack_from("<8Q", raw)
    magic = b"HIAMVR01" if case["family"] == 1 else b"HIAMCR01"
    expected_status = 1 if case["expected"] == "proved" else 2
    require(words[0] == int.from_bytes(magic, "little") and words[1] == case["mode"]
            and words[2] == expected_status and words[3] == len(raw) - 64
            and words[5:] == (0, 0, 0), "typed reply header or expected verdict differs")
    value = document(raw[64:])
    schemas = {(1, 1): "hepta.hia.scalar-totality.v1",
               (1, 2): "hepta.hia.translation-validation.v1",
               (2, 1): "hepta.hia.scalar-call-totality.v1",
               (2, 2): "hepta.hia.scalar-call-validation.v1"}
    require(value["schema"] == schemas[case["family"], case["mode"]]
            and value["status"] == case["expected"] and value["function"] == "calculate",
            "public receipt subject or verdict differs")
    require(value["execution_authority"] is False
            and value["proof_scope_schema"] == "hepta.hia.scalar-proof-scope.v1",
            "receipt must retain its explicit non-execution proof scope")
    require(value["validator_sha256"] == PRODUCTS[FACADE]["sha256"]
            and value["checker"]["source_identity"] == {"native-closure.image.bin": PRODUCTS[FACADE]["sha256"]}
            and value["solver"]["identity"]["native_closure_sha256"] == PRODUCTS[FACADE]["sha256"],
            "receipt is not bound to the actual complete current facade")
    subject = value["subject"]
    require(subject["function"] == "calculate", "receipt subject selection differs")
    raw_fields = ("request_input_sha256",) if case["mode"] == 1 else (
        "before_request_input_sha256", "after_request_input_sha256")
    for key, original in zip(raw_fields, (before, after), strict=False):
        require(value[key] == sha256(original).hexdigest(), "exact original request input binding differs: " + key)
    claims = value["claims"]
    require(claims["canonical_core_reverified"] is True, "canonical Core was not reverified")
    for key in ("resource_bounds_proved", "backend_refinement_proved", "whole_language_soundness_proved",
                "global_optimality_proved", "encoder_refinement_machine_proved"):
        require(claims[key] is False, "finite proof overstates an unproved property: " + key)
    property_key = ("all_inputs_return_normally_proved" if case["mode"] == 1 else
                    "all_input_behavior_equivalence_proved" if case["family"] == 1 else
                    "all_input_return_and_first_trap_equivalence")
    require(claims[property_key] is (case["expected"] == "proved"), "stated mathematical property differs")
    obligations = {row["id"] for row in value["unproved_obligations"]}
    require({"checker_soundness", "core_to_machine", "abi_ffi_loading", "whole_language"} <= obligations,
            "explicit remaining proof obligations were lost")
    if case["expected"] == "disproved":
        require(isinstance(value["counterexample"], dict) and bool(value["counterexample"]),
                "disproof lacks an independently inspectable witness")
    return value

def download():
    token = DATA_TOKEN
    require(isinstance(token, str) and bool(token), "missing fixed-data transport access")
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            require(urllib.parse.urlsplit(newurl).scheme == "https", "non-HTTPS redirect")
            selected = super().redirect_request(request, fp, code, msg, headers, newurl)
            if selected is not None:
                selected.remove_header("Authorization")
            return selected
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/16836333122/zip",
        headers={"User-Agent": "Hepta-fixed-data-reader", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + token})
    try:
        with urllib.request.build_opener(Redirect()).open(request, timeout=60) as response:
            raw = response.read(ARCHIVE["bytes"] + 1)
    except Exception:
        raise ValueError("fixed original artifact download failed") from None
    finally:
        request.remove_header("Authorization")
        token = None
    require(pin(raw) == ARCHIVE, "complete original artifact SHA differs")
    return raw

def publish_blob(raw):
    """Fixed raw-data transport. Never create commits, refs, subprocesses or native execution."""
    require(isinstance(DATA_TOKEN, str) and bool(DATA_TOKEN), "fixed-data token unavailable")
    require(0 <= len(raw) <= 32 << 20, "fixed-data blob exceeds transport bound")
    expected = blob(raw)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            raise ValueError("Git blob API redirect refused")
    opener = urllib.request.build_opener(NoRedirect())
    headers = {"User-Agent": "Hepta-fixed-data-transport", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + DATA_TOKEN}
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs",
        data=json.dumps({"content": base64.b64encode(raw).decode("ascii"), "encoding": "base64"}).encode(),
        headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with opener.open(request, timeout=60) as response:
            response_raw = response.read(65537)
        require(len(response_raw) <= 65536 and document(response_raw)["sha"] == expected,
                "Git blob response identity differs")
        read_request = urllib.request.Request(
            "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/" + expected,
            headers=headers)
        with opener.open(read_request, timeout=60) as response:
            read_raw = response.read((len(raw) * 2) + (1 << 20) + 1)
        require(len(read_raw) <= (len(raw) * 2) + (1 << 20), "Git blob readback exceeds bound")
        value = document(read_raw)
        require(value["sha"] == expected and value["size"] == len(raw) and value["encoding"] == "base64",
                "Git blob readback metadata differs")
        encoded = "".join(value["content"].split())
        actual = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(actual).decode("ascii") == encoded and actual == raw,
                "Git blob full raw data readback differs")
    except Exception:
        raise ValueError("fixed Git blob transport or complete readback failed") from None
    finally:
        request.remove_header("Authorization")
        headers.clear()
    return {**pin(raw), "git_blob": expected, "complete_git_readback": True}


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", required=True, type=Path)
OUT = parser.parse_args().output.absolute()
require(not OUT.exists() and not any(parent.is_symlink() for parent in OUT.parents), "new data destination required")
OUT.mkdir(mode=0o700, parents=True)
START = time.monotonic()
report = {"schema": "hepta.audit.current-proof-six-consumers-original-readback.v1",
          "passed": False, "original_run": 49449236690, "original_job": 152218243354,
          "original_runner": "fae4ed24625eb4ac2592bb3ad255833a1111a29f",
          "artifact_id": ARTIFACT_ID, "artifact": ARCHIVE,
          "native_executed": False, "repository_code_executed": False,
          "construction_reexecuted": False, "consumers_reexecuted": False,
          "whole_native_release_qualified": False, "whole_language_soundness_proved": False,
          "core_to_machine_refinement_proved": False, "execution_authority": False}
selected = ["RESULT.json"]
for item in EXPECTED:
    selected.extend("private/" + item["name"] + "/" + name for name in
                    ("before.json", "request.bin", "stdout.bin", "receipt.json", "owner.json"))
    if item["after"]["bytes"]:
        selected.append("private/" + item["name"] + "/after.json")
TRANSPORT_PATHS = {"MEMBERS.json", "ORIGINAL_ARTIFACT.zip", "READBACK.json",
                   *("original/" + name for name in selected)}

def save(name, raw, transport=True):
    require(name in TRANSPORT_PATHS, "fixed data path is not allowlisted")
    target = OUT / name
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(raw)
    os.chmod(target, 0o444)
    require(target.read_bytes() == raw, "complete local data readback differs")
    result = {**pin(raw), "git_blob": blob(raw)}
    if transport:
        result = publish_blob(raw)
        print("HIA_GIT_DATA " + json.dumps({"path": name, **result}, sort_keys=True), flush=True)
    return result

try:
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + BRANCH
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1"
            and sys.version_info[:2] == (3, 12), "fixed reader execution identity differs")
    DATA_TOKEN = os.environ.pop("HIA_DATA_TOKEN")
    original = download()
    files, members = {}, {}
    with zipfile.ZipFile(io.BytesIO(original)) as archive:
        infos = archive.infolist()
        require(1 <= len(infos) <= 256 and len({i.filename for i in infos}) == len(infos),
                "original ZIP inventory differs")
        require(sum(i.file_size for i in infos) <= 64 << 20, "original expanded extent differs")
        for info in infos:
            name = info.filename
            path = PurePosixPath(name)
            require(not path.is_absolute() and str(path) == name and ".." not in path.parts
                    and "\\" not in name and "\0" not in name
                    and not info.is_dir() and not (info.flag_bits & 1)
                    and stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG)
                    and info.compress_type in (0, 8) and info.file_size <= 32 << 20,
                    "original member path, kind or extent differs")
            raw = archive.read(info)
            require(len(raw) == info.file_size and binascii.crc32(raw) & 0xffffffff == info.CRC,
                    "complete original CRC or extent differs")
            files[name] = raw
            members[name] = {**pin(raw), "git_blob": blob(raw), "crc32": info.CRC}
    require(set(selected) <= files.keys(), "one or more original consumer records are absent")
    result = document(files["RESULT.json"])
    require(result["passed"] is True and result["source"] == SOURCE
            and result["cases_passed"] == len(result["cases"]) == 6
            and result["product_original_run"] == 49445199045
            and result["product_data_readback_run"] == 49448060152
            and result["inputs_unchanged"] is True
            and result["input_before"] == result["input_after"]
            and result["postflight_errors"] == [], "original consumer result or source observation differs")
    require(result["whole_seconds"] == 180 and result["request_seconds"] == 65
            and result["cleanup_seconds"] == 3 and result["native_proof_timeout_ms"] == 2000
            and 0 < result["native_seconds"] < 180 and 0 < result["seconds"] < 180,
            "original finite execution or proof limits differ")
    for key in ("construction_reexecuted", "historical_qualification_transferred",
                "whole_native_release_qualified", "whole_language_soundness_proved",
                "core_to_machine_refinement_proved", "execution_authority"):
        require(result[key] is False, "original scope must remain limited: " + key)
    source_rows = result["input_before"]
    require(source_rows["/home/runner/work/Hepta/Hepta/audit/observe_consumers.py"]["git_blob"]
            == "c2e0f1755defd3334f7130e5b5ac937dc7de2fb0"
            and source_rows["/home/runner/work/Hepta/Hepta/audit/process_owner.py"]["git_blob"]
            == "6f600ab75894859b9840c0311cc8891a67b6c53a", "original complete observer or owner source differs")
    for name, expected in PRODUCTS.items():
        raw = files["private/" + name]
        require(pin(raw) == expected, "actual original native product differs")
    receipts = {}
    for row, expected in zip(result["cases"], EXPECTED, strict=True):
        require({key: row[key] for key in expected} == expected and row["passed"] is True
                and row["status"] == "PASS", "original case order, inputs or result differs")
        prefix = "private/" + row["name"] + "/"
        before = files[prefix + "before.json"]
        after = files[prefix + "after.json"] if row["after"]["bytes"] else b""
        raw_out = files[prefix + "stdout.bin"]
        request_raw = files[prefix + "request.bin"]
        for label, raw in (("before", before), ("after", after), ("request", request_raw),
                           ("stdout", raw_out), ("stderr", files[prefix + "stderr.bin"])):
            require(pin(raw) == row[label], "complete original case member differs: " + label)
        words = struct.unpack_from("<16Q", request_raw)
        require(words[:3] == (int.from_bytes(b"HIAPPT01", "little"), row["family"], row["mode"])
                and words[4:6] == (len(before), len(after)) and words[6:] == (0,) * 10
                and len(request_raw) == 128 + sum(words[3:6]), "typed original request frame differs")
        options = request_raw[128:128 + words[3]]
        require(document(options) == {"function": "calculate", "timeout_ms": 2000}
                and request_raw[128 + words[3]:] == before + after, "complete typed request payload differs")
        receipt_raw = files[prefix + "receipt.json"]
        require(receipt_raw == raw_out[64:] and pin(receipt_raw) == row["receipt"],
                "original receipt does not match raw native stdout")
        value = check_reply(raw_out, row, before, after)
        require(value.get("reason") == row["reason"], "native receipt reason differs")
        owner_raw = files[prefix + "owner.json"]
        owned = document(owner_raw)
        returned = row["owner"]
        require(sha256(owner_raw).hexdigest() == returned["receipt_sha256"]
                and all(returned[key] == value for key, value in owned.items()),
                "original full owner record differs from returned ownership record")
        require(owned["status"] == "OWNED_PROCESS_COMPLETED" and owned["returncode"] == 0
                and owned["timed_out"] is False and owned["qualification_seconds"] == 65
                and owned["cleanup_seconds"] == 3 and owned["cleanup"]["complete"] is True
                and owned["cleanup"]["observed_echild"] is True
                and owned["cleanup"]["leader_reaped"] is True
                and returned["supervisor_returncode"] == 0,
                "original ownership terminal or complete cleanup differs")
        receipts[row["name"]] = {"status": value["status"], "reason": value["reason"],
                                "receipt": {**pin(receipt_raw), "git_blob": blob(receipt_raw)},
                                "request": row["request"], "family": row["family"], "mode": row["mode"]}
    report.update(member_count=len(files), expanded_bytes=sum(len(raw) for raw in files.values()),
                  complete_original_crc_sha_git_verified=True, cases_passed=6,
                  original_native_seconds=result["native_seconds"], original_seconds=result["seconds"],
                  original_inputs_unchanged=True, original_products=PRODUCTS, receipts=receipts)
    report["transport"] = {"ORIGINAL_ARTIFACT.zip": save("ORIGINAL_ARTIFACT.zip", original),
                           "MEMBERS.json": save("MEMBERS.json", wire(members))}
    for name in selected:
        report["transport"]["original/" + name] = save("original/" + name, files[name])
    require(time.monotonic() - START < 180, "finite data readback budget reached")
    report["passed"] = True
except BaseException:
    report["error"] = traceback.format_exc()
finally:
    report["seconds"] = time.monotonic() - START
    report["reader_run"] = os.environ.get("GITHUB_RUN_ID")
    report["reader_head"] = os.environ.get("GITHUB_SHA")
    raw = wire(report)
    try:
        item = save("READBACK.json", raw)
        print("HIA_CONSUMER_READBACK " + json.dumps(report, sort_keys=True), flush=True)
        print("HIA_CONSUMER_READBACK_ID " + json.dumps(item, sort_keys=True), flush=True)
    finally:
        DATA_TOKEN = None
raise SystemExit(0 if report["passed"] else 1)
