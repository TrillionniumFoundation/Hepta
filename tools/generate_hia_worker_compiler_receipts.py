"""Author strict native consumers for selected-compiler Emit receipts.

The ordinary direct producer consumers remain byte-for-byte unchanged. These
private roles consume the explicit native selfhost v2 report only after the
same independent object measurement and publication custody as ordinary Emit.
"""
from __future__ import annotations

from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_json_decode import source_program as json_decoder
from tools.generate_hia_mcp_request import WIRE_HELPERS, comparison_table
from tools.generate_hia_worker_artifact_authority import source_program as authority_policy
from tools.generate_hia_worker_context_request import POLICY as CONTEXT
from tools.generate_hia_worker_inspection_effect import function
from tools import generate_hia_worker_emit_receipt as receipt
from tools.generate_hia_worker_emit_build import POLICY as COMPARISON
from tools import generate_hia_worker_retained_build as retained
from tools import generate_hia_worker_compiler_report as report
from tools.generate_hia_worker_compiler_selection import SOURCE_FILES

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "observer": "examples/hia_bootstrap/worker_compiler_build_observation.hepta",
    "retained": "examples/hia_bootstrap/worker_compiler_retained_build.hepta",
    "receipt": "examples/hia_bootstrap/worker_compiler_emit_receipt.hepta",
}
FIELDS = tuple(sorted((*report.REPORT_FIELDS, "commands", "machine_proof", "object_artifact", "output")))
CAPTURE_FIELDS = (
    "execution", "leader_reaped", "returncode", "stderr_bytes", "stderr_complete", "stdin_sha256",
    "stdin_written_bytes", "stdout_bytes", "stdout_complete", "stdout_sha256",
)
PRODUCER_FIELDS = (
    "compiler_cold_report_sha256", "compiler_executable_sha256", "compiler_manifest_sha256",
    "compiler_provenance", "compiler_source_sha256", "kind", "manifest_schema", "profile",
    "qualification", "schema", "target", "whole_worker_self_hosted",
)
EXTRA_KEYS = ("sha256", *report.CLAIMS, *CAPTURE_FIELDS, *PRODUCER_FIELDS,
    "defined", "undefined", "delivery_profile", "execution_profile", "compiler_sha256",
    "frontend_sha256", "packer_sha256", *SOURCE_FILES)
KEYS = tuple(dict.fromkeys((*FIELDS, *EXTRA_KEYS)))

