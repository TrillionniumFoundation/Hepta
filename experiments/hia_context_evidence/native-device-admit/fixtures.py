"""Offline, digest-pinned evidence joins. Treat authentication as an external premise."""
from base64 import b64decode
from io import BytesIO
import json
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile
from profile_v5 import read, digest, require

PINS={
    "device-target-selection/approval.json":"e9fa4035e8bc47a979ffd3c2624b80d7703f8bf11a963b578f7311a7993e01d9",
    "device-target-selection/registrations.json":"0bd8275193fafa321f14a113ba26307ff83c62369fa824988a74da3846abe7cf",
    "device-target-selection/observed.json":"070df4367235e2e217497b7a4f92124a42c37d9d9e051088aedbc3b51454e08b",
    "device-persist/approvals.json":"6aa90c1cd3aaf4ccf37702578fea0de11edad915422c191bd120f8f19ccf9400",
    "device-persist/observed.json":"191835ebca8c763d481245c86e457c0474c51a66964c591d17547e565a5aa045",
    "device-floor/receipts.json":"b743c8faaad4dfed4929f7fc7d01f22f512b9d934f9ffc41cad684f3d7dad62d",
    "device-floor/observed.json":"293ab5adde41596d5f8cc62b2bf8a15de9569454b86f29e2178e6db27a473f66",
    "device-upgrade/observed.json":"1aeac0caf2c25a3d3866f80857dd8a6d00791322e5dcae72bf8144ff5e46246e",
    "device-upgrade/public.json":"f9fca41dd5452c4f955d2958d665378b2dbb33fe8dec6fde907b13fb4195e6f0",
    "six-qual/weighted-six.zip":"dd53a340bd6d4a4bedbc9639fcb6210c8b33e4e23002b41b43fa9d591d288820",
    "six-qual/weighted-seven.zip":"5cae8a11b3008d9e49522c40b817616fe76ae94f1233dac6d426e3de2c504939",
}
BASE=Path(__file__).resolve().parent.parent
T=1798286400
ORDER=("first","second","rollback")
MOBILE=("aarch64-linux-android","arm64-apple-ios16")


def raw(name):
    return read(BASE/name,PINS[name])


def document(name):
    return json.loads(raw(name))


