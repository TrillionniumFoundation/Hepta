"""Only detached read-only metadata queries and historical evidence readback."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import unittest
from unittest.mock import patch
import descriptor as d
from hepta.hia_core_api import build_profiles, BUILD_BACKENDS, BUILD_TARGETS
from hepta.hia_language_registry import language_registry,mcp_schema_projection
from hepta.hia_routes import route_inventory

class FeatureDescriptorTests(unittest.TestCase):
    def test_exact_required_and_observed_are_independent(self):
        base=d.query(d.U32,d.TARGET);ext=d.query(d.U8,d.TARGET)
        self.assertEqual(base["required_isa_features"]["features"],["FP","ASIMD"])
        self.assertEqual(base["required_isa_features"]["required_mask"],3)
        self.assertIsNone(base["historical_observed_target_features"]["feature_measurement"])
        self.assertIsNone(base["historical_observed_target_features"]["feature_gate_refusal"])
        self.assertEqual(ext["required_isa_features"]["features"],["FP","ASIMD","ASIMDDP"])
        self.assertEqual(ext["required_isa_features"]["required_mask"],0x100003)
        o=ext["historical_observed_target_features"]
        self.assertEqual(o["feature_measurement"]["raw_mask"],0xeffffffb)
        self.assertEqual(o["feature_gate_refusal"]["feature_measurement"]["raw_mask"],0x8fb)
        self.assertEqual(o["feature_gate_refusal"]["actual_target_calls"],0)
        self.assertEqual(o["feature_gate_refusal"]["same_historical_elf"],
                         ext["exact_source_evidence"]["linked_elf_sha256"])
        for row in (base,ext):
            self.assertEqual(row["target"],d.TARGET)
            self.assertEqual(row["object_format"],"ELF64 little-endian ET_REL, machine183, e_flags0")
            self.assertEqual(row["historical_observed_target_features"]["successful_actual_calls"],480)
            for k in ("current_execution_authority","ordinary_build_selector_available",
                      "runtime_dispatch_registered","installed_profile","physical_hardware_observed",
                      "target_inferred_from_ELF_header","ordinary_registry_projection_changed",
                      "default_selected","automatic_fallback"):
                self.assertIs(row[k],False,k)
        self.assertEqual(d.inventory(),json.loads((d.HERE/"descriptor.json").read_bytes()))
        base["required_isa_features"]["features"].append("invented")
        self.assertEqual(d.query(d.U32,d.TARGET)["required_isa_features"]["features"],["FP","ASIMD"])

    def test_explicit_profile_target_query_refusals(self):
        bad=[]
        for profile in (d.U32,d.U8):
            for target in ("aarch64-linux-android","arm64-apple-macos13","x86_64-unknown-linux-gnu",
                           "arm64-unknown-linux-gnu","aarch64-none-linux-gnu","",None,{"target":d.TARGET}):
                bad.append((profile,target))
        for profile in ("native","aarch64-direct","HNDOT801","hepta.hia.experimental.arm64.packed-dot8u8-exact-dotprod.v2",
                        "",True,None,[d.U8]):
            bad.append((profile,d.TARGET))
        self.assertEqual(len(bad),24)
        for profile,target in bad:
            with self.subTest(profile=profile,target=target),self.assertRaises(d.DescriptorRejected):
                d.query(profile,target)

    def test_exact_word_classifier_refusals(self):
        raws={p:struct.pack("<"+"I"*len(d.PINS[p]["words"]),*d.PINS[p]["words"]) for p in (d.U32,d.U8)}
        for p,raw in raws.items():
            self.assertEqual(d.classify_text(p,d.TARGET,raw)["required_mask"],d.PINS[p]["required_mask"])
            other=d.U8 if p==d.U32 else d.U32
            changed=bytearray(raw);changed[0]^=1
            for label,text in (("cross-profile",raws[other]),("truncated",raw[:-4]),
                               ("trailing",raw+b"\0"*4),("mutant",bytes(changed)),
                               ("mutable",bytearray(raw))):
                with self.subTest(profile=p,control=label),self.assertRaises(d.DescriptorRejected):
                    d.classify_text(p,d.TARGET,text)
        # An unknown or signed instruction cannot be silently accepted merely
        # because it might demand the same feature in some other ISA profile.
        wrong=bytearray(raws[d.U8]);struct.pack_into("<I",wrong,12,0x4e829420)
        with self.assertRaises(d.DescriptorRejected):d.classify_text(d.U8,d.TARGET,bytes(wrong))

    def test_exact_metadata_tamper_refusals(self):
        row=d.query(d.U8,d.TARGET);wire=d.canonical(row)
        self.assertEqual(d.check_descriptor(d.U8,d.TARGET,wire),
                         {"metadata_exact":True,"execution_authority_granted":False})
        changes=(
            ("wrong-required-mask",lambda x:x["required_isa_features"].update(required_mask=3)),
            ("wrong-namespace",lambda x:x["required_isa_features"].update(namespace="android-hwcap")),
            ("missing-dotprod",lambda x:x["required_isa_features"].update(features=["FP","ASIMD"])),
            ("invented-hwcap",lambda x:x["historical_observed_target_features"]["feature_measurement"].update(raw_mask=3)),
            ("invented-physical",lambda x:x.update(physical_hardware_observed=True)),
            ("wrong-target",lambda x:x.update(target="aarch64-linux-android")),
            ("wrong-source",lambda x:x["exact_source_evidence"].update(source_sha256="0"*64)),
            ("wrong-object",lambda x:x["exact_source_evidence"].update(object_sha256="0"*64)),
            ("wrong-proof",lambda x:x["exact_source_evidence"].update(proof_all_input_unsat_obligations=0)),
            ("wrong-historical-elf",lambda x:x["historical_observed_target_features"]["feature_gate_refusal"].update(same_historical_elf="0"*64)),
            ("wrong-no-call",lambda x:x["historical_observed_target_features"]["feature_gate_refusal"].update(actual_target_calls=1)),
            ("authority",lambda x:x.update(current_execution_authority=True)),
            ("runtime-registration",lambda x:x.update(runtime_dispatch_registered=True)),
            ("ordinary-build",lambda x:x.update(ordinary_build_selector_available=True)),
            ("fallback",lambda x:x.update(automatic_fallback=True)),
            ("unknown-field",lambda x:x.update(unreviewed_field=True)))
        for label,change in changes:
            mutant=copy.deepcopy(row);change(mutant)
            with self.subTest(control=label),self.assertRaises(d.DescriptorRejected):
                d.check_descriptor(d.U8,d.TARGET,d.canonical(mutant))
        for mutated in (d.canonical(d.query(d.U32,d.TARGET)),wire+b"\n",bytearray(wire),b""):
            with self.assertRaises(d.DescriptorRejected):d.check_descriptor(d.U8,d.TARGET,mutated)

    def test_baseline_never_fabricates_measured_guest_features(self):
        row=d.query(d.U32,d.TARGET)
        row["historical_observed_target_features"]["feature_measurement"]=d.query(d.U8,d.TARGET)["historical_observed_target_features"]["feature_measurement"]
        with self.assertRaises(d.DescriptorRejected):d.check_descriptor(d.U32,d.TARGET,d.canonical(row))

    def test_old_registry_and_mcp_projection_unchanged_without_execution(self):
        paths=tuple(d.ROOT/"docs"/x for x in ("HIA_LANGUAGE_REGISTRY.json","HIA_LANGUAGE_REGISTRY.md","HIA_MCP_SCHEMA_PROJECTION.json"))
        digest=lambda p:sha256(p.read_bytes()).hexdigest()
        before_files=tuple(map(digest,paths))
        with patch.object(subprocess,"Popen",side_effect=AssertionError("detached metadata launched a process")), \
             patch("hepta.hia_program_native.emit_program_machine",side_effect=AssertionError("ordinary x64 emitted")), \
             patch("hepta.hia_program_aarch64_direct.emit_program_aarch64_direct",side_effect=AssertionError("ordinary A64 emitted")), \
             patch("hepta.hia_program_selfhost.build_program_selfhost",side_effect=AssertionError("selfhost compiled")):
            before=(language_registry(),mcp_schema_projection(),build_profiles(),route_inventory())
            d.inventory()
            after=(language_registry(),mcp_schema_projection(),build_profiles(),route_inventory())
        self.assertEqual(before,after)
        self.assertEqual(before_files,tuple(map(digest,paths)))
        self.assertEqual(after[1],json.loads(paths[2].read_bytes()))
        self.assertEqual(tuple(after[2]),BUILD_BACKENDS)
        self.assertEqual(len(after[2]),8)
        self.assertEqual(len(BUILD_TARGETS),4)
        for row in after[2].values():
            self.assertFalse(row["target_selects_backend"])
            self.assertFalse(row["native_execution_qualified"])
        self.assertFalse(after[0]["authority"]["registry_grants_execution"])
        self.assertFalse(after[0]["authority"]["registry_grants_admission"])
        self.assertNotIn(d.U32,after[2]);self.assertNotIn(d.U8,after[2])
        gen=json.loads(paths[0].read_bytes())
        print("OLD_PROJECTION_PRESERVED",json.dumps({"live_registry_sha256":after[0]["registry_sha256"],
            "generated_registry_sha256":gen["registry_sha256"],"live_generated_registry_equal":gen==after[0],
            "generated_registry_file_sha256":before_files[0],"generated_reference_file_sha256":before_files[1],
            "generated_mcp_projection_file_sha256":before_files[2],"mcp_projection_equal":True,
            "ordinary_build_selectors":list(BUILD_BACKENDS),"ordinary_targets":list(BUILD_TARGETS),
            "query_grants_execution":False},sort_keys=True))

if __name__=="__main__":unittest.main()
