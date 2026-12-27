"""Audit one exact large controller using the standalone public bundle interface."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess as sp
import sys
import tempfile

ROOT = Path(sys.argv[1]).resolve(strict=True)
HEAD = "2dde1e20ae683666a7e2e02f2674a4f36eb0c7b7"
CORE = "9976d4461ac8bdac24f807a9dbef20498d8de08f8b9f635fdf0bbec8b5388996"
TOOL = ROOT / "experiments/hia_assembly_bundle/bundle.py"
assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__


def verify_root():
    def git(*args):
        return sp.check_output(["git", "--no-replace-objects", "-C", ROOT, *args]).strip()
    assert git("rev-parse", "HEAD").decode() == HEAD and git("status", "--porcelain") == b""


def run(cmd, *args, error=None):
    p = sp.run([sys.executable, "-I", "-S", "-B", TOOL, cmd, *args],
               capture_output=True, timeout=150)
    if error:
        assert p.returncode == 2 and not p.stdout and json.loads(p.stderr)["code"] == error
    else:
        assert p.returncode == 0 and not p.stderr
    return p.stdout


verify_root()
raw = Path(sys.argv[2]).read_bytes()
assert sha256(raw).hexdigest() == CORE
with tempfile.TemporaryDirectory() as d:
    source = Path(d) / "program.json"
    source.write_bytes(raw)
    bundle = Path(d) / "program.hiabundle"
    data = run("export", source)
    bundle.write_bytes(data)
    observed = json.loads(run("check", bundle, "--expect", CORE))
    assert run("core", bundle, "--expect", CORE) == raw
    obj = json.loads(data)
    summary, inputs = [], []
    for i, row in enumerate(obj["units"]):
        text = row["source"].encode()
        assert sha256(text).hexdigest() == row["sha256"]
        summary.append(dict(index=i, functions=row["functions"], bytes=len(text),
                            lines=len(text.splitlines()), imports=len(row["imports"]),
                            sites=sum(x["call_sites"] for x in row["imports"]), sha256=row["sha256"]))
        unit = Path(d) / (str(i) + ".hiaunit")
        unit.write_bytes(text)
        inputs.append(unit)
    assert [row["functions"] for row in summary] == [178, 40]
    assert run("author", *inputs) == data
    run("core", bundle, "--expect", "0"*64, error="E_EXPECTED_CORE")
    obj["units"][0]["imports"][0]["owner"] = 0
    bundle.write_bytes(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()+b"\n")
    run("check", bundle, "--expect", CORE, error="E_ENVELOPE")
    print(json.dumps(dict(head=HEAD, bundle=observed, units=summary, inputs_replayed=True,
                          refusals=["E_EXPECTED_CORE", "E_ENVELOPE"]), sort_keys=True, indent=2))
verify_root()
