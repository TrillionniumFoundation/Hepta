"""Only offline records and source checks. No MCP, SSH, daemon or Worker invocation."""
import argparse
import gzip
import json
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import m3_mcp as q

PIN="839d068fac0ffe90e1352237bb600bdda321fd09cc2ea2df1bb501bcfea71bbe"
MANIFEST="3c65cc880bae81782f47931e6cbc70bcaba3384805f0a525c2932e4a307719bb"


def git_bytes(path):
    return subprocess.run(["git","--no-replace-objects","-C",str(args.runtime_source),"show",
                        q.RUNTIME+":"+path],capture_output=True,check=True).stdout


class Offline(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(original["calls"],44)
        self.assertEqual(original["builds"]["original"]["object_bytes"],832)
        self.assertEqual(original["builds"]["revised"]["object_bytes"],776)

    def test_explicit_catalog(self):
        raw=(args.hepta/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
        catalog=ref.checked_wire_catalog(raw,git_bytes("src/mcp/hia_tool_catalog.json"),m.CATALOG)
        self.assertEqual(len(catalog["tools"]),12)
        changed=deepcopy(catalog["tools"])
        changed[0]["description"]+=" "
        with self.assertRaisesRegex(RuntimeError,"actual Rust tools/list changed"):
            ref.check_published_hia_schemas(catalog,changed)

    def test_runtime_pair(self):
        self.assertEqual(json.loads(git_bytes(q.PAIR_PATH))["hepta_source_sha"],q.HEPTA)

    def test_private_fixture_requires_opt_in(self):
        raw=git_bytes(ref.FIXTURE_PATH)
        ns={"__name__":"pinned_local_fixture"}
        exec(compile(raw,ref.FIXTURE_PATH,"exec"),ns)
        with tempfile.TemporaryDirectory() as folder:
            rule=SimpleNamespace(environment_profile=q.ENVIRONMENT,allow_private_local_sshd=False,
                 allow_disposable_sshd=False,private_local_root=Path(folder),existing_dev_root=None,
                 existing_dev_ssh_target=None)
            with self.assertRaisesRegex(RuntimeError,"explicit profile"):
                ns["private_local_workspace"](rule,{})
            rule.allow_private_local_sshd=True
            with self.assertRaisesRegex(RuntimeError,"inherited producer"):
                ns["private_local_workspace"](rule,{"HEPTA_HIA_SHOULD_FAIL":"1"})

    def test_changed_reference(self):
        for manifest,pin in ((MANIFEST,"a"*64),("a"*64,PIN)):
            with self.assertRaises(q.Held):
                q.baseline(args.worker_evidence/"summary.json",pin,manifest)

    def test_missing_original_publication_or_bad_status(self):
        for row in [{"job_id":"given","state":"succeeded","exit_code":0},
                    {"job_id":"given","state":"succeeded","exit_code":False,
                     "terminal_publication_confirmed":True},
                    {"job_id":"other","state":"succeeded","exit_code":0,
                     "terminal_publication_confirmed":True}]:
            with self.assertRaisesRegex(q.Held,"unconfirmed-owned-job"):
                q.terminal(row,"given")

    def test_changed_object(self):
        objects=deepcopy(original["builds"])
        objects["revised"]["text_bytes"]-=1
        with self.assertRaisesRegex(q.Held,"object-drift"):
            q.compare(original,original,original["controls"],objects)

    def test_changed_accepted_plan(self):
        guards=dict(original["controls"],verify_machine_plan="completed")
        with self.assertRaisesRegex(q.Held,"guard-drift"):
            q.compare(original,original,guards,original["builds"])

    def test_full_policy_on_original_archive_cannot_claim_freshness(self):
        # Compare every typed request with the old direct trace, then require
        # rejection precisely because the old issued contexts cannot be fresh.
        from tools.hia_agent_native_qualification import Session,ToolClient
        from hepta import hia_module_compiler_v9_capacity_v97_producer as policy
        with gzip.open(args.worker_evidence/"transcript.json.gz") as f:
            raw=f.read()
        self.assertEqual(q.sha(raw),original["transcript_sha256"])
        full=json.loads(raw)
        records=[x for x in full if x["request"]["arguments"]!=m.SWITCH]
        self.assertEqual(len(records),43)
        module=json.loads(full[2]["report"]["response"]["result"]["content"])["producer"]["module_installation"]
        self.assertEqual(module["manifest_sha256"],MANIFEST)
        def archived(tool,fields):
            item=records.pop(0)
            self.assertEqual(tool,item["request"]["tool"])
            self.assertEqual(m.wire(fields),m.wire(item["request"]["arguments"]))
            return item["report"]["response"]
        s=Session(ToolClient(archived),prefix="m3-object")
        with self.assertRaisesRegex(q.Held,"prior-context-reused"):
            q.task(s,m,ref,policy,SimpleNamespace(sha256=MANIFEST),module,
                original["admin"]["installation"],original)
        self.assertEqual(records,[])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("hepta","runtime-source","policy","worker-evidence"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    q.exact_git(args.hepta,q.HEPTA)
    m=q.load_pinned(args.policy,q.POLICY,"saved_policy")
    ref=q.load_pinned(args.hepta/q.OBSERVER_PATH,q.OBSERVER,"saved_observer")
    original=q.baseline(args.worker_evidence/"summary.json",PIN,MANIFEST)
    sys.path.insert(0,str(args.hepta))
    unittest.main(argv=[sys.argv[0]],verbosity=2)
