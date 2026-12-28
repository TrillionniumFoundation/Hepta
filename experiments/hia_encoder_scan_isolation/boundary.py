"""Observe the installed SIMD API and the distinct checked Worker entry."""
from __future__ import annotations

from argparse import Namespace
from hashlib import sha256
from importlib.metadata import distribution, version
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import sysconfig

PAYLOAD = "ac1ebd2022663e84d7ea61d10559ca18f04635e3bca8cd89900cacac29b58d9e"
MANIFEST = "099dc37105e3a98129531eabca739cad7431c4e1f06ae75ea314a8b2b6f2c0ed"
ORIGINALS = {
    "compare_installed.py": "bd74e3c6b47a342cb8b57e3e513d649a8277ca553785d03e9c31ac47a5421a58",
    "check_controls.py": "500cc8866e466de7901a698796508682e2a42d4b0b46387898af7d24818882aa",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def check_wheel():
    root = Path(sysconfig.get_paths()["purelib"]).resolve()
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.prefix != sys.base_prefix
            and root.is_relative_to(Path(sys.prefix).resolve()), "use isolated wheel venv")
    require(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "ambient selector")
    dist = distribution("hia-core")
    files = {str(p): digest((root / p).read_bytes()) for p in dist.files
             if str(p).startswith("hepta/") and p.suffix != ".pyc"}
    actual = {str(p.relative_to(root)) for p in (root / "hepta").rglob("*")
              if p.is_file() and p.suffix != ".pyc"}
    require(len(files) == 515 and actual == set(files) and dist.version == "0.3.0"
            and digest(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()) == PAYLOAD,
            "installed wheel payload differs")
    import hepta.cli
    import hepta.hia_agent_worker
    for name, mod in tuple(sys.modules.items()):
        if name == "hepta" or name.startswith("hepta."):
            require(Path(mod.__file__).resolve().is_relative_to(root), "non-wheel product import")
    cli = Path(sys.executable).with_name("hia")
    require(cli.read_text().splitlines()[0] == "#!" + sys.executable, "CLI interpreter differs")
    return cli


PROFILE = "scalar-call-loaded-execution-v1"
SCAN = "6191419655042ffb0ac685edd7c9d288801389373b4e8b0dcb5d2602c10941c6"
EXPORTS = (("count_lf", 1 << 20), ("count_starts", 1 << 20))
CORE = "96e0730b59e2e723391375612c793130c2671fd7738dcdc77a37afe2e30a5dfd"


