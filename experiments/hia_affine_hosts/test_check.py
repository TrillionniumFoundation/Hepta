"""Offline controls for the fixed affine test corpus and target dispatch."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from . import check_host as probe

class AffineHostTests(unittest.TestCase):
    def test_recompute_every_word_and_match_all_retained_streams(self):
        rows = json.loads(Path(__file__).with_name("observed.json").read_bytes())["observations"]
        data = bytearray()
        output = bytearray()
        for x, gain, bias in probe.cases():
            data.extend(b"".join(word.to_bytes(4, "little") for word in (x, gain, bias)))
            output.extend(((x*gain+bias-1) & 0xffffffff).to_bytes(4, "little"))
        self.assertEqual(len(output), 66265*4)
        self.assertEqual(len(rows), 7)
        self.assertEqual({x["target"] for x in rows}, {x[0] for x in probe.TARGETS.values()})
        targets = dict(probe.TARGETS.values())
        for row in rows:
            self.assertEqual(row["core_sha256"], probe.CORE_SHA256)
            self.assertEqual(row["source_sha256"], probe.SOURCE_SHA256)
            self.assertEqual(row["object_sha256"], targets[row["target"]])
            self.assertEqual(row["matched"], len(output)//4)
            self.assertEqual(row["caller_sha256"], probe.digest(probe.CALLER))
            self.assertEqual(row["input_sha256"], probe.digest(data))
            self.assertEqual(row["output_sha256"], probe.digest(output))
            self.assertIs(row["release_qualified"], False)

    def test_reject_unsupported_targets(self):
        for system, arch, libc, version in (
                ("Linux", "x86_64", "musl", ""), ("Linux", "arm64", "glibc", ""),
                ("Darwin", "arm64", "", "12.6"), ("Darwin", "x86_64", "", "14.0"),
                ("Android", "aarch64", "", "")):
            with self.subTest(system=system, arch=arch), patch.object(probe, "platform") as p:
                p.system.return_value, p.machine.return_value = system, arch
                p.libc_ver.return_value, p.mac_ver.return_value = (libc,), (version,)
                with self.assertRaises(ValueError):
                    probe.select()

    def test_reject_before_linking(self):
        for target in probe.TARGETS.values():
            with patch.object(probe, "select", return_value=target), patch.object(probe.subprocess, "run") as run:
                with self.assertRaisesRegex(ValueError, "wrong object bytes"):
                    probe.check(b"wrong")
                run.assert_not_called()
