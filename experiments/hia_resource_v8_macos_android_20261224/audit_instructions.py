"""Independent complete objdump decode of fresh ELF and identical Mach-O text."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,re,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from object_rows import bind
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--directory",type=Path,required=True);a.add_argument("--tool-root",type=Path,required=True);n=a.parse_args()
    root=n.tool_root.resolve()/"usr";objdump=root/"bin/aarch64-linux-gnu-objdump";d=n.directory
    raw=(d/"android-resource.o").read_bytes();macro=(d/"macos-resource.o").read_bytes()
    rr,_=bind(raw,"aarch64-linux-android");mr,_=bind(macro,"arm64-apple-macos13");assert rr==mr
    b=subprocess.check_output([str(objdump),"-d",str(d/"android-resource.o")],env=dict(os.environ,LD_LIBRARY_PATH=str(root/"lib/x86_64-linux-gnu")),timeout=30).decode()
    decoded=[]
    for line in b.splitlines():
        m=re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)$",line)
        if m:decoded.append((int(m.group(1),16),int(m.group(2),16),m.group(3)))
    text=rr[0];assert len(decoded)==len(text)//4 and all((at,word)==(i*4,struct.unpack_from("<I",text,i*4)[0]) for i,(at,word,_) in enumerate(decoded))
    assert all(not re.search(r"\b[wx]18\b",instruction.split("//",1)[0]) and not instruction.startswith((".inst",".word","undefined")) for _,_,instruction in decoded)
    print(json.dumps({"actual_decoded_words":len(decoded),"actual_text_sha256":sha(text),"actual_same_machine_text_both_targets":True,"independent_objdump_sha256":sha(objdump.read_bytes()),"actual_decoded_register_x18_absent":True,"whole_text_decode_complete":True,"whole_isa_refinement_proved":False},sort_keys=True))
if __name__=="__main__":main()
