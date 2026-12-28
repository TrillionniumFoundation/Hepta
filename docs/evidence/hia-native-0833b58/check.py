"""Check public cold and installed-wheel observations for 0833b58."""
from hashlib import sha256
import json
import runpy
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
B3 = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((HERE / name).read_bytes())


def verify():
    gate, wheels, failures = map(read, ("native-gates.json", "wheels.json", "cold-failures.json"))
    require(gate["source_commit"] == "0833b58fbced0cbeac2c45b3349ad9474f9aa81d"
            and gate["source_tree"] == "d92769721a294831243b315194c05d2e5cf61d43"
            and gate["support_sha256"] == "acdad3b9a96362539b6e70588a858881b6738fba284a4ba62eb53160bdaa6b96"
            and gate["status"] == "COLD_SELFHOST_REPLAY_PASS" and gate["generation_sha256"] == [B3] * 3
            and gate["modified_generation_sha256"] != [B3] * 3 and gate["tests"] == 21
            and len(gate["checks"]) == 11 and all(gate["checks"].values())
            and 0 < gate["wall_elapsed_ns"] <= 180_000_000_000, "cold identity")
    require(len(failures) == len({s["receipt_sha256"] for s in failures}) == 2, "timeout identities")
    for s in failures:
        require(s["qualification_wall_limit_seconds"] == gate["qualification_wall_limit_seconds"] == 180
                and s["status"] == "FAIL" and s["wall_elapsed_ns"] >= 180_000_000_000
                and s["cleanup_complete"] is True and set(s["checks"]) == set(gate["checks"])
                and sum(s["checks"].values()) == 6 and s["receipt_sha256"] != gate["cold_sha256"], "timeout")
    checker = runpy.run_path(str(HERE.parent / "hia-native-f94386a/check.py"))
    checker["check_chain"](HERE / "m3.json", gate["source_commit"])
    chain = read("m3.json")
    require(chain["steps"][0]["sha256"] != gate["cold_sha256"]
            and chain["private_chain_sha256"] == "5320d62ab57233bd4c0e3a37fd493fc30ce7869f0c4be4f70982d06cc2f209ff",
            "new M3 chain")
    other = read("second-host.json")
    different = {"cold_sha256", "profiles", "test_log_sha256", "wall_elapsed_ns"}
    require(set(gate) == set(other) and {k for k in gate if gate[k] != other[k]} == different
            and 0 < other["wall_elapsed_ns"] <= 180_000_000_000, "second host")
    for i, name in enumerate(("encoding", "plan")):
        record = gate["profiles"][name]
        peer = other["profiles"][name]
        require(set(record) == set(peer)
                and {k for k in record if record[k] != peer[k]} == {"record_sha256", "wheel_sha256", "wheel_commands"}
                and peer["wheel_commands"]["installed-execution"] == record["wheel_commands"]["installed-execution"]
                and all(r["returncode"] == 0 for r in peer["wheel_commands"].values()), "second installation")
        calls = record["wheel_commands"]
        installed = read(name + ".json")
        require(record["compiler_sha256"] == B3 and installed["image_sha256"] == record["image_sha256"]
                and installed["source_sha256"] == record["source_sha256"]
                and installed["status"] == "INSTALLED_NATIVE_MACHINE_" + name.upper() + "_PASS"
                and installed["isolated_without_site"] and installed["empty_PATH"] and installed["authoring_forbidden"]
                and installed["retained_encoding_forbidden" if i == 0 else "retained_owners_forbidden"],
                name + " owner")
        require(record["wheel_sha256"] == wheels["original"][i]
                and set(calls) == {"wheel-build", "wheel-install", "installed-execution"}
                and all(row["returncode"] == 0 for row in calls.values())
                and calls["installed-execution"]["stdout_sha256"] == pin(HERE / (name + ".json")), name)
    counts = read("encoding.json")["native_calls"]
    require(len(counts) == 16 and sum(counts.values()) == 90, "encoder calls")
    require(len(set(wheels["original"])) == 2 and len(wheels["normalized"]) == 2
            and len(set(wheels["normalized"])) == 1 and wheels["member_count"] == 520
            and wheels["timestamp_count"] == 206 and wheels["source_date_epoch"] == 1798441812
            and len(wheels["sources"]) == 4
            and all(pin(ROOT / k) == v for k, v in wheels["sources"].items()), "wheel identities")


if __name__ == "__main__":
    verify()
    print("Verified two 11-check passes, both timeouts, 21 native tests per host and matching installed outputs.")
