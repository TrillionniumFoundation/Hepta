"""Build exact historical ordinary native record producer, no default routing."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,json,sys,subprocess
def sha(b):return sha256(b).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def main():
    p=argparse.ArgumentParser()
    for n in ("source-root","compiler","cold-report","output"):p.add_argument("--"+n,required=True,type=Path)
    a=p.parse_args();root=a.source_root.resolve();sys.path.insert(0,str(root))
    from tools.build_hia_json_preflight import admit_cold_build,current_sources
    from tools.qualify_hia_selfhost import compile_stage
    def git(*s):return subprocess.check_output(["git","-C",str(root),*s],timeout=15).decode().strip()
    req(git("rev-parse","HEAD")=="5eeb378bf008d70921eef9cae3702146a9a755a6" and git("rev-parse","HEAD^{tree}")=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact historical #1702")
    compiler=a.compiler.resolve();c=compiler.read_bytes();cold=a.cold_report.read_bytes()
    req(sha(c)=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96","exact admitted historical B3")
    req(sha(cold)=="90b14348693b194cbdb7b4720207742adfd82ccd77058c61b01353795d24cec5","exact historical cold receipt")
    sources=admit_cold_build(c,cold);src=(root/"examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes()
    req(sha(src)=="c585ac80b034e05e0e03371f1eb9aefece3a6bb238860422f65a15d3a65f6f0d","exact original native record producer")
    out=a.output.resolve();out.mkdir(exist_ok=False)
    image,r=compile_stage(out,"original-producer",compiler,src)
    req(compiler.read_bytes()==c and current_sources()==sources and r["produced_sha256"]==sha(image.read_bytes()),"same exact historical custody")
    result={"schema":"hepta.audit.historical-native-record-producer.v1","actual_B3_compile":True,"historical_cold_sha256":sha(cold),"compiler_sha256":sha(c),"source_sha256":sha(src),"image_sha256":sha(image.read_bytes()),"source_tree":"ac8903994ea8e0fb5646b56dea26416c9cecf88b","default_changed":False}
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
