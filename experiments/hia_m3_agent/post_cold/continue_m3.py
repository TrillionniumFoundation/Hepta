"""Continue a separately completed cold replay on its original source checkout."""
from pathlib import Path
import json
import os
import sys
import importlib.util
from jsonschema import Draft202012Validator

root = Path(sys.argv[1])
head = sys.argv[2]
cold_path = Path(sys.argv[3])
expected_sha = sys.argv[4]
output = Path(sys.argv[5])
driver = root / 'tools/qualify_hia_m3_chain.py'
spec = importlib.util.spec_from_file_location("chain_driver", driver)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
exact, require, digest = m.exact, m.require, m.digest
M0, GEN, BUILDERS = m.M0, m.GEN, m.BUILDERS
manifest, installation, check_checkout = m.manifest, m.installation, m.check_checkout
require(sys.flags.isolated and not sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,
        "use isolated normal-site python -I -B")
require(not any(k.startswith(("HEPTA_", "HIA_", "GIT_")) for k in os.environ), "ambient selector")
require(callable(Draft202012Validator), "missing Worker schema support")
check_checkout(root, head)
require(output.is_absolute() and output.resolve() == output and not os.path.lexists(output)
        and root not in output.parents, "fresh canonical output outside source required")
require(cold_path.resolve(strict=True) == cold_path and digest(cold_path) == expected_sha, "original cold identity")
cold = json.loads(cold_path.read_bytes())
require(digest(Path(cold["nested_report"])) == cold["nested_report_sha256"], "original nested report")
output.mkdir(mode=0o700)
(output / "tmp").mkdir(mode=0o700)
chain = m.Chain(root, output, head)

def continue_build(self):
    exact(cold, status="COLD_SELFHOST_REPLAY_PASS", qualification_wall_limit_seconds=180)
    require(len(cold["checks"]) == 11 and all(v is True for v in cold["checks"].values())
            and len(cold["generation_sha256"]) == 3 and len(set(cold["generation_sha256"])) == 1,
            "cold fixed point differs")
    result = self.call("m0", M0, ["--root", self.root, "--expected-head", self.head, "--cold",
                                 cold_path], "installation-result.json", site=True)
    exact(result, status="CURRENT_V9_MODULE_WORKER_INSTALLATION_PUBLISHED",
          original_owned_storage_reconciled_after_ECHILD=True, native_calls=38)
    path, pin = manifest(self.output / "m0", result, "module-manifest.json")
    initial = ["--module-manifest", path, "--module-manifest-sha256", pin]
    gen = self.output / "generations"
    result = self.call("generations", GEN / "run.py", [
        "--baseline-root", self.root, "--expected-baseline-head", self.head, *initial], "result.json")
    exact(result, status="EXPERIMENT_COMPLETED", completed_native_calls=175, completed_transitions=3,
          report_sha256=digest(gen / "report.json"))
    args = [*initial, "--generation-root", gen, "--expected-generation-inputs-sha256",
            digest(gen / "inputs.json"), "--expected-generation-result-sha256", digest(gen / "result.json")]
    manifests = {}
    for stage, (script, _, _) in BUILDERS.items():
        args.extend(["--expected-head", self.head])
        for interrupted in (True, False):
            label = stage + ("-interrupted" if interrupted else "")
            result = self.call(label, GEN / script, args + (["--interrupt-after-native"] if interrupted else []),
                               "installation-result.json", interrupted=interrupted)
            selected = installation(stage, self.output / label, result, self.head, interrupted)
        path, pin = manifests[stage] = selected
        option = "--core-manifest" if stage == "core" else "--module-manifest"
        args = [option, path, option + "-sha256", pin]
    return manifests


summary = {"schema":"hia-m3-post-cold-continuation.v1","head":head,"status":"HOLD",
           "driver_sha256":digest(driver),"continuation_sha256":digest(Path(__file__)),
           "input_cold_sha256":expected_sha,"original_cold_path":str(cold_path),
           "fresh_cold_replay_in_this_process":False,"steps":chain.rows,
           "rust_mcp_exercised":False,"ssh_exercised":False,"active_service_changed":False}
try:
    selected = continue_build(chain)
    chain.observe(selected)
    for path, pin in selected.values():
        require(digest(path) == pin, "selected manifest changed")
    for row in chain.rows:
        require(digest(output / row["receipt"]) == row["sha256"], "child receipt changed")
    require(digest(cold_path) == expected_sha and digest(Path(cold["nested_report"])) == cold["nested_report_sha256"], "cold report changed")
    require(len(chain.rows) == 13, "continuation must contain the original 13 post-cold steps")
    check_checkout(root, head)
    summary["status"]="POST_COLD_CONTINUATION_PASS"
except Exception as exc:
    summary["error"]=str(exc)
    raise
finally:
    with (output / "continuation.json").open("x") as stream:
        json.dump(summary, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(summary["status"], flush=True)
