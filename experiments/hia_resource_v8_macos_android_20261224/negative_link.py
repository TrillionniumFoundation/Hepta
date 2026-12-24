"""Independent supplied actual object/link changed-byte refusals; no mutation execution."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import argparse,hashlib,json,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from object_rows import bind,mac_rows,need,MachO
from audit_macos import audit as mac_audit
from audit_android import audit as android_audit,Elf
sha=lambda s:hashlib.sha256(s).hexdigest()
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("directory",type=Path);a.add_argument("linux",type=Path);n=a.parse_args();root=n.directory
    linux=n.linux.read_bytes();original_rows,_=bind(linux,"aarch64-linux-android")
    allrows=[]
    for tag,target,linkfile,audit in (("macos","arm64-apple-macos13","libresource_macos.dylib",mac_audit),("android","aarch64-linux-android","libresource_android.so",android_audit)):
        obj=(root/(tag+"-resource.o")).read_bytes();linked=(root/linkfile).read_bytes();rows,_=bind(obj,target);assert rows==original_rows;audit(obj,linked)
        text,defs,calls=rows
        if tag=="macos":
            m=MachO(obj,1);off=m.sections[("__TEXT","__text")][4]
            l=MachO(linked,6);toff=l.sections[("__TEXT","__text")][4];soff=l.sections[("__TEXT","__stubs")][4]
            # LC_BUILD_VERSION minimum field byte exact relative command offset.
            p=32
            while struct.unpack_from("<I",linked,p)[0]!=0x32:p+=struct.unpack_from("<I",linked,p+4)[0]
            notebyte=p+12+2
        else:
            m=Elf(obj,1);off=m.by_name[".text"][1][4];l=Elf(linked,3);h=l.by_name[".text"][1];v=l.defs["__hia_aarch64_fn_0"][0];toff=h[4]+v-h[3]
            call=next(k for k,vv in calls.items() if vv=="abort");word=struct.unpack_from("<I",linked,toff+call)[0];imm=word&0x3ffffff;dest=v+call+4*(imm-(1<<26) if imm&(1<<25) else imm);pl=l.by_name[".plt"][1];need(pl[3]<=dest<pl[3]+pl[5],"actual abort PLT destination");soff=pl[4]+dest-pl[3];notebyte=l.by_name[".note.android.ident"][1][4]+20
        for label,at in (("raw-object-body",off),("raw-object-public-wrapper",off+defs["source_plan_word"][0])):
            changed=bytearray(obj);changed[at]^=1
            try:
                r,_=bind(bytes(changed),target);need(r==original_rows,"exact original machine text/ranges/calls")
            except Exception as e:allrows.append({"target":tag,"mutation":label,"refused":True,"reason":str(e)})
            else:raise ValueError("mutant accepted")
        at=next(k for k,v in calls.items() if v in defs)
        for label,at in (("linked-body",toff),("linked-internal-bl",toff+at),("linked-stub",soff),("linked-target-note",notebyte)):
            changed=bytearray(linked);changed[at]^=1
            try:audit(obj,bytes(changed))
            except Exception as e:allrows.append({"target":tag,"mutation":label,"refused":True,"reason":str(e)})
            else:raise ValueError("mutant accepted "+tag+" "+label)
    print(json.dumps({"actual_mutations":allrows,"all_refused":True,"mutants_executed":False},sort_keys=True))
if __name__=="__main__":main()
