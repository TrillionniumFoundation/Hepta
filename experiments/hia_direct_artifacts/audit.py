"""Replay the receipts without either private installation."""
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from observe import HIA,HOST,need,pin
from runtime import CASES,IMAGE,MANIFEST,OLD,PACKAGE,SUITE,TREE

PINS="""
2eeaf22da47c1a1cd0a7ced340c1d51637d175c867ba9085a5cf04ab944c9cf8  artifact_frame.hepta
1e6d6603a9babb4036e63ad795ce5c57ca28b941bb922747774a828344b9a39c  helper.hepta
f5202e5fa99f6333ef21d7fb4b93302ce98c6b4961e0182e2fc36fe20407e85d  runtime-40e.json
87d5ab80abdee002fc7620aa382f600e48c311a15a8f55fc6d67248ba4e4df21  runtime-40f.json
9922e6bcc21aa4ca38d3d87d60746f4e144ffdee01bdf24f95528e98ac0dde80  trace-40e.json
bfc6bb9c611ee89748056101afcfd3fcafe119f790face57783a6eaa1529628d  trace-40f.json
4b7ad2a2469a1c564151ade4b4a3ed2db2410144da3aa056ef2196f160b78add  build.log
2fb676ff2f0f572265a5cb6a9af231dd8850a6f50c7f33d7e9513201c9cc81cb  reference.log
7de4b1acd6a34f8f74e7dc957e97f198ef742564d85f730520545d9b0d55b389  suite-40e.log
2233f0f1ad858a086989ff2adc41e0ad029a3b7cea3a89efc24415b850e8dac6  suite-40f.log
d2225df04761366c91f96f7413560c3ed1ed6aaf1c5af1c4f2910c2aaf1d4465  bounds.sh
3a9b2731a5dcc1b379cfd0cd70b4e0c350a24c8f0adf6c42894cf092e8591a3d  build.sh
61603d583ecaac11947df66b6412c7cbb0cd2cb49d74e8b944c52b4fe8019b36  inputs.sha256
de2a0486913930a3eb96613239aac46a8763ca12286ca2f56a857e8b43d6a731  units.list
8b72df386aaed7c86d3d55e86c0fb5c81e9d8ed82736a229b97695825c8d6768  generate.py
2d2150120c3484d473eb950e80fff2f26806a24e691a829c75b329b94ed94258  runtime.py
112a07daef18a2596f69f683d3c5319682a4c6af7cad34ef9181039cf608cf97  observe.py
"""


def suite(path):
    lines=path.read_text().splitlines()
    need(len(lines)==14 and lines[9:11]==["","-"*70] and lines[12:]==["","OK"],"summary")
    need(re.fullmatch(r"Ran 9 tests in [0-9]+\.[0-9]{3}s",lines[11]),"duration")
    for i,name in enumerate(CASES):
        owner="NativeStoreArgv" if i<3 else "InstalledAgentStore"
        need(lines[i]==f"{name} (__main__.{owner}.{name}) ... ok","upstream test")
    return lines[:9]


def audit():
    for line in PINS.strip().splitlines():
        digest,name=line.split()
        need(pin(HERE/name)==digest,name)
    transcript=(HERE/"build.log").read_text().splitlines()
    need(transcript[-1]=="HIA_ARTIFACT_RELEASE_PASS" and len(transcript)==17,"build")
    rows=dict((name,digest) for digest,name in (line.split() for line in transcript[:-1]))
    need(len(rows)==16 and rows["package"]==PACKAGE and rows["request/manifest.json"]==MANIFEST
         and rows["request/worker-request.image.bin"]==IMAGE,"transcript")
    members={k.split("/")[1]:v for k,v in rows.items() if k.startswith("stage/")}
    need(len(members)==10 and len(CASES)==9,"inventory")
    reference=suite(HERE/"reference.log")
    traces=set()
    for tag in ("40e","40f"):
        log=HERE/f"suite-{tag}.log"
        need(suite(log)==reference,"compatibility")
        data=json.loads((HERE/f"runtime-{tag}.json").read_bytes())
        need(data==dict(source=OLD,tree=TREE,package=PACKAGE,manifest=MANIFEST,image=IMAGE,
                        tests=SUITE,observer=pin(HERE/"runtime.py"),returncode=0,stdout_bytes=0,
                        cases=CASES,log=pin(log),products=members,active_service_changed=False),"run")
        trace=json.loads((HERE/f"trace-{tag}.json").read_bytes())
        need(trace["host"]==HOST and trace["native"]==HIA and not trace["connections"]
             and not trace["execveat"] and trace["log"]==pin(HERE/"build.log")
             and trace["observer"]==pin(HERE/"observe.py"),"process inventory")
        products={Path(k).name:v for k,v in rows.items() if k.startswith(("stage/","request/")) or k=="package"}
        need(products==trace["products"] and set(trace["sizes"])==set(products),"product identity")
        need(trace["sizes"]["package"]==6206186 and trace["sizes"]["manifest.json"]==359 and
             trace["sizes"]["worker-request.image.bin"]==507832,"extents")
        traces.add(trace["trace"])
    need(len(traces)==2 and sum(HIA.values())==40 and sum(HOST.values())==131,"traces")
    print("PASS two private releases, 10 installed files, nine cases on each and the reference")


if __name__=="__main__":
    audit()
