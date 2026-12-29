"""Write a deterministic offline verification ZIP from an already approved AAR."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from android_reference import archive, java, pin
from audit_aar import audit


def kit(aar):
    audit(aar)
    source = (HERE.parent/"hia_assembler_android"/"sum.hepta").read_bytes()
    if pin(source)!="9e0decfd4502c490cc746773baae2c32479d8832abf3b22020959cddfb6ca00d":
        raise ValueError("expected sum source")
    files = {"HIA-Android-Combine.aar":aar,"README.md":(HERE/"USAGE.md").read_bytes(),
             "audit_aar.py":(HERE/"audit_aar.py").read_bytes(),"sum.hepta":source,"HiaCombine.java":java(2)}
    files["SHA256SUMS"] = "".join(pin(v)+"  "+k+"\n" for k,v in sorted(files.items())).encode()
    return archive({"HIA-Android-Combine/"+key:raw for key,raw in files.items()})


if __name__=="__main__":
    result = kit(Path(sys.argv[1]).read_bytes())
    with Path(sys.argv[2]).open("xb") as stream:
        stream.write(result)
    print(pin(result),len(result))
