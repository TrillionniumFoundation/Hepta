"""One fixed ZIP, a controller-pinned signed envelope, one ephemeral receipt; no sockets."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

KIT = "5cae8a11b3008d9e49522c40b817616fe76ae94f1233dac6d426e3de2c504939"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
LIN = "x86_64-unknown-linux-gnu"
MAC = "arm64-apple-macos13"


def wire(d):
    return json.dumps(d, sort_keys=True, separators=(",",":"), allow_nan=False).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def openssl(tmp, *args, data=b""):
    return subprocess.check_output(["/usr/bin/openssl", *args], input=data, timeout=10,
            env=dict(PATH="/usr/bin:/bin", HOME=str(tmp), TMPDIR=str(tmp), LC_ALL="C"),
            cwd=tmp, stderr=subprocess.DEVNULL)


def decide(package):
    arch, machine = platform.system(), platform.machine()
    page = os.sysconf("SC_PAGE_SIZE")
    assert sys.byteorder=="little" and struct.calcsize("P")==8
    if (arch,machine,page)==("Linux","x86_64",4096):
        assert os.confstr("CS_GNU_LIBC_VERSION").startswith("glibc ")
        target,slot = LIN,1
    else:
        assert (arch,machine,page)==("Darwin","arm64",16384)
        assert int(platform.mac_ver()[0].split(".")[0])>=13
        target,slot = MAC,7
    assert sha(package) == KIT
    with zipfile.ZipFile(io.BytesIO(package)) as z:
        assert len(z.namelist())==len(set(z.namelist()))==10
        meta = json.loads(z.read("manifest.json"))
        assert meta["core_sha256"]==sha(z.read("program.core.hepta"))==CORE
        obj = meta["objects"][target]
        assert obj["path"]==target+".o"
        raw = z.read(obj["path"])
        assert len(raw)==obj["bytes"] and sha(raw)==obj["sha256"]
        if slot==1:
            assert raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16)==(1,62)
        else:
            assert struct.unpack_from("<II",raw)==(0xfeedfacf,0x100000c)
            assert struct.unpack_from("<I",raw,12)==(1,)
    return dict(slot=slot,target=target,os=arch,arch=machine,page=page,object=sha(raw),
                bytes=len(raw),core=CORE,decision="review_only",executed=False,installed=False)


def respond(tmp, q, publisher, endpoint):
    assert set(q)=={"body","public","signature","package"}
    pub = base64.b64decode(q["public"], validate=True)
    assert sha(pub)==publisher
    body = q["body"]
    assert set(body)=={"scope","peer","issue","until","nonce","sha256"}
    assert body["scope"]=="hia.signed-object-review.v1" and body["peer"]==endpoint
    assert body["sha256"]==KIT and len(bytes.fromhex(body["nonce"]))==32
    assert body["until"]-body["issue"]==600
    assert body["issue"]<=int(time.time())<body["until"]
    (tmp/"controller.pem").write_bytes(pub)
    (tmp/"approval.der").write_bytes(base64.b64decode(q["signature"],validate=True))
    openssl(tmp,"dgst","-sha256","-verify","controller.pem","-signature","approval.der",data=wire(body))
    result = decide(base64.b64decode(q["package"],validate=True))
    # A new response key is bound to the operator's configured transport endpoint.
    # It cannot serve as a pre-enrolled device identity.
    openssl(tmp,"ecparam","-name","prime256v1","-genkey","-noout","-out","response.pem")
    key = openssl(tmp,"ec","-in","response.pem","-pubout")
    report = dict(selection=result,peer=endpoint,request=sha(wire(body)),publisher=publisher,
                  receiver=sha(key),observed=int(time.time()))
    assert body["issue"]<=report["observed"]<body["until"]
    signed = openssl(tmp,"dgst","-sha256","-sign","response.pem",data=wire(report))
    return dict(body=report,public=base64.b64encode(key).decode(),signature=base64.b64encode(signed).decode())


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("use Python -I -B")
    os.umask(0o077)
    raw = sys.stdin.buffer.read(32769)
    request = json.loads(raw)
    assert len(raw)<=32768 and wire(request)==raw
    with tempfile.TemporaryDirectory() as folder:
        reply = respond(Path(folder), request, sys.argv[1], sys.argv[2])
    print(wire(reply).decode())
