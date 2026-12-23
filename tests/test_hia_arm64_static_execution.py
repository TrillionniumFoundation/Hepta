"""Finite source controls; fabricated frames never count as Android execution."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_arm64_static_execution as owner
from hepta.hia_arm64_final_image import bind_arm64_scalar_final_image
from tests.test_hia_arm64_final_image import retained, ROOT
from tools.qualify_hia_macos_arm64_scalar import fixtures


class Arm64StaticExecutionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture, cls.final, cls.subjects = retained()
        cls.name, cls.core, cls.obj = cls.subjects[0]
        cls.cases = next(row["cases"] for row in fixtures() if row["name"] == cls.name)[:3]
        cls.nonce = bytes(range(1, 33))
        cls.bound = bind_arm64_scalar_final_image(cls.obj, cls.final, cls.name, owner.TARGET)
        cls.wire = owner.request_bytes(cls.core, cls.obj, cls.final, cls.cases, nonce=cls.nonce)

    def setUp(self):
        base = os.environ.get("HEPTA_HIA_ARM64_STATIC_SOURCE_EVIDENCE")
        if base:
            destination = Path(base)
            self.assertTrue(destination.is_absolute() and not destination.resolve().is_relative_to(ROOT))
            self.root = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=destination))
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-static-owner-source-")
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name)

    def frame(self, phase, *, wire=None, maps=None, rx=None, identity=None, observations=None):
        wire = self.wire if wire is None else wire
        fields = owner.REQUEST.unpack_from(wire)
        interval = fields[6]
        if maps is None:
            maps = (f"00400000-{0x400000 + interval:08x} r-xp 00000000 00:01 123 /memfd:hia-static (deleted)\n"
                    "10000000-10010000 r-xp 00000000 08:01 456 /data/local/tmp/owner.elf\n"
                    "20000000-20010000 rw-p 00000000 00:00 0\n").encode()
        if rx is None:
            rx = self.final[:interval]
        identities = [0, 1, 123, 63, 0x400000 + fields[7], 321, 0o100777, len(self.final), 0x20000000, 65536]
        if identity:
            for index, value in identity.items():
                identities[index] = value
        if phase == owner.READY_MAGIC:
            payload = wire
        else:
            if observations is None:
                observations = [owner.OBSERVATION.pack(case["expected"], 0x2000ffa0, 0x2000ffa0,
                    *[0x13579bdf24680000 | r for r in range(19, 30)], 19, 19) for case in self.cases]
            payload = b"".join(observations)
        return owner.FRAME.pack(phase, len(payload), len(maps), len(rx), *identities) + payload + maps + rx

    def test_complete_rx_interval_and_raw_frames_are_diagnostic_only(self):
        self.assertEqual(owner.REQUEST.size, 136)
        self.assertEqual(owner.REQUEST.unpack_from(self.wire)[6], 131072)
        ready, done = self.frame(owner.READY_MAGIC), self.frame(owner.DONE_MAGIC)
        result = owner.check_done(self.core, self.obj, self.final, self.cases, ready, done, nonce=self.nonce)
        self.assertEqual(result["completed_calls"], len(self.cases))
        self.assertEqual(result["loaded_before"]["loaded_executable_bytes"], 131072)
        self.assertFalse(result["serialized_evidence_is_authority"])
        self.assertFalse(result["mcp_arm_execution_enabled"])
        self.assertFalse(result["whole_final_executable_semantics_proved"])
        self.assertFalse(result["whole_abi_proved"])

    def test_boolean_overflow_wrong_target_profile_and_nonce_fail_before_solver(self):
        for options in ({"nonce": b"\0" * 32}, {"nonce": self.nonce[:-1]}, {"nonce": bytearray(self.nonce)},
                        {"nonce": self.nonce, "target": "arm64-apple-macos13"},
                        {"nonce": self.nonce, "profile": "checked_release"}):
            with self.subTest(options=options), patch.object(owner.linked, "validate_arm64_linked_function") as proof:
                with self.assertRaises(owner.Arm64StaticExecutionRejected):
                    owner.request_bytes(self.core, self.obj, self.final, self.cases, **options)
                proof.assert_not_called()
        for value in (True, -1, 1 << 64):
            bad = deepcopy(self.cases)
            # The first fixture has arguments; exercise original exact-u64 ingress.
            bad[0]["arguments"][0] = value
            with self.subTest(value=value), self.assertRaises(owner.Arm64StaticExecutionRejected):
                owner.request_bytes(self.core, self.obj, self.final, bad, nonce=self.nonce)

    def test_wrong_expected_result_and_mutable_case_types_cannot_authorize(self):
        cases = deepcopy(self.cases)
        cases[0]["expected"] ^= 1
        with self.assertRaises(owner.Arm64StaticExecutionRejected):
            owner.request_bytes(self.core, self.obj, self.final, cases, nonce=self.nonce)
        class Case(dict):
            pass
        for cases in (tuple(self.cases), [Case(self.cases[0])],
                      [{"arguments": tuple(self.cases[0]["arguments"]), "expected": self.cases[0]["expected"]}]):
            with self.subTest(kind=type(cases).__name__), self.assertRaises(owner.Arm64StaticExecutionRejected):
                owner.request_bytes(self.core, self.obj, self.final, cases, nonce=self.nonce)

    def test_nonce_final_entry_and_whole_page_rebinding_rejects_before_solver(self):
        ready = self.frame(owner.READY_MAGIC)
        changed_wire = bytearray(self.wire)
        # Change the first nonce byte without changing the program.
        changed_wire[104] ^= 1
        wrong_entry = self.frame(owner.READY_MAGIC, identity={4: self.bound.binding["function_virtual_address"] + 4})
        page = bytearray(self.final[:131072]); page[-1] ^= 1
        forms = (self.frame(owner.READY_MAGIC, wire=bytes(changed_wire)),
                 wrong_entry, self.frame(owner.READY_MAGIC, rx=bytes(page)),
                 ready[:-1], ready + b"x")
        for index, raw in enumerate(forms):
            with self.subTest(index=index), patch.object(owner.linked, "validate_arm64_linked_function") as proof:
                with self.assertRaises(owner.Arm64StaticExecutionRejected):
                    owner.authorize_ready(self.core, self.obj, self.final, self.cases, raw,
                        nonce=self.nonce, query_directory=self.root / str(index))
                proof.assert_not_called()

    def test_full_kernel_map_identity_permissions_offsets_aliases_and_order(self):
        good = self.frame(owner.READY_MAGIC)
        payload, maps, rx, identity = owner.split_frame(good, owner.READY_MAGIC)
        invalid = [maps.replace(b"r-xp", b"rwxp", 1),
                   maps.replace(b"00:01 123", b"00:01 124"),
                   maps.replace(b"00000000 00:01", b"00001000 00:01", 1),
                   maps.replace(b"00420000", b"00410000", 1),
                   maps.replace(b"00400000", b"00401000", 1),
                   b"".join(reversed(maps.splitlines(keepends=True))),
                   maps + b"20000000-20010000 r-xp 00000000 00:01 123 /memfd:alias\n",
                   maps[:-1]]
        for index, raw in enumerate(invalid):
            with self.subTest(index=index), self.assertRaises(owner.Arm64StaticExecutionRejected):
                owner._mapping(raw, identity, self.bound.binding)
        split = (b"00400000-00410000 r-xp 00000000 00:01 123 /memfd:hia\n"
                 b"00410000-00420000 r-xp 00010000 00:01 123 /memfd:hia\n")
        self.assertEqual(sum(row["bytes"] for row in owner._mapping(split, identity, self.bound.binding)), 131072)

    def test_seals_entry_identity_and_actual_abi_cannot_be_dropped_or_rebound(self):
        ready = self.frame(owner.READY_MAGIC)
        for field, value in ((0, 1), (1, 2), (2, 124), (3, 7), (4, 0x400000), (5, 322),
                             (6, 0o100700), (7, len(self.final) - 1)):
            with self.subTest(field=field), self.assertRaises(owner.Arm64StaticExecutionRejected):
                owner.check_done(self.core, self.obj, self.final, self.cases, ready,
                    self.frame(owner.DONE_MAGIC, identity={field: value}), nonce=self.nonce)
        original = owner.OBSERVATION.unpack(self.frame(owner.DONE_MAGIC)[owner.FRAME.size:
                         owner.FRAME.size + owner.OBSERVATION.size])
        for field in range(16):
            rows = [list(original) for _ in self.cases]
            for i, row in enumerate(rows):
                row[0] = self.cases[i]["expected"]
            rows[0][field] ^= 1
            raw = self.frame(owner.DONE_MAGIC, observations=[owner.OBSERVATION.pack(*r) for r in rows])
            with self.subTest(word=field), self.assertRaises(owner.Arm64StaticExecutionRejected):
                owner.check_done(self.core, self.obj, self.final, self.cases, ready, raw, nonce=self.nonce)

    def test_each_required_seal_and_exact_anonymous_mode_refuse_before_solver(self):
        ready = self.frame(owner.READY_MAGIC)
        _, _, _, identity = owner.split_frame(ready, owner.READY_MAGIC)
        self.assertEqual(identity["seals"], 63)
        self.assertEqual(identity["mode"], 0o100777)
        invalid = [{3: 63 ^ (1 << bit)} for bit in range(6)]
        invalid += [{3: value} for value in (0, 15, 47, 127, (1 << 64) - 1)]
        invalid += [{6: value} for value in (0o100500, 0o100700, 0o100677, 0o100776, 0o104777)]
        for identity in invalid:
            with self.subTest(identity=identity), patch.object(
                    owner.linked, "validate_arm64_linked_function") as proof:
                with self.assertRaises(owner.Arm64StaticExecutionRejected):
                    owner.authorize_ready(self.core, self.obj, self.final, self.cases,
                        self.frame(owner.READY_MAGIC, identity=identity), nonce=self.nonce,
                        query_directory=self.root / "invalid-sealed-identity")
                proof.assert_not_called()
                with self.assertRaises(owner.Arm64StaticExecutionRejected):
                    owner.check_done(self.core, self.obj, self.final, self.cases, ready,
                        self.frame(owner.DONE_MAGIC, identity=identity), nonce=self.nonce)

    def test_sealed_file_identity_does_not_replace_actual_private_rx_bytes(self):
        ready = self.frame(owner.READY_MAGIC)
        # File seals do not forbid a MAP_PRIVATE COW page. Preserve all
        # descriptor/map fields while changing only the actual RX readback.
        page = bytearray(self.final[:131072])
        page[-1] ^= 1
        with self.assertRaises(owner.Arm64StaticExecutionRejected):
            owner.check_done(self.core, self.obj, self.final, self.cases, ready,
                self.frame(owner.DONE_MAGIC, rx=bytes(page)), nonce=self.nonce)

    def test_five_original_obligations_are_fresh_and_unknown_cannot_send_go(self):
        ready = self.frame(owner.READY_MAGIC)
        result = owner.authorize_ready(self.core, self.obj, self.final, self.cases, ready,
            nonce=self.nonce, query_directory=self.root / "fresh")
        self.assertEqual([r["result"] for r in result["proof"]["object_validation"]["obligations"]],
                         ["sat"] + ["unsat"] * 4)
        self.assertEqual(result["native_calls"], 0)
        self.assertFalse(result["serialized_evidence_is_authority"])
        proof = result["proof"]
        for label, mutate in (
            ("unknown", lambda x: x.update(status="unknown")),
            ("unsupported", lambda x: x.update(status="unsupported", ok=False)),
            ("missing-proof", lambda x: x["object_validation"].pop("obligations")),
            ("unknown-obligation", lambda x: x["object_validation"]["obligations"][4].update(result="unknown")),
            ("other-final", lambda x: x.update(final_image_sha256="0" * 64)),
            ("other-core", lambda x: x.update(core_sha256="0" * 64)),
        ):
            changed = deepcopy(proof); mutate(changed)
            with self.subTest(label=label), patch.object(owner.linked, "validate_arm64_linked_function", return_value=changed):
                with self.assertRaises((owner.Arm64StaticExecutionRejected, ValueError)):
                    owner.authorize_ready(self.core, self.obj, self.final, self.cases, ready,
                        nonce=self.nonce, query_directory=self.root / label)

    def test_source_inode_replacement_is_refused_after_a_real_fresh_proof(self):
        source_root = self.root / "source"
        source_root.mkdir()
        for name in owner.SOURCE_FILES:
            target = source_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
            target.chmod(0o644)
        actual = owner.linked.validate_arm64_linked_function
        def replace_after_proof(*args, **kwargs):
            result = actual(*args, **kwargs)
            target = source_root / owner.SOURCE_FILES[1]
            replacement = target.with_suffix(".replacement")
            replacement.write_bytes(target.read_bytes())
            replacement.chmod(0o644)
            os.replace(replacement, target)
            return result
        with patch.object(owner, "__file__", str(source_root / "hepta/hia_arm64_static_execution.py")), \
             patch.object(owner.linked, "validate_arm64_linked_function", side_effect=replace_after_proof):
            with self.assertRaisesRegex(owner.Arm64StaticExecutionRejected, "source changed"):
                owner.authorize_ready(self.core, self.obj, self.final, self.cases,
                    self.frame(owner.READY_MAGIC), nonce=self.nonce, query_directory=self.root / "source-drift")

    def subject_files(self):
        from tools import qualify_hia_android_arm64_static_execution as command
        data = {"source": self.core, "object": self.obj, "final_image": self.final,
                "cases": json.dumps(self.cases, sort_keys=True).encode()}
        doc = {"schema": command.SUBJECT_SCHEMA, "profile": owner.PROFILE, "target": owner.TARGET}
        for name, raw in data.items():
            path = self.root / ("input-" + name)
            path.write_bytes(raw)
            doc[name] = {"path": str(path), "sha256": sha256(raw).hexdigest()}
        manifest = self.root / "subject.json"
        manifest.write_text(json.dumps(doc, sort_keys=True))
        return manifest, doc, data

    def test_cli_subject_uses_original_bytes_and_rejects_wrong_target_and_hardlinks(self):
        from tools import qualify_hia_android_arm64_static_execution as command
        path, doc, expected = self.subject_files()
        data, cases, records = command.capture_subject(path, sha256(path.read_bytes()).hexdigest())
        self.assertEqual(data, expected)
        self.assertEqual(cases, self.cases)
        for target in ("aarch64-unknown-linux-gnu", "arm64-apple-macos13"):
            changed = deepcopy(doc); changed["target"] = target
            path.write_text(json.dumps(changed))
            with self.subTest(target=target), self.assertRaises(owner.Arm64StaticExecutionRejected):
                command.capture_subject(path, sha256(path.read_bytes()).hexdigest())
        path.write_text(json.dumps(doc))
        member = Path(doc["final_image"]["path"])
        os.link(member, self.root / "alias")
        with self.assertRaisesRegex(owner.Arm64StaticExecutionRejected, "single-link"):
            command.capture_subject(path, sha256(path.read_bytes()).hexdigest())

    def test_cli_same_bytes_new_input_inode_is_not_the_original_custody(self):
        from tools import qualify_hia_android_arm64_static_execution as command
        path, doc, _ = self.subject_files()
        pin = sha256(path.read_bytes()).hexdigest()
        before = command.capture_subject(path, pin)
        target = Path(doc["object"]["path"])
        replacement = self.root / "new-object"
        replacement.write_bytes(target.read_bytes()); os.replace(replacement, target)
        after = command.capture_subject(path, pin)
        self.assertEqual(before[:2], after[:2])
        self.assertNotEqual(before[2]["object"]["physical"], after[2]["object"]["physical"])

    def test_cli_bad_subject_never_reaches_tools_or_device(self):
        from tools import qualify_hia_android_arm64_static_execution as command
        path, doc, _ = self.subject_files()
        doc["target"] = "aarch64-unknown-linux-gnu"; path.write_text(json.dumps(doc))
        source = self.root / "source.json"
        source.write_text(json.dumps({name: "0" * 64 for name in owner.SOURCE_FILES}))
        tool = self.root / "tool.json"; tool.write_text("{}")
        output = self.root / "cli-refusal"
        with patch.object(command, "complete_source_snapshot", return_value={"source-control": True}), \
             patch.object(command, "run_bounded", side_effect=AssertionError("device/tool action")) as action:
            result = command.main(["--source-manifest", str(source), "--source-tree", "0" * 40,
                "--tool-device-manifest", str(tool), "--subject-manifest", str(path),
                "--subject-manifest-sha256", sha256(path.read_bytes()).hexdigest(),
                "--device-directory", "/data/local/tmp/hia-static-final-source-control-00000001",
                "--output", str(output)])
        self.assertEqual(result, 1)
        action.assert_not_called()
        report = json.loads((output / "summary.json").read_bytes())
        self.assertEqual(report["status"], "HOLD")
        self.assertEqual(report["native_requests"], 0)
        self.assertEqual(report["commands"], [])
        self.assertFalse(report["physical_device_qualified"])
        self.assertFalse(report["same_child_x86_release_profile"])

    def test_selector_factory_failure_starts_no_child(self):
        import selectors
        with patch.object(selectors, "DefaultSelector", side_effect=OSError(24, "controlled factory failure")), \
             patch.object(subprocess, "Popen") as launch:
            with self.assertRaises(OSError):
                owner._Pipes([sys.executable, "-B", "-c", "pass"], 0)
        launch.assert_not_called()

    def test_popen_failure_closes_the_real_selector(self):
        import selectors
        selector = selectors.DefaultSelector()
        with patch.object(selectors, "DefaultSelector", return_value=selector), \
             patch.object(subprocess, "Popen", side_effect=OSError(24, "controlled launch failure")):
            with self.assertRaises(OSError):
                owner._Pipes([sys.executable, "-B", "-c", "pass"], 0)
        self.assertIsNone(selector.get_map())

    def test_real_owned_child_is_reaped_when_pipe_initialization_fails(self):
        import time
        real, created = subprocess.Popen, []
        def tracked(*args, **kwargs):
            process = real(*args, **kwargs)
            created.append(process)
            return process
        with patch.object(subprocess, "Popen", side_effect=tracked), \
             patch.object(os, "set_blocking", side_effect=OSError(24, "controlled pipe failure")):
            with self.assertRaises(OSError):
                owner._Pipes([sys.executable, "-I", "-B", "-c", "import time;time.sleep(15)"],
                             time.monotonic() + owner.WALL_SECONDS)
        self.assertEqual(len(created), 1)
        self.assertIsNotNone(created[0].returncode)
        self.assertTrue(all(getattr(created[0], name).closed for name in ("stdin", "stdout", "stderr")))
        with self.assertRaises(ChildProcessError):
            os.waitid(os.P_PID, created[0].pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)

    def test_private_caller_stack_is_bound_before_go_and_to_the_actual_return_sp(self):
        ready = self.frame(owner.READY_MAGIC)
        _, maps, _, identity = owner.split_frame(ready, owner.READY_MAGIC)
        self.assertEqual(owner._stack_mapping(maps, identity)["entry_sp"], 0x2000ffa0)
        variants = [maps.replace(b"20000000-20010000 rw-p 00000000 00:00 0\n", b""),
                    maps.replace(b"rw-p", b"rw-s"), maps.replace(b"rw-p", b"rwxp"),
                    maps.replace(b"00:00 0", b"00:00 1"),
                    maps.replace(b"20010000", b"2000f000")]
        for index, changed in enumerate(variants):
            with self.subTest(case=index), patch.object(owner.linked, "validate_arm64_linked_function") as proof:
                with self.assertRaises(owner.Arm64StaticExecutionRejected):
                    owner.authorize_ready(self.core, self.obj, self.final, self.cases,
                        self.frame(owner.READY_MAGIC, maps=changed), nonce=self.nonce,
                        query_directory=self.root / ("bad-stack-" + str(index)))
                proof.assert_not_called()
        for address in (0, 0x20000001, (1 << 64) - 32):
            with self.subTest(address=address), self.assertRaises(owner.Arm64StaticExecutionRejected):
                owner._stack_mapping(maps, {**identity, "stack_address": address})
        self.assertTrue((ROOT / "tools/android_arm64_static_execution_owner.S").read_bytes().startswith(
            (ROOT / "tools/android_arm64_scalar_observer.S").read_bytes()))

    def fake_adb(self, mode):
        # This real local pipe/process control makes no ARM/device claim.
        source = "#!" + sys.executable + "\n" + r"""
