"""Verify existing public signatures against rebuilt bytes. No signing or object execution."""
from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
HEAD = "3a3ccca949ca6e4bf3a42240af62d63968a984bb"
DELIVERY = "cdcbb85ad90617a40121e868e771b7a3eb9b654d901dba130e7849fdd2dc4d60"
UPGRADE = "ce1ce0fd60842525b96de37e36fd506130d8da7448a9a50da5023d2359cd9465"
assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
sys.pycache_prefix = os.devnull
folder = HERE.parent/"device-loopback"
assert sha256((folder/"worker.py").read_bytes()).hexdigest() == (
    "ed505dda2c389cfca6dd9242c838ec471650ce43f98c9cfc81ee092953522bc0")
sys.path.insert(0,str(folder))
import worker as w
from worker import u,d

sys.addaudithook(w.no_network)
failures = {}


def rejects(label,reason,fn,*args):
    try:
        fn(*args)
    except d.Refused as exc:
        assert str(exc)==reason,(label,str(exc))
        failures[label]=reason
    else:
        raise AssertionError(label)


def decode(row):
    decode64 = lambda text:b64decode(text,validate=True)
    return dict(source=decode64(row["source"]),core=decode64(row["core"]),
                objects={k:decode64(v) for k,v in row["objects"].items()})


def main(rows):
    artifacts = [decode(row) for row in rows]
    data = artifacts[0]
    root,packets,_ = u.dev.load_signed(DELIVERY)
    trust = d.Trust(root,DELIVERY)
    assert set(packets)==set(d.PLATFORMS)
    assert set(data["objects"]) - set(packets) == {"arm64-apple-ios16-simulator"}
    first = {}
    for t in packets:
        packet = packets[t][2]
        accepted = d.receive(data,trust,t,packet,u.NOW)
        # Validate the exact published package again, using the rebuilt code bytes.
        assert accepted.raw == d.pack(d.members(data,t,2))
        first[t] = accepted.digest
    win = "x86_64-pc-windows-msvc"
    signed = d.parse(packets[win][2])["signed"]
    renamed = d.members(data,win,2)
    renamed[win+".obj"] = renamed.pop(win+".o")
    rejects("rename_windows_member_in_signed_envelope","package_digest",d.receive,
            data,trust,win,u.dev.packet(signed,d.pack(renamed)),u.NOW)
    rejects("expired_test_release","release_time",d.receive,data,trust,win,packets[win][2],u.NOW+3600)
    rejects("simulator_is_not_device","platform",d.choose,dict(w.PROFILES[w.IOS],os="ios-simulator"))

    owner,proofs = w.evidence(UPGRADE)
    raw = (w.UPGRADE/"public.json").read_bytes()
    assert d.sha(raw)==w.PUBLIC
    public = d.parse(raw)
    rejects("wrong_trust_root","root_pin",d.Trust,d.wire(public["root"]),DELIVERY)
    mobile = {}
    assert set(public["records"])==set(u.TARGETS)
    for t,row in public["records"].items():
        state = d.State()
        ledger = []
        for v,new in enumerate(artifacts,1):
            packet = row["packets"][str(v)]
            item,old = u.authenticate(owner,t,v,packet,u.NOW)
            assert new["source"]==old["source.hepta"] and new["core"]==old["program.core.hepta"]
            assert new["objects"][t]==old[t+".o"]
            metadata = d.parse(old["release.json"])
            assert metadata["hepta"]==u.OWNER!=HEAD
            # Changing only provenance invalidates the historical signature binding.
            rewritten = dict(old)
            rewritten["release.json"] = d.wire(dict(metadata,hepta=HEAD))
            forged = d.parse(u.dev.packet(packet["signed"],d.pack(rewritten)))
            rejects(t+" relabel v"+str(v),"package_digest",u.authenticate,owner,t,v,forged,u.NOW)
            proof = proofs[t][str(v)]
            if v == 3:
                rejects(t+" signed arithmetic control","baseline_equivalence",
                        u.proof_gate,t,item,old,proof)
            else:
                state = u.select(owner,t,state,state.cursor(),"activate",v,packet,proof)
                ledger.append(state.current.digest)
        state = u.select(owner,t,state,state.cursor(),"rollback",1,row["packets"]["1"],
                         proofs[t]["1"],row["permit"])
        assert state.current.digest==ledger[0] and state.highest==2
        mobile[t] = dict(original_signed_order=ledger+[state.current.digest],
                         all_three_payloads_match=True,old_owner=u.OWNER)
    offer = w.profile("android-a",1,u.NOW)
    offer["state"] = d.State().summary()
    w.check_offer(offer,"android-a",1,u.NOW)
    offer["tools"] = dict(w.TOOLS,hepta=HEAD)
    rejects("new_checkout_not_authorized_by_old_worker","tools",w.check_offer,offer,"android-a",1,u.NOW)
    return dict(source_commit=HEAD,existing_delivery_v2_sha256=first,existing_mobile=mobile,
                delivery_pin=DELIVERY,upgrade_pin=UPGRADE,fixture_clock=u.NOW,rejected=failures,
                zip_signature=False,new_owner_authorized=False,execution=False,network=False)


if __name__=="__main__":
    print(json.dumps(main(d.parse(sys.stdin.buffer.read(32769))),sort_keys=True))
