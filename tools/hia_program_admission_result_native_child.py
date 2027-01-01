"""One bounded native program-structure diagnostic group.

Submitted JSON is never parsed or classified by host policy in this child.
Fixture/control JSON is a different, frozen qualification input. Full exception
tuples are retained per invocation, without truncating arbitrary function names.
"""
from pathlib import Path
from dataclasses import asdict, replace
from contextlib import ExitStack
from unittest.mock import patch
import base64
import ctypes
import gzip
import io
import json
import os
import resource
import secrets
import struct
import sys
import time
import traceback

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.qualify_hia_program_admission_result import native_child_context, digest
from tools.hia_program_admission_result_cases import tuple_bytes, protocol_plan

context = native_child_context()
BASE, ARTIFACTS, SOURCE = context["base"], context["artifacts"], context["source"]
os.umask(0o077)
for kind, limit in (
    (resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 10),
    (resource.RLIMIT_AS, 256 << 20), (resource.RLIMIT_STACK, 8 << 20),
    (resource.RLIMIT_FSIZE, 16 << 20), (resource.RLIMIT_NOFILE, 32),
):
    resource.setrlimit(kind, (limit, limit))
libc = ctypes.CDLL(None, use_errno=True)
libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
libc.prctl.restype = ctypes.c_int
assert libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0
sys.path.insert(0, str(SOURCE))
from hepta import hia_program_admission_result as result
import hepta.hia_program

group = sys.argv[1]
out = BASE / "groups" / group
assert out.is_dir()
(out / "tuples").mkdir(mode=0o700)
plan = json.loads((BASE / "plan.json").read_bytes())
assert plan["protocol_plan"] == protocol_plan()
manifest = ARTIFACTS / "build/manifest.json"
manifest_raw = manifest.read_bytes()
manifest_value = json.loads(manifest_raw)
manifest_sha = digest(manifest_raw)
selected = result.ProgramStructureResultSelection(str(manifest), manifest_sha)
native = selected.image
assert type(native) is result.NativeProgramStructureResult
assert result.source_path() == SOURCE / "examples/hia_bootstrap/program_admission_result.hepta"
native_calls = 0
input_unchanged_checks = 0
nonces = set()
rows = 0
observation_labels = []
native_entry_labels = []
active_call_label = None
started = time.monotonic()
record = {
    "status": "STARTED", "group": group, "manifest_sha256": manifest_sha,
    "source_sha256": manifest_value["source_sha256"], "image_sha256": manifest_value["image_sha256"],
    "plan_sha256": digest((BASE / "plan.json").read_bytes()),
    "runner_sha256": digest(Path(__file__).read_bytes()),
    "real_source_resource": str(result.source_path()),
    "limits": {"cpu_seconds": 10, "address_bytes": 256 << 20, "stack_bytes": 8 << 20,
               "file_bytes": 16 << 20, "descriptors": 32, "core_dumpable": False},
}

def image_identity(image):
    raw = ctypes.string_at(image._image_address, image._image_size)
    assert digest(raw) == manifest_value["image_sha256"]
    matches = []
    for line in Path("/proc/self/maps").read_text().splitlines():
        fields = line.split()
        left, right = (int(value, 16) for value in fields[0].split("-"))
        if left <= image._image_address and image._image_address + image._image_size <= right:
            matches.append(fields[1])
    assert len(matches) == 1 and matches[0].startswith("r-x") and "w" not in matches[0]
    identity = image._observation_identity()
    assert identity == {
        "manifest_sha256": image.admitted_manifest_sha256,
        "source_sha256": manifest_value["source_sha256"], "image_sha256": manifest_value["image_sha256"],
    }
    return {"loaded_bytes": len(raw), "loaded_sha256": digest(raw), "mapping_permissions": matches[0],
            "pointer_bits": ctypes.sizeof(ctypes.c_void_p) * 8,
            "size_t_bits": ctypes.sizeof(ctypes.c_size_t) * 8,
            "byteorder": sys.byteorder, "identity": identity}

def instrument(image, after=None):
    actual = image._entry
    def observed(*args):
        global native_calls, input_unchanged_checks
        assert type(active_call_label) is str
        original = ctypes.string_at(args[0], args[1])
        returned = actual(*args)
        native_calls += 1
        native_entry_labels.append(active_call_label)
        assert ctypes.string_at(args[0], args[1]) == original
        input_unchanged_checks += 1
        if after is not None:
            after()
        return returned
    image._entry = observed