def identity(obj):
    return digest(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii"))


def matrix(targets,slots):
    approval=document("device-target-selection/approval.json")
    regs=document("device-target-selection/registrations.json")
    verified=document("device-target-selection/observed.json")
    require(approval["archives"]==verified["archives"]
            and verified["approval_sha256"]==PINS["device-target-selection/approval.json"]
            and verified["registrations_sha256"]==PINS["device-target-selection/registrations.json"]
            and verified["fixture_origin"]==T and verified["signature_authorization"] is False
            and set(approval["profiles"])==set(targets) and len(approval["slots"])==10,"fixed selection")
    offers={o["slot"]:o for o in regs["offers"]}
    require(len(offers)==len(regs["offers"])==len(slots)==10,"unique ten")
    for i,(abi,page) in enumerate(slots,1):
        name=f"slot-{i:02d}"
        record=offers[name]
        data=record["device"]
        allowed=approval["slots"][name]
        match=[target for target,profile in approval["profiles"].items()
               if all(data[k]==v for k,v in profile["profile"].items()) and
               data["version"]>=profile["minimum"] and data["page_bytes"] in profile["page_bytes"] and
               data["provides"]==profile["imports"]]
        require(match==[allowed["target"]]==[targets[abi-1]] and data["page_bytes"]==page==allowed["page_bytes"]
                and record["volunteer"] is True and record["scope"]=="review-only"
                and record["policy_sha256"]==verified["approval_sha256"]
                and record["issued"]==T and record["expires"]==T+20
                and record["epoch"]==allowed["epoch"] and record["tools"]==approval["tools"]
                and record["busy"]<record["capacity"]==allowed["capacity"],"host projection")
    inventory={}
    for count,name in ((6,"six"),(7,"seven")):
        path=f"six-qual/weighted-{name}.zip"
        require(PINS[path]==approval["archives"][str(count)],"fixed bundle")
        included={k:target+(".obj" if target.endswith("msvc") else ".o")
                  for k,target in enumerate(targets,1) if count==7 or not target.endswith("-simulator")}
        with ZipFile(BytesIO(raw(path))) as z:
            members=sorted((*included.values(),"manifest.json","program.core.hepta","source.hepta"))
            require(sorted(z.namelist())==members and all(i.file_size<=16384 for i in z.infolist()),"ZIP members")
            files={n:z.read(n) for n in members}
        for k,member in included.items():
            expected=approval["profiles"][targets[k-1]]["object_sha256"]
            require(digest(files[member])==expected,"actual package object")
        inventory[count]=files
    require(all(inventory[7][n]==data for n,data in inventory[6].items() if n!="manifest.json"),"shared bytes")
    return verified["unambiguous_single_slot"],offers,inventory


def unpack(packet,target,version,artifacts):
    """Read only the historical HIAREL01 four-file specimen, never extract or execute."""
    blob=b64decode(packet["package"],validate=True)
    claims=packet["signed"]["body"]
    require(len(blob)==claims["package_bytes"] and digest(blob)==claims["package_sha256"]==artifacts["package_sha256"]
            and claims["target"]==target and claims["version"]==version and claims["issued"]<=T+2<T+6<claims["expires"]
            and unpack_from("<8sQQ",blob)==(b"HIAREL01",4,0),"historical record")
    pos=24
    names=sorted((target+".o","program.core.hepta","release.json","source.hepta"))
    files={}
    for name,claim in zip(names,claims["files"],strict=True):
        n,mode,size=unpack_from("<QQQ",blob,pos)
        pos+=24
        require(blob[pos:pos+n]==name.encode("ascii") and mode==256 and size<=16384,"file header")
        pos+=n
        data=blob[pos:pos+size]
        pos+=size
        require(len(data)==size and claim==dict(name=name,bytes=size,mode=mode,sha256=digest(data)),"inventory")
        files[name]=data
    require(pos==len(blob) and digest(files[target+".o"])==artifacts["object_sha256"]
            and digest(files["program.core.hepta"])==artifacts["core_sha256"]
            and digest(files["source.hepta"])==artifacts["source_sha256"],"exact artifact")
    return files


def proof_reused(proof,artifact,baseline):
    own,ref,other=proof["own"],proof["reference"],proof["independent_cvc5"]
    require(proof["package_sha256"]==artifact["package_sha256"]
            and own["object_sha256"]==ref["object_sha256"]==artifact["object_sha256"]
            and own["core_sha256"]==artifact["core_sha256"] and ref["core_sha256"]==baseline["core_sha256"]
            and own["text_sha256"]==ref["text_sha256"]==proof["text_sha256"]==other["text_sha256"],
            "historical evidence subjects")
    return (own["status"]==ref["status"]=="smt_validated_not_executed" and
            own["outcomes"]==ref["outcomes"] and other["result"]=="unsat")


def journals(bundles):
    approvals=document("device-persist/approvals.json")
    states=document("device-persist/observed.json")
    receipts=document("device-floor/receipts.json")
    floor=document("device-floor/observed.json")
    owner=document("device-upgrade/public.json")
    proofs=document("device-upgrade/observed.json")
    require(states["historical_candidates_sha256"]==proofs["public_sha256"]==PINS["device-upgrade/public.json"]
            and states["prior_proofs_sha256"]==PINS["device-upgrade/observed.json"]
            and states["approval_file_sha256"]==floor["prior_public_approvals_sha256"]==PINS["device-persist/approvals.json"]
            and floor["retained_receipts_sha256"]==PINS["device-floor/receipts.json"]
            and states["approval_root_sha256"]==floor["source_root"]
            and floor["fixture_origin"]==states["fixture_origin"]==T
            and not floor["independent_hardware"] and not states["target_execution"],"fixed histories")
    for target in MOBILE:
        local=states["targets"][target]
        ext=floor["targets"][target]
        events=local["events"]
        grants=approvals[target]
        artifacts=local["historical_artifacts"]
        records=owner["records"][target]
        valid={}
        for version in ("1","2","3"):
            packet=records["packets"][version]
            files=unpack(packet,target,int(version),artifacts[version])
            if version=="1":
                require(all(files[n]==bundles[count][n] for count in (6,7)
                            for n in (target+".o","program.core.hepta","source.hepta")),"ZIP to historical baseline")
            proof=proofs["proofs"]["results"][target][version]
            valid[version]=proof_reused(proof,artifacts[version],artifacts["1"])
        require(valid=={"1":True,"2":True,"3":False},"only two baseline-equivalent versions")
        subject=grants["first"]["body"]["subject"]
        require(subject["baseline_commit"]==states["selector_commit"] and subject["owner_commit"]==states["payload_owner"]
                and subject["proof_inventory"]==states["prior_proofs_sha256"] and subject["root"]==states["approval_root_sha256"]
                and subject["approval_policy"]==states["policy"]==PINS["device-target-selection/approval.json"]
                and subject["selector_packet"]==local["baseline_packet_sha256"] and subject["slot"]==local["slot"]
                and subject["target"]==target and subject["execute"] is False,"same review subject")
        require(all(x["body"]["subject"]==subject and
                    x["body"]["historical_envelope"]==identity(records["packets"][str(x["body"]["version"])]) and
                    x["body"]["package_sha256"]==artifacts[str(x["body"]["version"])]["package_sha256"]
                    for x in grants.values()),"all grants bound to historical packages")
        req=receipts[target]["request"]
        body=receipts[target]["receipt"]["body"]
        result=body["result"]
        require(req["operation"]=="status" and req["sequence"]==3 and req["subject"]==body["subject"]==identity(subject)
                and req["head"]==result["state"]["watermark"] and body["challenge"]==req["challenge"]
                and body["request_sha256"]==identity(req) and result["ok"] is True
                and result["state"]==ext["approved_states"][-1] and req["stamp"]==T+6,"historical receipt linkage")
        history=[events[0]["state"],*ext["approved_states"]]
        require(history[0]["watermark"]==identity(subject) and history[0]["sequence"]==0,"initial")
        log=result["log"]
        for i,(name,state,entry) in enumerate(zip(ORDER,history[1:],log,strict=True),1):
            grant=grants[name]
            payload=grant["body"]
            prior=history[i-1]
            require(i==state["sequence"]==payload["sequence"] and state["current_version"]==payload["version"]
                    and state["current"]==payload["package_sha256"] and state["previous"]==prior["current"]
                    and state["highest_version"]==max(state["current_version"],prior["highest_version"])
                    and entry["grant"]==identity(grant)==state["approval_sha256"]
                    and state["watermark"]==identity(dict(previous=prior["watermark"],approval=entry["grant"],
                                                          record=state["selection_sha256"],stamp=entry["stamp"])),
                    "full state, predecessor and grant linkage")
        require([e["stamp"]-T for e in log]==[2,3,5] and history[1]["current"]==history[3]["current"]
                and history[1]["watermark"]!=history[3]["watermark"] and ext["matched_current_package"]
                and ext["stale_pair_detected"] and not ext["triple_rewind_detected"]
                and ext["triple_rewind_accepted_sequence"]==1,"dual rewind limit")
        # The two experiments used different commit times. Their markers differ.
        for e in events:
            s=e["state"]
            strip=lambda x:{k:v for k,v in x.items() if k!="watermark"}
            require(strip(s)==strip(history[s["sequence"]]),"same selection in both historical experiments")
        yield dict(target=target,history=history,grants=grants,local=local,external=ext,
                   valid=valid,permit=records["permit"],log=log)
