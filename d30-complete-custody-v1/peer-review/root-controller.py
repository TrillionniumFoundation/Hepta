from pathlib import Path
import hashlib, json, os, stat, subprocess, time
ROOT=Path("/tmp/hia-r10-integration-root-v1")
BASE=Path("/tmp/d30-original-derivation-v1")
OWN=BASE/"peer-review"
OUT=ROOT/"d30-root-review"
OUT.mkdir(exist_ok=False)
FIELDS=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def read(path):
    a=path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1
    raw=path.read_bytes()
    b=path.lstat()
    assert all(getattr(a,k)==getattr(b,k) for k in FIELDS) and len(raw)==a.st_size
    return raw,{"pin":pin(raw),"identity":{k:str(getattr(a,k)) for k in FIELDS}}
paths=[BASE/n for n in ("original-run.json","original-artifacts.json","original-job.log","delivery/original.zip","evidence/original.zip")]
paths += sorted((BASE/"product").rglob("*"))
paths = [p for p in paths if p.is_file()]
paths += sorted((OWN/"source").glob("*api.json"))
paths += [OWN/n for n in ("read_d30_delivery.py","original-d29-reader.py","reader-inverse.json","report.json")]
paths += sorted((BASE/"evidence"/"selected").rglob("*.json"))
before={str(p):read(p)[1] for p in paths}
reader=read(OWN/"read_d30_delivery.py")[0]
original=read(OWN/"original-d29-reader.py")[0]
inverse=json.loads(read(OWN/"reader-inverse.json")[0])
assert pin(reader)["git_blob"]=="e2772387ab311b915449fc017e2e121e1c15b3d9"
assert pin(original)["git_blob"]==inverse["original_git_blob"]=="ac71f8db231c1925883580b51710a952abac0844"
forward=original.decode()
for e in inverse["edits"]:
    assert forward.count(e["old"])==e["count"],e
    forward=forward.replace(e["old"],e["new"])
assert forward.encode()==reader
reverse=reader.decode()
for e in reversed(inverse["edits"]):
    assert reverse.count(e["new"])==e["count"],e
    reverse=reverse.replace(e["new"],e["old"])
assert reverse.encode()==original and len(inverse["edits"])==19
argv=["python3","-I","-B",str(OWN/"read_d30_delivery.py"),str(BASE),str(OWN),str(OUT/"report.json")]
start=time.monotonic_ns()
p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
elapsed=time.monotonic_ns()-start
(OUT/"stdout.bin").write_bytes(p.stdout)
(OUT/"stderr.bin").write_bytes(p.stderr)
assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
actual=json.loads((OUT/"report.json").read_bytes())
previous=json.loads((OWN/"report.json").read_bytes())
assert {k:v for k,v in actual.items() if k!="elapsed_ns"} == {k:v for k,v in previous.items() if k!="elapsed_ns"}
after={str(p):read(p)[1] for p in paths}
assert before==after
report={"schema":"hepta.d30.root-independent-original-delivery-review.v1","result":"PASS_COMPLETE_D30_REVIEW","argv":argv,"returncode":p.returncode,"elapsed_ns":elapsed,"reader_inverse_all_19_exact":True,"all_semantic_fields_equal":True,"before":before,"after":after,"original_inputs_unchanged_all_nine_fields":True,"outputs":{n:pin((OUT/n).read_bytes()) for n in ("report.json","stdout.bin","stderr.bin")},"current_native_executed":False,"whole_cold_qualified":False,"installed_runtime_qualified":False}
(OUT/"review.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps({"result":report["result"],"elapsed_ns":elapsed,"inputs":len(before),"review":pin((OUT/"review.json").read_bytes()),"reader_stdout":p.stdout.decode()}))

