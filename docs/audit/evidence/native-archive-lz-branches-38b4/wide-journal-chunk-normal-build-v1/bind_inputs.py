from pathlib import Path
import hashlib,json,os
HERE=Path(__file__).resolve().parent
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def main():
 restored=json.loads((HERE/"RESTORED_INPUTS.json").read_bytes());r={Path(x["path"]).name:Path(x["path"]) for x in restored["rows"]}
 b=(HERE.parent/"candidate.core.json").read_bytes();assert b[-1:]==b"\n"
 q=HERE/"candidate.canonical.json";q.open("xb").write(b[:-1]);q.chmod(0o400)
 paths={"assembly":r["hia-seed-assembly"],"projector":r["hia-seed-projector"],"backend":r["seed-cold-bulk-word.tool"],"packer":r["cold_qualification_driver_packer-v1.tool"],"sha256":r["tmp-cold-sha256-flat"],"original_driver":r["hia-cold-qualification-driver"],"original_core":r["031-cold_qualification_driver-core.stdout.bin"],"original_projected":r["032-cold_qualification_driver-project.stdout.bin"],"original_flat":r["033-cold_qualification_driver-flat-cold-bulk-word.stdout.bin"],"original_pack_input":r["038-current-qualification-driver.stdin.bin"],"original_hia":HERE.parent/"original.hepta","candidate_hia":HERE.parent/"candidate.hepta","candidate_core":q,"producer_report":HERE/"ORIGINAL_NORMAL_REPORT.json","restore_metadata":HERE/"RESTORED_INPUTS.json","source_controls":HERE.parent/"SOURCE_CONTROLS.json","normal_author_baseline":HERE.parent/"BASELINE.json"}
 inputs={name:{"path":str(path),**pin(path.read_bytes())} for name,path in paths.items()}
 sources={n:pin((HERE/n).read_bytes()) for n in ("phase.py","phase_entry.py","process_owner.py","observation_io.py")}
 assert sources["process_owner.py"]["git_blob"]=="6f600ab75894859b9840c0311cc8891a67b6c53a"
 assert sources["observation_io.py"]["git_blob"]=="e05f32426fd720e2141bb1f918d1bfe2aa29ed3e"
 config={"schema":"hepta.private-wide-chunks.normal-build-inputs.v1","source_head":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0","normal_run":49740569038,"normal_artifact":16971802547,"native_calls":8,"per_call_seconds":30,"qualification_seconds":180,"cleanup_seconds":3,"projection_header_words":restored["projection_header_words"],"sources":sources,"inputs":inputs,"original_normal_qualification_transferred":False,"native_driver_execution":False,"whole_cold_qualified":False}
 raw=(json.dumps(config,indent=2,sort_keys=True)+"\n").encode();(HERE/"INPUTS.json").open("xb").write(raw)
 parent=(HERE/"observe_unbound.py").read_text();assert parent.count("INPUT_PIN=None")==1
 parent=parent.replace("INPUT_PIN=None","INPUT_PIN="+repr(pin(raw)),1);(HERE/"observe.py").open("x").write(parent)
 result={"config":pin(raw),"phase":sources["phase.py"],"outer":pin(parent.encode()),"entry":sources["phase_entry.py"],"inputs":len(inputs),"input_bytes":sum(x["bytes"] for x in inputs.values()),"native_calls_executed":0}
 (HERE/"BINDING.json").open("x").write(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
