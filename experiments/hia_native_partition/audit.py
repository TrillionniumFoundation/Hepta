"""Compare the HIA planner results to the original build's retained partition inputs."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1]
PINS = {
    "generate.py": "d823020f2ddd8f51e9fb1dac1fdc980dc267633936a16586a47bc3c0b952e1d9",
    "partition.hepta": "6043d84a68df495c0bbdcc1fbead863460708230054c4161e2fe0ac247d060a8",
    "native_partition.py": "ead5751901c99695945b993e2842debedc7a44b16449dfb89f10e710b778212c",
    "qualify.py": "c6526ba8d6eee40bfd08574265557e447edf111db84ab116031809c620ff69cb",
    "original.json": "a627110b46294d1c741260a7ab8371818441c5f2767efb2c8dfeb0c51e7120cd",
    "records.json": "d6d43c4c01556a392b01f808973c2feef8c1bb3324cc250604f29c0f9c279859",
}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def verify():
    for name, expected in PINS.items():
        check(sha256((HERE / name).read_bytes()).hexdigest() == expected, name)
    records = json.loads((HERE / "records.json").read_bytes())
    old = json.loads((HERE / "original.json").read_bytes())
    area = SOURCE / "docs/evidence/hia-native-f94386a"
    inventory = json.loads((area / "roles.json").read_bytes())
    check(set(records) == set(old) == {Path(row["path"]).stem for row in inventory["cases"]}
          and len(records) == 62 and sum(len(row["roles"]) for row in inventory["cases"]) == 64, "roster")
    for row in inventory["cases"]:
        key = Path(row["path"]).stem
        obs = records[key]
        check(all(obs[name] == old[key][name] for name in ("source", "workspace", "facts")), key)
        check(obs["bytes"] == row["source_bytes"] and obs["source"] == row["source_sha256"]
              and obs["functions"] == row["functions"] and obs["prior_scalar_refused"] == (not row["match"])
              and 4 <= obs["components"] <= obs["functions"], key)
    check([sum(r[k] for r in records.values()) for k in ("bytes", "functions", "components")] ==
          [8209909, 2112, 2104], "inventory sums")
    print("62 workspaces, 62 complete partition records and all 2,112 functions agree.")


if __name__ == "__main__":
    verify()