def execute(path):
    import ctypes as ct
    library = ct.CDLL(str(path))
    nbytes = (0, 1, 2, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 257, 4097, 1 << 20)
    values = []
    for name, _ in EXPORTS:
        fn = getattr(library, name)
        fn.argtypes = (ct.c_void_p, ct.c_uint64)
        fn.restype = ct.c_uint64
        for n in nbytes:
            data = (bytes(range(256)) * (n // 256 + 1))[:n]
            expected = data.count(10) if name == "count_lf" else sum((x & 192) != 128 for x in data)
            output = fn(data, n)
            require(output == expected, "SIMD oracle differs")
            values.append(output)
        for n, status in ((0, 0), (1, 2 << 32), ((1 << 20) + 1, 1 << 32)):
            require(fn(None, n) == status, "SIMD ABI refusal differs")
            values.append(status)
    return {"calls": len(values), "observation_sha256": digest(json.dumps(values).encode())}


def scan_api(area, program, manifest):
    from hepta.hia_program_native import (build_program_machine, emit_program_machine, compile_program_machine,
                                         HIAProgramNativeRejected)
    from hepta.hia_scan_simd import verify_scan_library, install_scan_library, PROFILE as SIMD
    from hepta.hia_scalar_call_execution_scope import scalar_call_execution_scope, checked_encoding_identity
    from hepta.hia_machine_x64 import native_implementation_identity
    require(native_implementation_identity() == b"", "ambient encoder")
    scalar = emit_program_machine(program, foreign_buffer_exports=EXPORTS)
    require(scalar == emit_program_machine(program, foreign_buffer_exports=EXPORTS, scan_simd=None),
            "implicit SIMD selection")
    stages = {}
    for isa in ("sse2", "avx2", "avx512"):
        opts = dict(scan_simd=isa, foreign_buffer_exports=EXPORTS)
        source = area / (isa + ".release.so")
        target = area / (isa + ".installed.so")
        image = emit_program_machine(program, **opts)
        require(image.profile == SIMD + "." + isa and scalar.sha256 != image.sha256, "SIMD profile mismatch")
        released = build_program_machine(program, source, linker="ld", **opts)
        installed = install_scan_library(program, library=source, receipt=released, destination=target, **opts)
        verified = verify_scan_library(program, library=target, receipt=installed, **opts)
        require(verified["scan_simd"]["universal_refinement_proved"] is False
                and digest(target.read_bytes()) == digest(source.read_bytes()) == verified["artifact_sha256"],
                "incorrect status or installed bytes")
        (area / (isa + ".receipt.json")).write_text(json.dumps(verified, sort_keys=True) + "\n")
        observed = execute(target)
        denials = []
        destination = area / (isa + ".forbidden.so")
        with scalar_call_execution_scope(PROFILE, encoding_manifest=str(manifest), encoding_manifest_sha256=MANIFEST):
            require(checked_encoding_identity()["manifest_sha256"] == MANIFEST, "missing checked byte encoder")
            for label, action in (
                ("emit", lambda: emit_program_machine(program, **opts)),
                ("compile-existing", lambda: compile_program_machine(image, program=program, output=destination,
                                                                    linker="ld", scan_simd=isa)),
                ("build", lambda: build_program_machine(program, destination, linker="ld", **opts)),
                ("verify", lambda: verify_scan_library(program, library=target, receipt=verified, **opts)),
                ("install", lambda: install_scan_library(program, library=target, receipt=verified,
                                                         destination=destination, **opts)),
            ):
                try:
                    action()
                except HIAProgramNativeRejected as error:
                    require("incompatible selected owner" in str(error), "unrelated refusal: " + str(error))
                    denials.append(label)
                else:
                    raise ValueError("checked encoder admitted mixed SIMD selection")
                require(not destination.exists(), "incompatible selection published bytes")
        require(native_implementation_identity() == b"", "checked owner leaked outside its scope")
        check = verify_scan_library(program, library=target, receipt=verified, **opts)
        require(check == verified and execute(target) == observed, "scope exit changed installed behavior")
        stages[isa] = {**observed, "rechecked_calls": observed["calls"], "refused_operations": denials,
                       "artifact_sha256": verified["artifact_sha256"], "object_sha256": image.sha256,
                       "profile": image.profile, "universal_refinement_proved": False}
    require(len({v["observation_sha256"] for v in stages.values()}) == 1
            and len({v["artifact_sha256"] for v in stages.values()}) == 3, "expected distinct ISA implementations")
    return {"ordinary_object_sha256": scalar.sha256, "core_sha256": program.sha256, "modes": stages}


def worker_boundary(out, client, program, command, identity, scan_area):
    from hepta.hia_agent_store import wire, digest as canonical
    from hepta.hia_assurance_profile import release_objective
    from jsonschema import Draft202012Validator
    from tools.qualify_hia_agent_scalar_call_execution import Session, ToolClient
    state = out / "probe-state"
    logs = out / "boundary"
    logs.mkdir()
    pins = []
    for k in ("worker", "backend", "catalog"):
        pins += ["--expected-" + k + "-sha256", identity[k + "_sha256"]]
    roles = json.loads((client / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes())
    schemas = {t["name"]: t for t in roles["tools"]}
    rows = []

    def request(tool, args, *, invalid=False, root=True):
        validator = Draft202012Validator(schemas[tool]["inputSchema"])
        require(validator.is_valid(args) is (not invalid), "unexpected public schema validity")
        envelope = {"schema": "hia-agent-worker-request-v1", "tool": tool, "arguments": args,
                    "catalog_sha256": identity["catalog_sha256"],
                    "profile_sha256": canonical({"execution_profile": PROFILE, "installation": identity})}
        envelope["request_sha256"] = digest(wire(envelope))
        raw = wire(envelope)
        launch = command + ["--state-root", str(state), "--request-json-stdin", *pins]
        if root:
            launch += ["--artifact-root", str(scan_area)]
        process = subprocess.run(launch, input=raw, capture_output=True, timeout=60, cwd=client)
        base = logs / f"{len(rows):02d}-{tool}"
        base.with_suffix(".in").write_bytes(raw)
        base.with_suffix(".out").write_bytes(process.stdout)
        base.with_suffix(".err").write_bytes(process.stderr)
        require(process.returncode == 0 and not process.stderr, "Worker did not return a report")
        report = json.loads(process.stdout)
        require(report["schema"] == "hia-agent-worker-report-v1" and report["complete"]
                and all(report[k] == identity[k] for k in identity)
                and all(report[k] == envelope[k] for k in ("tool", "request_sha256", "profile_sha256")),
                "uncorrelated Worker response")
        response = report["response"]
        Draft202012Validator(schemas[tool]["outputSchema"]).validate(response)
        rows.append({"tool": tool, "request_sha256": digest(raw), "response_sha256": digest(process.stdout),
                     "artifact_root": root, "valid_input_schema": not invalid, "status": response["status"]})
        return response

    session = Session(ToolClient(request), prefix="boundary")
    baseline = json.loads((client / "examples/hia_safe_core/scalar_calls_depth4.core.hepta").read_bytes())
    context = session.freeze({"schema": "hepta.hia.agent.workload.v1",
        "cases": [{"function": baseline["exports"][0], "arguments": [35],
                   "expected": {"status": "returned", "values": [32]}}],
        "warmup_iterations": 0, "repetitions": 1}, baseline=session.artifact(baseline), objective=release_objective())
    frozen = session.read_json(context["manifest"])
    require(frozen["acceptance_profile"] == session.profiles["checked_release"]
            and frozen["acceptance_profile"]["id"] == "hia-checked-release-v1", "missing checked profile")
    scalar = session.import_program(baseline)
    good = session.verify(scalar)
    require(good["checks"][0]["status"] == "proved", "scalar admission failed")
    emitted = session.emit(scalar, receipts=[good["verification_receipt"]])
    scan = session.import_program(program.as_dict())
    admission = session.verify(scan)
    require(admission["checks"][0]["status"] == "proved" and scan["sha256"] == program.sha256,
            "valid SIMD Core requires ordinary admission")
    denials = {}

    def deny(label, tool, args, *, invalid=False, root=True):
        response = request(tool, args, invalid=invalid, root=root)
        require(response["status"] == "rejected" and "result" not in response, "unexpected authority: " + label)
        denials[label] = response["error"]["code"]
        expected = {
            "canonical-scan": ("E_HIA_REJECTED", "E_HIA_SAFE_CORE: scalar calls require exactly one explicit exported entry"),
            "tool-option": ("E_HIA_SCHEMA", "unknown field scan_simd"),
            "codegen-option": ("E_HIA_SCHEMA", "unknown field scan_simd"),
            "unissued-profile": ("E_HIA_PROFILE_STALE", "profile is unavailable"),
            "root-profile-reuse": ("E_HIA_PROFILE_STALE", "profile is unavailable"),
            "no-root": ("E_HIA_PATH_AUTHORITY", "outside configured roots"),
            "uploaded-receipt": ("E_HIA_ARTIFACT_AUTHORITY", "input bytes cannot impersonate"),
            "foreign-library": ("E_HIA_RECEIPT_BINDING", "different native subject"),
        }[label]
        require(denials[label] == expected[0] and expected[1] in response["error"]["message"],
                "unexpected refusal for " + label + ": " + denials[label])

    def emit_args(ref, proof):
        return session.arguments(candidate=ref, backend_profile=session.backend, output_kind="shared",
                                 codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                                 verification_receipts=[proof["verification_receipt"]])

    deny("canonical-scan", "hia_emit", emit_args(scan, admission))
    extra = emit_args(scalar, good)
    extra["scan_simd"] = "sse2"
    deny("tool-option", "hia_emit", extra, invalid=True)
    altered = emit_args(scalar, good)
    altered["codegen"]["scan_simd"] = "sse2"
    deny("codegen-option", "hia_emit", altered, invalid=True)
    foreign = emit_args(scalar, good)
    foreign["backend_profile"] = {"id": "hia-scan-simd-v1", "sha256": digest((scan_area / "sse2.installed.so").read_bytes())}
    deny("unissued-profile", "hia_emit", foreign)

    def capture(path):
        return session.arguments(context=False, artifact_profile=session.profiles["artifact"],
            source={"kind": "path", "path": str(path), "expected_sha256": digest(path.read_bytes()),
                    "max_bytes": 1 << 20})

    library = scan_area / "sse2.installed.so"
    receipt = scan_area / "sse2.receipt.json"
    deny("root-profile-reuse", "hia_artifact", capture(library), root=False)
    unrooted = Session(ToolClient(lambda tool, args: request(tool, args, root=False)), prefix="without-root")
    require(unrooted.profiles["artifact"] != session.profiles["artifact"], "artifact authority not profile-bound")
    outside = capture(library)
    outside["artifact_profile"] = unrooted.profiles["artifact"]
    deny("no-root", "hia_artifact", outside, root=False)
    refs = []
    for path in (library, receipt):
        response = request("hia_artifact", capture(path))["result"]
        require(response["artifact"]["sha256"] == digest(path.read_bytes())
                and response["execution_authority_granted"] is False
                and response["content_admitted_as_program"] is False, "uploaded bytes were authorized")
        refs.append(response["artifact"])

    def claim(candidate, native, build):
        return session.arguments(candidate=candidate, base_program=None,
            validation_profile=session.profiles["validation_scalar_calls"], claims=["lowering_refinement"],
            subject={"kind": "native_artifact", "backend_profile": session.backend,
                     "native_artifact": native, "build_receipt": build})

    deny("uploaded-receipt", "hia_verify", claim(scan, *refs))
    deny("foreign-library", "hia_verify", claim(scalar, refs[0], emitted["build_receipt"]))
    proof = request("hia_verify", claim(scalar, emitted["native_artifact"], emitted["build_receipt"]))["result"]
    require(proof["checks"][0]["status"] == "proved", "valid scalar proof no longer works")
    return {"calls": rows, "rejections": denials, "scan_admission": admission["checks"][0]["status"],
            "scalar_refinement": proof["checks"][0]["status"], "capture_grants_execution": False,
            "captured_sha256": [r["sha256"] for r in refs]}


def run():
    client, release, out = (Path(p).resolve(strict=True) for p in sys.argv[1:4])
    stage = sys.argv[4]
    selected = stage == "selected"
    cli = check_wheel()
    for name, pin in ORIGINALS.items():
        require(digest((client / name).read_bytes()) == pin, "comparison driver changed")
    original = runpy.run_path(str(client / "compare_installed.py"))
    audit = runpy.run_path(str(client / "check_controls.py"))["audit"]
    for name, pin in original["CLIENT"].items():
        require(digest((client / name).read_bytes()) == pin, "client input changed")
    require(not (client / "hepta").exists(), "checkout on Worker import path")
    os.chdir(client)
    sys.path.insert(0, str(client))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine
    from hepta.hia_scalar_call_execution_scope import scalar_call_execution_scope
    from hepta.hia_machine_x64 import _selected_owner
    source = client / "scan128.hepta"
    require(digest(source.read_bytes()) == SCAN, "scan source differs")
    program = assemble_program(source.read_text(), source_name="scan.hepta")
    require(program.sha256 == CORE, "scan Core differs")
    manifest = release / "manifest.json"
    require((manifest.exists() and digest(manifest.read_bytes()) == MANIFEST) if selected
            else not manifest.exists(), "selection differs")
    worker = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker"]
    profile = ["--scalar-call-execution-profile", PROFILE]
    owner = ["--scalar-call-encoding-manifest", str(manifest), "--scalar-call-encoding-manifest-sha256", MANIFEST]
    command = worker + profile + (owner if selected else [])
    selector_rows = {}

    def invoke(name, flags, code, *, env=None):
        proc = subprocess.run(flags, input=b"", capture_output=True, timeout=60, env=env)
        (out / (name + ".stdout")).write_bytes(proc.stdout)
        (out / (name + ".stderr")).write_bytes(proc.stderr)
        require(proc.returncode == code and (not proc.stdout if code else not proc.stderr),
                "unexpected status for " + name)
        selector_rows[name] = code
        return proc.stdout

    identity = json.loads(invoke("identity", command + ["--installation-manifest"], 0))
    ordinary = emit_program_machine(program, foreign_buffer_exports=EXPORTS)
    explicit = emit_program_machine(program, foreign_buffer_exports=EXPORTS, scan_simd="sse2")
    require(ordinary.profile != explicit.profile and ordinary.sha256 != explicit.sha256,
            "default lowering selected specialized SIMD")
    result = {"stage": stage, "installation": identity, "wheel_payload_sha256": PAYLOAD,
              "ordinary_sha256": ordinary.sha256, "explicit_sse2_sha256": explicit.sha256,
              "python": sys.version.split()[0], "z3": version("z3-solver"), "jsonschema": version("jsonschema")}
    if selected:
        invoke("worker-simd-option", command + ["--scan-simd", "sse2", "--installation-manifest"], 2)
        invoke("wrong-execution-profile", worker + [profile[0], explicit.profile, "--installation-manifest"], 2)
        invoke("ambient-scan-manifest", command + ["--installation-manifest"], 2,
               env=dict(os.environ, HEPTA_HIA_SCAN_SIMD_MANIFEST=str(manifest)))
        invoke("wrong-manifest-pin", command[:-1] + ["0" * 64, "--installation-manifest"], 2)
        obj = out / "forbidden.o"
        invoke("cli-simd-option", [cli, "build", client / "examples/hia_safe_core/scalar_calls_depth4.core.hepta",
                                   "--scan-simd", "sse2", "--output", obj], 2)
        require(not obj.exists(), "CLI accepted an unavailable profile")
        invalid = program.as_dict()
        invalid["exports"] = ["count_lf"]
        try:
            verify_program(invalid)
        except ValueError as failure:
            require("public exports cannot carry resource descriptors" in str(failure), "unrelated verifier refusal")
            result["direct_borrowed_export_refused"] = True
        else:
            raise ValueError("unwrapped foreign buffer escaped")
        with scalar_call_execution_scope(PROFILE, encoding_manifest=str(manifest),
                                         encoding_manifest_sha256=MANIFEST):
            owner_image = _selected_owner()
            count = sum(owner_image.calls.values())
            checked = emit_program_machine(program, foreign_buffer_exports=EXPORTS)
            used = sum(owner_image.calls.values()) - count
            require(used > 0 and checked.object_bytes == ordinary.object_bytes,
                    "scalar byte owner inactive or emitted different bytes")
            result["encoder_calls_for_ordinary_scan"] = used
        scans = out / "scans"
        scans.mkdir()
        result["simd"] = scan_api(scans, program, manifest)
        print("Checking Worker authority", flush=True)
        result["worker_boundary"] = worker_boundary(out, client, program, command, identity, scans)
        print("Running changed scalar graph", flush=True)
        args = Namespace(manifest=manifest, sha256=MANIFEST, cli=cli, output=out)
        comparison = original["one_run"](args, "depth4", True)
        comparison["audit"] = audit(out / "depth4-hia", comparison, command)
        require(comparison["installation"] == identity and comparison["owner"]["manifest_sha256"] == MANIFEST
                and comparison["worker_calls"] == 40 and comparison["lease_result"] == [32]
                and comparison["distinct_execution_children"] == 3, "checked release incomplete")
        result["checked_release"] = comparison
    require(check_wheel() == cli and _selected_owner() is None, "owner leakage or changed wheel")
    require(json.loads(invoke("recheck", command + ["--installation-manifest"], 0)) == identity,
            "Worker identity changed")
    result.update(status="PASS", selector_exits=selector_rows)
    with (out / "report.json").open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    run()
