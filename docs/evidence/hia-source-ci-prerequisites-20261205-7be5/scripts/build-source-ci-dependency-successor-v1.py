#!/usr/bin/env python3
from pathlib import Path
from hashlib import sha256,sha1
from copy import deepcopy
import ast,importlib.util,json,os,subprocess
ROOT=Path("/home/qq/hia-release-7be5b2c0120d")
OUT=ROOT/"source-ci-dependencies-v1";SOURCE=OUT/"source"
HEAD="19c431305b6f34dfcc0f9ad897ab9d740fe332a6"
os.umask(0o022)
def git(*args):
 p=subprocess.run(["/usr/bin/git","--no-replace-objects",*args],cwd=SOURCE,capture_output=True,timeout=90)
 assert p.returncode==0,(args,p.returncode,p.stderr)
 return p.stdout
assert git("rev-parse","HEAD").decode().strip()==HEAD
assert not git("status","--porcelain=v1","--untracked-files=no")
workflow=".github/workflows/hia-native-source-derivation.yml"
history="tools/hia_c2_source_history.py"
fixture="tests/fixtures/hia_c2_source_history/successor_v1.json"
tests="tests/test_hia_c2_source_history.py"
names=(workflow,history,fixture,tests)
before={name:(SOURCE/name).read_bytes() for name in names}
def pin(raw):return len(raw),sha256(raw).hexdigest()
assert pin(before[workflow])==(30202,"8a68436c93568690577d44e597eeb267d052521ba509d5ceacc2774b3563fe6c")
assert pin(before[fixture])==(16247,"84a890f01042b2aba27ed918f06d50e8a16358181beb87f764db9f677a32c03e")
spec=importlib.util.spec_from_file_location("original_c2_history",SOURCE/history)
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
historical=old.workflow_predecessor(workflow,before[workflow])
assert pin(historical)==(28717,"237790b0f9b1bbac85f030312e86421532e87a2d168ecf036b204883ea00fd93")
dependencies=(
 "attrs==26.1.0","jsonschema==4.26.0","jsonschema-specifications==2025.9.1",
 "packaging==26.4","pip==25.0.1","referencing==0.37.0","rpds-py==2026.9.1",
 "setuptools==78.1.1","typing_extensions==4.16.0","wheel==0.46.3","z3-solver==4.15.4.0")
observed=json.loads((ROOT/"source-workflow-prerequisites-v1/report.json").read_bytes())
assert observed["passed"] and {key:value for key,value in (row.split("==") for row in dependencies)}==observed["pinned_versions"]
step=(
 "      - name: Install pinned source test prerequisites\n"
 "        run: >\n"
 "          python -B -m pip install --no-deps\n"
 "          attrs==26.1.0 jsonschema==4.26.0 jsonschema-specifications==2025.9.1\n"
 "          packaging==26.4 pip==25.0.1 referencing==0.37.0 rpds-py==2026.9.1\n"
 "          setuptools==78.1.1 typing_extensions==4.16.0 wheel==0.46.3\n"
 "          z3-solver==4.15.4.0\n").encode()
anchor=b"      - name: Bind the clean exact source and original construction roots\n"
assert before[workflow].count(anchor)==1 and step not in before[workflow]
at=before[workflow].index(anchor)
assert before[workflow][:at].endswith(b"      - uses: actions/setup-python@v5\n        with:\n          python-version: '3.12.14'\n")
current=before[workflow][:at]+step+before[workflow][at:]
assert current.replace(step,b"",1)==before[workflow]
relation=json.loads(before[fixture])
assert (json.dumps(relation,indent=2)+"\n").encode()==before[fixture]
original_relation=deepcopy(relation)
record=relation["records"][workflow]
delta=0
for hunk in record["hunks"]:
 left=hunk["new_offset"];right=left+len(hunk["new_text"].encode())
 assert not (left<at<right)
 if right<=at:delta+=len(hunk["new_text"].encode())-len(hunk["old_text"].encode())
old_at=at-delta
assert historical[:old_at].endswith(b"          python-version: '3.12.14'\n")
for hunk in record["hunks"]:
 if hunk["new_offset"]>=at:hunk["new_offset"]+=len(step)
