"""Mutation tests of supplied actual PE bytes; no image execution."""
from pathlib import Path
import argparse,json,struct
from audit_pe import verify_pe,sha
from build import OBJECT,PE
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("object",type=Path);a.add_argument("pe",type=Path);n=a.parse_args()
    raw=n.object.read_bytes();b=n.pe.read_bytes()
    if (sha(raw),sha(b))!=(OBJECT,PE):
        raise ValueError("negative controls require the exact original object and PE")
    r=verify_pe(raw,b)
    e=struct.unpack_from("<I",b,60)[0];ob=e+24;ns=struct.unpack_from("<H",b,e+6)[0];opt=struct.unpack_from("<H",b,e+20)[0]
    sections={}
    for i in range(ns):
        p=ob+opt+40*i;name,vs,va,rs,off,*_=struct.unpack_from("<8sIIIIIIHHI",b,p);sections[name.rstrip(b"\0").decode()]=(p,va,off)
    def fileoff(rva):
        for p,va,off in sections.values():
            if va<=rva<va+struct.unpack_from("<I",b,p+8)[0]:return off+rva-va
        raise ValueError("unknown RVA")
    p,va,off=sections[".text"];_,_,pd=sections[".pdata"];_,_,xd=sections[".xdata"];_,_,idat=sections[".idata"];_,_,edata=sections[".edata"]
    eat=struct.unpack_from("<I",b,edata+28)[0]
    controls={"changed-body":off,"changed-unwind-rva":pd,"changed-unwind-code":xd+4,
              "changed-crt-thunk":fileoff(r["actual_thunk_rvas"]["calloc"])+2,"wrong-import-name":b.index(b"msvcrt.dll\0"),
              "changed-initial-iat":fileoff(r["named_import_iat_rvas"]["memcpy"]),
              "section-rwx":p+39,"wrong-export-rva":fileoff(eat)}
    rows=[]
    for name,at in controls.items():
        q=bytearray(b);q[at]^=0x80 if name=="section-rwx" else 1
        try:verify_pe(raw,bytes(q))
        except (ValueError,UnicodeError,struct.error) as ex:rows.append({"mutation":name,"file_offset":at,"refused":True,"reason":str(ex)})
        else:raise AssertionError("mutation admitted: "+name)
    print(json.dumps({"controls":rows,"all_refused":True,"image_executed":False},sort_keys=True))
if __name__=="__main__":main()
