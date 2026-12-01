"""Author the wheel owner's private native dispatcher and writer recipe.

The normal release builds the coordinator before this recipe runs. At wheel
construction time the recipe consumes the already admitted ordinary product
registry and executes the original HIA compiler, pin/layout and codec owners.
This recipe never constructs an ordinary release or consumes a prior wheel.
"""
from pathlib import Path
import argparse
import struct

from tools import build_hia_core_edit as core
from tools.generate_hia_release_core_recipe import CoreRecipe


ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = "examples/hia_bootstrap/native_wheel_build.hiastd"
FRAME_POLICY = "native_wheel_frames.hepta"
WRITER_POLICY = "examples/hia_bootstrap/native_wheel_collection.hepta"
WRITER_PACKER = "examples/hia_bootstrap/native_wheel_collection_packer.hepta"


class WheelRecipe(CoreRecipe):
    def checked_pair(self, operation, first, second):
        owner = self.policy(FRAME_POLICY, "source_build_packer.hepta")
        frame = self.concat(self.literal(struct.pack("<8sQ", b"HIAWFR01", operation)),
                            self.length(first), self.length(second), first, second)
        return self.run(owner, frame)

    def build(self):
        # This is a real source-seed reconstruction; comparing the seed's own
        # ELF header or a previously stored boolean is not this gate.
        seed = self.import_product("hia-source-build")
        current = self.import_product("selfhost.image.bin")
        selfhost = self.source("examples/hia_bootstrap/selfhost.hepta")
        rebuilt = self.run(seed, selfhost, operation=4)
        self.node(8, (rebuilt, current))

        self.compile_paths((core.RELEASE_DEFLATE, core.ARGUMENT_PAYLOAD, core.PACKER))
        self.codec_builder = self.policy("source_core_codec.hepta", "core_edit/source_codec_packer.hepta")
        roles = {name: self.import_product(name) for name in sorted(core.DISPATCH_ROLES)}
        pin_owner = self.policy("source_core_pin.hepta", "source_build_packer.hepta")
        ordinary_sources = {
            core.DISPATCH: self.bound_source(pin_owner, 1, self.source(core.DISPATCH), roles),
            core.SELFHOST_ENTRY: self.bound_source(pin_owner, 2, self.source(core.SELFHOST_ENTRY), {
                "hia-selfhost-component": self.import_product("hia-selfhost-component")}),
        }
        ordinary = self.static_products(("dispatch",), source_overrides=ordinary_sources)["hia"]
        self.node(8, (ordinary, self.import_product("hia")))

        layout = self.policy("source_wheel_layout.hepta", "source_build_packer.hepta")
        wheel_sources = {}
        for mode, path in enumerate((core.DISPATCH, core.SELFHOST_ENTRY), 1):
            request = self.concat(self.literal(struct.pack("<8sQ", b"HIAWPER1", mode)),
                                  ordinary_sources[path])
            transformed = self.run(layout, request)
            wheel_sources[path] = self.checked_pair(1, ordinary_sources[path], transformed)
        wheel = self.static_products(("dispatch",), source_overrides=wheel_sources)["hia"]
        wheel = self.checked_pair(2, ordinary, wheel)

        # The generic source-kit 'pack' operation calls this HIA packer as its
        # application owner. No host ctypes/linker participates at runtime.
        self.compile_paths((WRITER_POLICY, WRITER_PACKER))
        policy = self.compiled[WRITER_POLICY]
        frames = self.policy(FRAME_POLICY, "source_build_packer.hepta")
        request = self.concat(self.literal(struct.pack("<8sQ", b"HIAWFR01", 3)),
                              self.length(policy), self.q(0), policy)
        request = self.run(frames, request)
        packer = self.policy("native_wheel_writer_driver.hepta", "native_wheel_collection_packer.hepta")
        writer = self.run(packer, request, operation=3)
        writer = self.checked_pair(4, policy, writer)

        # These are private outputs of the wheel owner's fresh staging area.
        # The public collection catalog is not changed by this private graph.
        for name, value in (("hia-ordinary-rebuilt", ordinary), ("hia-wheel", wheel),
                            ("hia-wheel-pack-set", writer)):
            self.publish(name, value)
        return self.binary()


def build_recipe():
    recipe = WheelRecipe()
    result = recipe.build()
    if not (0 < len(recipe.nodes) <= 8192 and recipe.next_handle <= 2049):
        raise ValueError("native wheel recipe exceeds the existing bounded DAG domain")
    if recipe.published != ["hia-ordinary-rebuilt", "hia-wheel", "hia-wheel-pack-set"]:
        raise ValueError("native wheel private publications changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / SOURCE_PATH
    expected = build_recipe()
    if args.check:
        if path.read_bytes() != expected:
            raise ValueError("native wheel private recipe is stale")
    else:
        path.write_bytes(expected)
    print(SOURCE_PATH, len(expected))


if __name__ == "__main__":
    main()
