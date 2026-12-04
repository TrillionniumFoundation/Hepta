"""Closed data contracts for the finite, statically linked iOS observer.

Python implements no HIA business function. hashlib supplies an independent
expected digest. The target calls its linked HIA digest export. Unknown requests
retain their original identities; none is renamed to retry execution.
"""
from __future__ import annotations
from hashlib import sha256
import ipaddress
import json
import re
import struct

REQUEST_SCHEMA = "hepta.hia.ios-lan-request.v1"
ACK_SCHEMA = "hepta.hia.ios-lan-ack.v1"
RESULT_SCHEMA = "hepta.hia.ios-lan-result.v1"
IDENTITY_SCHEMA = "hepta.hia.ios-finite-app-identity.v1"
MAX_REQUEST_BYTES = 1024
MAX_RESPONSE_BYTES = 65536
MAX_PERSISTENT_REQUESTS = 64
CONNECTION_SECONDS = 25
INPUT_PAIRS = ((0, 0), (0, 1), (165, 55), (165, 56), (255, 63),
               (97, 64), (97, 65), (127, 127), (49, 128))
STARTUP_COUNTERS = (104, 104, 0, 0)
_HEX = re.compile(r"[0-9a-f]{64}\Z")
_NONCE = re.compile(r"[0-9a-f]{32}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    require(type(value) is str and _HEX.fullmatch(value) is not None and value != "0" * 64,
            "complete nonzero lowercase SHA256 required")
    return value


def nonce(value):
    require(type(value) is str and _NONCE.fullmatch(value) is not None and value != "0" * 32,
            "complete nonzero lowercase session/namespace required")
    return value


def integer(value, low, high, description):
    require(type(value) is int and low <= value <= high, description)
    return value


def canonical(document):
    return json.dumps(document, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _pairs(rows):
    result = {}
    for key, value in rows:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def parse(raw, *, maximum=MAX_RESPONSE_BYTES):
    require(type(raw) is bytes and 0 < len(raw) <= maximum, "bounded complete bytes required")
    try:
        value = json.loads(raw.decode("ascii"), object_pairs_hook=_pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("non-finite JSON")))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("ASCII JSON required") from error
    require(canonical(value) == raw, "canonical complete JSON bytes required")
    return value


def request_document(value, *, identity_sha256=None):
    require(type(value) is dict and set(value) == {"schema", "id", "identity_sha256", "input"},
            "closed request fields required")
    require(value["schema"] == REQUEST_SCHEMA, "request schema differs")
    digest(value["id"])
    digest(value["identity_sha256"])
    if identity_sha256 is not None:
        require(value["identity_sha256"] == digest(identity_sha256), "request names another app input identity")
    item = value["input"]
    require(type(item) is dict and set(item) == {"byte", "length"}, "closed business input required")
    integer(item["byte"], 0, 255, "input byte is not an exact u8")
    integer(item["length"], 0, 128, "input length is outside the finite domain")
    require((item["byte"], item["length"]) in INPUT_PAIRS, "input is not one of the original nine pairs")
    require(len(canonical(value)) <= MAX_REQUEST_BYTES, "request exceeds the fixed bound")
    return value


def request_bytes(raw, *, identity_sha256=None):
    return request_document(parse(raw, maximum=MAX_REQUEST_BYTES), identity_sha256=identity_sha256)


def make_request(identity_sha256, namespace, index):
    identity_sha256, namespace = digest(identity_sha256), nonce(namespace)
    integer(index, 0, len(INPUT_PAIRS) - 1, "finite request index differs")
    value, length = INPUT_PAIRS[index]
    identifier = sha256(canonical({"identity_sha256": identity_sha256,
                                  "namespace": namespace, "index": index})).hexdigest()
    return request_document({"schema": REQUEST_SCHEMA, "id": identifier,
                             "identity_sha256": identity_sha256,
                             "input": {"byte": value, "length": length}})


def envelope(request, session):
    return canonical({"request": request_document(request), "session": nonce(session)})


def envelope_bytes(raw, *, identity_sha256=None, session=None):
    value = parse(raw, maximum=MAX_REQUEST_BYTES)
    require(type(value) is dict and set(value) == {"request", "session"}, "closed transport envelope required")
    nonce(value["session"])
    if session is not None:
        require(value["session"] == nonce(session), "transport session differs")
    request_document(value["request"], identity_sha256=identity_sha256)
    return value


def frame(raw, *, maximum=MAX_RESPONSE_BYTES):
    require(type(raw) is bytes and 0 < len(raw) <= maximum, "frame extent differs")
    return struct.pack(">I", len(raw)) + raw


def unframe(raw, *, maximum=MAX_RESPONSE_BYTES):
    require(type(raw) is bytes and len(raw) >= 4, "frame header is incomplete")
    size = struct.unpack_from(">I", raw)[0]
    require(0 < size <= maximum and len(raw) == size + 4, "frame is incomplete, oversized or has a tail")
    return raw[4:]


def endpoint(host, port):
    require(type(host) is str, "literal IPv4 peer required")
    try:
        address = ipaddress.IPv4Address(host)
    except ipaddress.AddressValueError as error:
        raise ValueError("literal IPv4 peer required") from error
    require(str(address) == host and any(address in network for network in (
        ipaddress.IPv4Network("10.0.0.0/8"), ipaddress.IPv4Network("172.16.0.0/12"),
        ipaddress.IPv4Network("192.168.0.0/16"), ipaddress.IPv4Network("169.254.0.0/16"),
        ipaddress.IPv4Network("127.0.0.0/8"))), "peer is outside the explicit local IPv4 profile")
    require(not address.is_multicast and not address.is_unspecified, "ordinary unicast peer required")
    integer(port, 1, 65535, "TCP port is not an exact integer")
    return host, port


