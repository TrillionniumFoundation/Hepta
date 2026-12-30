"""Audit a regenerated packet and its SDK receipt without invoking native products."""
from base64 import b64decode, b64encode
import argparse
import json
from pathlib import Path
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare
import verify
from verify import need, sha

CORPUS = "9eb55690b3d46f62a704b3061460cfec748b53df1b649c7c1c8ebe0768cd35a1"
EDITED = "d1c634afb703f861850ded821209c5d37032f6f8e98cfa0932a8f89def69c01a"


def must_reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError("negative control was accepted")


def check_negative(wire, stamp, names, files):
    must_reject(verify.packet, wire, "f"*64)
    must_reject(verify.packet, b64encode(b64decode(wire)+b"extra"), stamp)
    name = names[0]
    must_reject(verify.inspect, files["macosx-"+name+".o"], "iphoneos", 1)
    must_reject(verify.inspect, files["iphoneos-"+name+".o"], "macosx", 1)
    verdict = verify.android_elf.parse
    must_reject(verdict, files["android-"+name+".o"], ["missing_symbol"])
    must_reject(verdict, files["macosx-"+name+".o"], [name])
    changed = dict(files)
    key = "iphoneos-"+name+".o"
    data = bytearray(files[key])
    code = verify.inspect(files[key], "iphoneos", 1)[0]["_"+name]
    data[data.index(code)] ^= 1
    changed[key] = bytes(data)
    must_reject(verify.input_code, changed, names)
    return 7


def check_edited(calls):
    src = json.loads((HERE/"masked.json").read_bytes())
    need(len(calls)==len(src), "edited input count")
    for row, (a, b, mask, seed) in zip(calls, src):
        data, out = bytes.fromhex(a), bytearray.fromhex(b)
        n = min(len(data), len(out))
        for i in range(n):
            out[i] ^= data[i] & (mask & 255)
        expected = dict(args=[mask,seed], bytes=[a,b,out.hex()],
                        value=(sum(out[:n])+seed) & 0xffffffff)
        need(expected == row, "masked_merge direct model disagreement")


def check(dest, receipt):
    wire = (dest/"packet.b64").read_bytes()
    linux = json.loads((dest/"prepared.json").read_bytes())
    sdk = json.loads(receipt.read_bytes())
    stamp = linux["packet_sha256"]
    need(stamp == sdk["input_sha256"] and stamp in (CORPUS, EDITED), "unrecognized frozen run")
    names, files, counts = verify.packet(wire, stamp)
    need(sha(files["caller.c"]) == sdk["caller_sha256"] and counts == sdk["checks"], "caller")
    n = len(names)
    bodies, _ = verify.input_code(files, names)
    for name in names:
        android = files["android-"+name+".o"]
        object_code = verify.android_elf.parse(android,[name])[0][name]
        need(object_code == bodies[name] and sha(object_code)==sdk["arm64_sha256"][name],
             "object text mismatch")
    packet = json.loads(zlib.decompress(b64decode(wire)))
    need([r["name"] for r in linux["programs"]] == list(names), "program order")
    for row, entry in zip(linux["programs"],packet["programs"]):
        calls = entry["calls"]
        need(row["cases_sha256"] == sha(prepare.encode(calls)), "case digest")
        need(len(calls)==row["returns"] and row["example"] in calls, "sample and count")
        need(entry["sources"] == [row["source_sha256"],row["second_sha256"]], "HIA identity")
        if stamp == EDITED:
            check_edited(calls)

    ncases = sum(c["vm"] for c in counts.values())
    abi = sum(len(c["descriptor"]) for c in counts.values())
    need((n,ncases,abi) == ((49,3098,79) if stamp == CORPUS else (1,4,5)), "frozen scope")
    need(linux["returning_cases"]==ncases and linux["object_builds"]==10*n, "build scope")
    need(sdk["macos"]["execution"] == dict(exit_code=0, all_calls=ncases+abi, vm_returns=ncases,
            abi_rejections=abi, stdout=f"passed {ncases+abi} calls"), "macOS execution receipt")
    for target in ("android","macos","ios"):
        obj = sdk[target]
        need(obj["unchanged_bodies"]==n and obj["cxx_header_check"], "SDK checks")
    need(sdk["android"]["api"]==24 and sdk["android"]["rejected_mutations"]==n+2,
         "Android identity or controls")
    for target, platform, major in (("macos",1,13), ("ios",2,16)):
        obj = sdk[target]
        need(obj["platform"]==platform and obj["min_os_major"]==major and
             obj["rejected_controls"]==n+1, "Apple identity or controls")
    need(sdk["android"]["execution"] is None and sdk["ios"]["execution"] is None and
         not sdk["device_run"] and not sdk["emulator_started"] and not sdk["deployed"], "mobile scope")
    controls = check_negative(wire, stamp, names, files)

    entries = []
    for row in linux["programs"]:
        entries.append({k:row[k] for k in ("name","profile","params","result","blocks","operations",
                         "returns","vm_only_traps","writes_changed","max_root_bytes","example",
                         "source_sha256","cases_sha256")})
    summary = dict(kit=linux["kit_sha256"], packet=stamp, profiles=linux["counts"],
                   vm_returns=ncases, abi_rejections=abi, object_builds=linux["object_builds"],
                   vm_only_traps=linux["vm_only_traps"], changed_outputs=linux["changed_outputs"],
                   local_negative_controls=controls, entries=entries, sdk_receipt=sha(receipt.read_bytes()))
    print(json.dumps(summary,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path)
    parser.add_argument("receipt", type=Path)
    options = parser.parse_args()
    check(options.prepared, options.receipt)
