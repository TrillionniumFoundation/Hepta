"""Offline joins for the exact weighted source across desktop, COFF and mobile evidence."""
import argparse
import base64
from collections import Counter
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
from types import ModuleType
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "hia_context_evidence"
if __package__ in ("",None):
    sys.path.insert(0,str(HERE))
    import expression as model
else:
    from . import expression as model

require = model.require
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
D,I,S,W,X,M = ("aarch64-linux-android","arm64-apple-ios16","arm64-apple-ios16-simulator",
               "x86_64-pc-windows-msvc","x86_64-unknown-linux-gnu","arm64-apple-macos13")
# Git blob identities from 0b33b1aa5e42cec7638e614dc73b9decdeb91c66.
BLOBS = {
    "six-linked-summary/matrix.py": "2dc4f124c5703b28e560269d2ee48dc7dd3542fe",
    "six-linked-summary/observed.json": "0d094468b612c3a3a3a003f40f0de1d1f2bab433",
    "wsp-mobile-model/assets.py": "0ec1327345f01a4ab976685728eabf69532accf8",
    "wsp-mobile-model/observed.json": "3276c5badf4f8b416c83c6be9ccea1b4ae6cdd22",
    "wsp-mobile-kit/observed.json": "eeaed142ec2930bfed1c3754e9bdcbbb877be17b",
    "v5-arm-leaf/observed.json": "8eb581a39bd37243aafdab7212e5897682e5164f",
    "device-live/offers.json": "d89c80fafd65a44dd9ec8c0a0f771bcd0197b0f0",
    "device-live/receipts.json": "a9150c7587996742dead0a57b476f2901c2a013e",
    "device-upgrade/public.json": "0e31c228d3c962bd7a27f56f4528f22aa2c1b8c9",
    "device-upgrade/observed.json": "e55a6c80be71a65161f8c27bf5fb528c05b5f8b5",
    "device-tls/observed.json": "f853d45cc62ee8d489e61ea3ae49eb2ee18b81a0",
    "device-floor/observed.json": "6430f6eeb254d13bf4128a912da0c5dbb03abcc5",
}


def sha(data):
    return sha256(data).hexdigest()


def fixed(name):
    path = ROOT/name
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<65536,"file "+name)
    raw = path.read_bytes()
    require(sha1(b"blob %d\0"%len(raw)+raw).hexdigest()==BLOBS[name],"blob "+name)
    return raw


def helper(name):
    # Only these two reviewed local source modules. No scripts from any archive.
    require(name in ("six-linked-summary/matrix.py","wsp-mobile-model/assets.py"),"helper")
    mod = ModuleType("pinned")
    mod.__file__ = str(ROOT/name)
    exec(compile(fixed(name),str(ROOT/name),"exec"),mod.__dict__)
    return mod


def observation(folder):
    return json.loads(fixed(folder+"/observed.json"))


def relation(stage,target,bundle,member):
    return dict(stage=stage,target=target,bundle_sha256=bundle,member_sha256=member)


def find(relations,stage,target,bundle,member):
    requested = relation(stage,target,bundle,member)
    require(relations.count(requested)==1,"no exact historical relationship")
    return requested


def desktop(matrix,members,claims):
    prior = matrix["historical_native"]
    current = matrix["archives"]["7"]
    require(not prior["same_final_images"] and not prior["distinct_physical_hosts_verified"]
            and current!=prior["zip_sha256"],"desktop scope")
    offers = json.loads(fixed("device-live/offers.json"))
    receipts = json.loads(fixed("device-live/receipts.json"))
    peers = Counter()
    require(set(offers["offers"])==set(receipts)==set("abcd"),"historical endpoint count")
    for label,item in receipts.items():
        q = offers["offers"][label]["body"]
        resp = item["body"]
        picked = resp["selection"]
        t = picked["target"]
        require(t in (X,M) and q["peer"]==resp["peer"]==label and q["sha256"]==current
                and resp["publisher"]==offers["controller"] and q["scope"]=="hia.signed-object-review.v1" and q["issue"]<=resp["observed"]<q["until"]
                and resp["request"]==sha(json.dumps(q,sort_keys=True,separators=(",",":")).encode())
                and picked["decision"]=="review_only" and not picked["executed"] and not picked["installed"]
                and picked["core"]==CORE and picked["bytes"]==len(members[t+".o"])
                and picked["object"]==sha(members[t+".o"]),"endpoint scope")
        peers[t]+=1
    require(peers==Counter({X:2,M:2}),"endpoint mix")
    for t in (X,M):
        digest = sha(members[t+".o"])
        claims.extend((relation("endpoint-review",t,current,digest),
                       relation("historical-run-input",t,prior["zip_sha256"],digest)))
    return dict(historical_run_slots=prior["slots_by_target"],review_only_endpoints=dict(peers),
                sessions_added_to_slot_count=False,signature_verification_repeated=False,
                physical_devices_counted=False)


