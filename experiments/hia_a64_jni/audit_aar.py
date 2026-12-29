"""Verify the packaged example with Python's standard library, without executing library code."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

AAR = "0c92d2a5d50f0748893a8b5808d7774f680059bec2b9fd4508876e4881e5d1c8"
IMAGE = "6b442c64f78e9b6958630781b7ce7bb2378060a94a4ac9388112bb75964d52ab"
BYTECODE = "46253636db959d470da05be3eb600aa85514c9bff2c59a14ee3e8959c72a46e1"
JNI = "jni/arm64-v8a/libhiacombine.so"
CLASS = "org/hepta/hia/HiaCombine.class"


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def audit(raw):
    need(len(raw)==2726 and sha256(raw).hexdigest()==AAR,"unknown AAR")
    with ZipFile(BytesIO(raw)) as z:
        need(sorted(z.namelist())==sorted(("AndroidManifest.xml","classes.jar","R.txt",JNI,"proguard.txt")),
             "unexpected archive member")
        so = z.read(JNI)
        need(sha256(so).hexdigest()==IMAGE and so[16:20]==b"\3\0\xb7\0","AArch64 ET_DYN")
        need(so[561:599]==b"Java_org_hepta_hia_HiaCombine_combine\0","JNI name")
        need(so[656:668]==bytes.fromhex("0000018b001c4092c0035fd6"),"expected three-word fold")
        with ZipFile(BytesIO(z.read("classes.jar"))) as jar:
            need(jar.namelist()==[CLASS] and sha256(jar.read(CLASS)).hexdigest()==BYTECODE,"Java class")
    return dict(status="PASS",aar=AAR,library=IMAGE,bytecode=BYTECODE,installed=False,executed=False)


if __name__=="__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().with_name("HIA-Android-Combine.aar")
    print(json.dumps(audit(path.read_bytes()),sort_keys=True))
