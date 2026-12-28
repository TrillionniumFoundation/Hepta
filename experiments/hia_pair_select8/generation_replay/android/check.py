"""Cross-check the independent Android results against complete M3 output rows."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
M3 = HERE.parents[2]/"hia_worker_chain_replay"/"worker_db96470"/"pairs.json"
PINS = {
    "arm": ("arm256.bin",256,"aarch64","36",True,
            "7e49008860dc0e26f24bfd80b482763d89efb6ec8a86ff2c9c32344f1abd691e"),
    "x86": ("x86.bin",4096,"x86_64","37",False,
            "0d1d5b6f2d7d6003356079458a963c72d17ef61b376f4b578b4f2e6d23176946")}


def need(flag):
    if not flag:
        raise ValueError("inconsistent M3 device evidence")


def digest(raw):
    return sha256(raw).hexdigest()


def check(devices,m3,originals=None):
    prev = json.loads((HERE.parent/"m3.json").read_bytes())
    need(m3["status"] == "PASS" and m3["commit"] == "db96470bc69b6f1120a0f63c9037e58792eb025b")
    need(m3["driver_sha256"] == digest((HERE.parent/"m3_replay.py").read_bytes()))
    need(m3["cold_sha256"] == json.loads((HERE.parent/"cold-cli.json").read_bytes())["cold_sha256"])
    need(set(devices) == set(PINS))
    for target,(file,size,arch,api,usb,pin) in PINS.items():
        row = devices[target]
        need(row["arch"] == arch and row["ro.build.version.sdk"] == api and row["usb_reported"] is usb)
        need(row["single_ready"] is row["verified_before_and_after"] is row["temp_removed"] is True)
        need(row["runs"] == 2 and row["bytes_sha256"] == pin and row["unique_images"] == 192)
        rows = m3["execution"][target]
        need(rows == prev["execution"][target] and len(rows) == len({r[-2] for r in rows}) == 192)
        expected = [r[-1] for r in rows]
        need(Counter(expected) == {64:96,65:96} and row["observed_exits"] == [expected,expected])
        if originals:
            data = (originals/file).read_bytes()
            need(len(data) == size*192 and digest(data) == pin)
            for i,r in enumerate(rows):
                need(digest(data[size*i:size*(i+1)]) == r[-2])
    need(devices["arm"]["observed_exits"] == devices["x86"]["observed_exits"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--originals",type=Path)
    args = p.parse_args()
    devices = json.loads((HERE/"devices.json").read_bytes())
    m3 = json.loads(M3.read_bytes())
    check(devices,m3,args.originals)
    controls = 0
    for t in PINS:
        for k,v in [("runs",1),("unique_images",191),("temp_removed",False),
                    ("verified_before_and_after",False),("bytes_sha256","0"*64),
                    ("arch","other"),("observed_exits",None)]:
            altered = deepcopy(devices)
            if v is None:
                altered[t][k][1][0] ^= 1
            else:
                altered[t][k] = v
            try:
                check(altered,m3)
            except ValueError:
                controls += 1
            else:
                raise AssertionError("altered observation accepted")
    print(json.dumps(dict(recorded_runs=4,recorded_exits=768,checked_unique_images=384 if args.originals else 0,
                          refusals=controls,status="PASS",executed_by_checker=False),sort_keys=True))


if __name__ == "__main__":
    main()
