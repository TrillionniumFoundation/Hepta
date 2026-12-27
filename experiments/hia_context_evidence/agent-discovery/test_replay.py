"""In-memory evidence and policy controls. Does not launch a Worker."""
import argparse
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from replay import audit, check_policy
from demo import choose


class TranscriptChecks(unittest.TestCase):
    def setUp(self):
        self.summary = deepcopy(source)
        self.calls = deepcopy(records)

    def verify(self):
        check_policy(self.summary,self.calls,args.runtime)

    def test_positive(self):
        self.verify()

    def test_wrong_initial_hash(self):
        self.calls[0]["request"]["request_sha256"] = "0"*64
        with self.assertRaisesRegex(RuntimeError,"request hash"):
            audit(self.summary,self.calls,catalog)

    def test_wrong_response_identity(self):
        self.calls[0]["report"]["request_sha256"] = "0"*64
        with self.assertRaisesRegex(RuntimeError,"report binding"):
            audit(self.summary,self.calls,catalog)

    def test_changed_page(self):
        page = self.calls[1]["report"]["response"]["result"]
        page["content"] = " "+page["content"][1:]
        with self.assertRaisesRegex(RuntimeError,"artifact digest"):
            self.verify()

    def test_changed_plan(self):
        self.summary["plan"]["value_registers"]["identity"]["value"]="r9"
        with self.assertRaisesRegex(RuntimeError,"summary or decision"):
            self.verify()

    def test_bad_candidate_promoted(self):
        response = next(c["report"]["response"]["result"] for c in self.calls
                        if c["request"]["tool"]=="hia_verify" and
                        c["request"]["arguments"]["candidate"]["sha256"]==
                        self.summary["negative_controls"]["wrong_core"])
        response["checks"][1]["status"]="proved"
        with self.assertRaisesRegex(RuntimeError,"wrong behavior"):
            self.verify()

    def test_unsupported_pattern(self):
        changed = self.summary["original_task"]["functions"][0]
        changed["blocks"][0]["ops"][2]["attrs"]["value"] -= 1
        with self.assertRaisesRegex(RuntimeError,"do not cancel"):
            choose(changed,self.summary["example"]["core"]["functions"][0],"artifact_bytes")

    def test_object_substitution(self):
        other = next(c for c in self.calls if c["request"]["tool"]=="hia_read" and
                     c["request"]["arguments"]["artifact"]["sha256"]==
                     self.summary["builds"]["baseline"]["object_sha256"])
        self.calls[-1] = other
        with self.assertRaisesRegex(RuntimeError,"policy disagrees"):
            self.verify()

    def test_changed_execution_flag(self):
        build = next(c["report"]["response"]["result"] for c in self.calls
                     if c["request"]["tool"]=="hia_emit" and
                     c["report"]["response"]["status"]=="completed")
        build["native_execution_observed"] = True
        with self.assertRaisesRegex(RuntimeError,"delivery boundary"):
            self.verify()

    def test_false_size_win(self):
        self.summary["decision"]["best_elf_bytes"] -= 1
        self.summary["decision"]["result"]="review_required"
        with self.assertRaisesRegex(RuntimeError,"summary or decision"):
            self.verify()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime",type=Path,required=True)
    args=parser.parse_args()
    source=json.loads((HERE/"evidence/summary.json").read_bytes())
    with gzip.open(HERE/"evidence/transcript.json.gz") as stream:
        records=json.load(stream)
    catalog=(args.runtime/"src/mcp/hia_tool_catalog.json").read_bytes()
    unittest.main(argv=[sys.argv[0]],verbosity=2)