record["hunks"].append({"old_offset":old_at,"new_offset":at,"old_text":"","new_text":step.decode()})
record["hunks"].sort(key=lambda row:(row["new_offset"],row["old_offset"]))
record["physical"]=list(pin(current))
old_revision=relation["revision"]
relation["revision"]="source-phase-framing-owned-preparation-products-recipes-core-and-source-test-deps-v5"
relation_raw=(json.dumps(relation,indent=2)+"\n").encode()
history_text=before[history].decode()
old_fixture_literal="FIXTURE_PIN = "+repr(pin(before[fixture]))
assert history_text.count(old_fixture_literal)==1
history_text=history_text.replace(old_fixture_literal,"FIXTURE_PIN = "+repr(pin(relation_raw)),1)
assert history_text.count('REVISION = "'+old_revision+'"')==1
history_text=history_text.replace('REVISION = "'+old_revision+'"','REVISION = "'+relation["revision"]+'"',1)
old_current_literal="(30202,\n                                                         '8a68436c93568690577d44e597eeb267d052521ba509d5ceacc2774b3563fe6c')"
assert history_text.count(old_current_literal)==1
new_current_literal="("+str(len(current))+",\n                                                         '"+sha256(current).hexdigest()+"')"
history_text=history_text.replace(old_current_literal,new_current_literal,1)
test_text=before[tests].decode()
root_line="ROOT = Path(__file__).resolve().parents[1]\n"
assert test_text.count(root_line)==1
test_text=test_text.replace(root_line,root_line+"\nSOURCE_TEST_PREREQUISITES_STEP = "+repr(step)+"\nSOURCE_TEST_PREREQUISITES = "+repr(dependencies)+"\n",1)
methods=r"""
    def test_source_test_setup_preserves_every_prior_workflow_byte_and_budget(self):
        raw = (ROOT / history.NORMAL_WORKFLOW).read_bytes()
        step = SOURCE_TEST_PREREQUISITES_STEP
        self.assertEqual(raw.count(step), 1)
        prior = raw.replace(step, b"", 1)
        self.assertEqual(history.pin(prior),
                         (30202, "8a68436c93568690577d44e597eeb267d052521ba509d5ceacc2774b3563fe6c"))
        position = raw.index(step)
        self.assertTrue(raw[:position].endswith(b"          python-version: '3.12.14'\n"))
        self.assertTrue(raw[position + len(step):].startswith(
            b"      - name: Bind the clean exact source and original construction roots\n"))
        self.assertEqual(history.pin(history.workflow_predecessor(history.NORMAL_WORKFLOW, raw)),
                         (28717, "237790b0f9b1bbac85f030312e86421532e87a2d168ecf036b204883ea00fd93"))
        for marker in (b"timeout-minutes: 20", b"--kill-after=3s",
                       b"--qualification-seconds 180", b"assert len(files) == 13",
                       b"tests.test_hia_agent_proof_source_history"):
            self.assertGreater(prior.count(marker), 0)
            self.assertEqual(raw.count(marker), prior.count(marker))

    def test_source_test_setup_uses_the_complete_observed_pinned_dependency_set(self):
        import shlex
        import tomllib
        command = b" ".join(line.strip() for line in
                           SOURCE_TEST_PREREQUISITES_STEP.split(b"        run: >\n", 1)[1].splitlines())
        argv = shlex.split(command.decode())
        self.assertEqual(argv[:6], ["python", "-B", "-m", "pip", "install", "--no-deps"])
        self.assertEqual(argv[6:], list(SOURCE_TEST_PREREQUISITES))
        self.assertEqual(len(argv[6:]), 11)
        names = [value.split("==")[0] for value in argv[6:]]
        self.assertEqual(len(names), len(set(names)))
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
        self.assertEqual(project["optional-dependencies"]["verification"], ["z3-solver==4.15.4.0"])
        self.assertIn("jsonschema==4.26.0", argv)
        self.assertIn("setuptools==78.1.1", argv)
        self.assertIn("wheel==0.46.3", argv)
        self.assertNotIn(SOURCE_TEST_PREREQUISITES_STEP,
                         (ROOT / ".github/workflows/hia-native-default-install.yml").read_bytes())

    def test_missing_unpinned_reordered_or_budget_changed_setup_is_refused(self):
        raw = (ROOT / history.NORMAL_WORKFLOW).read_bytes()
        step = SOURCE_TEST_PREREQUISITES_STEP
        cases = [raw.replace(step, b"", 1), raw + step,
                 raw.replace(b"timeout-minutes: 20", b"timeout-minutes: 21", 1),
                 raw.replace(b"python-version: '3.12.14'", b"python-version: '3.12.16'", 1),
                 raw.replace(b"pip install --no-deps", b"pip install", 1),
                 raw.replace(b"z3-solver==4.15.4.0", b"z3-solver==4.15.4.1", 1)]
        for value in SOURCE_TEST_PREREQUISITES:
            cases.append(raw.replace(value.encode(), b"", 1))
            cases.append(raw.replace(value.encode(), value.split("==")[0].encode(), 1))
        moved = raw.replace(step, b"", 1)
        anchor = b"      - name: Observe actual trace support\n"
        self.assertEqual(moved.count(anchor), 1)
        cases.append(moved.replace(anchor, step + anchor, 1))
        self.assertEqual(len(cases), 29)
        for index, changed in enumerate(cases):
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                history.workflow_predecessor(history.NORMAL_WORKFLOW, changed)

    def test_source_test_setup_relation_recovers_the_entire_previous_fixture(self):
        current = json.loads((ROOT / history.FIXTURE).read_bytes())
        self.assertIs(current["qualification_granted"], False)
        record = current["records"][history.NORMAL_WORKFLOW]
        added, = [row for row in record["hunks"]
                  if row["new_text"].encode() == SOURCE_TEST_PREREQUISITES_STEP]
        self.assertEqual(added["old_text"], "")
        record["hunks"].remove(added)
        for row in record["hunks"]:
            if row["new_offset"] > added["new_offset"]:
                row["new_offset"] -= len(SOURCE_TEST_PREREQUISITES_STEP)
        record["physical"] = [30202, "8a68436c93568690577d44e597eeb267d052521ba509d5ceacc2774b3563fe6c"]
        current["revision"] = "source-phase-framing-owned-preparation-products-recipes-and-core-v4"
        restored = (json.dumps(current, indent=2) + "\n").encode()
        self.assertEqual(history.pin(restored),
                         (16247, "84a890f01042b2aba27ed918f06d50e8a16358181beb87f764db9f677a32c03e"))
"""
# Raw template uses literal escaped newlines for source literals, never physical line breaks.
methods=methods.replace("\\\\n","\\n")
main='\n\nif __name__ == "__main__":\n'
assert test_text.count(main)==1
test_text=test_text.replace(main,"\n"+methods+main,1)
old_test_tree=ast.parse(before[tests]);new_test_tree=ast.parse(test_text)
old_class,= [node for node in old_test_tree.body if isinstance(node,ast.ClassDef)]
new_class,= [node for node in new_test_tree.body if isinstance(node,ast.ClassDef)]
old_methods={node.name:ast.dump(node,include_attributes=False) for node in old_class.body if isinstance(node,ast.FunctionDef)}
new_methods={node.name:ast.dump(node,include_attributes=False) for node in new_class.body if isinstance(node,ast.FunctionDef)}
assert len(new_methods)==len(old_methods)+4
assert all(new_methods[name]==value for name,value in old_methods.items())
old_functions={node.name:ast.dump(node,include_attributes=False) for node in ast.parse(before[history]).body if isinstance(node,ast.FunctionDef)}
new_functions={node.name:ast.dump(node,include_attributes=False) for node in ast.parse(history_text).body if isinstance(node,ast.FunctionDef)}
assert old_functions==new_functions
after={workflow:current,history:history_text.encode(),fixture:relation_raw,tests:test_text.encode()}
for name,raw in after.items():(SOURCE/name).write_bytes(raw)
spec=importlib.util.spec_from_file_location("updated_c2_history",SOURCE/history)
updated=importlib.util.module_from_spec(spec);spec.loader.exec_module(updated)
assert updated.workflow_predecessor(workflow,current)==historical
assert {name:value for name,value in original_relation["records"].items() if name!=workflow}=={name:value for name,value in relation["records"].items() if name!=workflow}
assert set(git("diff","--name-only").decode().splitlines())==set(names)
assert (SOURCE/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()==git("show",HEAD+":docs/HIA_NATIVE_SOURCE_AUTHORITY.json")
patch=git("diff","--binary","--abbrev=40");(OUT/"source-ci-prerequisites.patch").write_bytes(patch)
report={"schema":"hia.exact-source-test-dependency-successor.v1","passed_source_composition":True,
 "parent":HEAD,"source":str(SOURCE),"files":{name:{"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"git_blob":sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()} for name,raw in after.items()},
 "original_workflow_pin":list(pin(before[workflow])),"original_fixture_pin":list(pin(before[fixture])),
 "original_workflow_recovered_exactly":True,"all_original_history_reader_functions_AST_identical":True,
 "all_14_original_history_test_methods_AST_identical":len(old_methods)==14,
 "new_test_methods":4,"source_test_prerequisites":list(dependencies),
 "only_one_hosted_setup_step_added":True,"native_budget_root_phase_or_program_changed":False,
 "native_authority_paths":1910,"qualification_granted":False,
 "patch":{"bytes":len(patch),"sha256":sha256(patch).hexdigest()}}
(OUT/"composition-report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True),flush=True)
