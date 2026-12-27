"""Offline privacy and evidence controls, without Worker, MCP, loader or SSH."""
import argparse
import base64
import gzip
import json
from pathlib import Path
import sys
import unittest
from copy import deepcopy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import m3_json as j


class Boundaries(unittest.TestCase):
    def setUp(self):
        # Synthetic field-only examples for the private-field counter.
        self.block=("/private-test/","/secondary-test/")
        self.owners={k:dict(manifest_path=self.block[0]+k+".json",image_path=self.block[1]+k+".bin")
                     for k in j.ROLE_KEYS}
        self.owners["compiler_sha256"]="a"*64
        self.case={"owner_binding":self.owners}

    def test_binding_accepted_only_for_private_classification(self):
        self.assertEqual(j.classify(self.case,self.owners,self.block),1)
        with self.assertRaisesRegex(j.Hold,"nonportable-output"):
            j.public_guard(j.wire(self.case),self.block)

    def test_unknown_private_field(self):
        with self.assertRaisesRegex(j.Hold,"unexpected-private-field"):
            j.classify(dict(self.case,extra=self.block[0]+"details"),self.owners,self.block)

    def test_path_key_outside_binding(self):
        with self.assertRaisesRegex(j.Hold,"unbound-path"):
            j.classify({"manifest_path":"elsewhere"},self.owners,self.block)

    def test_path_changed(self):
        item=deepcopy(self.case)
        item["owner_binding"][j.ROLE_KEYS[1]]["image_path"]="changed"
        with self.assertRaisesRegex(j.Hold,"foreign-owner"):
            j.classify(item,self.owners,self.block)

    def test_summary_printability(self):
        for value in ("file:///where","../relative","x\\folder","id\nvalue",["safe"]):
            with self.assertRaises(j.Hold):
                j.safe_values(dict(any_key=value))

    def test_output_size(self):
        with self.assertRaisesRegex(j.Hold,"nonportable-output"):
            j.public_guard(b"a"*(j.MAX+1),self.block)

    def test_non_json_archives_cannot_pass(self):
        for name,summary,raw in actual:
            with self.subTest(profile=name):
                with self.assertRaisesRegex(j.Hold,"short-trace"):
                    j.replay(m,raw,summary["admin"],Session,validate,tools)
                with self.assertRaisesRegex(j.Hold,"missing-bound-json"):
                    j.audit_pages(json.loads(raw),self.owners,self.block)

    def test_wrong_read_page(self):
        records=json.loads(actual[0][2])
        records[1]["report"]["response"]["result"]["content"]+=" "
        with self.assertRaisesRegex(j.Hold,"artifact-digest"):
            j.audit_pages(records,self.owners,self.block)

    def test_policy_binding(self):
        _,summary,raw=actual[1]
        records=json.loads(raw)
        records[-1]["report"]["request_sha256"]="b"*64
        with self.assertRaisesRegex(m.Stop,"response-binding"):
            j.replay(m,j.wire(records),summary["admin"],Session,validate,tools)

    def test_confirm_reference_objects_and_original_core_admissions(self):
        from hepta.hia_program import verify_program
        from hepta.hia_module_compiler_v9_generation_core_producer import validate_observation
        for name,obs,raw in actual:
            self.assertEqual({label:j.sha(j.wire(doc)) for label,doc in obs["programs"].items()},j.CORE)
            objects=set()
            observed=set()
            for row in json.loads(raw):
                if row["request"]["tool"]!="hia_read":
                    continue
                page=row["report"]["response"]["result"]
                if page["encoding"]=="base64":
                    data=base64.b64decode(page["content"],validate=True)
                    info=m.object_info(data)
                    objects.add((j.sha(data),len(data),info["text_bytes"]))
                elif name=="m3-core":
                    doc=json.loads(page["content"])
                    if "native_build" not in doc:
                        continue
                    result=doc["native_build"]["producer_receipt"]
                    label,=[k for k,v in j.CORE.items() if v==result["core_sha256"]]
                    p=verify_program(j.wire(obs["programs"][label]))
                    evidence=result["native_core_admission"]
                    validate_observation(evidence,p,result["native_core_installation"])
                    observed.add((evidence["observation_scope"],evidence["invocation"]))
            self.assertEqual(objects,set(j.OBJECTS.values()))
            self.assertEqual(len(observed),4 if name=="m3-core" else 0)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("checkout","evidence","policy"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    m=j.policy(args.policy)
    if m.git_source(args.checkout)!=j.SOURCE:
        raise SystemExit("wrong-checkout")
    Session,validate,tools=m.setup(args.checkout.resolve())
    actual=[]
    for name in ("m3","m3-core"):
        folder=args.evidence/name
        summary=json.loads((folder/"summary.json").read_bytes())
        with gzip.open(folder/"transcript.json.gz") as stream:
            raw=stream.read(j.MAX+1)
        if len(raw)>j.MAX or j.sha(raw)!=summary["transcript_sha256"]:
            raise SystemExit("wrong-archive")
        actual.append((name,summary,raw))
    unittest.main(argv=[sys.argv[0]],verbosity=2)
