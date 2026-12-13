"""Observe the actual immutable native compiler entry used by selected Emit."""
from __future__ import annotations
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import time
import unittest
from tests import test_hia_worker_compiler_capture as capture_tests
from tests import test_hia_worker_compiler_product as product_tests
from tests.test_hia_worker_compiler_selection import MANIFEST,PIN,wire
from tools import generate_hia_worker_compiler_bound as bound
from tools import generate_hia_worker_compiler_bound_release as release
from tools import generate_hia_worker_compiler_selection as selection
from tools.generate_hia_release_collection_release import template
from tools.hia_agent_native_qualification import add_program
ROOT=Path(__file__).resolve().parents[1]
def packet(core,names,*,deadline=None):
    return struct.pack("<8s3Q32s",bound.REQUEST_MAGIC,
        time.monotonic_ns()+15_000_000_000 if deadline is None else deadline,
        len(core),len(names),bytes(32))+core+names
def split(raw):
    if len(raw)<256 or raw[:8]!=bound.RESULT_MAGIC:raise AssertionError("missing immutable compiler observation")
    original,=struct.unpack_from("<Q",raw,8)
    names,inserted=struct.unpack_from("<2Q",raw,80)
    if not 2<=original<=8388608 or not 3<=names<=16384 or inserted not in (0,1):
        raise AssertionError("invalid Worker Core observation")
    return {"original_core_bytes":original,"original_core_sha256":raw[16:48].hex(),
      "frozen_configuration_sha256":raw[48:80].hex(),"names_json_bytes":names,
      "exports_inserted":bool(inserted),"product":product_tests.split_product(raw[96:])}
class WorkerCompilerBoundSourceTests(unittest.TestCase):
    def test_native_owners_match_their_authors(self):
        self.assertEqual((ROOT/bound.SOURCE).read_text(),bound.render())
        self.assertEqual((ROOT/bound.PACKER_SOURCE).read_text(),bound.render_packer())
        self.assertEqual((ROOT/release.RECIPE).read_bytes(),release.build_recipe().binary())
