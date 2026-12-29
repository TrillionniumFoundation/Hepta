"""Offline consistency check. Does not contact a device, execute tool images, or require an emulator."""
from __future__ import annotations

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import replay
from replay import checked, need, pin

USB = "63036a1ad27959824dc38751b21094e8f3cd969101a1b9d2a6149cd6ab0a7990"
COMPACT = "adff1a7cf183d1c7e96c25fbd492c573992461fed7d1ed19f8458554d1480804"
LINEAR = "e0946ef63d7af96bbbcaf13e5f84e97ad07917dc3667b58b21e3d80fc2a779fc"


def verify():
    docs = {}
    for name,digest in (("usb",USB),("qemu",replay.QEMU_TRIAL),("readiness",replay.READY)):
        raw = checked(HERE/(name+".json"),digest)
        need(not any(s in raw for s in (b"/tmp/",b"/home/",b"/Users/",b"/data/local/",
                  b"binding_sha256",b"transport_id",b"serial",b"fingerprint",b"boot_id")),"redaction")
        docs[name] = json.loads(raw)
        need(docs[name]["status"]=="PASS","successful observation")
    usb,other = docs["usb"],docs["qemu"]
    checked(HERE/"replay.py",usb["driver"])
    checked(HERE/"readiness.py",replay.DRIVER)
    need(usb["device_execution"] and not other["device_execution"] and usb["emulator"] is None
         and other["emulator"]==replay.QEMU and usb["readiness"]==replay.READY
         and usb["qemu_observation"]==replay.QEMU_TRIAL,"execution binding")
    need(usb["manifests"]==other["manifests"]==replay.MANIFESTS and usb["calls"]==other["calls"]==26,
         "fixed inventories")
    for report in (usb,other):
        need(not any(report[k] for k in ("service_changed","android_app_installed","production_qualified",
                                         "x86_executed_on_device")),"scope")
    count = 0
    for group,num,dirs in (("compact",19,14),("linear",7,5)):
        here = usb["groups"][group]
        there = other["groups"][group]
        rows = here["calls"]
        need(rows==there["calls"] and len(rows)==num and all(not row["status"] for row in rows),
             "identical requests, products, digests and statuses")
        need(len(here["sessions"])==len(there["sessions"])==dirs,"sessions")
        pos = 0
        for session,reference in zip(here["sessions"],there["sessions"]):
            n = reference["invocations"]
            expected = dict(reference,sha256_checks=2*n,cleanup_confirmed=True,pin_rechecked=True,
                            api=36,abi="arm64-v8a",usb=True)
            need(session==expected and session["first_call"]==pos and n>0 and
                 all(r["executable"]==session["tool"] for r in rows[pos:pos+n]),"session records")
            count += session["sha256_checks"]
            pos += n
        need(pos==num,"all calls bound to a session")
    expected = "".join("a OK "+r["executable"]+" -> "+r["result"]+"\n" for r in usb["groups"]["compact"]["calls"])
    compact = checked(HERE/"compact.txt",COMPACT).decode("ascii").splitlines(keepends=True)
    need(expected=="".join(line for line in compact if line.startswith("a OK ")),"exact ARM sequence")
    checked(HERE/"linear.txt",LINEAR)
    need(count==52,"on-device acceptance and cleanup checks")
    return dict(status="PASS",compact=19,linear=7,temporary_directories_removed=19,hash_checks=count)


if __name__=="__main__":
    print(json.dumps(verify(),sort_keys=True))
