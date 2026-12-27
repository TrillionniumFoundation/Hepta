"""Exercise the offline receiver. Clock, profiles, packet transport and operators are simulated."""
from base64 import b64encode
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import delivery as d
import development as dev

PROFILES = [
    ("linux","x86_64","sysv-amd64-gnu","ELF64",None,"x86_64-unknown-linux-gnu"),
    ("linux","aarch64","aapcs64-gnu","ELF64",None,"aarch64-unknown-linux-gnu"),
    ("android","aarch64","arm64-v8a","ELF64",None,d.ANDROID),
    ("macos","aarch64","apple-arm64","MACHO64",13,"arm64-apple-macos13"),
    ("ios-device","aarch64","apple-arm64","MACHO64",16,"arm64-apple-ios16"),
    ("windows","x86_64","ms-x64","COFF",None,"x86_64-pc-windows-msvc"),
]
DEVICES = {target: dict(os=name, cpu=cpu, abi=abi, format=fmt, os_major=version, bits=64, endian="little")
           for name,cpu,abi,fmt,version,target in PROFILES}
ANDROID = DEVICES[d.ANDROID]
NOW = dev.NOW
negative = {}


def no_network(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.exec","os.system","os.posix_spawn"):
        raise RuntimeError("no transport, shell or external tool allowed")


def reject(label, code, function, *args, **kwargs):
    try:
        function(*args,**kwargs)
    except d.Refused as exc:
        assert str(exc) == code, (label,str(exc),code)
        assert label not in negative
        negative[label] = code
        return
    raise AssertionError("unexpected admission: "+label)


def signed_controls():
    """Bad inputs include *validly signed* unauthorized contents from disposable development keys."""
    root, private = dev.keys()
    trust = d.Trust(root,d.sha(root))
    pinned = d.assets()
    target = d.ANDROID
    data = d.members(pinned,target,1)
    raw = d.pack(data)
    body = d.claims(target,1,data,raw,NOW-10,NOW+60)

    def accept(packet, at=NOW):
        return d.receive(pinned,trust,target,packet,at)

    def issue(body, payload=raw):
        return dev.packet(dev.sign(private,"release",body),payload)

    packet = issue(body)
    assert accept(packet).raw == raw
    reject("expired release at boundary","release_time",accept,packet,NOW+60)
    reject("future release","release_time",accept,packet,NOW-11)
    reject("expired root","root_time",accept,packet,NOW+3*86400)
    reject("untrusted root pin","root_pin",d.Trust,root,"0"*64)
    aliased = d.parse(root)
    aliased["roles"]["rollback"] = aliased["roles"]["release"]
    wrong = d.wire(aliased)
    reject("same key both roles","role_separation",d.Trust,wrong,d.sha(wrong))
    reject("delegation mismatch","signature",accept,
           dev.packet(dev.sign({"release":private["rollback"]},"release",body),raw))
    reject("rollback signer as publisher","role",accept,dev.packet(dev.sign(private,"rollback",body),raw))
    reject("untrusted channel","scope",accept,issue(dict(body,channel="test")))
    reject("unapproved version","version",accept,issue(dict(body,version=4)))
    reject("boolean as version","number",accept,issue(dict(body,version=True)))
    reject("long validity","release_time",accept,issue(dict(body,expires=NOW+86400)))
    reject("signed stale platform","file_inventory",accept,issue(dict(body,platform=d.platform("arm64-apple-ios16"))))
    reject("signed missing file","file_inventory",accept,issue(dict(body,files=body["files"][:-1])))
    reject("execution authority","file_inventory",accept,issue(dict(body,execute=True)))
    reject("self supplied anchor","fields",accept,d.wire(dict(d.parse(packet), root=d.parse(root))))
    reject("duplicate JSON keys","noncanonical",accept,b'{"signed":0,'+packet[1:])
    reject("overlong packet","size",accept,b"x"*(d.MAX_PACKET+1))
    reject("bad base64","encoding",accept,d.wire(dict(d.parse(packet),package="!")))
    reject("unsigned package change","package_digest",accept,
           d.wire(dict(d.parse(packet),package=b64encode(raw[:-1]).decode())))
    reject("unsigned metadata change","signature",accept,
           dev.packet(dict(d.parse(packet)["signed"],body=dict(body,version=2)),raw))
    for name,changed in [
            ("extra file",dict(data,extra=b"")),
            ("edited source",dict(data,**{"source.hepta":data["source.hepta"]+b"\n"})),
            ("foreign object under same name",dict(data,**{target+".o":pinned["objects"]["aarch64-unknown-linux-gnu"]})),
            ("omitted object",{k:v for k,v in data.items() if not k.endswith(".o")})]:
        modified = d.pack(changed)
        altered = d.claims(target,1,changed,modified,NOW-10,NOW+60)
        reject("signed "+name,"package_bytes",accept,issue(altered,modified))
    executable = bytearray(raw)
    executable[32:40] = (0o500).to_bytes(8,"little")
    for label,changed in [("trailing",raw+b"x"),("truncated",raw[:-1]),
                          ("executable",bytes(executable)),("path",raw[:48]+b"../"+raw[51:])]:
        reject("signed "+label,"package_bytes",accept,
               issue(dict(body,package_sha256=d.sha(changed),package_bytes=len(changed)),changed))

    # A fresh permit cannot override the target packet's expiry. Correct package
    # and permit signatures are both required at the recipient's clock.
    one = d.advance(trust,pinned,target,d.State(),"activate",packet,None,NOW)
    p2 = dev.sign_package(private,pinned,target,2)
    two = d.advance(trust,pinned,target,one,"activate",p2,None,NOW)
    permit = d.permission(target,two,one.current,NOW,NOW+120)
    def auth(body):
        return d.wire(dev.sign(private,"rollback",body))
    def rollback(grant, at=NOW):
        return d.advance(trust,pinned,target,two,"rollback",packet,grant,at)
    reject("expired rollback payload","release_time",rollback,auth(permit),NOW+61)
    reject("expired permit","rollback_time",rollback,auth(dict(permit,expires=NOW+10)),NOW+10)
    reject("future permit","rollback_time",rollback,auth(dict(permit,issued=NOW+1)))
    reject("long lived permit","rollback_time",rollback,auth(dict(permit,expires=NOW+301)))
    reject("publisher as recovery signer","role",rollback,d.wire(dev.sign(private,"release",permit)))
    reject("forged recovery signer","signature",rollback,
           d.wire(dev.sign({"rollback":private["release"]},"rollback",permit)))
    for field,changed in [("from_sha256","f"*64),("to_sha256","a"*64),("expected_sequence",1),
                          ("target","aarch64-unknown-linux-gnu"),("to_version",True)]:
        reject("permit "+field,"permit_subject",rollback,auth(dict(permit,**{field:changed})))
    assert rollback(auth(permit)).current == one.current


def targets(root,pin,packets):
    inventory = {}
    for target,profile in DEVICES.items():
        db = sqlite3.connect(":memory:")
        receiver = d.Receiver(db,root,pin,profile,provision=True,clock=lambda:NOW)
        assert receiver.target == target
        result = receiver.review((0,None),"activate",packets[target][2])
        assert result == receiver.verify_current()
        inventory[target] = dict(profile=profile, object_sha256=d.sha(receiver.pinned["objects"][target]),
                                 package_sha256=result.current.digest, package_bytes=len(result.current.raw))
        for wrong in set(DEVICES) - {target}:
            reject(target+" rejects "+wrong,"target",receiver.review,result.cursor(),"activate",packets[wrong][2])
        assert result == receiver.verify_current()
        db.close()
    for field,new in [("cpu","arm"),("abi","aapcs64-gnu"),("endian","big"),("bits",32),("format","COFF")]:
        reject("local "+field,"platform",d.choose,dict(ANDROID,**{field:new}))
    ios = DEVICES["arm64-apple-ios16"]
    reject("simulator","platform",d.choose,dict(ios,os="ios-simulator"))
    reject("old iOS","os_version",d.choose,dict(ios,os_major=15))
    reject("unknown Apple system version","os_version",d.choose,dict(ios,os_major=None))
    reject("old macOS","os_version",d.choose,dict(DEVICES["arm64-apple-macos13"],os_major=12))
    return inventory


def transitions(root,pin,packets,permit):
    p1,p2,p3 = [packets[d.ANDROID][i] for i in (1,2,3)]
    steps = []
    clock = [NOW]

    with tempfile.TemporaryDirectory(prefix="hia-delivery-") as work:
        db_path = Path(work)/"review.sqlite"

        def open_store(first=False):
            mode = "rwc" if first else "rw"
            db = sqlite3.connect(db_path.as_uri()+"?mode="+mode,uri=True)
            return d.Receiver(db,root,pin,ANDROID,provision=first,clock=lambda:clock[0])

        def crash(phase,cursor,packet):
            # No shell or external executable. Hard exit of a child with a
            # separate connection tests DB recovery, not physical power loss.
            child = os.fork()
            if child == 0:
                try:
                    worker = open_store()
                    if phase == "uncommitted":
                        worker.db.create_function("interrupt_transaction",0,lambda:os._exit(70))
                        worker.db.execute("CREATE TEMP TRIGGER interrupt BEFORE UPDATE OF count ON anchor "
                                          "BEGIN SELECT interrupt_transaction(); END")
                    worker.review(cursor,"activate",packet)
                    os._exit(71)
                except BaseException:
                    os._exit(99)
            status = os.waitpid(child,0)[1]
            assert os.waitstatus_to_exitcode(status) == (70 if phase=="uncommitted" else 71)

        r = open_store(True)
        one = r.review((0,None),"activate",p1)
        steps.append(dict(action="activate",**one.summary()))
        reject("no previous release","previous_only",r.review,one.cursor(),"rollback",p1,permit)
        r.db.close()
        crash("uncommitted",one.cursor(),p2)
        r = open_store()
        assert r.verify_current() == one
        r.db.close()
        crash("committed",one.cursor(),p2)
        r = open_store()
        two = r.verify_current()
        assert two.sequence == 2 and two.current.version == 2
        steps.append(dict(action="activate",**two.summary()))
        reject("stale cursor after lost response","stale_cursor",r.review,one.cursor(),"activate",p2)
        reject("wrong expected hash","stale_cursor",r.review,(2,"0"*64),"activate",p3)
        reject("implicit downgrade","version_floor",r.review,two.cursor(),"activate",p1)
        reject("replayed version","version_floor",r.review,two.cursor(),"activate",p2)
        reject("rollback needs permit","permit_required",r.review,two.cursor(),"rollback",p1)
        reject("permit outside rollback","unexpected_permit",r.review,two.cursor(),"activate",p3,permit)
        reject("not previous","previous_only",r.review,two.cursor(),"rollback",p3,permit)
        # Check expiry and a subsequent clock rewind on a separate copied history.
        clone = sqlite3.connect(":memory:")
        r.db.backup(clone)
        future = [NOW+250]
        branch = d.Receiver(clone,root,pin,ANDROID,clock=lambda:future[0])
        reject("stale rollback","rollback_time",branch.review,two.cursor(),"rollback",p1,permit)
        future[0] = NOW+1
        reject("expired permit after clock rewind","clock_backwards",branch.review,
               two.cursor(),"rollback",p1,permit)
        future[0] = NOW+251
        assert branch.verify_current() == two
        clone.close()
        clock[0] = NOW+1
        rolled = r.review(two.cursor(),"rollback",p1,permit)
        assert rolled.current == one.current and rolled.highest == 2 and rolled.sequence == 3
        steps.append(dict(action="rollback",**rolled.summary()))
        r.db.close()
        r = open_store()
        assert r.verify_current() == rolled
        reject("reused rollback permission","previous_only",r.review,rolled.cursor(),"rollback",p1,permit)
        reject("rollback preserves watermark","version_floor",r.review,rolled.cursor(),"activate",p2)
        clock[0] = NOW
        reject("clock regressed","clock_backwards",r.review,rolled.cursor(),"activate",p3)
        clock[0] = NOW+2
        current = r.review(rolled.cursor(),"activate",p3)
        assert current.sequence == 4 and current.highest == current.current.version == 3
        steps.append(dict(action="activate",**current.summary()))
        reject("old release still rejected","version_floor",r.review,current.cursor(),"activate",p1)
        reject("grant from different state","permit_subject",r.review,current.cursor(),"rollback",p1,permit)
        reject("store bound to target","store_identity",d.Receiver,r.db,root,pin,DEVICES["arm64-apple-ios16"])
        # Corruption is tested on isolated in-memory snapshots. The original remains available.
        for label,sql,code in [
            ("missing history","DELETE FROM events WHERE seq=4","store_count"),
            ("gap in history","DELETE FROM events WHERE seq=2","store_sequence"),
            ("damaged selection","UPDATE events SET selection=zeroblob(192) WHERE seq=1","store_selection"),
            ("damaged stored packet","UPDATE events SET packet=x'00' WHERE seq=2","json")]:
            copy = sqlite3.connect(":memory:")
            r.db.backup(copy)
            copy.execute(sql)
            copy.commit()
            reject(label,code,d.Receiver,copy,root,pin,ANDROID)
            copy.close()
        assert current == r.verify_current()
        clock[0] = NOW+3600
        reject("expired current cannot verify","release_time",r.verify_current)
        r.db.close()
        r = open_store()
        clock[0] = NOW+3
        reject("rewound clock after restart","clock_backwards",r.verify_current)
        r.db.close()
    return steps


def main(pin):
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    sys.addaudithook(no_network)
    root,packets,grant = dev.load_signed(pin)
    inventory = targets(root,pin,packets)
    steps = transitions(root,pin,packets,grant)
    signed_controls()
    return dict(schema="hia-weighted-offline-review-test.v1", trusted_root_sha256=pin,
                statements_sha256=d.sha((Path(__file__).parent/"statements.json").read_bytes()),
                clock_epoch=NOW, six_json_sha256=d.SIX, five_zip_sha256=d.ZIP,
                source_sha256=d.SOURCE, core_sha256=d.CORE, targets=inventory, sequence=steps,
                interruption={"before_commit":"v1 retained", "lost_response_after_commit":"v2 recovered"},
                negative_count=len(negative), negative=negative, machine_code_changed=False,
                network=False, hardware_attestation=False, payload_executed=False, system_install=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root-sha256",required=True)
    args = parser.parse_args()
    print(json.dumps(main(args.root_sha256),indent=2,sort_keys=True))
