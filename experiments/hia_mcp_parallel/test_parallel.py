"""Small rejection controls for the independent SSH qualification reader."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import runpy
import unittest


review = runpy.run_path(str(Path(__file__).with_name("review.py")))
app = review["app"]


def completed(key):
    return {"status": "completed", "request_id": "id-" + key, "result": app["arguments"](key)}


def reserved():
    return {"status": "unknown", "error": {"code": "HIA_REQUEST_UNKNOWN", "phase": "runtime_observation",
            "retry_action": "observe_original"}, "operation": {"host": "loopback", "job_id": "original",
            "request_sha256": "a" * 64}}


class ParallelControls(unittest.TestCase):
    def test_overlap_requires_a_common_instant_for_all_clients(self):
        check = app["require_overlap"]
        check([(0, 8), (1, 7), (2, 6), (3, 4)])
        for invalid in ([(0, 1)] * 3, [(0, 4), (2, 6), (3, 7), (4, 8)], [(3, 3)] * 4):
            with self.assertRaises(ValueError):
                check(invalid)

    def test_inventory_checks_duplicates_and_replacements(self):
        check = app["check_inventory"]
        check(["a", "b"], ["b", "a"])
        for bad in (["a"], ["a", "a", "b"], ["b", "c"]):
            with self.assertRaises(ValueError):
                check(bad, ["a", "b"])

    def test_replay_is_exact_and_bound_to_one_observation_key(self):
        check = app["compare_responses"]
        known = {}
        keys = ["one", "two", "three", "four"]
        rows = [completed(key) for key in keys]
        check(keys, rows, known)
        check(keys, deepcopy(rows), known)
        for change in (completed("two"), {**rows[0], "request_id": "new"}, reserved()):
            with self.assertRaises(ValueError):
                check(keys, [change, *rows[1:]], known)
        with self.assertRaises(ValueError):
            app["observe_completed"]("five", {**completed("five"), "request_id": "id-four"}, known)

    def test_unknown_has_no_implicit_retry_authority(self):
        check = app["validate_contended"]
        check(reserved())
        for field, value in (("code", "HIA_OPERATION_UNKNOWN"), ("phase", "worker"), ("retry_action", "retry")):
            altered = reserved()
            altered["error"][field] = value
            with self.assertRaises(ValueError):
                check(altered)
        for field, value in (("host", "other"), ("job_id", ""), ("request_sha256", "short")):
            altered = reserved()
            altered["operation"][field] = value
            with self.assertRaises(ValueError):
                check(altered)

    def test_terminal_receipt_must_be_confirmed_and_complete(self):
        check = app["validate_receipt"]
        response = completed("one")
        status = dict(job_id="original", state="succeeded", exit_code=0, terminal_publication_confirmed=True,
                      output_complete=True, automatic_retry=False, timed_out=False, cancelled=False)
        receipt = dict(owner=dict(id="original"), status=status,
                       worker=dict(response=response, complete=True, request_sha256="b" * 64),
                       capture=dict(streams=dict(stdout=dict(sha256="c" * 64))))
        self.assertEqual(check(receipt, response), ("original", "b" * 64, "c" * 64))
        for field, value in (("job_id", "new"), ("exit_code", False), ("state", "running"),
                             ("terminal_publication_confirmed", False), ("output_complete", False),
                             ("automatic_retry", True), ("timed_out", True), ("cancelled", True)):
            with self.assertRaises(ValueError):
                check(dict(receipt, status={**status, field: value}), response)

    def test_pipeline_preserves_owner_and_digest(self):
        check = review["check_pipeline"]
        identity = ("original", "a" * 64, "b" * 64)
        accepted = {"status": "accepted", "request_id": "hia_" + identity[1],
                    "operation": reserved()["operation"]}
        done = completed("pipelined")

        def frame(result):
            return {"response": {"result": {"isError": False, "structuredContent": result}}}
        self.assertEqual(check([frame(accepted), frame(done)], identity, done), 1)
        for field, value in (("host", "other"), ("job_id", "new"), ("request_sha256", "d" * 64)):
            edit = deepcopy(accepted)
            edit["operation"][field] = value
            with self.assertRaises(ValueError):
                check([frame(edit)], identity, done)
        with self.assertRaises(ValueError):
            check([frame(reserved())], identity, done)

    def test_resource_limits_require_real_rejection_reason_and_idle_bounds(self):
        check = review["check_limits"]
        text = b"Error: " + app["LIMIT_FAILURE"] + b"\n"
        report = dict(exclusive_lock_refused=True, refusals=[
            dict(field=k, value=v, code=1, stderr_sha256=sha256(text).hexdigest()) for k, v in app["BAD_BOUNDS"]
        ], admissions=[dict(memory_max_bytes=m, timeout_seconds=t, protocol=[
            dict(request=dict(method="tools/call", params={"name": "process_list"}))
        ]) for m, t in app["GOOD_BOUNDS"]])
        check(report)
        for field, value in (("code", 0), ("value", 1), ("stderr_sha256", "other")):
            altered = deepcopy(report)
            altered["refusals"][0][field] = value
            with self.assertRaises(ValueError):
                check(altered)
        for field, value in (("admissions", []), ("exclusive_lock_refused", False)):
            with self.assertRaises(ValueError):
                check({**report, field: value})


if __name__ == "__main__":
    unittest.main()
