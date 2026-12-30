# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Stream all bytes of a single fixed large test frame without disk spill."""
from hashlib import sha256
import os
from selectors import DefaultSelector,EVENT_READ,EVENT_WRITE
from struct import pack,unpack_from
import subprocess
from time import monotonic

M = 1<<20
CAP = 336*M
SOURCE = "eeaa7442adddf9a0057a95d08574fca5121f1d61f8daaf0f3a72e21429b248b7"
LAYOUT = "00483a4c6d9a9aed5a3c8de7d1b48b5f6691ff3fd01175c40aafa49daf660e42"
OBJ = "32fdf759f02eb12f879a285759ad203490f26e06d86e30ae3040dc6786ed1cbb"


def widen(t):
    c,a,tmp = t.c,t.a,t.tmp
    # The original 32 MiB adapter and complete image have already been checked.
    # Reuse the same bound object with a fixed 336 MiB test frame.
    row = t.records[t.active]
    c.pin(tmp/"bound.o",row["bound"])
    small = c.pin(tmp/"sample",row["linked"])
    src = c.pin(a.HERE/"caller.S",a.S).replace(b"#0x800000",b"#0x15000000")
    base = b".packet 0x1000000 (NOLOAD) : { . += "
    ld = c.pin(a.HERE/"layout.ld",a.LD).replace(base+b"0x800000;",base+b"0x15000000;")
    c.need(c.digest(src) == SOURCE and c.digest(ld) == LAYOUT,"fixed packet")
    (tmp/"caller.S").write_bytes(src)
    (tmp/"layout.ld").write_bytes(ld)
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-x","assembler","-c","caller.S","-o","caller.o"],
                   cwd=tmp,check=True,timeout=10)
    c.pin(tmp/"caller.o",OBJ)
    subprocess.run(["ld.lld-21","-m","aarch64elf","-static","-s","-z","noexecstack","--build-id=none",
                    "-T","layout.ld","caller.o","bound.o","-o","wide"],cwd=tmp,check=True,timeout=10)
    raw = (tmp/"wide").read_bytes()
    mapped = bytearray(raw)
    size = 64+2*56+40
    movz = 65536+16
    c.need(unpack_from("<Q",mapped,size)[0] == CAP,"packet mapping")
    c.need(unpack_from("<I",mapped,movz)[0] == (0xd2a00016 | ((CAP>>16)<<5)),"packet bound")
    mapped[size:size+8] = pack("<Q",32*M)
    mapped[movz:movz+4] = pack("<I",0xd2a00016 | ((32*M>>16)<<5))
    # Ignore only the unmapped section table where .packet size is duplicated.
    end, = unpack_from("<Q",small,40)
    c.need(len(small) == len(raw) and mapped[:end] == small[:end],"only two mapped changes")
    row.update(wide=c.digest(raw),packet=CAP)


def frame(a,src,out,work,status=0):
    head = pack("<II3Q",status,0x5aa5544a,len(src),len(out),len(work))
    return [memoryview(s) for s in (head,a.GUARD,src,a.GUARD,out,a.GUARD,work,a.GUARD)]


def exchange(t,inputs,expected):
    c = t.c
    exe = t.tmp/"wide"
    c.pin(exe,t.records[t.active]["wide"])
    size = sum(map(len,inputs))
    c.need(96 < size == sum(map(len,expected)) < CAP,"bounded packets")
    sent,got = sha256(),sha256()
    with DefaultSelector() as sel, subprocess.Popen(
            ["qemu-aarch64",exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            preexec_fn=c.limits,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},bufsize=0) as p:
        deadline = monotonic()+12
        try:
            for pipe,event,parts,digest in ((p.stdin,EVENT_WRITE,inputs,sent),(p.stdout,EVENT_READ,expected,got)):
                fd = pipe.fileno()
                os.set_blocking(fd,False)
                sel.register(fd,event)
                for part in parts:
                    while part:
                        c.need(sel.select(deadline-monotonic()) and monotonic() < deadline,"guest deadline")
                        block = part[:65536]
                        if event == EVENT_WRITE:
                            n = os.write(fd,block)
                            digest.update(block[:n])
                        else:
                            actual = os.read(fd,len(block))
                            n = len(actual)
                            c.need(block[:n] == actual,"full response")
                            digest.update(actual)
                        c.need(n > 0,"short packet")
                        part = part[n:]
                sel.unregister(fd)
                if event == EVENT_WRITE:
                    pipe.close()
            c.need(p.wait(timeout=deadline-monotonic()) == 0 and not p.stdout.read(1)
                   and not p.stderr.read(1),"normal completion")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return dict(request=sent.hexdigest(),response=got.hexdigest(),size=size)
