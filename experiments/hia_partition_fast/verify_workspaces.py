"""Verify fast planner output against complete admitted Core and Word64 workspace records."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
SOURCE = "d1fd8f92955e2772955275e1db93bc0e04597445cb515ae5aeacb16287f60667"
IMAGE = "5e3abe97a48b57c11e80f70336de33b11aae83ecf4d1e4de8fa5e9039e11c860"
RECORDS = "d6d43c4c01556a392b01f808973c2feef8c1bb3324cc250604f29c0f9c279859"
ROLES = "4b24802f00d5f07427a34c8aec4316dd78f6524b47ca36e97dd133be7bfd1291"


def pin(data):
    return sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(root, tool):
    require(root.resolve(strict=True) == root and tool.resolve(strict=True) == tool, "canonical paths required")
    require(pin(tool.read_bytes()) == IMAGE and pin((HERE / "partition.hepta").read_bytes()) == SOURCE,
            "wrong fast planner")
    require(subprocess.check_output(["git", "--no-replace-objects", "-C", str(root),
                                     "rev-parse", "HEAD^{tree}"], timeout=15).strip() ==
            b"08f4ddd2a518b5726b37cb604ce70838de88cf67", "different verification checkout")
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from experiments.hia_native_partition.native_partition import decode
    from experiments.hia_word64_consumers.word64_partition_binding import bind_partition, partition
    core = assemble_program((HERE / "partition.hepta").read_bytes()).as_dict()
    require(core["schema"] == "hepta.hia.program.v9" and len(core["functions"]) == 11, "planner admission")
    raw_inventory = (root / "docs/evidence/hia-native-f94386a/roles.json").read_bytes()
    raw_records = (root / "experiments/hia_native_partition/records.json").read_bytes()
    require(pin(raw_inventory) == ROLES and pin(raw_records) == RECORDS, "different partition roster")
    records = json.loads(raw_records)
    seen = set()
    for role in json.loads(raw_inventory)["cases"]:
        path = root / role["path"]
        name = path.stem
        record = records[name]
        raw = path.read_bytes()
        require(name not in seen and pin(raw) == record["source"] == role["source_sha256"], "different source")
        seen.add(name)
        program = assemble_program(raw).as_dict()
        require(program["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9"), "unsupported Core")
        require(pin(tool.read_bytes()) == IMAGE, "planner changed")
        proc = subprocess.run([tool], input=bytes([4]) + raw, cwd=tool.parent, env={"PATH": "", "LANG": "C"},
                              capture_output=True, check=True, timeout=20)
        require(not proc.stderr and pin(proc.stdout) == record["native"] and pin(tool.read_bytes()) == IMAGE,
                "unexpected answer")
        _, groups, owners = decode(raw, program, proc.stdout, 4)
        workspace, facts = partition(raw, name, 4)
        require(pin(workspace) == record["workspace"] and pin(facts) == record["facts"]
                and json.loads(facts)["SCCs"] == groups, "different partition or component order")
        modules = json.loads(workspace)["modules"]
        require(len(modules) == 4, "missing module")
        for i, module in enumerate(modules):
            require(module["core"]["functions"] == [f for f, p in zip(program["functions"], owners) if p == i],
                    "different bodies or module assignment")
        bind_partition(workspace, facts, name, 4)
    require(len(seen) == 62 and seen == set(records), "coverage")
    return dict(planner_source=SOURCE, planner_image=IMAGE, planner_functions=len(core["functions"]),
                planner_blocks=sum(len(f["blocks"]) for f in core["functions"]), records_sha256=RECORDS,
                core_programs=len(seen), verified_workspaces=len(seen), matched_modules=4 * len(seen))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--tool", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.root, args.tool), sort_keys=True, indent=2))