def no_host():
    stack = ExitStack()
    for name in (
        "json.loads", "hepta.hia_program._decode",
        "hepta.hia_program._primitive_structure", "hepta.hia_program._reference_primitive_structure",
        "hepta.hia_program._function_shape", "hepta.hia_program._reference_function_shape",
        "hepta.hia_program._verify_function", "hepta.hia_program.verify_program",
    ):
        stack.enter_context(patch(name, side_effect=AssertionError("host input policy/parser called")))
    return stack

def error_tuple(error):
    if error is None:
        return None
    return {
        "type": type(error).__module__ + "." + type(error).__qualname__, "code": error.code,
        "message": str(error),
        "location": None if error.location is None else [list(item) for item in error.location.items()],
        "related_values": list(error.related_values),
    }

log = (out / "observations.jsonl").open("x")
def observe(value):
    global rows
    assert type(value["label"]) is str
    log.write(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")
    log.flush()
    observation_labels.append(value["label"])
    rows += 1

def verify_binding(diag, raw):
    bind = diag.binding
    assert (bind.input_bytes, bind.input_sha256, bind.flags,
            bind.source_sha256, bind.image_sha256, bind.execution) == (
        len(raw), digest(raw), 0, manifest_value["source_sha256"], manifest_value["image_sha256"], "native")
    assert bind.challenge not in nonces
    nonces.add(bind.challenge)

def retained_tuple(actual, expected):
    raw = tuple_bytes(actual)
    expected_raw = tuple_bytes(expected)
    assert raw == expected_raw and actual == expected
    assert len(raw) < 16 << 20
    relative = "tuples/" + str(rows).zfill(6) + ".json"
    with (out / relative).open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return {"actual_tuple_path": relative, "actual_tuple_bytes": len(raw), "actual_tuple_sha256": digest(raw),
            "expected_tuple_bytes": len(expected_raw), "expected_tuple_sha256": digest(expected_raw)}

def check_fixture_row(row):
    raw = base64.b64decode(row["input_base64"], validate=True)
    assert len(raw) == row["input_bytes"] and digest(raw) == row["input_sha256"]
    expected = tuple_bytes(row["expected"])
    assert len(expected) == row["expected_bytes"] and digest(expected) == row["expected_sha256"]
    return raw

def diagnostic_row(label, mode, raw, diag, expected):
    actual = error_tuple(diag.exception())
    verify_binding(diag, raw)
    return {
        "label": label, "mode": mode, "input_bytes": len(raw), "input_sha256": digest(raw),
        **retained_tuple(actual, expected),
        "status_u32": diag.status, "reason": diag.reason, "nested_reason": diag.nested_reason,
        "message_parameters": diag.message_parameters, "json_reason": diag.json_reason,
        "binding": {**asdict(diag.binding), "challenge": diag.binding.challenge.hex()},
    }

def run_fixture(row):
    global active_call_label
    raw = check_fixture_row(row)
    for mode, owner in (("direct", native), ("selection", selected)):
        active_call_label = row["label"] + "/" + mode
        with no_host():
            diag = owner.diagnose(raw)
            captured = diagnostic_row(row["label"], mode, raw, diag, row["expected"])
        observe(captured)

def fixture_rows(group_name):
    item = next(row for row in plan["diagnostic_groups"] if row["group"] == group_name)
    raw = (BASE / item["path"]).read_bytes()
    assert len(raw) == item["bytes"] and digest(raw) == item["sha256"]
    with gzip.GzipFile(fileobj=io.BytesIO(raw), mode="rb") as stream:
        for line in stream:
            yield json.loads(line)

def raw_invocation(label, raw, *, state_delta=0, arena_delta=0, minimal=False):
    global active_call_label
    active_call_label = label
    state_size, arena_size = result.scratch_sizes(len(raw))
    if minimal:
        state_size, arena_size = 128 + result.TRAILER_BYTES, 128
    state_size += state_delta
    arena_size += arena_delta
    source = ctypes.create_string_buffer(raw, max(1, len(raw)))
    state = ctypes.create_string_buffer(state_size)
    arena = ctypes.create_string_buffer(arena_size)
    binding = result.InvocationBinding(
        len(raw), digest(raw), 0, secrets.token_bytes(16),
        manifest_value["source_sha256"], manifest_value["image_sha256"], "native")
    state[state_size - result.TRAILER_BYTES:state_size - result.TRAILER_BYTES + 16] = binding.challenge
    with no_host():
        returned = native._entry(source, len(raw), state, state_size, arena, arena_size)
    return returned, state.raw[-result.TRAILER_BYTES:], arena.raw, binding

def refusal(label, callback, error_type=result.ResultProtocolError):
    try:
        callback()
    except error_type as error:
        assert type(error) is error_type
        observe({"label": label, "expected_rejection": type(error).__name__, "message": str(error)})
    else:
        raise AssertionError("expected rejection missing: " + label)

def changed_word(packet, index, value, offset=0):
    changed = bytearray(packet)
    struct.pack_into("<Q", changed, offset + index * 8, value)
    return bytes(changed)

def decode_observation(observation, packet=None, arena=None):
    returned, old_packet, old_arena, binding = observation
    return result.decode_result(old_packet if packet is None else packet,
                                old_arena if arena is None else arena, returned, binding)

try:
    record["loaded_before"] = image_identity(native)
    instrument(native)
    if group != "protocol-and-custody":
        item = next(row for row in plan["diagnostic_groups"] if row["group"] == group)
        count = 0
        for row in fixture_rows(group):
            run_fixture(row)
            count += 1
        assert count == item["cases"] and rows == 2 * count
        record["fixture_cases"] = count
        record["fixture_sha256"] = item["sha256"]
    else:
        observations = {}
        for name, group_name, label in plan["protocol_plan"]["baselines"]:
            fixture = next(row for row in fixture_rows(group_name) if row["label"] == label)
            raw = check_fixture_row(fixture)
            called = raw_invocation("native-packet-" + name, raw)
            observations[name] = called
            returned, packet, arena, binding = called
            with no_host():
                diag = result.decode_result(packet, arena, returned, binding)
                captured = diagnostic_row("native-packet-" + name, "native-raw", raw, diag, fixture["expected"])
            captured.update(fixture_group=group_name, fixture_label=label,
                            packet_hex=packet.hex(), arena_sha256=digest(arena))
            observe(captured)
        returned, packet, arena, binding = observations["nested"]
        assert diag.binding.flags == 0
        words = struct.unpack("<" + "Q" * result.OUTER_WORDS, packet[:result.OUTER_BYTES])
        changes = {
            0: words[0] ^ 1, 1: words[1] ^ 1, 2: 0, 3: 2, 4: 1, 5: 0, 6: 999,
            7: binding.input_bytes + 1, 8: 1, 9: words[9] ^ 1, 10: words[10] ^ 1, 11: 0,
            12: 1024, 13: 1, 14: 1, 15: 1, 16: 1, 17: 0, 18: 0, 19: 1, 23: 1,
        }
        for index, value in changes.items():
            corrupt = changed_word(packet, index, value)
            with no_host():
                refusal("outer-word-" + str(index),
                        lambda: result.decode_result(corrupt, arena, returned, binding))
        embedded = {
            2: 0, 3: 2, 4: 2, 5: 0, 6: 999, 7: 0, 8: 0, 9: words[9] ^ 1,
            11: 0, 12: len(arena), 13: 129, 16: 0, 18: 4, 19: 1, 21: 0, 33: 1, 39: 1,
        }
        for index, value in embedded.items():
            corrupt = changed_word(packet, index, value, result.OUTER_BYTES)
            with no_host():
                refusal("embedded-word-" + str(index),
                        lambda: result.decode_result(corrupt, arena, returned, binding))
        other_tag = bytes([binding.challenge[0] ^ 1]) + binding.challenge[1:]
        for label, other in (
            ("tag", replace(binding, challenge=other_tag)), ("flags", replace(binding, flags=1)),
            ("length", replace(binding, input_bytes=binding.input_bytes + 1)),
        ):
            with no_host():
                refusal("binding-" + label, lambda: result.decode_result(packet, arena, returned, other))
        for index, other in enumerate((packet[:-1], packet + b"\0", bytearray(packet))):
            with no_host():
                refusal("packet-shape-" + str(index),
                        lambda: result.decode_result(other, arena, returned, binding))
        for index, other in enumerate((0, result.ABI, True, float(returned))):
            with no_host():
                refusal("returned-type-or-status-" + str(index),
                        lambda: result.decode_result(packet, arena, other, binding))
        with patch.object(result.function_result, "decode_result",
                          side_effect=AssertionError("embedded projection preceded outer frame validation")):
            for index, value in ((2, 0), (4, 1), (5, 0), (6, 999), (12, 1024),
                                 (14, 1), (17, 0), (19, 1)):
                corrupt = changed_word(packet, index, value)
                with no_host():
                    refusal("outer-before-projection-" + str(index),
                            lambda: result.decode_result(corrupt, arena, returned, binding))
            with no_host():
                refusal("outer-before-projection-short-frame",
                        lambda: result.decode_result(packet[:-1], arena, returned, binding))
        arena_changes = ((0, 0), (8, 0), (16, len(arena) + 1), (24, len(arena) + 1),
                         (32, 0), (40, 0), (48, 0), (56, 1))
        for offset, value in arena_changes:
            corrupt = bytearray(arena)
            struct.pack_into("<Q", corrupt, offset, value)
            with no_host():
                refusal("embedded-arena-" + str(offset),
                        lambda: result.decode_result(packet, bytes(corrupt), returned, binding))
        raw_returned, raw_packet, raw_arena, raw_binding = observations["raw-name"]
        for index, (word, value) in enumerate(((14, 0), (14, len(raw_arena)),
                                              (15, result.MAX_BYTES + 1))):
            corrupt = changed_word(raw_packet, word, value)
            with no_host():
                refusal("raw-span-" + str(index),
                        lambda: result.decode_result(corrupt, raw_arena, raw_returned, raw_binding))
        for offset, value in ((0, 0), (8, 0), (16, len(raw_arena) + 1), (24, len(raw_arena) + 1),
                              (32, 0), (40, 0), (48, 0), (56, 1)):
            corrupt = bytearray(raw_arena)
            struct.pack_into("<Q", corrupt, offset, value)
            with no_host():
                refusal("raw-arena-" + str(offset),
                        lambda: result.decode_result(raw_packet, bytes(corrupt), raw_returned, raw_binding))
        corrupt = bytearray(raw_arena)
        start = struct.unpack_from("<Q", raw_packet, 14 * 8)[0]
        corrupt[start] = 255
        with no_host():
            refusal("raw-invalid-UTF8",
                    lambda: result.decode_result(raw_packet, bytes(corrupt), raw_returned, raw_binding))
        duplicate = observations["duplicate"]
        dup_packet = duplicate[1]
        current_index = struct.unpack_from("<Q", dup_packet, 12 * 8)[0]
        for index, (word, value) in enumerate(((12, 1024), (13, current_index))):
            corrupt = changed_word(dup_packet, word, value)
            with no_host():
                refusal("duplicate-position-" + str(index),
                        lambda: decode_observation(duplicate, packet=corrupt))
        corrupt = changed_word(dup_packet, 15, 129)
        with no_host():
            refusal("duplicate-name-too-long", lambda: decode_observation(duplicate, packet=corrupt))
        fields = observations["fields"]
        for label, corrupt in (
            ("fields-auxiliary", changed_word(fields[1], 16, 2)),
            ("fields-nested-status", changed_word(fields[1], 5, 1, result.OUTER_BYTES)),
        ):
            with no_host():
                refusal(label, lambda: decode_observation(fields, packet=corrupt))
        success = observations["success"]
        for index, corrupt in enumerate((
            changed_word(success[1], 6, 10), changed_word(success[1], 12, 1),
            changed_word(success[1], 6, 1, result.OUTER_BYTES),
        )):
            with no_host():
                refusal("success-nonzero-" + str(index), lambda: decode_observation(success, packet=corrupt))
        anonymous = observations["anonymous"]
        for mode in (1, 2):
            corrupt = changed_word(anonymous[1], 11, mode)
            with no_host():
                refusal("anonymous-location-mode-" + str(mode),
                        lambda: decode_observation(anonymous, packet=corrupt))
        corrupt = packet[:result.OUTER_BYTES] + packet[:result.function_result.TRAILER_BYTES]
        assert len(corrupt) == result.TRAILER_BYTES
        with no_host():
            refusal("overlapping-copied-frame",
                    lambda: result.decode_result(corrupt, arena, returned, binding))
        valid_raw = check_fixture_row(next(row for row in fixture_rows("fixed") if row["label"] == "accepted"))
        for label, kwargs in (("short-state", {"state_delta": -1}), ("short-arena", {"arena_delta": -1})):
            ret, p, a, b = raw_invocation(label, valid_raw, **kwargs)
            assert ret == result.ABI
            with no_host():
                refusal(label, lambda: result.decode_result(p, a, ret, b))
        too_large = b"x" * (result.MAX_BYTES + 1)
        count = native_calls
        for mode, owner in (("direct", native), ("selection", selected)):
            with no_host():
                refusal("public-over-byte-" + mode, lambda: owner.diagnose(too_large), ValueError)
        assert native_calls == count
        ret, p, a, b = raw_invocation("raw-ABI-HIA-BYTE_LIMIT", too_large, minimal=True)
        with no_host():
            diag = result.decode_result(p, a, ret, b)
        assert (diag.status, diag.reason, diag.nested_reason, diag.code, diag.message,
                diag.location, diag.related_values) == (
            0xfffffffe, "JSON_SCAN", "BYTE_LIMIT", "E_HIA_LIMIT", "program exceeds byte budget", None, ())
        verify_binding(diag, too_large)
        observe({"label": "raw-ABI-HIA-BYTE_LIMIT", "input_bytes": len(too_large),
                 "input_sha256": digest(too_large), "status_u32": ret,
                 "reason": diag.reason, "nested_reason": diag.nested_reason,
                 "not_public_owner_profile": True,
                 "binding": {**asdict(diag.binding), "challenge": diag.binding.challenge.hex()}})
        del too_large
        refusal("wrong-manifest-hash",
                lambda: result.ProgramStructureResultSelection(str(manifest), "0" * 64), ValueError)
        for drift in ("source", "image", "manifest"):
            folder = ARTIFACTS / ("custody-" + drift)
            folder.mkdir(mode=0o700)
            paths = {"source": folder / "source.hepta", "image": folder / "image.bin",
                     "manifest": folder / "manifest.json"}
            paths["source"].write_bytes((SOURCE / "examples/hia_bootstrap/program_admission_result.hepta").read_bytes())
            paths["image"].write_bytes((ARTIFACTS / "build" / manifest_value["image_path"]).read_bytes())
            paths["manifest"].write_text(json.dumps({**manifest_value, "image_path": "image.bin"}))
            wanted = digest(paths["manifest"].read_bytes())
            with patch.object(result, "source_path", return_value=paths["source"]):
                # Only the negative control's real resource path is redirected.
                # The native loader, loaded bytes and physical reads are real.
                local = result.ProgramStructureResultSelection(str(paths["manifest"]), wanted)
                image_identity(local.image)
                instrument(local.image, after=lambda path=paths[drift]: path.write_bytes(path.read_bytes() + b" "))
                active_call_label = "real-during-call-drift-" + drift
                with no_host():
                    refusal(active_call_label, lambda: local.diagnose(valid_raw), ValueError)
            observe({"label": "custody-" + drift + "-mapped-original-bytes",
                     "mapping": image_identity(local.image)})
        assert observation_labels == plan["protocol_plan"]["observation_labels"]
        assert native_entry_labels == plan["protocol_plan"]["native_entry_labels"]
        assert rows == plan["protocol_observations"] and native_calls == plan["protocol_native_calls"]
    selected.check()
    record["loaded_after"] = image_identity(native)
    assert record["loaded_before"] == record["loaded_after"]
    assert input_unchanged_checks == native_calls
    record.update(
        status="NATIVE_DIAGNOSTIC_GROUP_PASS", observations=rows, native_entry_calls=native_calls,
        private_input_unchanged_checks=input_unchanged_checks, distinct_result_tags=len(nonces),
        native_entry_labels=native_entry_labels,
        wall_seconds=time.monotonic() - started,
        ru_maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
except BaseException as error:
    record.update(status="FAILED", error_type=type(error).__name__, error=str(error),
                  observations=rows, native_entry_calls=native_calls,
                  native_entry_labels=native_entry_labels, wall_seconds=time.monotonic() - started)
    traceback.print_exc()
    raise
finally:
    log.flush()
    os.fsync(log.fileno())
    log.close()
    raw = (out / "observations.jsonl").read_bytes()
    record.update(observation_bytes=len(raw), observation_sha256=digest(raw))
    with (out / "result.json").open("x") as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    print(json.dumps(record), flush=True)

