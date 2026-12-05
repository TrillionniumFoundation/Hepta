"""Real original-file and short-child controls, with zero ADB/TCP/model calls.

Synthetic diagnostic/parser records have no process/device evidence authority.
The separately labelled actual-prefix case reads the real failed gate and owner.
"""
from copy import deepcopy
from hashlib import sha256
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]

def load(path, name):
    module = types.ModuleType(name); module.__file__ = str(path); sys.modules[name] = module
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module

entry = load(ROOT/"tools/qualify_hia_android_listener_retained_v3.py", "_retained_v3_control_entry")
p = entry.parent
observation = load(ROOT/"tools/hia_android_app_file_observation.py", "_retained_v3_file_controls")
retained = load(ROOT/"tools/hia_android_retained_publication.py", "_retained_v3_original_controls")
old = p.captured_module((ROOT/p.SOURCE_PATHS[3]).read_bytes(), "_retained_v3_original_owner", ROOT/p.SOURCE_PATHS[3])
texts = {name: (ROOT/name).read_bytes() for name in p.SOURCE_PATHS}
recovery = p.publication_reader(texts, ROOT)
NAME = "lan-listener-" + "3"*32 + "-terminal.json"
CHILD = "import os,sys;os.write(1,bytes.fromhex(sys.argv[1]));os.write(2,bytes.fromhex(sys.argv[2]));sys.exit(int(sys.argv[3]))"

def frame(value):
    body = p.canonical(value)
    return body+b"HIALISTENER03:"+format(len(body),"08x").encode()+b":"+sha256(body).hexdigest().encode()+b"\n"

class NeutralGate:
    """Finite projection only; deliberately not a real owner/server capability."""
    def __init__(self, out, err, code):
        self.value = (out, err, {"returncode": code})
        self.calls = []
    def adb(self, label, argv, **kwargs):
        self.calls.append((label, argv, kwargs))
        return self.value

