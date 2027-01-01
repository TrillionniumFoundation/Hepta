"""Metadata-only controls. Inert Git repositories are not product inputs."""
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("v4_prepare_under_test", HERE/"PREPARE.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
assembler_spec=importlib.util.spec_from_file_location("v4_request_assembler_under_test",HERE/"ASSEMBLE_REQUEST.py")
assembler=importlib.util.module_from_spec(assembler_spec)
assembler_spec.loader.exec_module(assembler)
GIT = shutil.which("git")


class PreparationMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="v4-metadata-", dir=HERE/"fixtures")
        self.root = Path(self.temp.name)
        if os.environ.get("HIA_PREPARE_KEEP_FIXTURES") == "1":
            self.temp._finalizer.detach()
            with (HERE/"FIXTURE_ROOTS.jsonl").open("a") as index:
                index.write(json.dumps({"test":self.id(),"root":str(self.root)})+"\n")
        self.old_mask = os.umask(0o022)
        self.sequence = 0

    def tearDown(self):
        os.umask(self.old_mask)
        if os.environ.get("HIA_PREPARE_KEEP_FIXTURES") != "1":
            self.temp.cleanup()

    def command(self, argv, cwd=None):
        result = subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=15, env={"HOME":str(self.root),"PATH":os.environ["PATH"],
                "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_OPTIONAL_LOCKS":"0",
                "LC_ALL":"C","GIT_AUTHOR_NAME":"Inert metadata fixture","GIT_AUTHOR_EMAIL":"fixture@example.invalid",
                "GIT_COMMITTER_NAME":"Inert metadata fixture","GIT_COMMITTER_EMAIL":"fixture@example.invalid",
                "GIT_AUTHOR_DATE":"2000-01-01T00:00:00+0000","GIT_COMMITTER_DATE":"2000-01-01T00:00:00+0000"})
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        return result.stdout

    def git(self, root, *args):
        return self.command([GIT,"-C",str(root),*args])

    def fixture_repo(self, name="donor", shallow=False):
        root = self.root/(name+"-full")
        self.command([GIT,"init",str(root)])
        (root/"alpha.txt").write_bytes(b"inert metadata one\n")
        self.git(root,"add","alpha.txt")
        self.git(root,"commit","-m","inert fixture one")
        (root/"alpha.txt").write_bytes(b"inert metadata two\n")
        (root/"bin").mkdir()
        (root/"bin/check").write_bytes(b"inert data, not an executable invoked by tests\n")
        (root/"bin/check").chmod(0o755)
        self.git(root,"add",".")
        self.git(root,"commit","-m","inert fixture two")
        if shallow:
            new = self.root/name
            self.command([GIT,"clone","--depth=1","--no-checkout",root.as_uri(),str(new)])
            head = self.git(root,"rev-parse","HEAD").decode().strip()
            self.git(new,"checkout","--detach",head)
            root = new
        else:
            self.git(root,"checkout","--detach","HEAD")
        return root, self.identity(root)

    def identity(self, root):
        commit = self.git(root,"rev-parse","HEAD").decode().strip()
        raw = self.git(root,"cat-file","commit",commit)
        header = raw.split(b"\n\n",1)[0].splitlines()
        rows = []
        for row in self.git(root,"ls-tree","-r","-z",commit).rstrip(b"\0").split(b"\0"):
            info, path = row.split(b"\t",1)
            mode, kind, blob = info.decode().split(" ")
            data = (root/path.decode()).read_bytes()
            rows.append({"path":path.decode(),"mode":mode,"git_blob":blob,**p.pin(data)})
        self.sequence += 1
        rows_path = self.root/("rows-"+str(self.sequence)+".json")
        rows_raw = p.wire(rows)
        rows_path.write_bytes(rows_raw)
        return {"commit":commit,"tree":[x[5:].decode() for x in header if x.startswith(b"tree ")][0],
            "parents":[x[7:].decode() for x in header if x.startswith(b"parent ")],
            "raw":p.pin(raw),"rows":{"path":str(rows_path),**p.pin(rows_raw)},
            "files":len(rows),"bytes":sum(x["bytes"] for x in rows)}

    def session(self, final=None, name="session", phase="export"):
        implementation = HERE/"PREPARE.py"
        value = {"schema":p.SCHEMA,"ready":True,"root":str(self.root/name),"phase":phase,"final":final or {},
            "execution":{"host":"ai395","home":str(self.root),"git":GIT,"python":sys.executable},
            "implementation":{"path":str(implementation),**p.pin(implementation.read_bytes())}}
        return p.Session(value,p.wire(value))

    def synthetic_process(self, exporter, terminal):
        """Explicit synthetic H envelope for parser controls; never an actual H job."""
        request={"host":"ai395","executable":sys.executable,"args":["-I","-B",str(HERE/"PREPARE.py")],
            "cwd":str(self.root),"env":{},"stdin":(exporter.root/"INPUT.json").read_text(),
            "timeout_seconds":240,"idempotency_key":"inert-fixture-only"}
        job={k:request[k] for k in ("host","executable","args","cwd","idempotency_key")}
        job.update(id="SYNTHETIC_METADATA_FIXTURE_NOT_A_JOB",launch_error=None)
        status={"job_id":job["id"],"state":"succeeded","exit_code":0,"timed_out":False,"cancelled":False,
            "output_complete":True,"output_durable":True,"terminal_publication_confirmed":True,
            "log_bytes":{"stdout":{"seen":len(terminal),"stored":len(terminal)},"stderr":{"seen":0,"stored":0}},
            "log_synced":{"stdout":True,"stderr":True},"log_truncated":{"stdout":False,"stderr":False},
            "log_errors":{"stdout":None,"stderr":None}}
        def envelope(value):
            return {"content":[{"type":"text","text":json.dumps(value)}],"isError":False}
        raw={"request":p.wire(request),"start":p.wire(envelope({"job":job})),
             "status":p.wire(envelope(status)),"stdout":terminal,"stderr":b""}
        refs={}
        for key,data in raw.items():
            path=self.root/(exporter.root.name+"-synthetic-process-"+key)
            path.write_bytes(data);refs[key]={"path":str(path),**p.pin(data)}
        return refs

    def complete_input(self):
        donor, identity = self.fixture_repo()
        value = {"schema":p.SCHEMA,"ready":True,"phase":"export","root":str(self.root/"new-root"),
            "implementation":{"path":str(HERE/"PREPARE.py"),**p.pin((HERE/"PREPARE.py").read_bytes())},
            "execution":{"host":"ai395","home":str(self.root),"python":"/placeholder/python/bin/python3.14",
                "python_prefix":"/placeholder/python","python_pin":{"bytes":1,"sha256":"1"*64},
                "git":"/usr/bin/git","loader":"/lib64/ld-linux-x86-64.so.2",
                "dependencies":{"setuptools":"78.1.1","wheel":"0.46.3","z3-solver":"4.15.4.0",
                    "jsonschema":"4.26.0","PyYAML":"6.0.3"}},
            "final":{role:copy.deepcopy(identity) for role in p.ROLES},
            "donors":{role:{"path":str(donor),"identity":copy.deepcopy(identity)} for role in p.ROLES},
            "export":None,"minimum_available_bytes":2<<30}
        return value

    def test_unbound_template_refuses_before_write(self):
        value = self.complete_input()
        value["ready"] = False
        with self.assertRaisesRegex(ValueError,"unbound"):
            p.validate_input(value)
        self.assertFalse(Path(value["root"]).exists())

    def test_null_final_role_refuses(self):
        value = self.complete_input()
        value["final"]["Runtime"] = None
        with self.assertRaisesRegex(ValueError,"ordinary identity"):
            p.validate_input(value)

    def test_inbox_is_closed_metadata_phase(self):
        value=self.complete_input();value.update(phase="inbox",donors=None,export=None)
        del value["execution"]["dependencies"]["PyYAML"]
        self.assertIs(p.validate_input(value),value)
        self.assertFalse(Path(value["root"]).exists())

    def test_inbox_cannot_inherit_donor(self):
        value=self.complete_input();value.update(phase="inbox",export=None)
        del value["execution"]["dependencies"]["PyYAML"]
        with self.assertRaisesRegex(ValueError,"inbox"):
            p.validate_input(value)

    def test_duplicate_ordered_parent_refuses(self):
        value = self.complete_input()
        value["final"]["Core"]["parents"] *= 2
        with self.assertRaisesRegex(ValueError,"ordered parents"):
            p.validate_input(value)

    def test_missing_carrier_refuses(self):
        value = self.complete_input()
        del value["final"]["Carrier"]
        with self.assertRaisesRegex(ValueError,"three"):
            p.validate_input(value)

    def test_create_only_existing_root_refuses(self):
        value = self.complete_input()
        Path(value["root"]).mkdir()
        with self.assertRaisesRegex(ValueError,"create-only"):
            p.validate_input(value)

    def test_closed_input_rejects_product_command(self):
        value = self.complete_input()
        value["product_command"] = ["cargo","build"]
        with self.assertRaisesRegex(ValueError,"closed preparation"):
            p.validate_input(value)

    def test_duplicate_json_key_refuses(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            p.document(b'{"ready":false,"ready":true}')

    def test_non_finite_json_refuses(self):
        with self.assertRaises(ValueError):
            p.document(b'{"budget":NaN}')

    def test_relative_escape_refuses(self):
        for name in ("../file","/absolute","a/./b","a//b",".git/config","a/../b"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                p.relative(name)

    def test_git_catalog_duplicate_refuses(self):
        line = b"1"*40+b" blob 1\n"
        with self.assertRaisesRegex(ValueError,"catalog"):
            p.object_catalog(line+line)

    def test_git_catalog_unknown_type_refuses(self):
        with self.assertRaisesRegex(ValueError,"catalog"):
            p.object_catalog(b"1"*40+b" symlink 1\n")

    def test_git_catalog_truncation_refuses(self):
        with self.assertRaisesRegex(ValueError,"complete"):
            p.object_catalog(b"1"*40+b" blob 1")

    def test_shallow_duplicate_and_truncation_refuse(self):
        for raw in (b"1"*40,(b"1"*40+b"\n")*2,b"not-an-object\n"):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                p.validate_shallow(raw)

    def test_expected_rows_full_byte_pin_refuses(self):
        donor, expected = self.fixture_repo()
        expected["rows"]["sha256"] = "0"*64
        s = self.session()
        with self.assertRaisesRegex(ValueError,"input pin"):
            s.expected_rows("inert",expected)
        s.close()

    def test_source_mode_mismatch_refuses(self):
        donor, expected = self.fixture_repo()
        (donor/"alpha.txt").chmod(0o600)
        s = self.session()
        with self.assertRaisesRegex(ValueError,"physical mode"):
            s.admit_repository("inert",donor,expected)
        s.close()

    def test_dirty_worktree_refuses(self):
        donor, expected = self.fixture_repo()
        (donor/"alpha.txt").write_bytes(b"changed inert bytes\n")
        s = self.session()
        with self.assertRaisesRegex(ValueError,"source bytes"):
            s.admit_repository("inert",donor,expected)
        s.close()

    def test_untracked_worktree_refuses(self):
        donor, expected = self.fixture_repo()
        (donor/"extra.txt").write_bytes(b"extra inert source\n")
        s = self.session()
        with self.assertRaisesRegex(ValueError,"membership"):
            s.admit_repository("inert",donor,expected)
        s.close()

    def test_dirty_index_refuses(self):
        donor, expected = self.fixture_repo()
        before = (donor/"alpha.txt").read_bytes()
        (donor/"alpha.txt").write_bytes(b"different staged inert bytes\n")
        self.git(donor,"add","alpha.txt")
        (donor/"alpha.txt").write_bytes(before)
        s = self.session()
        with self.assertRaisesRegex(ValueError,"clean-index"):
            s.admit_repository("inert",donor,expected)
        s.close()

    def test_actual_raw_commit_mismatch_refuses(self):
        donor, expected = self.fixture_repo()
        expected["raw"]["sha256"] = "0"*64
        s = self.session()
        with self.assertRaisesRegex(ValueError,"raw commit"):
            s.admit_repository("inert",donor,expected)
        s.close()

    def test_external_alternate_refuses_before_git(self):
        donor, expected = self.fixture_repo()
        (donor/".git/objects/info/alternates").write_text(str(self.root)+"\n")
        s = self.session()
        with self.assertRaisesRegex(ValueError,"external"):
            s.admit_repository("inert",donor,expected)
        self.assertEqual(s.report["commands"],[])
        s.close()

    def test_partial_capture_failure_retains_domain(self):
        root = self.root/"capture"
        root.mkdir()
        (root/"a").write_bytes(b"captured first\n")
        (root/"b").write_bytes(b"captured next\n")
        s = self.session()
        original = s.item
        def fail_second(path):
            if path.name == "b":
                raise ValueError("injected second read refusal")
            return original(path)
        with mock.patch.object(s,"item",side_effect=fail_second),self.assertRaisesRegex(ValueError,"injected"):
            s.capture("partial",root)
        self.assertIn("partial",s.domains)
        self.assertIsNone(s.domains["partial"]["before"])
        self.assertTrue((s.evidence/"partial.BEFORE_PARTIAL.json").exists())
        s.close()
        self.assertFalse(s.report["domains"]["partial"]["equal"])

    def test_tail_failure_does_not_skip_later_domain(self):
        first, second = self.root/"first", self.root/"second"
        first.write_bytes(b"first\n"); second.write_bytes(b"second\n")
        s = self.session()
        s.capture("first",first,single=True);s.capture("second",second,single=True)
        first.write_bytes(b"changed\n")
        s.close()
        self.assertFalse(s.report["domains"]["first"]["equal"])
        self.assertTrue(s.report["domains"]["second"]["equal"])
        self.assertTrue((s.evidence/"second.AFTER.json").exists())

    def test_same_bytes_new_inode_refuses(self):
        path = self.root/"identity"
        path.write_bytes(b"same bytes\n")
        s = self.session();s.capture("identity",path,single=True)
        replacement = self.root/"replacement"
        replacement.write_bytes(path.read_bytes());os.replace(replacement,path)
        s.close()
        self.assertFalse(s.report["domains"]["identity"]["equal"])

    def test_hardlink_source_refuses(self):
        path = self.root/"identity";path.write_bytes(b"inert\n")
        os.link(path,self.root/"second-name")
        s = self.session()
        with self.assertRaisesRegex(ValueError,"single-link"):
            s.capture("identity",path,single=True)
        s.close()

    def test_real_child_failure_preserves_original_returncode_and_streams(self):
        s = self.session()
        with self.assertRaisesRegex(ValueError,"metadata command failed"):
            s.command("inert-fail",[sys.executable,"-I","-B","-c","import sys; print('inert original'); sys.exit(7)"])
        result = s.report["commands"][0]
        self.assertEqual(result["returncode"],7)
        self.assertTrue(result["ECHILD"] and result["original_group_absent"])
        self.assertEqual(Path(result["stdout"]["path"]).read_bytes(),b"inert original\n")
        s.close()

    def test_group_eperm_remains_unconfirmed_with_original_rc(self):
        s = self.session()
        original = os.killpg
        def denied(pid,sig):
            if sig == 0:
                raise PermissionError(1,"injected group probe refusal")
            return original(pid,sig)
        with mock.patch.object(os,"killpg",side_effect=denied),self.assertRaisesRegex(ValueError,"command failed"):
            s.command("inert-group",[sys.executable,"-I","-B","-c","pass"])
        result = s.report["commands"][0]
        self.assertEqual(result["returncode"],0)
        self.assertFalse(result["original_group_absent"])
        self.assertTrue(any("group_unconfirmed" in x for x in result["cleanup_errors"]))
        s.close()

    def deadline_case(self, offset, succeeds):
        s = self.session()
        original_save = s.save
        actual_clock = time.monotonic_ns
        clock = {"value":None,"deadline":None}
        def save(path,raw,mode=0o600):
            result = original_save(path,raw,mode)
            if path.name == "inert-boundary.REQUEST.json":
                clock["deadline"] = p.document(raw)["deadline_ns"]
            if path.name == "inert-boundary.RESULT.json":
                clock["value"] = clock["deadline"] + offset
            return result
        def observed_clock():
            return actual_clock() if clock["value"] is None else clock["value"]
        with mock.patch.object(s,"save",side_effect=save),mock.patch.object(time,"monotonic_ns",side_effect=observed_clock):
            context = contextlib.nullcontext() if succeeds else self.assertRaisesRegex(ValueError,"publication exceeded")
            with context:
                s.command("inert-boundary",[sys.executable,"-I","-B","-c","print('real inert child')"],maximum=10)
        result = p.document((s.evidence/"inert-boundary.RESULT.json").read_bytes())
        self.assertEqual(result["returncode"],0)
        self.assertTrue(result["ECHILD"] and result["original_group_absent"])
        self.assertEqual(result["cleanup_errors"],[])
        s.close()

    def test_real_result_publication_before_deadline_passes(self):
        self.deadline_case(-1,True)

    def test_real_result_publication_exact_deadline_refuses(self):
        self.deadline_case(0,False)

    def test_real_result_publication_after_deadline_refuses(self):
        self.deadline_case(1,False)

    def roundtrip(self, shallow, fixture=None):
        donor, expected = fixture if fixture is not None else self.fixture_repo(shallow=shallow)
        donor_boundary = (donor/".git/shallow").read_bytes() if shallow else b""
        s = self.session({r:copy.deepcopy(expected) for r in p.ROLES},name="export")
        s.value["donors"]={r:{"path":str(donor),"identity":copy.deepcopy(expected)} for r in p.ROLES}
        package = p.export_objects(s)
        self.assertFalse(any("fetch" in row["argv"] or "ls-remote" in row["argv"]
                             for row in s.report["commands"]))
        for row in s.report["commands"]:
            if "clone" in row["argv"]:
                self.assertEqual(row["argv"][-2],str(donor))
        with open(os.devnull,"w") as sink,contextlib.redirect_stdout(sink):
            self.assertEqual(s.finish(package),0,s.report)
        refs = {key:{"path":str(path),**p.pin(path.read_bytes())} for key,path in
                (("manifest",s.root/"EXPORT.json"),("report",s.evidence/"REPORT.json"),("final",s.root/"FINAL.json"))}
        refs["files"] = package["files"]
        refs["process"] = self.synthetic_process(s,(s.root/"FINAL.json").read_bytes())
        relocated = copy.deepcopy(s.value["final"])
        incoming=self.root/"incoming";incoming.mkdir()
        for key,reference in list(refs["files"].items()):
            target=incoming/key;shutil.copyfile(reference["path"],target)
            refs["files"][key]={"path":str(target),**p.pin(target.read_bytes())}
        for role in p.ROLES:
            relocated[role]["rows"]=copy.deepcopy(refs["files"][role+".rows.json"])
        imported = self.session(relocated,name="import",phase="import")
        imported.value["export"] = refs
        p.import_objects(imported)
        with open(os.devnull,"w") as sink,contextlib.redirect_stdout(sink):
            self.assertEqual(imported.finish(),0,imported.report)
        self.assertEqual(imported.report["status"],"PASS_METADATA_ONLY")
        self.assertEqual(imported.report["closure"],[])
        for role in p.ROLES:
            repo = imported.root/p.NAMES[role]
            self.assertEqual(self.git(repo,"rev-parse","HEAD").decode().strip(),expected["commit"])
            boundary = repo/".git/shallow"
            transported = __import__("base64").b64decode(package["roles"][role]["shallow_base64"], validate=True)
            if shallow:
                self.assertEqual(boundary.read_bytes(), transported)
                self.assertEqual(set(p.validate_shallow(transported)), set(p.validate_shallow(donor_boundary)))
                self.assertEqual((donor/".git/shallow").read_bytes(), donor_boundary)
            else:
                self.assertFalse(boundary.exists())
                self.assertEqual(transported, b"")
        return imported

    def test_real_git_full_history_three_role_roundtrip(self):
        self.roundtrip(False)

    def test_real_git_shallow_three_role_roundtrip(self):
        self.roundtrip(True)

    def test_tool_hardlinks_do_not_change_source_admission(self):
        path=self.root/"selected-tool";path.write_bytes(b"inert selected tool bytes\n");os.link(path,self.root/"tool-alias")
        s=self.session(name="hardlinked-tool")
        with self.assertRaisesRegex(ValueError,"single-link"):
            s.regular(path)
        observed=s.capture("SELECTED_TOOL",path,single=True,tool=True)[0]
        self.assertEqual(observed["native9"]["st_nlink"],2)
        self.assertEqual(observed["sha256"],hashlib.sha256(path.read_bytes()).hexdigest())
        s.close();self.assertEqual(s.report["closure"],[])

    def test_tool_alias_mutation_fails_complete_bookends(self):
        path=self.root/"selected-tool";alias=self.root/"tool-alias"
        path.write_bytes(b"original inert tool\n");os.link(path,alias)
        s=self.session(name="mutated-hardlinked-tool")
        s.capture("SELECTED_TOOL",path,single=True,tool=True)
        alias.write_bytes(b"modified inert tool\n")
        s.close()
        self.assertTrue(any(row["domain"]=="SELECTED_TOOL" for row in s.report["closure"]))

    def test_tool_writable_mode_still_refuses(self):
        path=self.root/"selected-tool";path.write_bytes(b"inert writable bytes\n");path.chmod(0o664)
        s=self.session(name="writable-tool")
        with self.assertRaisesRegex(ValueError,"ordinary complete tool file"):
            s.regular(path,tool=True)
        s.close();self.assertEqual(s.report["closure"],[])

    def fixture_two_boundaries(self):
        full, base = self.fixture_repo(name="branches")
        self.git(full,"checkout","-b","left")
        (full/"left.txt").write_bytes(b"inert left branch\n")
        self.git(full,"add","left.txt");self.git(full,"commit","-m","inert left")
        self.git(full,"checkout","-b","right",base["commit"])
        (full/"right.txt").write_bytes(b"inert right branch\n")
        self.git(full,"add","right.txt");self.git(full,"commit","-m","inert right")
        self.git(full,"checkout","left")
        self.git(full,"merge","--no-ff","-m","inert merge","right")
        donor=self.root/"two-boundary-donor"
        self.command([GIT,"clone","--depth=2","--single-branch","--branch","left","--no-checkout",full.as_uri(),str(donor)])
        head=self.git(full,"rev-parse","HEAD").decode().strip()
        self.git(donor,"checkout","--detach",head)
        self.assertEqual(len(p.validate_shallow((donor/".git/shallow").read_bytes())),2)
        return donor,self.identity(donor)

    def test_real_git_two_boundary_three_role_roundtrip(self):
        self.roundtrip(True,self.fixture_two_boundaries())

    def test_clone_boundary_order_is_not_a_history_change(self):
        donor,expected=self.fixture_two_boundaries()
        original=(donor/".git/shallow").read_bytes()
        reversed_boundary=b"\n".join(reversed(original.splitlines()))+b"\n"
        s=self.session(name="reordered-source-description")
        actual=s.admit_repository("actual",donor,expected,clone_source_boundary=reversed_boundary)
        self.assertEqual(actual["shallow"],original)
        relation=s.report["clone_shallow_relations"]["actual"]
        self.assertFalse(relation["raw_bytes_equal"])
        self.assertEqual(relation["boundary_ids"],sorted(p.validate_shallow(original)))
        s.close();self.assertEqual(s.report["closure"],[])
        self.assertEqual((donor/".git/shallow").read_bytes(),original)

    def test_clone_boundary_change_duplicate_and_truncation_refuse(self):
        donor,expected=self.fixture_two_boundaries()
        original=(donor/".git/shallow").read_bytes();names=original.splitlines()
        invalid=[names[0]+b"\n",names[0]+b"\n"+b"f"*40+b"\n",original+names[0]+b"\n",original[:-1]]
        for number,boundary in enumerate(invalid):
            with self.subTest(case=number):
                s=self.session(name="invalid-boundary-"+str(number))
                with self.assertRaisesRegex(ValueError,"shallow boundary"):
                    s.admit_repository("actual",donor,expected,clone_source_boundary=boundary)
                s.close();self.assertEqual(s.report["closure"],[])
                self.assertEqual((donor/".git/shallow").read_bytes(),original)

    def test_same_repository_shallow_reorder_remains_a_mutation(self):
        donor,expected=self.fixture_two_boundaries();path=donor/".git/shallow";original=path.read_bytes()
        s=self.session(name="inert-repository-mutation")
        s.admit_repository("actual",donor,expected,clone_source_boundary=original)
        path.write_bytes(b"\n".join(reversed(original.splitlines()))+b"\n")
        s.close()
        self.assertTrue(any(row["domain"]=="actual.GIT" for row in s.report["closure"]))

    def test_imported_shallow_representation_remains_exact(self):
        donor,expected=self.fixture_two_boundaries();original=(donor/".git/shallow").read_bytes()
        boundary=b"\n".join(reversed(original.splitlines()))+b"\n"
        s=self.session(name="exact-import-description")
        with self.assertRaisesRegex(ValueError,"observed donor shallow boundary changed"):
            s.admit_repository("actual",donor,expected,preserve_boundary=boundary)
        s.close();self.assertEqual(s.report["closure"],[])

    def test_incomplete_donor_shallow_retains_fsck_refusal(self):
        donor, expected = self.fixture_repo(shallow=True)
        (donor/".git/shallow").unlink()
        s = self.session({r:copy.deepcopy(expected) for r in p.ROLES})
        s.value["donors"]={r:{"path":str(donor),"identity":copy.deepcopy(expected)} for r in p.ROLES}
        with self.assertRaisesRegex(ValueError,"DONOR.Core.fsck"):
            p.export_objects(s)
        s.close()
        failure = next(x for x in s.report["commands"] if x["argv"][3:5] == ["fsck","--full"] and x["returncode"] != 0)
        self.assertTrue(Path(failure["stderr"]["path"]).exists())
        self.assertFalse(any("clone" in row["argv"] or "fetch" in row["argv"] for row in s.report["commands"]))

    def test_actual_new_commit_requires_actual_final_donor_without_fetch(self):
        donor, base = self.fixture_repo(shallow=True)
        full = self.root/"donor-full"
        (full/"alpha.txt").write_bytes(b"new inert final commit\n")
        self.git(full,"add","alpha.txt");self.git(full,"commit","-m","actual inert successor")
        expected = self.identity(full)
        s = self.session({r:copy.deepcopy(expected) for r in p.ROLES})
        s.value["donors"]={r:{"path":str(donor),"identity":copy.deepcopy(base)} for r in p.ROLES}
        before=(donor/".git/shallow").read_bytes()
        with self.assertRaisesRegex(ValueError,"actual final donor identity"):
            p.clone_final(s,"Core")
        self.assertEqual(s.report["commands"],[])
        self.assertEqual((donor/".git/shallow").read_bytes(),before)
        self.assertFalse((s.root/p.NAMES["Core"]).exists())
        s.close();self.assertEqual(s.report["closure"],[])

    def test_import_missing_manifest_fails_without_checkout(self):
        s = self.session(name="import",phase="import")
        missing = self.root/"missing.json"
        s.value["export"]={"manifest":{"path":str(missing),"bytes":2,"sha256":hashlib.sha256(b"{} ").hexdigest()}}
        with self.assertRaises(FileNotFoundError):
            p.import_objects(s)
        self.assertFalse((s.root/"ordinary-core").exists())
        s.close()

    def test_identity_allows_only_row_transport_location_change(self):
        donor,identity=self.fixture_repo()
        copy_identity=copy.deepcopy(identity)
        copy_identity["rows"]["path"]=str(self.root/"transported.rows.json")
        self.assertTrue(p.same_identity(identity,copy_identity))
        copy_identity["rows"]["sha256"]="0"*64
        self.assertFalse(p.same_identity(identity,copy_identity))

    def process_refusal(self,change):
        donor,identity=self.fixture_repo()
        source=self.session({role:copy.deepcopy(identity) for role in p.ROLES},name="export")
        refs=self.synthetic_process(source,b"explicit inert terminal fixture\n")
        change(refs)
        target=self.session(source.value["final"],name="import",phase="import")
        with self.assertRaises((ValueError,KeyError)):
            p.export_process(target,{"process":refs},source.report,b"explicit inert terminal fixture\n")
        self.assertFalse((target.root/"ordinary-core").exists())
        target.close();source.close()

    def mutate_status(self,refs,field,value):
        path=Path(refs["status"]["path"])
        envelope=p.document(path.read_bytes());status=json.loads(envelope["content"][0]["text"])
        status[field]=value;envelope["content"][0]["text"]=json.dumps(status)
        raw=p.wire(envelope);path.write_bytes(raw);refs["status"]={"path":str(path),**p.pin(raw)}

    def test_export_actual_process_failure_refuses(self):
        self.process_refusal(lambda refs:self.mutate_status(refs,"exit_code",1))

    def test_export_actual_process_unknown_refuses(self):
        self.process_refusal(lambda refs:self.mutate_status(refs,"state","running"))

    def test_export_actual_process_timeout_refuses(self):
        self.process_refusal(lambda refs:self.mutate_status(refs,"timed_out",True))

    def test_export_actual_process_truncated_refuses(self):
        self.process_refusal(lambda refs:self.mutate_status(refs,"output_complete",False))

    def test_export_actual_process_wrong_id_refuses(self):
        self.process_refusal(lambda refs:self.mutate_status(refs,"job_id","other-synthetic-id"))

    def test_export_actual_process_missing_receipt_refuses(self):
        self.process_refusal(lambda refs:refs.pop("status"))

    def test_three_final_donors_are_required(self):
        value=self.complete_input();value["donors"].pop("Carrier")
        with self.assertRaisesRegex(ValueError,"three actual final"):
            p.validate_input(value)
        self.assertFalse(Path(value["root"]).exists())

    def test_absent_carrier_donor_does_not_init_or_fetch(self):
        donor,identity=self.fixture_repo()
        s=self.session({role:copy.deepcopy(identity) for role in p.ROLES})
        s.value["donors"]={role:{"path":str(donor),"identity":copy.deepcopy(identity)} for role in p.ROLES}
        s.value["donors"]["Carrier"]=None
        with self.assertRaisesRegex(ValueError,"actual final donor identity"):
            p.clone_final(s,"Carrier")
        self.assertEqual(s.report["commands"],[])
        self.assertFalse((s.root/p.NAMES["Carrier"]).exists())
        s.close()

    def test_stale_donor_identity_refuses_before_root(self):
        value=self.complete_input();value["donors"]["Runtime"]["identity"]["commit"]="f"*40
        with self.assertRaisesRegex(ValueError,"actual final donor identity"):
            p.validate_input(value)
        self.assertFalse(Path(value["root"]).exists())

    def test_donor_uri_refuses_before_any_clone(self):
        value=self.complete_input();value["donors"]["Carrier"]["path"]="https://example.invalid/carrier.git"
        with self.assertRaises(ValueError):p.validate_input(value)
        self.assertFalse(Path(value["root"]).exists())

    def cleanup_exception_case(self,failure,expired):
        """Real inert child, explicitly injected first cleanup failure and clock cost."""
        import signal
        real_clock=p.time.monotonic_ns;real_kill=p.os.killpg;real_popen=p.subprocess.Popen
        offset=[0];kills=[];waits=[];children=[]
        s=self.session(name="cleanup-exception")
        def clock():return real_clock()+offset[0]
        def kill(pid,sig):
            if sig==signal.SIGKILL:
                kills.append({"pid":pid,"at_ns":clock()})
                if len(kills)==1:
                    if failure=="kill":
                        offset[0]=(4 if expired else 2)*1000000000
                        raise OSError("explicit inert first cleanup kill failure")
                    return None  # The matching first wait failure below is explicit.
            return real_kill(pid,sig)
        def launch(*args,**kwargs):
            child=real_popen(*args,**kwargs);children.append(child);real_wait=child.wait
            def wait(timeout=None):
                waits.append({"timeout":timeout,"at_ns":clock()})
                if failure=="wait" and len(waits)==2:
                    offset[0]=(4 if expired else 2)*1000000000
                    raise subprocess.TimeoutExpired(args[0],timeout)
                return real_wait(timeout=timeout)
            child.wait=wait
            return child
        with mock.patch.object(p.time,"monotonic_ns",side_effect=clock),mock.patch.object(p.os,"killpg",side_effect=kill),mock.patch.object(p.subprocess,"Popen",side_effect=launch):
            with self.assertRaises(ValueError):
                s.command("inert-timeout",[sys.executable,"-I","-B","-c","import time; time.sleep(60)"],maximum=.02)
        result=s.report["commands"][-1]
        self.assertTrue(result["timed_out"])
        self.assertIsNotNone(result["error"])
        self.assertGreater(result["cleanup_deadline_ns"],kills[0]["at_ns"])
        self.assertLessEqual(result["cleanup_deadline_ns"]-kills[0]["at_ns"],3_000_000_000)
        if expired:
            self.assertEqual(len(kills),1)
            self.assertTrue(any("original cleanup deadline expired" in str(x) for x in result["cleanup_errors"]))
            self.assertEqual(len(waits),1 if failure=="kill" else 2)
        else:
            self.assertEqual(len(kills),2)
            self.assertGreater(waits[-1]["timeout"],0)
            self.assertLess(waits[-1]["timeout"],1.1)
            self.assertEqual(result["returncode"],-signal.SIGKILL)
            self.assertTrue(result["ECHILD"] and result["original_group_absent"])
        # A refused expired cleanup is not rewritten as success. The test itself
        # reaps only its known, still-owned inert child in a separate fixture record.
        extra={"scope":"test-only cleanup after original metadata command refusal","children":[]}
        for child in children:
            row={"pid":child.pid,"already_returned":child.poll() is not None}
            if child.poll() is None:
                self.assertEqual(os.getpgid(child.pid),child.pid)
                real_kill(child.pid,signal.SIGKILL);child.wait(timeout=3)
            row["returncode"]=child.returncode
            with self.assertRaises(ChildProcessError):os.waitpid(child.pid,os.WNOHANG)
            with self.assertRaises(ProcessLookupError):real_kill(child.pid,0)
            row.update(ECHILD=True,group_absent=True);extra["children"].append(row)
        s.save(s.evidence/"FIXTURE.POST_FAILURE_REAP.json",p.wire(extra))
        s.save(s.evidence/"FIXTURE.CLEANUP_OBSERVATIONS.json",p.wire({"failure":failure,"expired":expired,"kill_calls":kills,"wait_calls":waits,"original_result":result}))
        s.close()

    def test_timeout_kill_error_reuses_original_cleanup_deadline(self):
        self.cleanup_exception_case("kill",False)

    def test_timeout_wait_error_reuses_original_cleanup_deadline(self):
        self.cleanup_exception_case("wait",False)

    def test_timeout_kill_error_expired_cleanup_does_not_restart(self):
        self.cleanup_exception_case("kill",True)

    def test_timeout_wait_error_expired_cleanup_does_not_restart(self):
        self.cleanup_exception_case("wait",True)

    def assembler_fixture(self):
        donor,identity=self.fixture_repo()
        binding=json.loads((HERE/"BINDING.unbound.json").read_text())
        binding["ready"]=True
        binding["final"]={role:copy.deepcopy(identity) for role in p.ROLES}
        binding["donors"]={role:{"path":str(donor),"identity":copy.deepcopy(identity)} for role in p.ROLES}
        binding["keys"]["export"]="synthetic-assembler-fixture-never-submitted"
        return binding

    def test_assembler_three_actual_final_donors_print_only(self):
        binding=self.assembler_fixture()
        request=assembler.assemble(binding,"export")
        value=json.loads(request["stdin"])
        self.assertEqual(value["donors"],binding["donors"])
        self.assertEqual(value["final"],binding["final"])
        self.assertEqual(request["timeout_seconds"],240)
        self.assertEqual(request["idempotency_key"],"synthetic-assembler-fixture-never-submitted")

    def test_assembler_missing_carrier_donor_refuses(self):
        binding=self.assembler_fixture();binding["donors"]["Carrier"]=None
        with self.assertRaisesRegex(ValueError,"complete final normal donor"):
            assembler.assemble(binding,"export")

    def test_assembler_stale_runtime_donor_refuses(self):
        binding=self.assembler_fixture();binding["donors"]["Runtime"]["identity"]["commit"]="f"*40
        with self.assertRaisesRegex(ValueError,"actual final normal donor identity differs"):
            assembler.assemble(binding,"export")

    def test_assembler_donor_uri_refuses(self):
        binding=self.assembler_fixture();binding["donors"]["Carrier"]["path"]="https://example.invalid/carrier.git"
        with self.assertRaisesRegex(ValueError,"ordinary absolute path"):
            assembler.assemble(binding,"export")

    def test_assembler_changed_row_bytes_refuses(self):
        binding=self.assembler_fixture();binding["donors"]["Runtime"]["identity"]["rows"]["bytes"]+=1
        with self.assertRaisesRegex(ValueError,"actual final normal donor identity differs"):
            assembler.assemble(binding,"export")

    def test_assembler_identical_row_bytes_at_another_path_allowed(self):
        binding=self.assembler_fixture();binding["donors"]["Runtime"]["identity"]["rows"]["path"]=str(self.root/"same-rows-transported.json")
        request=assembler.assemble(binding,"export")
        self.assertEqual(json.loads(request["stdin"])["donors"],binding["donors"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
