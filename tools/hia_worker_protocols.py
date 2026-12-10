"""Development description of the single native Worker installation protocol.

Only protocol 03 is published. The retired 01/02 installations and their
CPython companion bindings are outside this native product. The original
03 request, helper roles, lifecycle and resource limits remain unchanged.
"""
from dataclasses import dataclass

DEFAULT_PROTOCOL = "03"
PROTOCOLS = ("03",)


@dataclass(frozen=True)
class WorkerProtocol:
    number: str
    options_magic: bytes
    request_magic: bytes
    table_magic: bytes
    manifest_source: str
    manifest_table: str
    manifest_spec: str
    install_stem: str
    owner_executable: str
    entry_executable: str
    helper_count: int
    record_count: int
    core_profile: str


def protocol(number: str = DEFAULT_PROTOCOL) -> WorkerProtocol:
    if type(number) is not str or number not in PROTOCOLS:
        raise ValueError("only native Worker protocol 03 is published")
    manifest = ("source_worker_manifest_default", "worker_manifest_default_tables",
                "HIA_WORKER_MANIFEST_DEFAULT_RECORDS")
    suffix = ""
    return WorkerProtocol(
        number=number,
        options_magic=("HIAWOP" + number).encode("ascii"),
        request_magic=("HIAWMF" + number).encode("ascii"),
        table_magic=("HIAWMT" + number).encode("ascii"),
        manifest_source="examples/hia_bootstrap/" + manifest[0] + ".hepta",
        manifest_table="examples/hia_bootstrap/" + manifest[1] + ".hiastd",
        manifest_spec="docs/" + manifest[2] + ".json",
        install_stem="worker_install" + suffix,
        owner_executable="hia-worker-install-owner",
        entry_executable="hia-worker-install",
        helper_count=45,
        record_count=145,
        core_profile="v2",
    )


def recipe_path(number: str, kind: str) -> str:
    from tools.generate_hia_worker_install_owner import STAGES
    selected = protocol(number)
    if type(kind) is not str or kind not in STAGES:
        raise ValueError("unknown Worker installation stage")
    return "examples/hia_bootstrap/" + selected.install_stem + "_" + kind + ".hiastd"


# Source filter roles have fixed canonical module and named-source identities.
# Protocol-specific bytes and paths remain separate; no captured source is rewritten.
def canonical_module(number: str, physical_module: str) -> str:
    selected = protocol(number)
    kinds = ("owner", "dag", "owner_packer", "entry", "entry_packer", "entry_bind")
    for kind in kinds:
        if type(physical_module) is str and physical_module == selected.install_stem + "_" + kind:
            return "worker_install_" + kind
    raise ValueError("unknown physical Worker module for this protocol")


def member_source_map(number: str) -> dict[str, str]:
    selected = protocol(number)
    return {"worker_install_" + kind + ".hepta": selected.install_stem + "_" + kind + ".hepta"
            for kind in ("owner", "dag", "owner_packer")}
