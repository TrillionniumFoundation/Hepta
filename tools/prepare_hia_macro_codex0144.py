
"""Prepare an explicit current CLI launcher without requesting any model output."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import stat
import subprocess
import sys
import time
import tomllib

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_macro_codex0144_exec_adapter as adapter
from tools.hia_agent_codex_transport import identity
from tools.hia_macro_multistep_provider import RESPONSE_SCHEMA, encoded


def write_new(path, raw, mode=0o600):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def preparation_roots(output, campaign_root):
    """Separate metadata from the original new-only Evidence root.

    Both paths are absent and canonical at admission. They are disjoint;
    Evidence remains the campaign's sole creator. This is not a resume route.
    """
    output, campaign_root = Path(output), Path(campaign_root)
    for name, path in (("metadata", output), ("campaign", campaign_root)):
        if (not path.is_absolute() or ".." in path.parts
                or path != path.resolve(strict=False) or os.path.lexists(path)
                or not path.parent.is_dir()):
            raise ValueError("new canonical absolute " + name + " root and existing physical parent required")
        if any((parent / ".git").exists()
                for parent in (path.parent, *path.parent.parents)):
            raise ValueError("provider metadata or evidence cannot be placed beneath a project")
    if (output == campaign_root or output in campaign_root.parents
            or campaign_root in output.parents):
        raise ValueError("metadata and future campaign roots must be physically disjoint")
    return output, campaign_root


def prepare(output, cli, *, campaign_root, model, reasoning_effort, task_ids, configured_model_file):
    if sys.platform != "linux" or platform.machine() != "x86_64" or not hasattr(os, "WNOWAIT"):
        raise ValueError("same-host Linux x86_64 owned transport is required")
    if model != adapter.MODEL or reasoning_effort != adapter.EFFORT:
        raise ValueError("the explicitly registered configured model/effort differs")
    output, campaign_root = preparation_roots(output, campaign_root)
    cli = Path(cli)
    if not cli.is_absolute():
        raise ValueError("existing absolute native CLI required")
    cli_info = identity(cli)
    host_info = identity(cli.with_name("codex-code-mode-host"))
    if (cli_info["sha256"] != adapter.CLI_SHA256 or cli_info["bytes"] != adapter.CLI_BYTES
            or host_info["sha256"] != adapter.HOST_SHA256 or host_info["bytes"] != adapter.HOST_BYTES):
        raise ValueError("registered current native binary bytes differ")
    # Read only the selected non-secret settings; never read auth files or emit
    # arbitrary configuration values. The user configuration is not modified.
    config_file = Path(configured_model_file)
    fd = os.open(config_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > 1024 * 1024:
            raise ValueError("bounded regular selected-model configuration required")
        raw_config = stream.read(1024 * 1024 + 1)
        after = os.fstat(stream.fileno())
    if (len(raw_config) > 1024 * 1024 or
            (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
        raise ValueError("selected-model configuration changed while reading")
    selected = tomllib.loads(raw_config.decode())
    if (selected.get("model") != model or selected.get("model_reasoning_effort") != reasoning_effort
            or selected.get("model_provider", "openai") != "openai"):
        raise ValueError("existing configured model/provider/effort does not match the explicit profile")
    source = (ROOT / "tools/hia_macro_codex0144_exec_adapter.py").read_bytes()
    config = {
        "schema": adapter.CONFIG_SCHEMA, "profile": adapter.PROFILE,
        "official_source_commit": adapter.SOURCE_COMMIT,
        "campaign_root": str(campaign_root), "task_ids": task_ids,
        "model": model, "reasoning_effort": reasoning_effort,
        "real_cli": cli_info, "host_dependency_identity": host_info,
        "disabled_features": list(adapter.DISABLED_FEATURES),
        "enabled_dependencies": list(adapter.ENABLED_DEPENDENCIES),
        "registered_startup_warnings": [],
        "response_schema_sha256": sha256(encoded(RESPONSE_SCHEMA) + b"\n").hexdigest(),
        "adapter_module_sha256": sha256(source).hexdigest(),
        "feature_list_sha256": "0" * 64,
    }
    adapter.validate_config(config)
    output.mkdir(mode=0o700, parents=False)
    started = time.monotonic_ns()
    settings = adapter.restrictions(config)[4:]
    observations = {}
    for name, argv in (
            ("version", [str(cli), "--version"]),
            ("features", [str(cli), *settings, "features", "list"])):
        with (output / (name + ".stdout")).open("xb") as out, (output / (name + ".stderr")).open("xb") as err:
            child = subprocess.run(argv, stdout=out, stderr=err, timeout=30, check=False)
        raw, error = (output / (name + ".stdout")).read_bytes(), (output / (name + ".stderr")).read_bytes()
        observations[name] = {"argv": argv, "returncode": child.returncode,
            "stdout_sha256": sha256(raw).hexdigest(), "stderr_sha256": sha256(error).hexdigest(),
            "stdout_bytes": len(raw), "stderr_bytes": len(error)}
        if child.returncode or error:
            write_new(output / "PREPARATION-HOLD.json", encoded({
                "schema": "hepta.hia.codex-0.144.1-preparation.v1", "status": "HOLD",
                "observations": observations, "model_calls": 0}) + b"\n")
            raise ValueError("current metadata command failed or emitted an unregistered diagnostic")
    version = (output / "version.stdout").read_bytes()
    if version.strip() != b"codex-cli 0.144.1":
        raise ValueError("reported current CLI version differs")
    feature_raw = (output / "features.stdout").read_bytes()
    rows = adapter.feature_observation(feature_raw)
    config["feature_list_sha256"] = sha256(feature_raw).hexdigest()
    adapter.validate_config(config)
    launcher = output / "codex-current-launcher"
    launcher_raw = (b"#!/usr/bin/python3 -I\n" + source + b"\nCONFIG = "
        + repr(config).encode("utf-8") + b"\nif __name__ == '__main__':\n    execute(CONFIG)\n")
    write_new(launcher, launcher_raw, mode=0o500)
    binding = {"schema": adapter.BINDING_SCHEMA, "profile": adapter.PROFILE,
        "launcher": identity(launcher), "underlying_cli": cli_info, "configuration": config,
        "feature_observation": {"raw_sha256": config["feature_list_sha256"], "raw_bytes": len(feature_raw),
            "raw_utf8": feature_raw.decode(), "rows": rows,
            "scope": "metadata command only; not model tool-inventory attestation"},
        "known_residual_capabilities": list(adapter.RESIDUAL_CAPABILITIES),
        "equivalent_to_original_49_feature_policy": False,
        "complete_capability_isolation_attested": False}
    write_new(output / "binding.json", encoded(binding) + b"\n")
    result = {"schema": "hepta.hia.codex-0.144.1-preparation.v1",
        "status": "PREPARED_METADATA_ONLY", "profile": adapter.PROFILE, "model_calls": 0,
        "metadata_root": str(output), "future_campaign_root": str(campaign_root),
        "future_campaign_created": False, "metadata_and_campaign_disjoint": True,
        "configuration_file_sha256": sha256(raw_config).hexdigest(),
        "selected_settings": {"model": model, "model_reasoning_effort": reasoning_effort,
            "model_provider": "openai"},
        "observations": observations, "wall_ns": time.monotonic_ns() - started,
        "launcher": binding["launcher"], "billed_cost": None,
        "auth_validated": False, "model_or_tools_observed": False,
        "config_or_auth_files_modified": False, "network_permissions_changed": False}
    write_new(output / "PREPARATION.json", encoded(result) + b"\n")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True, help="new metadata directory")
    p.add_argument("--campaign-root", type=Path, required=True,
                   help="distinct absent directory that the original Evidence owner will create")
    p.add_argument("--cli", type=Path, required=True)
    p.add_argument("--configured-model-file", type=Path, required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--reasoning-effort", required=True)
    p.add_argument("--task-id", action="append", required=True)
    args = p.parse_args()
    print(json.dumps(prepare(args.output, args.cli, campaign_root=args.campaign_root, model=args.model,
        reasoning_effort=args.reasoning_effort, task_ids=args.task_id,
        configured_model_file=args.configured_model_file), sort_keys=True))


if __name__ == "__main__":
    main()
