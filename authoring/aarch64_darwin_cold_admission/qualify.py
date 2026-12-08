"""Qualify the emitted HIA admission image on actual Darwin arm64 hardware."""
from pathlib import Path
import argparse
import collections
import hashlib
import importlib.util
import json
import os
import platform
import signal
import struct
import subprocess
import tarfile
import time
import traceback

from cases import cases, fixture

HERE = Path(__file__).resolve().parent
COMPILER = {"bytes": 1007372, "sha256": "4c02977a5778e25c2c51d0aee2896de28c16ff9c6cee38b7b6ff1d0f10afb11d"}
PACKER = {"bytes": 115724, "sha256": "b7cdb233bade7eff12ebc30c010fc3e4cb6f332300edf8025b3c5d69d0b7f2c5"}
PRIOR = {"bytes": 85215, "sha256": "82c5360a3e1f891052207595ed8d28df8ea6e9fbbf374c7293d19748eecb3ff4"}
HELPER = {"bytes": 49296, "sha256": "61caaa82b779266ad900b0ff985093f5aea6c88efd23deb2f4e8334a033987c4"}
CAP = 1048576

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def write(path, raw, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    if executable:
        path.chmod(0o500)

class Campaign:
    def __init__(self, base, output):
        assert platform.system() == "Darwin" and platform.machine() == "arm64"
        self.base = base.resolve(strict=True)
        self.out = output
        self.out.mkdir()
        self.started = time.monotonic()
        self.captured = {}
        self.report = {"schema": "hepta.hia.darwin-construction-receipt-admission-native.v1",
            "status": "running", "host": {"system": platform.system(), "machine": platform.machine()},
            "whole_work_seconds": 600, "automatic_retries": 0,
            "compiler_work_seconds": 20, "packer_work_seconds": 15, "observer_work_seconds": 20,
            "cleanup_seconds": 3, "cpu_seconds": 10, "file_bytes": 16 << 20,
            "descriptors": 32, "core_bytes": 0, "processes": [], "cases": [],
            "scope": "Admission of the prior-digest-bound six-stage construction receipt.",
            "receipt_data_proves_os_execution": False,
            "caller_must_supply_trusted_prior_trace_digest": True,
            "current_compiler_is_explicit_seed": True,
            "target_independent_preseed_claimed": False, "full_darwin_cold_qualified": False,
            "installation_qualified": False, "arbitrary_descendant_adoption_claimed": False,
            "whole_native_delivery_qualified": False}
        self.save()

    def save(self):
        (self.out / "OBSERVATION.json").write_bytes(canonical(self.report))

    def capture(self, path, name, wanted=None):
        raw = path.read_bytes()
        if wanted is not None:
            assert pin(raw) == wanted, (str(path), pin(raw), wanted)
        if str(path) in self.captured:
            assert self.captured[str(path)] == pin(raw)
        else:
            self.captured[str(path)] = pin(raw)
            write(self.out / "inputs" / name, raw)
        return raw

    def invoke(self, label, argv, raw=None, code=0, timeout=20):
        folder = self.out / "processes" / label
        folder.mkdir(parents=True)
        if raw is not None:
            write(folder / "stdin", raw)
        remaining = 600 - (time.monotonic() - self.started)
        assert remaining > 0
        intent = {"label": label, "argv": [str(v) for v in argv], "timeout_seconds": timeout,
            "remaining_whole_seconds": remaining, "cleanup_seconds": 3,
            "expected_returncode": code, "stdin": None if raw is None else pin(raw),
            "environment": {}}
        write(folder / "INTENT.json", canonical(intent))
        began = time.monotonic()
        timed_out = False
        absent = False
        with (folder / "stdout").open("xb") as stdout, (folder / "stderr").open("xb") as stderr:
            process = subprocess.Popen(intent["argv"], stdin=subprocess.PIPE if raw is not None else subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, env={}, start_new_session=True)
            try:
                process.communicate(input=raw, timeout=min(timeout, remaining))
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.communicate(timeout=3)
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                absent = True
            if not absent:
                os.killpg(process.pid, signal.SIGKILL)
        assert (folder / "stdout").stat().st_size <= 16 << 20
        assert (folder / "stderr").stat().st_size <= 16 << 20
        output, error = (folder / "stdout").read_bytes(), (folder / "stderr").read_bytes()
        row = dict(intent, returncode=process.returncode, timed_out=timed_out,
            leader_reaped=process.returncode is not None, owned_group_absent=absent,
            elapsed_seconds=time.monotonic()-began, stdout=pin(output), stderr=pin(error))
        write(folder / "RESULT.json", canonical(row))
        self.report["processes"].append(row)
        self.save()
        assert not timed_out and absent and process.returncode == code and error == b"", row
        return output

    def setup(self):
        manifest = json.loads(self.capture(HERE / "MANIFEST.json", "MANIFEST.json"))
        assert manifest["source_status_before"] == manifest["source_status_after"] == ""
        assert manifest["all_source_git_blobs_equal"]
        for name, wanted in manifest["files"].items():
            self.capture(HERE / name, name, wanted)
        definition = json.loads((HERE / "definition.json").read_bytes())
        self.source = (HERE / "admission.hepta").read_bytes()
        assert pin(self.source) == definition["source"]
        assert definition["scope"].startswith("Admission of a prior-digest-bound")
        assert not definition["full_darwin_cold_qualified"]
        assert definition["sha_relation"]["complete_original_ast_inverse_exact"]
        assert definition["input"]["bytes"] == 4224 and definition["workspace_bytes"] == 8192
        self.compiler = self.base / "scalar-native-v5/C2.exe"
        self.packer = self.base / "native-executable-v1/packer-P2"
        self.capture(self.compiler, "bound-C2.exe", COMPILER)
        self.capture(self.packer, "bound-P2.exe", PACKER)
        prior = json.loads(self.capture(self.base / "cold-construction-native-v3/OBSERVATION.json", "prior-construction-observation.json", PRIOR))
        assert prior["status"] == "PASS" and prior["native_six_stage_construction_component_qualified"]
        original = self.base / "cold-construction-native-v3/construction-cases/full-three-generations"
        request, trace = fixture()
        assert self.capture(original / "request", "actual-original.request") == request
        assert self.capture(original / "receipt", "actual-original.trace") == trace
        flat = (original / "private/cold-flat-1").read_bytes()
        wire = (original / "private/cold-wire-1").read_bytes()
        assert pin(flat) == definition["bound_profile"]["flat"]
        assert pin(wire) == definition["bound_profile"]["wire"]
        assert wire == b"HMACH1M1" + struct.pack("<3Q", len(flat), 0, 3) + flat
        self.captured[str(original / "private/cold-flat-1")] = pin(flat)
        self.captured[str(original / "private/cold-wire-1")] = pin(wire)
        helper_path = self.base / "qualify-darwin-scalar-native-v5.py"
        self.capture(helper_path, "retained-independent-macho-observer.py", HELPER)
        spec = importlib.util.spec_from_file_location("retained_macho_observer", helper_path)
        self.helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.helper)
        self.clang = Path("/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang")
        self.sdk = Path("/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk")
        assert (self.sdk / "usr/include/errno.h").is_file()
        self.capture(self.sdk / "SDKSettings.json", "observer-sdk-settings.json")
        self.clang_pin = pin(self.clang.read_bytes())
        self.report.update(source_head=manifest["head"], source_tree=manifest["tree"],
            source_manifest=pin((HERE / "MANIFEST.json").read_bytes()), source=pin(self.source),
            original_producer_source_head=definition["producer_source_head"],
            original_producer_evidence_head=definition["producer_evidence_head"],
            original_construction_observation=PRIOR, compiler=COMPILER, packer=PACKER,
            prior_original_request=pin(request), prior_original_trace=pin(trace),
            independently_reconstructed_pack_wire=pin(wire),
            native_hashes_and_semantics_owned_by_hia=True,
            host_tool_codegen_scope="bounded observation harness only",
            observer_sdk_path=str(self.sdk))
        self.save()

    def build(self):
        self.flat = self.invoke("native-compile-admission", [self.compiler], self.source, timeout=20)
        assert 0 < len(self.flat) <= CAP and len(self.flat) % 4 == 0
        flat_path = self.out / "admission.flat"
        write(flat_path, self.flat)
        packet = b"HMACH1M1" + struct.pack("<3Q", len(self.flat), 0, 3) + self.flat
        executable = self.invoke("native-pack-admission", [self.packer], packet, timeout=15)
        assert 0 < len(executable) <= CAP
        self.executable = self.out / "admission.exe"
        write(self.executable, executable, executable=True)
        self.invoke("native-signature-verify", ["/usr/bin/codesign", "--verify", "--strict", self.executable], timeout=30)
        assembly = self.out / "observer.S"
        write(assembly, ('.text\n.p2align 2\n.globl _hia_entry\n_hia_entry:\n.incbin "' + str(flat_path) + '"\n').encode())
        self.observer = self.out / "admission-observer"
        self.invoke("independent-observer-link", [self.clang, "-isysroot", self.sdk, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            HERE / "batch_observer.c", assembly, "-o", self.observer], timeout=30)
        observed = self.observer.read_bytes()
        inventory = self.helper.macho(observed)
        assert self.helper.text_at(observed, inventory, inventory["defined"]["_hia_entry"], len(self.flat)) == self.flat
        self.invoke("observer-signature-verify", ["/usr/bin/codesign", "--verify", "--strict", self.observer], timeout=30)
        self.observer_pin = pin(observed)
        self.executable_pin = pin(executable)
        self.report.update(native_flat=pin(self.flat), native_executable=self.executable_pin,
            independent_observer=self.observer_pin, complete_linked_hia_bytes_equal=True)
        self.save()

    def batch(self, index, rows):
        packet = b"HIDCAT01" + struct.pack("<Q", len(rows))
        for row in rows:
            packet += struct.pack("<3Q", len(row["input"]), row["capacity"], row["workspace"]) + row["input"]
        raw = self.invoke("buffer-batch-%03d" % index, [self.observer], packet, timeout=20)
        assert raw[:8] == b"HIDCAO01" and struct.unpack_from("<Q", raw, 8)[0] == len(rows)
        at = 16
        for row in rows:
            result, same_source, guards, same_work, capacity, workspace = struct.unpack_from("<6Q", raw, at)
            at += 48
            assert capacity == row["capacity"] and workspace == row["workspace"]
            output, scratch = raw[at:at+capacity], raw[at+capacity:at+capacity+workspace]
            at += capacity + workspace
            expected = row["expected"] + b"\xa5" * (capacity - len(row["expected"]))
            assert result == row["result"] and output == expected, (row["label"], result, row["result"], pin(output), pin(expected))
            assert same_source == guards == 1, row["label"]
            assert bool(same_work) == (scratch == bytes(workspace))
            if row["category"] in ("extent", "capacity") and result != 128:
                assert same_work == 1, row["label"]
            self.report["cases"].append({"label": row["label"], "category": row["category"],
                "input": pin(row["input"]), "output": pin(output), "workspace": pin(scratch),
                "result": result, "entire_output_expected": True,
                "input_and_canaries_unchanged": True, "workspace_unchanged": bool(same_work),
                "batch": index})
        assert at == len(raw)
        assert pin(self.observer.read_bytes()) == self.observer_pin
        self.save()

    def run(self):
        self.setup()
        self.build()
        rows = cases()
        for index, at in enumerate(range(0, len(rows), 256)):
            self.batch(index, rows[at:at+256])
        selected = [rows[0]]
        selected += [r for r in rows if r["label"] in (
            "request-word-016", "stage-2-reused-pid-start",
            "stage-4-required-file-identity-0", "summary-request-digest-byte-416",
            "duration-overflow", "refuse-input-trailing-byte")]
        assert len(selected) == 7
        for index, row in enumerate(selected):
            result = self.invoke("standalone-%02d-%s" % (index, row["label"]), [self.executable],
                row["input"], code=0 if row["result"] == 128 else 2, timeout=20)
            assert result == row["expected"]
        assert pin(self.executable.read_bytes()) == self.executable_pin
        for path, wanted in self.captured.items():
            assert pin(Path(path).read_bytes()) == wanted, path
        assert pin(self.clang.read_bytes()) == self.clang_pin
        counts = dict(collections.Counter(r["category"] for r in rows))
        assert counts["prior-byte-binding"] == 4224
        assert len(rows) == len(self.report["cases"])
        self.report.update(status="PASS", native_admission_qualified=True,
            original_mac_success_bytes_admitted=True, categories=counts,
            complete_native_buffer_cases=len(rows), standalone_cli_cases=len(selected),
            all_original_input_bytes_fail_closed=True,
            independently_rebound_semantic_refusals=counts["semantic"],
            rebound_data_positives_are_not_execution_claims=True,
            complete_input_before_after_equality=True,
            elapsed_seconds=time.monotonic()-self.started)
        assert self.report["elapsed_seconds"] < 600
        self.save()
        archive = self.out.with_name(self.out.name + ".tar.gz")
        with tarfile.open(archive, "x:gz") as stream:
            for path in sorted(self.out.rglob("*")):
                if path.is_file():
                    stream.add(path, arcname=path.relative_to(self.out), recursive=False)
        result = {"status": "PASS", "observation": pin((self.out / "OBSERVATION.json").read_bytes()),
            "complete_evidence_archive": pin(archive.read_bytes()),
            "source_head": self.report["source_head"], "native_flat": pin(self.flat),
            "native_executable": self.executable_pin,
            "complete_native_buffer_cases": len(rows), "categories": counts,
            "standalone_cli_cases": len(selected), "elapsed_seconds": self.report["elapsed_seconds"],
            "native_admission_qualified": True, "full_darwin_cold_qualified": False,
            "installation_qualified": False, "whole_native_delivery_qualified": False}
        write(self.out.with_name(self.out.name + ".RESULT.json"), canonical(result))
        print(json.dumps(result, sort_keys=True), flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    campaign = Campaign(args.base, args.output)
    try:
        campaign.run()
    except BaseException as error:
        campaign.report.update(status="FAIL", error=repr(error),
            traceback=traceback.format_exc(), elapsed_seconds=time.monotonic()-campaign.started)
        campaign.save()
        raise

if __name__ == "__main__":
    main()
