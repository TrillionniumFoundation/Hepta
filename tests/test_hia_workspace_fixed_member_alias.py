"""Actual initial-member custody for the installed workspace executable.

The release source member is imported from the fixed 32-byte product table.
It is not a publication in the dynamic 160-byte registry. These controls keep
both tables distinct and retain the existing independent full-state VM.
"""
import unittest

from tests.hia_worker_release_alias_controls import (
    ARGS, HANDLE, PAYLOAD, RETAINED, expected_alias, fixture, put, registry, vm, word,
)


NAME = "hia-workspace-compile"
FD = 105
SIZE = 1549608
FIXED_COUNT = 104
FIXED_TABLE = 294912
NAME_POOL = 360000


def fixed_registry(state, rows):
    put(state, FIXED_COUNT, len(rows))
    for index, (name, fd, size) in enumerate(rows):
        raw = name.encode("ascii")
        row = FIXED_TABLE + index * 32
        name_at = NAME_POOL + index * 128
        put(state, row, fd)
        put(state, row + 8, size)
        put(state, row + 16, name_at)
        put(state, row + 24, len(raw))
        state[name_at:name_at + len(raw)] = raw


def workspace_fixed_fixture():
    state = fixture()
    raw = (NAME + "\0" + NAME).encode("ascii")
    state[PAYLOAD:PAYLOAD + len(raw)] = raw
    put(state, 1500080, len(raw))
    put(state, 1500088, PAYLOAD + len(raw))
    put(state, HANDLE, FD)
    put(state, HANDLE + 16, SIZE)
    registry(state, RETAINED)
    fixed_registry(state, ((NAME, FD, SIZE),))
    return state


def workspace_expected_alias(state):
    result = bytearray(state)
    name = NAME.encode("ascii")
    logical = b"@mcp-file/" + name
    result[1820400:1820400 + len(name) + 1] = name + b"\0"
    put(result, 1820032, 0)
    put(result, 1820040, len(name))
    result[1821000:1821000 + len(logical)] = logical
    put(result, 1500072, 1821000)
    put(result, 1500080, len(logical))
    return bytes(result)


def workspace_alias_cases():
    """Named independent decisions also consumed by actual native replay."""
    yield "initial-fixed-member", workspace_fixed_fixture(), True
    state = workspace_fixed_fixture()
    fixed_registry(state, tuple(("unrelated-" + str(i), 200 + i, 512) for i in range(255))
                   + ((NAME, FD, SIZE),))
    yield "original-fixed-table-capacity-256", state, True
    state = workspace_fixed_fixture()
    fixed_registry(state, (("unrelated-member", 200, 512),))
    registry(state, (*RETAINED, (NAME, FD, SIZE)))
    yield "distinct-fixed-and-dynamic-names", state, True

    for label, change in (
        ("fixed-member-missing", lambda s: put(s, FIXED_COUNT, 0)),
        ("fixed-count-over-limit", lambda s: put(s, FIXED_COUNT, 257)),
        ("fixed-count-u64-overflow", lambda s: put(s, FIXED_COUNT, (1 << 64) - 1)),
        ("fixed-name-short", lambda s: put(s, FIXED_TABLE + 24, len(NAME) - 1)),
        ("fixed-name-long", lambda s: put(s, FIXED_TABLE + 24, len(NAME) + 1)),
        ("fixed-name-changed", lambda s: s.__setitem__(NAME_POOL, ord("X"))),
        ("fixed-descriptor-differs", lambda s: put(s, FIXED_TABLE, FD + 1)),
        ("fixed-size-differs", lambda s: put(s, FIXED_TABLE + 8, SIZE - 1)),
        ("selected-view-offset", lambda s: put(s, HANDLE + 8, 1)),
        ("selected-view-short", lambda s: put(s, HANDLE + 16, SIZE - 1)),
        ("missing-digest", lambda s: put(s, ARGS + 16, 0)),
        ("writable-destination", lambda s: put(s, ARGS + 8, 0o700)),
        ("duplicate-fixed-source", lambda s: fixed_registry(s, ((NAME, FD, SIZE), (NAME, FD, SIZE)))),
        ("same-source-both-tables", lambda s: registry(s, (*RETAINED, (NAME, FD, SIZE)))),
        ("different-source-both-tables", lambda s: registry(s, (*RETAINED, (NAME, FD + 1, SIZE)))),
        ("duplicate-logical-destination", lambda s: registry(s, (*RETAINED,
            ("@mcp-file/" + NAME, FD + 1, SIZE)))),
    ):
        state = workspace_fixed_fixture()
        change(state)
        yield label, state, False


class WorkspaceFixedMemberAliasTests(unittest.TestCase):
    def test_existing_import_resolves_the_original_fixed_member(self):
        state = workspace_fixed_fixture()
        name = NAME.encode("ascii")
        state[PAYLOAD:PAYLOAD + len(name)] = name
        put(state, 1500080, len(name))
        code, output, after = vm("dag_import", state)
        self.assertEqual((code, output, word(after, 144), word(after, 152)),
                         (1, bytes(128), FD, SIZE))
        self.assertEqual(after[FIXED_TABLE:FIXED_TABLE + 32], state[FIXED_TABLE:FIXED_TABLE + 32])
        self.assertEqual(after[1600000:1600000 + 4 * 160], state[1600000:1600000 + 4 * 160])

    def test_fixed_member_alias_and_all_refusals_match_complete_independent_state(self):
        for label, state, admitted in workspace_alias_cases():
            with self.subTest(case=label):
                expected = workspace_expected_alias(state) if admitted else bytes(state)
                self.assertEqual(vm("worker_release_alias", state), (int(admitted), bytes(128), expected))

    def test_all_original_dynamic_mcp_aliases_keep_their_complete_results(self):
        for index in range(4):
            state = fixture(index)
            with self.subTest(index=index):
                self.assertEqual(vm("worker_release_alias", state),
                                 (1, bytes(128), expected_alias(state, index)))

    def test_complete_installer_enters_extraction_only_for_unique_custody(self):
        for label, state, admitted in workspace_alias_cases():
            with self.subTest(case=label):
                code, output, after = vm("stage", state)
                self.assertEqual(code, 1)
                if admitted:
                    self.assertEqual((word(output, 0), word(after, 0)), (319, 1400))
                    self.assertEqual((word(after, 1072), word(after, 1184), word(after, 1080)),
                                     (FD, 0, SIZE))
                else:
                    self.assertEqual((word(output, 0), word(output, 8), word(after, 0)),
                                     (60, 65, 99999))


if __name__ == "__main__":
    unittest.main()
