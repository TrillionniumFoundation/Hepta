"""Current complete graph/source controls; no native qualification is inferred."""
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_native_release_dependency_binding as binding


class NativeReleaseDependencyBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = binding.load_profile(ROOT)

    def _current(self, stage):
        return binding.read_input(ROOT / binding.BOOT / ("release_stage_" + stage + ".hiastd"))

    def _before(self, stage="background_rank"):
        return binding.rewrite(self._current(stage), stage, profile=self.profile, reverse=True)

    def test_all_fourteen_graphs_recover_fixed_complete_predecessors(self):
        for stage in binding.STAGES:
            raw = self._current(stage)
            original = self._before(stage)
            self.assertEqual(binding.bind_graph(raw, stage, profile=self.profile), raw)
            self.assertEqual(binding.retained.bind_graph(original, stage,
                profile=self.profile["retained_profile"]), original)
            self.assertEqual(binding.bind_graph(original, stage, profile=self.profile), raw)
            self.assertEqual(binding.rewrite(original, stage, profile=self.profile), raw)
        for claim in binding.FALSE_CLAIMS:
            self.assertIs(self.profile[claim], False)

    def test_four_graphs_forty_five_identities_keep_all_original_operations(self):
        changed, edits, guards, nodes = [], 0, 0, 0
        for stage in binding.STAGES:
            before, after = self._before(stage), self._current(stage)
            old_pubs, old = binding.graph.parse_graph(before)
            new_pubs, new = binding.graph.parse_graph(after)
            selected = {row["node"] for row in self.profile["graphs"][stage]["edits"]}
            self.assertEqual(old_pubs, new_pubs)
            self.assertEqual(len(old), len(new))
            self.assertEqual(len(before), len(after))
            for index, (one, two) in enumerate(zip(old, new, strict=True)):
                self.assertEqual(one[:3], two[:3])
                if index in selected:
                    self.assertEqual(one[0], 12)
                    self.assertNotEqual(one[3], two[3])
                else:
                    self.assertEqual(one, two)
            if before != after:
                changed.append(stage)
            edits += len(selected)
            guards += sum(row[0] == 8 for row in old)
            nodes += len(old)
        self.assertEqual(changed, ["background_core", "background_rank", "generation_sidecar", "generation_root"])
        self.assertEqual((edits, guards, nodes), (45, 4786, 14224))

    def test_truncated_appended_and_unregistered_graphs_refuse(self):
        for stage in self.profile["changed_stages"]:
            raw = self._current(stage)
            for altered in (raw[:-1], raw + b"\0", b"BADMAGIC" + raw[8:]):
                with self.assertRaises(ValueError):
                    binding.bind_graph(altered, stage, profile=self.profile)
        with self.assertRaises(ValueError):
            binding.bind_graph(raw, "unregistered", profile=self.profile)

    def test_wrong_derived_digest_cannot_match_the_complete_endpoint(self):
        stage, profile = "background_rank", deepcopy(self.profile)
        edit = next(row for row in profile["graphs"][stage]["edits"] if row["field"] == "sha256")
        value = bytearray.fromhex(edit["after_hex"])
        value[0] ^= 1
        edit["after_hex"] = value.hex()
        with self.assertRaisesRegex(ValueError, "complete dependency successor"):
            binding.rewrite(self._before(stage), stage, profile=profile)

    def test_identity_literal_cannot_gain_a_program_data_consumer(self):
        stage, profile = "background_rank", deepcopy(self.profile)
        published, nodes = binding.graph.parse_graph(self._before(stage))
        edit = profile["graphs"][stage]["edits"][0]
        nodes.append((16, max(node[1] for node in nodes) + 1, (edit["handle"],), b""))
        changed = binding.graph.encode_graph(published, nodes)
        profile["graphs"][stage]["before"] = binding.pin(changed)
        profile["graphs"][stage]["nodes"] += 1
        with self.assertRaisesRegex(ValueError, "program data"):
            binding.rewrite(changed, stage, profile=profile)

    def test_identity_view_cannot_change_type(self):
        stage, profile = "background_rank", deepcopy(self.profile)
        published, nodes = binding.graph.parse_graph(self._before(stage))
        edit = next(row for row in profile["graphs"][stage]["edits"] if row["field"] == "sha256")
        index = edit["view_nodes"][0]
        operation, handle, args, payload = nodes[index]
        self.assertEqual(operation, 13)
        nodes[index] = 17, handle, args, payload
        changed = binding.graph.encode_graph(published, nodes)
        profile["graphs"][stage]["before"] = binding.pin(changed)
        with self.assertRaisesRegex(ValueError, "typed view"):
            binding.rewrite(changed, stage, profile=profile)

    def test_source_dependency_inventory_cannot_be_shortened(self):
        stage, profile = "background_core", deepcopy(self.profile)
        profile["graphs"][stage]["edits"][0]["source_dependencies"] = []
        with self.assertRaisesRegex(ValueError, "dependency inventory"):
            binding.rewrite(self._before(stage), stage, profile=profile)

    def test_role_inventory_cannot_be_substituted(self):
        stage, profile = "background_core", deepcopy(self.profile)
        profile["graphs"][stage]["edits"][0]["roles"] = ['["unrelated-program-role"]']
        with self.assertRaisesRegex(ValueError, "role or dependency inventory"):
            binding.rewrite(self._before(stage), stage, profile=profile)

    def test_import_dependency_cannot_gain_an_unreviewed_source(self):
        stage, profile = "generation_root", deepcopy(self.profile)
        profile["publication_dependencies"][stage]["hia-background-native-component.so"].append(
            "examples/hia_bootstrap/unreviewed-source.hepta")
        with self.assertRaisesRegex(ValueError, "escaped the reviewed source"):
            binding.rewrite(self._before(stage), stage, profile=profile)

    def test_complete_profile_mutation_is_refused(self):
        changed = deepcopy(self.profile)
        changed["whole_release_qualified"] = True
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / binding.PROFILE_PATH
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(changed, indent=2, sort_keys=True) + "\n")
            with self.assertRaisesRegex(ValueError, "unreviewed complete dependency binding"):
                binding.load_profile(root)

    def test_record_extent_and_extra_bytes_are_rejected(self):
        raw = b'{"ok": true}\n'
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "record.json.gz"
            encoded = gzip.compress(raw, mtime=0)
            path.write_bytes(encoded)
            row = {"path": path.name, "compressed": binding.pin(encoded),
                   "uncompressed": binding.pin(raw)}
            self.assertEqual(binding.read_record(root, row), {"ok": True})
            for changed in (gzip.compress(raw + b"\0", mtime=0),
                            encoded + gzip.compress(b"another member", mtime=0)):
                path.write_bytes(changed)
                row["compressed"] = binding.pin(changed)
                with self.assertRaisesRegex(ValueError, "complete native construction record"):
                    binding.read_record(root, row)

    def test_new_input_reader_refuses_fifo_and_links_without_blocking(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            regular = root / "source"
            regular.write_bytes(b"complete source")
            self.assertEqual(binding.read_input(regular), b"complete source")
            fifo = root / "fifo"
            os.mkfifo(fifo, 0o600)
            with self.assertRaises(ValueError):
                binding.read_input(fifo)
            linked = root / "symlink"
            linked.symlink_to(regular)
            with self.assertRaises(ValueError):
                binding.read_input(linked)
            hardlink = root / "hardlink"
            os.link(regular, hardlink)
            with self.assertRaises(ValueError):
                binding.read_input(hardlink)

    def _retained_inputs(self):
        profile = self.profile["retained_profile"]
        names = {binding.retained.PROFILE_PATH, profile["construction_evidence"]["path"]}
        for group in ("retained_profiles", "retained_authors", "current_sources"):
            names.update(profile[group])
        return {name: binding.read_input(ROOT / name) for name in names}

    def test_complete_original_loader_guards_use_only_captured_immutable_bytes(self):
        captured = self._retained_inputs()
        author = binding.read_input(ROOT / binding.RETAINED_SOURCE_PATH)
        with patch.object(Path, "read_bytes", side_effect=AssertionError("physical reopen")):
            actual = binding._retained_from_capture(ROOT, captured, author)
        self.assertEqual(actual, self.profile["retained_profile"])
        changed = dict(captured)
        evidence = self.profile["retained_profile"]["construction_evidence"]["path"]
        changed[evidence] += b"\n"
        with self.assertRaisesRegex(ValueError, "complete native component construction record"):
            binding._retained_from_capture(ROOT, changed, author)
        with self.assertRaisesRegex(ValueError, "complete original u64 loader source"):
            binding._retained_from_capture(ROOT, captured, author + b"\n")

    def test_fifo_after_original_precapture_is_rejected_without_a_second_open(self):
        captured = self._retained_inputs()
        evidence = self.profile["retained_profile"]["construction_evidence"]["path"]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name, raw in captured.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            armed = False

            def read(name, expected=None, **kwargs):
                nonlocal armed
                raw = binding.read_input((root if name in captured else ROOT) / name,
                                         expected, **kwargs)
                if name == evidence and not armed:
                    target = root / binding.retained.PROFILE_PATH
                    target.unlink()
                    os.mkfifo(target, 0o600)
                    armed = True
                return raw

            with self.assertRaisesRegex(ValueError, "bounded owned regular file"):
                binding.load_profile(root, read=read)
            self.assertTrue(armed)


if __name__ == "__main__":
    unittest.main()
