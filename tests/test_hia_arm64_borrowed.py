"""Source-only borrowed ABI controls. Synthetic rows confer no native qualification."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from hepta.hia_arm64_borrowed import (
    TARGETS, MAX_EXTENT, Arm64BorrowedRejected, borrowed_object_profile,
    build_arm64_borrowed_object, emit_arm64_borrowed_object, publish_arm64_borrowed_object)
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_program import verify_program
from tools.hia_arm64_borrowed_fixtures import (
    fixtures, fixture_files, initial, expected_buffers, CAPACITY, GUARD)
from tools.hia_arm64_borrowed_observation import validate_borrowed_observer
from tools.qualify_hia_macos_arm64_scalar import macho_function
from tools.qualify_hia_android_arm64_scalar import elf_function
ROOT=Path(__file__).resolve().parents[1]


def synthetic_output(target, workload, texts):
    """Parser fixture only: no emitter, target or native owner is invoked."""
    lines=[]
    for phase in ("before","after"):
        for index,text in enumerate(texts):
            address=0x100000+index*0x10000
            if target==TARGETS[0]:
                lines.append(f"mapping {index} {phase} {address} 65536 {address} 65536 5 7 0 1 0 2")
            else:
                lines.append(f"mapping {index} {phase} {address:016x} {len(text):016x} {address:016x} {address+65536:016x} r-xp")
            lines.append(f"text {index} {phase} "+text.hex())
        if phase=="before":
            for index,case in enumerate(case for item in workload for case in item["cases"]):
                bases=[0x800000,0x800000+CAPACITY]
                def memory(which,contents):
                    return f"memory {index} {which} "+" ".join(
                        f"{bases[b]:016x} {CAPACITY:016x} {raw.hex()}" for b,raw in enumerate(contents))
                lines.append(memory("before",[initial(0),initial(1)]))
                args=[bases[x["buffer"]]+GUARD+x["offset"] if type(x) is dict else x for x in case["arguments"]]
                args += [0]*(6-len(args))
                lines.append(f"arguments {index} "+" ".join(f"{x:016x}" for x in args))
                observation=[case["expected"],0x10000,0x10000,
                    *[0x13579bdf24680000|x for x in range(19,30)],0x1234,0x1234]
                lines.append(f"case {index} {case['expected']:016x} "+" ".join(f"{x:016x}" for x in observation))
                lines.append(memory("after",expected_buffers(case)))
    return "\n".join(lines)+"\n"


class BorrowedObjectSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workload=fixtures()
        cls.images={(target,item["name"]):emit_arm64_borrowed_object(
            verify_program(item["document"]),target=target,
            foreign_buffer_exports=((item["name"],item["extent"]),))
            for target in TARGETS for item in cls.workload}

    def test_same_core_text_separate_objects_and_closed_internal_calls(self):
        for item in self.workload:
            mac=self.images[TARGETS[0],item["name"]];android=self.images[TARGETS[1],item["name"]]
            self.assertEqual(mac.text_bytes,android.text_bytes)
            self.assertNotEqual(mac.object_bytes,android.object_bytes)
            self.assertNotEqual(mac.profile,android.profile)
            for image,reader in ((mac,macho_function),(android,elf_function)):
                self.assertEqual(reader(image.object_bytes,item["name"],len(image.text_bytes)),image.text_bytes)
                self.assertEqual(image.exports,(item["name"],))
                words=struct.unpack("<"+"I"*(len(image.text_bytes)//4),image.text_bytes)
                calls=[(i*4,w) for i,w in enumerate(words) if w&0xfc000000==0x94000000]
                self.assertEqual(len(calls),2)
                for at,word in calls:
                    delta=word&0x3ffffff
                    if delta&(1<<25):delta-=1<<26
                    self.assertTrue(0<=at+4*delta<len(image.text_bytes))
                self.assertEqual(image.text_bytes[-8:],b"\0\0\x20\xd4\xff\xff\xff\x17")

    def test_original_scalar_contract_stays_closed(self):
        item=self.workload[0];checked=verify_program(item["document"])
        for emit in (emit_macos_arm64_scalar_object,emit_android_arm64_scalar_object):
            with self.assertRaises(ValueError):emit(checked)
            with self.assertRaisesRegex(ValueError,"foreign-buffer"):
                emit(checked,foreign_buffer_exports=((item["name"],32),))

    def test_selections_refuse_before_admission_and_publication(self):
        name=self.workload[0]["name"]
        invalid=[{"target":"aarch64-unknown-linux-gnu","foreign_buffer_exports":((name,32),)},
            *[{"target":TARGETS[0],"foreign_buffer_exports":x}
              for x in ([],((name,True),),((name,0),),((name,MAX_EXTENT+1),),((name,32),(name,32)))],
            {"target":TARGETS[0],"foreign_buffer_exports":((name,32),),"machine_plan":{}}]
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/"program.o"
            for selection in invalid:
                with self.subTest(selection=selection),patch("hepta.hia_arm64_borrowed.verify_program") as admitted:
                    with self.assertRaises(ValueError):build_arm64_borrowed_object({},output,**selection)
                    admitted.assert_not_called();self.assertFalse(output.exists())
            with patch.dict(os.environ,{"HEPTA_HIA_CORE_MANIFEST":"/not-an-installation"}):
                with patch("hepta.hia_arm64_borrowed.verify_program") as admitted:
                    with self.assertRaises(ValueError):
                        build_arm64_borrowed_object({},output,target=TARGETS[0],foreign_buffer_exports=((name,32),))
                    admitted.assert_not_called()

    def test_admitted_cycles_other_schema_and_explicit_scalar_contract_refuse(self):
        item=self.workload[0]
        mutants=[]
        cycle=deepcopy(item["document"])
        cycle["functions"][0]["blocks"][-1]["term"]={"op":"jump","target":"error","args":[]}
        mutants.append((cycle,"cyclic"))
        scalar=deepcopy(item["document"]);scalar["exports"]=[];mutants.append((scalar,"primitive v8"))
        older=deepcopy(item["document"]);older["schema"]="hepta.hia.program.v7";mutants.append((older,"primitive v8"))
        for doc,message in mutants:
            checked=verify_program(doc)
            with self.assertRaisesRegex(Arm64BorrowedRejected,message):
                emit_arm64_borrowed_object(checked,target=TARGETS[0],foreign_buffer_exports=((item["name"],32),))

    def test_extra_functions_stack_arguments_and_loader_names_refuse(self):
        item=self.workload[-1];doc=deepcopy(item["document"])
        extra=deepcopy(doc["functions"][0]);extra["name"]="extra";doc["functions"].append(extra)
        with self.assertRaisesRegex(Arm64BorrowedRejected,"one primitive"):
            emit_arm64_borrowed_object(verify_program(doc),target=TARGETS[0],foreign_buffer_exports=((item["name"],32),))
        doc=deepcopy(item["document"]);fn=doc["functions"][0]
        for index in range(4):
            value={"name":"extra"+str(index),"type":"u64"}
            fn["params"].append(value);fn["blocks"][0]["params"].append(dict(value))
        with self.assertRaisesRegex(Arm64BorrowedRejected,"register-only"):
            emit_arm64_borrowed_object(verify_program(doc),target=TARGETS[0],foreign_buffer_exports=((item["name"],32),))
        for name in ("main","_start","abort","__hia_private"):
            doc=deepcopy(item["document"]);doc["functions"][0]["name"]=name
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(Arm64BorrowedRejected,"export name"):
                    build_arm64_borrowed_object(doc,Path(tmp)/"never.o",target=TARGETS[0],
                                               foreign_buffer_exports=((name,32),))

    def test_admitted_allocation_and_non_u32_returns_stay_outside_profile(self):
        item=self.workload[-1]
        doc=deepcopy(item["document"]);fn=doc["functions"][0]
        fn["effects"]=["alloc","trap"]
        fn["blocks"][0]["ops"]=[
            {"op":"const","args":[],"out":[{"name":"size","type":"usize"}],"attrs":{"value":1}},
            {"op":"buffer.new","args":["size"],"out":[{"name":"owner","type":"buffer"}],"attrs":{}},
            {"op":"owner.drop","args":["owner"],"out":[],"attrs":{}}]
        checked=verify_program(doc)
        with self.assertRaisesRegex(Arm64BorrowedRejected,"allocation"):
            emit_arm64_borrowed_object(checked,target=TARGETS[0],foreign_buffer_exports=((item["name"],32),))
        doc=deepcopy(item["document"]);fn=doc["functions"][0]
        fn["returns"]=["u64"];fn["params"][1]["type"]="u64";fn["blocks"][0]["params"][1]["type"]="u64"
        checked=verify_program(doc)
        with self.assertRaisesRegex(Arm64BorrowedRejected,"u32 result"):
            emit_arm64_borrowed_object(checked,target=TARGETS[0],foreign_buffer_exports=((item["name"],32),))

    def test_reverified_image_custody_and_new_path_publication(self):
        item=self.workload[0];checked=verify_program(item["document"]);image=self.images[TARGETS[0],item["name"]]
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/"program.o"
            mutants=[replace(image,text_bytes=image.text_bytes[:-1]+b"\0"),
                replace(image,object_bytes=image.object_bytes[:-1]+b"\1"),replace(image,target=TARGETS[1]),
                replace(image,foreign_buffer_exports=((item["name"],32),)),replace(image,source_snapshot_sha256="0"*64)]
            for mutated in mutants:
                with self.assertRaises(ValueError):publish_arm64_borrowed_object(mutated,program=checked,output=output)
                self.assertFalse(output.exists())
            receipt=publish_arm64_borrowed_object(image,program=checked,output=output)
            self.assertEqual(output.read_bytes(),image.object_bytes)
            self.assertFalse(receipt["mcp_producer_available"]);self.assertFalse(receipt["native_execution_established"])
            with self.assertRaises(ValueError):publish_arm64_borrowed_object(image,program=checked,output=output)

    def test_no_external_process_and_detached_non_default_descriptor(self):
        item=self.workload[0]
        with patch("subprocess.Popen",side_effect=AssertionError("external process")):
            for target in TARGETS:
                self.assertTrue(emit_arm64_borrowed_object(verify_program(item["document"]),target=target,
                    foreign_buffer_exports=((item["name"],32),)).text_bytes)
        from hepta.hia_routes import route_inventory
        from hepta.hia_core_api import BUILD_BACKENDS
        routes=[x for x in route_inventory()["backends"] if "borrowed-bytes-object-hosted" in x["backend"]]
        self.assertEqual(len(routes),2)
        for row in routes:
            self.assertNotIn(row["backend"],BUILD_BACKENDS)
            self.assertFalse(row["cli_build_selector_available"])
            self.assertFalse(row["mcp_producer_available"])
            self.assertFalse(row["default_profile_selected"])
        self.assertEqual(len(fixture_files()),10)
        self.assertEqual(sum(len(x["cases"]) for x in fixtures()),23)
        info=borrowed_object_profile(TARGETS[0]);info["opcodes"].clear()
        self.assertTrue(borrowed_object_profile(TARGETS[0])["opcodes"])
        for target in TARGETS:
            info=borrowed_object_profile(target)
            for key in ("default_profile_selected","heap_allocation","resource_escape","backend_refinement_proved"):
                self.assertFalse(info[key])


class BorrowedObservationSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workload=fixtures()
        cls.texts=[b"\xc0\x03\x5f\xd6"]*len(cls.workload)  # Synthetic parser input.

    def check_rejected(self,lines,target):
        with self.assertRaises(ValueError):
            validate_borrowed_observer("\n".join(lines)+"\n",self.workload,self.texts,target)

    def test_complete_synthetic_rows_both_os_scopes(self):
        for target in TARGETS:
            result=validate_borrowed_observer(synthetic_output(target,self.workload,self.texts),
                                               self.workload,self.texts,target)
            self.assertEqual(result["abi_statuses_observed"],[0,1,2,3,4])
            self.assertTrue(result["whole_caller_buffers_observed_before_after"])
            self.assertFalse(result["allocator_or_full_lifecycle_qualified"])

    def test_missing_duplicate_and_reordered_memory_or_arguments_refuse(self):
        for target in TARGETS:
            lines=synthetic_output(target,self.workload,self.texts).splitlines()
            at=next(i for i,line in enumerate(lines) if line.startswith("memory "))
            for changed in (lines[:at]+lines[at+1:],lines[:at]+[lines[at]]+lines[at:],
                    lines[:at]+[lines[at+1],lines[at]]+lines[at+2:],lines[:at+1]+lines[at+2:]):
                self.check_rejected(changed,target)

    def test_every_buffer_payload_and_both_canaries_are_bound(self):
        for target in TARGETS:
            original=synthetic_output(target,self.workload,self.texts).splitlines()
            at=next(i for i,line in enumerate(original) if line.startswith("memory 0 after "))
            for buffer in range(2):
                for offset in (0,GUARD-1,GUARD,GUARD+4095,CAPACITY-1):
                    lines=original.copy();words=lines[at].split();raw=bytearray.fromhex(words[5+3*buffer])
                    raw[offset]^=1;words[5+3*buffer]=raw.hex();lines[at]=" ".join(words)
                    self.check_rejected(lines,target)

    def test_argument_words_and_complete_caller_ranges_cannot_be_rebound(self):
        for target in TARGETS:
            original=synthetic_output(target,self.workload,self.texts).splitlines()
            for prefix,column in (("arguments 0 ",2),("memory 0 before ",3),("memory 0 after ",4)):
                lines=original.copy();at=next(i for i,line in enumerate(lines) if line.startswith(prefix))
                words=lines[at].split();words[column]=f"{int(words[column],16)+16:016x}";lines[at]=" ".join(words)
                self.check_rejected(lines,target)

    def test_original_text_mapping_sp_x18_and_callee_save_refusals_remain(self):
        for target in TARGETS:
            original=synthetic_output(target,self.workload,self.texts).splitlines()
            for column in (2,4,5,6,17,18):
                lines=original.copy();at=next(i for i,line in enumerate(lines) if line.startswith("case 0 "))
                words=lines[at].split();words[column]=f"{int(words[column],16)^1:016x}";lines[at]=" ".join(words)
                self.check_rejected(lines,target)
            for prefix in ("text 0 before ","mapping 0 after "):
                lines=original.copy();at=next(i for i,line in enumerate(lines) if line.startswith(prefix))
                lines[at]=lines[at][:-1]+"9";self.check_rejected(lines,target)

    def test_original_assembly_and_os_mapping_observers_preserved(self):
        pins={"macos_arm64_scalar_observer.S":"5f1b9b777c5821d80205b826f1dc84eebd2b55c7a4a4ee82b6ad02525bf4f6f0",
              "android_arm64_scalar_observer.S":"2a449cd7c0f10fa6ae6f232feee20eb9b2731adcadc33fec16c7f3997643eb2f"}
        for name,digest in pins.items():
            self.assertEqual(sha256((ROOT/"tools"/name).read_bytes()).hexdigest(),digest)
        for os_name,marker in (("macos","\n#endif"),("android","\nint observer_main")):
            old=(ROOT/"tools"/(os_name+"_arm64_scalar_observer.c")).read_text()
            new=(ROOT/"tools"/(os_name+"_arm64_borrowed_observer.c")).read_text()
            start=old.index("static void loaded(");end=old.index(marker,start)
            self.assertIn(old[start:end],new)

    def test_unknown_target_or_modified_frozen_reference_refuse(self):
        raw=synthetic_output(TARGETS[0],self.workload,self.texts)
        with self.assertRaises(ValueError):validate_borrowed_observer(raw,self.workload,self.texts,"linux")
        workload=deepcopy(self.workload);workload[0]["cases"][0]["expected"]^=1
        with self.assertRaises(ValueError):validate_borrowed_observer(raw,workload,self.texts,TARGETS[0])



class BorrowedQualifierSourceTests(unittest.TestCase):
    def test_prepare_cli_produces_exact_shared_inputs_and_refuses_replay(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            prepared=root/"shared"
            command=[sys.executable,"-I","-B",str(ROOT/"tools/qualify_hia_macos_arm64_borrowed.py"),
                     "--prepare-fixtures",str(prepared)]
            completed=subprocess.run(command,capture_output=True,timeout=30)
            self.assertEqual(completed.returncode,0,completed.stderr.decode())
            self.assertEqual({p.name:p.read_bytes() for p in prepared.iterdir()},fixture_files())
            before={p.name:p.read_bytes() for p in prepared.iterdir()}
            refused=subprocess.run(command,capture_output=True,timeout=30)
            self.assertNotEqual(refused.returncode,0)
            self.assertEqual({p.name:p.read_bytes() for p in prepared.iterdir()},before)
            mixed=root/"mixed"
            refused=subprocess.run(command[:-1]+[str(mixed),"--expected-commit","0"*40],
                                   capture_output=True,timeout=30)
            self.assertNotEqual(refused.returncode,0)
            self.assertFalse(mixed.exists())

    def test_refuses_wrong_physical_os_before_output_or_target_command(self):
        from tools import qualify_hia_macos_arm64_borrowed as mac
        from tools import qualify_hia_android_arm64_borrowed as android
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            with patch.object(mac.sys,"platform","linux"),patch.object(mac.platform,"machine",return_value="x86_64"):
                with patch.object(mac,"run_bounded",side_effect=AssertionError("native command")):
                    with self.assertRaisesRegex(ValueError,"actual native macOS"):
                        mac.main(["--expected-commit","0"*40,"--fixtures",str(root/"fixtures"),
                                  "--output",str(root/"mac-output")])
            self.assertFalse((root/"mac-output").exists())
            with patch.object(android.sys,"platform","darwin"),patch.object(android.platform,"machine",return_value="arm64"):
                with self.assertRaisesRegex(ValueError,"actual operator Linux"):
                    android.main(["--source-manifest",str(root/"no-source"),"--source-tree","0"*40,
                         "--tool-device-manifest",str(root/"no-tools"),"--fixtures",str(root/"fixtures"),
                         "--output",str(root/"android-output"),
                         "--device-directory","/data/local/tmp/hepta-hia-android-a6095-borrowed-control-0001"])
            self.assertFalse((root/"android-output").exists())


if __name__=="__main__":
    unittest.main()