def timelines(up, floor, tls, target):
    """Versions alone do not identify the ledger. Preserve the divergent watermarks."""
    seq = up["sequence"][target]
    hist = floor["targets"][target]
    commits = [r for r in tls["records"][target] if r["outcome"]=="committed"]
    equal = []
    for a,b,c,expected in zip(seq,hist["approved_states"],commits,
                              ([1,1,1],[2,2,2],[3,1,2]),strict=True):
        require([a["sequence"],a["current_version"],a["highest_version"]]==expected==c["observed"]
                and all(a[k]==b[k] for k in ("current","previous","sequence","selection_sha256",
                                            "current_version","highest_version")),"approval mismatch")
        equal.append(b["watermark"]==c["watermark"])
    require(equal==[True,False,False] and hist["stale_pair_detected"] is True
            and hist["triple_rewind_detected"] is False and hist["triple_rewind_accepted_sequence"]==1,
            "history or rollback limitation changed")
    return dict(equal_watermarks_by_sequence=equal,one_joined_history=False,triple_rewind_detected=False)


def approvals(members,claims):
    up,floor,tls = [observation(n) for n in ("device-upgrade","device-floor","device-tls")]
    data = fixed("device-upgrade/public.json")
    require(sha(data)==up["public_sha256"] and not up["installed"] and not floor["independent_hardware"]
            and not tls["mobile_hardware"] and not tls["executed"] and tls["mode"]=="loopback-fixtures",
            "offline fixture scope")
    result = {}
    for target in (D,I):
        packet = json.loads(data)["records"][target]["packets"]["1"]
        body = packet["signed"]["body"]
        raw = base64.b64decode(packet["package"],validate=True)
        require(sha(raw)==body["package_sha256"]==up["sequence"][target][0]["current"]
                and body["channel"]=="hia-weighted-offline-object-review-v1"
                and body["target"]==target and body["version"]==1 and len(raw)==body["package_bytes"]
                and struct.unpack_from("<8sQQ",raw)==(b"HIAREL01",4,0),"historical container")
        offset,files = 24,{}
        for entry in body["files"]:
            n,mode,size = struct.unpack_from("<QQQ",raw,offset)
            offset+=24
            name = raw[offset:offset+n].decode("ascii")
            offset+=n
            part = raw[offset:offset+size]
            offset+=size
            require(name==entry["name"] and name not in files and mode==entry["mode"]==0o400
                    and size==len(part)==entry["bytes"] and sha(part)==entry["sha256"],"historical member")
            files[name]=part
        require(offset==len(raw) and len(files)==4 and all(files[k]==members[k] for k in
                (target+".o","program.core.hepta","source.hepta")),"v1 does not match seven-target inputs")
        release = json.loads(files["release.json"])
        require(release==dict(core_sha256=CORE, source_sha256=SOURCE, target=target, version=1,
                              hepta="9628db1b819d5b7c1d2ea5fdb2836c347795802a",
                              schema="weighted-upgrade.v1", execute=False),
                "historical object review scope")
        claims.append(relation("upgrade-v1-input",target,sha(raw),sha(files[target+".o"])))
        result[target] = timelines(up,floor,tls,target)
    return result


