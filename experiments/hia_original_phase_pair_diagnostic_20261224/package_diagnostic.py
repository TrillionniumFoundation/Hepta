"""Deduplicate actual verified diagnostic raw members; preserve exact full receipt bytes."""
import argparse,hashlib,json,zipfile
from pathlib import Path
from paired_phase_diagnostic import RAW_EXT,ROOTS,STEMS,need,sha_file,jw
def digest(x):return hashlib.sha256(x).hexdigest()
def add(z,inventory,name,data):
    need(name not in inventory,"duplicate archival member")
    z.writestr(name,data);inventory[name]={"bytes":len(data),"sha256":digest(data)}
def verify(path,expected):
    with zipfile.ZipFile(path) as z:
        need(set(z.namelist())==set(expected) and len(z.namelist())==len(expected),"exact bundle inventory")
        for name,row in expected.items():
            b=z.read(name);need(len(b)==row["bytes"] and digest(b)==row["sha256"],("independent bundle raw",name))
def main(a):
    a.output.mkdir(mode=0o700)
    report=json.loads((a.observed/"candidate/report.json").read_bytes())
    locations=[]
    for side,n in ROOTS.items():
        orig=a.base/(n+"-cold.cold")/"qualification.evidence"
        for stem in STEMS:
            p=orig/("phase-"+stem+".process.json");q=orig/("phase-"+stem+".request.json");r=orig/("phase-"+stem+".json")
            locations.append((f"original/{n}/{stem}",stem,q,r,p,None))
    for row in report["runs"]:
        d=a.observed/"candidate"/f'{row["ordinal"]:02d}-{row["stem"]}-{row["side"]}'
        locations.append((f'fresh/{d.name}',row["stem"],d/"request.json",d/"report.json",d/"process.json",d))
    representative={};rawmaps={};members={};inputs={};full_receipts={}
    raw_path=a.output/"deterministic-raw-by-sha.zip";receipt_path=a.output/"raw-receipts-and-manifests.zip"
    raw_inventory={};receipt_inventory={}
    with zipfile.ZipFile(raw_path,"x",zipfile.ZIP_DEFLATED,compresslevel=3) as rawz,zipfile.ZipFile(receipt_path,"x",zipfile.ZIP_DEFLATED,compresslevel=3) as rz:
        # First prove current fresh selected representatives from actual archives,
        # not regenerated or reconstructed bytes.
        for row in report["runs"]:
            stem=row["stem"]
            if stem in representative:continue
            d=a.observed/"candidate"/f'{row["ordinal"]:02d}-{stem}-{row["side"]}'
            representative[stem]=d.name
            p=d/"stage.zip";proc=json.loads((d/"process.json").read_bytes())
            need(sha_file(p)==proc["raw_artifacts"]["archive_sha256"],"actual fresh representative archive SHA")
            with zipfile.ZipFile(p) as z:
                m=json.loads(z.read("HIA_ARCHIVE_MANIFEST.json"))["files"]
                mapping={k:v for k,v in m.items() if Path(k).suffix in RAW_EXT};rawmaps[stem]=mapping
                for name,rec in mapping.items():
                    key="sha256/"+rec["sha256"]
                    data=z.read(name);need(len(data)==rec["bytes"] and digest(data)==rec["sha256"],"actual raw bytes")
                    if key not in raw_inventory:add(rawz,raw_inventory,key,data)
                    else:need(raw_inventory[key]["bytes"]==len(data),"deduplicated size")
        phase_rows=[]
        for prefix,stem,q,r,p,d in locations:
            req=json.loads(q.read_bytes());proc=json.loads(p.read_bytes());arch=proc["raw_artifacts"];archive=Path(arch["archive"])
            need(sha_file(archive)==arch["archive_sha256"] and sha_file(r)==proc["report_sha256"],"raw phase archive/report identity")
            with zipfile.ZipFile(archive) as z:
                manifest=z.read("HIA_ARCHIVE_MANIFEST.json");need(digest(manifest)==arch["manifest_sha256"],"archive manifest identity")
                m=json.loads(manifest)["files"];mapping={k:v for k,v in m.items() if Path(k).suffix in RAW_EXT}
                need(mapping==rawmaps[stem],"full deterministic raw mapping exact across all original/fresh stages")
                add(rz,receipt_inventory,prefix+"/archive-manifest.json",manifest)
            for name,path in (("request.json",q),("report.json",r),("process.json",p)):
                add(rz,receipt_inventory,prefix+"/"+name,path.read_bytes())
            if d is not None:
                for name in ("readback.json","process-before-archive.json","stdout.log","stderr.log"):
                    add(rz,receipt_inventory,prefix+"/"+name,(d/name).read_bytes())
            # Exact original requested inputs from both source exports, not only
            # emitted stage binaries. Multiple byte-identical inputs use one SHA.
            inputs[prefix]={}
            for name,identity in req["inputs"].items():
                data=Path(identity["path"]).read_bytes();h=digest(data);need(h==identity["sha256"],"original request byte custody")
                key="sha256/"+h
                if key not in raw_inventory:add(rawz,raw_inventory,key,data)
                else:need(raw_inventory[key]["bytes"]==len(data),"input dedup size")
                inputs[prefix][name]={"sha256":h,"bytes":len(data)}
            phase_rows.append({"prefix":prefix,"stem":stem,"archive_sha256":arch["archive_sha256"],"archive_manifest_sha256":arch["manifest_sha256"],
                               "deterministic_raw_members":len(mapping),"deterministic_raw_bytes":sum(x["bytes"] for x in mapping.values())})
        for name in ("schedule.json","original-phase-timings.json","original-cli-original-readback.json","original-scalar-casts-modified-readback.json"):
            add(rz,receipt_inventory,"diagnostic/"+name,(a.observed/"candidate"/name).read_bytes())
        add(rz,receipt_inventory,"diagnostic/owner-partition.json",a.partition.read_bytes())
    verify(raw_path,raw_inventory);verify(receipt_path,receipt_inventory)
    # All mapped artifact bytes are present in the independently verified raw
    # bundle; mode/path/order remain in the exact per-stage archive manifests.
    for mapping in rawmaps.values():
        for row in mapping.values():need(raw_inventory["sha256/"+row["sha256"]]["bytes"]==row["bytes"],"bundle raw member missing")
    for mapping in inputs.values():
        for row in mapping.values():need(raw_inventory["sha256/"+row["sha256"]]["bytes"]==row["bytes"],"bundle input missing")
    jw(a.output/"raw-bundle-index.json",{"status":"PASS_EXACT_DEDUPLICATED_ACTUAL_RAW_INPUT_OUTPUT_BYTES","representative_fresh_archive":representative,
        "phase_archives":phase_rows,"original_request_inputs":inputs,
        "raw_unique_member_count":len(raw_inventory),"raw_unique_bytes":sum(x["bytes"] for x in raw_inventory.values()),
        "raw_bundle_sha256":sha_file(raw_path),"raw_bundle_bytes":raw_path.stat().st_size,
        "receipt_bundle_member_count":len(receipt_inventory),"receipt_bundle_sha256":sha_file(receipt_path),"receipt_bundle_bytes":receipt_path.stat().st_size,
        "full_raw_archive_member_manifests_preserved":True,"all_deterministic_members_replayable_from_exact_digest_bundle":True,
        "non_deterministic_raw_stage_host_log_payloads_not_duplicated":True,"raw_archive_full_digests_preserved":True,"qualification_authority":False})
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("base","observed","partition","output"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
