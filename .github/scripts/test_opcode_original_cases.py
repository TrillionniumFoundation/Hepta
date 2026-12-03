"""Full-byte extraction controls layered over the unchanged original parser."""
import io,unittest
import hia_cold_journal_diagnostic as d
from test_hia_cold_journal_diagnostic import Fixture,IMAGE,INPUT,DRIVER,OUTER,ARGV,encode,payload,run_result,request,qwords
import opcode_original_cases as x
def take(f,raw=None,target=IMAGE):
    if raw is None:raw=encode(f.logical,split=79,mode=2)
    return x.extract(io.BytesIO(raw),f.plan,target,expected_plan_sha256=d.sha(f.plan),
        expected_nodes=len(f.rows),expected_physical_sha256=d.sha(raw),driver_pid=None,deadline_ns=OUTER)
class WholeCaseControls(unittest.TestCase):
    def test_complete_positive_and_negative_stdout_stderr_and_request(self):
        f=Fixture().base().run().run(ident=4,stdout=b"reject\0",stderr=b"diagnostic\xff",exit_code=17)
        report,cases=take(f)
        self.assertEqual([c["exit_code"] for c in cases],[0,17])
        for case in cases:
            self.assertEqual(case["stdin"],INPUT);self.assertEqual(case["argv"],ARGV)
            self.assertEqual(case["parts"]["request"],request((1,2,20,0,0)))
        self.assertEqual(cases[1]["parts"]["stderr"],b"diagnostic\xff")
        self.assertEqual(report["original_driver_pid_u64"],str(DRIVER))
    def test_full_boundary_spanning_input_and_output_preserved(self):
        data=bytes(range(256))*300
        f=Fixture().add(1,1,body=b"image",result=IMAGE).add(2,2,body=data,result=data).run(stdout=data[::-1],stderr=data[:123])
        report,cases=take(f)
        self.assertEqual(cases[0]["stdin"],data)
        self.assertEqual(cases[0]["parts"]["stdout"],data[::-1])
        self.assertEqual(cases[0]["parts"]["stderr"],data[:123])
    def test_wrong_complete_request_rejected_before_cases_return(self):
        req=request((1,2,20,0,0)).replace(b"--case",b"--cast")
        with self.assertRaises(d.InvalidJournal):take(Fixture().base().run(request_override=req))
    def test_wrong_complete_owner_receipt_rejected_before_cases_return(self):
        receipt=bytearray(run_result((1,2,20,0,0))[64:192]);receipt[96:104]=qwords((0,))
        with self.assertRaises(d.InvalidJournal):take(Fixture().base().run(receipt_override=bytes(receipt)))
    def test_partial_tail_cannot_admit_even_prior_complete_case(self):
        f=Fixture().base().run().run(ident=4)
        with self.assertRaises(d.InvalidJournal):take(f,encode(f.logical[:-7]))
    def test_exact_image_match_not_argv_name_selects_cases(self):
        f=Fixture().base().run()
        report,cases=take(f,target=IMAGE[:-1]+bytes([IMAGE[-1]^1]))
        self.assertEqual(cases,[]);self.assertTrue(report["all_plan_records_complete"])
    def test_retired_handle_reuse_keeps_actual_new_stdin_bytes(self):
        other=b"second actual input"
        f=Fixture().base().run().add(11,0,(2,)).add(2,2,body=other,result=other).run(ident=4)
        report,cases=take(f)
        self.assertEqual([c["stdin"] for c in cases],[INPUT,other])
    def test_mutable_or_passed_descriptors_not_replayed_as_plain_stdin(self):
        f=Fixture().base().add(8,4,(2,),result=INPUT).run(args=(1,4,20,0,0))
        with self.assertRaises(d.InvalidJournal):take(f)
    def test_failed_original_record_not_promoted_to_replay_corpus(self):
        f=Fixture().base().run();row=list(f.rows[-1]);row[-1]=74;f.rows[-1]=tuple(row)
        with self.assertRaises(d.InvalidJournal):take(f)
    def test_parser_globals_restored_after_success_and_failure(self):
        old=(d.ResultCapture,d.DiagnosticJournal)
        take(Fixture().base().run())
        self.assertEqual((d.ResultCapture,d.DiagnosticJournal),old)
        with self.assertRaises(d.InvalidJournal):take(Fixture().base().run(),b"short")
        self.assertEqual((d.ResultCapture,d.DiagnosticJournal),old)