import os,struct,sys
H=struct.Struct('<8s12Q32s')
def read(n):
 b=bytearray()
 while len(b)<n:
  c=sys.stdin.buffer.read(n-len(b))
  if not c: return bytes(b)
  b.extend(c)
 return bytes(b)
h=read(H.size);w=H.unpack(h);tail=read(w[1]+w[11]*56);wire=h+tail
maps=('00400000-%08x r-xp 00000000 00:01 123 /memfd:source-test' % (0x400000+w[6])).encode()+bytes([10])
maps+=b'20000000-20010000 rw-p 00000000 00:00 0'+bytes([10])
ident=(0,1,123,63,0x400000+w[7],os.getpid(),0o100777,w[1],0x20000000,65536)
rx=tail[:w[6]]
def frame(m,p):
 return struct.pack('<8s13Q',m,len(p),len(maps),len(rx),*ident)+p+maps+rx
rows=[]
for i in range(w[11]):
 expected=struct.unpack_from('<7Q',tail,w[1]+56*i)[6]
 rows.append(struct.pack('<16Q',expected,0x2000ffa0,0x2000ffa0,*[0x13579bdf24680000|r for r in range(19,30)],19,19))
ready=frame(b'HIAARDY1',wire);done=frame(b'HIAADON1',b''.join(rows))
sys.stdout.buffer.write(ready);sys.stdout.buffer.flush()
MODE=MODE_TOKEN
if MODE=='early':
 sys.stdout.buffer.write(done);sys.stdout.buffer.flush()
