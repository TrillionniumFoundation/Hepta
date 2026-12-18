"""Source and physical-data controls; fixtures never execute native code."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_store_v95_compiler as profile


class StoreV95CompilerTests(unittest.TestCase):
    def stage(self, root):
        source, image = b"complete inert source fixture", b"inert image fixture"
        previous = root / "previous.bin"
        previous.write_bytes(b"not executable")
        captured = profile.selection.capture_file(previous, 1024)
        request = {"format": "flat-x86-64", "image": str(previous),
                   "image_sha256": profile.digest(captured.raw), "source": str(root / "G0.input.bin"),
                   "source_sha256": profile.digest(source), "capacity": profile.CAPACITY,
                   "workspace_size": profile.CAPACITY, "workspace_fill": 0,
                   "output": str(root / "G0.output.bin")}
        output = image + b"\xa5" * (profile.CAPACITY - len(image))
        child = {"status": "returned", "abi_status": 0, "core_u32": len(image),
                 "result_u64": len(image), "return_encoding": "zero-extended-u32",
                 "source_unchanged": True, "forbidden_compiler_modules_loaded": [],
                 "limits": profile.LIMITS, "source_sha256": profile.digest(source),
                 "image_sha256": profile.digest(captured.raw), "output_sha256": profile.digest(output)}
        receipt = {**child, "case": "G0", "input_sha256": profile.digest(source),
                   "input_bytes": len(source), "artifact_sha256": profile.digest(captured.raw),
                   "format": "flat-x86-64", "runner_sha256": "1" * 64, "wall_elapsed_ns": 1,
                   "produced_image": str(root / "G0.image.bin"), "produced_bytes": len(image),
                   "produced_sha256": profile.digest(image)}
        data = {".input.bin": source, ".output.bin": output, ".image.bin": image,
                ".request.json": profile.canonical(request), ".receipt.json": profile.canonical(receipt),
                ".stdout.log": profile.canonical(child), ".stderr.log": b""}
        for suffix, raw in data.items():
            (root / ("G0" + suffix)).write_bytes(raw)
        return captured, source

    def read_stage(self, root, predecessor, source):
        return profile._stage(root, 0, predecessor, source, "1" * 64)

    def test_complete_historical_git_source_and_core(self):
        from hepta.hia_agent_assembly import assemble_program
        raw = (profile.ROOT / profile.SOURCE).read_bytes()
        self.assertEqual(profile.source_identity(raw)["git_blob"], profile.SOURCE_BLOB)
        value = assemble_program(raw).as_dict()
        self.assertEqual({"functions": len(value["functions"]),
                          "blocks": sum(len(f["blocks"]) for f in value["functions"]),
                          "operations": sum(len(b["ops"]) for f in value["functions"] for b in f["blocks"])},
                         profile.STRUCTURE)

    def test_complete_historical_source_change_rejected(self):
        raw = bytearray((profile.ROOT / profile.SOURCE).read_bytes())
        raw[-2] ^= 1
        with self.assertRaisesRegex(ValueError, "complete historical"):
            profile.source_identity(bytes(raw))

    def test_unqualified_input_refused_before_output_or_native_call(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold, output = root / "compiler", root / "cold", root / "output"
            compiler.write_bytes(b"inert compiler fixture")
            cold.write_text("{}")
            with patch("subprocess.run", side_effect=AssertionError("refusal reached a process")):
                with self.assertRaises(ValueError):
                    profile.build(output, compiler, cold)
            self.assertFalse(output.exists())

    def test_all_four_generations_required(self):
        raw = (profile.ROOT / profile.SOURCE).read_bytes()
        fixed = {"bytes": profile.SUCCESSOR_BYTES, "sha256": profile.SUCCESSOR_SHA256}
        rows = [{"generation": i, "image": fixed} for i in range(4)]
        for changed in (rows[1:], rows[:-1], [rows[0], rows[2], rows[1], rows[3]]):
            with self.subTest(rows=changed), self.assertRaisesRegex(ValueError, "four actual"):
                profile._record({}, {"compiler.image.bin": b"inert"}, b"{}", raw, changed)

    def test_unequal_successor_refused(self):
        raw = (profile.ROOT / profile.SOURCE).read_bytes()
        fixed = {"bytes": profile.SUCCESSOR_BYTES, "sha256": profile.SUCCESSOR_SHA256}
        rows = [{"generation": i, "image": fixed} for i in range(4)]
        rows[2] = {"generation": 2, "image": {**fixed, "sha256": "0" * 64}}
        with self.assertRaisesRegex(ValueError, "three genuine"):
            profile._record({}, {"compiler.image.bin": b"inert"}, b"{}", raw, rows)

    def test_complete_inert_stage_readback(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            predecessor, source = self.stage(root)
            row, image, captures = self.read_stage(root, predecessor, source)
            self.assertEqual(image.raw, b"inert image fixture")
            self.assertEqual(len(captures), 7)
            self.assertEqual(set(row["members"]), {"G0" + suffix for suffix in profile.SUFFIXES})

    def test_changed_raw_input_prefix_and_tail_are_refused(self):
        for suffix, offset in ((".input.bin", 0), (".output.bin", 0), (".output.bin", -1)):
            with self.subTest(suffix=suffix, offset=offset), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                predecessor, source = self.stage(root)
                path = root / ("G0" + suffix)
                raw = bytearray(path.read_bytes()); raw[offset] ^= 1; path.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "receipt or output"):
                    self.read_stage(root, predecessor, source)

    def test_receipt_cannot_replace_original_child_stdout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            predecessor, source = self.stage(root)
            path = root / "G0.receipt.json"
            value = json.loads(path.read_bytes()); value["source_unchanged"] = False
            path.write_bytes(profile.canonical(value))
            with self.assertRaisesRegex(ValueError, "receipt or output"):
                self.read_stage(root, predecessor, source)

    def test_boolean_success_status_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            predecessor, source = self.stage(root)
            for name in ("G0.stdout.log", "G0.receipt.json"):
                path = root / name; value = json.loads(path.read_bytes()); value["abi_status"] = False
                path.write_bytes(profile.canonical(value))
            with self.assertRaisesRegex(ValueError, "receipt or output"):
                self.read_stage(root, predecessor, source)

    def test_substituted_predecessor_request_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            predecessor, source = self.stage(root)
            path = root / "G0.request.json"; value = json.loads(path.read_bytes())
            value["image"] = str(root / "different.bin"); path.write_bytes(profile.canonical(value))
            with self.assertRaisesRegex(ValueError, "actual predecessor"):
                self.read_stage(root, predecessor, source)

    def test_missing_full_output_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            predecessor, source = self.stage(root)
            (root / "G0.output.bin").unlink()
            with self.assertRaises((OSError, ValueError)):
                self.read_stage(root, predecessor, source)

    def test_full_output_symlink_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            predecessor, source = self.stage(root)
            path = root / "G0.output.bin"; alternate = root / "other.output"
            path.rename(alternate); path.symlink_to(alternate)
            with self.assertRaises((OSError, ValueError)):
                self.read_stage(root, predecessor, source)

    def test_same_bytes_replaced_inode_refused_at_terminal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            predecessor, source = self.stage(root)
            _, _, captures = self.read_stage(root, predecessor, source)
            path = root / "G0.output.bin"; alternate = root / "replacement"
            alternate.write_bytes(path.read_bytes()); alternate.replace(path)
            with self.assertRaisesRegex(ValueError, "retained file changed"):
                for item in captures:
                    item.recheck()

    def test_added_product_rejected_by_closed_domain(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); (root / "cold").mkdir()
            for name in profile.cold_chain_inputs.FILES:
                (root / "cold" / name).write_bytes(b"inert")
            for name in ("cold-inputs.json", "historical-source.hepta", "build.json"):
                (root / name).write_bytes(b"inert")
            for generation in range(4):
                for suffix in profile.SUFFIXES:
                    (root / ("G" + str(generation) + suffix)).write_bytes(b"inert")
            profile._domain(root, True)
            (root / "extra.bin").write_bytes(b"inert")
            with self.assertRaisesRegex(ValueError, "closed four-generation"):
                profile._domain(root, True)


if __name__ == "__main__":
    unittest.main()
