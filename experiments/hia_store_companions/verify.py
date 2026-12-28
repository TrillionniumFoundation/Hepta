"""Verify both process traces, output trees and original native Store tests."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
COMMANDS = {"agent_transaction_stager_packer": 1, "companion_frame": 6, "direct": 2,
            "elf_embed_image": 1, "filter": 4, "linker": 1, "link_filter": 1,
            "namespace_init_packer": 1, "seed": 10, "sqlite_component_adapters": 2,
            "transport": 5}
UTILS = {"cat": 4, "chmod": 8, "cp": 16, "dirname": 1, "install": 4, "mkdir": 2,
         "realpath": 4, "sha256sum": 48, "timeout": 34}
HOSTS = {"/bin/bash": 1, **{"/usr/bin/" + k: n for k, n in UTILS.items()}}
ROLES = {"initializer": "hia-agent-store-init", "batch": "hia-agent-batch-commit",
         "cost_sequence": "hia-sqlite-agent-cost-sequence"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(f):
    need(f.is_file() and not f.is_symlink(), f.name)
    return sha256(f.read_bytes()).hexdigest()


def trace(path):
    counts = Counter()
    for line in path.read_text().splitlines():
        need("connect(" not in line and "execveat(" not in line, "unexpected transport")
        if "execve(" in line:
            found = re.match(r'^\s*\d+\s+execve\("([^"]+)",', line)
            need(found is not None and " = -1" not in line, "execve failure")
            counts[found[1]] += 1
    need(counts == {**HOSTS, **{"./"+k: v for k,v in COMMANDS.items()}}, "process list")
    return pin(path)


def inventory(out):
    result = {}
    for p in sorted(out.rglob("*")):
        need(not p.is_symlink(), "symlink in replay")
        if p.is_file():
            result[str(p.relative_to(out))] = [p.stat().st_size, pin(p)]
    return result


def validate(data):
    core = data["runtime"]
    reference = json.loads((HERE.parent/"hia_direct_store/runtime.json").read_bytes())
    need(core["external_companions"] is False and core["tests"] == 3, "reference fallback")
    for k in ("files", "inventory", "compiler", "v95", "artifacts", "observer"):
        need(core[k] == reference[k], k)
    need(sum(n for _, _, n in core["inventory"]) == 33, "call count")
    for k in ("generate.py", "companion_frame.hepta", "link_filter.hepta", "build.sh", "controls.py"):
        need(data["inputs"][k] == pin(HERE / k), k)
    for role, name in ROLES.items():
        need(data["files"][name][1] == core["artifacts"][role], role)
    need(data["files"]["L.wire"] == [50382, "dbb8267b7fe12d35f69a372e359115e9e5ad0672909d230d8f467031ca13113c"], "link")
    need(data["controls"]["valid"] == 6 and data["controls"]["refused"] == 31, "frame checks")
    need(data["commands"] == COMMANDS and data["hosts"] == HOSTS and
         len(set(data["traces"])) == 2 and data["connections"] == data["execveat"] == 0, "traces")


def check(work, reference):
    first = inventory(work/"first")
    need(first == inventory(work/"second"), "outputs differ")
    r = json.loads((work/"first.json").read_bytes())
    need(pin(reference/"qualification.json") == r["reference"], "reference qualification")
    need(pin(reference/"cost-sequence/sqlite-agent-cost-sequence/link.input.bin") ==
         first["L.wire"][1], "link packet")
    for side in ("first", "second"):
        need(not (work/(side+".err")).read_bytes(), "diagnostic")
        need(pin(work/(side+".json")) == pin(work/"first.json"), "suite metadata")
        need(pin(work/(side+".ctrl")) == pin(work/"first.ctrl"), "bounds")
        rows = Counter()
        folder = work/(side+".runtime")/"original-calls"
        for file in folder.glob("*.json"):
            d = json.loads(file.read_bytes())
            need(d["original_runner_completed"] is True and
                 d["original_returncode_and_empty_stderr_checked"] is True and
                 pin(file.with_suffix(".input.bin")) == d["input_sha256"] and
                 pin(file.with_suffix(".stdout.bin")) == d["output_sha256"], "native invocation")
            rows[file.stem.rsplit("-", 1)[0], d["expected_returncode"]] += 1
        need([[a,b,n] for (a,b),n in sorted(rows.items())] == r["inventory"], "native observations")
    data = dict(runtime=r, files=first, commands=COMMANDS, hosts=HOSTS, connections=0, execveat=0,
                controls=json.loads((work/"first.ctrl").read_bytes()),
                inputs={k:pin(work/"driver"/k) for k in ("generate.py","companion_frame.hepta",
                        "link_filter.hepta","build.sh","controls.py")},
                traces=[trace(work/(s+".log")) for s in ("first", "second")])
    validate(data)
    print(json.dumps(data, indent=2, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        check(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
    elif len(sys.argv) == 1:
        saved = HERE/"observed.json"
        need(pin(saved) == "6ae562eff2c56b2b6a278a1da5c07a83ae77b032b2e088637fda50934f4631f8", "retained summary")
        validate(json.loads(saved.read_bytes()))
        print("Two matching HIA builds, 34 native commands, 6 valid frames, 31 refusals and 33 Store calls each")
    else:
        raise SystemExit("usage: verify.py [WORK REFERENCE]")
