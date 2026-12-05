"""Explicit current Runtime operator-cwd service configuration profile.

The original service configuration and every old native control remain
unchanged. The complete current RuntimeConfig contract permits an initial cwd
allowlist in operator mode. This successor changes only that former rejection;
the existing profile_policy still requires its working directory inside the
configured cwd roots. Protected paths, protected arguments, denied/allowed
dangerous executables and all network/resource/path rules stay enforced.
"""
from hashlib import sha256
from pathlib import Path
from tools import generate_hia_mcp_service_config as original
from tools.generate_hia_worker_config_json import document
from hepta.hia_agent_assembly import render_assembly

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/hia_bootstrap/mcp_service_operator_cwd_v1.hepta"
OUTPUT_BYTES = original.OUTPUT_BYTES
WORKSPACE_BYTES = original.WORKSPACE_BYTES
ORIGINAL_AUTHOR = {'bytes': 22191, 'sha256': 'ff08c34f57278282d6584edcc6b2622416701632ae785fdee536434226356507'}
ORIGINAL_PROGRAM = {'bytes': 54926, 'sha256': 'bf1ab9cadbdf669509e917db75331c4b0d19cd99fb1dfea120d050ca91c79b56'}
ORIGINAL_ASSEMBLY = {'bytes': 261220, 'sha256': 'ee98094213612b2fadbccee52d2249368033b7b7fdb4a016de58ddc0f89fd34e'}
RUNTIME_COMMIT = "f3986ecaa99efcd38c99728113cc3406167ffbb3"
RUNTIME_CONFIG_SHA256 = "229b014811d8f79fdcf6b51da405db460a291af487cdb790827f2ba2dd2481bc"
RUNTIME_TESTS_SHA256 = "0774139dcda37c13f95644b68881a4e93d8f8912d646ffd57f6f76c655d4d6bf"
BEFORE = 'if count(w, lookup(w, host, 26)) != 0 or count(w, lookup(w, host, 29)) != 0:'
AFTER = 'if count(w, lookup(w, host, 29)) != 0:'

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def source_program():
    author = (ROOT / "tools/generate_hia_mcp_service_config.py").read_bytes()
    assembly = (ROOT / original.SOURCE).read_bytes()
    source = original.source_program()
    if pin(author) != ORIGINAL_AUTHOR or pin(source.encode()) != ORIGINAL_PROGRAM:
        raise ValueError("complete original configuration author or policy differs")
    if pin(assembly) != ORIGINAL_ASSEMBLY or original.render().encode() != assembly:
        raise ValueError("complete original configuration assembly differs")
    if source.count(BEFORE) != 1:
        raise ValueError("current operator-cwd successor anchor differs")
    selected = source.replace(BEFORE, AFTER)
    if selected.count(AFTER) != 1 or selected.replace(AFTER, BEFORE) != source:
        raise ValueError("complete original configuration inverse differs")
    return selected

def render():
    return render_assembly(document(source_program(), "mcp_service_operator_cwd_v1"))

if __name__ == "__main__":
    (ROOT / SOURCE).write_text(render(), encoding="utf-8")
