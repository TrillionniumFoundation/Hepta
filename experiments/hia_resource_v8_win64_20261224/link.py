"""Exact genuine Windows CRT static PE link, no PE execution."""
from pathlib import Path
import argparse,json,hashlib,subprocess,shutil
from audit_pe import verify_pe
sha=lambda b:hashlib.sha256(b).hexdigest()
OBJ="ae353d11fb2cf9e35bbc7b9f1166361f073366331ccc9481b8d405d014a029b7"
PE="7727224b17021ef5dd9b46b9f8e57f3dbf7eb04faaa948ceeb3c2f5632e40ca1"
LD="0c148dc7747b42ec870be570cf167efda629e9518554a6a50ef6e35876ce9a8a"
CRT="da905cfd203c9b0217feacfcb8fce727c61e2375591c37d7b1ff7c3d392841bf"
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("object","tool-root","output"):a.add_argument("--"+k,type=Path,required=True)
    n=a.parse_args();root=n.tool_root.resolve()/"usr";out=n.output.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    ld=root/"bin/x86_64-w64-mingw32-ld";crt=root/"x86_64-w64-mingw32/lib/libmsvcrt.a";raw=n.object.read_bytes();assert (sha(raw),sha(ld.read_bytes()),sha(crt.read_bytes()))==(OBJ,LD,CRT)
    out.mkdir();defs=out/"exports.def";defs.write_text("LIBRARY hia_resource_win64\nEXPORTS\n source_plan_byte_length\n source_plan_word_count\n source_plan_word\n")
    dll=out/"hia_resource_win64.dll"
    p=subprocess.run([str(ld),"--dll","--entry","0","--no-insert-timestamp","--dynamicbase","--nxcompat","--exclude-all-symbols","-o",str(dll),str(n.object.resolve()),str(defs),str(crt)],capture_output=True,timeout=60)
    (out/"link.stdout").write_bytes(p.stdout);(out/"link.stderr").write_bytes(p.stderr)
    assert p.returncode==0 and not p.stdout and not p.stderr and sha(dll.read_bytes())==PE
    report=verify_pe(raw,dll.read_bytes());report.update({"official_ld_sha256":LD,"official_crt_import_library_sha256":CRT,"actual_link_exit":0,"actual_stdout_bytes":0,"actual_stderr_bytes":0,"actual_pe_execution":False});(out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
