"""Independent retained exact selected Win64 Linux ABI rows and patched text readback."""
from pathlib import Path
import argparse,hashlib,json,struct
from audit_object import parse,wrappers
from audit_pe import verify_pe
sha=lambda b:hashlib.sha256(b).hexdigest()
RAW="c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21"
DESC="985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8"
OBJECT="ae353d11fb2cf9e35bbc7b9f1166361f073366331ccc9481b8d405d014a029b7"
PE="7727224b17021ef5dd9b46b9f8e57f3dbf7eb04faaa948ceeb3c2f5632e40ca1"
BRIDGES=("57f6c5f46fabde1b7b46f17b432d0ea3a803c2731aa3f8e0380615042fd96b83","bf92f782328e27841c75632ba982d0efa00d5fab9c6835f125f3fbec5152c463")
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("directory","descriptor","original-raw","retained-bridge"):a.add_argument("--"+k,type=Path,required=True)
    n=a.parse_args();d=n.directory;desc=n.descriptor.read_bytes();orig=n.original_raw.read_bytes()
    assert len(desc)==8559 and sha(desc)==DESC and sha(orig)==RAW
    obj=(d/"resource.obj").read_bytes();pe=(d/"hia_resource_win64.dll").read_bytes()
    assert sha(obj)==OBJECT and sha(pe)==PE and sha(n.retained_bridge.read_bytes())==BRIDGES[0] and sha((d/"bridge-rebuild.so").read_bytes())==BRIDGES[1]
    text,funcs,rel=parse(obj);wrappers(text,funcs,rel);verify_pe(obj,pe)
    definitions={name:begin for name,begin,*_ in funcs};abort=(len(text)+15)&-16
    results=[]
    for i,tag in enumerate(("linux-actual","linux-actual-rebuilt")):
        root=d/tag;raw=(root/"actual.bin").read_bytes();resolved=(root/"resolved-text.bin").read_bytes();report=json.loads((root/"report.json").read_bytes())
        assert len(raw)==34480 and raw==orig and raw[:16]==b"HRSCV801"+struct.pack("<Q",1077)
        rows=list(struct.iter_unpack("<4Q",raw[16:]));assert rows[:2]==[(0,0,8559,1),(1,0,1070,1)]
        recovered=bytearray()
        for idx,(kind,index,w,abi) in enumerate(rows[2:1072]):
            assert (kind,index,abi)==(2,idx,1) and w.to_bytes(8,"little")==desc[idx*8:idx*8+8].ljust(8,b"\0")
            recovered.extend(w.to_bytes(8,"little"))
        assert rows[1072:]==[(2,j,0,1) for j in (1070,1071,1<<32,1<<63,(1<<64)-1)] and recovered[:8559]==desc and recovered[8559:]==b"\0"
        patched=bytearray(resolved);assert len(patched)==len(text)
        for at,(target,kind) in rel.items():
            assert kind==4 and at+4+struct.unpack_from("<i",patched,at)[0]==(definitions[target] if target in definitions else abort)
            patched[at:at+4]=bytes(4)
        assert patched==text
        assert report["actual_calls"]==1077 and report["actual_bridge_sha256"]==BRIDGES[i] and report["actual_raw_sha256"]==RAW and report["actual_resolved_text_sha256"]==sha(resolved) and report["actual_microsoft_eight_gpr_full_xmm6_15_rsp_home_stack_df_mxcsr_x87_checks"]==1077 and report["actual_runtime_stats_zero_all_calls"] and report["exact_full_RX_mapping_before_after_each"] and report["actual_own_mapping_cleanup"]
        results.append({"actual_bridge_sha256":BRIDGES[i],"actual_raw_sha256":RAW,"all_original_rows":len(rows),"reconstructed_descriptor_sha256":sha(recovered[:8559]),"exact_zero_padding":True,"resolved_text_sha256":sha(resolved),"actual_all_rel32_bound":len(rel),"actual_nonrelocation_bytes":len(text)-4*len(rel),"actual_linux_microsoft_abi":True,"actual_windows_or_wine_execution":False})
    assert (d/"linux-actual/resolved-text.bin").read_bytes()==(d/"linux-actual-rebuilt/resolved-text.bin").read_bytes()
    print(json.dumps({"original_source_head":"a16ecafb4025e565d4a2876aa7f4099faab98339","original_raw_public_blob":"737596b6932ae1f62ff3036f93d474f87d641dcf","actual_raw_equal_to_original_linux_mac_android":True,"readback_runs":results,"all_rows_each_recovered":1077,"exact_pe_static_verified":True,"readback_no_target_execution":True,"production":False},sort_keys=True))
if __name__=="__main__":main()
