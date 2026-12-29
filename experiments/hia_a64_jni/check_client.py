"""Compile a separate Java 8 caller against the exact classes.jar extracted from the sample AAR."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import argparse
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit_aar import audit
from android_reference import pin, need


def validate(aar,java):
    raw = aar.read_bytes()
    identity = audit(raw)
    with ZipFile(BytesIO(raw)) as z:
        jar = z.read("classes.jar")
    with TemporaryDirectory(prefix="hia-jni-java-") as tmp:
        work = Path(tmp)
        src = (HERE/"consumer/Client.java").read_bytes()
        (work/"Client.java").write_bytes(src)
        (work/"classes.jar").write_bytes(jar)

        def run(module,*options,fail=False):
            p = subprocess.run([java,"-m",module,*options],env={"PATH":"","LC_ALL":"C","HOME":tmp,"TMPDIR":tmp},
                               stdin=subprocess.DEVNULL,cwd=work,capture_output=True,timeout=20)
            if fail:
                need(p.returncode==1 and not p.stdout and b"cannot be applied" in p.stderr,"negative signature")
                return None
            need(not p.returncode and not p.stderr,"Java consumer tools")
            return p.stdout.decode()

        compiler = ["jdk.compiler/com.sun.tools.javac.Main","-source","8","-target","8",
                    "-Xlint:-options","-g:none","-classpath","classes.jar","Client.java"]
        run(*compiler)
        client = (work/"Client.class").read_bytes()
        code = run("jdk.jdeps/com.sun.tools.javap.Main","-s","-c","Client.class")
        field = "org/hepta/hia/HiaCombine.combine:(II)I"
        need(code.count("invokestatic")==1 and field in code and "descriptor: (II)I" in code,
             "actual invokestatic descriptor")
        binding = run("jdk.jdeps/com.sun.tools.javap.Main","-s","-c","-classpath","classes.jar",
                      "org.hepta.hia.HiaCombine")
        need("public static native int combine(int, int)" in binding and "descriptor: (II)I" in binding
             and "String hiacombine" in binding and "java/lang/System.loadLibrary:" in binding,
             "native method declaration and library name")
        (work/"Client.class").unlink()
        (work/"Client.java").write_bytes(src.replace(b"combine(left, right)",b"combine(left)"))
        run(*compiler,fail=True)
        need(not (work/"Client.class").exists(),"bad client should not compile")
    need(not work.exists(),"consumer cleanup")
    return dict(schema="hia.experimental.jni-java-consumer.v1",status="PASS",files=identity,
                java=pin(java.read_bytes()),client_source=pin(src),client_bytecode=pin(client),
                classes_jar=pin(jar),call=field,wrong_arity_rejected=True,code_executed=False,
                android_sdk_used=False,driver=pin(Path(__file__).read_bytes()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("aar",type=Path)
    cli.add_argument("java",type=Path)
    args = cli.parse_args()
    print(json.dumps(validate(args.aar,args.java.resolve(strict=True)),sort_keys=True,indent=2))
