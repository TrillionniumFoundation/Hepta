"""Read the fixed SDK and runtime reports without a device, SDK or emulator."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit_aar import AAR, IMAGE, BYTECODE, audit
from android_reference import need, pin

LATCH = "19376720487863c34a0f3855994a6d9e91deab9bce51b426fc83ef88b347651f"
SDK = "e7d5d88f6bca95256b93b6d254d26d07a184bfdc8b7ad8378ddafea3b4008c4f"


def read(path,digest):
    raw = (HERE/path).read_bytes()
    need(pin(raw)==digest,"changed input "+path)
    return json.loads(raw)


def check():
    full = read("observation.json",LATCH)
    ndk = read("ndk.json",full["ndk"])
    leaf = read("../hia_a64_leaf/observation.json",full["prior"])
    consumer = read("consumer.json",SDK)
    for f,digest in {**full["inputs"],**full["scripts"],"consumer.py":consumer["script"]}.items():
        need(pin((HERE/f).read_bytes())==digest,"source "+f)
    for f,digest in consumer["sources"].items():
        need(pin((HERE/"consumer"/f).read_bytes())==digest,"consumer "+f)
    need(consumer["status"]=="PASS" and consumer["aar"]==AAR and consumer["library"]==IMAGE
         and consumer["bytecode"]==BYTECODE and consumer["native_file_offset"]%16384==0
         and consumer["dex"]["consumer_invocations_encoded"]==2 and consumer["dex"]["native"]=="combine(II)I"
         and consumer["temporary_apk_removed"] and consumer["unsigned"] and consumer["uncompressed"]
         and not any(consumer[k] for k in ("device_used","installed","launched")),"SDK receipt")
    need(len(full["rows"])==len(ndk["rows"])==124 and len(leaf["rows"])==62,"complete corpus")
    calls = 0
    for i,row in enumerate(full["rows"]):
        other = ndk["rows"][i]
        orig = leaf["rows"][i//2]
        key = ("ordinary","fold")[i%2]
        need(row["plan"]==other["plan"]==orig["plan"] and row["mode"]==other["mode"]==key
             and row["object"]==orig[key]["object_sha256"]==other["object"]
             and row["library"]["sha256"]==other["library"] and row["aar"]["sha256"]==other["aar"]
             and row["bridge"]["result"]=="unsat" and row["text"]==orig[key]["text_sha256"]
             and row["calls"]==orig[key]["calls"] and row["expected"]==orig["expected"]["sha256"]
             and row["inputs"]==orig["input"]["sha256"] and row["core"]==orig["core"]
             and row["body_proof"]==pin(json.dumps(orig[key]["queries"],sort_keys=True).encode()),
             "unrelated observation "+str(i))
        calls += row["calls"]
    example = full["rows"][1]
    need(example["plan"]=="a+b" and example["library"]["sha256"]==IMAGE
         and example["aar"]["sha256"]==AAR and calls==2746288,"sum example")
    need(len(full["negative"])==34 and sum(row.get("counterexample",{}).get("result")=="sat"
         for row in full["negative"])==2,"negative coverage")
    return dict(status="PASS",java_consumer=True,ndk=124,jni_calls=calls,device_execution=False)


if __name__=="__main__":
    report = check()
    if len(sys.argv)==2:
        report["example"] = audit(Path(sys.argv[1]).read_bytes())
    print(json.dumps(report,sort_keys=True))
