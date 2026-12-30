"""Common test setup shared by both build hosts."""
from pathlib import Path
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SDK = HERE.parent/"hia_portable_sdk_corpus"
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(SDK))
import collect
import verify
from collect import need, sha


def inputs(path):
    wire = path.read_bytes()
    need(sha(wire)==collect.PACKET and sha((HERE/"mix.hepta").read_bytes())==collect.SOURCE,
         "unreviewed source or packet")
    data = json.loads(wire)
    need(data["source"]==collect.SOURCE, "source identity")
    files = {k:bytes.fromhex(v) for k,v in data["files"].items()}
    code = verify.android_elf.parse(files["android.o"],["mix_bytes"])[0]["mix_bytes"]
    need(files["android.o"]==files["linux.o"] and sha(code)==collect.ARM64,"ARM ELF disagreement")
    for key,sdk in (("macos","macosx"),("ios","iphoneos")):
        symbol = verify.inspect(files[key+".o"], sdk, 1)[0]["_mix_bytes"]
        need(symbol==code,"Mach-O disagreement")
    return files, code


def setup(tmp, files):
    work = Path(tmp).resolve()
    print("private build directory",work,file=sys.stderr)
    for k,v in files.items():
        (work/k).write_bytes(v)
    (work/"identity.h").write_text('#define HIA_SOURCE "'+collect.SOURCE+'"\n'+
                                   '#define HIA_ARM64 "'+collect.ARM64+'"\n')
    for name in ("probe.c","probe.h"):
        (work/name).write_bytes((HERE/name).read_bytes())
    return work


def runner(work, java=None):
    env = dict(PATH="/usr/bin:/bin:/usr/sbin:/sbin",HOME=str(work),TMPDIR=str(work),LC_ALL="C",
               CLANG_MODULE_CACHE_PATH=str(work/"modules"))
    if java:
        env["JAVA_HOME"]=str(java)
        env["ANDROID_USER_HOME"]=str(work/"dotandroid")
    def run(*cmd, expected=0):
        proc = subprocess.run(cmd, cwd=work, env=env, capture_output=True, stdin=subprocess.DEVNULL,
                              timeout=120)
        if proc.returncode!=expected:
            raise RuntimeError((Path(cmd[0]).name,proc.returncode,
                                (proc.stderr+proc.stdout).decode(errors="replace")[:1200]))
        return proc.stdout
    return run


def flags(target):
    return ["-std=c11","-Wall","-Wextra","-Werror","-O2",'-DHIA_TARGET="'+target+'"']