go=read(16+len(ready));rest=sys.stdin.buffer.read(1)
if go!=b'HIA_ARM64_GO_V1'+bytes([10])+ready or rest:
 sys.exit(74)
if MODE!='early':
 sys.stdout.buffer.write(done);sys.stdout.buffer.flush()
""".replace("MODE_TOKEN", repr(mode))
        path = self.root / ("fake-adb-" + mode)
        path.write_text(source)
        path.chmod(0o700)
        return path

    def test_actual_pipe_owner_performs_fresh_proof_and_private_nonce_each_time(self):
        adb = self.fake_adb("normal")
        argv = [str(adb), "-t", "1", "shell", "-T", "/data/local/tmp/hia-source-control/owner.elf"]
        results = []
        for index in range(2):
            out = self.root / ("pipe-" + str(index))
            result = owner._run_owned_adb(self.core, self.obj, self.final, self.cases, argv, out,
                expected_adb_sha256=sha256(adb.read_bytes()).hexdigest())
            self.assertEqual(result["status"], "ORIGINAL_PROOF_AND_COMPLETE_LOADED_BYTES_OBSERVED", result)
            self.assertTrue(result["go_sent"])
            self.assertTrue(result["cleanup"]["leader_reaped"])
            self.assertFalse(result["physical_device_qualified"])
            self.assertEqual(result["native_calls"], len(self.cases))
            results.append((out / "request.bin").read_bytes())
        self.assertNotEqual(results[0][104:136], results[1][104:136])

    def test_partial_authorization_is_hold_with_actual_write_count_and_reaped_child(self):
        adb = self.fake_adb("normal")
        argv = [str(adb), "-t", "1", "shell", "-T", "/data/local/tmp/hia-source-control/owner.elf"]
        real = owner._Pipes.supply
        def partial(pipe, payload, *, close=False):
            if payload.startswith(owner.GO):
                real(pipe, payload[:7])
                raise BrokenPipeError("controlled failure after seven real pipe bytes")
            return real(pipe, payload, close=close)
        with patch.object(owner._Pipes, "supply", partial):
            result = owner._run_owned_adb(self.core, self.obj, self.final, self.cases, argv,
                self.root / "partial-go", expected_adb_sha256=sha256(adb.read_bytes()).hexdigest())
        self.assertEqual(result["status"], "HOLD")
        self.assertTrue(result["go_write_attempted"])
        self.assertEqual(result["go_bytes_written"], 7)
        self.assertFalse(result["go_sent"])
        self.assertIsNone(result["native_calls"])
        self.assertTrue(result["cleanup"]["leader_reaped"])

    def test_unknown_and_premature_done_never_write_an_authorization(self):
        for mode in ("normal", "early"):
            adb = self.fake_adb(mode)
            argv = [str(adb), "-t", "1", "shell", "-T", "/data/local/tmp/hia-source-control/owner.elf"]
            with patch.object(owner.linked, "validate_arm64_linked_function",
                              return_value={"ok": False, "status": "unknown"}):
                result = owner._run_owned_adb(self.core, self.obj, self.final, self.cases, argv,
                    self.root / ("refusal-" + mode), expected_adb_sha256=sha256(adb.read_bytes()).hexdigest())
            self.assertEqual(result["status"], "HOLD")
            self.assertFalse(result["go_write_attempted"])
            self.assertEqual(result["native_calls"], 0)
            self.assertTrue(result["cleanup"]["leader_reaped"])



    def test_raw_evidence_write_failure_cannot_bypass_owned_child_cleanup(self):
        import errno
        for filename in ("remaining.stdout.raw", "stderr.raw"):
            with self.subTest(filename=filename):
                adb = self.fake_adb("normal")
                argv = [str(adb), "-t", "1", "shell", "-T", "/data/local/tmp/hia-source-control/owner.elf"]
                created, events = [], []
                initialize, close = owner._Pipes.__init__, owner._Pipes.close
                write = Path.write_bytes
                def remember(pipe, *args, **kwargs):
                    initialize(pipe, *args, **kwargs)
                    created.append(pipe)
                def reap(pipe):
                    result = close(pipe)
                    events.append(("cleanup", result["leader_reaped"]))
                    return result
                def quota(path, raw):
                    if path.name == filename:
                        events.append(("write-refused", filename))
                        raise OSError(errno.EDQUOT, "controlled evidence quota failure")
                    return write(path, raw)
                try:
                    with patch.object(owner._Pipes, "__init__", remember), \
                         patch.object(owner._Pipes, "close", reap), \
                         patch.object(Path, "write_bytes", quota), \
                         patch.object(owner.linked, "validate_arm64_linked_function",
                                      return_value={"ok": False, "status": "unknown"}):
                        result = owner._run_owned_adb(self.core, self.obj, self.final, self.cases, argv,
                            self.root / ("quota-" + filename),
                            expected_adb_sha256=sha256(adb.read_bytes()).hexdigest())
                    self.assertEqual(len(created), 1)
                    self.assertIsNotNone(created[0].process.returncode)
                    self.assertEqual(events[0], ("cleanup", True))
                    self.assertEqual(result["status"], "HOLD")
                    self.assertFalse(result["go_sent"])
                    self.assertTrue(result["cleanup"]["leader_reaped"])
                    self.assertEqual([row["path"] for row in result["evidence_errors"]], [filename])
                    self.assertEqual(result["evidence_errors"][0]["type"], "OSError")
                finally:
                    # Reap this test's real child even on the original defective
                    # implementation; never cancel unrelated host processes.
                    for pipe in created:
                        close(pipe)

    def test_final_report_write_failure_is_hold_after_owned_child_reaping(self):
        import errno
        adb = self.fake_adb("normal")
        argv = [str(adb), "-t", "1", "shell", "-T", "/data/local/tmp/hia-source-control/owner.elf"]
        created = []
        initialize, close, opened = owner._Pipes.__init__, owner._Pipes.close, Path.open
        def remember(pipe, *args, **kwargs):
            initialize(pipe, *args, **kwargs)
            created.append(pipe)
        def quota(path, *args, **kwargs):
            if path.name == "report.json" and args and args[0] == "x":
                raise OSError(errno.EDQUOT, "controlled final report quota failure")
            return opened(path, *args, **kwargs)
        try:
            with patch.object(owner._Pipes, "__init__", remember), patch.object(Path, "open", quota):
                result = owner._run_owned_adb(self.core, self.obj, self.final, self.cases, argv,
                    self.root / "final-report-quota",
                    expected_adb_sha256=sha256(adb.read_bytes()).hexdigest())
            self.assertEqual(len(created), 1)
            self.assertIsNotNone(created[0].process.returncode)
            self.assertEqual(result["status"], "HOLD")
            self.assertTrue(result["cleanup"]["leader_reaped"])
            self.assertTrue(result["go_sent"])
            self.assertEqual(result["report_write_error"]["type"], "OSError")
        finally:
            for pipe in created:
                close(pipe)

    def test_actual_shared_c_request_and_authorization_chunk_parsers(self):
        compiler = shutil.which("cc") or shutil.which("clang")
        self.assertIsNotNone(compiler, "the original C toolchain is required for native parser controls")
        program = r"""
