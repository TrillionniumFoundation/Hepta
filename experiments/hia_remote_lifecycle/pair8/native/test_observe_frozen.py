# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Pre-load controls. Never load an image. Add --directory to check private retained originals."""
import argparse
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe_frozen as q

RETAINED = None


def verify_material(e,report):
    """Positive reproof and altered originals in memory. Do not change any retained file."""
    count = 0
    with patch.object(q.observe,"sealed",side_effect=AssertionError("premature load")):
        images,scope = q.prepare(e,report)
        q.need(set(images) == {"baseline","specialist"} and scope["package_sha256"] == q.operator.PACKAGE)
        for path,change in (
            (("worker_package","expected_review","execution_authority"),True),
            (("static_publication","worker_release_evidence","review_sha256"),"0"*64),
            (("native_refinement","proof","execution_authority"),0),
            (("native_refinement","proof","slot_adopted"),True),
            (("frozen_baseline","proof","evaluation_performed"),0),
            (("frozen_baseline","proof","loaded_bytes_bound"),True),
            (("frozen_baseline","proof","frozen_baseline","baseline_build_receipt_sha256"),"0"*64),
            (("frozen_baseline","proof","frozen_baseline","baseline_refinement_receipt_sha256"),"0"*64),
            (("frozen_baseline","proof","frozen_baseline","specialist_build_receipt_sha256"),"0"*64),
            (("frozen_baseline","proof","frozen_baseline","specialist_refinement_receipt_sha256"),"0"*64),
            (("frozen_baseline","proof","frozen_baseline","baseline_image_sha256"),q.c.HASHES["image"]),
            (("frozen_baseline","proof","frozen_baseline","workload_sha256"),"0"*64),
            (("frozen_baseline","proof","frozen_baseline","matched_public_abi"),1),
            (("frozen_baseline","proof","frozen_baseline","baseline_machine_query_sha256"),[]),
            (("frozen_baseline","proof","outstanding"),[])):
            altered = deepcopy(report)
            target = altered
            for name in path[:-1]:
                target = target[name]
            target[path[-1]] = change
            q.observe.reject(lambda:q.prepare(e,altered),"receipt binding")
            count += 1
        original = e.read
        for path in ("static-publication/checked.json","frozen-baseline/rechecked.json","frozen-baseline/bound.json",
                     "frozen-baseline/worker.o","frozen-baseline/worker.so","frozen-baseline/base.hepta",
                     "frozen-baseline/candidate.hepta","local/pair.o","local/pair.so","local/candidate.hepta",
                     "local/base.hepta","local/queries/00-caller_contract_nonvacuous.smt2",
                     "frozen-baseline/queries/01-machine_memory_access_bounds.smt2"):
            def changed(key,*args):
                data = original(key,*args)
                return data+b"\n" if key == path else data
            with patch.object(e,"read",changed):
                q.observe.reject(lambda:q.prepare(e,report),path)
            count += 1
        for role in ("baseline","specialist"):
            obj,image,binding = images[role]
            for candidate in ((obj+b"x",image,binding),(obj,image+b"x",binding)):
                q.observe.reject(lambda:q.exercise(dict(images,**{role:candidate})),"unlisted image or object")
                count += 1
    return count


class Controls(unittest.TestCase):
    def test_no_implicit_mode_or_other_image_selection(self):
        args = ["--directory","/inert","--report-sha256","0"*64,"--runtime-sha256",q.c.BINARY_SHA]
        for flags in ([],["--observe-frozen"],["--observe-frozen-test-builds","--entry","main"],
                      ["--observe-frozen-test-builds","--image","another"]):
            with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                q.options(args+flags)

    def test_wrong_binary_rejected_before_a_receipt_or_a_mapping(self):
        args = q.options(["--directory","/inert","--report-sha256","0"*64,
                          "--runtime-sha256","0"*64,"--observe-frozen-test-builds"])
        with patch.object(q.operator,"summarize",side_effect=AssertionError("unexpected read")), \
             patch.object(q.observe,"sealed",side_effect=AssertionError("premature load")),self.assertRaises(q.c.Invalid):
            q.custody(args)

    def test_missing_and_unlisted_material_refused_before_mapping(self):
        entry = (b"not an object",b"not an image",{})
        with patch.object(q.observe,"sealed",side_effect=AssertionError("premature load")):
            for images in ({},{"baseline":entry},{"specialist":entry},{"baseline":entry,"specialist":entry}):
                with self.assertRaises(q.c.Invalid):
                    q.exercise(images)

    def test_private_child_fails_closed_without_exposing_its_input(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)/"sensitive-canary"
            root.mkdir()
            raw = b'{"marker":"private-canary"}'
            (root/"report.json").write_bytes(raw)
            with redirect_stdout(StringIO()) as output:
                code = q.main(["--directory",str(root),"--observe-frozen-test-builds",
                               "--report-sha256",q.sha(raw),"--runtime-sha256",q.c.BINARY_SHA])
            self.assertEqual(code,1)
            self.assertEqual(q.decode(output.getvalue()),dict(status="HOLD"))

    def test_original_material_and_refusals(self):
        if RETAINED is None:
            self.skipTest("supply --directory and both pins")
        with patch.object(q.observe,"sealed",side_effect=AssertionError("premature load")):
            q.custody(RETAINED)
            with q.c.Evidence(RETAINED.directory) as e:
                raw = e.read("report.json",32<<20)
                self.assertEqual(q.sha(raw),RETAINED.report_sha256)
                self.assertEqual(verify_material(e,q.decode(raw)),32)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False,description=__doc__)
    parser.add_argument("--directory",type=Path)
    parser.add_argument("--report-sha256")
    parser.add_argument("--runtime-sha256")
    flags = parser.parse_args()
    if any(vars(flags).values()):
        if not all(vars(flags).values()):
            parser.error("supply --directory and both digests")
        RETAINED = flags
    unittest.main(argv=[sys.argv[0]],verbosity=2)
