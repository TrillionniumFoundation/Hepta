"""Change the decoded records to exercise the checker beyond whole-file digests."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify import audit, check_pair, HERE


class ReleaseRecheck(unittest.TestCase):
    def test_reject_inconsistent_reports(self):
        name = "d133a71-builder.json"
        source = json.loads((HERE / name).read_bytes())["report"]
        audit(name, source)
        for fields, bad in [
            (("stages", 1, "borrowed", 0, "fresh_solver_replays"), 49),
            (("stages", 1, "borrowed", 1, "released_lease_rejected"), None),
            (("stages", 1, "borrowed", 0, "target_buffer_sha256"), "0" * 64),
            (("stages", 1, "borrowed", 1, "restored", "epoch"), "1"),
            (("stages", 1, "borrowed"), []),
            (("stages", 2, "cases", 0, "native_image_sha256"), "1" * 64),
            (("stages", 1, "cases", 1, "complete"), False),
            (("native_release_calls", 5, "returncode"), 0),
            (("native_release_calls", 8, "kernel_seals"), 7),
            (("native_release_calls", 9, "receipt", "sequence"), 2),
            (("native_release_calls", 16, "expected_exit"), 0),
            (("build_records", "encoder", "python_compiler_children_started"), 1),
            (("build_records", "selector", "source_builder_manifest_sha256"), "2" * 64),
            (("worker_calls",), 126),
            (("system_default_changed",), True),
        ]:
            report = deepcopy(source)
            target = report
            for field in fields[:-1]:
                target = target[field]
            target[fields[-1]] = bad
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                audit(name, report)


    def test_reject_changes_in_paired_products_and_evidence(self):
        short = "6097a49"
        records = [json.loads((HERE / (short + "-" + suffix + ".json")).read_bytes())
                   for suffix in ("ordinary", "builder", "pair")]
        check_pair(short, *records)
        for fields, value in [
            ((2, "products", "installer/hia-release"), "0" * 64),
            ((2, "products", "package-1.hiapack"), "0" * 64),
            ((2, "reports", 0), records[1]["private_sha256"]),
            ((2, "native_build_readback", "tools", "selector", "commands"), 8),
            ((1, "report", "build_records", "installer", "source_builder_receipt_sha256"), "0" * 64),
            ((1, "report", "build_records", "selector", "source_builder_manifest_sha256"), "1" * 64),
            ((1, "report", "native_build_readback", "tools", "installer", "commands"), 6),
            ((1, "report", "stages", 1, "borrowed", 1, "ordered_query_digest_list_sha256"), "2" * 64),
            ((0, "report", "cold_report_sha256"), "3" * 64),
            ((0, "report", "compiler_sha256"), "4" * 64),
            ((0, "report", "source_checkout", "tree"), "5" * 40),
            ((0, "private_sha256"), records[1]["private_sha256"]),
        ]:
            changed = deepcopy(records)
            row = changed
            for field in fields[:-1]:
                row = row[field]
            row[fields[-1]] = value
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                check_pair(short, *changed)


    def test_paired_writer_rejects_consistent_mutations(self):
        short = "b1e1933"
        records = [json.loads((HERE / (short + "-" + suffix + ".json")).read_bytes())
                   for suffix in ("ordinary", "builder", "pair")]
        check_pair(short, *records)
        for field, bad in (("commands", 6), ("source_envelope_commands", 1), ("packages", []),
                           ("host_pack_fallback", True), ("source_builder_manifest_sha256", "1"*64),
                           ("executable_sha256", "2"*64), ("source_sha256", "3"*64)):
            one, two, pair = deepcopy(records)
            for row in (two["report"], pair):
                row["native_package_writer"][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_pair(short, one, two, pair)


if __name__ == "__main__":
    unittest.main()