CONTRACT = r'''
def selected_report(s:readbuf, w:mutbuf, node:u64) -> bool:
    if node == NONE or get(w, node) != 6:
        return False
    proof = lookup(w, node, K_machine_proof)
    if get(w, node + 32) != REPORT_COUNT + choose(proof == NONE, 0, 1):
        return False
    if proof != NONE and get(w, proof) != 6:
        return False
    if report_fields(w, node) == False:
        return False
    if native_schema(w, lookup(w, node, K_schema)) == False or native_status(w, lookup(w, node, K_status)) == False:
        return False
    if canonical_profile(w, lookup(w, node, K_profile)) == False or linux_target(w, lookup(w, node, K_target)) == False:
        return False
    if object_kind(w, lookup(w, node, K_kind)) == False or flag(w, lookup(w, node, K_ok), True) == False:
        return False
    if get(w, lookup(w, node, K_machine_plan_sha256)) != 0 or unsigned(s, w, lookup(w, node, K_kernel_executable_seals)) != 15:
        return False
    bytes = unsigned(s, w, lookup(w, node, K_artifact_bytes))
    if bytes < 64 or bytes > 1048576:
        return False
    foreign = lookup(w, node, K_foreign_buffer_exports)
    if get(w, foreign) != 5 or get(w, foreign + 32) != 0:
        return False
    if digest_fields(w, node) == False or closed_claims(w, lookup(w, node, K_claims)) == False:
        return False
    if equal_span(s, w, lookup(w, node, K_artifact_sha256), lookup(w, node, K_object_sha256)) == False:
        return False
    if capture(s, w, node) == False or producer(w, lookup(w, node, K_producer)) == False:
        return False
    names = lookup(w, node, K_exports)
    inventory = lookup(w, node, K_binary_inventory)
    if get(w, names) != 5 or get(w, names + 32) == 0 or get(w, names + 32) > 128 or ordered_names(w, names, False) == False:
        return False
    if get(w, inventory) != 6 or get(w, inventory + 32) != 2:
        return False
    defined = lookup(w, inventory, K_defined)
    undefined = lookup(w, inventory, K_undefined)
    return defined != NONE and undefined != NONE and equal_span(s, w, names, defined) and get(w, undefined) == 5 and get(w, undefined + 32) <= 7 and ordered_names(w, undefined, True)

def unsigned(s:readbuf, w:mutbuf, node:u64) -> u64:
    if node == NONE or get(w, node) != 3 or get(w, node + 32) < 1 or get(w, node + 32) > 8:
        return NONE
    value = 0
    i = 0
    while i < get(w, node + 32):
        digit = byte(s, get(w, node + 24) + i)
        if digit < 48 or digit > 57:
            return NONE
        value = value * 10 + digit - 48
        i = i + 1
    return value

def flag(w:mutbuf, node:u64, expected:bool) -> bool:
    return node != NONE and get(w, node) == choose(expected, 2, 1)

def capture(s:readbuf, w:mutbuf, report:u64) -> bool:
    node = lookup(w, report, K_capture)
    if node == NONE or get(w, node) != 6 or get(w, node + 32) != 10 or capture_fields(w, node) == False:
        return False
    if sealed_execution(w, lookup(w, node, K_execution)) == False:
        return False
    if flag(w, lookup(w, node, K_leader_reaped), True) == False or flag(w, lookup(w, node, K_stderr_complete), True) == False or flag(w, lookup(w, node, K_stdout_complete), True) == False:
        return False
    if unsigned(s, w, lookup(w, node, K_returncode)) != 0 or unsigned(s, w, lookup(w, node, K_stderr_bytes)) != 0:
        return False
    bytes = unsigned(s, w, lookup(w, node, K_stdin_written_bytes))
    if bytes < 2 or bytes > 8388608:
        return False
    if value_matches(s, w, lookup(w, node, K_stdout_bytes), lookup(w, report, K_artifact_bytes)) == False:
        return False
    return equal_span(s, w, lookup(w, node, K_stdin_sha256), lookup(w, report, K_compiler_wire_sha256)) and equal_span(s, w, lookup(w, node, K_stdout_sha256), lookup(w, report, K_artifact_sha256))

def producer(w:mutbuf, node:u64) -> bool:
    if node == NONE or get(w, node) != 6 or producer_fields(w, node) == False:
        return False
    delivery = lookup(w, node, K_delivery_profile)
    execution = lookup(w, node, K_execution_profile)
    if get(w, node + 32) != 12 + choose(delivery == NONE, 0, 1) + choose(execution == NONE, 0, 1):
        return False
    if delivery != NONE and shared_delivery(w, delivery) == False:
        return False
    if execution != NONE and (delivery == NONE or shared_execution(w, execution) == False):
        return False
    if producer_schema(w, lookup(w, node, K_schema)) == False or manifest_schema(w, lookup(w, node, K_manifest_schema)) == False:
        return False
    if selfhost_kind(w, lookup(w, node, K_kind)) == False or canonical_profile(w, lookup(w, node, K_profile)) == False or linux_target(w, lookup(w, node, K_target)) == False:
        return False
    if flag(w, lookup(w, node, K_whole_worker_self_hosted), False) == False:
        return False
    if digest_text(w, lookup(w, node, K_compiler_executable_sha256), False) == False or digest_text(w, lookup(w, node, K_compiler_manifest_sha256), False) == False:
        return False
    cold = lookup(w, node, K_compiler_cold_report_sha256)
    qualified = lookup(w, node, K_qualification)
    if get(w, cold) == 0:
        if development(w, qualified) == False:
            return False
    elif digest_text(w, cold, False) == False or pinned_identity(w, qualified) == False:
        return False
    provenance = lookup(w, node, K_compiler_provenance)
    sources = lookup(w, node, K_compiler_source_sha256)
    if get(w, provenance) != 6 or get(w, provenance + 32) != 3 or get(w, sources) != 6 or get(w, sources + 32) != 4:
        return False
    return provenance_digests(w, provenance) and source_digests(w, sources)

def ordered_names(w:mutbuf, names:u64, imports:bool) -> bool:
    child = get(w, names + 24)
    previous = NONE
    while child != NONE:
        node = 64 + child * 72
        if get(w, node) != 4 or get(w, node + 32) < 1 or get(w, node + 32) > 128:
            return False
        if imports and import_name(w, get(w, node + 24), get(w, node + 32)) == 0:
            return False
        i = 0
        while i < get(w, node + 32):
            if identifier(byte(w, get(w, node + 24) + i), i == 0) == False:
                return False
            i = i + 1
        if previous != NONE and lexical(w, previous, node) == False:
            return False
        previous = node
        child = get(w, node + 16)
    return True
'''

