"""Execute selected Worker receipt ports against actual native compiler products."""
from __future__ import annotations
import copy
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import unittest
from tests import test_hia_worker_compiler_bound as bound_tests
from tests import test_hia_worker_compiler_product as product_tests
from tests.test_hia_mcp_job_bridge_status import FlatImage
from tests.test_hia_worker_compiler_selection import DELIVERY,EXECUTION,SHARED,SHARED_EXECUTION,wire
from tools import generate_hia_worker_compiler_report as report_owner
from tools import generate_hia_worker_compiler_receipts as receipt_owner
from tools.hia_agent_native_qualification import add_program
ROOT=Path(__file__).resolve().parents[1]
INVALID=4294967293

def packet(bundle,facts,installation,names=("transform",),*,envelope=None):
    envelope=wire([facts,installation,list(names)]) if envelope is None else envelope
    return struct.pack("<8s3Q",report_owner.INPUT_MAGIC,len(bundle),len(envelope),0)+bundle+envelope

def artifact_reference(digest):
    identifier="a-"+digest[:32]
    value={"id":identifier,"sha256":digest,"uri":"hia://artifacts/"+digest[:32]}
    if len(wire(value))!=176:raise AssertionError("ordinary artifact reference differs")
    return value

class WorkerCompilerReportSourceTests(unittest.TestCase):
    def test_four_hia_owners_match_their_authors(self):
        self.assertEqual((ROOT/report_owner.SOURCE).read_text(),report_owner.render())
        for kind,source in receipt_owner.SOURCES.items():
            self.assertEqual((ROOT/source).read_text(),receipt_owner.render(kind))

@unittest.skipUnless(os.environ.get("HIA_TEST_WORKER_COMPILER_REPORT"),
                     "requires actual native compiler and independently compiled receipt ports")
class WorkerCompilerReportNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=Path(os.environ["HIA_TEST_WORKER_COMPILER_REPORT"]).resolve(strict=True)
        parts=json.loads((cls.directory/"parts.json").read_bytes())
        cls.images={}
        cls.executables=parts["executables"]
        for name in ("report","observer","retained","receipt"):
            body=(cls.directory/(name+".flat")).read_bytes()
            if sha256(body).hexdigest()!=parts["images"][name]["sha256"]:
                raise AssertionError("native receipt image differs: "+name)
            cls.images[name]=FlatImage(body);cls.addClassCleanup(cls.images[name].close)
            executable=cls.executables[name]
            if sha256(Path(executable["path"]).read_bytes()).hexdigest()!=executable["sha256"]:
                raise AssertionError("native receipt executable differs: "+name)
        for name,expected in parts["source_sha256"].items():
            if sha256((ROOT/name).read_bytes()).hexdigest()!=expected:
                raise AssertionError("native receipt source differs: "+name)
        bound_tests.WorkerCompilerBoundNativeTests.setUpClass()
        helper=bound_tests.WorkerCompilerBoundNativeTests("runTest");helper.setUp()
        cls.addClassCleanup(helper.doCleanups)
        def actual(core=None,selected=None):
            core=helper.core if core is None else core
            config=helper.frozen(selected=selected) if selected is not None else helper.frozen()
            run,config,executable=helper.invoke(core=core,config=config)
            if run.returncode!=0:raise AssertionError("actual frozen compiler failed")
            value=bound_tests.split(run.stdout)
            exported=dict(json.loads(core),exports=["transform"])
            product_tests.WorkerCompilerProductNativeTests.check_product(helper,
                subprocess.CompletedProcess((),0,run.stdout[96:],b""),core=wire(exported),
                delivery=None if selected is None else selected.get(DELIVERY),
                execution=None if selected is None else selected.get(EXECUTION))
            obj=value["product"]["object"]
            facts={"artifact_bytes":len(obj),"artifact_sha256":sha256(obj).hexdigest(),
                "core_sha256":sha256(core).hexdigest(),"foreign_buffer_exports":[],
                "implementation_sha256":sha256(executable).hexdigest(),"input_sha256":sha256(core).hexdigest(),
                "kind":"object","machine_plan_sha256":None,"object_sha256":sha256(obj).hexdigest()}
            installation={"backend_sha256":value["product"]["selection"]["backend_sha256"]}
            return {"bundle":run.stdout,"facts":facts,"installation":installation,"value":value,
                "core":core,"configuration":config,"executable":executable}
        cls.actual=actual()
        changed=add_program(increment=9);changed["schema"]="hepta.hia.program.v8"
        cls.changed=actual(wire(changed))
        cls.profiled=actual(selected={**helper.selected,DELIVERY:SHARED,EXECUTION:SHARED_EXECUTION})

    def invoke(self,record=None,*,bundle=None,facts=None,installation=None,names=("transform",),raw=None):
        record=self.actual if record is None else record
        frame=packet(record["bundle"] if bundle is None else bundle,
            record["facts"] if facts is None else facts,
            record["installation"] if installation is None else installation,names) if raw is None else raw
        return self.images["report"].bytes_call(frame,65536,131072)

    def observed(self,record=None,**kwargs):
        count,body=self.invoke(record,**kwargs);self.assertLess(count,65536)
        value=json.loads(body)
        self.assertEqual(tuple(value),report_owner.REPORT_FIELDS)
        self.assertEqual(value["claims"],report_owner.CLAIMS)
        return value,body

    def observer(self,facts,value):
        count,body=self.images["observer"].bytes_call(wire([facts,value]),65536,131072)
        if count>=65536:return count
        self.assertEqual(count,16);self.assertEqual(body[:8],b"HIABOR01")
        return struct.unpack_from("<Q",body,8)[0]

    def retain(self,value,*,digest=None,mode=1):
        reference=artifact_reference(value["object_sha256"] if digest is None else digest)
        frame=[reference,value] if mode is None else [reference,value,mode]
        return self.images["retained"].bytes_call(wire(frame),65536,131072)

    def test_real_compiler_product_becomes_an_explicit_native_receipt(self):
        value,body=self.observed();actual=self.actual;product=actual["value"]["product"]
        self.assertEqual(value["producer"],product["selection"]["producer"])
        self.assertEqual(value["binary_inventory"],{"defined":["transform"],"undefined":[]})
        self.assertEqual(value["schema"],"hepta.hia.program.selfhost-native.v2")
        for key in report_owner.BINDINGS:self.assertEqual(value[key],actual["facts"][key])
        self.assertNotEqual(value["compiler_wire_sha256"],value["core_sha256"])
        self.assertEqual(value["compiler_wire_sha256"],product["core_sha256"])
        self.assertEqual(value["capture"]["stdin_written_bytes"],product["core_bytes"])
        self.assertEqual(value["frozen_configuration_sha256"],sha256(actual["configuration"]).hexdigest())
        self.assertEqual(self.observer(actual["facts"],value),0)
        evidence=self.directory/"observed-report";evidence.mkdir(mode=0o700,exist_ok=True)
        for name,body in (("report.json",body),("native-product.bin",actual["bundle"]),
                          ("program.o",product["object"]),("physical-facts.json",wire(actual["facts"]))):
            (evidence/name).write_bytes(body)

    def test_changed_core_and_selected_profiles_retain_real_distinct_identity(self):
        original,_=self.observed();changed,_=self.observed(self.changed);profiled,_=self.observed(self.profiled)
        self.assertNotEqual(original["object_sha256"],changed["object_sha256"])
        self.assertNotEqual(original["core_sha256"],changed["core_sha256"])
        self.assertNotEqual(original["implementation_sha256"],profiled["implementation_sha256"])
        self.assertEqual(original["object_sha256"],profiled["object_sha256"])
        self.assertEqual(profiled["producer"]["delivery_profile"],SHARED)
        self.assertEqual(profiled["producer"]["execution_profile"],SHARED_EXECUTION)
        self.assertEqual(self.observer(self.profiled["facts"],profiled),0)
        facts={**self.actual["facts"],"input_sha256":sha256(b"separately admitted structured source").hexdigest()}
        structured,_=self.observed(facts=facts)
        self.assertEqual(structured["input_sha256"],facts["input_sha256"])
        self.assertEqual(structured["core_sha256"],original["core_sha256"])

    def test_independent_physical_facts_and_installed_identity_must_match(self):
        for field in ("core_sha256","artifact_sha256","object_sha256"):
            with self.subTest(field=field):
                self.assertEqual(self.invoke(facts={**self.actual["facts"],field:"0"*64})[0],INVALID)
        for field,value in (("artifact_bytes",1),("kind","shared"),("machine_plan_sha256","0"*64),
                ("foreign_buffer_exports",["transform"]),("implementation_sha256","G"*64),("input_sha256","0"*63)):
            with self.subTest(field=field):
                self.assertEqual(self.invoke(facts={**self.actual["facts"],field:value})[0],INVALID)
        self.assertEqual(self.invoke(installation={"backend_sha256":"0"*64})[0],INVALID)

    def test_actual_inventory_and_complete_process_record_are_required(self):
        raw=self.actual["bundle"]
        selected,obj,_,_,vector,inventory=struct.unpack_from("<6Q",raw,104)
        inventory_at=256+selected+obj+vector;process_at=inventory_at+inventory
        edits=((inventory_at+8,1),(inventory_at+24,0),(inventory_at+64,0),(inventory_at+80,2),
               (process_at+8,1),(process_at+40,0),(process_at+56,1),(process_at+96,0),
               (process_at+104,0),(process_at+120,0))
        for at,value in edits:
            with self.subTest(offset=at):
                altered=bytearray(raw);struct.pack_into("<Q",altered,at,value)
                self.assertEqual(self.invoke(bundle=bytes(altered))[0],INVALID)

    def test_unknown_fields_duplicate_json_trailing_bytes_and_wrong_names_refuse(self):
        frame=packet(self.actual["bundle"],self.actual["facts"],self.actual["installation"])
        for raw in (frame+b"x",frame[:24]+struct.pack("<Q",1)+frame[32:],frame[:-1]):
            self.assertEqual(self.invoke(raw=raw)[0],INVALID)
        self.assertEqual(self.invoke(facts={**self.actual["facts"],"ignored":True})[0],INVALID)
        changed=dict(self.actual["facts"]);del changed["kind"];changed["ignored"]="object"
        self.assertEqual(self.invoke(facts=changed)[0],INVALID)
        for names in ((),("different",),("transform","transform"),("z","a")):
            self.assertEqual(self.invoke(names=names)[0],INVALID)
        duplicate=wire([self.actual["facts"],self.actual["installation"],["transform"]])
        duplicate=duplicate.replace(b'"kind":"object"',b'"kind":"object","kind":"object"')
        self.assertEqual(self.invoke(raw=packet(self.actual["bundle"],{},{},envelope=duplicate))[0],INVALID)

    def test_native_consumer_rejects_unearned_claims_profiles_and_unknown_fields(self):
        original,_=self.observed()
        edits=[(("schema",),"hepta.hia.program.selfhost.v1"),(("profile",),"wrong"),
            (("unknown",),None),(("claims","unknown"),False),(("claims","whole_native_delivery_qualified"),True),
            (("claims","hosted_cli_and_publication"),True),(("claims","python_emitter_used"),True),
            (("capture","leader_reaped"),False),(("capture","stdout_complete"),False),
            (("capture","stdin_sha256"),"0"*64),(("capture","stdout_bytes"),1),(("capture","unknown"),0),
            (("producer","kind"),"direct"),(("producer","unknown"),None),
            (("producer","execution_profile"),SHARED_EXECUTION),(("producer","qualification"),"qualified"),
            (("producer","compiler_manifest_sha256"),"Q"*64),(("binary_inventory","undefined"),["unadmitted_import"])]
        for path,replacement in edits:
            with self.subTest(path=path):
                value=copy.deepcopy(original);target=value
                for part in path[:-1]:target=target[part]
                target[path[-1]]=replacement
                self.assertNotEqual(self.observer(self.actual["facts"],value),0)
                self.assertEqual(self.retain(value)[0],INVALID)

    def test_native_report_retention_requires_the_physical_object_reference(self):
        value,_=self.observed();count,body=self.retain(value);self.assertLess(count,65536)
        self.assertEqual(json.loads(body),{**value,"commands":[],
            "object_artifact":artifact_reference(value["object_sha256"])})
        for kwargs in ({"digest":"0"*64},{"mode":None},{"mode":0}):
            self.assertEqual(self.retain(value,**kwargs)[0],INVALID)
        evidence=self.directory/"observed-report";evidence.mkdir(mode=0o700,exist_ok=True)
        (evidence/"retained-report.json").write_bytes(body)

    def test_selected_emit_result_names_the_actual_selected_backend(self):
        value,_=self.observed();reference=artifact_reference(value["object_sha256"])
        fragments=[wire(self.actual["installation"]),wire(reference),wire(reference),wire(reference),wire({"profile":value["profile"]})]
        frame=struct.pack("<8sQ",b"HIAERR01",4)+b"".join(struct.pack("<Q",len(part))+part for part in fragments)
        count,body=self.images["receipt"].bytes_call(frame,65536,131072);self.assertLess(count,65536)
        result=json.loads(body);self.assertEqual(result["codegen_backend"],"hia-selfhost")
        for key in ("adopted","external_assembler_used","linker_used"):self.assertFalse(result[key])

    def test_all_four_packed_native_ports_execute_the_same_observed_bytes(self):
        value,_=self.observed();reference=artifact_reference(value["object_sha256"])
        fragments=[wire(self.actual["installation"]),wire(reference),wire(reference),wire(reference),wire({"profile":value["profile"]})]
        frames={"report":packet(self.actual["bundle"],self.actual["facts"],self.actual["installation"]),
            "observer":wire([self.actual["facts"],value]),"retained":wire([reference,value,1]),
            "receipt":struct.pack("<8sQ",b"HIAERR01",4)+b"".join(struct.pack("<Q",len(part))+part for part in fragments)}
        for name,frame in frames.items():
            with self.subTest(port=name):
                count,expected=self.images[name].bytes_call(frame,65536,131072)
                self.assertLess(count,65536)
                source=os.memfd_create("native-worker-receipt-request",2)
                try:
                    at=0
                    while at<len(frame):at+=os.write(source,frame[at:])
                    os.fchmod(source,0o400);fcntl.fcntl(source,1033,15);os.lseek(source,0,0)
                    observed=subprocess.run([self.executables[name]["path"]],stdin=source,
                        capture_output=True,env={"PATH":""},timeout=10)
                finally:os.close(source)
                self.assertEqual((observed.returncode,observed.stderr),(0,b""))
                self.assertEqual(observed.stdout,struct.pack("<Q",count)+expected)
                unsealed=subprocess.run([self.executables[name]["path"]],input=frame,
                    capture_output=True,env={"PATH":""},timeout=10)
                self.assertEqual((unsealed.returncode,unsealed.stdout,unsealed.stderr),(2,b"",b""))
