"""Independent, read-only cross-check of the original six-arm observations and disassembly."""
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re
from statistics import median

ROOT = Path(__file__).resolve().parent
RECORD = "0ea92056a0ac7b905f438a5404a5e07158ef8032ee85a3dc053ce42bbd231b4e"
ASM = "23b7560d0a8a907350a61739b87207fc8fdc58bd4a310be921d9d75259fc9949"


def require(ok, condition):
    if not ok:
        raise ValueError(condition)


def read(name, pin):
    data = (ROOT / name).read_bytes()
    require(sha256(data).hexdigest() == pin, name)
    return data


def stats(series):
    ranked = sorted(series)
    middle = (ranked[14] + ranked[15]) / 2
    return {"median": middle, "mad": median(abs(x-middle) for x in series),
            "q1": ranked[7], "q3": ranked[22]}


def audit_run(record, run):
    arms = record["names"]
    require(len(arms) == 6 and len(set(arms)) == 6, "arm roster")
    n = record["calls_per_batch"]
    require(n == 4096 * 512 and len(run["rounds"]) == 180, "all batches")
    times = {arm: [] for arm in arms}
    position = Counter()
    earlier = Counter()
    adjacent = Counter()
    for r in range(30):
        order = []
        for j in range(6):
            round_id, index, arm, elapsed, checksum = run["rounds"][6*r+j]
            require((round_id,index) == (r,j) and elapsed > 0 and checksum == 3919011328,
                    "row, time or checksum")
            order.append(arm)
            position[arm,j] += 1
            times[arms[arm]].append(elapsed)
        require(sorted(order) == list(range(6)), "each arm exactly once")
        earlier.update((a,b) for i,a in enumerate(order) for b in order[i+1:])
        adjacent.update(zip(order,order[1:]))
    require(set(position.values()) == {5} and len(position) == 36, "position balance")
    for pair in permutations(range(6),2):
        require(earlier[pair] == 15 and adjacent[pair] == 5, "pair or predecessor balance")
    for arm, sample in times.items():
        require(stats([t/n for t in sample]) == run["ns_per_call"][arm], "time distribution")
        if arm != "short":
            ratios = [s/t for s,t in zip(times["short"],sample,strict=True)]
            observed = dict(stats(ratios), short_wins=sum(x < 1 for x in ratios))
            require(observed == run["short_divided_by_other"][arm], "paired distribution")


def main():
    record = json.loads(read("six.json",RECORD))
    asm = read("reference-disassembly.txt",ASM).decode("ascii")
    for name,pin in record["files"].items():
        read(name,pin)
    require([r["cpu"] for r in record["results"]] == [1,8], "CPUs")
    for run in record["results"]:
        audit_run(record,run)
    rebuilt = {}
    count = {}
    for line in asm.splitlines():
        match = re.fullmatch(r"[0-9a-f]+ <([a-z_]+)>:",line)
        if match:
            current = match[1]
            require(current in record["references"] and current not in rebuilt,"symbol inventory")
            rebuilt[current] = bytearray()
            count[current] = 0
        elif re.match(r"^\s*[0-9a-f]+:",line):
            addr,octets,op = line.split("\t",2)
            require(int(addr.strip()[:-1],16)==len(rebuilt[current]),"instruction extent")
            rebuilt[current].extend(bytes.fromhex(octets))
            if current.endswith("_mask"):
                require(not op.strip().startswith(("j","call","loop")), "mask control flow")
            count[current] += 1
    require(set(rebuilt)==set(record["references"]),"all reference bodies")
    for name,raw in rebuilt.items():
        require(record["references"][name]=={"text_bytes":len(raw),"text_sha256":sha256(raw).hexdigest()},
                "compiled function bytes")
    print(json.dumps({"status":"REVIEWED","batches":360,"timed_calls":360*4096*512,
                      "position_count":5,"pair_order_count":15,"adjacency_count":5,
                      "reference_instructions":count,"native_calls_in_review":0},sort_keys=True))


if __name__=="__main__":
    main()
