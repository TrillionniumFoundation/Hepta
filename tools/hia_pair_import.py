"""Capture a connected scalar workspace for the selected typed installation.

This is an operator CLI. Only this short-lived invocation sees an artifact
root. The MCP endpoint accepts the resulting opaque reference and never a
caller-selected file path. No emitted program is run.
"""
from __future__ import annotations
import argparse
import json
from hashlib import sha256
import os
from pathlib import Path
import sys
import tempfile


def capture(args, argv):
    from hepta.cli import _admit_cli_input
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_agent_store import stable_read
    from hepta.hia_native_helpers import native_helpers_scope
    from hepta.hia_typed_workspace_producer import PROFILE, typed_workspace_producer_scope
    from hepta.hia_program_tools import bounded_json_wire
    from tools.hia_scalar_partition import partition

    limit = 8 << 20
    core = _admit_cli_input(stable_read(args.source, limit))
    workspace = partition(core, entry=args.entry, budget=args.budget)
    raw = bounded_json_wire(workspace, limit)
    digest = sha256(raw).hexdigest()
    state = Path(argv[argv.index("--state-root") + 1])
    pins = json.loads(Path(argv[argv.index("--pins") + 1]).read_bytes())
    owners = argv[argv.index("--typed") + 1:]
    options = {}
    for i, role in enumerate(("graph", "object", "linker")):
        options[role + "_manifest"], options[role + "_manifest_sha256"] = owners[2*i:2*i+2]
    spool = state.parent / ("input-" + pins["backend_sha256"])
    spool.mkdir(mode=0o700, exist_ok=True)
    if spool.resolve() != spool or spool.stat().st_mode & 0o077:
        raise ValueError("a private operator input directory is required")
    target = spool / (digest + ".json")
    # An identical replay reuses the same capture path and request body.
    with tempfile.NamedTemporaryFile(dir=spool) as f:
        f.write(raw)
        f.flush()
        try:
            os.link(f.name, target)
        except FileExistsError:
            if stable_read(target, limit) != raw:
                raise ValueError("retained input bytes differ")
    with (native_helpers_scope(typed_workspace_owner=(PROFILE, *owners)),
          typed_workspace_producer_scope(PROFILE, **options)):
        service = HIAAgentService(state, artifact_roots=[spool])
        try:
            if service.identities != pins:
                raise ValueError("the installed typed producer changed")
            response = service.call("hia_artifact", {
                "catalog_sha256": pins["catalog_sha256"],
                "request_key": "workspace/" + digest,
                "artifact_profile": service.profiles["artifact"],
                "source": {"kind": "path", "path": str(target),
                           "max_bytes": limit, "expected_sha256": digest},
            })
            if response["status"] != "completed":
                raise ValueError(response.get("error", {}).get("code", "capture unconfirmed"))
            ref = response["result"]["artifact"]
            if ref["sha256"] != digest or service.store.get(ref, kind="input")[0] != raw:
                raise ValueError("retained workspace changed")
            return {"entry": args.entry, "source_core_sha256": core.sha256,
                    "module_count": len(workspace["modules"]), "bytes": len(raw),
                    "change": {"kind": "import", "format": "core-workspace-json.v1", "source": ref}}
        finally:
            service.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--sha256", required=True)
    p.add_argument("--entry", required=True)
    p.add_argument("--budget", type=int, default=4096)
    args = p.parse_args()
    # Resolve the Worker exclusively from its installed environment. Import the
    # distribution's operator scripts only after the installed package is bound.
    if sys.flags.isolated:
        import hepta
    path = Path(__file__).resolve()
    sys.path.insert(0, str(path.parent.parent))
    from tools.hia_pair_start import command
    argv = command(args.root.resolve(strict=True), args.sha256, "typed")
    if not sys.flags.isolated:
        os.execve(argv[0], [argv[0], "-I", "-B", str(path), *sys.argv[1:]],
                  {"PATH": os.defpath, "LC_ALL": "C.UTF-8"})
    if Path(sys.prefix) != Path(argv[0]).parents[1] or not Path(hepta.__file__).is_relative_to(sys.prefix):
        raise ValueError("use the selected installed Python environment")
    print(json.dumps(capture(args, argv), sort_keys=True))


if __name__ == "__main__":
    main()
