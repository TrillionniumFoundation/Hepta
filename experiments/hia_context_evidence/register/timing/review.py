"""Independent, read-only cross-check of the four-arm register observations and disassembly."""
from collections import Counter
from hashlib import sha256
from itertools import permutations
import argparse
import json
from pathlib import Path
import re
from statistics import median

ROOT = Path(__file__).resolve().parent
RECORD = "455447208567eb5769270002e0b2a875a931620ef26c8fef4d250b79de0a0c4f"
ASM = "81c4f13595a28a8c8a733c6f4ffb7dfaf60da30c295901985ae877b28f801da4"


def require(ok, condition):
    if not ok:
        raise ValueError(condition)


def read(name, pin):
    data = (ROOT / name).read_bytes()
    require(sha256(data).hexdigest() == pin, name)
    return data


def stats(series):
    ranked = sorted(series)
    middle = (ranked[15] + ranked[16]) / 2
    return {"median": middle, "mad": median(abs(x-middle) for x in series),
            "q1": ranked[7], "q3": ranked[23]}


def audit_run(record, run):
    arms = record["names"]
    require(arms == ["short","register","rust_mask","cpp_mask"], "arm roster")
    n = record["calls_per_batch"]
    require(n == 4096 * 512 and len(run["rounds"]) == 128, "all batches")
    times = {arm: [] for arm in arms}
    orders = []
    position = Counter()
    earlier = Counter()
    adjacent = Counter()
    for r in range(32):
        order = []
        for j in range(4):
            round_id, index, arm, elapsed, checksum = run["rounds"][4*r+j]
            require((round_id,index) == (r,j) and elapsed > 0 and checksum == 3919011328,
                    "row, time or checksum")
            order.append(arm)
            position[arm,j] += 1
            times[arms[arm]].append(elapsed)
        require(sorted(order) == list(range(4)), "each arm exactly once")
        orders.append(order)
        earlier.update((a,b) for i,a in enumerate(order) for b in order[i+1:])
        adjacent.update(zip(order,order[1:]))
    require(set(position.values()) == {8} and len(position) == 16, "position balance")
    for pair in permutations(range(4),2):
        require(earlier[pair] == 16 and adjacent[pair] == 8, "pair or predecessor balance")
    for arm, sample in times.items():
        require(stats([t/n for t in sample]) == run["ns_per_call"][arm], "time distribution")
        if arm != "register":
            ratios = [s/t for s,t in zip(times["register"],sample,strict=True)]
            flags = [order.index(1)<order.index(arms.index(arm)) for order in orders]
            observed = dict(stats(ratios),register_wins=sum(x < 1 for x in ratios),
                            register_first=median(x for x,first in zip(ratios,flags) if first),
                            register_second=median(x for x,first in zip(ratios,flags) if not first))
            require(observed == run["register_divided_by_other"][arm], "paired distribution")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root",type=Path,default=ROOT.parents[1])
    root = parser.parse_args().evidence_root
    record = json.loads(read("four.json",RECORD))
    plan = (root/"register/plan.json").read_bytes()
    reg = bytes.fromhex(json.loads(plan)["text_hex"])
    current = record["hia"]["register"]
    elf = bytes.fromhex(json.loads(plan)["object_hex"])
    require(sha256(elf).hexdigest()==current["object_sha256"] and
            len(elf)==current["object_bytes"]==744 and elf[64:150]==reg,"register object")
    require(sha256((root/"register/choose.plan").read_bytes()).hexdigest()==current["declaration_sha256"]
            and sha256(plan).hexdigest()==current["plan_sha256"] and
            sha256(reg).hexdigest()==current["text_sha256"] and
            len(reg)==current["text_bytes"] and current["entry"]==0,"register text custody")
    short = bytes.fromhex(json.loads((root/"compact/object.json").read_bytes())["object_hex"])
    need = record["hia"]["short"]
    require(sha256((root/"compact/build.json").read_bytes()).hexdigest()==need["build_sha256"] and
            sha256(short).hexdigest()==need["object_sha256"] and len(short)==need["object_bytes"] and
            sha256(short[64:64+792]).hexdigest()==need["text_sha256"] and need["entry"]==693,"B3 text custody")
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
    print(json.dumps({"status":"REVIEWED","batches":256,"timed_calls":256*4096*512,
                      "position_count":8,"pair_order_count":16,"adjacency_count":8,
                      "reference_instructions":count,"native_calls_in_review":0},sort_keys=True))


if __name__=="__main__":
    main()
