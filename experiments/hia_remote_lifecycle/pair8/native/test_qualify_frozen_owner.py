# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Qualification controls. Optional receipt controls execute only static Worker requests."""
import argparse
from contextlib import redirect_stderr
from copy import deepcopy
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualify_frozen_owner as q
from hepta.hia_agent_runner import _execution_module

RETAINED = None


def static_controls(work,payload,expected,subject):
    """Require a new real Worker upload and review. Replay attacks on the binding fail pre-load."""
    marker = q.challenge(subject,"a"*64,os.getpid())
    other = q.challenge(subject,"b"*64,os.getpid())
    terminal = q.upload(work,marker,payload)
    receipt = q.review(work,marker,payload,expected,terminal)
    opening = dict(terminal=terminal,review_sha256=receipt)
    q.live_binding(work,marker,payload,expected,opening)
    q.review(work,other,payload,expected,terminal,refusal=True)
    count = 1
    for path,change in (
        (("review_sha256",),"0"*64),
        (("terminal","profile_sha256"),"0"*64),
        (("terminal","request_sha256"),"0"*64),
        (("terminal","response","request_id"),"r-"+"0"*64),
        (("terminal","response","result","execution_authority_granted"),True),
        (("terminal","response","result","artifact","sha256"),q.obs.baseline.IMAGE),
        (("terminal","response","result","content_admitted_as_program"),0),
        (("terminal","complete"),1),
        (("terminal","backend_sha256"),"f"*64),
    ):
        raw = deepcopy(opening)
        item = raw
        for key in path[:-1]:
            item = item[key]
        item[path[-1]] = change
        q.obs.observe.reject(lambda:q.live_binding(work,marker,payload,expected,raw),"changed Worker response")
        count += 1
    for wrong in (other,q.challenge(subject,"a"*64,os.getpid()+1),
                  q.challenge(dict(subject,report_sha256="f"*64),"a"*64,os.getpid())):
        q.obs.observe.reject(lambda:q.live_binding(work,wrong,payload,expected,opening),"different caller or context")
        count += 1
    return count


class Controls(unittest.TestCase):
    def test_test_profile_is_never_an_installed_runner(self):
        self.assertIsNone(_execution_module(q.PROFILE))
        for key in ("worker_execution_observed","worker_loaded_bytes_obligation_closed","execution_authority",
                    "deployment_authority","release_qualified","production_execution_owner_selected",
                    "authenticated_runtime_principal","reusable_execution_ticket","slot_adopted"):
            self.assertIs(q.SCOPE[key],False)

    def test_explicit_selection_and_no_alternate_commands(self):
        args = ["--directory","/inert","--report-sha256","0"*64,"--runtime-sha256",q.obs.c.BINARY_SHA]
        flag = "--qualify-frozen-worker-test"
        for flags in ([],["--qualify-frozen"],[flag,"--image","inert"],[flag,"--state-root","other"],
                      [flag,"--authority"],[flag,"--command","true"],[flag,"--worker","alternate"]):
            with self.assertRaises(SystemExit),redirect_stderr(StringIO()):
                q.options(args+flags)
        self.assertTrue(q.options(args+[flag]).qualify_frozen_worker_test)

    def test_challenge_commits_every_pin_caller_and_nonce(self):
        subject = dict(report_sha256="a"*64,baseline="b"*64,specialist="c"*64)
        nonce = "d"*64
        original = q.challenge(subject,nonce,1)
        self.assertNotEqual(q.challenge(subject,nonce,2),original)
        self.assertNotEqual(q.challenge(subject,"e"*64,1),original)
        for key in subject:
            self.assertNotEqual(q.challenge(dict(subject,**{key:"f"*64}),nonce,1),original)
        for bad in ("","g"*64,None):
            with self.assertRaises(q.obs.c.Invalid):
                q.challenge(subject,bad,1)

    def test_terminal_has_one_live_child_and_no_restart_input(self):
        command = [sys.executable,"-IB","-c","import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"]
        for body in ({"ok":True},{"ok":False}):
            with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                self.assertEqual(q.transact(proc,body),body)
                self.assertEqual(proc.returncode,0)
                with self.assertRaises(ChildProcessError):
                    os.waitpid(proc.pid,os.WNOHANG)
                with self.assertRaises((ProcessLookupError,q.obs.c.Invalid)):
                    q.transact(proc,body)

    def test_no_trial_without_a_matching_terminal(self):
        actor = os.getpid()+1
        request = dict(opening={"review_sha256":"b"*64},marker="a"*64)
        result = dict(profile=q.PROFILE,child=actor,parent=os.getpid(),marker=request["marker"],
                      opening_sha256=q.fingerprint(request["opening"]),observation={"calls":0})
        with patch.object(q,"check_observation",side_effect=AssertionError("should not reach image check")):
            for change in (dict(child=actor+1),dict(parent=0),dict(profile="other"),dict(marker="c"*64),
                           dict(opening_sha256="d"*64),dict(extra=True)):
                with self.assertRaises(q.obs.c.Invalid):
                    q.completed(request,actor,dict(result,**change),{})

    def test_real_static_review_and_altered_records(self):
        if RETAINED is None:
            self.skipTest("supply --directory and both digests")
        with patch.object(q.obs,"exercise",side_effect=AssertionError("unexpected execution")):
            q.platform_checks()
            _,payload,expected,subject = q.inputs(RETAINED)
            with TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                (root/"inputs").mkdir(mode=0o700)
                self.assertEqual(static_controls(root,payload,expected,subject),13)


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
