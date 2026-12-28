"""Reopen a successful private f0 qualification and check the same retained build."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from tools.hia_agent_native_qualification import ToolClient, Session
from tools.qualify_hia_agent_buffer_lifecycle import PinnedWorker, require

folder = Path(sys.argv[1]).resolve(strict=True)
source = Path("examples/hia_bootstrap/selfhost.hepta").resolve(strict=True)
report = json.loads((folder / "qualification.json").read_bytes())
require(report["status"] == "PASS_SCOPED_NONPRODUCTION_LIFECYCLE", "original lifecycle failed")
require(sha256(source.read_bytes()).hexdigest() == report["compiler_source_sha256"], "source changed")
worker = PinnedWorker(folder, source.parent)
require(report["installation"] == worker.identities, "worker installation changed")
# New transcript entries continue after the original tools without overwriting any.
worker.sequence = max(int(p.name.split(".")[0].split("-")[1]) for p in folder.glob("worker-*.request.json"))
start = worker.sequence
client = ToolClient(worker.call)
s = Session(client, prefix="supplemental/word-control-" + str(start))
earlier = report["independent_machine_refinement"]["checks"][0]
s.context = earlier["subject"]["context"]
build = report["candidate_build"]
query = s.arguments(candidate=report["candidate"], base_program=None,
    validation_profile=s.profiles["validation_borrowed_ranges"], claims=["lowering_refinement"],
    subject={"kind": "native_artifact", "backend_profile": s.backend,
        "native_artifact": build["native_artifact"], "build_receipt": build["build_receipt"]})
result = client.result("hia_verify", query)
require(result == client.result("hia_verify", query), "request replay differs")
check = result["checks"][0]
evidence = s.read_json(check["evidence_artifact"])
require(check["status"] == earlier["status"] == "unsupported", "compiler gained unsupported proof")
require(check["execution_authority_granted"] is False and evidence["validation"] is None,
        "unsupported input acquired authority")
require(evidence["reason"] == "E_HIA_SAFE_CORE: Safe Core admits exactly one primitive function", "unexpected refusal")
print(json.dumps({"status": report["status"], "worker_calls": report["worker_calls"],
    "cold_consumer_calls": report["consumer_processes"], "supplemental_calls": worker.sequence - start,
    "compiler_source_sha256": report["compiler_source_sha256"],
    "adoption_replay_identical": report["adoption_replay_identical"],
    "released_lease": report["released_lease"]["code"], "compiler_image": report["consumer_image"],
    "consumer_results": [row["core_u32"] for row in report["consumer_runs"]],
    "default": earlier["status"], "validation_borrowed_ranges": check["status"],
    "refusal": evidence["reason"], "execution_authority_granted": check["execution_authority_granted"],
    "supplemental_replay_identical": True, "production_adoption": report["production_adoption"]},
    sort_keys=True))
