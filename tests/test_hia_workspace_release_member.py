"""Workspace JSON is an admitted ordinary release member, not an external tool."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "examples/hia_bootstrap/source_filter_member.hepta"
TABLE = ROOT / "examples/hia_bootstrap/release_member_sources.tsv"
ROW = (b"hia-workspace-json\tcore_workspace_json_packer.hepta\t"
       b"hia-workspace-json.hepta=core_workspace_json.hepta\n")
PRIOR_TABLE_SHA256 = "5d6bb742affa9b24599234d7d78c7737110448ca5d3d1d96c6111d0c60746521"
PRIOR_POLICY_SHA256 = "14bfd83f88f26550fa66f67ef9be961bf7fa7e1d81b73e3a433d1bce69ca42ae"
MAGIC = int.from_bytes(b"HIAWJS01", "little")
SOURCE_PATHS = ("examples/hia_bootstrap/core_workspace_json.hepta",
                "examples/hia_bootstrap/core_workspace_json_packer.hepta",
                "examples/hia_bootstrap/source_filter_member.hepta",
                "examples/hia_bootstrap/release_member_sources.tsv")


def role_observation(name, module):
    """Execute actual whole-policy HIA in the independent VM before any seed."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import execute_program
    source = ("hia-asm.v1 hepta.hia.program.v8 " + module + "\n").encode()
    raw = name.encode() + source
    lines = [
        "fn observe_workspace_member() -> (u64,u64) effects(alloc,read,write,trap) entry(entry)",
        "block entry()",
        f'  size:usize = const() {{"value":{len(raw)}}}',
        "  owned:buffer = buffer.new(size)",
        "  writable:mutbuf = borrow.mut(owned)",
    ]
    for index, value in enumerate(raw):
        lines.extend((f'  index{index}:usize = const() {{"value":{index}}}',
                      f'  byte{index}:u8 = const() {{"value":{value}}}',
                      f"  _ = buffer.store(writable,index{index},byte{index})"))
    lines.extend((
        "  _ = loan.end(writable)",
        "  readable:readbuf = borrow.read(owned)",
        '  zero:u64 = const() {"value":0}',
        f'  name_size:u64 = const() {{"value":{len(name.encode())}}}',
        f'  source_size:u64 = const() {{"value":{len(source)}}}',
        '  selected:u64 = call(readable,zero,name_size,name_size,source_size) {"function":"member_role"}',
        '  companions:u64 = call(selected) {"function":"companions"}',
        "  _ = loan.end(readable)", "  _ = owner.drop(owned)", "  ret(selected,companions)", "end",
    ))
    header, body = POLICY.read_text().split("\n", 1)
    program = assemble_program(header + "\n" + "\n".join(lines) + "\n" + body)
    result = execute_program(program, "observe_workspace_member", [], max_steps=1_000_000)
    if result["status"] != "returned":
        raise AssertionError(result)
    if result["resources"]["live_owners"] or result["resources"]["live_local_loans"]:
        raise AssertionError("role observation leaked a VM resource")
    return tuple(result["values"])


class WorkspaceReleaseSourceTests(unittest.TestCase):
    def test_recipe_addition_preserves_every_prior_member_and_source_authority(self):
        raw = TABLE.read_bytes()
        self.assertEqual(raw.splitlines()[0], b"members\t205")
        rows = raw.splitlines(keepends=True)[1:]
        self.assertEqual(len(rows), 205)
        self.assertEqual(sum(row == ROW for row in rows), 1)
        self.assertEqual(len({row.split(b"\t")[0] for row in rows}), len(rows))
        previous = b"members\t204\n" + b"".join(row for row in rows if row != ROW)
        self.assertEqual(sha256(previous).hexdigest(), PRIOR_TABLE_SHA256)
        authority = json.loads((ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())
        self.assertEqual(authority["schema"], "hepta.hia.native-source-authority.v1")
        self.assertTrue(set(SOURCE_PATHS) <= set(authority["paths"]))
        self.assertLessEqual(len(rows), 256)

    def test_existing_policy_bytes_are_retained_outside_the_new_exact_role(self):
        raw = POLICY.read_text()
        start = raw.index("block workspace_json(workspace_input:")
        stop = raw.index("block unknown(unknown_input:", start)
        retained = raw[:start] + raw[stop:]
        old = "  branch rel_name_match28 rel_match28(rel_src28,rel_pos28,rel_z28) unknown(rel_src28)\n"
        new = ("  branch rel_name_match28 rel_match28(rel_src28,rel_pos28,rel_z28) "
               "workspace_json(rel_src28,rel_name28,rel_n28,rel_pos28,rel_z28)\n")
        self.assertEqual(retained.count(new), 1)
        retained = retained.replace(new, old)
        self.assertEqual(sha256(retained.encode()).hexdigest(), PRIOR_POLICY_SHA256)

    def test_actual_HIA_role_admits_only_exact_name_and_module_before_seed(self):
        self.assertEqual(role_observation("hia-workspace-json.hepta", "core_workspace_json"), (MAGIC, 0))
        for name, module in (
            ("hia-workspace-json2.hepta", "core_workspace_json"),
            ("hia-workspace-json.hepta", "core_workspace_json_other"),
            ("hia-workspace-json.hepta", "worker_prepare"),
            ("hia-workspace-json", "core_workspace_json"),
        ):
            with self.subTest(name=name, module=module):
                self.assertEqual(role_observation(name, module), (0, 0))

    def test_actual_existing_workspace_compile_and_unknown_roles_keep_their_protocol(self):
        self.assertEqual(role_observation("hia-workspace-compile.hepta", "core_workspace_json"),
                         (196616, 1447697))
        self.assertEqual(role_observation("missing.hepta", "core_workspace_json"), (0, 0))


if __name__ == "__main__":
    unittest.main()
