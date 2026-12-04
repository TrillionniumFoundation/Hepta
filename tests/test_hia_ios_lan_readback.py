"""Real-file readback negatives with neutral serialized data, zero TCP/HIA calls."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value);return value
o=module("_ios_lan_tested",ROOT/"tools/observe_hia_ios_lan.py")
fixture=module("_ios_protocol_fixtures",ROOT/"tests/test_hia_ios_app_protocol.py")
p=o.wire
IDENTITY=fixture.IDENTITY
INSTANCE=fixture.INSTANCE


def neutral_phase(root):
    report={"schema":o.PROFILE,"phase":"disconnect","status":"disconnect-and-replay-observed","complete":True,
            "identity_sha256":IDENTITY,"namespace":fixture.NAMESPACE,"native_request_count":9,"connection_count":19,
            "process_instance":INSTANCE,"connections":[],"results":[],
            "device_installation_verified":False,"os_restart_independently_verified":False,
            "fixture_scope":"neutral-serialized-data-no-network-or-HIA"}
    layout=[(i,"accepted",False) for i in range(4)]+[(4,"accepted",True),(4,"replayed",False)]
    layout += [(i,"accepted",False) for i in range(5,9)]+[(i,"replayed",False) for i in range(9)]
    responses=[];before=104
    for index in range(9):
        value=fixture.result(index,before);before=value["counters_after"][0];responses.append(p.canonical(value))
    first={}
    for number,(index,state,dropped) in enumerate(layout):
        folder=root/("connection-"+str(number).zfill(2));folder.mkdir()
        req=fixture.request(index);body=p.envelope(req,"e"*32)
        ack={"schema":p.ACK_SCHEMA,"id":req["id"],"request_sha256":sha256(p.canonical(req)).hexdigest(),
             "state":state,"new_execution":state=="accepted","process_instance":INSTANCE}
        start=(number+1)*1_000_000;deadline=start+25_000_000_000
        intent={"number":number,"host":"127.0.0.1","port":1234,"request":req,"envelope_sha256":sha256(body).hexdigest(),
                "original_start_ns":start,"original_deadline_ns":deadline,"deliberate_disconnect_after_ack":dropped}
        observed={"number":number,"status":"deliberate-disconnect-after-accepted" if dropped else "complete-response-observed",
                  "complete":True,"request":req,"original_start_ns":start,"original_deadline_ns":deadline,"ack":ack,
                  "work_completed_ns":start+100,"observer_end_ns":start+200}
        received=p.frame(p.canonical(ack))
        if not dropped:
            result_path=str((folder/"RESULT.json").relative_to(root))
            observed.update(result_path=result_path,result_sha256=sha256(responses[index]).hexdigest())
            (folder/"RESULT.json").write_bytes(responses[index]);received+=p.frame(responses[index])
            first.setdefault(index,result_path)
        for name,raw in (("INTENT.json",p.canonical(intent)),("SENT.frame",p.frame(body)),("ACK.json",p.canonical(ack)),
                         ("RECEIVED.stream",received),("OBSERVATION.json",p.canonical(observed))):
            (folder/name).write_bytes(raw)
        report["connections"].append(observed)
    report["results"]=[{"request":fixture.request(i),"result_path":first[i],"result_sha256":sha256(responses[i]).hexdigest()}
                       for i in range(9)]
    return report


def write_report(root, report):
    report["files"]=[]
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name!="REPORT.json":
            raw=path.read_bytes();report["files"].append({"path":str(path.relative_to(root)),"bytes":len(raw),"sha256":sha256(raw).hexdigest()})
    raw=p.canonical(report);(root/"REPORT.json").write_bytes(raw)
    return sha256(raw).hexdigest()


class ReadbackControls(unittest.TestCase):
    def test_full_neutral_19_connection_data_reconstructs_without_network(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);report=neutral_phase(root);expected=write_report(root,report)
            value,pin,results=o.read_previous(root/"REPORT.json",expected,IDENTITY)
            self.assertEqual(value,report);self.assertEqual(len(results),9)
            self.assertEqual(len(pin["files"]),113)
            self.assertFalse(value["device_installation_verified"])

    def test_unknown_incomplete_or_missing_denominator_cannot_start_restart_phase(self):
        for mutation in ({"complete":False},{"status":"unknown"},{"native_request_count":8},{"connection_count":18}):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as t:
                root=Path(t);report=neutral_phase(root);report.update(mutation);expected=write_report(root,report)
                with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",expected,IDENTITY)

    def test_external_report_digest_identity_and_original_namespace_are_bound(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);report=neutral_phase(root);expected=write_report(root,report)
            for digest,identity in (("f"*64,IDENTITY),(expected,"b"*64)):
                with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",digest,identity)
            report["namespace"]="b"*32;expected=write_report(root,report)
            with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",expected,IDENTITY)

    def test_hash_consistent_unknown_ack_cannot_be_reported_as_closed(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);report=neutral_phase(root);folder=root/"connection-05"
            ack=p.parse((folder/"ACK.json").read_bytes());ack.update(state="unknown",new_execution=False)
            (folder/"ACK.json").write_bytes(p.canonical(ack))
            observed=report["connections"][5];observed["ack"]=ack
            (folder/"OBSERVATION.json").write_bytes(p.canonical(observed))
            (folder/"RECEIVED.stream").write_bytes(p.frame(p.canonical(ack))+p.frame((folder/"RESULT.json").read_bytes()))
            expected=write_report(root,report)
            with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",expected,IDENTITY)

    def test_hash_consistent_deadline_extension_and_late_completion_are_rejected(self):
        for kind in ("extension","late","bool"):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as t:
                root=Path(t);report=neutral_phase(root);folder=root/"connection-00"
                intent=p.parse((folder/"INTENT.json").read_bytes());observed=report["connections"][0]
                if kind=="extension":
                    intent["original_deadline_ns"]+=1;observed["original_deadline_ns"]+=1
                elif kind=="late":observed["work_completed_ns"]=intent["original_deadline_ns"]+1
                else:observed["work_completed_ns"]=True
                (folder/"INTENT.json").write_bytes(p.canonical(intent))
                (folder/"OBSERVATION.json").write_bytes(p.canonical(observed))
                expected=write_report(root,report)
                with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",expected,IDENTITY)

    def test_hash_consistent_received_stream_cannot_disagree_with_actual_frames(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);report=neutral_phase(root);path=root/"connection-10"/"RECEIVED.stream"
            path.write_bytes(path.read_bytes()+b"trailing");expected=write_report(root,report)
            with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",expected,IDENTITY)

    def test_sending_a_new_request_id_does_not_count_as_original_recovery(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);report=neutral_phase(root);path=root/"connection-05"/"SENT.frame"
            value=p.envelope_bytes(p.unframe(path.read_bytes()));value["request"]["id"]="b"*64
            raw=p.canonical(value);path.write_bytes(p.frame(raw))
            intent_path=path.parent/"INTENT.json";intent=p.parse(intent_path.read_bytes());intent["envelope_sha256"]=sha256(raw).hexdigest()
            intent_path.write_bytes(p.canonical(intent));expected=write_report(root,report)
            with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",expected,IDENTITY)

    def test_missing_file_extra_file_and_symlink_are_not_summarized_away(self):
        for kind in ("missing","extra","symlink"):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as t:
                root=Path(t);report=neutral_phase(root);expected=write_report(root,report)
                if kind=="missing":(root/"connection-00"/"ACK.json").unlink()
                elif kind=="extra":(root/"extra").write_bytes(b"unexpected")
                else:
                    path=root/"connection-00"/"ACK.json";copy=root/"copy";copy.write_bytes(path.read_bytes())
                    path.unlink();path.symlink_to(copy)
                with self.assertRaises((ValueError,OSError)):o.read_previous(root/"REPORT.json",expected,IDENTITY)

    def test_original_result_cannot_move_to_another_case(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);report=neutral_phase(root)
            report["results"][1]["result_path"]=report["results"][0]["result_path"]
            report["results"][1]["result_sha256"]=report["results"][0]["result_sha256"]
            expected=write_report(root,report)
            with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",expected,IDENTITY)

    def test_same_bytes_replaced_inode_is_exposed_in_readback_pin(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);report=neutral_phase(root);expected=write_report(root,report)
            _,before,_=o.read_previous(root/"REPORT.json",expected,IDENTITY)
            path=root/"connection-00"/"ACK.json";replacement=root/"new";replacement.write_bytes(path.read_bytes());replacement.replace(path)
            _,after,_=o.read_previous(root/"REPORT.json",expected,IDENTITY)
            self.assertNotEqual(before,after)

    def test_unknown_transport_error_cannot_be_relabelled_completed_in_raw_receipt(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);report=neutral_phase(root);row=report["connections"][4]
            row.update(status="unknown",complete=False)
            (root/"connection-04"/"OBSERVATION.json").write_bytes(p.canonical(row));expected=write_report(root,report)
            with self.assertRaises(ValueError):o.read_previous(root/"REPORT.json",expected,IDENTITY)


if __name__=="__main__":
    unittest.main()