@unittest.skipUnless(os.environ.get("HIA_TEST_WORKER_COMPILER_BOUND"),"requires actual immutable native compiler entry")
class WorkerCompilerBoundNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=Path(os.environ["HIA_TEST_WORKER_COMPILER_BOUND"]).resolve(strict=True)
        parts=json.loads((cls.directory/"parts.json").read_bytes())
        cls.base=Path(parts["prerequisite_directory"]).resolve(strict=True)
        prior=json.loads((cls.base/"parts.json").read_bytes())
        cls.packer=Path(parts["packer_path"]);cls.execution_root=cls.packer.parent
        if sha256(cls.packer.read_bytes()).hexdigest()!=parts["packer_sha256"]:raise AssertionError("native bound packer differs")
        cls.runner=Path(prior["runner_path"]).read_bytes()
        if sha256(cls.runner).hexdigest()!=prior["runner_sha256"]:raise AssertionError("actual subprocess supervisor differs")
        cls.compiler=(cls.base/"hia-core-json").read_bytes()
        cls.manifest_template=json.loads((cls.base/"compiler-manifest.json").read_bytes())
        cls.sources={name:(ROOT/name).read_bytes() for name in selection.SOURCE_FILES}
        cls.worker_pin=bytes.fromhex("a5"*32)
        cls.images=[(cls.directory/"bound.flat").read_bytes(),(cls.base/"product-bind.flat").read_bytes(),(cls.base/"sha.flat").read_bytes()]
        for name,raw in zip(("bound","product-bind","sha"),cls.images,strict=True):
            if sha256(raw).hexdigest()!=parts["images"][name]["sha256"]:raise AssertionError("native image differs: "+name)
        for name,expected in parts["source_sha256"].items():
            if sha256((ROOT/name).read_bytes()).hexdigest()!=expected:raise AssertionError("bound source differs: "+name)
        cls.prefix,cls.holes,_=template(ROOT,bound.ADAPTER,bound.CALLS)
    def setUp(self):
        capture_tests.WorkerCompilerCaptureNativeTests.setUp(self)
        self.program=add_program();self.program["schema"]="hepta.hia.program.v8"
        self.core=wire(self.program);self.names=wire(["transform"])
    def frozen(self,*,selected=None,worker=None):
        return bound.frozen_config(os.fsencode(self.source_root),
            wire(self.selected if selected is None else selected),
            self.worker_pin if worker is None else worker,self.runner)
    def pack(self,configuration):
        parts=[*self.images,configuration]
        frame=struct.pack("<8s4Q",bound.PACKER_MAGIC,*map(len,parts))+b"".join(parts)
        run=subprocess.run([str(self.packer)],input=frame,capture_output=True,timeout=10)
        self.assertEqual((run.returncode,run.stderr),(0,b""))
        expected=bytearray(self.prefix+b"".join(self.images)+struct.pack("<Q",len(configuration))+configuration)
        struct.pack_into("<2Q",expected,96,len(expected),len(expected))
        for name,index in bound.CALLS:
            target=len(self.prefix)+sum(map(len,self.images[:index]))
            struct.pack_into("<i",expected,self.holes[name],target-self.holes[name]-4)
        self.assertEqual(run.stdout,expected,"complete immutable ELF bytes differ")
        return run.stdout
    def invoke(self,*,core=None,names=None,config=None,sealed=True,deadline=None,raw=None,arguments=()):
        core=self.core if core is None else core
        names=self.names if names is None else names
        config=self.frozen() if config is None else config
        executable=self.pack(config)
        request=packet(core,names,deadline=deadline) if raw is None else raw
        with ExitStack() as stack:
            def view(label,body,mode,seal=True):
                fd=os.memfd_create(label,2);stack.callback(os.close,fd)
                at=0
                while at<len(body):at+=os.write(fd,body[at:])
                os.fchmod(fd,mode)
                if seal:fcntl.fcntl(fd,1033,15)
                os.lseek(fd,0,0);return fd
            exe=view("frozen-worker-compiler",executable,0o500)
            source=view("worker-emit-core",request,0o400,sealed)
            observed=subprocess.run([f"/proc/self/fd/{exe}",*arguments],stdin=source,
                capture_output=True,pass_fds=(exe,),env={"PATH":""},timeout=18)
        self.assertEqual(observed.stderr,b"")
        return observed,config,executable
    def observed(self,**kwargs):
        run,config,executable=self.invoke(**kwargs)
        self.assertEqual(run.returncode,0)
        value=split(run.stdout);core=kwargs.get("core",self.core)
        self.assertEqual(value["original_core_bytes"],len(core))
        self.assertEqual(value["original_core_sha256"],sha256(core).hexdigest())
        self.assertEqual(value["frozen_configuration_sha256"],sha256(config).hexdigest())
        document=json.loads(core);document["exports"]=["transform"]
        product_tests.WorkerCompilerProductNativeTests.check_product(
            self,subprocess.CompletedProcess((),0,run.stdout[96:],b""),core=wire(document))
        return value,run.stdout,config,executable
    def refusal(self,**kwargs):
        run,_,_=self.invoke(**kwargs)
        self.assertIn(run.returncode,(65,74));self.assertEqual(run.stdout,b"")
    def test_actual_worker_core_reaches_the_frozen_compiler_and_retains_both_inputs(self):
        value,raw,config,executable=self.observed()
        self.assertTrue(value["exports_inserted"])
        evidence=self.directory/"observed-bound";evidence.mkdir(mode=0o700,exist_ok=True)
        for name,body in (("native-result.bin",raw),("configuration.bin",config),("core.json",self.core),("program.o",value["product"]["object"])):
            (evidence/name).write_bytes(body)
        (evidence/"observation.json").write_text(json.dumps({
            "native_executable_sha256":sha256(executable).hexdigest(),
            "original_core_sha256":value["original_core_sha256"],
            "compiler_wire_sha256":value["product"]["core_sha256"],
            "object_sha256":value["product"]["object_sha256"],
            "frozen_configuration_sha256":value["frozen_configuration_sha256"],
            "complete_subprocess_receipt":True,"all_selected_files_freshly_rechecked":True,
            "whole_native_worker_qualified":False},sort_keys=True,indent=2)+"\n")
    def test_existing_core_exports_are_preserved_without_duplicate_json_keys(self):
        original,_,_,_=self.observed()
        explicit,_,_,_=self.observed(core=wire(dict(self.program,exports=["transform"])))
        self.assertFalse(explicit["exports_inserted"])
        self.assertEqual(explicit["product"]["object"],original["product"]["object"])
        self.assertEqual(explicit["product"]["core_sha256"],original["product"]["core_sha256"])
        self.assertNotEqual(explicit["original_core_sha256"],original["original_core_sha256"])
    def test_changed_core_binds_changed_real_object(self):
        first,_,_,_=self.observed()
        program=add_program(increment=9);program["schema"]="hepta.hia.program.v8"
        second,_,_,_=self.observed(core=wire(program))
        self.assertNotEqual(first["product"]["object"],second["product"]["object"])
    def test_request_cannot_replace_the_frozen_operator_selection(self):
        raw=packet(self.core,self.names)
        for changed in (raw+wire(self.selected),raw[:32]+b"\x01"+raw[33:],raw.replace(bound.REQUEST_MAGIC,b"HIAWCP01",1)):
            self.refusal(raw=changed)
        self.refusal(arguments=("--selfhost-compiler-manifest",str(self.manifest_path)))
    def test_frozen_manifest_hash_unknown_field_and_runner_hash_refuse(self):
        self.refusal(config=self.frozen(selected={**self.selected,PIN:"0"*64}))
        self.refusal(config=self.frozen(selected={**self.selected,"ignored_compiler":True}))
        configuration=self.frozen()
        self.refusal(config=configuration[:64]+bytes(32)+configuration[96:])
    def test_malformed_or_mismatched_export_names_cannot_publish(self):
        for names in (b"[]",b'["transform","transform"]',b'["z","a"]',b'["transform",]',b'["transform\\u0000"]',b'["different"]'):
            self.refusal(names=names)
    def test_sealing_original_deadline_and_core_validation_are_required(self):
        self.refusal(sealed=False)
        self.refusal(deadline=time.monotonic_ns()-1)
        self.refusal(core=b'{"functions":[]}')
        self.refusal(core=self.core[:-2]+b"x}")
