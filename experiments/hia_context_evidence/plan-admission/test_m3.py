"""Local checks. This code never installs a producer and never invokes emitted code."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from copy import deepcopy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import m3


class Local(unittest.TestCase):
    def test_route_declarations(self):
        from hepta import (hia_module_compiler_v9_generation_producer as direct,
                           hia_module_compiler_v9_generation_core_producer as core,
                           hia_module_compiler_v9_generation_json_producer as native)
        for name,policy in (("m3",direct),("m3-core",core),("m3-json",native)):
            self.assertEqual(m3.profile(name),policy.WORKER_PROFILE)
            self.assertEqual(m3.installation(name),policy.PROFILE)
            self.assertIs(policy.scope()["execution_authority"],False)
        self.assertEqual(direct.module.IMAGE_SHA,m3.IMAGE)
        self.assertEqual(m3.git_source(root)["head"],"0ef53ce37e3faf910b85c13d7d74c731cc16f481")

    def test_bad_pin_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            x=Path(directory)/"unselected.json"
            x.write_bytes(b"{}")
            args=SimpleNamespace(manifest=x,manifest_sha256="0"*64,route="m3")
            with self.assertRaisesRegex(m3.Stop,"manifest-pin"):
                m3.operator_manifest(args)

    def test_unselected_manifest_rejected_at_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            x=Path(directory)/"unselected.json"
            x.write_bytes(b"{}")
            for route in m3.ROUTES:
                with self.subTest(route=route):
                    args=["--selfhost-module-profile",m3.profile(route),
                          "--selfhost-compiler-manifest",str(x),
                          "--selfhost-compiler-sha256",m3.sha(x.read_bytes()),"--installation-manifest"]
                    with self.assertRaisesRegex(m3.Stop,"worker-exit-2"):
                        m3.invoke(root,args,b"")

    def test_actual_worker_rejects_public_override(self):
        pins=m3.invoke(root,["--installation-manifest"],b"")
        self.assertEqual(pins["catalog_sha256"],m3.CATALOG)
        with tempfile.TemporaryDirectory() as folder:
            argv=["--state-root",str(Path(folder)/"state"),"--request-json-stdin"]
            for name in ("worker","backend","catalog"):
                argv+=["--expected-"+name+"-sha256",pins[name+"_sha256"]]
            admin={"installation":pins,"mode":"direct-local-test"}
            req=m3.request(admin,"hia_describe",m3.SWITCH)
            report=m3.invoke(root,argv,m3.wire(req)+b"\n")
            reply=m3.response(admin,req,report)
            self.assertEqual(reply["status"],"rejected")
            self.assertEqual(reply["error"]["code"],"E_HIA_SCHEMA")
            changed=deepcopy(req)
            changed["request_sha256"]="0"*64
            with self.assertRaisesRegex(m3.Stop,"response-binding"):
                m3.response(admin,changed,report)

    def test_static_original_core_and_programs(self):
        from hepta.hia_program import verify_program
        from hepta.hia_module_compiler_v9_generation_producer import ModuleV9GenerationProducer
        from hepta.hia_module_compiler_v9_generation_core_producer import ModuleV9GenerationCoreProducer
        from hepta.hia_module_compiler_v9_generation_json_producer import ModuleV9GenerationJsonProducer
        observed=json.loads((HERE/"core-check.json").read_bytes())
        self.assertFalse(observed["m3"] or observed["emitted"])
        for p in observed["programs"].values():
            v=verify_program(p)
            for producer in (ModuleV9GenerationProducer,ModuleV9GenerationCoreProducer,ModuleV9GenerationJsonProducer):
                self.assertEqual(producer.require_core(v).sha256,m3.digest(p))
        self.assertEqual(observed["behavior"]["checked"],256)
        self.assertEqual(observed["refused_by_client"]["after"],[1])

    def test_plan_is_valid_for_the_direct_encoder(self):
        from hepta.hia_program_native import validate_block_layout_plan
        from hepta.hia_program import verify_program
        observed=json.loads((HERE/"core-check.json").read_bytes())
        checked=verify_program(observed["programs"]["revised"])
        plan=json.loads((discovery/"evidence/summary.json").read_bytes())["plan"]
        plan["core_sha256"]=checked.sha256
        self.assertEqual(validate_block_layout_plan(checked,plan),plan)

    def test_real_archived_objects(self):
        import base64
        summary=json.loads((discovery/"evidence/summary.json").read_bytes())
        with gzip.open(discovery/"evidence/transcript.json.gz") as f:
            calls=json.load(f)
        matched=0
        for call in calls:
            req=call["request"]
            if req["tool"]!="hia_read":
                continue
            identity=req["arguments"]["artifact"]["sha256"]
            for sample in summary["builds"].values():
                if sample["object_sha256"]==identity:
                    body=base64.b64decode(call["report"]["response"]["result"]["content"],validate=True)
                    info=m3.object_info(body)
                    self.assertEqual(info,{k:sample[k] for k in ("object_sha256","text_bytes","object_bytes")})
                    with self.assertRaisesRegex(m3.Stop,"not-x86-object"):
                        m3.object_info(body[:16]+b"\x03"+body[17:])
                    matched+=1
        self.assertEqual(matched,3)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--checkout",type=Path,required=True)
    parser.add_argument("--discovery",type=Path,required=True)
    args=parser.parse_args()
    root=args.checkout.resolve(strict=True)
    discovery=args.discovery.resolve(strict=True)
    m3.setup(root)
    unittest.main(argv=[sys.argv[0]],verbosity=2)
