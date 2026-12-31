"""Serialize the native HIASET01 release construction family.

Python authors topology and immutable adapter commitments. The product DAG
captures every source, compiles it twice through the admitted native compiler,
constructs all four executables through HIA packers, compares their complete
ELF bytes, recaptures source inputs, and publishes the complete family.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from tools.generate_hia_native_controller_release import ControllerRecipe, FILTER_POLICY
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + "release_stage_collection.hiastd"
SPECS = (
    ("hia-release-set",
     "release_collection_install_packer.hepta", b"HIAINS01",
     ("release_collection_install_policy.hepta", "sha256_stream.hepta"),
     "tools/hia_release_collection_install_syscalls.S",
     (("policy_initial_hole", 0), ("policy_hole", 0), ("sha_hole", 1))),
    ("hia-directory-release-set",
     "release_collection_directory_packer.hepta", b"HIAINS01",
     ("release_collection_directory_policy.hepta", "sha256_stream.hepta"),
     "tools/hia_release_collection_directory_syscalls.S",
     (("policy_initial_hole", 0), ("policy_hole", 0), ("sha_hole", 1))),
    ("hia-release-set-finalize",
     "release_finalize_packer.hepta", b"HIAFINK1",
     ("release_collection_finalize.hepta", "sha256_stream.hepta"),
     "tools/hia_release_finalize_syscalls.S",
     (("policy_hole", 0), ("sha_hole", 1))),
    ("hia-subprocess-set",
     "subprocess_packer.hepta", b"HIASUPK1",
     ("subprocess_collection.hepta",),
     "tools/hia_subprocess_syscalls.S",
     (("subprocess_policy_call_hole", 0),)),
)
OUTPUTS = tuple(row[0] for row in SPECS)
# SPECS retains the original component slot names.  The collection family
# binds its SHA slot to the existing cold source; the global stream source and
# every other release family keep their original identities.
SOURCE_BINDINGS = {
    PROGRAMS + "sha256_stream.hepta": PROGRAMS + "cold_sha256_stream.hepta",
}


def component_source(slot):
    name = PROGRAMS + slot
    return SOURCE_BINDINGS.get(name, name)


COMPILED = tuple(sorted({
    PROGRAMS + FILTER_POLICY, PROGRAMS + "native_filter_packer.hepta",
    PROGRAMS + "selfhost.hepta",
    *(PROGRAMS + row[1] for row in SPECS),
    *(component_source(path) for row in SPECS for path in row[3]),
}))
SOURCES = tuple(sorted(set(COMPILED) | {row[4] for row in SPECS}))


def template(root, path, calls):
    """Capture a mechanical adapter while developing the HIA byte comparison."""
    source = root / path
    before = source.read_bytes()
    with tempfile.TemporaryDirectory(prefix="hia-collection-template-") as temporary:
        directory = Path(temporary)
        captured = directory / "captured.S"
        captured.write_bytes(before)
        obj, raw = directory / "adapter.o", directory / "adapter.bin"
        subprocess.run(["as", "--64", str(captured), "-o", str(obj)],
                       check=True, capture_output=True, timeout=30)
        subprocess.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(raw)],
                       check=True, capture_output=True, timeout=30)
        symbols = {name: int(address, 16) for address, _, name in
                   (line.split() for line in subprocess.check_output(
                       ["nm", "-n", str(obj)], text=True, timeout=30).splitlines())}
        if symbols.get("_start") != 0 or "R_X86_64" in subprocess.check_output(
                ["objdump", "-r", str(obj)], text=True, timeout=30):
            raise ValueError("collection adapter has unresolved relocations")
        code = raw.read_bytes()
    if source.read_bytes() != before:
        raise ValueError("collection adapter changed during authoring")
    header = (b"\x7fELF\x02\x01\x01" + bytes(9)
              + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000b0, 64, 0, 0,
                            64, 56, 2, 0, 0, 0)
              + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
              + struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    prefix = header + code
    offsets = {name: 176 + symbols[name] for name, _ in calls}
    if len(offsets) != len(calls) or len(set(offsets.values())) != len(offsets):
        raise ValueError("collection adapter call labels overlap")
    return prefix, offsets, sha256(before).digest()


class CollectionRecipe(ControllerRecipe):
    def replaced_prefix(self, prefix, replacements):
        cursor, parts = 0, []
        for at, (size, value) in sorted(replacements.items()):
            if type(at) is not int or type(size) is not int or at < cursor or size <= 0 or at + size > len(prefix):
                raise ValueError("collection ELF patch overlaps or escapes its prefix")
            if at > cursor:
                parts.append(self.literal(prefix[cursor:at]))
            self.node(8, (self.length(value), self.q(size)))
            parts.append(value)
            cursor = at + size
        parts.append(self.literal(prefix[cursor:]))
        return self.concat(*parts)

    def expected_elf(self, prefix, offsets, calls, parts):
        if prefix[96:112] != bytes(16):
            raise ValueError("collection ELF extent placeholders changed")
        extent = self.length(self.concat(self.literal(prefix), *parts))
        replacements = {96: (8, extent), 104: (8, extent)}
        for name, target in calls:
            at = offsets[name]
            if not 176 < at < len(prefix) - 4 or prefix[at - 1] != 0xe8:
                raise ValueError("collection adapter call site changed")
            if not 0 <= target < len(parts):
                raise ValueError("collection adapter image target is outside the kit")
            distance = self.length(self.concat(self.literal(prefix[at + 4:]),
                                               *parts[:target]))
            replacements[at] = (4, self.node(15, (distance, 0, 4)))
        return self.concat(self.replaced_prefix(prefix, replacements), *parts)

    def build_collection(self, root):
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        for name in SOURCES:
            self.source(name)
        self.compile_exact(COMPILED)
        self.small_builder = self.checked_kit("native_filter_packer.hepta")
        products = {}
        for name, packer, magic, sources, adapter, calls in SPECS:
            prefix, offsets, adapter_pin = template(root, adapter, calls)
            self.node(9, (self.source_views[adapter],), adapter_pin)
            native_packer = self.native_filter(self.compiled[PROGRAMS + packer], wide=False)
            parts = tuple(self.compiled[component_source(path)] for path in sources)
            wire = self.concat(self.literal(magic),
                               *(self.length(part) for part in parts), *parts)
            actual = self.run(native_packer, wire, 0)
            expected = self.expected_elf(prefix, offsets, calls, parts)
            self.node(8, (actual, expected))
            products[name] = actual
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError("collection source changed during authoring")
        for name in OUTPUTS:
            self.publish(name, products[name])
        if tuple(self.published) != OUTPUTS:
            raise ValueError("collection publication order differs")
        if len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError("collection recipe exceeds the original DAG bounds")
        return self


def build_recipe(root=ROOT):
    return CollectionRecipe().build_collection(Path(root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    recipe = build_recipe(root)
    raw = recipe.binary()
    target = root / RECIPE
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit("collection release DAG differs")
    else:
        target.write_bytes(raw)
    print(json.dumps({"recipe": RECIPE, "bytes": len(raw),
                      "sha256": sha256(raw).hexdigest(), "nodes": len(recipe.nodes),
                      "handles": recipe.next_handle - 1,
                      "publications": recipe.published, "sources": SOURCES}, sort_keys=True))


if __name__ == "__main__":
    main()