class FileObservationControls(unittest.TestCase):
    def setUp(self):
        evidence = os.environ.get("HIA_RETAINED_V3_CONTROL_EVIDENCE")
        if evidence:
            self.root = Path(tempfile.mkdtemp(prefix="actual-short-child-", dir=evidence))
        else:
            temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
            self.root = Path(temp.name)

    def child(self, label, stdout, stderr=b"", code=0):
        command = [sys.executable, "-I", "-B", "-c", CHILD, stdout.hex(), stderr.hex(), str(code)]
        result = subprocess.run(command, capture_output=True, timeout=5)
        (self.root/(label+".stdout")).write_bytes(result.stdout)
        (self.root/(label+".stderr")).write_bytes(result.stderr)
        (self.root/(label+".json")).write_bytes(p.canonical({"command":command,"returncode":result.returncode,
            "stdout":p.pin(result.stdout),"stderr":p.pin(result.stderr),"synthetic_protocol_record":True,
            "actual_short_subprocess":True,"ADB_calls":0,"TCP_calls":0,"native_business_calls":0}))
        return result

    def test_actual_zero_exit_diagnostic_old_returns_data_new_reports_absence(self):
        raw = observation.missing_diagnostic(NAME)
        child = self.child("actual-exit-zero", raw)
        self.assertEqual(child.returncode, 0)
        neutral = NeutralGate(child.stdout, child.stderr, child.returncode)
        original = old.Gate.file(neutral, NAME, missing=True)
        self.assertEqual(original, raw)
        with self.assertRaises(ValueError):
            recovery.record_payload(original)
        self.assertIsNone(observation.read_app_file(neutral, NAME, missing=True))
        self.assertEqual(neutral.value, (raw, b"", {"returncode":0}))
        self.assertEqual(neutral.calls[-1][2]["allowed"], (0,1))

    def test_actual_nonzero_stdout_and_stderr_complete_diagnostics(self):
        raw = observation.missing_diagnostic(NAME)
        for label, out, err in (("stdout",raw,b""),("stderr",b"",raw)):
            result = self.child("actual-exit-one-"+label, out, err, 1)
            self.assertIsNone(observation.app_file_output(NAME,result.stdout,result.stderr,result.returncode,missing=True))

    def test_actual_successful_frame_bytes_preserved_and_parser_unchanged(self):
        raw = frame({"development_only":True,"device_qualified":False})
        result = self.child("actual-frame",raw)
        selected = observation.app_file_output(NAME,result.stdout,result.stderr,result.returncode,missing=True)
        self.assertEqual(selected,raw)
        self.assertEqual(recovery.record_payload(selected),p.canonical({"development_only":True,"device_qualified":False}))

    def test_required_missing_refuses_without_fabricated_empty_file(self):
        for code in (0,1):
            with self.subTest(code=code),self.assertRaises(ValueError):
                observation.app_file_output(NAME,observation.missing_diagnostic(NAME),b"",code)
        self.assertEqual(observation.app_file_output(NAME,b"",b"",0,missing=True),b"")
        with self.assertRaises(ValueError):recovery.record_payload(b"")

    def test_other_name_partial_extra_or_repeated_diagnostics_are_not_absence(self):
        exact = observation.missing_diagnostic(NAME)
        candidates = [observation.missing_diagnostic(NAME+"-other"),exact[:-1],exact+b"extra",b" "+exact,
                      exact+exact,exact.replace(b"No such file",b"Permission denied"),exact.replace(b"\n",b"\r\n")]
        for raw in candidates:
            with self.subTest(raw=p.pin(raw)):
                self.assertEqual(observation.app_file_output(NAME,raw,b"",0,missing=True),raw)
                with self.assertRaises(ValueError):recovery.record_payload(raw)

    def test_ambiguous_channels_other_exit_and_typed_fields_refuse(self):
        exact = observation.missing_diagnostic(NAME)
        for out,err,code in ((exact,exact,0),(exact,b"warning",0),(b"",exact,0),
                             (b"",b"",1),(exact,b"",2),(exact,b"",True),(exact,b"","0")):
            with self.subTest(code=repr(code)),self.assertRaises(ValueError):
                observation.app_file_output(NAME,out,err,code,missing=True)
        for name in ("../terminal", "files/terminal", "", "a\n", "nonascii-µ"):
            with self.assertRaises(ValueError):observation.missing_diagnostic(name)
        with self.assertRaises(ValueError):observation.app_file_output(NAME,exact,b"",0,missing=1)

    def test_original_strict_frame_still_rejects_truncation_wrong_digest_and_garbage(self):
        raw=frame({"development_only":True})
        for bad in (raw[:-1],raw+b"\n",raw.replace(b"HIALISTENER03",b"HIALISTENER02"),raw[:-2]+b"0\n",b"{}\n"):
            with self.subTest(pin=p.pin(bad)),self.assertRaises(ValueError):recovery.record_payload(bad)

    def test_controlled_stop_missing_terminal_remains_unknown_and_deadline_unchanged(self):
        class Absent:
            deadline=time.monotonic_ns()+8_000_000
            calls=0
            def file(self,name,*,missing=False,seconds=15):
                self.calls+=1
                if not missing:raise AssertionError("stop cannot be admitted before terminal")
                return None
        gate=Absent();deadline=gate.deadline;started=time.monotonic()
        with self.assertRaises(old.UnknownOutcome):
            entry.stopped_record(gate,old,recovery,{"instance":"3"*32},b"unread-origin")
        self.assertEqual(gate.deadline,deadline);self.assertGreater(gate.calls,0)
        self.assertLess(time.monotonic()-started,0.5)

