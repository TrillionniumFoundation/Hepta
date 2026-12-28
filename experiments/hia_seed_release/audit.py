"""Verify native seed-to-release observations from two separate machines."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = {
    "cold.sh": "1955eea290637fa22bb4a158cef488444e55c98e61a70389c063af3f9b32da78",
    "dependencies.sha256": "9fb6e80865f21cd7062415953b996b09dcf24d1532abf7930b3d98e8884e3023",
    "first.log": "fdec5b99816107326ca95630c0c43618ebdf383bb9166f6403ab8fd82f06f5a9",
    "second.log": "65f0c39b6aca16d9eab2d3027451f34b5ce837020db4b8c3784296f0ca5d0ab0",
}
FLAT = "3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d"
EXEC = "5f41d2547479bed205590d1447eae0e10ac19796eea8b3f094e59d08a6f1a538"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def need(value, reason):
    if not value:
        raise ValueError(reason)


def main():
    for name,expected in PINS.items():
        need(sha((HERE/name).read_bytes()) == expected, name)
    for row in (HERE/"dependencies.sha256").read_text().splitlines():
        digest, file = row.split()
        need(sha((ROOT/file).read_bytes()) == digest, file)
    prior = json.loads((HERE.parent/"hia_mcp_release/report.json").read_bytes())
    package = json.loads((HERE.parent/"hia_wide_direct/package.json").read_bytes())
    prefix = []
    for key in ("first.log","second.log"):
        data = (HERE/key).read_text().splitlines()
        filtered = [x for x in data if "UTC 2026" not in x]
        if prefix:
            need(prefix == filtered, "cross-machine command output")
        prefix = filtered
        need(data[1:4] == data[4:7] == data[7:10] and len(set(data[1:4])) == 3, "Agent fixed point")
        for test in ("M3_NATIVE_COMPILER_TO_AGENT_RELEASE_PASS",
                     "HIA_DIRECT_NATIVE_PASS 62 flat images, 62 ELF objects, 3 metered sources",
                     "HIA_NATIVE_BUNDLE_PASS 35 application calls, 32 packer refusals, 3 exact products",
                     "HIA_SEED_TO_DIRECT_RELEASE_PASS"):
            need(data.count(test) == 1, test)
        for role, item in package["products"].items():
            need(item["product"]+"  "+role+".elf" in data and item["packet"]+"  "+role+".packet" in data, role)
        previous = None
        for i, (profile, pin) in enumerate((("flat",FLAT), ("exec",EXEC), ("flat",FLAT)), 1):
            need(f"{i} {profile} {pin}" in data and f"{pin}  fresh/{profile}.pack" in data, profile)
            receipt = dict(schema="hepta.hia.release-selection.v1", operation="verify", sequence=i,
                           current=pin, previous=previous, release_verified=True)
            raw = (json.dumps(receipt, separators=(",",":"))+"\n").encode()
            need(sha(raw)+f"  verified-{i}.json" in data, "selection receipt")
            need(prior["history"][i-1]["capabilities"]+f"  capabilities-{i}.json" in data, "capabilities")
            previous = pin
    print("Verified two complete seed-to-release runs, six private selections and all three HIA applications.")


if __name__ == "__main__":
    main()
