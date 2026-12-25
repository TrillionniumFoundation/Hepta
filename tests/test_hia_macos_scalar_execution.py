"""Real Mac invocation controls for the explicit scalar execution profile.

The ordinary Linux route and hosted object profile remain unchanged. The native
class uses the actual selected Apple toolchain and original bounded guardian;
no fake platform or mocked native return is used for its positive controls.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_macos_scalar_execution as execution
from hepta.clang_capture import run_bounded
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_store import AgentRejected
from hepta.hia_arm64_scalar import macos_arm64_scalar_object_profile
from hepta.hia_program import execute_program, verify_program


def document(typ="u64", count=2):
    value = lambda name: {"name": name, "type": typ}
    params = [value("p"+str(i)) for i in range(count)]
    rows = [{"op": "const", "args": [], "out": [value("v0")],
             "attrs": {"value": (1 << int(typ[1:]))-1}}]
    previous = "v0"
    for index, p in enumerate(params):
        name = "v"+str(index+1)
        rows.append({"op": ("int.add.wrap", "int.sub.wrap", "int.mul.wrap")[index%3],
                     "args": [previous, p["name"]], "out": [value(name)], "attrs": {}})
        previous = name
    return {"schema": "hepta.hia.program.v8", "module": "macos_execution_control",
        "functions": [{"name": "scalar_"+typ, "params": params, "returns": [typ],
            "effects": [], "entry": "entry", "blocks": [{"id": "entry",
                "params": deepcopy(params), "ops": rows, "term": {"op": "ret", "values": [previous]}}]}]}


class MacOSScalarExecutionSourceTests(unittest.TestCase):
    def test_hosted_object_profile_does_not_acquire_execution(self):
        profile = macos_arm64_scalar_object_profile()
        self.assertFalse(profile["native_execution_established"])
        self.assertFalse(profile["whole_native_delivery_qualified"])
        from hepta.hia_hosted_scalar_producer import HostedScalarObjectProducer
        selected = HostedScalarObjectProducer(profile["profile"]).description()
        for field in ("evaluate_supported", "adopt_supported", "rollback_supported"):
            self.assertFalse(selected[field])

    def test_nonmac_new_mode_is_explicitly_unsupported(self):
        with patch.object(execution.sys, "platform", "linux"):
            with self.assertRaisesRegex(AgentRejected, "Darwin arm64"):
                execution.run_macos_scalar_batch(b"", {}, [], image=None)

    def test_execution_owner_cannot_be_constructed_from_pins(self):
        with self.assertRaisesRegex(AgentRejected, "completed local Mac build"):
            execution.MacOSScalarImage(_token=object(), artifact_bytes=b"",
                object_bytes=b"", core_bytes=b"", export="f", parameter_types=(),
                result_type="u64", evidence_bytes=b"{}")

    def test_protocol_frame_is_fixed_and_canonical(self):
        frame = execution._request(((0, (1 << 64)-1),), 0, 1)
        self.assertEqual(frame, "HMAC1\n000000010000000000000001\n"
                         + "0000000000000000ffffffffffffffff"
                         + "0000000000000000"*4 + "\n")

    def test_capture_refuses_symlink_and_hardlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            one = root/"one"; one.write_bytes(b"content")
            (root/"link").symlink_to(one)
            with self.assertRaises(AgentRejected):
                execution._capture(root/"link")
            os.link(one, root/"two")
            with self.assertRaises(AgentRejected):
                execution._capture(one)

    def test_context_cleanup_preserves_original_exception(self):
        marker = RuntimeError("original-body")
        class Temporary:
            name = "/unused"
            def cleanup(self):
                raise OSError("cleanup-failed")
        with patch.object(execution.tempfile, "TemporaryDirectory", return_value=Temporary()):
            with self.assertRaises(RuntimeError) as caught:
                with execution._workspace("/unused", "test-"):
                    raise marker
        self.assertIs(caught.exception, marker)
        self.assertIn("cleanup-failed", " ".join(marker.__notes__))


@unittest.skipUnless(sys.platform == "darwin" and os.uname().machine == "arm64",
                     "requires the actual native Mac arm64 consumer")
class NativeMacOSScalarExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = os.environ.get("HEPTA_MACOS_SCALAR_TEST_SCRATCH")
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-mac-execution-tests-", dir=parent)
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name).resolve()
        cls.clang = os.environ.get("HEPTA_MACOS_SCALAR_CLANG",
            "/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang")
        cls.sdk = os.environ.get("HEPTA_MACOS_SCALAR_SDK",
            "/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk")
        cls.program = document()
        cls.image = execution.prepare_macos_scalar_image(cls.program,
            clang=cls.clang, sdk=cls.sdk, scratch_parent=cls.root)
        cls.evidence = {"build": cls.image.evidence(), "native_results": []}

    @classmethod
    def tearDownClass(cls):
        evidence = os.environ.get("HEPTA_MACOS_SCALAR_TEST_EVIDENCE")
        try:
            if evidence:
                target = Path(evidence)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("x", encoding="utf-8") as stream:
                    json.dump(cls.evidence, stream, sort_keys=True, indent=2)
                    stream.write("\n"); stream.flush(); os.fsync(stream.fileno())
        finally:
            cls.temporary.cleanup()

    def call(self, image=None, arguments=None, **updates):
        image = self.image if image is None else image
        arguments = [[0,0], [1,2], [(1<<64)-1,1], [0,(1<<64)-1]] if arguments is None else arguments
        options = {"warmup": 0, "repetitions": 1, "timeout_ms": 20000,
            "memory_bytes": None, "_mode": execution.MODE, "_execution_inputs": image,
            "_temporary_root": self.root}
        options.update(updates)
        self.evidence.setdefault("retained_images", {})[sha256(image.artifact_bytes).hexdigest()] = {
            "artifact_hex": image.artifact_bytes.hex(), "object_hex": image.object_bytes.hex(),
            "canonical_core": image.core_bytes.decode("utf-8"), "export": image.export}
        result = run_native_batch(image.artifact_bytes, image.signatures(),
            [{"function": image.export, "arguments": row} for row in arguments], **options)
        raw = result.pop("_execution_process_output", None)
        record = deepcopy(result)
        if raw is not None:
            record["raw_stdout"] = raw["stdout"].decode("ascii")
            record["raw_stderr"] = raw["stderr"].decode("ascii")
        self.evidence["native_results"].append(record)
        return result

    def test_actual_explicit_batch_matches_core_and_loaded_abi(self):
        arguments = [[0,0], [1,2], [(1<<64)-1,1], [0,(1<<64)-1]]
        result = self.call(arguments=arguments, warmup=1, repetitions=2)
        self.assertEqual(result["status"], "returned")
        self.assertTrue(result["termination_confirmed"])
        report = result["report"]
        self.assertNotEqual(report["reported_native_pid"], os.getpid())
        self.assertEqual(report["mapping_before"], report["mapping_after"])
        expected = [execute_program(verify_program(self.program), self.image.export, row, max_steps=128)["values"][0]
                    for row in arguments]
        self.assertEqual([row["result"] for row in report["observations"]], expected)
        self.assertFalse(report["scope"]["strict_linux_address_space_limit"])
        self.assertFalse(report["scope"]["agent_adoption_authorized"])

    def test_default_native_route_retains_its_original_mac_refusal(self):
        with self.assertRaisesRegex(AgentRejected, "requires Linux"):
            run_native_batch(self.image.artifact_bytes, self.image.signatures(), [],
                _temporary_root=self.root)

    def test_real_u8_u32_and_zero_argument_abi(self):
        for typ, count in (("u8",6), ("u32",0)):
            with self.subTest(typ=typ,count=count):
                program = document(typ, count)
                image = execution.prepare_macos_scalar_image(program, clang=self.clang,
                    sdk=self.sdk, scratch_parent=self.root)
                maximum = (1 << int(typ[1:]))-1
                arguments = [[0]*count, [maximum]*count, [1]*count]
                result = self.call(image=image, arguments=arguments)
                self.evidence.setdefault("other_builds", []).append(image.evidence())
                expected = [execute_program(verify_program(program), image.export, row, max_steps=128)["values"][0]
                            for row in arguments]
                self.assertEqual([row["result"] for row in result["report"]["observations"]], expected)

    def test_tampered_final_file_and_abi_are_rejected_before_native(self):
        bad = bytearray(self.image.artifact_bytes); bad[-1] ^= 1
        with self.assertRaisesRegex(AgentRejected, "bytes differ"):
            run_native_batch(bytes(bad), self.image.signatures(), [], _mode=execution.MODE,
                _execution_inputs=self.image, memory_bytes=None, timeout_ms=20000, _temporary_root=self.root)
        signatures = self.image.signatures()
        signatures[self.image.export]["params"][0] = "u8"
        with self.assertRaisesRegex(AgentRejected, "ABI differs"):
            run_native_batch(self.image.artifact_bytes, signatures, [], _mode=execution.MODE,
                _execution_inputs=self.image, memory_bytes=None, timeout_ms=20000, _temporary_root=self.root)

    def test_final_macho_header_and_text_mutations_are_rejected(self):
        for offset in (4,12,self.image.evidence()["final_image"]["function"]["file_offset"]):
            with self.subTest(offset=offset):
                bad = bytearray(self.image.artifact_bytes); bad[offset] ^= 1
                with self.assertRaises(AgentRejected):
                    execution.bind_macos_scalar_executable(bytes(bad), self.image.object_bytes, self.image.export)

    def test_invalid_call_budget_and_non_scalar_options_refuse(self):
        for options in ({"memory_bytes":256<<20}, {"timeout_ms":20001},
                {"timeout_ms":True}, {"capture_buffers":True}, {"foreign_buffer_exports":[["x","y"]]},
                {"warmup":True}, {"repetitions":0}):
            with self.subTest(options=options), self.assertRaises(AgentRejected):
                self.call(**options)
        for values in ([True,0], [-1,0], [1<<64,0], [0], [0,0,0]):
            with self.subTest(values=values), self.assertRaises(AgentRejected):
                self.call(arguments=[values])

    def test_detached_evidence_cannot_change_execution_image(self):
        evidence = self.image.evidence()
        evidence["final_image"]["artifact_sha256"] = "0"*64
        self.assertEqual(self.image.evidence()["final_image"]["artifact_sha256"],
                         sha256(self.image.artifact_bytes).hexdigest())

    def test_real_child_rejects_noncanonical_frame_before_hia_call(self):
        with execution._workspace(self.root, "bad-frame-") as root:
            path = root/"program"; execution._write(path, self.image.artifact_bytes, 0o500)
            outcome = run_bounded([str(path)], cwd=root, input_text="HMAC2\n",
                timeout=20, stdin_limit=1<<20, stdout_limit=65536, stderr_limit=65536)
            self.assertEqual(outcome.returncode, 74)
            self.assertEqual(outcome.raw_stdout, b"")
            self.assertIn("invocation protocol", outcome.stderr)
            self.evidence["native_results"].append({"negative":"noncanonical-frame",
                "returncode":outcome.returncode,"stdout":outcome.stdout,"stderr":outcome.stderr})

    def test_actual_output_corruption_fails_closed(self):
        outcome = self.call()
        raw = self.evidence["native_results"][-1]["raw_stdout"].encode("ascii")
        mutations = (raw.replace(b"mapping 0 before", b"mapping 0 wrong",1),
                     raw.replace(b"complete 4 0 1", b"complete 3 0 1"),
                     raw[:-1], raw+b"extra\n")
        for changed in mutations:
            with self.subTest(sha256=sha256(changed).hexdigest()), self.assertRaises(AgentRejected):
                execution._report(changed,self.image,4,0,1)

    def test_subminimum_remaining_budget_never_enters_solver(self):
        with patch.object(execution, "validate_arm64_scalar_object",
                          wraps=execution.validate_arm64_scalar_object) as actual_solver:
            for seconds in (0.000001, 0.05):
                with self.subTest(seconds=seconds):
                    with self.assertRaisesRegex(AgentRejected, "insufficient remaining proof budget"):
                        execution.prepare_macos_scalar_image(self.program,
                            clang=self.clang, sdk=self.sdk, scratch_parent=self.root,
                            timeout_seconds=seconds)
            self.assertEqual(actual_solver.call_count, 0)

    def test_user_export_has_a_distinct_host_entry_and_real_result(self):
        program = document()
        program["functions"][0]["name"] = "independent_user_entry"
        image = execution.prepare_macos_scalar_image(program, clang=self.clang,
            sdk=self.sdk, scratch_parent=self.root)
        self.evidence.setdefault("other_builds", []).append(image.evidence())
        final = image.evidence()["final_image"]
        self.assertEqual(image.evidence()["core_sha256"], verify_program(program).sha256)
        self.assertEqual(final["host_entry"]["symbol"], execution._OWNER_ENTRY)
        self.assertNotEqual(final["host_entry"]["file_offset"], final["function"]["file_offset"])
        arguments = [[0,0], [1,2], [(1<<64)-1,1]]
        result = self.call(image=image, arguments=arguments)
        expected = [execute_program(verify_program(program), "independent_user_entry", row, max_steps=128)["values"][0]
                    for row in arguments]
        self.assertEqual([x["result"] for x in result["report"]["observations"]], expected)

    def test_main_remains_explicitly_outside_original_object_proof_profile(self):
        program = document()
        program["functions"][0]["name"] = "main"
        self.assertEqual(verify_program(program).as_dict()["functions"][0]["name"], "main")
        with self.assertRaisesRegex(AgentRejected, "reserved export is unsupported"):
            execution.prepare_macos_scalar_image(program, clang=self.clang,
                sdk=self.sdk, scratch_parent=self.root)


    def test_preparation_final_serialization_cannot_return_after_deadline(self):
        # Only this module's clock advances after the actual final serialization.
        # Original compiler/capture/guardian clocks and native output are untouched.
        clock = execution.time
        original_json = execution.json
        advance = [0.0]
        record = {"boundary": "preparation_final_serialization", "completed": False,
                  "clock_scope": "execution-module-only", "native_output_mocked": False}
        class LocalClock:
            @staticmethod
            def monotonic():
                return clock.monotonic() + advance[0]
            @staticmethod
            def monotonic_ns():
                return clock.monotonic_ns() + int(advance[0] * 1000000000)
        class LocalJson:
            loads = staticmethod(original_json.loads)
            @staticmethod
            def dumps(value, *args, **kwargs):
                encoded = original_json.dumps(value, *args, **kwargs)
                if type(value) is dict and value.get("schema") == "hepta.hia.macos-scalar-local-build.v1":
                    record["completed"] = True
                    record["serialized_bytes"] = len(encoded.encode("utf-8"))
                    record["real_link_returncode"] = value["link"]["returncode"]
                    advance[0] = 120.0
                return encoded
        try:
            with patch.object(execution, "time", LocalClock), patch.object(execution, "json", LocalJson):
                with self.assertRaisesRegex(AgentRejected, "preparation deadline expired during closure"):
                    execution.prepare_macos_scalar_image(self.program, clang=self.clang,
                        sdk=self.sdk, scratch_parent=self.root, timeout_seconds=60)
        finally:
            self.evidence.setdefault("tail_deadline_controls", []).append(record)
        self.assertTrue(record["completed"])
        self.assertEqual(record["real_link_returncode"], 0)

    def test_native_final_output_hash_cannot_return_after_deadline(self):
        # The real call and guardian have completed before this final output hash.
        # A local clock shift exercises the final acceptance boundary deterministically.
        clock = execution.time
        original_sha256 = execution.sha256
        advance = [0.0]
        record = {"boundary": "native_final_output_hash", "completed": False,
                  "clock_scope": "execution-module-only", "native_output_mocked": False}
        class LocalClock:
            @staticmethod
            def monotonic():
                return clock.monotonic() + advance[0]
            @staticmethod
            def monotonic_ns():
                return clock.monotonic_ns() + int(advance[0] * 1000000000)
        def hashing(value=b"", *args, **kwargs):
            digest = original_sha256(value, *args, **kwargs)
            if type(value) is bytes and value.startswith(b"owner "):
                record["completed"] = True
                record["raw_stdout"] = value.decode("ascii")
                record["raw_stdout_sha256"] = digest.hexdigest()
                advance[0] = 40.0
            return digest
        try:
            with patch.object(execution, "time", LocalClock), patch.object(execution, "sha256", hashing):
                with self.assertRaisesRegex(AgentRejected, "native deadline expired during cleanup"):
                    self.call(arguments=[[1, 2]], timeout_ms=20000)
        finally:
            self.evidence.setdefault("tail_deadline_controls", []).append(record)
        self.assertTrue(record["completed"])
        self.assertTrue(record["raw_stdout"].endswith("complete 1 0 1\n"))

    def test_parent_image_is_not_a_fork_execution_authority(self):
        # No target execution in the fork; only the actual PID ownership guard.
        r,w = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(r)
            try:
                try:
                    execution._admit(self.image,self.image.artifact_bytes,
                        self.image.signatures(),[{"function":self.image.export,"arguments":[0,0]}],0,1)
                except AgentRejected:
                    os.write(w,b"refused")
                    os._exit(0)
                os._exit(1)
            finally:
                os._exit(2)
        os.close(w)
        try:
            data = os.read(r,32)
        finally:
            os.close(r)
        actual,status = os.waitpid(pid,0)
        self.assertEqual(actual,pid)
        self.assertEqual(status,0)
        self.assertEqual(data,b"refused")


if __name__ == "__main__":
    unittest.main()