class PhysicalAndSourceControls(unittest.TestCase):
    def test_real_same_byte_inode_replacement_refuses(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);path=root/"actual";path.write_bytes(b"same original bytes")
            cap=retained.Capture(p,time.monotonic_ns()+1_000_000_000)
            cap.file(path,"actual");path.rename(root/"displaced");path.write_bytes(b"same original bytes")
            with self.assertRaises(ValueError):cap.file(path,"actual")

    def test_real_fifo_symlink_and_hardlink_refuse_without_wait(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);ordinary=root/"ordinary";ordinary.write_bytes(b"original")
            fifo=root/"fifo";os.mkfifo(fifo);link=root/"symlink";link.symlink_to(ordinary)
            hard=root/"hard";os.link(ordinary,hard)
            started=time.monotonic()
            for path in (fifo,link,hard):
                with self.subTest(kind=path.name),self.assertRaises((ValueError,OSError)):
                    retained.Capture(p,time.monotonic_ns()+1_000_000_000).file(path,path.name)
            self.assertLess(time.monotonic()-started,0.5)

    def test_changed_actual_directory_members_refuse(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);cap=retained.Capture(p,time.monotonic_ns()+1_000_000_000)
            cap.directory(root);(root/"new-file").write_bytes(b"new")
            with self.assertRaises(ValueError):cap.directory(root)

    def test_expired_capture_cannot_gain_a_new_initial_allowance(self):
        cap=retained.Capture(p,time.monotonic_ns()-1)
        with self.assertRaises(ValueError):cap.remaining()
        with self.assertRaises(ValueError):cap.check(cap.deadline)

    def test_all_seven_original_helper_bytes_and_parent_source_remain_exact(self):
        self.assertEqual(len(p.ORIGINAL_HELPERS),7)
        for name,blob in p.ORIGINAL_HELPERS.items():
            self.assertEqual(p.git((ROOT/name).read_bytes()),blob)
        self.assertEqual(p.git((ROOT/entry.PARENT).read_bytes()),"4558c56961587c93f641d3712dfc76ff4708b8b7")

    def test_original_complete_24_exchange_body_is_byte_for_byte_unchanged(self):
        old_source=(ROOT/entry.PARENT).read_text();current=(ROOT/entry.SELF).read_text()
        start='  address_raw,err,_=gate.adb('
        end='  final=installed(gate,old,built["apk"],built["elf"],"terminal");need(final==now,"same complete installed package")'
        def body(s):return s[s.index(start):s.index(end)+len(end)]
        self.assertEqual(body(old_source),body(current))
        parsed=ast.parse(current);run=next(x for x in parsed.body if isinstance(x,ast.FunctionDef) and x.name=="run")
        text=ast.get_source_segment(current,run)
        self.assertNotIn('["install"',text)
        self.assertLess(text.index("retained_reader.read_failed_v3("),text.index("selected_device("))

    def test_fixed_plan_preserves_budgets_record_policy_and_cohort(self):
        old_plan=p.document((ROOT/"examples/hia_android_aarch64/listener_v3/RECOVERY_GATE.json").read_bytes())
        new=p.document((ROOT/entry.PLAN).read_bytes())
        self.assertEqual(new["budgets"],old_plan["budgets"])
        self.assertEqual(new["record_readbacks"],old_plan["record_readbacks"])
        self.assertEqual(new["transport_attempts"],24);self.assertEqual(new["new_native_executions"],0)
        self.assertFalse(new["repeat_installation"]);self.assertEqual(new["old_sequence_24"],"UNKNOWN")
        self.assertEqual(new["previous_failed_report"],retained.FAILED_REPORT)
        self.assertEqual(new["previous_failed_content_index"],retained.FAILED_CONTENT_INDEX)

    def test_complete_current_manifest_admission_and_mutated_domain_refusal(self):
        path=ROOT/"examples/hia_android_aarch64/listener_v3/RETAINED_DEVICE_SOURCE_PINS.json"
        raw=path.read_bytes();binding,texts=entry.source_inputs(ROOT,path,sha256(raw).hexdigest())
        self.assertEqual(set(binding["files"]),set(p.SOURCE_PATHS)|{entry.PARENT_MANIFEST}|set(entry.CURRENT_PATHS))
        with tempfile.TemporaryDirectory() as t:
            bad=p.document(raw);bad["files"].pop(entry.OBSERVATION)
            x=Path(t)/"bad.json";x.write_bytes(p.canonical(bad))
            with self.assertRaises(ValueError):entry.source_inputs(ROOT,x,sha256(x.read_bytes()).hexdigest())

