"""Read back pinned unsigned packages and check real host-control receipts offline."""
import argparse
import json
import plistlib
from pathlib import Path
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE, collect, inputs, need, sha, verify
from build import APP, ENTRY, PACKAGE, check_dex


def reject_controls(sample):
    x = json.loads(sample)
    alterations = []
    for k,v in (("target","unknown"),("challenge","0000000000000000"),("schema","bad"),
                ("source","0"*64),("arm64","0"*64),("abi",[2,3]),("cases",x["cases"][1:]),
                ("extra",1),("abi",[2.0,4])):
        alterations.append(json.dumps({**x,k:v}).encode())
    for j in (0,-1):
        cases=x["cases"].copy()
        val=cases[-1]
        at = j%len(val)
        cases[-1]=val[:at]+("0" if val[at]!="0" else "1")+val[at+1:]
        alterations.append(json.dumps(dict(x,cases=cases)).encode())
    alterations.extend((b"{",b"X"*2049,b'{"schema":"hia.app.v1",'+sample[1:]))
    for raw in alterations:
        try:
            collect.parse(raw,collect.CODES[0])
        except ValueError:
            continue
        raise ValueError("unexpectedly accepted a changed receipt")
    return len(alterations)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--packet",type=Path,required=True)
    p.add_argument("--packages",type=Path,required=True)
    p.add_argument("--controls",type=Path,required=True)
    opts=p.parse_args()
    _,body=inputs(opts.packet)
    record=json.loads((HERE/"mobile.json").read_bytes())
    apk=opts.packages/(APP+"-unsigned.apk")
    iphone=opts.packages/(APP+"-unsigned.app.zip")
    need(sha(apk.read_bytes())==record["android"]["apk_sha256"], "unexpected APK")
    need(sha(iphone.read_bytes())==record["ios"]["archive_sha256"], "unexpected app archive")
    with zipfile.ZipFile(apk) as z:
        dex=z.read("classes.dex")
        check_dex(dex)
        need(sha(dex)==record["android"]["dex_sha256"],"DEX identity")
        so=z.read("lib/arm64-v8a/libhia_example.so")
        need(sha(so)==record["android"]["so_sha256"],"shared library identity")
        syms,_,info=verify.android_elf.parse(so,["mix_bytes","hia_probe",ENTRY],shared=True)
        need(info["api"]==24 and syms["mix_bytes"]==body,"APK HIA text")
    with zipfile.ZipFile(iphone) as z:
        plist=plistlib.loads(z.read(APP+".app/Info.plist"))
        need(plist["CFBundleExecutable"]==APP and plist["CFBundleIdentifier"]==PACKAGE,"bundle")
        macho=z.read(APP+".app/"+APP)
        symbols,details=verify.inspect(macho,"iphoneos",2)
        need(sha(macho)==record["ios"]["sha256"] and "_main" in symbols and
             symbols["_mix_bytes"].startswith(body) and not details["has_signature_command"],
             "unsigned iPhoneOS HIA check")
    compared = {}
    for target in ("macos-arm64","qemu-arm64","linux-x64","linux-jni"):
        p=opts.packages if target=="macos-arm64" else opts.controls
        data=(p/(target+".json")).read_bytes()
        need(collect.parse(data,collect.CODES[0])==target,"unexpected test host")
        compared[target]=sha(data)
    print(json.dumps(dict(apk_bytes=apk.stat().st_size,app_zip_bytes=iphone.stat().st_size,
                          arm64_text=sha(body),controls=compared,challenge=collect.CODES[0],
                          rejected_receipts=reject_controls(data),phone_receipts=0),
                     sort_keys=True,indent=2))


if __name__=="__main__":
    main()
