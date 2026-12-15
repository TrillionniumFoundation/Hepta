"""Compile one scalar HIA program through the installed typed MCP endpoint.

An operator captures a workspace once. The Agent gets its reference through
the same public 12-tool catalog. No permissions to run the output are granted.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import sys


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def request_prefix(workspace, session):
    # Omit the session for compatibility with requests retained by older clients.
    if session is not None:
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,47}", session),
                "session requires 1..48 ASCII identifier characters")
    return "partition/" + workspace + ("/" + session if session else "")


def compile_release(a, argv):
    from hepta.cli import _admit_cli_input
    from hepta.hia_agent_contract import catalog, validate
    from hepta.hia_agent_store import stable_read
    from tools.hia_agent_native_transport import MCPStdio
    from tools.hia_agent_native_qualification import Session, ToolClient
    from tools.hia_pair_import import capture

    release = Path(argv[3]).parent
    identity = json.loads((release / "installed-typed.json").read_bytes())
    directory, catalog_sha = catalog()
    require(catalog_sha == identity["catalog_sha256"], "catalog differs from the installed Worker")
    names = {v["name"]: v for v in directory["tools"]}
    require(len(names) == len(directory["tools"]) == 12, "expected all 12 HIA tools")
    server_sha = None
    if a.server is not None:
        server = a.server.resolve(strict=True)
        server_sha = sha256(stable_read(server, 128 << 20)).hexdigest()
        require(server_sha == a.server_sha256, "Rust server does not match the selected SHA256")
        argv_mcp = [str(server), "--root", str(a.root), "--sha256", a.sha256, "--profile", "typed"]
    else:
        argv_mcp = argv
    require(not a.output.exists() and not a.output.is_symlink(), "use a new output directory")
    request_prefix("", a.session)
    core = _admit_cli_input(stable_read(a.source, 8 << 20))
    retained = capture(a, argv)
    require(retained["source_core_sha256"] == core.sha256, "input changed during capture")
    request = retained["change"]
    prefix = request_prefix(request["source"]["sha256"], a.session)
    with MCPStdio(argv_mcp, env={"PATH": os.defpath, "LC_ALL": "C.UTF-8"}, timeout=135) as m:
        require(m.list_tools() == directory["tools"], "endpoint catalog mismatch")

        def invoke(name, args):
            # Use the installed contract validator for both directions. The
            # optional development jsonschema package is absent offline.
            validate(args, names[name]["inputSchema"])
            response = m.call(name, args)
            validate(response, names[name]["outputSchema"])
            if response["status"] == "rejected" and response.get("error", {}).get("code") == "E_HIA_BUDGET":
                error = response["error"]
                if error["phase"] == "context" and "expired" in error["message"]:
                    raise ValueError(f"{name} {response['request_id']} E_HIA_BUDGET: "
                                     f"context expired for {prefix}. Use a new --session for "
                                     "a separate compilation. Keep the same key for unresolved work.")
            return response

        client = ToolClient(invoke, catalog_path=release/"hia_tool_catalog.json", validate=False)
        s = Session(client, prefix=prefix)
        require(s.manifest["installation"] == identity, "MCP selected a different installation")
        example = s.read_json(s.manifest["resources"]["examples"])
        require(example["change_format"] == request["format"] and
                example["output_kind"] == "executable", "missing typed capability")
        s.freeze({**example["workload"], "entry": a.entry}, objective=example["objective"])
        candidate = client.result("hia_candidate", s.arguments(change=request))["candidate"]
        verified = s.verify(candidate)
        receipt = verified["verification_receipt"]
        emitted = s.emit(candidate, receipts=[receipt], kind=example["output_kind"])
        build = s.read_json(emitted["build_receipt"])
        image = s.read(emitted["native_artifact"])
        require(image.startswith(b"\x7fELF") and emitted["linker_used"]
                and emitted["codegen_backend"] == "hia-native-typed-modules"
                and not any(emitted[k] for k in ("adopted", "llvm_codegen_used",
                            "external_assembler_used", "native_execution_observed"))
                and build["workspace"] == request["source"]
                and build["verification_receipts"] == [receipt]
                and build["machine_refinement_proved"] is False, "unexpected typed result")
    local_check = None
    if a.check_elf:
        from tools.hia_typed_elf_check import check
        local_check = check(core, image, stack_limit=a.stack_limit)
    report = {"schema": "hia.local.typed-compile.v1", "release": a.sha256,
              "catalog": catalog_sha, "server_sha256": server_sha, "installation": identity,
              "request_prefix": prefix, "capture": retained, "verified": verified,
              "emitted": emitted, "build": build, "offline_check": local_check,
              "tools": dict(Counter(x["tool"] for x in client.records)),
              "image_sha256": sha256(image).hexdigest(), "image_bytes": len(image)}
    a.output.mkdir(mode=0o700)
    with (a.output/"linked.elf").open("xb") as file:
        file.write(image)
    with (a.output/"result.json").open("x") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")
    return {k: report[k] for k in ("image_sha256", "image_bytes", "tools", "request_prefix")}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--sha256", required=True)
    p.add_argument("--entry", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--budget", type=int, default=4096)
    p.add_argument("--session", help="explicit new compilation ID after a terminal expiry, "
                   "reuse this ID for recovery")
    p.add_argument("--server", type=Path)
    p.add_argument("--server-sha256")
    p.add_argument("--check-elf", action="store_true")
    p.add_argument("--stack-limit", type=int, default=8 << 20)
    a = p.parse_args()
    require((a.server is None) == (a.server_sha256 is None), "supply both server options")
    path = Path(__file__).resolve()
    if sys.flags.isolated:
        import hepta
    sys.path.insert(0, str(path.parent.parent))
    from tools.hia_pair_start import command
    a.root = a.root.resolve(strict=True)
    argv = command(a.root, a.sha256, "typed")
    if not sys.flags.isolated:
        os.execve(argv[0], [argv[0], "-I", "-B", str(path), *sys.argv[1:]],
                  {"PATH": os.defpath, "LC_ALL": "C.UTF-8"})
    require(Path(sys.prefix) == Path(argv[0]).parents[1] and
            Path(hepta.__file__).is_relative_to(sys.prefix), "use the selected installed Python")
    print(json.dumps(compile_release(a, argv), sort_keys=True))


if __name__ == "__main__":
    main()
