"""VM controls for the explicit native-job workload environment profile.

These controls invoke the actual generated HIA policy on typed metadata and
inherited-environment fixtures. They make no filesystem effects and do not
qualify a native image, installed Worker, or MCP campaign.
"""
from __future__ import annotations

import ast
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_job_launch as author

NONE = (1 << 64) - 1
ARENA, RAW_JSON, FRAME = 16 << 20, 8 << 20, 6 << 20
PROFILE = "explicit-request-v1"
FLAGS = (
    "terminal_supervisor", "owner_publication", "workdir_authority",
    "loop_authority", "group_authority", "child_publication",
    "original_child_wait", "native_output_capture", "workload_spawn",
    "supervisor_identity", "owner_lock_admission", "owner_record_encoding",
    "owner_file_lock", "owner_marker_observation", "owner_custody", "native_job_owner",
)


class Pairs(list):
    """Object fixture retaining duplicates which a Python dict cannot express."""


def put(data, offset, value):
    struct.pack_into("<Q", data, offset, value)


def get(data, offset):
    return struct.unpack_from("<Q", data, offset)[0]


class MetadataArena:
    """Encode the documented JSON arena layout, without launch-policy logic."""
    def __init__(self, workspace, value):
        self.w = workspace
        self.records = []
        self.strings = 65536
        self.numbers = 0
        self.add(value)

    def text(self, value):
        raw = value.encode("utf-8", "surrogatepass")
        start = self.strings
        self.strings += len(raw) + 1
        self.w[ARENA + start:ARENA + start + len(raw)] = raw
        return start, len(raw)

    def add(self, value, key=None):
        index = len(self.records)
        self.records.append(value)
        at = ARENA + 64 + index * 72
        put(self.w, at + 16, NONE)
        if key is not None:
            address, count = self.text(key)
            put(self.w, at + 40, address)
            put(self.w, at + 48, count)
        if value is None:
            kind = 0
        elif value is False:
            kind = 1
        elif value is True:
            kind = 2
        elif type(value) is int:
            kind = 3
            raw = str(value).encode()
            self.w[RAW_JSON + self.numbers:RAW_JSON + self.numbers + len(raw)] = raw
            put(self.w, at + 24, self.numbers)
            put(self.w, at + 32, len(raw))
            self.numbers += len(raw) + 1
        elif isinstance(value, str):
            kind = 4
            address, count = self.text(value)
            put(self.w, at + 24, address)
            put(self.w, at + 32, count)
        else:
            object_value = isinstance(value, (dict, Pairs))
            kind = 6 if object_value else 5
            children = (list(value.items()) if isinstance(value, dict) else list(value)) if object_value else [(None, x) for x in value]
            put(self.w, at + 24, NONE)
            put(self.w, at + 32, len(children))
            previous = None
            for child_key, child_value in children:
                child_index = self.add(child_value, child_key)
                if previous is None:
                    put(self.w, at + 24, child_index)
                else:
                    put(self.w, ARENA + 64 + previous * 72 + 16, child_index)
                previous = child_index
        put(self.w, at, kind)
        return index


def inherited(count):
    assert count >= 2
    return [("PATH", "/usr/bin:/bin"), ("LANG", "C.UTF-8")] + [(f"K{i:03}", f"value-{i}") for i in range(count - 2)]