def mobile(members,claims):
    a = helper("wsp-mobile-model/assets.py")
    path = ROOT/"wsp-mobile-kit/HIA-Mobile-Kit.zip"
    fixture,so,libs,records = a.read(path)
    kit = a.unpack(path.read_bytes(),a.KIT)
    meta = json.loads(kit["provenance.json"])
    proof = observation("wsp-mobile-kit")
    cpu = observation("wsp-mobile-model")
    weighted = records["weighted"]
    prior = observation("v5-arm-leaf")["rules"]["weighted"]
    require(proof["delivery_sha256"]==a.KIT==cpu["kit_sha256"] and meta==proof["provenance"]
            and not meta["ndk_tested"] and not meta["target_execution"]
            and meta["apple_sdk"]["clang_and_swift_linked"] and not meta["apple_sdk"]["device_run"]
            and not meta["apple_sdk"]["simulator_run"] and not meta["apk_built"]
            and cpu["modeled"] and not any(cpu[k] for k in ("device_run","native_execution","os_loader")),
            "model/SDK scope")
    require(kit["sources/weighted.hepta"]==members["source.hepta"]
            and weighted["source_sha256"]==SOURCE==prior["source_sha256"]
            and weighted["core_sha256"]==CORE==prior["core_sha256"]
            and weighted["text_sha256"]==prior["text_sha256"]
            and sha(kit["sources/weighted.plan"])==weighted["plan_sha256"]==prior["plan_sha256"]
            and ("core "+CORE) in kit["sources/weighted.plan"].decode().splitlines(),"weighted provenance")
    for target in (D,I,S):
        require(weighted["objects"][target]==prior["object_bindings"][target]["object_sha256"]
                and weighted["objects"][target]!=sha(members[target+".o"]),"mobile object lineage")
    for key in ("android_4096","android_16384","ios-arm64","ios-arm64-simulator"):
        variant = cpu["variants"][key]
        require(variant["matched"]==892 and variant["calls"]["weighted"]["matched"]==len(fixture[3])==4
                and variant["calls"]["weighted"]["body_sha256"]==weighted["text_sha256"],"model row count")
    loads,entries = a.android(so,records)
    address,n,body,length = entries[3]
    offset,start,size,_,flags = loads[1]
    require(flags==5 and start<=address<address+n<=body and body+length<=start+size,
            "JNI executable window")
    delta = offset-start
    regs = model.bridge(so[address+delta:address+delta+n],address,body)
    code = so[body+delta:body+delta+length]
    forms = {D:model.arm64(code,regs)}
    claims.append(relation("mobile-model-input",D,a.KIT,sha(so)))
    for target,slice_name,platform in ((I,"ios-arm64",2),(S,"ios-arm64-simulator",7)):
        archive = libs[slice_name]
        leaf = a.ios(archive,platform,records)[3]
        require(leaf==code,"weighted leaf drift")
        forms[target] = model.arm64(leaf)
        claims.append(relation("mobile-model-input",target,a.KIT,sha(archive)))
    return forms,weighted


def audit():
    m = helper("six-linked-summary/matrix.py")
    state = m.inputs()
    matrix = m.summarize(*state)
    require(json.loads(json.dumps(matrix))==observation("six-linked-summary")
            and matrix["core_sha256"]==CORE and matrix["source_sha256"]==SOURCE
            and matrix["current_images_run"]==0,"matrix drift")
    bundle = matrix["archives"]["7"]
    blob = m.fixed(ROOT/"six-qual/weighted-seven.zip",bundle)
    with ZipFile(BytesIO(blob)) as z:
        members = {k:z.read(k) for k in z.namelist()}
    require(sha(members["program.core.hepta"])==CORE and sha(members["source.hepta"])==SOURCE,
            "portable identity")
    expected = model.core(json.loads(members["program.core.hepta"]))
    claims = [relation("linked-input",t,bundle,v["object_sha256"]) for t,v in matrix["targets"].items()]
    history = desktop(matrix,members,claims)
    offline = approvals(members,claims)
    forms,weighted = mobile(members,claims)
    forms[W] = model.win64(members[W+".obj"])
    compared = model.compare(forms,expected,state[2],matrix["historical_native"])
    require(len(claims)==len(set((r["stage"],r["target"]) for r in claims))==16
            and set(compared)=={W,D,I,S},"missing coverage")
    return dict(schema="hia.weighted.package-evidence.v1",core_sha256=CORE,source_sha256=SOURCE,
                relations=claims,linked_image_count=matrix["linked_file_count"],linked_images_run=0,
                desktop=history,offline_history=offline,weighted_expression=expected,
                mobile_text_sha256=weighted["text_sha256"],mobile_objects=weighted["objects"],
                distinct_models=2,return_checks=compared,total=sum(v["matched"] for v in compared.values()),
                target_execution=False,installation=False,deployment_authorized=False,network=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--claim",nargs=4,metavar=("STAGE","TARGET","BUNDLE_SHA256","MEMBER_SHA256"))
    args = parser.parse_args()
    report = audit()
    if args.claim:
        try:
            match = find(report["relations"],*args.claim)
        except ValueError as exc:
            parser.error(str(exc))
        report = dict(matched=match,deployment_authorized=False)
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use python3 -I -B -S check.py")
    main()
