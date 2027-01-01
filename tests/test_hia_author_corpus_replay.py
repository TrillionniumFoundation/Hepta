"""Keep frozen author inputs separate from the implementation under review."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from experiments.hia_author_tools import replay_compatibility as replay
from experiments.hia_author_tools.repair import replay as repair
from hepta.hia_agent_assembly import diagnose_assembly

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = json.loads((ROOT / 'experiments/hia_author_tools/compatibility.json').read_text())


class AuthorCorpusReplayTests(unittest.TestCase):
    def test_explicit_frozen_bytes_use_the_current_real_checker_and_author_tools(self):
        record = next(row for row in EVIDENCE['records']
                      if row[0] == 'examples/hia_bootstrap/bytesum.hepta')
        raw = (ROOT / record[0]).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), record[1])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            current, frozen = root / 'current', root / 'frozen'
            for folder, content in ((current, raw + b'\n'), (frozen, raw)):
                path = folder / record[0]
                path.parent.mkdir(parents=True)
                path.write_bytes(content)
            with self.assertRaisesRegex(ValueError, 'source identity differs'):
                replay.check_record(record, current, EVIDENCE['default_scalar_refusal'], False, [])
            actual = replay.check_record(record, current, EVIDENCE['default_scalar_refusal'], False, [], frozen)
            self.assertEqual(actual['input_sha256'], record[1])
            self.assertEqual(actual['core_sha256'], record[4])
            self.assertEqual(actual['elf_sha256'], record[5])
            # A broken explicit corpus must not fall back to a usable source.
            (current / record[0]).write_bytes(raw)
            (frozen / record[0]).write_bytes(raw + b'\n')
            with self.assertRaisesRegex(ValueError, 'source identity differs'):
                replay.check_record(record, current, EVIDENCE['default_scalar_refusal'], False, [], frozen)

    def corpus_fixture(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.git(root, 'init', '--quiet')
        for name, value in (('user.name', 'Corpus regression fixture'),
                            ('user.email', 'fixture@example.invalid'),
                            ('commit.gpgsign', 'false'), ('core.hooksPath', '/dev/null')):
            self.git(root, 'config', name, value)
        raw = b'explicit test input bytes\n'
        (root / 'input.hepta').write_bytes(raw)
        self.git(root, 'add', 'input.hepta')
        self.git(root, 'commit', '--quiet', '-m', 'explicit frozen corpus fixture')
        head, tree = self.git(root, 'rev-parse', 'HEAD', 'HEAD^{tree}').decode().splitlines()
        evidence = {'upstream': {'commit': head, 'tree': tree},
                    'records': [['input.hepta', sha256(raw).hexdigest()]]}
        return root, evidence

    @staticmethod
    def git(root, *args):
        return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.PIPE, timeout=10)

    def test_same_tree_wrong_head_and_incomplete_inventory_are_rejected(self):
        root, evidence = self.corpus_fixture()
        self.assertEqual(replay.verify_corpus_source(root, evidence)['inputs'], 1)
        incomplete = dict(evidence, records=[])
        with self.assertRaisesRegex(ValueError, 'path inventory differs'):
            replay.verify_corpus_source(root, incomplete)
        self.git(root, 'commit', '--quiet', '--allow-empty', '-m', 'different source identity')
        with self.assertRaisesRegex(ValueError, 'checkout identity differs'):
            replay.verify_corpus_source(root, evidence)

    def test_hidden_dirty_input_cannot_reuse_the_git_identity(self):
        root, evidence = self.corpus_fixture()
        self.git(root, 'update-index', '--assume-unchanged', 'input.hepta')
        (root / 'input.hepta').write_bytes(b'different input bytes\n')
        self.assertEqual(self.git(root, 'status', '--porcelain'), b'')
        with self.assertRaisesRegex(ValueError, 'frozen source identity differs'):
            replay.verify_corpus_source(root, evidence)


class AuthorRepairReplayTests(unittest.TestCase):
    def recorded_task(self):
        case = next(row for row in json.loads(
            (ROOT / "tests/fixtures/hia_source_locations/cases.json").read_bytes())["cases"]
                    if row["id"] == "D1")
        raw = case["source"].encode()
        diagnostic = {"code": "E_HIA_SSA",
                      "message": "E_HIA_SSA: SSA value result is defined more than once",
                      "phase": "core_verification", "line": None}
        task = {"id": "frozen-duplicate", "source": case["source"],
                "source_sha256": sha256(raw).hexdigest(), "diagnostic": diagnostic}
        recorded = {"schema": "hepta.hia.assembly-source-locations.v1",
                    "source_sha256": task["source_sha256"], "diagnostic": deepcopy(diagnostic),
                    "status": "located", "primary": deepcopy(case["labels"]["primary"][0]),
                    "related": deepcopy(case["labels"]["earlier"])}
        return task, {"observed_projections": {task["id"]: recorded}}

    def test_current_spans_and_frozen_packet_bytes_are_both_preserved(self):
        task, observations = self.recorded_task()
        before = deepcopy((task, observations))
        current = repair.verify_recorded_diagnostic(task)
        self.assertEqual(current["line"], 5)
        self.assertEqual(current["span"]["byte_start"], 152)
        recorded = observations["observed_projections"][task["id"]]
        self.assertEqual(repair.projected_text(task, observations, "full"),
                         json.dumps(recorded, sort_keys=True) + "\n")
        self.assertEqual(repair.projected_text(task, observations, "confirm"),
                         f"located {task['source_sha256']}\n"
                         "primary L5:3 [152,158)\nrelated L4:3 [119,125)\n")
        self.assertEqual((task, observations), before)
        self.assertIsNone(recorded["diagnostic"]["line"])

    def test_semantic_or_input_change_cannot_reuse_a_frozen_packet(self):
        task, _ = self.recorded_task()
        for key, value in (("code", "E_HIA_TYPE"), ("phase", "syntax"),
                           ("message", "a different refusal")):
            changed = deepcopy(task)
            changed["diagnostic"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(
                    ValueError, "current refusal semantics differ"):
                repair.verify_recorded_diagnostic(changed)
        changed = deepcopy(task)
        changed["source"] += "\n"
        with self.assertRaisesRegex(ValueError, "original source hash differs"):
            repair.verify_recorded_diagnostic(changed)

    def test_current_authority_and_source_bindings_remain_required(self):
        task, _ = self.recorded_task()
        actual = diagnose_assembly(task["source"])
        for key in ("accepted", "deployment_authority", "safety_certificate",
                    "native_artifact_created"):
            changed = deepcopy(actual)
            changed[key] = True
            with self.subTest(key=key), patch.object(
                    repair, "diagnose_assembly", return_value=changed), self.assertRaisesRegex(
                    ValueError, "current refusal authority differs"):
                repair.verify_recorded_diagnostic(task)
        for container in ("outer", "diagnostic"):
            for key, value in (("source_sha256", "0" * 64), ("source_bytes", 1)):
                changed = deepcopy(actual)
                target = changed if container == "outer" else changed["diagnostic"]
                target[key] = value
                with self.subTest(container=container, key=key), patch.object(
                        repair, "diagnose_assembly", return_value=changed), self.assertRaisesRegex(
                        ValueError, "current diagnostic source binding differs"):
                    repair.verify_recorded_diagnostic(task)

    def test_recorded_non_null_line_and_field_inventory_remain_exact(self):
        task, _ = self.recorded_task()
        task["diagnostic"]["line"] = 5
        self.assertEqual(repair.verify_recorded_diagnostic(task)["line"], 5)
        task["diagnostic"]["line"] = 4
        with self.assertRaisesRegex(ValueError, "recorded diagnostic line differs"):
            repair.verify_recorded_diagnostic(task)
        task["diagnostic"]["line"] = None
        task["diagnostic"]["unrecorded"] = True
        with self.assertRaisesRegex(ValueError, "frozen diagnostic structure differs"):
            repair.verify_recorded_diagnostic(task)

    def test_changed_recorded_projection_or_diagnostic_is_rejected(self):
        task, observations = self.recorded_task()
        changed = deepcopy(observations)
        changed["observed_projections"][task["id"]]["primary"]["start_byte"] += 1
        with self.assertRaisesRegex(ValueError, "projection locations or source identity differ"):
            repair.projected_text(task, changed, "full")
        changed = deepcopy(observations)
        changed["observed_projections"][task["id"]]["diagnostic"]["line"] = 5
        with self.assertRaisesRegex(ValueError, "recorded projection diagnostic differs"):
            repair.projected_text(task, changed, "full")


if __name__ == '__main__':
    unittest.main()
