"""Verify thread and process opening trials, including missing-table recovery."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    "ai395-tmpfs.json": "37377d415b07dd46af02e4c1a85e67b6791f7e452489f3dd9a8670c67181ff95",
    "sandbox-ext4.json": "55fa16e037ee0029621c6219446298a6896e3759d1b50c4a046b63dda27cbd81",
}


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def verify():
    total = 0
    for name, expected in PINS.items():
        p = HERE/name
        if digest(p) != expected:
            raise ValueError("changed trial " + name)
        trials = json.loads(p.read_bytes())
        if [(r["width"], r["rounds_per_pool"]) for r in trials] != [(4, 300), (8, 120)]:
            raise ValueError("trial coverage")
        for trial in trials:
            if (trial["script"] != digest(HERE/"stress.py")
                    or trial["store"] != digest(HERE.parents[2]/"hepta/hia_agent_store.py")):
                raise ValueError("different store or harness")
            for pool in ("thread", "process"):
                for phase in ("fresh", "writer", "partial"):
                    obs = trial[pool][phase]
                    if (obs["runs"] != trial["rounds_per_pool"] or obs["opens"] != obs["runs"] * trial["width"]
                            or obs["maximum_ns"] <= 0):
                        raise ValueError((name, pool, phase))
                    total += obs["opens"]
    if total != 25920:
        raise ValueError("opening count")
    print("Verified 25,920 concurrent opens on two filesystems.")


if __name__ == "__main__":
    verify()
