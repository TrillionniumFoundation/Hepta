"""Check HIA app receipts offline. This is a deterministic test, not device attestation."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import secrets

SOURCE = "1316c9201a3c969807da6b391a6b44be4cffe11e41eb4255d8f9504c49bd9dad"
ARM64 = "ae24afb44749ff269372e15b0c9ad31042d7cc502488c10e7bfb9b03525dd83a"
PACKET = "35665aedd33d4961abfcf05136bf1aca48d21693869b02f1692fba70e1c90dac"
TARGETS = ("macos-arm64","linux-x64","linux-jni","qemu-arm64","android-arm64","ios-arm64")
CODES = ("0123456789abcdef","0000000000000000","ffffffffffffffff","4ad38eb2019f7c65")


def need(test, message):
    if not test:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reference(challenge):
    need(re.fullmatch("[0-9a-f]{16}", challenge), "expected 16 lowercase hex digits")
    key = bytes.fromhex(challenge)
    cases = []
    for c,(n,m) in enumerate(((0,0),(1,1),(3,6),(8,3),(16,16),(35,31),(256,257))):
        mask = key[(c+2)%8]
        seed = (0xffffffe0 + key[(c+4)%8]) % 2**32
        src = bytes((key[(i+c)%8]+197*i+c)%256 for i in range(n))
        dst = bytearray((key[(i+1)%8]^i^c)%256 for i in range(m))
        for i in range(min(n,m)):
            dst[i] = (dst[i]+(src[i]^mask))%256
        total = (seed+sum(dst[:n]))%2**32
        cases.append(f"{total:08x}:"+dst.hex())
    return dict(schema="hia.app.v1", source=SOURCE, arm64=ARM64, challenge=challenge,
                cases=cases, abi=[2,4])


def unique(pairs):
    d = dict(pairs)
    need(len(d)==len(pairs),"duplicate key")
    return d


def parse(raw, challenge):
    need(1<=len(raw)<=2048,"receipt extent")
    row = json.loads(raw.decode("ascii"),object_pairs_hook=unique)
    need(type(row) is dict and row.get("target") in TARGETS,"unknown target")
    target = row.pop("target")
    need(json.dumps(row,sort_keys=True)==json.dumps(reference(challenge),sort_keys=True),
         "receipt disagrees with challenge, source, bytes or ABI result")
    return target


def check_batch(data, target):
    lines = data.splitlines()
    need(len(lines)==len(CODES),"host smoke-test count")
    for line,c in zip(lines,CODES):
        need(parse(line,c)==target,"unexpected test host")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--new",action="store_true",help="print a fresh local test code")
    modes.add_argument("--challenge")
    p.add_argument("--require",action="append",choices=TARGETS,default=[])
    p.add_argument("files", nargs="*", type=Path)
    opts = p.parse_args()
    if opts.new:
        need(not opts.files and not opts.require,"no files expected when generating a code")
        print(secrets.token_hex(8))
        return
    need(1<=len(opts.files)<=len(TARGETS),"supply one receipt per claimed target")
    seen = set()
    for path in opts.files:
        with path.open("rb") as f:
            target = parse(f.read(2049), opts.challenge)
        need(target not in seen, "duplicate target")
        seen.add(target)
    need(set(opts.require)<=seen,"required target missing")
    print(json.dumps(dict(challenge=opts.challenge,self_reported_targets=sorted(seen),matching=True,
                          calls_per_receipt=9,device_authenticated=False),sort_keys=True))


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,TypeError,RecursionError) as exc:
        raise SystemExit(str(exc))
