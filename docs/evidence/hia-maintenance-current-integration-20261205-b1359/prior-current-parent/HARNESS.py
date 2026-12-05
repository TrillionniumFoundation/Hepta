"""Record bounded neutral local controls; this never invokes a native client."""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys
import time

base = Path(__file__).absolute().parent
source = base / "source"
label, module, *extra = sys.argv[1:]
assert label.replace('-', '').isalnum() and module.startswith('test_') and module.endswith('.py')
output = base / label
output.mkdir(exist_ok=False)
names = sorted(p.relative_to(source).as_posix() for folder in ("tools", "tests")
               for p in (source / folder).glob("*.py"))

def pins():
    result = {}
    for name in names:
        path = source / name
        raw, value = path.read_bytes(), path.stat()
        result[name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "physical": [value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
                         value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns, value.st_ctime_ns]}
    return result

before = pins()
started = time.monotonic_ns()
code = 'import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_path(sys.argv.pop(1),run_name="__main__")'
command = [sys.executable, "-I", "-B", "-c", code, str(source), str(source / "tests" / module), "-v", *extra]
run = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, timeout=60)
ended = time.monotonic_ns()
after = pins()
(output / "stdout").write_bytes(run.stdout)
(output / "stderr").write_bytes(run.stderr)
harness = Path(__file__).read_bytes()
(output / "HARNESS.py").write_bytes(harness)
result = {"scope": "neutral file/protocol/admission controls; no native client, model, cell, parent or private audit",
    "command": command, "returncode": run.returncode,
    "started_ns": started, "ended_ns": ended, "elapsed_ns": ended - started,
    "harness": {"bytes": len(harness), "sha256": sha256(harness).hexdigest()},
    "sources_before": before, "sources_after": after, "sources_equal": before == after,
    "stdout": {"bytes": len(run.stdout), "sha256": sha256(run.stdout).hexdigest()},
    "stderr": {"bytes": len(run.stderr), "sha256": sha256(run.stderr).hexdigest()},
    "native_calls": 0, "model_calls": 0, "parent_qualification": False}
(output / "RESULT.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
print(json.dumps({"output": str(output), "returncode": run.returncode,
                  "elapsed_ns": ended - started, "sources_equal": before == after}))
print(run.stderr.decode())
