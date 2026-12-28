"""Record the host launch sequence and source transfers for the Android compiler."""
import argparse
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"hia_a64_static"))
from trace import canonical, digest, launches


def main(args):
    files = {k:v.resolve() for k, v in vars(args).items()}
    out = files["output"]
    if out.exists():
        raise ValueError("fresh private output required")
    adb = Path(json.loads(files["manifest"].read_bytes())["adb"]["resolved_binary"]).resolve(strict=True)
    roles = {Path(sys.executable).resolve(strict=True):"python",
             Path(shutil.which("git")).resolve(strict=True):"git", adb:"adb"}
    tracer = Path(shutil.which("strace")).resolve(strict=True)
    pins = {role:digest(exe.read_bytes()) for exe, role in roles.items()}
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        log = Path(tmp)/"trace"
        # Only the bound device and the adb identity are needed. Exclude
        # all preparation tools from the replay's manifest.
        origin = json.loads(files["manifest"].read_bytes())
        limited = {k:origin[k] for k in ("device", "adb")}
        files["manifest"] = Path(tmp)/"device.json"
        files["manifest"].write_bytes(canonical(limited))
        files["manifest"].chmod(0o600)
        command = [sys.executable, "-IB", HERE/"run_exec.py"]
        for key, path in files.items():
            command.extend(["--"+key, path])
        subprocess.run([tracer, "-f", "-qq", "-s", "256", "-e", "trace=execve,execveat",
                        "-o", log, *command], check=True, env={**os.environ, "PATH":"/usr/bin:/bin"})
        text = log.read_text()
        events = launches(text, roles)
        commands = []
        for line in text.splitlines():
            match = re.match(r'^(?:\d+\s+)?execve\("([^"\\]+)",', line)
            if not match or Path(match[1]).resolve(strict=True) != adb:
                continue
            operation = re.search(r'"(devices|push|features|shell)"', line)
            if operation is None:
                raise ValueError("unclassified adb invocation")
            name = operation[1]
            if name == "shell" and '"-T"' in line:
                name = next(k for k in ("seed.sh", "badseed", "badchild", "full", "interrupt", "premature", "publish", "damage", "active", "restore", "replay") if '"'+k+'"' in line)
            commands.append(name)
        transfers = [k for k in commands if k not in ("shell", "devices", "features")]
        if transfers != ["push", "seed.sh", "push", "badseed", "badchild", "full", "interrupt", "premature", "publish", "damage", "active", "restore", "replay"] or len(commands) != events.count("adb"):
            raise ValueError("source boot, suite transfer and execution")
    raw = (out/"results.json").read_bytes()
    result = json.loads(raw)
    requests = result["host_process_requests"]
    counts = {k:events.count(k) for k in roles.values()}
    if (requests["adb"] != counts["adb"] or sum(v for k, v in requests.items() if k.startswith("git-"))
            != counts["git"] or any(pins[k] != result[k+"_sha256"] for k in ("git", "adb")) or
            any(pins[k] != digest(path.read_bytes()) for path, k in roles.items())):
        raise ValueError("host process observations disagree")
    doc = dict(schema="hepta.hia.a64-exec-trace.v1", results_sha256=digest(raw), binaries=pins,
               trace_driver_sha256=digest(Path(__file__).read_bytes()), strace_sha256=digest(tracer.read_bytes()),
               transfer_order=transfers, manifest_keys=sorted(limited), counts=counts, order_sha256=digest(canonical(events)))
    with (out/"trace.json").open("xb") as f:
        f.write(canonical(doc))
    print("hosts", counts, digest(canonical(doc)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "manifest", "output"):
        parser.add_argument("--"+arg, type=Path, required=True)
    main(parser.parse_args())
