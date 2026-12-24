"""Exact Win64 COFF to genuine MSVCRT-importing PE DLL, no HIA body compiler."""
from pathlib import Path
import argparse,json,subprocess,hashlib,shutil
from audit_pe import verify_pe
sha=lambda b:hashlib.sha256(b).hexdigest()
OBJECT="edb4658e9dde3e705694c950de4cbd4939474488774e49cd0fd1d90018e5a262"
LINKER="0c148dc7747b42ec870be570cf167efda629e9518554a6a50ef6e35876ce9a8a"
CRT="da905cfd203c9b0217feacfcb8fce727c61e2375591c37d7b1ff7c3d392841bf"
PE="bd60d5f36792db6be4e05ab50cd6b3585c60d968f00c410996074028f7744f08"
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for x in ("object","tool-root","output"):a.add_argument("--"+x,type=Path,required=True)
    n=a.parse_args();root=n.tool_root.resolve();out=n.output.resolve()
    assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    raw=n.object.read_bytes();ld=root/"usr/bin/x86_64-w64-mingw32-ld";crt=root/"usr/x86_64-w64-mingw32/lib/libmsvcrt.a"
    assert (sha(raw),sha(ld.read_bytes()),sha(crt.read_bytes()))==(OBJECT,LINKER,CRT)
    out.mkdir();defs=out/"owner.def";defs.write_text("LIBRARY hia_ndu_win64\nEXPORTS\n final_response_owner_128k\n final_response_owner_1m\n")
    pe=out/"hia_ndu_win64.dll"
    argv=[str(ld),"--dll","--entry","0","--no-insert-timestamp","--dynamicbase","--nxcompat","--exclude-all-symbols","-o",str(pe),str(n.object.resolve()),str(defs),str(crt)]
    r=subprocess.run(argv,capture_output=True,timeout=60);(out/"link.stdout").write_bytes(r.stdout);(out/"link.stderr").write_bytes(r.stderr)
    assert r.returncode==0 and not r.stdout and not r.stderr and sha(pe.read_bytes())==PE
    report=verify_pe(raw,pe.read_bytes());report.update({"official_linker_sha256":LINKER,"official_crt_import_library_sha256":CRT,"actual_link_exit":r.returncode,"actual_link_stdout_bytes":len(r.stdout),"actual_link_stderr_bytes":len(r.stderr)})
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
