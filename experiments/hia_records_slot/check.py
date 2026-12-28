"""Differential reader controls over both exact ELF images, including width and status limits."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess


IMAGES={
    "regular":"f6e24aacdc54d5e8e493393091feac37da474da550e2115d3cc54a6723e9a022",
    "slot_read":"47bdda72a04cc105fe8ccbd6f032b0f8c70a434de08b6e7ddf14ff23fd3e2b8c",
}
CODE={
    "hia_records_scan/check_reader.py":"4fba2d4c442afae697015a4955d097d1bdcc11113ba199194ff3b0a7f6985240",
    "hia_records_fast/check_fast.py":"f6483395d6ee1c067bf22dc4ad53d37275791a4cb14ed783981591eee027d50a",
    "hia_records_thread/edges.py":"e448e6b9e21554c88b9d68638362319ddea4ea12601399532342d5a60eec0ee3",
}
TRANSCRIPTS={
    "scan":"77790ba4599c4ec4d7732b7e67b0e45382826688cd37dffd9dabb08e7156772e",
    "limits":"dd8dbb87e31358eaed9cfb73246b3bab232761a9f28e2f0965a1aedef37894a8",
    "extra":"6691307a0b6500da63f2517e99ad597f6b422f25c339bff8a2dab963c7e8d467",
    "edges":"06b2e9ee26e1825782f6f8532c61bd23a7b55f4bb5577a0382e316b82293926b",
}


def validate(root, items):
    for k, expected in items.items():
        if sha256((root/k).read_bytes()).hexdigest()!=expected:
            raise ValueError(k)


def generators(experiments):
    validate(experiments,CODE)
    scan,fast,edges=(runpy.run_path(str(experiments/k)) for k in CODE)
    simple=scan["BASE"]["SIMPLE"]
    return dict(scan=scan["controls"](),limits=scan["limits"](),extra=fast["extra"](simple),
                edges=edges["controls"](simple))


def run(experiments,results,output):
    commands=results/"bin"
    validate(commands,IMAGES)
    controls={}
    for label,items in generators(experiments).items():
        trace=sha256()
        counts=Counter()
        for kind,raw,*expected in items:
            ref=None
            for exe in IMAGES:
                proc=subprocess.run([commands/exe],input=raw,capture_output=True,env={"LANG":"C","PATH":""},
                                    timeout=8,cwd=results)
                code=proc.returncode
                if proc.stderr or code not in (0,2,3) or bool(proc.stdout)!=(code==0):
                    raise ValueError((label,kind,exe,code))
                item=code,proc.stdout
                if ref is None:
                    ref=item
                if item!=ref or expected and code!=expected[0]:
                    raise ValueError((label,kind,exe,code,sha256(raw).hexdigest()))
            counts[kind+"_"+str(code)]+=1
            trace.update(sha256(raw).digest()+sha256(proc.stdout).digest()+bytes([code]))
        if trace.hexdigest()!=TRANSCRIPTS[label]:
            raise ValueError((label,"reference"))
        print(label,sum(counts.values()),trace.hexdigest(),flush=True)
        controls[label]=dict(counts=counts,transcript=trace.hexdigest())
    validate(commands,IMAGES)
    result=dict(schema="hia.workspace.slots-reader.v1",images=IMAGES,generators=CODE,
                code=sha256(Path(__file__).read_bytes()).hexdigest(),controls=controls)
    with output.open("x") as dst:
        dst.write(json.dumps(result,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("experiments","results","output"):
        p.add_argument("--"+key,type=Path,required=True)
    run(**vars(p.parse_args()))
