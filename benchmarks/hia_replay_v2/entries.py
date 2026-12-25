"""Record only producer identities and the digest of the private build observation."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def record(path, kind):
    data = path.read_bytes()
    obs = json.loads(data)
    image = obs["executable"]
    if not (obs["status"] == "NATIVE_AGENT_STDIO_BUILT" and obs["output_profile"] == kind
            and obs["runtime_Python_or_host_payload_driver_required"] is False
            and obs["production_activated"] is False and image["dynamic_loader"] is False
            and image["interpreter"] is None and image["machine"] == "EM_X86_64"):
        raise ValueError(kind)
    return dict(profile=kind,executable=image,cold=obs["cold_report_sha256"],
                compiler=obs["compiler_sha256"],build=sha256(data).hexdigest())


if __name__=="__main__":
    rows = {kind:record(Path(path),kind) for kind,path in zip(("flat","elf"),sys.argv[1:],strict=True)}
    rows["driver"] = sha256(Path(__file__).read_bytes()).hexdigest()
    print(json.dumps(rows,sort_keys=True,indent=2))
