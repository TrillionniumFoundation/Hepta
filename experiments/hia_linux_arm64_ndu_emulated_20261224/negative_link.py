"""Actual linked Linux DSO byte mutations independent refusal (never execute)."""
from pathlib import Path
import struct,json,hashlib,sys
from audit_link import audit,Elf,signed

def main():
    original=Path(sys.argv[1]).read_bytes();linked=Path(sys.argv[2]).read_bytes()
    obj=Elf(original,1);dso=Elf(linked,3);rel=obj.relocs(".rela.text",obj.symbols)
    text=dso.by_name[".text"][1];base=text[4];va=text[3]
    inside=next(k for k,v in rel.items() if v[1] in obj.defs)
    outside=next(k for k,v in rel.items() if v[1] not in obj.defs)
    w=struct.unpack_from("<I",linked,base+outside)[0];target=va+outside+4*signed(w&0x3ffffff,26)
    plt=dso.by_name[".plt"][1];stub=plt[4]+target-plt[3]
    version=dso.by_name[".gnu.version_r"][1][4]+4
    results=[]
    for label,at in (("nonreloc-body",base),("internal-BL",base+inside),("glibc-plt-BR",stub+12),("glibc-version-owner",version)):
        b=bytearray(linked);b[at]^=1
        try:audit(original,bytes(b))
        except (ValueError,AssertionError) as e:results.append({"label":label,"refused":True,"reason":str(e),"mutated_sha256":hashlib.sha256(b).hexdigest()})
        else:raise ValueError("accepted changed linked object")
    print(json.dumps(results,indent=2,sort_keys=True))
if __name__=="__main__":main()
