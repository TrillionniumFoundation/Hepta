"""Run the default hosted v2 client over a fresh private Runtime loopback fixture."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

RUNTIME = "8d9a77d82b886919a103b961cfe64df384e465f2"
HEPTA = "d4d660732de0cab17898d8c692e61d300519ed82"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise RuntimeError(message)


def main(workspace, executable_hash, name):
    os.umask(0o077)
    d = Path(workspace).resolve(strict=True)
    runtime = d / "paired"
    hepta = d / "candidate"
    executable = d / "build/debug/hepta-runtime"
    require(sys.flags.isolated and sys.dont_write_bytecode and name.isalnum(), "private test only")
    require(digest(executable) == executable_hash, "Runtime binary changed")
    driver = runtime / "tests/hia_scalar_call_mcp_integration.py"
    raw = driver.read_bytes()
    require(raw == subprocess.check_output(
        ["git", "--no-replace-objects", "-C", runtime, "show", RUNTIME + ":tests/" + driver.name]),
        "driver mismatch")
    ns = {"__file__": str(driver), "__name__": "checked_scalar_driver"}
    exec(compile(raw, str(driver), "exec"), ns)
    support, common, _ = ns["load_reviewed_support"](runtime, RUNTIME)
    args = SimpleNamespace(environment_profile="private-local-ssh-v1",
        allow_private_local_sshd=True, private_local_root=d, allow_disposable_sshd=False)
    require(support.private_local_workspace(args, os.environ) == d, "wrong fixture")
    sources = [support.source_identity(root, pin) for root, pin in ((runtime, RUNTIME), (hepta, HEPTA))]
    output = d / name
    private = d / (name + ".private")
    inputs = output / "inputs"
    for path in (output, private, inputs):
        path.mkdir(mode=0o700)
    env = common.preserved_environment(os.environ)
    inventory = support.prepare_source_imports([hepta, runtime], private / "import-cache")
    sys.path.insert(0, str(hepta))
    from tools.hia_agent_native_qualification import ToolClient, Session, scripted_loop, campaign_binding
    from tools.hia_agent_native_transport import MCPStdio
    pair = json.loads((runtime / "config/hia-source-pair.json").read_bytes())
    observed = subprocess.check_output([sys.executable, "-B", "-E", "-s", "-m",
        "hepta.hia_agent_worker", "--installation-manifest"], cwd=hepta, timeout=30)
    pins = json.loads(observed)
    ns["validate_pins"](pins, hepta, runtime)
    require(pins == pair["default_worker_installation"] and pair["hepta_source_sha"] == HEPTA, "wrong pair")
    ssh = support.private_local_ssh_fixture(runtime, RUNTIME, private, output, env)
    cp = private / "runtime.json"
    command = [str(executable), "mcp", "--path", str(output), "--runtime-config", str(cp)]
    result = {"sources": sources, "installation": pins, "binary_sha256": executable_hash,
              "default_hosted_worker": True, "production_deployed": False,
              "native_helper_installed": False, "model_learning_measured": False}

    def check():
        ssh.check_selection()
        require([support.source_import_inventory(r) for r in (hepta, runtime)] == inventory,
                "changed source imports")
        require(digest(executable) == executable_hash, "Runtime binary drift")

    def journal(event):
        with (output / "journal.jsonl").open("a") as handle:
            handle.write(json.dumps(event) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        if event["phase"] == "response":
            print(event["sequence"], event["tool"], event["response"].get("status"), flush=True)

    transport = None
    try:
        ssh.start()
        config = ns["runtime_configuration"](hepta=hepta, runtime_source=runtime, output=output,
            private=private, inputs=inputs, target=ssh.target, pins=pins, python=sys.executable)
        # Select the unmodified ordinary hosted Worker. No optional execution owner.
        del config["hia_worker"][ns["FIELD"]]
        config["hosts"]["loopback"]["ssh_config_file"] = str(ssh.ssh_config_file)
        ns["write_json"](cp, config)

        def call(tool, arguments):
            check()
            response = transport.call(tool, arguments)
            check()
            return response

        transport = MCPStdio(command, cwd=runtime, env=ssh.env, timeout=180)
        client = ToolClient(call, journal=journal)
        require(set(client.tools) <= {t["name"] for t in transport.list_tools()}, "missing tools")
        binding = campaign_binding("hosted-v2-" + name)
        session = Session(client, prefix=binding["request_prefix"])
        scenario = scripted_loop(session, target_slot=binding["target_slot"], source_format="hia-asm.v2")
        ns["write_json"](output / "scenario.json", scenario)
        require(len(set(row["tool"] for row in client.records)) == 12, "tool coverage")
        old = client.records[-1]
        require(old["tool"] == "hia_slot_status", "snapshot required")
        result.update(tool_count=12, first_session_calls=len(client.records),
            adopted=scenario["adoption"]["current"], restored=scenario["rollback"]["current"],
            stale_status=scenario["stale_adoption"]["status"],
            artifact_bytes=[scenario["measurements"][k + "_value"] for k in ("baseline", "candidate")])
        transport.close()
        transport = None
        transport = MCPStdio(command, cwd=runtime, env=ssh.env, timeout=180)
        transport.list_tools()
        repeated = client.result("hia_slot_status", old["arguments"])
        require(repeated == scenario["slot_status"], "keyed snapshot not retained")
        again = client.result("hia_slot_status", session.arguments(
            context=False, target_slot=binding["target_slot"]))
        require(again["active_artifact"] == scenario["baseline_build"]["native_artifact"]
                and again["current"] == scenario["rollback"]["current"], "new observation differs")
        result.update(restart_same_key_equal=True, restart_fresh_key_retained_baseline=True,
                      total_calls=len(client.records))
    finally:
        try:
            if transport is not None:
                transport.close()
        finally:
            errors = ssh.close()
            require(not errors, "private fixture cleanup incomplete")
    result["journal_sha256"] = digest(output / "journal.jsonl")
    result["private_fixture_closed"] = True
    ns["write_json"](output / "summary.json", result)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
