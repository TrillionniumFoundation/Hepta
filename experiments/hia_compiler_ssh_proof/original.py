"""Copy only the original public build bytes by retained digest into a new static-check directory."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

from hepta.hia_agent_store import stable_read
from hepta.hia_safe_core_compiler import SOURCE_SHA256, CORE_SHA256, FOREIGN, OBJECT_SHA256, IMAGE_SHA256

folder = Path(sys.argv[1]).resolve(strict=True)
output = Path(sys.argv[2])
output.mkdir(parents=True, mode=0o700, exist_ok=False)


def check(condition):
    if not condition:
        raise ValueError("a retained original differs")


def artifact(ref):
    digest = ref["sha256"]
    check(re.fullmatch("[0-9a-f]{64}", digest))
    data = stable_read(folder / "state/artifacts" / digest, 8 * 1024 * 1024)
    check(sha256(data).hexdigest() == digest)
    return data


data = (folder / "trial/qualification.json").read_bytes()
report = json.loads(data)
check(report["status"] == "PASS_SCOPED_NONPRODUCTION_LIFECYCLE" and report["compiler_source_sha256"] == SOURCE_SHA256)
candidate = report["candidate_build"]
receipt = json.loads(artifact(candidate["build_receipt"]))
check(receipt["native_artifact"] == candidate["native_artifact"] and receipt["installation"] == report["installation"])
check(receipt["core_sha256"] == CORE_SHA256 and receipt["native_build"]["core_sha256"] == CORE_SHA256
      and receipt["object_artifact"]["sha256"] == receipt["native_build"]["object_sha256"] == OBJECT_SHA256
      and receipt["native_build"]["artifact_sha256"] == candidate["native_artifact"]["sha256"] == IMAGE_SHA256
      and receipt["foreign_buffer_exports"] == list(map(list, FOREIGN)))
obj = artifact(receipt["object_artifact"])
image = artifact(candidate["native_artifact"])
(output / "compiler.o").write_bytes(obj)
(output / "compiler.so").write_bytes(image)
print(json.dumps({"original_report_sha256":sha256(data).hexdigest(), "status":report["status"],
    "worker_requests":report["worker_calls"], "original_build_receipt_sha256":candidate["build_receipt"]["sha256"],
    "source_sha256":SOURCE_SHA256, "core_sha256":CORE_SHA256,
    "original_object_sha256":OBJECT_SHA256, "original_image_sha256":IMAGE_SHA256,
    "object_bytes":len(obj), "image_bytes":len(image),
    "original_refinement":report["independent_machine_refinement"]["checks"][0]["status"],
    "execution_authority_transferred":False}, indent=2, sort_keys=True))
