"""Closed byte-level declarations for the native installation owner.

The owner transport retains HIAWOP03, HIAWIN01, and the original fixed
publication aliases. This description does not select historical helper 45,
manifest 03, Page, a compiler, or an installed Worker. Current manifest 04
authoring remains a separate, source-bound input to the installation DAG.
"""
from dataclasses import dataclass


PROTOCOLS = ("03",)


@dataclass(frozen=True)
class InstallationProtocol:
    number: str
    options_magic: bytes
    install_stem: str


def protocol(number="03"):
    if type(number) is not str or number not in PROTOCOLS:
        raise ValueError("only the original native installation owner transport is published")
    return InstallationProtocol(number, b"HIAWOP03", "worker_install")


def canonical_module(number, physical_module):
    selected = protocol(number)
    for kind in ("owner", "dag", "owner_packer", "entry", "entry_packer", "entry_bind"):
        if type(physical_module) is str and physical_module == selected.install_stem + "_" + kind:
            return "worker_install_" + kind
    raise ValueError("unknown physical Worker installation module")


# These are the complete three adapter registrations formerly imported through
# build_hia_direct_call. No obsolete builder or executable is imported here.
DIRECT_CALL_ROLES = {
    "direct-call": (
        "examples/hia_bootstrap/direct_load_plan.hepta",
        "examples/hia_bootstrap/direct_call_packer.hepta",
        "tools/hia_direct_call_syscalls.S",
        int.from_bytes(b"HIADPK01", "little"), "direct-load-plan"),
    "job-receipt": (
        "examples/hia_bootstrap/job_receipt.hepta",
        "examples/hia_bootstrap/job_receipt_packer.hepta",
        "tools/hia_job_receipt_syscalls.S",
        int.from_bytes(b"HIAJPK01", "little"), "job-receipt"),
    "subprocess": (
        "examples/hia_bootstrap/subprocess.hepta",
        "examples/hia_bootstrap/subprocess_packer.hepta",
        "tools/hia_subprocess_syscalls.S",
        int.from_bytes(b"HIASUPK1", "little"), "subprocess"),
}
REFERENCE_CLI_ADAPTER = "tools/hia_scalar_reference_syscalls.S"


# Exactly the old four MCP and two workspace aliases. A digest-bound original
# publication remains mandatory; these declarations cannot authorize new paths.
RELEASE_ALIASES = (
    ("hia-mcp-service-jobs-v1", "hia-mcp-service", 0o500),
    ("hia-mcp-service", "hia-mcp-service-legacy14", 0o500),
    ("hia-mcp-job-control-v1.json", "hia-mcp-job-control-v1.json", 0o400),
    ("HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json", "HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json", 0o400),
)
ALL_WORKSPACE_ALIASES = (
    ("hia-workspace-compile", "hia-workspace-compile", 0o500),
    ("hia-workspace-scalar-link", "hia-workspace-scalar-link", 0o500),
)


# This is the exact sorted controller installation domain declared by the
# current generate_hia_controller_install.py; it is not a substitute receipt.
CONTROLLER_ROLES = tuple(sorted((
    "HIA_AGENT_NATIVE_TOOL_CATALOG.json", "hia-worker-prepare",
    "hia-agent-mcp-request", "hia-agent-mcp-reply", "hia-agent-mcp-terminal",
    "hia-agent-mcp-negotiation", "hia-agent-mcp-catalog", "hia-agent-mcp-uri",
    "hia-agent-mcp-input-schema", "hia-agent-mcp-response-schema", "hia-agent-mcp-proof-schema",
    "hia-job-receipt", "hia-agent-job-terminal-receipt", "hia-job-supervisor",
    "hia-job-entry", "hia-job-submit", "hia-job-observation", "hia-job-cancel", "hia-job-launch",
)))