OBSERVER = r'''
def compiler_build_observation(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 5 or length(s) > 1048576 or length(o) < 64 or length(w) < 131072:
        return INVALID
    put(o, 48, 1024)
    put(o, 56, 64)
    if widen(decode_json(s, w, o)) >= 4294967292 or get(w, 64) != 5 or get(w, 96) != 2:
        return INVALID
    facts = 64 + get(w, 88) * 72
    observed = 64 + get(w, facts + 16) * 72
    if get(w, facts) != 6 or get(w, facts + 32) != 9:
        return INVALID
    mismatch = compare_bindings(s, w, facts, observed)
    if mismatch == 0 and selected_report(s, w, observed) == False:
        mismatch = 10
    put(o, 0, OBSERVED)
    put(o, 8, mismatch)
    return 16
'''

RETAINED_VALIDATION = r'''
def validate_report(s:readbuf, w:mutbuf, reference:u64, report:u64, memory:bool) -> bool:
    if memory == False or selected_report(s, w, report) == False:
        return False
    digest = lookup(w, reference, K_sha256)
    object = lookup(w, report, K_object_sha256)
    return digest != NONE and digest_text(w, digest, False) and equal_span(s, w, digest, object)
'''


def checks(name, fields, expression="lookup(w, node, {key}) != NONE"):
    result = [f"def {name}(w:mutbuf, node:u64) -> bool:"]
    for key in fields:
        check = expression.format(key=KEYS.index(key) + 1)
        result.extend((f"    if ({check}) == False:", "        return False"))
    return "\n".join((*result, "    return True", ""))


def literal_match(name, text):
    """Compare admitted UTF-8 bytes in bounded words within the original domain."""
    value = text.encode()
    rows = [f"def {name}(w:mutbuf, node:u64) -> bool:",
        f"    if node == NONE or get(w, node) != 4 or get(w, node + 32) != {len(value)}:",
        "        return False", "    at = get(w, node + 24)", "    mismatch = 0"]
    for offset in range(0, len(value), 8):
        part = value[offset:offset + 8]
        rows.append(f"    mismatch = mismatch | (match_word(w, at + {offset}, {len(part)}) ^ {int.from_bytes(part, 'little')})")
    return "\n".join((*rows, "    return mismatch == 0", ""))


def key_table():
    """Partition exact byte comparisons without expanding the compiler domain."""
    dispatch = ["def key_id(w:mutbuf, at:u64, extent:u64) -> u64:"]
    groups = []
    for start in range(0, len(KEYS), 10):
        group = [f"def key_group_{start}(w:mutbuf, at:u64, extent:u64) -> u64:"]
        for index, name in enumerate(KEYS[start:start + 10], start + 1):
            raw = name.encode()
            group.extend((f"    if extent == {len(raw)}:", "        mismatch = 0"))
            for offset in range(0, len(raw), 8):
                part = raw[offset:offset + 8]
                group.append(f"        mismatch = mismatch | (match_word(w, at + {offset}, {len(part)}) ^ {int.from_bytes(part, 'little')})")
            group.extend(("        if mismatch == 0:", f"            return {index}"))
        groups.append("\n".join((*group, "    return 0", "")))
        dispatch.extend((f"    matched = key_group_{start}(w, at, extent)",
            "    if matched != 0:", "        return matched"))
    return "\n".join((*dispatch, "    return 0", *groups))


