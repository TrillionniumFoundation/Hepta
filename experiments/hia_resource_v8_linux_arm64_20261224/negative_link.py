"""Independent actual supplied ELF mutation refusals, no code execution."""
from pathlib import Path
import argparse,json,struct
from audit_link import audit,Elf
def main():
    a=argparse.ArgumentParser();a.add_argument("object",type=Path);a.add_argument("dso",type=Path);n=a.parse_args()
    raw=n.object.read_bytes();linked=n.dso.read_bytes();audit(raw,linked)
    elf=Elf(linked,3);o=Elf(raw,1);text=elf.by_name[".text"][1];plt=elf.by_name[".plt"][1];versions=elf.by_name[".gnu.version"][1]
    rel=o.relocs(".rela.text",o.symbols);internal=next(x for x,(kind,name,addend) in rel.items() if name in o.defs)
    targets={"actual-body":text[4],"actual-internal-bl":text[4]+internal,"actual-plt":plt[4]+32,
             "actual-import-version":versions[4]+2}
    rows=[]
    for name,at in targets.items():
        b=bytearray(linked);b[at]^=1
        try:audit(raw,bytes(b))
        except Exception as e:rows.append({"mutation":name,"actual_offset":at,"refused":True,"reason":str(e)})
        else:raise ValueError("mutation unexpectedly admitted "+name)
    print(json.dumps({"actual_controls":rows,"all_refused":True,"mutants_executed":False},sort_keys=True))
if __name__=="__main__":main()
