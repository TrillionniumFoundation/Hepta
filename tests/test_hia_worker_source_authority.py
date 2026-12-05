"""Full current Worker authority and every retained source descriptor domain."""
from pathlib import Path
from hashlib import sha256
import itertools,json,struct,subprocess,tempfile,unittest
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
class WorkerSourceAuthorityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.capture_hia_native_source_manifest import WORKER_BOOTSTRAP_SOURCE_PATHS
        cls.paths=json.loads((ROOT/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())["paths"]
        cls.additions=list(WORKER_BOOTSTRAP_SOURCE_PATHS)
        cls.previous=[n for n in cls.paths if n not in cls.additions]
    def test_complete_current_and_entire_predecessor_path_sets(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        self.assertEqual(self.additions,[
            "examples/hia_bootstrap/mcp_service_operator_cwd_v1.hepta",
            "examples/hia_bootstrap/worker_bootstrap_root_v1.hepta",
            "examples/hia_bootstrap/worker_bootstrap_root_v1_packer.hepta",
            "tools/hia_worker_root_ports.S"])
        self.assertEqual(len(self.paths),1905)
        self.assertEqual(len(self.previous),1901)
        self.assertEqual(sha256("".join(n+"\n"for n in self.previous).encode()).hexdigest(),
            "eb315f3274a10b399dac6c96c9430f7c5f254d25643091f94976c80102d87749")
        validate_source_paths(self.paths)
        validate_source_paths(self.previous)
    def test_every_new_input_is_required_together(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        for count in range(1,4):
            for selected in itertools.combinations(self.additions,count):
                with self.subTest(selected=selected),self.assertRaises(ValueError):
                    validate_source_paths(sorted(self.previous+list(selected)))
        for name in self.additions:
            bad=sorted(n if n!=name else "unreviewed/replacement-"+Path(name).name for n in self.paths)
            with self.subTest(name=name),self.assertRaises(ValueError):
                validate_source_paths(bad)
    def test_every_original_input_is_required_at_the_exact_current_count(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        for number,name in enumerate(self.previous):
            changed=sorted([n for n in self.paths if n!=name]+["unreviewed/worker-"+str(number)+".hepta"])
            with self.subTest(name=name),self.assertRaises(ValueError):
                validate_source_paths(changed)
    def test_extra_duplicate_unsorted_and_traversal_are_refused(self):
        from tools.capture_hia_native_source_manifest import validate_source_paths
        for paths in (self.paths+["unreviewed/extra.hepta"],self.paths+[self.paths[0]],
            list(reversed(self.paths)),tuple(self.paths),sorted(self.paths[:-1]+["../escape.hepta"])):
            with self.subTest(paths_type=type(paths).__name__),self.assertRaises(ValueError):
                validate_source_paths(paths)
    def test_complete_actual_git_blobs_and_descriptor_captures(self):
        from tools.capture_hia_native_source_manifest import capture
        with tempfile.TemporaryDirectory(prefix="hia-worker-source-")as directory:
            root=Path(directory).resolve();source=root/"source";source.mkdir()
            for name in self.paths:
                p=source/name;p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(("complete Worker source fixture: "+name+"\n").encode());p.chmod(0o644)
            (source/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").write_text(
                json.dumps({"schema":"hepta.hia.native-source-authority.v1","paths":self.paths})+"\n")
            def git(*args):
                return subprocess.check_output(["/usr/bin/git","--no-replace-objects","-C",str(source),*args],
                    stderr=subprocess.STDOUT)
            git("init","-q");git("add","--all")
            git("-c","user.name=Worker source test","-c","user.email=source-test@example.invalid",
                "-c","commit.gpgsign=false","commit","-qm","complete Worker source authority")
            with mock.patch("builtins.print"):
                report=capture(source,git("rev-parse","HEAD").decode().strip(),
                    git("rev-parse","HEAD^{tree}").decode().strip(),root/"capture")
            self.assertEqual([r["path"]for r in report["files"]],self.paths)
            self.assertTrue(report["all_git_blob_and_descriptor_bytes_verified"])
            self.assertEqual(report["source_before"],report["source_after"])
            self.assertEqual(struct.unpack_from("<Q",(root/"capture/source-manifest.hiasxm").read_bytes(),8)[0],1905)
            self.assertEqual(git("status","--porcelain=v1"),b"")
if __name__=="__main__":unittest.main()
