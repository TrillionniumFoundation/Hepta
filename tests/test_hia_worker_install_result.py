"""Native result contract after the separately qualified installation owner.

The small fixtures exercise the real result HIA program, not the complete
installation. They cannot attest a source tree or qualify an installation.
The native programs must be supplied explicitly with their source/image pins.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import unittest

from tools import generate_hia_worker_install_bind as author


ROOT = Path(__file__).resolve().parents[1]
NATIVE = "HEPTA_HIA_WORKER_INSTALL_RESULT_NATIVE"
EVIDENCE = "HEPTA_HIA_WORKER_INSTALL_RESULT_EVIDENCE"
SCHEMA = "hepta.hia.native-worker-install.v1"
KINDS = ("read", "readonly", "native", "evaluate-replay", "evaluate-intake", "evaluate-full")


def frame(parts):
    return (struct.pack("<8s3Q", b"HIAWIB01", 8, 0, len(parts))
            + b"".join(struct.pack("<Q", len(raw)) + raw for raw in parts))


def fixture(*, configured=True, path=b"/worker/fixture"):
    # This synthetic ELF is only hashed by the result formatter; it is never
    # loaded or represented as a real installed Worker.
    image = b"\x7fELF" + bytes(range(172))
    return [path, bytes(range(32)), b'{"profile":true}', image,
            *[("{\"kind\":\"" + name + "\"}").encode() for name in KINDS],
            struct.pack("<8s2Q", b"HIACTO01", 26, 20) + b"c" * 32 + b"m" * 32 + bytes(8),
            struct.pack("<Q", int(configured))]


def expected(parts):
    path, package, profile, image = parts[:4]
    path = path.decode("utf-8")
    result = {
        "schema": SCHEMA, "installed": True, "source_attested": True,
        "native_helpers_manifest": path + "/worker.json",
        "native_helpers_sha256": sha256(profile).hexdigest(),
        "package_sha256": package.hex(), "production_activated": False,
        "python_executable": path + "/hia-agent-worker",
        "native_worker_executable_sha256": sha256(image).hexdigest(),
        "hia_controller_manifest": path + "/controller/" + parts[10][24:56].hex() + "/hia-controller.json",
        "hia_controller_sha256": parts[10][56:88].hex(),
    }
    if struct.unpack("<Q", parts[11])[0] == 1:
        result["runtime_config"] = path + "/runtime-config.json"
    for kind, raw in zip(KINDS, parts[4:10], strict=True):
        label = kind.replace("-", "_")
        result["native_" + label + "_worker_manifest"] = path + "/" + kind + "-worker.json"
        result["native_" + label + "_worker_sha256"] = sha256(raw).hexdigest()
    return result


def refusals(parts):
    rows = []
    def part(label, index, raw):
        changed = list(parts)
        changed[index] = raw
        rows.append((label, frame(changed)))
    wire = frame(parts)
    rows.extend((("wrong-magic", b"BADMAGIC" + wire[8:]),
                 ("wrong-mode", wire[:8] + struct.pack("<Q", 9) + wire[16:]),
                 ("nonzero-selector", wire[:16] + struct.pack("<Q", 1) + wire[24:]),
                 ("missing-part", frame(parts[:-1])),
                 ("extra-part", frame([*parts, b"x"])),
                 ("truncated", wire[:-1]), ("trailing-byte", wire + b"x")))
    for label, raw in (("empty-path", b""), ("relative-path", b"relative"),
                       ("nul-path", b"/a\0b"), ("invalid-utf8-path", b"/\xc0\xaf"),
                       ("overlong-path", b"/" + b"x" * 4095)):
        part(label, 0, raw)
    part("short-package-pin", 1, bytes(31))
    part("long-package-pin", 1, bytes(33))
    part("short-profile", 2, b"{")
    part("oversized-profile", 2, b"x" * ((1 << 20) + 1))
    part("non-elf-worker", 3, b"NOPE" + parts[3][4:])
    part("short-worker", 3, parts[3][:175])
    part("oversized-worker", 3, b"\x7fELF" + bytes((2 << 20) - 3))
    for index, kind in enumerate(KINDS, 4):
        part("missing-" + kind + "-manifest", index, b"")
    for label, offset, value in (("controller-magic", 0, 0), ("controller-version", 8, 25),
                                 ("controller-count", 16, 19), ("controller-reserved", 88, 1)):
        raw = bytearray(parts[10]); struct.pack_into("<Q", raw, offset, value)
        part(label, 10, bytes(raw))
    part("short-controller-receipt", 10, parts[10][:-1])
    part("long-controller-receipt", 10, parts[10] + b"x")
    part("invalid-config-flag", 11, struct.pack("<Q", 2))
    part("short-config-flag", 11, bytes(7))
    return rows


class WorkerInstallResultSourceTests(unittest.TestCase):
    def test_current_and_retained_generated_sources_match_the_author(self):
        for protocol, suffix in (("03", ""), ("01", "_v1")):
            with self.subTest(protocol=protocol):
                rendered, _ = author.render(protocol)
                self.assertEqual(rendered.encode(), (ROOT / "examples/hia_bootstrap" /
                    ("source_worker_install_bind" + suffix + ".hepta")).read_bytes())

    def test_explicit_protocol_two_keeps_the_current_result_program(self):
        self.assertEqual(author.render("02")[0], author.render("03")[0])


class WorkerInstallResultNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get(NATIVE)
        if not value:
            raise ValueError("explicit pinned native result-program manifest is required")
        cls.manifest = Path(value).resolve(strict=True)
        cls.manifest_raw = cls.manifest.read_bytes()
        record = json.loads(cls.manifest_raw)
        if (record.get("schema") != "hepta.hia.worker-install-result-programs.v1"
                or set(record.get("programs", {})) != {"01", "03"}):
            raise ValueError("complete current and retained native result programs are required")
        cls.programs, cls.captured, cls.observations = {}, {}, []
        value = os.environ.get(EVIDENCE)
        if value == "":
            raise ValueError("result evidence directory must not be empty")
        cls.evidence = None if value is None else Path(value)
        if cls.evidence is not None:
            cls.evidence.mkdir(mode=0o700)
        for protocol, row in record["programs"].items():
            program = Path(row["path"])
            source = ROOT / "examples/hia_bootstrap" / ("source_worker_install_bind" +
                ("_v1" if protocol == "01" else "") + ".hepta")
            raw = program.read_bytes(); src = source.read_bytes()
            if (not program.is_absolute() or raw[:7] != b"\x7fELF\x02\x01\x01"
                    or sha256(raw).hexdigest() != row["sha256"]
                    or sha256(src).hexdigest() != row["source_sha256"]):
                raise ValueError("native result source or executable differs from its explicit pin")
            cls.programs[protocol] = program
            cls.captured.update({program: raw, source: src})

    @classmethod
    def tearDownClass(cls):
        if cls.manifest.read_bytes() != cls.manifest_raw or any(
                path.read_bytes() != raw for path, raw in cls.captured.items()):
            raise ValueError("native result qualification input changed")
        if cls.evidence is not None:
            (cls.evidence / "calls.json").write_text(
                json.dumps(cls.observations, sort_keys=True, indent=2) + "\n")

    def call(self, program, wire):
        # Keep the original 120-second work bound and at most 3 seconds to reap
        # a timed-out native process; these fixtures never enlarge that bound.
        child = subprocess.Popen([str(program), "build"], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={"PATH": ""}, start_new_session=True)
        try:
            stdout, stderr = child.communicate(wire, timeout=120)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            child.communicate(timeout=3)
            raise
        if self.evidence is not None:
            folder = self.evidence / str(len(self.observations)).zfill(3)
            folder.mkdir(mode=0o700)
            for name, raw in (("input.bin", wire), ("stdout.bin", stdout), ("stderr.bin", stderr)):
                (folder / name).write_bytes(raw)
            self.observations.append({"program": str(program),
                "program_sha256": sha256(self.captured[program]).hexdigest(),
                "input_sha256": sha256(wire).hexdigest(), "input_bytes": len(wire),
                "returncode": child.returncode, "stdout_sha256": sha256(stdout).hexdigest(),
                "stdout_bytes": len(stdout), "stderr_sha256": sha256(stderr).hexdigest(),
                "stderr_bytes": len(stderr), "work_timeout_seconds": 120,
                "cleanup_limit_seconds": 3, "child_reaped": child.returncode is not None})
        return child.returncode, stdout, stderr

    def test_native_result_preserves_every_identity_and_typed_success_field(self):
        for protocol, program in self.programs.items():
            for configured in (False, True):
                for path in (b"/worker/fixture", '/worker/quote"/slash\\/汉字'.encode()):
                    with self.subTest(protocol=protocol, configured=configured, path=path):
                        parts = fixture(configured=configured, path=path)
                        code, stdout, stderr = self.call(program, frame(parts))
                        self.assertEqual((code, stderr), (0, b""))
                        actual = json.loads(stdout)
                        self.assertEqual(actual, expected(parts))
                        self.assertIs(actual["installed"], True)
                        self.assertIs(actual["source_attested"], True)
                        self.assertIs(actual["production_activated"], False)

    def test_native_result_rejects_malformed_inputs_without_success_output(self):
        for protocol, program in self.programs.items():
            for label, wire in refusals(fixture()):
                with self.subTest(protocol=protocol, refusal=label):
                    code, stdout, stderr = self.call(program, wire)
                    self.assertNotEqual(code, 0)
                    self.assertEqual((stdout, stderr), (b"", b""))


if __name__ == "__main__":
    unittest.main()
