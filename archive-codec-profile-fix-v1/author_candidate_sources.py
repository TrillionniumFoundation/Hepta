"""Run only the existing Python archive source author in the isolated fixture."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
source = ROOT / "candidate"
owner_path = ROOT / "baseline/tools/hia_selfhost_process_owner.py"
raw = owner_path.read_bytes()
assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == "6f600ab75894859b9840c0311cc8891a67b6c53a"
spec = importlib.util.spec_from_file_location("original_process_owner", owner_path)
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)
directory = ROOT / "evidence" / (sys.argv[1] if len(sys.argv) == 2 else "candidate-source-author")
directory.mkdir(parents=True)
env = {"PATH": str(Path(sys.executable).parent) + ":/usr/local/bin:/usr/bin:/bin",
       "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
       "PYTHONDONTWRITEBYTECODE": "1", "GIT_TERMINAL_PROMPT": "0",
       "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1"}
if "LD_LIBRARY_PATH" in os.environ:
    env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
name = "tools.generate_hia_cold_master_archive"
code = ("import sys,runpy;sys.path.insert(0," + repr(str(source))
        + ");sys.argv=[" + repr(name) + "];runpy.run_module(" + repr(name) + ",run_name='__main__')")
result = owner.run_owned([sys.executable, "-I", "-B", "-c", code], cwd=str(source), env=env,
                         stdout_path=directory / "stdout", stderr_path=directory / "stderr",
                         receipt_path=directory / "owner.json", qualification_seconds=60,
                         cleanup_seconds=3)
(directory / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
print(json.dumps({"status": result["status"], "returncode": result["returncode"],
                  "qualification_seconds": result.get("qualification_seconds"),
                  "cleanup": result["cleanup"]}, sort_keys=True))
raise SystemExit(0 if result["status"] == "OWNED_PROCESS_COMPLETED" else 1)
