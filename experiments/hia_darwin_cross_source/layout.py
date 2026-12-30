# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent fixed host and six-target command layouts."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
from struct import pack, pack_into, unpack_from
import sys

HERE = Path(__file__).resolve().parent
TAG = b"HIACRS05"
ROLES = "route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback".split()


def need(test, what):
    if not test:
        raise ValueError(what)


def digest(data):
    return sha256(data).hexdigest()


def split(stream):
    pieces = re.split(rb"(?<=\n)(?=hia-asm\.v1 )",stream)
    need(len(pieces) == 11 and stream.endswith(b"\n"),"source framing")
    return pieces


def layout(older,got,work):
    spec = importlib.util.spec_from_file_location("cross_macho",older/"mach.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.GOT, module.DATA, module.STUBS, module.WORK = got, got+16384, got-64, work
    return module


def compiler_layout(older):
    return layout(older,0x340000,106<<20)


def cross_layout(older):
    return layout(older,0x680000,22<<20)


def frame(sources):
    need(len(sources) == 17 and max(map(len,sources)) <= 1<<20,"component lengths")
    return TAG+b"".join(pack("<Q",len(raw))+raw for raw in sources)


def model(older, codes, stub):
    mach = cross_layout(older)
    prefix = json.loads((HERE/"cross.json").read_bytes())
    at = mach.TEXT+4*len(prefix)
    first = at+len(codes[0])-2176
    cursor = at+len(codes[0])
    need(first > at and first % 4 == 0 and len(stub) == 2176,"ABI table")
    controller = bytearray(codes[0])
    controller[-2176:] = stub
    for i,code in enumerate(codes[1:]):
        pc = first+136*i+100
        need(unpack_from("<I",stub,136*i+100)[0] == 0x94000000, "placeholder")
        pack_into("<I",controller,pc-at,0x94000000 | ((cursor-pc)//4))
        cursor += len(code)
    # mach.image's reference requires eleven argument chunks. The cross
    # startup contains no symbolic module BL. The dispatcher links all 16.
    return mach.image(prefix,[controller]+codes[1:10]+[b"".join(codes[10:])])
