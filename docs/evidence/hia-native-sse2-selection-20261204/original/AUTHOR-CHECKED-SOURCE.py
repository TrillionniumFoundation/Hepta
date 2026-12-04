"""Generate and verify checked-in selector HIA sources without executing them."""
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
assert not any(k.startswith("HEPTA_HIA_") and v for k, v in os.environ.items())
from hepta.hia_default_native_pin import RELEASE_PIN
assert RELEASE_PIN is None
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document as transport_document
from tools import generate_hia_verified_simd_sse2_object as obj
from tools import generate_hia_verified_simd_sse2_check as check
from tools import generate_hia_supplied_safe_core_proof as proof
from tools import generate_hia_safe_core_machine_observe as machine
from tools import generate_hia_shared_build_report as report
from tools import generate_hia_cli_control as cli
from tools import generate_hia_cli_format as formatter
from tools import generate_hia_cli_argument_transport as transport

def forbid_native(event, args):
    if event in {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.fork", "os.forkpty"}:
        raise RuntimeError("source authoring may not launch a process: " + event)
    if event == "ctypes.dlopen" and args[0] is not None:
        raise RuntimeError("source authoring may not load a native target")
sys.addaudithook(forbid_native)

def pin(path):
    b = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}

sources = sorted([*ROOT.glob("tools/*.py"), *ROOT.glob("tools/*.S"), *ROOT.glob("hepta/*.py")])
before = [pin(p) for p in sources]
start = time.monotonic_ns()
rows = []
error = None
try:
    producers = [
        ("examples/hia_bootstrap/" + obj.MOD + ".hepta", obj.program),
        ("examples/hia_bootstrap/" + check.MODULE + ".hepta",
         lambda: transport_document(check.source_program() + check.ELF[check.ELF.index("def uint("):check.ELF.index("def copy_bytes(")], check.MODULE)),
        (machine.SOURCE_PATH, machine.document),
        (proof.SOURCE_PATH, proof.document),
        (report.SOURCE_PATH, report.document),
        (cli.SOURCE_PATH, cli.document),
        (cli.ARGUMENT_SOURCE, lambda: cli.document(argument_only=True)),
        (formatter.SOURCE_PATH, formatter.document),
        (str(transport.SOURCE.relative_to(ROOT)), lambda: transport_document(transport.source_program(), "cli_argument_payload")),
    ]
    for path, produce in producers:
        begin = time.monotonic_ns()
        text = render_assembly(produce())
        target = ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        rows.append({**pin(target), "start_ns": begin, "end_ns": time.monotonic_ns()})
        print(json.dumps(rows[-1], sort_keys=True), flush=True)
except Exception as exc:
    error = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
    print(error["traceback"], file=sys.stderr, flush=True)
end = time.monotonic_ns()
after = [pin(p) for p in sources]
record = {
    "schema": "hepta.hia.simd-selector-source-authoring.v1",
    "boundary": "Python source author and reference Core verifier only; no target native execution",
    "source_before": before, "source_after": after, "sources_stable": before == after,
    "start_ns": start, "end_ns": end, "wall_ns": end - start,
    "generated": rows, "error": error, "native_or_provider_dispatches": 0,
    "whole_native_pipeline_qualified": False,
}
output = ROOT / "evidence" / "AUTHOR-CHECKED-SOURCE-RESULT.json"
output.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
print(json.dumps({"report": str(output), "generated": len(rows), "error": error is not None, "sources_stable": before == after}), flush=True)
raise SystemExit(0 if error is None and before == after else 1)