class LaunchFixture:
    def __init__(self, checked, functions, *, profile=NONE, env=None, inherited_env=(), args=()):
        self.checked, self.functions = checked, functions
        self.state = bytearray(18 << 20)
        self.request = {
            "job_id": "job", "launch_nonce": "a" * 32,
            "request_fingerprint": "b" * 64,
            "hia_terminal_publisher": {name: "c" * 64 for name in ("encoder", "writer", "supervisor")},
            "executable": "/usr/bin/true", "cwd": "/", "allowed_cwd_prefixes": [],
            "timeout_seconds": 3, "nice": 0, "args": list(args),
            **{"hia_" + name: True for name in FLAGS},
        }
        if profile != NONE:
            self.request["hia_environment_profile"] = profile
        if env is not None:
            self.request["env"] = env
        MetadataArena(self.state, self.request)
        for offset, raw in ((16384, b"job"), (16544, b"a" * 32), (16640, b"b" * 64), (16800, b"c" * 192)):
            self.state[offset:offset + len(raw)] = raw
        put(self.state, 328, 3)
        for offset, value in ((24, 9), (160, 12), (168, 10), (176, 11)):
            put(self.state, offset, value)
        self.input = bytearray(24)
        put(self.input, 16, len(inherited_env))
        put(self.state, 336, len(self.input))
        for name, value in inherited_env:
            raw = name.encode() + b"=" + value.encode()
            self.input += struct.pack("<Q", len(raw)) + raw + b"\0"

    def call(self, name, *arguments):
        owners = (_Owner(-1, bytearray(self.input)), _Owner(-2, bytearray(128)), _Owner(-3, self.state))
        values = {
            "request_values": [_View(owners[2], True)],
            "prepare_environment": [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)],
        }
        machine = _Machine(self.checked, 100000000, 32 << 20, None, 128)
        result = machine.invoke(self.functions[name], values[name] + list(arguments))[0]
        if bytes(owners[0].data) != bytes(self.input):
            raise AssertionError("read-only inherited input changed")
        return result

    def admit(self):
        return self.call("request_values")

    def prepare(self):
        if self.admit() != 1:
            return 0
        return self.call("prepare_environment")

    def environment(self):
        result = {}
        for i in range(get(self.state, 240)):
            at = 204800 + i * 24
            start, size, key_size = (get(self.state, at + offset) for offset in (0, 8, 16))
            raw = bytes(self.state[start:start + size])
            result[raw[:key_size]] = raw[key_size + 1:]
        return result


class ExplicitJobEnvironmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = author.policy_source()
        names = [node.name for node in ast.parse(source).body]
        cls.checked = assemble_program(render_assembly(author.document(source, "job_launch_environment_controls")))
        cls.functions = dict(zip(names, cls.checked.as_dict()["functions"]))

    def fixture(self, **kw):
        return LaunchFixture(self.checked, self.functions, **kw)

    def test_original_authority_flags_remain_exact(self):
        self.assertEqual(author.FIELDS[author.FIELDS.index("hia_terminal_supervisor"):], tuple("hia_" + name for name in FLAGS))
        for name in FLAGS:
            fixture = self.fixture(profile=PROFILE, env={})
            fixture.request["hia_" + name] = False
            MetadataArena(fixture.state, fixture.request)
            self.assertEqual(fixture.admit(), 0, name)

    def test_absent_profile_preserves_inheritance_and_override(self):
        fixture = self.fixture(inherited_env=inherited(2), env={"LANG": "request", "A": "value"})
        self.assertEqual(fixture.prepare(), 1)
        self.assertEqual(fixture.environment(), {b"PATH": b"/usr/bin:/bin", b"LANG": b"request", b"A": b"value", b"HEPTA_RUNTIME_JOB_ID": b"job", b"HEPTA_RUNTIME_WORKER_ENTRY_FD": b"10"})

    def test_original_64_and_65_merged_environment_boundary(self):
        for count in (60, 61):
            fixture = self.fixture(inherited_env=inherited(2), env={f"Q{i}": "x" for i in range(count)})
            self.assertEqual(fixture.prepare(), int(count == 60))

    def test_original_inherited_environment_boundary(self):
        for count in (62, 63, 64, 66, 128):
            fixture = self.fixture(inherited_env=inherited(count), env={})
            self.assertEqual(fixture.prepare(), int(count == 62))

    def test_original_engine_scratch_exclusion_is_unchanged(self):
        fixture = self.fixture(inherited_env=inherited(62) + [("HEPTA_RUNTIME_ENGINE_SCRATCH", "ignored")], env={})
        self.assertEqual(fixture.prepare(), 1)
        self.assertEqual(len(fixture.environment()), 64)

    def test_unknown_and_wrong_type_profile_refused_before_environment(self):
        for profile in (None, False, True, 0, 1, "", "inherit", "explicit-request-v2", [], {}):
            with self.subTest(profile=profile):
                self.assertEqual(self.fixture(profile=profile, env={}).admit(), 0)

    def test_explicit_profile_requires_actual_complete_object(self):
        self.assertEqual(self.fixture(profile=PROFILE).admit(), 0)
        for env in ([], "", False, 0):
            self.assertEqual(self.fixture(profile=PROFILE, env=env).admit(), 0)
        self.assertEqual(self.fixture(profile=PROFILE, env={}).prepare(), 1)

    def test_explicit_request_is_independent_of_66_inherited_workload_keys(self):
        fixture = self.fixture(profile=PROFILE, inherited_env=inherited(66), env={"PATH": "", "LANG": "C.UTF-8"})
        self.assertEqual(fixture.prepare(), 1)
        self.assertEqual(fixture.environment(), {b"PATH": b"", b"LANG": b"C.UTF-8", b"HEPTA_RUNTIME_JOB_ID": b"job", b"HEPTA_RUNTIME_WORKER_ENTRY_FD": b"10"})

    def test_explicit_64_and_65_environment_boundary_is_not_raised(self):
        for count in (62, 63):
            fixture = self.fixture(profile=PROFILE, inherited_env=inherited(66), env={f"Q{i}": "x" for i in range(count)})
            self.assertEqual(fixture.prepare(), int(count == 62))

    def test_true_manager_invocation_binds_frame_without_workload_inheritance(self):
        invocation = "0123456789abcdef" * 2
        fixture = self.fixture(profile=PROFILE, inherited_env=inherited(66) + [("INVOCATION_ID", invocation)], env={"LANG": "C"})
        self.assertEqual(fixture.prepare(), 1)
        self.assertEqual(get(fixture.state, FRAME + 176), 32)
        self.assertEqual(bytes(fixture.state[FRAME + 184:FRAME + 216]), invocation.encode())
        self.assertNotIn(b"INVOCATION_ID", fixture.environment())
        self.assertNotIn(b"K000", fixture.environment())

    def test_request_cannot_forge_manager_or_reserved_identity(self):
        for key in ("INVOCATION_ID", "HEPTA_RUNTIME_JOB_ID", "HEPTA_RUNTIME_WORKER_ENTRY_FD", "HEPTA_RUNTIME_ENGINE_SCRATCH"):
            for inherited_env in ([], [("INVOCATION_ID", "a" * 32)]):
                fixture = self.fixture(profile=PROFILE, inherited_env=inherited_env, env={key: "b" * 32})
                self.assertEqual(fixture.prepare(), 0, key)

    def test_malformed_or_duplicate_manager_identity_refused(self):
        for values in (["bad"], ["g" * 32], ["A" * 32], ["a" * 32, "a" * 32], ["", "a" * 32]):
            fixture = self.fixture(profile=PROFILE, inherited_env=[("INVOCATION_ID", x) for x in values], env={})
            self.assertEqual(fixture.prepare(), 0)

    def test_absent_and_empty_manager_identity_remain_explicitly_unbound(self):
        for inherited_env in ([], [("INVOCATION_ID", "")]):
            fixture = self.fixture(profile=PROFILE, inherited_env=inherited_env, env={})
            self.assertEqual(fixture.prepare(), 1)
            self.assertEqual(get(fixture.state, FRAME + 176), 0)

    def test_inherited_reserved_values_do_not_replace_actual_bindings(self):
        fixture = self.fixture(profile=PROFILE, inherited_env=[("HEPTA_RUNTIME_JOB_ID", "fake"), ("HEPTA_RUNTIME_WORKER_ENTRY_FD", "999")], env={})
        self.assertEqual(fixture.prepare(), 1)
        self.assertEqual(fixture.environment(), {b"HEPTA_RUNTIME_JOB_ID": b"job", b"HEPTA_RUNTIME_WORKER_ENTRY_FD": b"10"})

    def test_ambiguous_and_duplicate_explicit_keys_refused(self):
        for env in ({"": "value"}, {"A=B": "value"}, Pairs([("A", "one"), ("A", "two")]), {"NUL": "a\0b"}):
            fixture = self.fixture(profile=PROFILE, env=env)
            self.assertEqual(fixture.prepare(), 0)

    def test_explicit_environment_preserves_exact_unicode_values(self):
        fixture = self.fixture(profile=PROFILE, env={"UNICODE": "值✓", "LANG": "C.UTF-8", "EMPTY": ""})
        self.assertEqual(fixture.prepare(), 1)
        self.assertEqual(fixture.environment()[b"UNICODE"], "值✓".encode())
        self.assertEqual(fixture.environment()[b"EMPTY"], b"")

    def test_original_single_environment_string_bound_remains(self):
        for size in (8190, 8191):
            fixture = self.fixture(profile=PROFILE, env={"K": "v" * size})
            self.assertEqual(fixture.prepare(), int(size == 8190))

    def test_original_argument_count_bound_remains(self):
        for count in (63, 64):
            fixture = self.fixture(profile=PROFILE, env={}, args=["x"] * count)
            self.assertEqual(fixture.prepare(), int(count == 63))


if __name__ == "__main__":
    unittest.main()
