"""Cross-compile independent Win64 diagnostic, never execute it."""
from pathlib import Path
import argparse,hashlib,json,subprocess,shutil
sha=lambda b:hashlib.sha256(b).hexdigest()
HERE=Path(__file__).resolve().parent
GCC="76446a0727ded3cc9ff237da04c7a03d6ff68722cf28c05b757ef35e34f24d6a"
CC1="56990186336b742830bd14ec04001ef8d1d5a012634f4ddc8cdf360b30ce290a"
AS="801ba3dac10665f1260abd8f09e0eac97423ad53767e3085651eb9f61ac88907"
OBJDUMP="c93bc81fc305affa6175ae701b649ce3963bb325b722f8be57d648d716d5ae5c"
IMAGE="ced53244bf76478ddd042a22df572eadcbbad085009c8b51487523529912ab24"
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--tool-root",type=Path,required=True);a.add_argument("--output",type=Path,required=True)
    n=a.parse_args();out=n.output.resolve();root=n.tool_root.resolve()/"usr";assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    gcc=root/"bin/x86_64-w64-mingw32-gcc-posix";cc1=root/"lib/gcc/x86_64-w64-mingw32/14-posix/cc1";asm=root/"bin/x86_64-w64-mingw32-as";objdump=root/"bin/x86_64-w64-mingw32-objdump"
    assert tuple(sha(p.read_bytes()) for p in (gcc,cc1,asm,objdump))==(GCC,CC1,AS,OBJDUMP)
    out.mkdir();image=out/"observer.exe";src=HERE/"observer.c";observer=HERE/"observer.S"
    r=subprocess.run([str(gcc),"-std=c11","-O2","-Wall","-Wextra","-Werror","-fno-builtin","-municode","-Wl,--no-insert-timestamp","-o",str(image),str(src),str(observer)],capture_output=True,timeout=60)
    (out/"build.stdout").write_bytes(r.stdout);(out/"build.stderr").write_bytes(r.stderr)
    assert r.returncode==0 and not r.stdout and not r.stderr and sha(image.read_bytes())==IMAGE
    p=subprocess.run([str(objdump),"-p",str(image)],capture_output=True,check=True,timeout=30).stdout.decode()
    names=("FreeLibrary","GetProcAddress","LoadLibraryExW","RtlLookupFunctionEntry","SetDefaultDllDirectories","VirtualAlloc","VirtualProtect","VirtualQuery")
    assert all(n in p for n in names) and "DLL Name: KERNEL32.dll" in p and "DLL Name: msvcrt.dll" in p
    begin=p.index("000000014000d0f0 (rva: 0000d0f0): 00000001400025a0 - 0000000140002921")
    end=p.index("000000014000d130",begin)
    unwind=p[begin:end];assert "Nbr codes: 30, Prologue size: 0x72" in unwind and all("save xmm"+str(i) in unwind for i in range(6,16)) and "alloc large area: rsp = rsp - 0x118" in unwind
    report={"observer_sha256":IMAGE,"observer_bytes":len(image.read_bytes()),"source_c_sha256":sha(src.read_bytes()),"source_assembly_sha256":sha(observer.read_bytes()),"gcc_sha256":GCC,"cc1_sha256":CC1,"assembler_sha256":AS,"objdump_sha256":OBJDUMP,"actual_cross_compile_exit":0,"actual_stdout_bytes":0,"actual_stderr_bytes":0,"observed_import_dlls":["KERNEL32.dll","msvcrt.dll"],"actual_required_windows_imports":list(names),"actual_observer_unwind_begin_rva":9632,"actual_observer_unwind_end_rva":10529,"actual_observer_unwind_rva":53488,"actual_observer_unwind_codes":30,"actual_observer_frame":280,"actual_observer_saved_xmm":list(range(6,16)),"actual_windows_execution":False,"actual_wine_execution":False}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
