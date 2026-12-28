"""Inert summary integrity and synthetic negative controls, no transport or process launch."""
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import diagnose_hold as d


class DiagnosticControls(unittest.TestCase):
    def check_hold(self,value):
        self.assertEqual(value["status"],"HOLD")
        for key in ("qualification_passed","restored_launch_ack","automatic_retry","retry_authorized",
                    "replacement_authorized"):
            self.assertIs(value[key],False)

    def test_redacted_summary_has_no_raw_terminal_claim(self):
        value = d.summary(Path(os.environ.get("SUMMARY",Path(__file__).resolve().with_name("frozen-hold-1.json"))))
        self.check_hold(value)
        self.assertIs(value["verified_original_terminal"],False)
        self.assertEqual(value["recorded"]["exit_status"],0)
        self.assertEqual(value["recorded"]["launch_unknown"],1)
        self.assertEqual(value["recorded"]["unknown_call_zero_based"],1)

    def test_changed_summary_never_grants_authority(self):
        with TemporaryDirectory() as tmp:
            canary = Path(tmp)/"do-not-disclose"
            for delta in (dict(status="PASS"),dict(exit_status=False),dict(launch_unknown=0),
                          dict(restored_launch_ack=True),dict(nonce_and_job_match=False),dict(files={})):
                canary.write_bytes(d.wire(dict(d.FIXED,**delta)))
                stream = io.StringIO()
                with redirect_stdout(stream):
                    self.assertEqual(d.main(["--summary",str(canary)]),2)
                self.assertNotIn("do-not-disclose",stream.getvalue())
                self.check_hold(d.decode(stream.getvalue()))

    def test_missing_summary_alias_and_changed_report(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"report.json"
            path.write_bytes(b'{"status":"PASS"}')
            stream = io.StringIO()
            with redirect_stdout(stream):
                self.assertEqual(d.main(["--retained",str(root)]),2)
            self.check_hold(d.decode(stream.getvalue()))
            link = root/"link"
            link.symlink_to(path)
            with self.assertRaises(ValueError):
                d.original(link)

    def test_only_the_same_uncertain_owner_and_observation_code_match(self):
        request = "f"*64
        expected = dict(contract_version="fixture",request_id="hia_"+request,status="unknown",
            operation=dict(job_id="example",host="loopback",request_sha256=request,report_artifact=None),
            error=dict(code="HIA_OPERATION_UNKNOWN",phase="runtime_observation",retry_action="observe_original",
                       details_artifact=None,message="The original job has no confirmed terminal outcome. "
                       "Observe this same tool and request key; do not allocate a replacement."))
        def envelope(result):
            return dict(isError=True,structuredContent=result,content=[dict(type="text",text=d.wire(result).decode())])
        first = envelope(expected)
        self.assertEqual(d.count_unknown([first],request,"example","fixture"),1)
        self.assertEqual(d.count_unknown([first,first],request,"example","fixture"),2)
        for change in (dict(status="completed"),dict(operation=dict(expected["operation"],job_id="other")),
                       dict(error=dict(expected["error"],retry_action="retry")),
                       dict(error=dict(expected["error"],code="HIA_OBSERVATION_UNAVAILABLE"))):
            with self.assertRaises(ValueError):
                d.count_unknown([first,envelope(dict(expected,**change))],request,"example","fixture")
        for responses in ([],[dict(first,isError=False)],[dict(first,structuredContent={})]):
            with self.assertRaises(ValueError):
                d.count_unknown(responses,request,"example","fixture")

    def test_script_and_five_original_file_pins_are_fixed(self):
        self.assertEqual(d.sha(Path(d.__file__).read_bytes()),
                         "48e97d2dbaa9b3d5976c576b7d00bdb7adbe36466380495daa733200af80e3e1")
        self.assertEqual(set(d.FILES),{"stdin.bin","request.json","exit.json","exit.witness.json","stdout.log"})
        originals = {name:name.encode() for name in d.FILES}
        with patch.object(d,"FILES",{name:d.sha(raw) for name,raw in originals.items()}):
            for key in originals:
                with self.assertRaises(ValueError):
                    d.validate_exit("example","a"*32,dict(originals,**{key:b"changed"}),[])

    def test_duplicate_json_keys_and_non_finite_numbers_are_refused(self):
        for raw in (b'{"exit_status":1,"exit_status":0}',b'{"status":NaN}',b'{"elapsed":Infinity}'):
            with self.assertRaises(ValueError):
                d.decode(raw)

    def test_terminal_checks_even_with_recomputed_synthetic_file_hashes(self):
        both = lambda value:dict(stdout=value,stderr=value)
        raw = {"request.json":b"{}","stdout.log":b"{}","stderr.log":b"","stdin.bin":b"{}"}
        exit_record = dict(job_id="example",launch_nonce="a"*32,terminal_publication_protocol=1,exit_code=0,
            cancelled=False,timed_out=False,output_complete=True,output_durable=True,
            log_truncated=both(False),log_synced=both(True),log_errors=both(None),
            log_bytes=dict(stdout=dict(seen=2,stored=2),stderr=dict(seen=0,stored=0)))
        status = dict(exit_record,state="succeeded",automatic_retry=False,audit_recorded=True,
                      terminal_publication_confirmed=True)
        def run(*,terminal=exit_record,observed=status,witness=None):
            raw["exit.json"] = d.wire(terminal)
            raw["exit.witness.json"] = d.wire(dict(job_id="example",launch_nonce="a"*32,terminal_publication_protocol=1,
                exit_sha256=d.sha(raw["exit.json"]) if witness is None else witness))
            with patch.object(d,"FILES",{name:d.sha(raw[name]) for name in d.FILES}):
                return d.validate_exit("example","a"*32,raw,[dict(job_id="first"),observed])
        self.assertEqual(run(),(exit_record,1))
        with self.assertRaises(ValueError):
            run(witness="0"*64)
        for delta in (dict(exit_code=False),dict(output_durable=1),dict(output_complete=False),
                      dict(launch_nonce="b"*32),dict(timed_out=True),dict(cancelled=True),
                      dict(log_truncated=both(True)),dict(log_synced=both(False))):
            with self.assertRaises(ValueError):
                run(terminal=dict(exit_record,**delta),observed=dict(status,**delta))
        for delta in (dict(automatic_retry=True),dict(terminal_publication_confirmed=False),
                      dict(audit_recorded=1),dict(state="unknown")):
            with self.assertRaises(ValueError):
                run(observed=dict(status,**delta))


if __name__ == "__main__":
    unittest.main(verbosity=2)
