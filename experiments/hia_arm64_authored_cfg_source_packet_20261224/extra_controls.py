"""Actual explicit structural capacity refusals, separate from prior duplicate-block test."""
import argparse,copy,hashlib,json,os,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
sys.path.insert(0,str(HERE.parent/"hia_arm64_authored_pure_cfg_20261224"))
from qualify import caprun
from profile import admit,fixtures
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
import importlib.util
spec=importlib.util.spec_from_file_location('native_cfg_packet_actual',HERE/'generate_actual.py');local=importlib.util.module_from_spec(spec);spec.loader.exec_module(local);PIN=local.PIN
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for k in ("tool-root","helpers","packet-build","prior","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();helpers=a.helpers.resolve();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    old=json.loads((a.prior/"refuse-too-many-blocks/input.bin").read_bytes());assert len(old["functions"][0]["blocks"])==8
    base=admit(fixtures()[0]["document"])[0].as_dict()
    cases=[]
    d=copy.deepcopy(base);b=d["functions"][0]["blocks"];b.extend(copy.deepcopy(b)*2);assert len(b)==12;cases.append(("actual-twelve-blocks",d))
    d=copy.deepcopy(base);b=d["functions"][0]["blocks"][1];b["ops"].extend(copy.deepcopy(b["ops"])*2);assert len(b["ops"])==6;cases.append(("actual-six-operations",d))
    d=copy.deepcopy(base);b=d["functions"][0]["blocks"][0];params=b["params"];params.extend([{"name":"newa","type":"u64"},{"name":"newb","type":"u64"}]);d["functions"][0]["params"]=copy.deepcopy(params);assert len(params)==5;cases.append(("actual-five-parameters",d))
    cross=root/"usr/aarch64-linux-gnu";q=root/"usr/bin/qemu-aarch64";dso=a.packet_build.resolve()/"lowerer.so";observer=helpers/"observer";libc=cross/"lib/libc.so.6";loader=cross/"lib/ld-linux-aarch64.so.1"
    assert {k:sha(v.read_bytes()) for k,v in {"packet":dso,"observer":observer,"qemu":q,"libc":libc,"loader":loader}.items()}=={k:PIN[k] for k in ("packet","observer","qemu","libc","loader")}
    out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))};rows=[]
    for name,d in cases:
        raw=json.dumps(d,sort_keys=True,separators=(",",":")).encode();f=out/name;f.mkdir();source=f/"input.bin";source.write_bytes(raw);output=f/"output.bin";ws=f/"workspace.bin";w,key=arena_sizes(len(raw),CORE_MAX_NODES,CORE_MAX_DEPTH);cap=max(MAX_PACKET_BYTES,key)
        o,g=caprun([str(q),"-cpu","max","-L",str(cross),"-E","LD_LIBRARY_PATH=/lib",str(observer),str(dso),str(source),str(output),str(ws),str(cap),str(w),"0","0",str(libc)],f,env)
        result=json.loads(o);assert result["core_u32"]==0xfffffffb and result["abi_status"]==0 and result["actual_abi_guards"] and result["source_unchanged"] and result["loaded_hia_glibc_before_after"] and result["actual_original_numeric_process_bounds"]
        assert source.read_bytes()==raw and output.stat().st_size==cap and ws.stat().st_size==w
        rows.append({"name":name,"actual_status":result["core_u32"],"actual_source_sha256":sha(raw),"actual_stdout_sha256":g["stdout_sha256"],"actual_output_sha256":sha(output.read_bytes()),"actual_workspace_sha256":sha(ws.read_bytes()),"actual_source_unchanged":True,"downstream_machine_generation":False})
    report={"prior_label_correction":"prior refuse-too-many-blocks actually contained exactly eight blocks with duplicate IDs, not capacity overflow; original genuine refusal retained","actual_extra_capacity_refusals":rows,"actual_calls":3,"all_original_limits":True,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