class CompleteTerminalRecordControls(unittest.TestCase):
    """Neutral whole-record projection fixtures; no ADB/device authority."""
    def fixture(self):
        ids = ("1"*32, "2"*32, "3"*32)
        names = ["lan-listener-"+x+"-origin.json" for x in ids]
        raw = [frame({"instance":x,"development_only":True}) for x in ids]
        data = dict(zip(names,raw))
        for suffix in ("stop","terminal"):
            data["lan-listener-"+ids[2]+"-"+suffix+".json"] = frame({"kind":suffix,"development_only":True})
        old_record = {"origin":{"instance":ids[0]},"origin_raw":raw[0],"baseline_names":{names[0]}}
        terminal = {suffix:p.pin(data["lan-listener-"+ids[2]+"-"+suffix+".json"]) for suffix in ("stop","terminal")}
        class NeutralRecords:
            def __init__(self):
                self.data=data
                self.report={"listener_origins":[{"value":{"instance":ids[i]},"record":p.pin(raw[i])} for i in (1,2)],
                    "forced_stop_record":{"origin":p.pin(raw[1]),"stop":None,"terminal":None,
                                          "missing_terminal_is_not_fabricated":True}}
                self.late_addition=False
            def adb(self,label,argv,**kwargs):
                if label=="listener-record-inventory":
                    return ("\n".join(sorted(self.data))+"\n").encode(),b"",{"returncode":0}
                if label=="actual-own-pid":return b"123\n",b"",{"returncode":0}
                raise AssertionError("no fixture process/device operation")
            def file(self,name,*,missing=False):
                value=self.data.get(name)
                if value is None and not missing:raise ValueError("required neutral record absent")
                if self.late_addition:
                    self.data["lan-listener-"+"4"*32+"-origin.json"]=frame({"extra":True})
                return value
            def save(self):pass
        return NeutralRecords(),old_record,terminal,{names[0],names[1]},123,names,ids

    def call(self,items):
        gate,old_record,terminal,names,pid,*unused=items
        return entry.terminal_listener_records(gate,old_record,recovery,terminal,names,pid)

    def test_every_observed_record_and_all_four_absences_have_terminal_read(self):
        items=self.fixture();self.call(items)
        row=items[0].report["terminal_listener_record_custody"]
        self.assertEqual(row["present_records"],5)
        self.assertEqual(row["missing_records_preserved"],4)
        self.assertEqual(len(row["records"]),9)
        self.assertTrue(row["full_initial_and_terminal_bytes_equal"])
        self.assertFalse(row["original_outcomes_reclassified"])

    def test_changed_first_origin_new_missing_outcome_or_extra_name_refuses(self):
        for kind in ("old-origin","first-origin","stop-gone","invented-terminal","extra","late-extra"):
            items=self.fixture();gate,unused,unused,unused,unused,names,ids=items
            if kind=="old-origin":gate.data[names[0]]=frame({"changed":True})
            elif kind=="first-origin":gate.data[names[1]]=frame({"changed":True})
            elif kind=="stop-gone":gate.data.pop("lan-listener-"+ids[2]+"-stop.json")
            elif kind=="invented-terminal":gate.data["lan-listener-"+ids[1]+"-terminal.json"]=frame({"invented":True})
            elif kind=="extra":gate.data["lan-listener-"+"4"*32+"-origin.json"]=frame({"extra":True})
            else:gate.late_addition=True
            with self.subTest(kind=kind),self.assertRaises(ValueError):self.call(items)

    def test_even_a_matching_pin_does_not_replace_the_original_strict_frame_parser(self):
        items=self.fixture();gate,unused,unused,unused,unused,names,unused=items
        gate.data[names[1]]=b"not a complete listener frame"
        gate.report["listener_origins"][0]["record"]=p.pin(gate.data[names[1]])
        gate.report["forced_stop_record"]["origin"]=p.pin(gate.data[names[1]])
        with self.assertRaises(ValueError):self.call(items)