def contract():
    claims = ["def closed_claims(w:mutbuf, node:u64) -> bool:",
        f"    if node == NONE or get(w, node) != 6 or get(w, node + 32) != {len(report.CLAIMS)}:", "        return False"]
    for key, expected in report.CLAIMS.items():
        claims.extend((f"    if flag(w, lookup(w, node, {KEYS.index(key) + 1}), {expected}) == False:", "        return False"))
    claims.extend(("    return True", ""))
    digest_fields = tuple(name for name in report.REPORT_FIELDS if name.endswith("_sha256") and name != "machine_plan_sha256")
    return "\n".join((CONTRACT, "\n".join(claims), checks("report_fields", report.REPORT_FIELDS),
        checks("capture_fields", CAPTURE_FIELDS), checks("producer_fields", PRODUCER_FIELDS),
        checks("digest_fields", digest_fields, "digest_text(w, lookup(w, node, {key}), False)"),
        checks("provenance_digests", ("compiler_sha256", "frontend_sha256", "packer_sha256"), "digest_text(w, lookup(w, node, {key}), False)"),
        checks("source_digests", SOURCE_FILES, "digest_text(w, lookup(w, node, {key}), False)"),
        function(report.POLICY, "identifier"), function(report.POLICY, "lexical"),
        comparison_table("import_name", report.IMPORTS),
        *(literal_match(name, value) for name, value in (
            ("native_schema", report.SCHEMA), ("native_status", "native_emitted_not_executed"),
            ("canonical_profile", "hepta.hia.program.selfhost-elf-linux-x86_64.v1"),
            ("linux_target", "x86_64-unknown-linux-gnu"), ("object_kind", "object"),
            ("selfhost_kind", "selfhost"), ("sealed_execution", "sealed-memfd-exec"),
            ("producer_schema", "hepta.hia.agent.compiler-producer.v1"),
            ("manifest_schema", "hepta.hia.program-selfhost-compiler.v1"),
            ("shared_delivery", "selfhost-scalar-shared-v1"),
            ("shared_execution", "selfhost-scalar-shared-execution-v1"),
            ("development", "development"),
            ("pinned_identity", "operator_pinned_cold_report_identity_not_independent_replay"),
        ))))


def common():
    return "\n".join((contract(),
        WIRE_HELPERS.split("\ndef signed_id", 1)[0], key_table(),
        *(function(COMPARISON, name) for name in ("value_matches", "same_input_bytes")),
        *(function(CONTEXT, name) for name in ("equal_span", "digest_text")), json_decoder(wire_spans=True)))


def observer():
    rows = ["def compare_bindings(s:readbuf, w:mutbuf, expected:u64, observed:u64) -> u64:",
            "    if observed == NONE or get(w, observed) != 6:", "        return 10"]
    for index, name in enumerate(report.BINDINGS, 1):
        key = KEYS.index(name) + 1
        rows.extend((f"    left = lookup(w, expected, {key})", f"    right = lookup(w, observed, {key})",
            "    if left == NONE or right == NONE:", "        return 10",
            "    if value_matches(s, w, left, right) == False:", f"        return {index}"))
    rows.extend(("    return 0", ""))
    return "\n".join((OBSERVER, "\n".join(rows), common()))


def emitted_keys():
    # Same mechanical key transfer as the existing retained report owner.
    dispatch = ["def emit_key(o:mutbuf, at:u64, key:u64) -> u64:"]
    body = []
    for key, name in enumerate(FIELDS, 1):
        raw = ('"' + name + '":').encode()
        dispatch.extend((f"    if key == {key}:", f"        return key_{key}(o, at)"))
        rows = [f"def key_{key}(o:mutbuf, at:u64) -> u64:",
            f"    if at > length(o) or length(o) - at < {len(raw)}:", "        return INVALID"]
        rows.extend(f"    store(o, at + {i}, {value})" for i, value in enumerate(raw))
        rows.append(f"    return at + {len(raw)}")
        body.append("\n".join(rows))
    return "\n".join((*dispatch, "    return INVALID", *body))


def retainer():
    authority = authority_policy()
    return "\n".join((function(retained.POLICY, "retained_build"), RETAINED_VALIDATION,
        function(retained.POLICY, "compact_value"), emitted_keys(), common(),
        *(function(authority, name) for name in ("artifact_reference", "artifact_start", "artifact_digest", "artifact_uri", "valid_hex"))))


def program(kind):
    if kind == "receipt":
        templates = tuple((name, body.replace('"codegen_backend":"hia-direct"', '"codegen_backend":"hia-selfhost"')) for name, body in receipt.TEMPLATES)
        return receipt.program(templates)
    result = observer() if kind == "observer" else retainer()
    words = {f"K_{name}": i for i, name in enumerate(KEYS, 1) if "/" not in name}
    words.update(INVALID=4294967293, NONE=(1 << 64) - 1, REPORT_COUNT=len(report.REPORT_FIELDS),
        FIELD_COUNT=len(FIELDS), OBSERVED=int.from_bytes(b"HIABOR01", "little"))
    return re.sub(r"\b(" + "|".join(words) + r")\b", lambda m: str(words[m[0]]), result)


def render(kind):
    return render_assembly(document(program(kind), Path(SOURCES[kind]).stem))


if __name__ == "__main__":
    for kind, source in SOURCES.items():
        (ROOT / source).write_text(render(kind), encoding="utf-8")
