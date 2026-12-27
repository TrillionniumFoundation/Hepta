"""Offline process-to-process playback of four signed Android object-review packets.

Neither peer discovers devices. The historical clock is only for this fixed
transcript. The receiver chooses the actions and platform independently.
"""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import delivery as d

# Each line is one opaque canonical document. The third review additionally
# requires its own rollback permit, sent separately before that packet.
OPERATIONS = ("activate","activate","rollback","activate")
FIXTURE_CLOCK = 1798286400


def send(pin):
    import development as dev
    _, all_packets, permit = dev.load_signed(pin)
    packets = all_packets[d.ANDROID]
    for message in (packets[1],packets[2],permit,packets[1],packets[3]):
        sys.stdout.buffer.write(message+b"\n")


def read():
    raw = sys.stdin.buffer.readline(d.MAX_PACKET+2)
    d.require(raw.endswith(b"\n") and len(raw) <= d.MAX_PACKET+1, "framing")
    return raw[:-1]


def receive(pin):
    # Out-of-band root and local platform: neither value is read from the pipe.
    root = (Path(__file__).resolve().parent/"root.json").read_bytes()
    device = dict(os="android",cpu="aarch64",abi="arm64-v8a",bits=64,endian="little",
                  format="ELF64",os_major=None)
    db = sqlite3.connect(":memory:")
    try:
        client = d.Receiver(db,root,pin,device,provision=True,clock=lambda:FIXTURE_CLOCK)
        history = []
        for action in OPERATIONS:
            cursor = client.verify_current().cursor()
            permit = read() if action == "rollback" else None
            item = client.review(cursor,action,read(),permit)
            d.require(item == client.verify_current(), "readback")
            history.append(dict(action=action,**item.summary()))
        d.require(not sys.stdin.buffer.read(1),"trailing")
        return dict(target=client.target,fixture_clock=FIXTURE_CLOCK,sequence=history,
                    executed=False,network=False,system_install=False)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["send","receive"])
    parser.add_argument("--root-sha256",required=True)
    args = parser.parse_args()
    try:
        if args.command == "send":
            send(args.root_sha256)
            sys.stdout.buffer.flush()
        else:
            print(json.dumps(receive(args.root_sha256),sort_keys=True,indent=2))
    except BrokenPipeError:
        os._exit(2)
    except d.Refused as exc:
        print(json.dumps(dict(refusal=str(exc),executed=False)), file=sys.stderr)
        sys.exit(2)
