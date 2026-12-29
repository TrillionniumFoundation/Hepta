"""Confirm the original tool and USB binding. No push, app, installation or selection."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

PRIOR = "6259c9f342fe2a682f89e97166d16bd94a6fb6a890e95dcf7de503097a529cb5"
TOOLS = {"adb":"05a1a4435e436230931acd8737fd68f31542d652731d3ca8c464cab7a42be226",
         "clang":"7c19dc665abb898a09fe5976c44f7691d7c137534dd5fcf6a76dfaab334c90c8",
         "linker":"ce0c705ade118b0de51c877112f08b312341a0e4127c057b77302748c7ce424d"}


def pin(data):
    return sha256(data).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def checked(path,digest):
    need(path.is_file() and not path.is_symlink() and path.stat().st_uid==os.getuid(),"private_file")
    raw = path.read_bytes()
    need(pin(raw)==digest,"private_digest")
    return json.loads(raw)


def check(manifest,prior):
    previous = checked(prior,PRIOR)
    data = checked(manifest,previous["tool_device_manifest_sha256"])
    need(previous["status"]=="PASS" and previous["device_cleanup_confirmed"],"previous_result")
    for name,digest in TOOLS.items():
        row = data[name]
        invocation = Path(row["invocation_path"])
        need(invocation.is_absolute() and invocation.is_file()
             and str(invocation.resolve(strict=True))==row["resolved_binary"]
             and pin(invocation.read_bytes())==row["sha256"]==digest,name+"_identity")
    adb = data["adb"]["invocation_path"]
    device = data["device"]
    transport = device["transport_id"]
    need(type(transport) is int and transport>0 and device["properties"]==dict(
         abi="arm64-v8a",api=36,usb=True,emulator_detected=False),"platform")
    def run(*arguments):
        need(subprocess.run(["/usr/bin/pgrep","-u",str(os.getuid()),"-x","adb"],
             capture_output=True,timeout=5).returncode==0,"server_absent")
        p = subprocess.run([adb,*arguments],stdin=subprocess.DEVNULL,capture_output=True,timeout=8)
        need(p.returncode==0 and not p.stderr,"adb_status")
        return p.stdout.decode().strip()
    rows = [x.split() for x in run("devices","-l").splitlines()[1:] if x.strip()]
    need(len(rows)==1 and "device" in rows[0] and f"transport_id:{transport}" in rows[0]
         and any(x.startswith("usb:") for x in rows[0]),"original_usb_transport")
    prefix = ("-t",str(transport))
    def shell(*args):
        return run(*prefix,"shell",*args)
    signature = (rows[0][0],shell("cat","/proc/sys/kernel/random/boot_id"),
                 shell("getprop","ro.build.fingerprint"))
    need(pin("\0".join(signature).encode())==device["binding_sha256"],"device_boot_build")
    need("shell_v2" in run(*prefix,"features").splitlines(),"shell_v2")
    need(shell("getprop","ro.product.cpu.abi")=="arm64-v8a"
         and shell("getprop","ro.build.version.sdk")=="36"
         and shell("getprop","ro.kernel.qemu")!="1","physical_arm64_api36")
    return dict(schema="hia.experimental.linear-usb-readiness.v1",status="PASS",prior_sha256=PRIOR,
                tools=TOOLS,existing_adb=True,previous_usb_transport=True,previous_boot_and_build=True,
                physical_android_api=36,abi="arm64-v8a",shell_v2=True,device_files_written=False,
                compiled=False,installed=False,production_qualified=False)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("prior",type=Path)
    args = parser.parse_args()
    try:
        info = check(args.manifest,args.prior)
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as exc:
        print(json.dumps(dict(status="BLOCKED",stage=str(exc) if type(exc) is ValueError else type(exc).__name__)))
        raise SystemExit(2)
    print(json.dumps(info,sort_keys=True,indent=2))