class ActualRetainedPrefixControls(unittest.TestCase):
    def test_actual_original_283_files_owner_65_commands_three_lan_and_terminal_read(self):
        name=os.environ.get("HIA_RETAINED_V3_FAILED_GATE")
        if not name:raise unittest.SkipTest("actual original prefix explicitly required")
        root=Path(name);owner=Path(os.environ["HIA_RETAINED_V3_FAILED_OWNER"])
        report=p.document((root/"RESULT.json").read_bytes())
        request=p.document((owner/"request.json").read_bytes());args=request["args"]
        archive=Path(args[args.index("--build-archive")+1])
        built=p.build_inputs(archive.read_bytes(),recovery)
        unused,lan,reader=old.load_helpers(texts)
        originals={}
        folders=sorted((root/"commands").iterdir())
        for i,row in enumerate(built["declaration"]["requests"]):
            raw=(folders[27+i]/"stdout").read_bytes()
            self.assertEqual(p.pin(raw),{"bytes":row["receipt_bytes"],"sha256":row["receipt_sha256"]})
            originals[row["request_id"]]=raw
        evidence=Path(os.environ["HIA_RETAINED_V3_CONTROL_EVIDENCE"])
        output=evidence/"actual-original-prefix";output.mkdir(mode=0o700)
        # Original report metadata is used only to compare its retained record.
        # This finite readonly context grants no live daemon/device authority.
        gate=types.SimpleNamespace(deadline=time.monotonic_ns()+55_000_000_000,output=output,
                                   server=report["adb_server"],adb_binary=report["adb_binary"])
        captured=retained.read_failed_v3(p,observation,root,owner,texts[p.SOURCE_PATHS[5]],
            ROOT/p.SOURCE_PATHS[5],gate,recovery,lan,reader,built,originals)
        self.assertEqual(captured["binding"]["status"],"FAIL")
        self.assertEqual(captured["binding"]["complete_gate_files"],283)
        self.assertEqual(len(captured["binding"]["original_commands"]),65)
        self.assertEqual(len(captured["binding"]["original_lan_exchanges"]),3)
        self.assertEqual(captured["binding"]["old_sequence_24"],"UNKNOWN")
        original_deadline=captured["binding"]["original_gate_interval"]["original_deadline_ns"]
        before=captured["capture"].deadline
        terminal=retained.check_failed_v3(p,captured,gate.deadline)
        self.assertEqual(captured["capture"].deadline,before)
        self.assertEqual(captured["report"]["original_deadline_ns"],original_deadline)
        self.assertEqual(terminal["files"],292)
        self.assertFalse(terminal["old_outcome_reclassified"])
        diagnostic=[]
        for ordinal in (63,64):
            folder=folders[ordinal];row=p.document((folder/"RESULT.json").read_bytes())
            out=(folder/"stdout").read_bytes();err=(folder/"stderr").read_bytes()
            name=row["argv"][-1].removeprefix("files/")
            self.assertEqual(row["returncode"],0);self.assertEqual(err,b"")
            self.assertEqual(old.Gate.file(NeutralGate(out,err,0),name,missing=True),out)
            self.assertIsNone(observation.app_file_output(name,out,err,0,missing=True))
            with self.assertRaises(ValueError):recovery.record_payload(out)
            diagnostic.append({"ordinal":ordinal,"stdout":p.pin(out),"stderr":p.pin(err),
                               "actual_original_exit":0,"new_projection_absent":True,"old_parser_rejects":True})
        (evidence/"ACTUAL-PREFIX-CONTROL.json").write_bytes(p.canonical({
            "schema":"hepta.hia.android-retained-v3-readonly-development-control.v1",
            "actual_original_report":retained.FAILED_REPORT,"actual_content_index":retained.FAILED_CONTENT_INDEX,
            "actual_owner":retained.OWNER_REQUEST,"original_status":"FAIL","original_sequence_24":"UNKNOWN",
            "gate_files":283,"gate_bytes":13373943,"whole_retained_files_with_owner":292,
            "original_ADB_commands":65,"original_LAN_exchanges":3,"actual_original_diagnostics":diagnostic,
            "terminal_physical_read":terminal,"new_device_qualified":False,"current_ADB_server_qualified":False,
            "new_ADB_calls":0,"new_TCP_calls":0,"new_native_business_calls":0,"model_calls":0}))

if __name__=="__main__":unittest.main(verbosity=2)
