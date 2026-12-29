"""Device objects are portable to inspect. The separate Xcode check only links."""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import platform
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_core_api import build_core, build_profiles
from hepta.hia_ios_arm64_scalar import (
    IOSArm64ScalarRejected, PROFILE, TARGET, emit_ios_arm64_scalar_object,
)
from hepta.hia_program import verify_program
from tools.qualify_hia_macos_arm64_scalar import (
    _fixture_include, fixtures, macho_function, require,
)

BACKEND = "ios-arm64-scalar-object-hosted"


def link_ios_device(directory, workload, texts):
    """Link with the iPhoneOS SDK and re-read every function in the unsigned result."""
    def xcrun(*args):
        return subprocess.run(["/usr/bin/xcrun", "--sdk", "iphoneos", *args],
                              cwd=directory, timeout=45, check=True, text=True,
                              stdout=subprocess.PIPE).stdout.strip()

    # Calling each fixture keeps the public symbol and its precise C signature live.
    caller = directory / "caller.c"
    caller.write_text("""
#include <stdint.h>
#include <stddef.h>
struct target {
    const unsigned char *code, *expected;
    size_t length;
    uint64_t (*call)(const uint64_t *);
};
struct test_case { size_t target; uint64_t arguments[6], expected; };
""" + _fixture_include(workload, texts) + """
int main(void) {
    for (size_t i = 0; i < sizeof cases / sizeof *cases; ++i) {
        const struct test_case *c = &cases[i];
        if (targets[c->target].call(c->arguments) != c->expected) return 1;
    }
    return 0;
}
""")
    xcrun("clang", "-target", "arm64-apple-ios16.0", "-isysroot", xcrun("--show-sdk-path"),
          "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-Wl,-no_adhoc_codesign",
          "-fmodules-cache-path=" + str(directory / "cache"), "caller.c",
          *[item["name"] + ".o" for item in workload], "-o", "probe")
    image = (directory / "probe").read_bytes()
    header = struct.unpack_from("<8I", image)
    require(header[:4] == (0xfeedfacf, 0x0100000c, 0, 2) and header[4] <= 64,
            "expected an arm64 executable")
    cursor, versions = 32, []
    for _ in range(header[4]):
        command, size = struct.unpack_from("<II", image, cursor)
        require(size >= 8 and size % 8 == 0 and cursor + size <= 32 + header[5],
                "complete Mach-O command")
        require(command != 0x1d, "unexpected code signature")
        if command == 0x32:
            require(size >= 24, "complete build version")
            versions.append(struct.unpack_from("<II", image, cursor + 8))
        cursor += size
    require(cursor == 32 + header[5] and versions == [(2, 16 << 16)],
            "expected the iOS 16 device platform")
    for fixture, text in zip(workload, texts, strict=True):
        require(macho_function(image, fixture["name"], len(text)) == text,
                "iOS linker changed function " + fixture["name"])
    return {"sdk": xcrun("--show-sdk-version"), "linked_functions": len(workload),
            "linked_sha256": sha256(image).hexdigest(), "linked_bytes": len(image),
            "device_execution": False, "simulator_execution": False}


class IOSArm64ScalarTests(unittest.TestCase):
    def setUp(self):
        env = {key: value for key, value in os.environ.items()
               if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        self.enterContext(patch.dict(os.environ, env, clear=True))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def test_ios_device_metadata_and_same_text_across_three_arm_profiles(self):
        for item in fixtures():
            with self.subTest(name=item["name"]):
                checked = verify_program(item["document"])
                ios = emit_ios_arm64_scalar_object(checked)
                mac = emit_macos_arm64_scalar_object(checked)
                android = emit_android_arm64_scalar_object(checked)
                self.assertEqual((ios.target, ios.profile), (TARGET, PROFILE))
                self.assertEqual(ios.text_bytes, android.text_bytes)
                self.assertEqual(ios.text_bytes, mac.text_bytes)
                command = struct.pack("<6I", 0x32, 24, 2, 16 << 16, 0, 0)
                self.assertEqual(ios.object_bytes,
                                 mac.object_bytes[:184] + command + mac.object_bytes[208:])
                self.assertEqual(macho_function(ios.object_bytes, item["name"], len(ios.text_bytes)),
                                 ios.text_bytes)

    def test_profile_selection_and_publication(self):
        item = fixtures()[0]
        path = self.root / "device.o"
        self.assertIs(build_profiles()[BACKEND]["mcp_producer_available"], False)
        report = build_core(item["document"], path, backend=BACKEND, target=TARGET)
        self.assertEqual(report["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
        self.assertEqual((report["profile"], report["target"]), (PROFILE, TARGET))
        for key in ("simulator", "app_delivery_qualified", "mcp_producer_available",
                    "native_execution_established", "self_hosted", "backend_refinement_proved"):
            self.assertIs(report[key], False)
        with self.assertRaises(IOSArm64ScalarRejected):
            build_core(item["document"], path, backend=BACKEND, target=TARGET)
        self.assertEqual(report["artifact_sha256"], sha256(path.read_bytes()).hexdigest())

    def test_partial_profile_and_wrong_apple_selection_refuse(self):
        item = fixtures()[0]["document"]
        checked = verify_program(item)
        for target in ("arm64-apple-macos13", "arm64-apple-ios16.0-simulator",
                       "arm64e-apple-ios16.0", "aarch64-linux-android"):
            with self.subTest(target=target), self.assertRaises(IOSArm64ScalarRejected):
                emit_ios_arm64_scalar_object(checked, target=target)
        with self.assertRaises(IOSArm64ScalarRejected):
            emit_ios_arm64_scalar_object(verify_program({**item, "schema": "hepta.hia.program.v9"}))
        with (patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": "/unused"}),
                self.assertRaisesRegex(IOSArm64ScalarRejected, "native helper selections")):
            build_core(None, self.root / "unused.o", backend=BACKEND, target=TARGET)
        self.assertEqual(list(self.root.iterdir()), [])

    @unittest.skipUnless(platform.system() == "Darwin", "requires Xcode with iPhoneOS SDK")
    def test_xcode_device_link_and_final_function_bytes(self):
        items = fixtures()
        texts = []
        for item in items:
            path = self.root / (item["name"] + ".o")
            build_core(item["document"], path, backend=BACKEND, target=TARGET)
            texts.append(emit_ios_arm64_scalar_object(verify_program(item["document"])).text_bytes)
        report = link_ios_device(self.root, items, texts)
        self.assertEqual(report["linked_functions"], 11)
        self.assertFalse(report["device_execution"])


if __name__ == "__main__":
    unittest.main()
