"""Check first-launch and aggregate Apple device availability without identifiers or deployment."""
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile


def check():
    if platform.system()!="Darwin" or platform.machine()!="arm64":
        raise ValueError("Use Apple Silicon with Xcode installed")
    dev = "/Applications/Xcode.app/Contents/Developer"
    if not Path(dev).is_dir():
        raise ValueError("Missing developer tools")
    env = dict(os.environ,DEVELOPER_DIR=dev,LANG="C")
    os.umask(0o077)

    def run(*args):
        return subprocess.run(args,env=env,capture_output=True,timeout=30,stdin=subprocess.DEVNULL)

    first = run("/usr/bin/xcodebuild","-checkFirstLaunchStatus")
    sdk = run("/usr/bin/xcrun","-sdk","iphoneos","--show-sdk-version")
    version = sdk.stdout.decode().strip()
    if sdk.returncode or not all(s.isdecimal() for s in version.split(".")):
        raise ValueError("No iPhoneOS SDK version")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"inventory.json"
        proc = run("/usr/bin/xcrun","devicectl","list","devices","--json-output",str(path),"--timeout","15")
        if proc.returncode or not path.is_file():
            raise ValueError("No usable device listing")
        doc = json.loads(path.read_bytes())
        if doc["info"]["outcome"] not in ("success","succeeded"):
            raise ValueError("Device listing unsuccessful")
        items = [item for item in doc["result"]["devices"] if
                 item.get("hardwareProperties",{}).get("productType","").startswith("iPhone")]
        connected = [d["connectionProperties"].get("tunnelState")=="connected" for d in items]
        paired = [d["connectionProperties"].get("pairingState")=="paired" for d in items]
        ddi = [d["deviceProperties"].get("ddiServicesAvailable") is True for d in items]
        ready = sum(a and b and c for a,b,c in zip(connected,paired,ddi))
    if Path(tmp).exists():
        raise ValueError("Temporary directory remains")
    return dict(schema="hepta.hia.apple-device-check.v1",first_launch_status=first.returncode,
                sdk=version,records=len(items),paired=sum(paired),connected=sum(connected),
                ddi_available=sum(ddi),connected_and_paired_with_ddi=ready,clean=True)


if __name__=="__main__":
    print(json.dumps(check(),sort_keys=True,separators=(",",":")))
