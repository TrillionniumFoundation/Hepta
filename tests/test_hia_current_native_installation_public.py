"""Finite public interface/real FD controls; no HIA construction or installation."""
from __future__ import annotations
import ast
import copy
import errno
import inspect
import io
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import sys
import tempfile
import time
import types
import unittest
from contextlib import redirect_stdout
from unittest import mock
from tools import hia_current_native_installation as native
from tools import hia_current_installation_process_owner as long_owner
from tools import hia_selfhost_process_owner as original_owner
from tools import hia_current_long_process_owner_binding as relation
from tools import hia_current_release_source_view as sv

EVIDENCE_ROOT = None
OBSERVATIONS = []
def record(kind,value):
    OBSERVATIONS.append({"kind":kind,**value})

class CurrentNativeInstallationInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-public-native-interface-") if EVIDENCE_ROOT is None else None
        cls.root = Path(cls.temporary.name) if cls.temporary is not None else Path(EVIDENCE_ROOT)
        cls.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        cls.owner_dir = cls.root/"actual-long-owner"
        cls.owner_dir.mkdir(mode=0o700)
        cls.paths = {key:str(cls.owner_dir/name) for key,name in
            (("stdout_path","stdout.bin"),("stderr_path","stderr.bin"),("receipt_path","owner.json"))}
        cls.command = [sys.executable,"-I","-B","-c",
            "import json,os;print(json.dumps({'pid':os.getpid(),'parent':os.getppid()},sort_keys=True))"]
        cls.environment = {"HOME":os.environ["HOME"],"PATH":"","LANG":"C","LC_ALL":"C"}
        cls.implementation = sv.digest(Path(long_owner.__file__).read_bytes())
        cls.returned = long_owner.run_owned(cls.command,cwd=native.ROOT,env=cls.environment,
            **cls.paths,qualification_seconds=3600,cleanup_seconds=3)
        cls.request_raw = Path(cls.paths["receipt_path"]+".request.json").read_bytes()
        cls.receipt_raw = Path(cls.paths["receipt_path"]).read_bytes()
        cls.request,cls.receipt = relation.installation_owner_relation(cls.returned,cls.request_raw,
            cls.receipt_raw,cwd=native.ROOT,command=cls.command,environment=cls.environment,
            paths=cls.paths,implementation=cls.implementation)
        relation.require_completed_installation_owner(cls.returned,cls.receipt)
        record("actual_long_owner",{"request":sv.pin(cls.request_raw,cls.paths["receipt_path"]+".request.json"),
            "receipt":sv.pin(cls.receipt_raw,cls.paths["receipt_path"]),"returned":cls.returned,
            "actual_hia_program_executed":False,"ordinary_python_probe_only":True})

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def folder(self,name):
        path=self.root/name
        path.mkdir(mode=0o700)
        return path

    def files(self):
        return {name:(name+"-full-input").encode() for name in native.FILE_ROLES}

    def frame(self,kind="release",**changes):
        values={"kind":kind,"parent":os.getpid(),"deadline":time.monotonic_ns()+30_000_000_000,
            "descriptors":list(range(3,13)),"file_bytes":self.files(),"name":"release-1",
            "inventory":sv.inventory({"tools/a.py":{"bytes":1,"sha256":sv.digest(b"a")}})}
        if kind=="worker":
            values.update(package=(13,sv.digest(b"package")),roots=struct.pack("<Q",0),
                          config=(14,sv.digest(b"configuration")))
        values.update(changes)
        return native.frame_input(**values)

    def test_actual_long_owner_receipt_and_probe_identity(self):
        observed=json.loads(Path(self.paths["stdout_path"]).read_bytes())
        self.assertEqual(observed,{"pid":self.receipt["qualification_pid"],"parent":self.receipt["supervisor_pid"]})
        self.assertEqual(self.request["parent_pid"],os.getpid())
        self.assertEqual(self.request["deadline_ns"]-self.request["started_ns"],3600_000_000_000)
        self.assertEqual(Path(self.paths["stderr_path"]).read_bytes(),b"")
        self.assertEqual(original_owner.QUALIFICATION_SECONDS,180)
        self.assertEqual(long_owner.QUALIFICATION_SECONDS,3600)
        self.assertTrue(self.receipt["cleanup"]["observed_echild"])

    def test_complete_receipt_bytes_and_only_two_returned_fields(self):
        for change in ("extra","missing","parent","digest"):
            returned=copy.deepcopy(self.returned)
            if change=="extra":returned["fabricated"]=True
            elif change=="missing":del returned["cleanup"]
            elif change=="parent":returned["parent_pid"]+=1
            else:returned["receipt_sha256"]="0"*64
            with self.subTest(change=change),self.assertRaises(ValueError):
                relation.installation_owner_relation(returned,self.request_raw,self.receipt_raw,
                    cwd=native.ROOT,command=self.command,environment=self.environment,
                    paths=self.paths,implementation=self.implementation)

    def test_success_is_separate_from_full_raw_receipt_relation(self):
        receipt=copy.deepcopy(self.receipt)
        receipt.update(status="QUALIFICATION_FAILED",returncode=7)
        raw=sv.wire(receipt)
        returned={**receipt,"supervisor_returncode":1,"receipt_sha256":sv.digest(raw)}
        _,actual=relation.installation_owner_relation(returned,self.request_raw,raw,
            cwd=native.ROOT,command=self.command,environment=self.environment,
            paths=self.paths,implementation=self.implementation)
        with self.assertRaisesRegex(ValueError,"installation_owner_not_successful"):
            relation.require_completed_installation_owner(returned,actual)

    def test_release_frame_retains_actual_pid_and_full_five_inputs(self):
        deadline=time.monotonic_ns()+30_000_000_000
        raw=self.frame(deadline=deadline)
        values=struct.unpack("<8s15Q",raw[:128])
        self.assertEqual(values[:3],(b"HIAOWN01",os.getpid(),deadline))
        self.assertEqual(values[3:13],tuple(range(3,13)))
        self.assertEqual(values[-1],201)
        self.assertEqual(raw[128:288],b"".join(bytes.fromhex(sv.digest(self.files()[x])) for x in native.FILE_ROLES))
        self.assertEqual(raw[288:297],b"release-1")
        self.assertEqual(raw[297:305],b"HIASPI01")

    def test_worker_options_are_additional_to_original_hiawin01(self):
        base=self.frame("worker")
        self.assertEqual(base[:8],b"HIAWIN01")
        n,i=struct.unpack_from("<2Q",base,104)
        at=288+n+i
        self.assertEqual(struct.unpack_from("<8s3Q",base,at),(b"HIAWOP03",13,8,1))
        self.assertEqual(base[at+32:at+64],bytes.fromhex(sv.digest(b"package")))
        self.assertEqual(base[at+64:at+72],struct.pack("<Q",0))
        self.assertEqual(struct.unpack_from("<8sQ",base,at+72),(b"HIAWCF01",14))
        self.assertEqual(base[at+88:],bytes.fromhex(sv.digest(b"configuration")))

    def test_frames_refuse_invalid_identity_fd_alias_and_capacity(self):
        cases=({"parent":0},{"deadline":time.monotonic_ns()-1},{"descriptors":[3]*10},
               {"file_bytes":{"runner":b"only"}},{"inventory":b"invalid"},
               {"inventory":b"HIASPI01"+b"x"*(1<<20)},{"name":"bad/name"})
        for changed in cases:
            with self.subTest(changed=tuple(changed)),self.assertRaises(ValueError):
                self.frame(**changed)
        for changed in ({"package":(3,sv.digest(b"x"))},{"config":(13,sv.digest(b"x"))}):
            with self.subTest(worker=tuple(changed)),self.assertRaises(ValueError):
                self.frame("worker",**changed)

    def test_sealed_bytes_refuse_write_resize_and_close_every_fd(self):
        table=native.Descriptors()
        raw=bytes(range(256))*19
        fd=table.sealed("full-input",raw)
        before=sv.physical(os.fstat(fd))
        observations=[]
        close_error=None
        changed=[]
        try:
            self.assertEqual(os.pread(fd,len(raw)+1,0),raw)
            self.assertEqual(stat.S_IMODE(os.fstat(fd).st_mode),0o400)
            self.assertEqual(native.SEALS,15)
            for name,operation in (("write",lambda:os.write(fd,b"x")),
                    ("grow",lambda:os.ftruncate(fd,len(raw)+1)),
                    ("shrink",lambda:os.ftruncate(fd,len(raw)-1))):
                pre=sv.physical(os.fstat(fd))
                with self.assertRaises(OSError) as caught:operation()
                post=sv.physical(os.fstat(fd))
                data=os.pread(fd,len(raw)+1,0)
                observations.append({"operation":name,"errno":caught.exception.errno,
                    "before":pre,"after":post,"bytes":len(data),"sha256":sv.digest(data),
                    "seals":native.fcntl.fcntl(fd,native.fcntl.F_GET_SEALS)})
                self.assertEqual(caught.exception.errno,errno.EPERM)
                self.assertEqual(data,raw)
                self.assertEqual(observations[-1]["seals"],15)
                self.assertEqual({k:post[k] for k in pre if k not in ("st_mtime_ns","st_ctime_ns")},
                                 {k:pre[k] for k in pre if k not in ("st_mtime_ns","st_ctime_ns")})
            after=sv.physical(os.fstat(fd))
            changed=[key for key in before if before[key]!=after[key]]
            self.assertTrue(set(changed)<= {"st_mtime_ns","st_ctime_ns"})
            if changed:
                # A denied mutation can still change kernel timestamps. The
                # production full-native9 guard must refuse that actual drift.
                with self.assertRaisesRegex(ValueError,"descriptor_closure"):table.check()
            else:
                table.check()
        finally:
            try:table.close()
            except ValueError as error:close_error=repr(error)
            record("sealed_fd",{"bytes":len(raw),"sha256":sv.digest(raw),
                "initial_native9":before,"operations":observations,"changed_fields":changed,
                "production_full_native9_guard_unchanged":True,"close_error":close_error,
                "closed":table.record()["closed"]})
        if changed:
            self.assertIsNotNone(close_error)
            self.assertIn("descriptor_close",close_error)
        else:
            self.assertIsNone(close_error)
        self.assertEqual(table.record()["closed"],[fd])
        with self.assertRaises(OSError) as caught:os.fstat(fd)
        self.assertEqual(caught.exception.errno,errno.EBADF)
        # Independently require the untouched input to retain every native9
        # field and close normally, without rebasing the mutated observation.
        clean=native.Descriptors()
        clean_fd=clean.sealed("untouched-input",raw)
        try:clean.check()
        finally:clean.close()
        self.assertEqual(clean.record()["closed"],[clean_fd])
        with self.assertRaises(OSError) as caught:os.fstat(clean_fd)
        self.assertEqual(caught.exception.errno,errno.EBADF)

    def test_descriptor_failure_still_closes_all_open_descriptors(self):
        table=native.Descriptors()
        fds=[table.sealed("one",b"first"),table.sealed("two",b"second")]
        table.raw[fds[0]]=b"changed-observation"
        with self.assertRaisesRegex(ValueError,"descriptor_close"):table.close()
        self.assertEqual(table.record()["closed"],sorted(fds))
        for fd in fds:
            with self.assertRaises(OSError) as caught:os.fstat(fd)
            self.assertEqual(caught.exception.errno,errno.EBADF)

    def test_source_directory_changes_refuse_but_output_membership_is_observed(self):
        root=self.folder("directories")
        source=root/"source";output=root/"output"
        source.mkdir(mode=0o700);output.mkdir(mode=0o700)
        table=native.Descriptors()
        first=table.directory("source",source,immutable=True)
        second=table.directory("stage",output)
        (output/"product").write_bytes(b"new product")
        table.check()
        (source/"unexpected").write_bytes(b"source changed")
        with self.assertRaisesRegex(ValueError,"descriptor_close"):table.close()
        for fd in (first,second):
            with self.assertRaises(OSError):os.fstat(fd)

    def test_complete_output_observation_rejects_later_byte_change(self):
        root=self.folder("output-tree")
        path=root/"observed.bin"
        native.write_file(path,b"complete original",0o600)
        capture=sv.Capture()
        observed=native.tree_observation(capture,root,time.monotonic_ns()+30_000_000_000)
        self.assertEqual(observed["files"]["observed.bin"]["sha256"],sv.digest(b"complete original"))
        path.write_bytes(b"changed original")
        with self.assertRaisesRegex(ValueError,"input_closure"):capture.close()

    def test_real_captured_elf_executes_through_the_actual_procfd_caller(self):
        root=self.folder("procfd")
        source=root/"source";source.mkdir(mode=0o700)
        (source/"tools").mkdir(mode=0o700)
        source_ref=native.write_file(source/"tools"/"a",b"fixture-source")
        inventory=native.write_file(root/"inventory.bin",sv.inventory({"tools/a":{
            "bytes":source_ref["bytes"],"sha256":source_ref["sha256"]}}))
        capture=sv.Capture()
        tool=Path(shutil.which("true") or "/usr/bin/true").resolve(strict=True)
        binary=capture.read(tool,limit=native.OWNER_IMAGE_LIMIT)
        self.assertEqual(binary[:4],b"\x7fELF")
        program=native.write_file(root/"ordinary-tool-fixture",binary,0o500)
        files={name:native.write_file(root/(name+".bin"),(name+"-fixture").encode())
               for name in native.FILE_ROLES}
        binding=types.SimpleNamespace(capture=capture)
        view=types.SimpleNamespace(report={"source_view":str(source),"source_inventory":inventory})
        deadline=time.monotonic_ns()+30_000_000_000
        with self.assertRaisesRegex(ValueError,"native_owner_failed"):
            native.invoke_owner(binding,view,{"release_name":"probe"},"release",program,files,
                                root/"call",deadline)
        raw=capture.read(root/"call"/"NATIVE_RESULT.json")
        observed=sv.document(raw)
        self.assertEqual(observed["returncode"],0)
        self.assertEqual(observed["status"],"FAIL")
        self.assertIn("original native owner result bound differs",observed["error"])
        self.assertEqual(observed["closure"],[])
        self.assertEqual(observed["actual_parent_pid"],os.getpid())
        self.assertEqual(observed["process"]["process_group"],os.getpgrp())
        self.assertTrue(observed["executable"].startswith("/proc/self/fd/"))
        self.assertEqual(observed["descriptors"]["closed"],
                         sorted(map(int,observed["descriptors"]["before"])))
        self.assertEqual(capture.pinned(observed["stdout"]),b"")
        self.assertEqual(capture.pinned(observed["stderr"]),b"")
        memfd_policy=Path("/proc/sys/vm/memfd_noexec")
        record("actual_procfd_elf",{"tool":sv.pin(binary,tool),"private_complete_copy":program,
            "native_request":observed["request"],"native_result":sv.pin(raw,root/"call"/"NATIVE_RESULT.json"),
            "memfd_noexec_current_observation":memfd_policy.read_text().strip() if memfd_policy.exists() else None,
            "sysctl_changed":False,"memfd_flags":os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING,
            "execute_returncode":observed["returncode"],"program_is_tool_fixture":True,
            "actual_hia_program_executed":False,"installation_result_correctly_refused":True})
        capture.close()

    def test_preflight_failure_closes_actual_captured_input_in_both_entrypoints(self):
        for name,child in (("outer",False),("child",True)):
            root=self.folder("preflight-"+name)
            path=root/"INPUT.json"
            native.write_file(path,b'{"schema":"not-an-installation"}')
            closed=[]
            base=sv.Capture
            class ObservedCapture(base):
                def close(self):
                    super().close()
                    closed.append(sorted(self.records))
            output=io.StringIO()
            with mock.patch.object(native.sv,"Capture",ObservedCapture),redirect_stdout(output):
                if child:
                    rc=native.installation_child(path,root/"unused",root/"absent-request")
                else:
                    rc=native.installation_outer(path,root/"unused")
            self.assertEqual(rc,1)
            self.assertFalse((root/"unused").exists())
            self.assertIn([str(path)],closed)
            observed=sv.document(output.getvalue().encode())
            self.assertEqual(observed["status"],"FAIL")
            self.assertIsNone(observed["final_tuple"])
            record("preflight_"+name,{"returncode":rc,"closed_inputs":closed,"report":observed})

    def test_canonical_constructor_call_signatures_remain_usable(self):
        from tools import qualify_hia_selfhost as compiler
        from tools import build_hia_source_build as seed
        from tools import build_hia_installed_worker_entry as pack
        from tools import build_hia_release_owner as release
        from tools import build_hia_worker_install_owner as worker
        folder=self.root/"signature-only"
        inspect.signature(compiler.compile_stage).bind(folder,"name",folder/"B3",b"source",
                                                       output_extension=".image.bin")
        inspect.signature(compiler.invoke).bind(folder,"pack",folder/"packer",b"request")
        inspect.signature(seed._check_compile_receipt).bind({},compiler=b"compiler",source=b"source",produced=b"output")
        inspect.signature(pack._check_pack_output).bind({},b"",artifact=b"packer",source=b"request",capacity=1<<20)
        inspect.signature(seed.build).bind(folder,folder/"B3",folder/"cold",
                                            native_compiler=folder/"exec",native_compiler_sha256="0"*64)
        inspect.signature(seed._run_captured).bind(b"elf","compile",b"source",folder)
        for module in (release,worker):
            inspect.signature(module.assemble).bind(folder,folder/"B3",{},object())
        self.assertEqual(release.IMAGE_CAPACITY,worker.IMAGE_CAPACITY)
        self.assertEqual(release.OUTPUT_CAPACITY,worker.OUTPUT_CAPACITY)

    def test_original_package_observer_refuses_incomplete_or_legacy_container(self):
        for raw in (b"",b"HIASET01",b"HIAREL01"+b"\0"*56,
                    struct.pack("<8s7Q",b"HIASET01",1,0,1,64,64,0,0)):
            with self.subTest(length=len(raw)),self.assertRaises(ValueError):
                native.package_observation(raw,{},sv.Capture(),time.monotonic_ns()+30_000_000_000)

    def test_complete_request_scope_and_deadline_cannot_be_relabelled(self):
        for key,value in (("parent_pid",os.getpid()+1),("qualification_seconds",3599),
                          ("cleanup_seconds",4),("deadline_ns",self.request["deadline_ns"]+1),
                          ("cwd",str(self.root)),("implementation_sha256","0"*64),
                          ("env",{}),("command",[sys.executable,"-c","pass"])):
            request=copy.deepcopy(self.request);request[key]=value
            raw=sv.wire(request)
            receipt=copy.deepcopy(self.receipt);receipt["request_sha256"]=sv.digest(raw)
            encoded=sv.wire(receipt)
            returned={**receipt,"supervisor_returncode":0,"receipt_sha256":sv.digest(encoded)}
            with self.subTest(key=key),self.assertRaises(ValueError):
                relation.installation_owner_relation(returned,raw,encoded,cwd=native.ROOT,
                    command=self.command,environment=self.environment,paths=self.paths,
                    implementation=self.implementation)

    def test_original_hia_offsets_select_compiler_before_cold_report(self):
        from tools import generate_hia_release_owner as owner
        functions={node.name:node for node in ast.parse(owner.POLICY+"\n"+owner.DAG_POLICY).body
                   if isinstance(node,ast.FunctionDef)}
        imports=functions["dag_import"]
        offsets={}
        for branch in imports.body:
            if not isinstance(branch,ast.If):continue
            names={n.id for n in ast.walk(branch.test) if isinstance(n,ast.Name)}
            for symbol,key in (("L_COMPILER_NAME","compiler"),("L_COLD_REPORT_IMPORT","cold_report")):
                if symbol not in names:continue
                writes=[n for n in ast.walk(branch) if isinstance(n,ast.Call)
                    and isinstance(n.func,ast.Name) and n.func.id=="put"
                    and len(n.args)==3 and isinstance(n.args[1],ast.Constant) and n.args[1].value==144]
                self.assertEqual(len(writes),1)
                read=writes[0].args[2]
                self.assertEqual(ast.unparse(read.func),"uint")
                self.assertEqual(ast.unparse(read.args[0]),"s")
                offsets[key]=ast.literal_eval(read.args[1])
        self.assertEqual(offsets,{"compiler":72,"cold_report":80})
        admission=ast.unparse(functions["admission"])
        self.assertIn("uint(s, 48 + (get(w, 32) - 5) * 8)",admission)
        self.assertIn("same_input(s, w, 128 + (get(w, 32) - 5) * 32, 4096, 32)",admission)
        self.assertIn("copy(s, w, 6176, 224, 32)",ast.unparse(functions["cold_admission"]))
        self.assertIn("same_input(s, w, 224, 4096, 32)",ast.unparse(functions["member_loop"]))
        # Derive the first three slots from the actual owner's retained state,
        # then confirm how the HIA business/runner paths consume each value.
        saved={}
        for node in ast.walk(functions["inspect_initial"]):
            if not (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
                    and node.func.id=="put" and len(node.args)==3):continue
            if not isinstance(node.args[1],ast.Constant):continue
            if node.args[1].value not in (216,224,232):continue
            read=node.args[2]
            self.assertEqual(ast.unparse(read.func),"uint")
            saved[node.args[1].value]=ast.literal_eval(read.args[1])
        self.assertEqual(saved,{216:56,224:64,232:48})
        business=ast.unparse(functions["business"])
        self.assertIn("launch(o, w, get(w, 216), get(w, 144), 1, 0, 1004)",business)
        self.assertIn("launch(o, w, get(w, 216), get(w, 144), 2, 0, 1005)",business)
        self.assertIn("same_input(s, w, 160, 4096, 32)",business)
        self.assertIn("launch(o, w, get(w, 224), get(w, 144), 0, 1, get(w, 1064))",business)
        role_offsets={"runner":saved[232],"seed":saved[216],"capture":saved[224],**offsets}
        independent_order=tuple(sorted(role_offsets,key=role_offsets.__getitem__))
        self.assertEqual(independent_order,("runner","seed","capture","compiler","cold_report"))
        self.assertEqual(native.FILE_ROLES,independent_order)
        from tools import generate_hia_release_build_entry as entry
        entry_functions={node.name:node for node in ast.parse(entry.POLICY_SOURCE).body
                         if isinstance(node,ast.FunctionDef)}
        constants={}
        for node in ast.walk(entry_functions["entry_constants"]):
            if not (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
                    and node.func.id in ("put","store") and len(node.args)==3):continue
            at,value=ast.literal_eval(node.args[1]),ast.literal_eval(node.args[2])
            data=value.to_bytes(8 if node.func.id=="put" else 1,"little")
            constants.update({at+i:byte for i,byte in enumerate(data)})
        for index,name in ((1,b"hia-subprocess"),(2,b"hia-source-build"),(3,b"hia-source-capture")):
            at=2097152+45120+index*64
            self.assertEqual(bytes(constants[at+i] for i in range(len(name)+1)),name+b"\0")
        files={name:("original-HIA-"+name).encode() for name in independent_order}
        fds=list(range(31,41))
        for kind in ("release","worker"):
            raw=self.frame(kind,descriptors=fds,file_bytes=files,
                **({"package":(41,sv.digest(b"pack")),"config":(42,sv.digest(b"cfg"))} if kind=="worker" else {}))
            for key,offset in offsets.items():
                index=(offset-48)//8
                self.assertEqual(struct.unpack_from("<Q",raw,offset)[0],fds[3+index])
                digest_offset=128+index*32
                self.assertEqual(raw[digest_offset:digest_offset+32],
                                 bytes.fromhex(sv.digest(files[key])))
        altered=bytearray(self.frame(file_bytes=files))
        altered[224:256],altered[256:288]=altered[256:288],altered[224:256]
        self.assertNotEqual(altered[224:256],bytes.fromhex(sv.digest(files["compiler"])))

    def test_current_cold_projection_preserves_complete_publication_domain(self):
        from tools import generate_hia_release_owner as owner
        from tools import hia_release_current_cold as cold
        original=native.publication_model(owner)
        projected=types.SimpleNamespace(POLICY=cold.project_cold_policy(owner.POLICY,2803),
            DAG_POLICY=owner.DAG_POLICY,TEXT=owner.TEXT,RESOURCES=owner.RESOURCES)
        actual=native.publication_model(projected)
        self.assertEqual(actual["ordered_calls"],original["ordered_calls"])
        self.assertEqual(actual["names"],original["names"])
        self.assertEqual(actual["resources"],original["resources"])
        self.assertNotEqual(actual["policy_sha256"],original["policy_sha256"])
        for value in (
            types.SimpleNamespace(**{**vars(projected),"POLICY":projected.POLICY+
                "\ndef unknown_publication(o:mutbuf, w:mutbuf) -> u32:\n"
                "    return publish(o, w, 3, 4, 5, 6, 320, 7)\n"}),
            types.SimpleNamespace(**{**vars(projected),"RESOURCES":owner.RESOURCES[:-1]}),
            types.SimpleNamespace(**{**vars(projected),"TEXT":{**owner.TEXT,"COLD_NAME":b"renamed"}})):
            with self.assertRaises(ValueError):native.publication_model(value)

    def test_complete_stage_domain_refuses_missing_helpers_unknown_imports_or_duplicates(self):
        products=["member-"+str(i) for i in range(201)]+["prelude-a","prelude-b"]
        graph={"initial_products":products[:201],"all_products":products}
        helpers={"hia-source-build":{},"hia-release-cold-admit":{}}
        stage={name:{} for name in (*products,*helpers)}
        self.assertEqual(native.exact_stage_domain(graph,helpers,stage),sorted(stage))
        for changed in ({k:v for k,v in stage.items() if k!="hia-source-build"},
                        {**stage,"selfhost.image.bin":{}},
                        {**stage,"hia-release-cold-report.json":{}},
                        {**stage,"unclaimed-extra":{}}):
            with self.assertRaises(ValueError):native.exact_stage_domain(graph,helpers,changed)
        with self.assertRaises(ValueError):native.exact_stage_domain(graph,{"member-0":{}},stage)

    def test_stage_full_bytes_and_original_modes_are_enforced(self):
        root=self.folder("stage-contract")
        capture=sv.Capture()
        seed=native.write_file(root/"seed-input",b"exact-original-seed")
        resource=native.write_file(root/"resource-input",b"exact-source-resource")
        stage_dir=root/"stage";stage_dir.mkdir(mode=0o700)
        products=["m-"+str(i) for i in range(201)]+["dag-elf","dag-data"]
        graph={"initial_products":products[:201],"all_products":products}
        helpers={"hia-source-build":{"mode":0o500,"phase":1007,"sources":[],
                     "expected_complete_input":seed,"byte_relation":"complete-seed-input-equality"},
                 "source.hepta":{"mode":0o400,"phase":1302,"sources":[],
                     "expected_complete_input":resource,"byte_relation":"complete-source-view-equality"},
                 "native-derived":{"mode":0o500,"phase":4309,"sources":[],
                     "byte_relation":"native-derived-output"}}
        for name in products:
            data=b"\x7fELF-test" if name!="dag-data" else b"plain data"
            native.write_file(stage_dir/name,data,0o400 if name=="dag-data" else 0o500)
        for name,data,mode in (("hia-source-build",b"exact-original-seed",0o500),
                               ("source.hepta",b"exact-source-resource",0o400),
                               ("native-derived",b"\x7fELF-derived",0o500)):
            native.write_file(stage_dir/name,data,mode)
        deadline=time.monotonic_ns()+30_000_000_000
        stage=native.tree_observation(capture,stage_dir,deadline)["files"]
        binding=types.SimpleNamespace(capture=capture)
        view=types.SimpleNamespace(report={"relations":{"producer_graph":graph}})
        contract={"publications":helpers}
        with mock.patch.object(native,"owner_stage_contract",return_value=contract):
            result=native.observe_stage_contract(binding,view,{"files":{}},stage,deadline)
            self.assertEqual(result["expected_stage"],sorted(stage))
            wrong=copy.deepcopy(stage);wrong["dag-data"]["physical"]["st_mode"]=stat.S_IFREG|0o500
            with self.assertRaises(ValueError):
                native.observe_stage_contract(binding,view,{"files":{}},wrong,deadline)
            wrong=copy.deepcopy(helpers);wrong["hia-source-build"]["expected_complete_input"]=resource
            with mock.patch.object(native,"owner_stage_contract",return_value={"publications":wrong}):
                with self.assertRaises(ValueError):
                    native.observe_stage_contract(binding,view,{"files":{}},stage,deadline)
        capture.close()