def ack_document(value, request):
    request_document(request)
    require(type(value) is dict and set(value) == {"schema", "id", "request_sha256", "state", "new_execution", "process_instance"},
            "closed acknowledgment required")
    require(value["schema"] == ACK_SCHEMA and value["id"] == request["id"]
            and value["request_sha256"] == sha256(canonical(request)).hexdigest(),
            "acknowledgment is not for the original complete request")
    nonce(value["process_instance"])
    require(type(value["state"]) is str and value["state"] in {"accepted", "replayed", "unknown", "conflict", "refused"}
            and type(value["new_execution"]) is bool, "acknowledgment state is not closed")
    require(value["new_execution"] is (value["state"] == "accepted"), "execution flag disagrees with acknowledgment")
    return value


def _counter(value):
    require(type(value) is list and len(value) == 4, "complete four-counter observation required")
    for entry in value:
        integer(entry, 0, (1 << 32) - 1, "counter is not an exact u32")
    return value


def result_document(value, request):
    request_document(request)
    fields = {"schema", "status", "request", "request_sha256", "identity_sha256", "execution_id",
              "started_monotonic_ns", "ended_monotonic_ns", "native_words", "hia_digest_hex",
              "reference_digest_hex", "reference_implementation", "independent_match", "native_calls",
              "counters_before", "counters_after", "resource_custody", "actual_mapped_bytes_proved",
              "whole_backend_qualified", "whole_runtime_qualified"}
    require(type(value) is dict and set(value) == fields, "complete closed native result required")
    require(value["schema"] == RESULT_SCHEMA and value["status"] == "completed", "native result is not completed")
    require(value["request"] == request and canonical(value["request"]) == canonical(request)
            and value["request_sha256"] == sha256(canonical(request)).hexdigest()
            and value["identity_sha256"] == request["identity_sha256"], "native result rebinds the request")
    nonce(value["execution_id"])
    start = integer(value["started_monotonic_ns"], 1, (1 << 64) - 1, "missing original native start")
    end = integer(value["ended_monotonic_ns"], start, (1 << 64) - 1, "missing original native end")
    require(end - start <= CONNECTION_SECONDS * 1_000_000_000, "native observation exceeded its original watchdog interval")
    require(type(value["native_words"]) is list and len(value["native_words"]) == 4, "four actual HIA words required")
    for word in value["native_words"]:
        integer(word, 0, (1 << 64) - 1, "native word is not an exact u64")
    actual = b"".join(word.to_bytes(8, "little") for word in value["native_words"])
    pair = request["input"]
    reference = sha256(bytes([pair["byte"]]) * pair["length"]).digest()
    require(actual.hex() == value["hia_digest_hex"] == value["reference_digest_hex"] == reference.hex(),
            "actual HIA words differ from the independent expected digest")
    require(value["reference_implementation"] == "CommonCrypto.CC_SHA256-independent-only"
            and value["independent_match"] is True and type(value["native_calls"]) is int
            and value["native_calls"] == 4, "native/reference call scope differs")
    before, after = _counter(value["counters_before"]), _counter(value["counters_after"])
    expected = 4 * (2 + (pair["length"] != 0))
    require(before[0] == before[1] and before[2:] == [0, 0]
            and after[0] - before[0] == after[1] - before[1] == expected
            and after[2:] == [0, 0], "finite allocator counters were reset, leaked, denied or lost")
    require(value["resource_custody"] == "retained-eight-slot-caller-cumulative"
            and value["actual_mapped_bytes_proved"] is False
            and value["whole_backend_qualified"] is False and value["whole_runtime_qualified"] is False,
            "result overstates its finite observer scope")
    return value


def result_bytes(raw, request):
    return result_document(parse(raw), request)


def original_case(record):
    """Validate the retained shipping case's complete 36-row denominator."""
    require(type(record) is dict and record.get("name") == "shipping-sha256-word"
            and record.get("relative_directory") == "cases/33-shipping-sha256-word"
            and record.get("runtime") == "multi" and record.get("leak_control") is False
            and type(record.get("expected_returncode")) is int and record["expected_returncode"] == 0
            and record.get("exports") == ["digest"], "selected original shipping case differs")
    require(record.get("counters") == list(STARTUP_COUNTERS)
            and all(type(x) is int for x in record["counters"]), "original startup counter denominator differs")
    expected = []
    for byte, length in INPUT_PAIRS:
        answer = sha256(bytes([byte]) * length).digest()
        for word in range(4):
            expected.append({"name": "digest", "arguments": [byte, length, word],
                             "expected": int.from_bytes(answer[8 * word:8 * word + 8], "little"), "failure": None})
    require(record.get("rows") == expected and canonical(record["rows"]) == canonical(expected),
            "original finite SHA rows were reduced or changed")
    return record


def expected_startup_stdout(record):
    original_case(record)
    rows = [f"HIA_DIRECT_AARCH64 case {i} {row['expected']}\n" for i, row in enumerate(record["rows"])]
    rows.append("HIA_AARCH64 resources 104 104 0 0\n")
    return "".join(rows).encode("ascii")


def check_startup_stdout(record, raw):
    require(type(raw) is bytes and raw == expected_startup_stdout(record),
            "actual original 36 observations or counters differ")
    return {"case_observations": 36, "resource_observations": 1, "counters": list(STARTUP_COUNTERS),
            "stdout_bytes": len(raw), "stdout_sha256": sha256(raw).hexdigest()}