#include <stdio.h>
#include "hia_arm64_static_execution_wire.h"
static unsigned char raw[2*(HIA_REQUEST_BYTES+HIA_FINAL_LIMIT+HIA_CASE_LIMIT*56)+16];
int main(int argc,char **argv) {
 (void)argv;
 size_t n=fread(raw,1,sizeof(raw),stdin);
 if(ferror(stdin)||!feof(stdin))return 9;
 if(argc==2)return hia_static_maps((const char *)raw,n,0,1,123,131072)?0:1;
 if(argc==3)return hia_static_statx(raw,n,EXPECTED_FINAL_BYTES,2000,2000)?0:1;
 if(argc==4) {
  if(hia_static_stack_maps((const char *)raw,n,(hia_u64)-32,65536)||
     hia_static_stack_maps((const char *)raw,n,0x20000001,65536)||
     hia_static_stack_maps((const char *)raw,n,0x20000000,65537))return 5;
  return hia_static_stack_maps((const char *)raw,n,0x20000000,65536)?0:1;
 }
 struct hia_static_request r;
 if(n<HIA_REQUEST_BYTES||!hia_static_header(raw,HIA_REQUEST_BYTES,&r))return 1;
 size_t total=HIA_REQUEST_BYTES+r.final_bytes+r.cases*56;
 if(n!=2*total+16||!hia_static_elf(raw+HIA_REQUEST_BYTES,r.final_bytes,&r)||
    !hia_static_cases(raw+HIA_REQUEST_BYTES+r.final_bytes,r.cases*56,&r)||
    !hia_static_authorization_prefix(raw+total,16))return 2;
 for(size_t at=0;at<total;) {
  size_t count=total-at;if(count>4096)count=4096;
  if(!hia_static_authorization_chunk(raw,total,at,raw+total+16+at,count))return 3;
  at+=count;
 }
 if(hia_static_authorization_chunk(raw,total,total,raw,1)||
    hia_static_authorization_chunk(raw,total,0,raw,0))return 4;
 return 0;
}
"""
        program = program.replace("EXPECTED_FINAL_BYTES", str(len(self.final)))
        executable = self.root / "wire-controls"
        built = subprocess.run([compiler, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", str(ROOT / "tools"), "-x", "c", "-", "-o", str(executable)],
            input=program.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=False)
        self.assertEqual(built.returncode, 0, built.stderr.decode())
        maps = b"00400000-00420000 r-xp 00000000 00:01 123 /memfd:source\n"
        for raw, expected in ((maps, 0), (maps.replace(b"r-xp", b"rwxp"), 1),
                              (maps.replace(b"00:01 123", b"00:01 124"), 1),
                              (maps.replace(b"00000000 00:01", b"00001000 00:01"), 1),
                              (maps[:-1], 1), (maps + maps, 1),
                              (maps + b"10000000-10010000 r-xp 00000000 00:01 123 /alias\n", 1)):
            observed = subprocess.run([str(executable), "maps"], input=raw,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3, check=False)
            self.assertEqual(observed.returncode, expected)
        stack = b"20000000-20010000 rw-p 00000000 00:00 0\n"
        for raw, expected in ((stack, 0), (stack.replace(b"rw-p", b"rwxp"), 1),
                              (stack.replace(b"rw-p", b"rw-s"), 1),
                              (stack.replace(b"00:00 0", b"00:00 1"), 1),
                              (stack.replace(b"20010000", b"2000f000"), 1)):
            result = subprocess.run([str(executable), "stack", "caller", "range"], input=raw,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3, check=False)
            self.assertEqual(result.returncode, expected)
        record = bytearray(256)
        struct.pack_into("<I", record, 0, 0x3df)
        struct.pack_into("<II", record, 20, 2000, 2000)
        struct.pack_into("<H", record, 28, 0o100777)
        struct.pack_into("<QQ", record, 32, 123, len(self.final))
        def statx(raw):
            return subprocess.run([str(executable), "statx", "record"], input=raw,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3, check=False).returncode
        self.assertEqual(statx(bytes(record)), 0)
        for mask in (0x3df & ~0x40, 0x3df & ~0x80, 0x31f, 0):
            changed = bytearray(record); struct.pack_into("<I", changed, 0, mask)
            self.assertNotEqual(statx(bytes(changed)), 0)
        for at, fmt, value in ((16, "<I", 1), (20, "<I", 0), (24, "<I", 0),
                               (28, "<H", 0o100700), (32, "<Q", 0), (40, "<Q", 0)):
            changed = bytearray(record); struct.pack_into(fmt, changed, at, value)
            self.assertNotEqual(statx(bytes(changed)), 0)
        self.assertNotEqual(statx(bytes(record[:-1])), 0)
        complete = self.wire + owner.GO + self.wire
        def invoke(raw):
            return subprocess.run([str(executable)], input=raw, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=3, check=False).returncode
        self.assertEqual(invoke(complete), 0)
        # Same nonce with different final bytes, a different nonce, wrong entry,
        # incomplete GO and trailing bytes all fail in the original shared C.
        for at in (len(self.wire) + len(owner.GO) + 104,
                   len(self.wire) + len(owner.GO) + owner.REQUEST.size + 131071,
                   len(self.wire) + len(owner.GO) + 56,
                   len(self.wire)):
            changed = bytearray(complete); changed[at] ^= 1
            with self.subTest(offset=at):
                self.assertNotEqual(invoke(bytes(changed)), 0)
        for raw in (complete[:-1], complete + b"x"):
            self.assertNotEqual(invoke(raw), 0)
        for at, value in ((8, (1 << 64) - 1), (40, 131073), (48, 65536), (56, (1 << 64) - 4),
                          (72, 7), (80, 16), (88, 0), (96, 1)):
            changed = bytearray(self.wire); struct.pack_into("<Q", changed, at, value)
            with self.subTest(header=at):
                self.assertNotEqual(invoke(bytes(changed) + owner.GO + bytes(changed)), 0)


if __name__ == "__main__":
    unittest.main()
