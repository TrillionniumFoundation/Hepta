"""Author the native distribution coordinator, without a hosted build driver.

The coordinator consumes the unchanged seven bootstrap seeds and the existing
native cold-build entry.  Its subprocess companion belongs to a separately
constructed frontend component set; it is not an additional trusted seed.
All eight commands are real native entries.  Each command keeps its original
business/observation budget.  There is no aggregate deadline and no shell.

This file is a development author.  The generated policy and mechanical ELF
packer are the production implementation.  Rendering them is not a claim that
the native frontend has been compiled or qualified.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP_ROOTS = (
    "hia-seed-assembly", "hia-seed-projector", "hia-seed-backend",
    "hia-seed-filter-pack", "hia-cold-qualification-driver",
    "hia-independent-subprocess", "hia-cold-process-owner",
)
FRONTEND_INPUTS = (*BOOTSTRAP_ROOTS, "hia-cold-build", "hia-subprocess-wheel")
STAGES = (
    ("bootstrap", 360, 180, 3),
    ("cold", 360, 180, 3),
    ("post-bootstrap", 360, 180, 3),
    ("ordinary-release", 1830, 1800, 3),
    ("install", 360, None, 3),
    ("verify", 360, None, 3),
    ("installed-rebuild", 1830, 1800, 3),
    ("wheel", 3600, 3600, 3),
)
PACKAGE_LIMIT = 1_073_872_896
WHEEL_NAME = "hia_core-0.3.0-py3-none-linux_x86_64.whl"
INPUT_PINS = {
    "tools/generate_hia_cold_cli.py": "9e0ff0d0619280a83edc623d1a741585ad729c702cd7bbbc643dcc889f7850ab",
    "tools/generate_hia_cold_build_entry.py": "03780d92c1670159c1f5931eb8680041a2a3de1c94aee02668c96c29a1317d5b",
    "tools/generate_hia_cold_master_common.py": "8841e374540beffa5a2b1e9ea4e0db4bdd1b44ddbb543837738af989acb725b4",
    "tools/generate_hia_release_owner.py": "f2f4279f5e7e4b5487713ef362e9f693e3f4a33a3be5965a7d5f098cd89a56a2",
    "tools/generate_hia_release_build_entry.py": "206caa6e902629c97e191ea9a76f8b65e5331b47c84971f6d7065c55fba32622",
    "tools/hia_cold_build_entry_syscalls.S": "a3b5851b8236644c1d32085815774dd032cb4f7e6871f1bf340b653a5e57a44d",
}

# The work buffer remains the existing 8 MiB cold-entry carrier workspace.
# Common I/O/SHA/path primitives own their original low offsets.  These tables
# do not overlap any live I/O scratch region.
MEMORY = {
    "control": (30000, 2048),
    "paths": (200000, 20 * 8192),
    "request": (400000, 65536),
    "program_records": (500000, 9 * 192),
    "proof_records": (530000, 64 * 192),
    "bootstrap_receipts": (580000, 8 * 128),
    "temporary_capture_pin": (608000, 192),
    "subprocess_receipt": (610000, 128),
    # HIASET01 admits 400 total members, each with its retained 384-byte row.
    # Keep the whole table below the separately live source-bootstrap records.
    "member_records": (696320, 400 * 384),
    "source_bootstrap_records": (850000, 32 * 384),
    "stage_stream_records": (880000, 8 * 432),
    "directory_records": (884000, 4 * 144),
    "constants": (900000, 65536),
    "authority": (1048576, 1048576),
    "source_manifest": (2097152, 1048576),
    "source_records": (3145728, 4096 * 256),
    "json_input": (4194304, 1048576),
    "json_nodes": (5242880, 32768 * 32),
    "tool_manifest": (6291456, 1048576),
    "final_receipt": (7340032, 262144),
    "final_readback": (7864320, 262144),
}


def _read(root: Path, name: str) -> str:
    raw = (root / name).read_bytes()
    if sha256(raw).hexdigest() != INPUT_PINS[name]:
        raise ValueError("distribution author input differs: " + name)
    return raw.decode("utf-8")


def _literal_module(text: str, name: str) -> str:
    value = ""
    assigned = False
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            if assigned:
                raise ValueError("ambiguous author source literal")
            value = ast.literal_eval(node.value)
            assigned = True
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            if not assigned or not isinstance(node.op, ast.Add):
                raise ValueError("unsupported author source extension")
            value += ast.literal_eval(node.value)
    if not assigned or not isinstance(value, str):
        raise ValueError("missing author source literal")
    return value


def _functions(text: str, names: tuple[str, ...]) -> str:
    nodes = {}
    for n in ast.parse(text).body:
        if isinstance(n, ast.FunctionDef):
            if n.name in nodes:
                raise ValueError("duplicate policy function: " + n.name)
            nodes[n.name] = ast.get_source_segment(text, n)
    return "\n\n".join(nodes[n] for n in names) + "\n"


POLICY = r'''
def advance(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 65536 or length(o) != 128 or length(w) != 8388608:
        return 0
    phase = get(w,0)
    result = get(w,8)
    if phase >= 200 and phase < 250:
        return transfer(s,o,w,phase,result)
    if phase >= 250 and phase < 300:
        return hashing(s,o,w,phase,result)
    if phase >= 300 and phase < 399:
        return paths(s,o,w,phase,result)
    if phase >= 399 and phase < 450:
        return capture(s,o,w,phase,result)
    if phase >= 480 and phase < 490:
        return sealing(s,o,w,phase,result)
    if phase >= 1200 and phase < 1400:
        return process(s,o,w,phase,result)
    if phase < 100:
        return admission(s,o,w,phase,result)
    if phase >= 1500 and phase < 1600:
        return source_custody(s,o,w,phase,result)
    if phase >= 1600 and phase < 1700:
        return job(s,o,w,phase,result)
    if phase >= 1700 and phase < 1800:
        return result_input(s,o,w,phase,result)
    if phase >= 1800 and phase < 1900:
        return receipt_admission(s,o,w,phase,result)
    if phase >= 1900 and phase < 2000:
        return finish_distribution(s,o,w,phase,result)
    return finish(o,w,65)

def ctl(w:mutbuf, index:u64) -> u64:
    return get(w,30000+index*8)

def setctl(w:mutbuf, index:u64, value:u64) -> u64:
    return put(w,30000+index*8,value)

def path(index:u64) -> u64:
    return 200000+index*8192

def program(index:u64) -> u64:
    return 500000+index*192

def evidence(index:u64) -> u64:
    return 530000+index*192

def root_record(index:u64) -> u64:
    return 884000+index*144

def root_identity_matches(w:mutbuf,index:u64) -> u64:
    row = root_record(index)
    if getn(w,1224,4) & 61440 != 16384:
        return 0
    if index < 3:
        return choose(same(w,row,1200,56) != 0 and same(w,row+88,1288,32) != 0,1,0)
    return choose(same(w,row,1200,16) != 0 and same(w,row+24,1224,12) != 0,1,0)

def source_row(index:u64) -> u64:
    return 3145728+index*256

def const(index:u64) -> u64:
    return 900000+index*256

def zlen(w:mutbuf, at:u64, limit:u64) -> u64:
    i = 0
    while i < limit:
        if byte(w,at+i) == 0:
            return i
        i = i+1
    return limit

def nonzero(w:mutbuf, at:u64) -> u64:
    return choose((get(w,at)|get(w,at+8)|get(w,at+16)|get(w,at+24)) != 0,1,0)

def fill_range(w:mutbuf, at:u64, n:u64, value:u64) -> u64:
    i = 0
    while i < n:
        store(w,at+i,value)
        i = i+1
    return 0

def ascii_path(w:mutbuf, at:u64, n:u64, absolute:u64) -> u64:
    if n == 0 or n > 8191 or (absolute == 1 and byte(w,at) != 47):
        return 0
    start = absolute
    i = start
    while i <= n:
        if i == n or byte(w,at+i) == 47:
            size = i-start
            if size == 0 or size > 255:
                return 0
            if size == 1 and byte(w,at+start) == 46:
                return 0
            if size == 2 and byte(w,at+start) == 46 and byte(w,at+start+1) == 46:
                return 0
            start = i+1
        elif byte(w,at+i) < 32 or byte(w,at+i) > 126:
            return 0
        i = i+1
    return 1

def append_path(w:mutbuf, target:u64, parent:u64, name:u64) -> u64:
    a = zlen(w,parent,8192)
    b = zlen(w,name,8192)
    if a == 0 or b == 0 or a+b+1 > 8191:
        return 0
    copyw(w,target,parent,a)
    store(w,target+a,47)
    copyw(w,target+a+1,name,b+1)
    return ascii_path(w,target,a+b+1,1)

def nested(w:mutbuf, parent:u64, child:u64) -> u64:
    a = zlen(w,parent,8192)
    b = zlen(w,child,8192)
    if a > b or same(w,parent,child,a) == 0:
        return 0
    return choose(a == b or byte(w,child+a) == 47,1,0)

def parse_arguments(s:readbuf,w:mutbuf) -> u64:
    argc = uint(s,8,8)
    if uint(s,0,8) != @ARGV@ or (argc != 9 and argc != 10 and argc != 11):
        return 0
    at = 304
    i = 0
    while i < argc:
        if at > 65527:
            return 0
        n = uint(s,at,8)
        if n == 0 or n > 8191 or n > 65527-at or byte(s,at+8+n) != 0:
            return 0
        if i != 0:
            if i & 1 != 0:
                index = (i-1)//2
                if argc == 10 and i == 9:
                    index = 142
                if n != zlen(w,const(index),256) or same_input(s,w,at+8,const(index),n) == 0:
                    return 0
            else:
                index = i//2-1
                copy_input(s,w,path(index),at+8,n+1)
                if ascii_path(w,path(index),n,1) == 0:
                    return 0
        at = at+n+9
        i = i+1
    setctl(w,0,choose(argc == 11,1,0))
    setctl(w,90,choose(argc == 10,1,0))
    i = 0
    while i < 4:
        j = i+1
        while j < 4:
            if nested(w,path(j),path(i)) != 0:
                return 0
            if nested(w,path(i),path(j)) != 0:
                if i != 0:
                    return 0
                if j != 1 and j != 2:
                    return 0
            j = j+1
        i = i+1
    if argc == 11:
        i = 0
        while i < 4:
            if nested(w,path(i),path(4)) != 0 or nested(w,path(4),path(i)) != 0:
                return 0
            i = i+1
    i = 0
    while i < 9:
        copy_input(s,w,program(i)+16,16+i*32,32)
        if nonzero(w,program(i)+16) == 0:
            return 0
        i = i+1
    return 1

def admission(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if p == 0:
        constants(w)
        if parse_arguments(s,w) == 0:
            return finish(o,w,64)
        return call(o,w,1,436,3,4294967295,4,0,0,0,0)
    if failed(r):
        return finish(o,w,74)
    if p == 1:
        return call(o,w,2,39,0,0,0,0,0,0,0)
    if p == 2:
        put(w,2008,r)
        return call(o,w,3,107,0,0,0,0,0,0,0)
    if p == 3:
        put(w,2000,r)
        return call(o,w,4,95,63,0,0,0,0,0,0)
    if p == 4:
        return call(o,w,5,157,36,1,0,0,0,0,0)
    if p == 5:
        return open_path(s,o,w,path(0),zlen(w,path(0),8192),18446744073709551516,0,6)
    if p == 6:
        setctl(w,1,get(w,2592))
        return call(o,w,21,5,ctl(w,1),1200,0,0,0,0,12)
    if p == 21:
        if getn(w,1224,4) & 61440 != 16384:
            return finish(o,w,65)
        copyw(w,root_record(0),1200,144)
        return open_path(s,o,w,path(1),zlen(w,path(1),8192),18446744073709551516,0,7)
    if p == 7:
        setctl(w,2,get(w,2592))
        return call(o,w,22,5,ctl(w,2),1200,0,0,0,0,12)
    if p == 22:
        if getn(w,1224,4) & 61440 != 16384:
            return finish(o,w,65)
        copyw(w,root_record(1),1200,144)
        return open_path(s,o,w,path(2),zlen(w,path(2),8192),18446744073709551516,0,8)
    if p == 8:
        setctl(w,3,get(w,2592))
        return call(o,w,23,5,ctl(w,3),1200,0,0,0,0,12)
    if p == 23:
        if getn(w,1224,4) & 61440 != 16384:
            return finish(o,w,65)
        copyw(w,root_record(2),1200,144)
        return open_path(s,o,w,path(3),zlen(w,path(3),8192),18446744073709551516,2,9)
    if p == 9:
        setctl(w,4,get(w,2592))
        return call(o,w,10,5,ctl(w,4),1200,0,0,0,0,12)
    if p == 10:
        if getn(w,1224,4) & 65535 != 16832 or getn(w,1228,4) != get(w,2000):
            return finish(o,w,65)
        copyw(w,root_record(3),1200,144)
        i = 5
        while i < 13:
            if append_path(w,path(i),path(3),const(5+i)) == 0:
                return finish(o,w,65)
            i = i+1
        if ctl(w,0) == 0:
            if append_path(w,path(4),path(3),const(19)) == 0:
                return finish(o,w,65)
        if append_path(w,path(13),path(4),const(20)) == 0 or append_path(w,path(14),path(4),const(21)) == 0:
            return finish(o,w,65)
        setctl(w,5,0)
        return resume(s,o,w,11)
    if p == 11:
        i = ctl(w,5)
        if i == 9:
            return start_capture(s,o,w,0,0,0,4194304,320,0,1,13)
        base = choose(i == 8,ctl(w,3),ctl(w,2))
        return start_capture(s,o,w,const(40+i),zlen(w,const(40+i),256),base,67108864,320,program(i)+16,0,12)
    if p == 12:
        i = ctl(w,5)
        if get(w,2312) == 0 or getn(w,18024,4) & 18 != 0:
            return finish(o,w,65)
        put(w,program(i),get(w,2320))
        put(w,program(i)+8,get(w,2312))
        copyw(w,program(i)+48,18000,144)
        setctl(w,5,i+1)
        return resume(s,o,w,11)
    if p == 13:
        save_capture(w,evidence(17))
        setctl(w,10,0)
        return audit_file(s,o,w,const(190),zlen(w,const(190),256),ctl(w,3),4194304,evidence(18),evidence(17)+16,17)
    if p == 17:
        if get(w,evidence(18)+8) != get(w,evidence(17)+8) or get(w,evidence(18)+64) != 1:
            return finish(o,w,65)
        return call(o,w,18,3,get(w,evidence(17)),0,0,0,0,0,0)
    if p == 18:
        return start_capture(s,o,w,const(30),zlen(w,const(30),256),ctl(w,1),1048576,256,0,0,14)
    if p == 14:
        setctl(w,6,get(w,2312))
        return reading(o,w,get(w,2320),1048576,get(w,2312),0,15)
    if p == 15:
        if authority(w) == 0:
            return finish(o,w,65)
        return call(o,w,16,3,get(w,2320),0,0,0,0,0,0)
    if p == 16:
        setctl(w,8,0)
        setctl(w,9,32)
        put(w,2097152,@MANIFEST@)
        put(w,2097160,ctl(w,7))
        put(w,2097168,1)
        put(w,2097176,0)
        setctl(w,10,0)
        setctl(w,85,0)
        return resume(s,o,w,1500)
    return finish(o,w,65)

def authority(w:mutbuf) -> u64:
    n = ctl(w,6)
    if n < 40 or n > 1048576 or get(w,1048576) != @AUTHORITY@ or get(w,1048584) != 1 or get(w,1048600) != 0:
        return 0
    count = get(w,1048592)
    if count == 0 or count > 4096:
        return 0
    at = 1048608
    end = 1048576+n
    i = 0
    required = 0
    while i < count:
        if at > end or end-at < 9:
            return 0
        size = get(w,at)
        if size == 0 or size > 4095 or size > end-at-8 or ascii_path(w,at+8,size,0) == 0:
            return 0
        if i != 0 and lexical(w,get(w,source_row(i-1)),get(w,source_row(i-1)+8),at+8,size) == 0:
            return 0
        put(w,source_row(i),at+8)
        put(w,source_row(i)+8,size)
        if size == zlen(w,const(30),256) and same(w,at+8,const(30),size) != 0:
            required = required | 1
        if size == zlen(w,const(141),256) and same(w,at+8,const(141),size) != 0:
            required = required | 2
        after = at+8+((size+7)&18446744073709551608)
        if after > end or zeros(w,at+8+size,after-at-8-size) == 0:
            return 0
        at = after
        i = i+1
    setctl(w,7,count)
    return choose(at == end and required == 3,1,0)

def audit_file(s:readbuf,o:mutbuf,w:mutbuf,name:u64,n:u64,base:u64,limit:u64,record:u64,expected:u64,after:u64) -> u32:
    setctl(w,11,limit)
    setctl(w,12,record)
    setctl(w,13,expected)
    setctl(w,14,after)
    setctl(w,65,name)
    setctl(w,66,n)
    setctl(w,67,base)
    return open_path(s,o,w,name,n,base,1,1510)

def source_custody(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1500:
        if ctl(w,8) == ctl(w,7):
            if ctl(w,10) == 0:
                setctl(w,15,0)
                return resume(s,o,w,1600)
            return resume(s,o,w,1910)
        row = source_row(ctl(w,8))
        copyw(w,path(19),get(w,row),get(w,row+8))
        store(w,path(19)+get(w,row+8),0)
        return audit_file(s,o,w,path(19),get(w,row+8),ctl(w,1),67108864,row+16,choose(ctl(w,10) == 0,0,row+32),1501)
    if p == 1501:
        row = source_row(ctl(w,8))
        if ctl(w,10) == 0:
            at = ctl(w,9)
            n = get(w,row+8)
            if at > 1048576 or n+48 > 1048576-at:
                return finish(o,w,65)
            put(w,2097152+at,n)
            put(w,2097160+at,get(w,row+24))
            copyw(w,2097168+at,row+32,32)
            copyw(w,2097200+at,get(w,row),n)
            setctl(w,9,at+48+n)
            size = get(w,row+24)
            if ctl(w,85) > 2147483648-size:
                return finish(o,w,65)
            setctl(w,85,ctl(w,85)+size)
        setctl(w,8,ctl(w,8)+1)
        return resume(s,o,w,1500)
    if p == 1510:
        setctl(w,16,get(w,2592))
        return call(o,w,1511,5,ctl(w,16),1200,0,0,0,0,12)
    if p == 1511:
        if getn(w,1224,4) & 61440 != 32768 or get(w,1216) == 0 or get(w,1248) > ctl(w,11):
            return finish(o,w,65)
        if ctl(w,12) >= 3145728 and get(w,1216) != 1:
            return finish(o,w,65)
        copyw(w,18000,1200,144)
        setctl(w,17,get(w,1248))
        return hash_view(o,w,ctl(w,16),0,ctl(w,17),1512)
    if p == 1512:
        copyw(w,19000,4096,32)
        if ctl(w,13) != 0 and same(w,19000,ctl(w,13),32) == 0:
            return finish(o,w,65)
        return call(o,w,1513,5,ctl(w,16),1200,0,0,0,0,12)
    if p == 1513:
        if same(w,1200,18000,56) == 0 or same(w,1288,18088,32) == 0:
            return finish(o,w,65)
        row = ctl(w,12)
        if ctl(w,10) != 0 and (get(w,row+8) != ctl(w,17) or same(w,row+48,18000,56) == 0 or same(w,row+136,18088,32) == 0):
            return finish(o,w,65)
        if ctl(w,10) == 0:
            put(w,row,ctl(w,16))
            put(w,row+8,ctl(w,17))
            copyw(w,row+16,19000,32)
            copyw(w,row+48,18000,144)
        return call(o,w,1514,3,ctl(w,16),0,0,0,0,0,0)
    if p == 1514:
        return open_path(s,o,w,ctl(w,65),ctl(w,66),ctl(w,67),1,1515)
    if p == 1515:
        setctl(w,16,get(w,2592))
        return call(o,w,1516,5,ctl(w,16),1200,0,0,0,0,12)
    if p == 1516:
        if same(w,1200,18000,56) == 0 or same(w,1288,18088,32) == 0:
            return finish(o,w,65)
        return call(o,w,1517,3,ctl(w,16),0,0,0,0,0,0)
    if p == 1517:
        return resume(s,o,w,ctl(w,14))
    return finish(o,w,65)
'''

POLICY += r'''
def stage_budget(stage:u64) -> u64:
    if stage == 3 or stage == 6:
        return 1830
    if stage == 7:
        return 3600
    return 360

def stage_program(w:mutbuf) -> u64:
    stage = ctl(w,15)
    if stage == 0:
        setctl(w,18,get(w,program(7)))
        return 1
    parent = choose(stage < 3,path(5),choose(stage < 5,path(6),path(16)))
    name = choose(stage == 1,23,choose(stage == 2,24,choose(stage == 3 or stage == 6,25,choose(stage == 7,27,26))))
    row = choose(stage == 1,0,choose(stage == 2,1,choose(stage == 3,3,choose(stage == 4,4,choose(stage == 5,5,choose(stage == 6,6,7))))))
    setctl(w,30,evidence(row))
    return append_path(w,path(17),parent,const(name))

def argument(w:mutbuf,at:u64,source:u64,n:u64) -> u64:
    if n > 8191 or at > 465527 or n > 465527-at:
        return 0
    put(w,at,n)
    copyw(w,at+8,source,n)
    store(w,at+8+n,0)
    return at+9+n

def argz(w:mutbuf,at:u64,text:u64) -> u64:
    if at == 0:
        return 0
    return argument(w,at,text,zlen(w,text,8192))

def pair(w:mutbuf,at:u64,flag:u64,value:u64) -> u64:
    return argz(w,argz(w,at,const(flag)),value)

def job_arguments(w:mutbuf) -> u64:
    stage = ctl(w,15)
    at = 400128
    argv0 = choose(stage == 0,const(47),path(17))
    at = argz(w,at,argv0)
    argc = 0
    if stage == 0:
        at = pair(w,at,0,path(0))
        at = pair(w,at,1,path(1))
        at = pair(w,at,3,path(5))
        argc = 7
    elif stage == 1:
        at = pair(w,at,0,path(0))
        at = pair(w,at,3,path(4))
        at = pair(w,at,34,path(5))
        if append_path(w,path(18),path(5),const(22)) == 0:
            return 0
        at = pair(w,at,35,path(18))
        argc = 9
    elif stage == 2:
        at = pair(w,at,0,path(0))
        at = pair(w,at,4,path(4))
        at = pair(w,at,1,path(1))
        at = pair(w,at,3,path(6))
        argc = 9
    elif stage == 3 or stage == 6 or stage == 7:
        destination = choose(stage == 3,path(7),choose(stage == 6,path(9),path(10)))
        at = pair(w,at,3,destination)
        at = pair(w,at,36,path(13))
        at = pair(w,at,37,path(14))
        at = pair(w,at,0,path(0))
        if stage == 7:
            at = pair(w,at,51,path(15))
            at = pair(w,at,52,520000)
            at = pair(w,at,38,const(53))
            argc = 15
        else:
            at = pair(w,at,38,const(39))
            argc = 11
    else:
        at = argz(w,at,choose(stage == 4,const(49),const(50)))
        at = argz(w,at,path(8))
        at = argz(w,at,520000)
        argc = 4
    put(w,400072,argc)
    put(w,400080,4)
    at = argz(w,at,const(56))
    at = argz(w,at,const(57))
    at = argz(w,at,const(58))
    at = argz(w,at,const(59))
    return choose(at != 0 and at <= 465536,at-400000,0)

def job_request(w:mutbuf) -> u64:
    stage = ctl(w,15)
    input_fd = ctl(w,19)
    if stage == 4 or stage == 5:
        input_fd = ctl(w,40)
    fill_range(w,400000,128,0)
    put(w,400000,@SUB@)
    put(w,400008,get(w,2008))
    put(w,400016,ctl(w,26))
    put(w,400024,ctl(w,18))
    put(w,400032,input_fd)
    put(w,400040,ctl(w,20))
    put(w,400048,ctl(w,21))
    put(w,400056,ctl(w,4))
    put(w,400064,ctl(w,22))
    put(w,400088,1048576)
    put(w,400096,16777216)
    put(w,400104,3000000000)
    put(w,400112,0)
    put(w,400120,0)
    return job_arguments(w)

def job(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1600:
        if ctl(w,15) == 8 or (ctl(w,90) != 0 and ctl(w,15) == 2):
            setctl(w,8,0)
            setctl(w,10,1)
            return resume(s,o,w,1500)
        if stage_program(w) == 0:
            return finish(o,w,65)
        if ctl(w,15) == 0:
            return resume(s,o,w,1603)
        return start_capture(s,o,w,path(17),zlen(w,path(17),8192),18446744073709551516,67108864,320,ctl(w,30)+16,0,1602)
    if p == 1602:
        if get(w,2312) != get(w,ctl(w,30)+8) or getn(w,18024,4) & 4095 != 320:
            return finish(o,w,65)
        setctl(w,18,get(w,2320))
        return resume(s,o,w,1603)
    if p == 1603:
        if ctl(w,19) != 0:
            setctl(w,28,0)
            return resume(s,o,w,1610)
        return call(o,w,1604,319,61000,3,0,0,0,0,3)
    if p == 1604:
        if r < 3:
            return finish(o,w,74)
        setctl(w,19,r)
        return call(o,w,1605,72,r,1033,15,0,0,0,0)
    if p == 1605:
        setctl(w,28,0)
        return resume(s,o,w,1610)
    if p == 1610:
        index = ctl(w,28)
        if index == 3:
            return call(o,w,1614,228,1,1400,0,0,0,0,12)
        name = const(64+ctl(w,15)+index*8)
        return call(o,w,1611,257,ctl(w,4),name,655554,384,0,0,12)
    if p == 1611:
        if r < 3:
            return finish(o,w,74)
        setctl(w,20+ctl(w,28),r)
        setctl(w,28,ctl(w,28)+1)
        return resume(s,o,w,1610)
    if p == 1614:
        now = get(w,1400)*1000000000+get(w,1408)
        duration = stage_budget(ctl(w,15))*1000000000
        if now > 18446744073709551615-duration:
            return finish(o,w,65)
        setctl(w,27,now)
        setctl(w,26,now+duration)
        n = job_request(w)
        if n == 0:
            return finish(o,w,65)
        setctl(w,29,n)
        return seal_request(o,w,400000,n,1615)
    if p == 1615:
        setctl(w,23,get(w,2368))
        put(w,60000,const(48))
        put(w,60008,18446744073709551615)
        put(w,60016,18446744073709551615)
        put(w,0,1200)
        put(o,0,60000)
        put(o,8,3)
        put(o,16,60200)
        return 2
    if p == 1620:
        if r != 0 or run_receipt(w) == 0:
            return finish(o,w,74)
        setctl(w,25,get(w,610048))
        return call(o,w,1621,5,ctl(w,20),1200,0,0,0,0,12)
    if p == 1621:
        if get(w,1248) != ctl(w,25) or get(w,1216) != 1 or getn(w,1224,4) & 61440 != 32768:
            return finish(o,w,65)
        if ctl(w,25) == 0 or ctl(w,25) > 1048576:
            return finish(o,w,65)
        copyw(w,880000+ctl(w,15)*432,1200,144)
        return reading(o,w,ctl(w,20),4194304,ctl(w,25),0,1622)
    if p == 1622:
        return resume(s,o,w,1700)
    return finish(o,w,65)

def run_receipt(w:mutbuf) -> u64:
    at = 610000
    if get(w,at) != @SUB_OK@ or get(w,at+8) != 0 or get(w,at+16) != 0 or get(w,at+24) != 0 or get(w,at+32) < 2:
        return 0
    if get(w,at+40) != get(w,at+48) or get(w,at+48) > 1048576:
        return 0
    if get(w,at+56) != 0 or get(w,at+64) != 0 or get(w,at+72) != 0 or get(w,at+80) != 0 or get(w,at+88) != 0:
        return 0
    if get(w,at+96) != 1 or get(w,at+104) != 1 or get(w,at+120) != 1:
        return 0
    return choose(get(w,at+112) <= (stage_budget(ctl(w,15))+3)*1000000000,1,0)

def process(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if p == 1202 and r == 18446744073709551612:
        return call(o,w,1202,61,ctl(w,24),1440,0,0,0,0,12)
    if failed(r):
        return finish(o,w,74)
    if p == 1200:
        return call(o,w,1201,57,0,0,0,0,0,0,0)
    if p == 1201:
        if r == 0:
            return call(o,w,1300,157,1,15,0,0,0,0,0)
        setctl(w,24,r)
        return call(o,w,1202,61,r,1440,0,0,0,0,12)
    if p == 1202:
        if r != ctl(w,24) or getn(w,1440,4) != 0:
            return finish(o,w,74)
        return call(o,w,1203,5,ctl(w,22),1200,0,0,0,0,12)
    if p == 1203:
        if get(w,1248) != 128:
            return finish(o,w,65)
        copyw(w,880288+ctl(w,15)*432,1200,144)
        return reading(o,w,ctl(w,22),610000,128,0,1620)
    if p == 1300:
        return call(o,w,1301,110,0,0,0,0,0,0,0)
    if p == 1301:
        if r != get(w,2008):
            return finish(o,w,127)
        return call(o,w,1302,436,3,4294967295,4,0,0,0,0)
    if p == 1302:
        return call(o,w,1303,33,ctl(w,23),0,0,0,0,0,0)
    if p == 1303:
        setctl(w,28,0)
        return resume(s,o,w,1304)
    if p == 1304:
        if ctl(w,28) == 6:
            return call(o,w,1306,322,get(w,program(8)),61040,60200,60216,4096,0,252)
        return call(o,w,1305,72,get(w,400024+ctl(w,28)*8),2,0,0,0,0,0)
    if p == 1305:
        setctl(w,28,ctl(w,28)+1)
        return resume(s,o,w,1304)
    return finish(o,w,127)
'''

POLICY += r'''
def load_file(s:readbuf,o:mutbuf,w:mutbuf,parent:u64,name:u64,maximum:u64,pin:u64,row:u64,expected_size:u64,read_limit:u64,after:u64) -> u32:
    if append_path(w,path(19),parent,name) == 0:
        return finish(o,w,65)
    setctl(w,70,row)
    setctl(w,71,after)
    setctl(w,73,expected_size)
    setctl(w,75,read_limit)
    return start_capture(s,o,w,path(19),zlen(w,path(19),8192),18446744073709551516,maximum,256,pin,0,1750)

def save_capture(w:mutbuf,row:u64) -> u64:
    put(w,row,get(w,2320))
    put(w,row+8,get(w,2312))
    copyw(w,row+16,19000,32)
    copyw(w,row+48,18000,144)
    return 0

def capture_pin(w:mutbuf,root:u64,name:u64,row:u64) -> u64:
    item = json_field(w,root,const(name),zlen(w,const(name),256))
    if json_kind(w,item) != 3:
        return 0
    size = json_unsigned_field(w,item,99)
    digest = json_field(w,item,const(98),6)
    if size == 18446744073709551615 or json_digest(w,digest,row+16) == 0:
        return 0
    put(w,row+8,size)
    return 1

def pin_matches(w:mutbuf,root:u64,name:u64,row:u64) -> u64:
    if capture_pin(w,root,name,608000) == 0:
        return 0
    return choose(get(w,608008) == get(w,row+8) and same(w,608016,row+16,32) != 0,1,0)

def boolean_field(w:mutbuf,root:u64,name:u64,value:u64) -> u64:
    node = json_field(w,root,const(name),zlen(w,const(name),256))
    return choose(json_kind(w,node) == choose(value != 0,6,7),1,0)

def text_field(w:mutbuf,root:u64,name:u64,value:u64) -> u64:
    node = json_field(w,root,const(name),zlen(w,const(name),256))
    return json_text_equal(w,node,const(value),zlen(w,const(value),256))

def result_input(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1750:
        if ctl(w,73) != 0 and get(w,2312) != ctl(w,73):
            return finish(o,w,65)
        save_capture(w,ctl(w,70))
        if ctl(w,75) == 0:
            return resume(s,o,w,ctl(w,71))
        n = minimum(get(w,2312),ctl(w,75))
        if n > 1048576:
            return finish(o,w,65)
        setctl(w,63,n)
        return reading(o,w,get(w,2320),6291456,n,0,1751)
    if p == 1751:
        return resume(s,o,w,ctl(w,71))
    if p == 1700:
        stage = ctl(w,15)
        if stage == 0 or stage == 2:
            if ctl(w,25) != 128:
                return finish(o,w,65)
            magic = choose(stage == 0,@BOOT_OK@,@POST_OK@)
            if get(w,4194304) != magic or get(w,4194312) != 1 or get(w,4194328) != ctl(w,7) or get(w,4194344) != ctl(w,9) or get(w,4194360) != 0:
                return finish(o,w,65)
            if get(w,4194320) != choose(stage == 0,7,1) or get(w,4194336) == 0 or get(w,4194336) > 4096:
                return finish(o,w,65)
            if get(w,4194352) < 32 or get(w,4194352) > 1048576:
                return finish(o,w,65)
            copyw(w,580000+stage*128,4194304,128)
            parent = choose(stage == 0,path(5),path(6))
            return load_file(s,o,w,parent,const(29),128,0,evidence(20+stage*3),128,128,1800)
        if json_document(w,4194304,ctl(w,25)) == 0:
            return finish(o,w,65)
        if stage == 1:
            return resume(s,o,w,1820)
        if stage == 3 or stage == 6:
            if ordinary_receipt(w) == 0:
                return finish(o,w,65)
            if stage == 3:
                if json_digest(w,json_field(w,1,const(98),6),evidence(12)+16) == 0:
                    return finish(o,w,65)
                put(w,evidence(12)+8,json_unsigned_field(w,1,99))
                setctl(w,44,json_unsigned_field(w,1,100))
                setctl(w,45,json_unsigned_field(w,1,101))
                if append_path(w,path(15),path(7),const(28)) == 0:
                    return finish(o,w,65)
                setctl(w,68,1)
                return load_file(s,o,w,path(7),const(28),1073872896,evidence(12)+16,evidence(12),get(w,evidence(12)+8),64,1840)
            if ordinary_matches(w) == 0:
                return finish(o,w,65)
            if append_path(w,path(18),path(9),const(28)) == 0:
                return finish(o,w,65)
            setctl(w,10,0)
            return audit_file(s,o,w,path(18),zlen(w,path(18),8192),18446744073709551516,1073872896,evidence(14),evidence(12)+16,1870)
        if stage == 4 or stage == 5:
            if installation_receipt(w) == 0:
                return finish(o,w,65)
            if stage == 4:
                return open_path(s,o,w,path(16),zlen(w,path(16),8192),18446744073709551516,0,1860)
            setctl(w,76,0)
            return resume(s,o,w,1850)
        if stage == 7:
            if wheel_receipt(w) == 0:
                return finish(o,w,65)
            return load_file(s,o,w,path(10),const(54),1079115776,evidence(13)+16,evidence(13),get(w,evidence(13)+8),0,1875)
        return finish(o,w,65)
    return finish(o,w,65)

def tool_manifest(w:mutbuf,size:u64,count:u64,stage:u64) -> u64:
    base = 6291456
    if size < 32 or size > 1048576 or get(w,base) != @MANIFEST@ or get(w,base+8) != count or get(w,base+16) != 1 or get(w,base+24) != 0:
        return 0
    at = base+32
    end = base+size
    index = 0
    previous = 0
    previous_size = 0
    found = 0
    if stage == 2 and count > 32:
        return 0
    while index < count:
        if at > end or end-at < 49:
            return 0
        n = get(w,at)
        extent = get(w,at+8)
        if n == 0 or n > 4095 or n > end-at-48 or extent > 67108864 or nonzero(w,at+16) == 0 or ascii_path(w,at+48,n,0) == 0:
            return 0
        if index != 0 and lexical(w,previous,previous_size,at+48,n) == 0:
            return 0
        if stage == 2:
            if n > 127:
                return 0
            row = 850000+index*384
            put(w,row,n)
            put(w,row+8,extent)
            copyw(w,row+16,at+16,32)
            copyw(w,row+48,at+48,n)
            store(w,row+48+n,0)
        role = 0
        while role < choose(stage == 0,3,2):
            name = choose(stage == 0,choose(role == 0,23,choose(role == 1,24,22)),choose(role == 0,25,26))
            row = evidence(choose(stage == 0,role,3+role))
            if n == zlen(w,const(name),256) and same(w,at+48,const(name),n) != 0:
                if found & (1 << role) != 0 or extent == 0:
                    return 0
                put(w,row+8,extent)
                copyw(w,row+16,at+16,32)
                found = found | (1 << role)
            role = role+1
        previous = at+48
        previous_size = n
        at = at+48+n
        index = index+1
    if stage == 2:
        setctl(w,77,count)
    return choose(at == end and found == choose(stage == 0,7,3),1,0)

def ordinary_receipt(w:mutbuf) -> u64:
    if text_field(w,1,96,118) == 0 or boolean_field(w,1,102,1) == 0 or boolean_field(w,1,103,1) == 0:
        return 0
    size = json_unsigned_field(w,1,99)
    files = json_unsigned_field(w,1,100)
    volumes = json_unsigned_field(w,1,101)
    return choose(size >= 64 and size <= 1073872896 and files >= 1 and files <= 400 and volumes >= 1 and volumes <= 4 and json_object_count(w,1) == 7,1,0)

def ordinary_matches(w:mutbuf) -> u64:
    if json_unsigned_field(w,1,99) != get(w,evidence(12)+8) or json_unsigned_field(w,1,100) != ctl(w,44) or json_unsigned_field(w,1,101) != ctl(w,45):
        return 0
    if json_digest(w,json_field(w,1,const(98),6),608000) == 0:
        return 0
    return same(w,608000,evidence(12)+16,32)

def installation_receipt(w:mutbuf) -> u64:
    if text_field(w,1,96,119) == 0 or ordinary_matches(w) == 0 or json_object_count(w,1) != 6:
        return 0
    return boolean_field(w,1,102,choose(ctl(w,15) == 4,1,0))

def member(index:u64) -> u64:
    return 696320+index*384

def collection_header(w:mutbuf) -> u64:
    at = 6291456
    size = get(w,evidence(12)+8)
    if get(w,at) != @SET@ or get(w,at+8) != 1 or get(w,at+56) != 0 or get(w,at+40) != size:
        return 0
    volumes = get(w,at+16)
    count = get(w,at+24)
    manifest = get(w,at+32)
    if volumes == 0 or volumes > 4 or count == 0 or count > 400:
        return 0
    if volumes != ctl(w,45) or count != ctl(w,44):
        return 0
    if manifest < 64+volumes*64+count*73 or manifest > 131072 or manifest > size:
        return 0
    setctl(w,43,manifest)
    return 1

def collection_manifest(w:mutbuf) -> u64:
    base = 6291456
    if collection_header(w) == 0:
        return 0
    at = ctl(w,43)
    first = 0
    index = 0
    while index < ctl(w,45):
        row = base+64+index*64
        extent = get(w,row+8)
        count = get(w,row+24)
        if get(w,row) != at or get(w,row+16) != first or extent < 24 or extent > 268435456 or at > get(w,evidence(12)+8) or extent > get(w,evidence(12)+8)-at or count == 0 or count > 384 or first > ctl(w,44) or count > ctl(w,44)-first or nonzero(w,row+32) == 0:
            return 0
        at = at+extent
        first = first+count
        index = index+1
    if at != get(w,evidence(12)+8) or first != ctl(w,44):
        return 0
    at = base+64+ctl(w,45)*64
    end = base+ctl(w,43)
    index = 0
    found = 0
    while index < ctl(w,44):
        if at > end or end-at < 73:
            return 0
        n = get(w,at)
        mode = get(w,at+8)
        extent = get(w,at+16)
        volume = get(w,at+24)
        offset = get(w,at+32)
        if n == 0 or n > 127 or n > end-at-72 or (mode != 256 and mode != 320) or volume >= ctl(w,45) or extent > 268435456 or nonzero(w,at+40) == 0:
            return 0
        if ascii_path(w,at+72,n,0) == 0:
            return 0
        j = 0
        while j < n:
            c = byte(w,at+72+j)
            if (c < 48 or c > 57) and (c < 65 or c > 90) and (c < 97 or c > 122) and (j == 0 or (c != 45 and c != 46 and c != 95)):
                return 0
            j = j+1
        if index != 0 and lexical(w,member(index-1)+64,get(w,member(index-1)),at+72,n) == 0:
            return 0
        vr = base+64+volume*64
        if index < get(w,vr+16) or index-get(w,vr+16) >= get(w,vr+24):
            return 0
        if offset > get(w,vr+8) or extent > get(w,vr+8)-offset:
            return 0
        row = member(index)
        put(w,row,n)
        put(w,row+8,mode)
        put(w,row+16,extent)
        put(w,row+24,get(w,vr)+offset)
        copyw(w,row+32,at+40,32)
        copyw(w,row+64,at+72,n)
        store(w,row+64+n,0)
        role = 0
        while role < 3:
            name = choose(role == 0,26,choose(role == 1,25,27))
            if n == zlen(w,const(name),256) and same(w,row+64,const(name),n) != 0:
                if mode != 320 or extent == 0:
                    return 0
                put(w,evidence(5+role)+8,extent)
                copyw(w,evidence(5+role)+16,row+32,32)
                found = found | (1 << role)
            role = role+1
        at = at+72+n
        index = index+1
    return choose(at == end and found == 7,1,0)

def hex_text(w:mutbuf,to:u64,start:u64,n:u64) -> u64:
    i = 0
    while i < n:
        value = byte(w,start+i)
        store(w,to+2*i,hex_digit(value >> 4))
        store(w,to+2*i+1,hex_digit(value & 15))
        i = i+1
    store(w,to+2*n,0)
    return 0

def receipt_admission(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if failed(r):
        return finish(o,w,74)
    if p == 1800:
        at = 580000+ctl(w,15)*128
        if same(w,6291456,at,128) == 0:
            return finish(o,w,65)
        parent = choose(ctl(w,15) == 0,path(5),path(6))
        return load_file(s,o,w,parent,const(31),1048576,at+64,evidence(21+ctl(w,15)*3),ctl(w,9),1048576,1801)
    if p == 1801:
        if same(w,6291456,2097152,ctl(w,9)) == 0:
            return finish(o,w,65)
        at = 580000+ctl(w,15)*128
        parent = choose(ctl(w,15) == 0,path(5),path(6))
        return load_file(s,o,w,parent,const(32),1048576,at+96,evidence(22+ctl(w,15)*3),get(w,at+48),1048576,1802)
    if p == 1802:
        at = 580000+ctl(w,15)*128
        if tool_manifest(w,get(w,at+48),get(w,at+32),ctl(w,15)) == 0:
            return finish(o,w,65)
        if ctl(w,15) == 0:
            if ctl(w,0) != 0:
                return resume(s,o,w,1820)
            return resume(s,o,w,1880)
        return load_file(s,o,w,path(6),const(33),120,0,evidence(29),120,120,1803)
    if p == 1803:
        if get(w,6291456) != @POST_INPUTS@ or same(w,6291464,evidence(9)+16,32) == 0 or same(w,6291496,evidence(8)+16,32) == 0 or get(w,6291528) != @COLD_ADMIT@ or same(w,6291536,evidence(9)+16,32) == 0 or get(w,6291568) != ctl(w,7):
            return finish(o,w,65)
        setctl(w,76,0)
        setctl(w,10,0)
        return resume(s,o,w,1830)
    if p == 1820:
        if ctl(w,0) == 0:
            if cold_receipt(w) == 0:
                return finish(o,w,65)
            return hash_view(o,w,ctl(w,20),0,ctl(w,25),1821)
        return load_file(s,o,w,path(4),const(21),1048576,0,evidence(8),0,1048576,1822)
    if p == 1821:
        copyw(w,608000,4096,32)
        return load_file(s,o,w,path(4),const(21),1048576,608000,evidence(8),ctl(w,25),1048576,1822)
    if p == 1822:
        copyw(w,4194304,6291456,get(w,evidence(8)+8))
        if json_document(w,4194304,get(w,evidence(8)+8)) == 0 or cold_receipt(w) == 0:
            return finish(o,w,65)
        return load_file(s,o,w,path(4),const(20),1048576,evidence(9)+16,evidence(9),0,0,1823)
    if p == 1823:
        if get(w,evidence(9)+8) == 0:
            return finish(o,w,65)
        return load_file(s,o,w,path(4),const(146),1048576,evidence(15)+16,evidence(15),get(w,evidence(9)+8),0,1824)
    if p == 1824:
        return load_file(s,o,w,path(4),const(147),1048576,evidence(16)+16,evidence(16),get(w,evidence(9)+8),0,1825)
    if p == 1825:
        if ctl(w,0) != 0:
            setctl(w,91,1)
        return resume(s,o,w,1880)
    if p == 1830:
        if ctl(w,76) == ctl(w,77):
            if ctl(w,10) == 0:
                return resume(s,o,w,1880)
            setctl(w,76,0)
            return resume(s,o,w,1920)
        row = 850000+ctl(w,76)*384
        if append_path(w,path(19),path(6),row+48) == 0:
            return finish(o,w,65)
        return audit_file(s,o,w,path(19),zlen(w,path(19),8192),18446744073709551516,67108864,row+192,row+16,1831)
    if p == 1831:
        row = 850000+ctl(w,76)*384
        if get(w,row+200) != get(w,row+8) or get(w,row+256) != 1:
            return finish(o,w,65)
        setctl(w,76,ctl(w,76)+1)
        return resume(s,o,w,1830)
    if p == 1840:
        setctl(w,68,0)
        if collection_header(w) == 0:
            return finish(o,w,65)
        setctl(w,40,get(w,evidence(12)))
        return reading(o,w,ctl(w,40),6291456,ctl(w,43),0,1841)
    if p == 1841:
        if collection_manifest(w) == 0:
            return finish(o,w,65)
        hex_text(w,520000,evidence(12)+16,32)
        if append_path(w,path(16),path(8),520000) == 0:
            return finish(o,w,65)
        return open_path(s,o,w,path(8),zlen(w,path(8),8192),18446744073709551516,2,1842)
    if p == 1842:
        return call(o,w,1843,3,get(w,2592),0,0,0,0,0,0)
    if p == 1843:
        return resume(s,o,w,1880)
    if p == 1850:
        if ctl(w,76) == ctl(w,44):
            return resume(s,o,w,1880)
        row = member(ctl(w,76))
        if append_path(w,path(19),path(16),row+64) == 0:
            return finish(o,w,65)
        setctl(w,10,0)
        return audit_file(s,o,w,path(19),zlen(w,path(19),8192),18446744073709551516,268435456,row+192,row+32,1851)
    if p == 1851:
        row = member(ctl(w,76))
        if get(w,row+200) != get(w,row+16) or getn(w,row+264,4) & 4095 != get(w,row+8) or get(w,row+256) != 1:
            return finish(o,w,65)
        setctl(w,76,ctl(w,76)+1)
        return resume(s,o,w,1850)
    if p == 1860:
        setctl(w,78,get(w,2592))
        return call(o,w,1861,5,ctl(w,78),1200,0,0,0,0,12)
    if p == 1861:
        if getn(w,1224,4) & 65535 != 16704 or getn(w,1228,4) != get(w,2000):
            return finish(o,w,65)
        return call(o,w,1862,3,ctl(w,78),0,0,0,0,0,0)
    if p == 1862:
        return resume(s,o,w,1880)
    if p == 1870:
        if get(w,evidence(14)+8) != get(w,evidence(12)+8) or getn(w,evidence(14)+72,4) & 4095 != 256:
            return finish(o,w,65)
        return call(o,w,1871,3,ctl(w,40),0,0,0,0,0,0)
    if p == 1871:
        setctl(w,40,0)
        return resume(s,o,w,1880)
    if p == 1875:
        if getn(w,evidence(13)+72,4) & 4095 != 256:
            return finish(o,w,65)
        return resume(s,o,w,1880)
    if p == 1880:
        setctl(w,92,0)
        setctl(w,10,0)
        return resume(s,o,w,1884)
    if p == 1884:
        index = ctl(w,92)
        if index == 3:
            setctl(w,28,0)
            return resume(s,o,w,1881)
        return audit_file(s,o,w,const(64+ctl(w,15)+index*8),zlen(w,const(64+ctl(w,15)+index*8),256),ctl(w,4),choose(index == 0,1048576,choose(index == 1,16777216,128)),evidence(32+ctl(w,15)*3+index),0,1885)
    if p == 1885:
        index = ctl(w,92)
        row = evidence(32+ctl(w,15)*3+index)
        if index == 0 and get(w,row+8) != ctl(w,25):
            return finish(o,w,65)
        if index == 1 and get(w,row+8) != 0:
            return finish(o,w,65)
        if index == 2 and get(w,row+8) != 128:
            return finish(o,w,65)
        if index != 1:
            saved = 880000+ctl(w,15)*432+index*144
            if same(w,row+48,saved,56) == 0 or same(w,row+136,saved+88,32) == 0:
                return finish(o,w,65)
        setctl(w,92,index+1)
        return resume(s,o,w,1884)
    if p == 1881:
        if ctl(w,28) == 4:
            if ctl(w,15) != 0:
                return call(o,w,1883,3,ctl(w,18),0,0,0,0,0,0)
            return resume(s,o,w,1883)
        return call(o,w,1882,3,ctl(w,20+ctl(w,28)),0,0,0,0,0,0)
    if p == 1882:
        setctl(w,28,ctl(w,28)+1)
        return resume(s,o,w,1881)
    if p == 1883:
        next_stage = ctl(w,15)+1
        if ctl(w,91) != 0:
            next_stage = 2
            setctl(w,91,0)
        setctl(w,15,next_stage)
        return resume(s,o,w,1600)
    return finish(o,w,65)

def cold_receipt(w:mutbuf) -> u64:
    if text_field(w,1,96,128) == 0 or text_field(w,1,122,123) == 0 or json_unsigned_field(w,1,127) != 0:
        return 0
    if json_unsigned_field(w,1,143) != 180 or json_unsigned_field(w,1,144) != 3:
        return 0
    generations = json_field(w,1,const(145),zlen(w,const(145),256))
    if json_kind(w,generations) != 4 or json_following(w,generations) != generations+4:
        return 0
    if json_digest(w,generations+1,evidence(15)+16) == 0 or json_digest(w,generations+2,evidence(16)+16) == 0 or json_digest(w,generations+3,evidence(9)+16) == 0:
        return 0
    if same(w,evidence(15)+16,evidence(9)+16,32) == 0 or same(w,evidence(16)+16,evidence(9)+16,32) == 0:
        return 0
    return 1

def wheel_receipt(w:mutbuf) -> u64:
    if ctl(w,25) > 131072 or text_field(w,1,96,120) == 0 or text_field(w,1,116,117) == 0:
        return 0
    if boolean_field(w,1,97,1) == 0 or boolean_field(w,1,102,1) == 0 or boolean_field(w,1,104,1) == 0 or boolean_field(w,1,111,1) == 0:
        return 0
    if pin_matches(w,1,112,evidence(12)) == 0 or pin_matches(w,1,113,evidence(9)) == 0 or pin_matches(w,1,114,evidence(8)) == 0:
        return 0
    if json_unsigned_field(w,1,129) != ctl(w,7) or json_unsigned_field(w,1,130) != ctl(w,44) or json_unsigned_field(w,1,101) != ctl(w,45):
        return 0
    gate = json_field(w,1,const(105),zlen(w,const(105),256))
    if json_kind(w,gate) != 3 or boolean_field(w,gate,97,1) == 0 or boolean_field(w,gate,106,1) == 0 or boolean_field(w,gate,108,1) == 0 or boolean_field(w,gate,109,1) == 0 or json_unsigned_field(w,gate,107) != 2:
        return 0
    modes = json_field(w,gate,const(110),zlen(w,const(110),256))
    if json_kind(w,modes) != 4 or json_following(w,modes) != modes+3 or json_unsigned(w,modes+1) != 1 or json_unsigned(w,modes+2) != 2:
        return 0
    if capture_pin(w,1,115,evidence(13)) == 0 or get(w,evidence(13)+8) == 0 or get(w,evidence(13)+8) > 1079115776:
        return 0
    inventory = json_field(w,1,const(131),zlen(w,const(131),256))
    if json_kind(w,inventory) != 4:
        return 0
    cursor = inventory+1
    count = 0
    while cursor < json_following(w,inventory):
        if json_kind(w,cursor) != 3 or json_object_count(w,cursor) != 4:
            return 0
        n = json_field(w,cursor,const(132),4)
        mode = json_unsigned_field(w,cursor,133)
        if json_kind(w,n) != 2 or json_token_end(w,n)-json_token_start(w,n) < 3 or (mode != 256 and mode != 320) or json_unsigned_field(w,cursor,99) == 18446744073709551615 or json_digest(w,json_field(w,cursor,const(98),6),608000) == 0:
            return 0
        count = count+1
        cursor = json_following(w,cursor)
    return choose(count == ctl(w,44)+4,1,0)
'''

POLICY += r'''
def json_document(w:mutbuf,at:u64,n:u64) -> u64:
    if n == 0 or n > 1048576 or at > length(w)-n:
        return 0
    put(w,128,1)
    if json_parse(w,at,at+n) != 1 or json_kind(w,1) != 3:
        return 0
    i = 1
    while i < get(w,128):
        if json_kind(w,i) == 9:
            return 0
        if json_kind(w,i) == 3:
            a = i+1
            while a < json_following(w,i):
                b = json_following(w,a+1)
                while b < json_following(w,i):
                    if json_string_compare(w,json_token_start(w,a),json_token_start(w,b)) == 0:
                        return 0
                    b = json_following(w,b+1)
                a = json_following(w,a+1)
        i = i+1
    return 1

def json_field(w:mutbuf,root:u64,name:u64,n:u64) -> u64:
    if root == 0 or json_kind(w,root) != 3:
        return 0
    at = root+1
    found = 0
    while at < json_following(w,root):
        if json_text_equal(w,at,name,n) != 0:
            if found != 0:
                return 0
            found = at+1
        at = json_following(w,at+1)
    return found

def json_object_count(w:mutbuf,root:u64) -> u64:
    if root == 0 or json_kind(w,root) != 3:
        return 18446744073709551615
    at = root+1
    count = 0
    while at < json_following(w,root):
        count = count+1
        at = json_following(w,at+1)
    return count

def json_unsigned(w:mutbuf,node:u64) -> u64:
    if node == 0 or json_kind(w,node) != 5:
        return 18446744073709551615
    at = json_token_start(w,node)
    end = json_token_end(w,node)
    if end <= at or end-at > 20:
        return 18446744073709551615
    value = 0
    while at < end:
        ch = byte(w,at)
        if ch < 48 or ch > 57 or value > (18446744073709551615-(ch-48))//10:
            return 18446744073709551615
        value = value*10+ch-48
        at = at+1
    return value

def json_unsigned_field(w:mutbuf,root:u64,name:u64) -> u64:
    return json_unsigned(w,json_field(w,root,const(name),zlen(w,const(name),256)))

def json_digest(w:mutbuf,node:u64,target:u64) -> u64:
    if node == 0 or json_kind(w,node) != 2 or json_token_end(w,node)-json_token_start(w,node) != 66:
        return 0
    at = json_token_start(w,node)+1
    i = 0
    while i < 32:
        a = byte(w,at+2*i)
        b = byte(w,at+2*i+1)
        if (a < 48 or a > 57) and (a < 97 or a > 102):
            return 0
        if (b < 48 or b > 57) and (b < 97 or b > 102):
            return 0
        store(w,target+i,choose(a <= 57,a-48,a-87)*16+choose(b <= 57,b-48,b-87))
        i = i+1
    return nonzero(w,target)

def emit_byte(w:mutbuf,value:u64) -> u64:
    at = ctl(w,80)
    if at >= 262144:
        setctl(w,81,1)
        return 0
    store(w,7340032+at,value)
    setctl(w,80,at+1)
    return 1

def emit_text(w:mutbuf,at:u64,n:u64) -> u64:
    i = 0
    while i < n:
        emit_byte(w,byte(w,at+i))
        i = i+1
    return 0

def emit_string(w:mutbuf,at:u64,n:u64) -> u64:
    emit_byte(w,34)
    i = 0
    while i < n:
        c = byte(w,at+i)
        if c == 34 or c == 92:
            emit_byte(w,92)
        if c < 32 or c > 126:
            setctl(w,81,1)
            return 0
        emit_byte(w,c)
        i = i+1
    emit_byte(w,34)
    return 0

def emit_number(w:mutbuf,value:u64) -> u64:
    at = 522000
    n = 0
    while n == 0 or value != 0:
        store(w,at+n,value % 10+48)
        value = value//10
        n = n+1
    while n != 0:
        n = n-1
        emit_byte(w,byte(w,at+n))
    return 0

def emit_named(w:mutbuf,name:u64) -> u64:
    emit_string(w,const(name),zlen(w,const(name),256))
    return emit_byte(w,58)

def emit_pin(w:mutbuf,name:u64,row:u64) -> u64:
    emit_named(w,name)
    emit_byte(w,123)
    emit_named(w,99)
    emit_number(w,get(w,row+8))
    emit_byte(w,44)
    emit_named(w,98)
    hex_text(w,522128,row+16,32)
    emit_string(w,522128,64)
    return emit_byte(w,125)

def emit_path(w:mutbuf,name:u64,text:u64) -> u64:
    emit_named(w,name)
    return emit_string(w,text,zlen(w,text,8192))

def emit_file(w:mutbuf,name:u64,text:u64,row:u64) -> u64:
    emit_named(w,name)
    emit_byte(w,123)
    emit_path(w,153,text)
    emit_byte(w,44)
    emit_named(w,99)
    emit_number(w,get(w,row+8))
    emit_byte(w,44)
    emit_named(w,98)
    hex_text(w,522128,row+16,32)
    emit_string(w,522128,64)
    emit_byte(w,44)
    emit_named(w,133)
    emit_number(w,getn(w,row+72,4) & 4095)
    return emit_byte(w,125)

def stage_executed(w:mutbuf,index:u64) -> u64:
    return choose(index == 1 and ctl(w,0) != 0,0,1)

def emit_stages(w:mutbuf) -> u64:
    emit_named(w,167)
    emit_byte(w,91)
    i = 0
    count = choose(ctl(w,90) != 0,2,8)
    while i < count:
        if i != 0:
            emit_byte(w,44)
        emit_byte(w,123)
        emit_named(w,132)
        emit_string(w,const(192+i),zlen(w,const(192+i),256))
        emit_byte(w,44)
        emit_named(w,168)
        executed = stage_executed(w,i)
        emit_text(w,choose(executed != 0,const(134),const(136)),choose(executed != 0,4,5))
        emit_byte(w,44)
        emit_named(w,169)
        emit_number(w,stage_budget(i))
        emit_byte(w,44)
        emit_named(w,170)
        emit_number(w,3)
        if executed != 0:
            stream = 0
            while stream < 3:
                emit_byte(w,44)
                if append_path(w,path(19),path(3),const(64+i+stream*8)) == 0:
                    return 0
                emit_file(w,171+stream,path(19),evidence(32+i*3+stream))
                stream = stream+1
        emit_byte(w,125)
        i = i+1
    return emit_byte(w,93)

def emit_generations(w:mutbuf) -> u64:
    emit_named(w,156)
    emit_byte(w,91)
    i = 0
    while i < 3:
        if i != 0:
            emit_byte(w,44)
        emit_byte(w,123)
        emit_named(w,132)
        emit_string(w,const(157+i),2)
        emit_byte(w,44)
        row = evidence(choose(i == 2,9,15+i))
        name = choose(i == 2,20,146+i)
        if append_path(w,path(19),path(4),const(name)) == 0:
            return 0
        emit_file(w,175,path(19),row)
        emit_byte(w,125)
        i = i+1
    return emit_byte(w,93)

def emit_frontend_inputs(w:mutbuf) -> u64:
    emit_named(w,177)
    emit_byte(w,91)
    i = 0
    while i < 9:
        if i != 0:
            emit_byte(w,44)
        emit_byte(w,123)
        emit_named(w,132)
        emit_string(w,const(40+i),zlen(w,const(40+i),256))
        emit_byte(w,44)
        base = choose(i == 8,path(2),path(1))
        if append_path(w,path(19),base,const(40+i)) == 0:
            return 0
        emit_file(w,175,path(19),program(i))
        emit_byte(w,125)
        i = i+1
    return emit_byte(w,93)

def final_document(w:mutbuf) -> u64:
    setctl(w,80,0)
    setctl(w,81,0)
    emit_byte(w,123)
    emit_named(w,96)
    schema = choose(ctl(w,90) != 0,152,121)
    emit_string(w,const(schema),zlen(w,const(schema),256))
    emit_byte(w,44)
    emit_named(w,97)
    emit_text(w,const(134),4)
    emit_byte(w,44)
    emit_named(w,135)
    emit_text(w,choose(ctl(w,0) == 0,const(134),const(136)),choose(ctl(w,0) == 0,4,5))
    emit_byte(w,44)
    emit_named(w,148)
    scope = choose(ctl(w,90) != 0,149,150)
    emit_string(w,const(scope),zlen(w,const(scope),256))
    emit_byte(w,44)
    emit_named(w,151)
    emit_text(w,choose(ctl(w,90) == 0,const(134),const(136)),choose(ctl(w,90) == 0,4,5))
    emit_byte(w,44)
    emit_named(w,129)
    emit_number(w,ctl(w,7))
    emit_byte(w,44)
    emit_named(w,179)
    emit_number(w,ctl(w,85))
    emit_byte(w,44)
    emit_path(w,161,path(0))
    emit_byte(w,44)
    emit_path(w,162,path(1))
    emit_byte(w,44)
    emit_path(w,163,path(2))
    emit_byte(w,44)
    emit_path(w,164,path(3))
    emit_byte(w,44)
    emit_path(w,155,path(4))
    emit_byte(w,44)
    if emit_frontend_inputs(w) == 0:
        return 0
    emit_byte(w,44)
    emit_file(w,113,path(13),evidence(9))
    emit_byte(w,44)
    emit_file(w,114,path(14),evidence(8))
    emit_byte(w,44)
    if append_path(w,path(19),path(5),const(31)) == 0:
        return 0
    emit_file(w,154,path(19),evidence(21))
    emit_byte(w,44)
    if append_path(w,path(19),path(5),const(32)) == 0:
        return 0
    emit_file(w,176,path(19),evidence(22))
    emit_byte(w,44)
    if emit_generations(w) == 0:
        return 0
    emit_byte(w,44)
    if emit_stages(w) == 0:
        return 0
    if ctl(w,90) == 0:
        emit_byte(w,44)
        emit_file(w,112,path(15),evidence(12))
        emit_byte(w,44)
        if append_path(w,path(19),path(10),const(54)) == 0:
            return 0
        emit_file(w,115,path(19),evidence(13))
        emit_byte(w,44)
        emit_path(w,137,path(19))
        emit_byte(w,44)
        emit_path(w,165,path(6))
        emit_byte(w,44)
        emit_path(w,166,path(16))
        emit_byte(w,44)
        if append_path(w,path(19),path(3),const(71)) == 0:
            return 0
        emit_file(w,160,path(19),evidence(53))
        emit_byte(w,44)
        emit_named(w,174)
        emit_text(w,4194304,ctl(w,25))
        emit_byte(w,44)
        emit_named(w,139)
        emit_text(w,const(134),4)
        emit_byte(w,44)
        emit_named(w,180)
        emit_number(w,ctl(w,44))
        emit_byte(w,44)
        emit_named(w,181)
        emit_text(w,const(134),4)
    emit_byte(w,44)
    emit_named(w,138)
    emit_text(w,const(134),4)
    emit_byte(w,44)
    emit_named(w,140)
    emit_text(w,const(136),5)
    emit_byte(w,125)
    emit_byte(w,10)
    return choose(ctl(w,81) == 0,ctl(w,80),0)

def finish_distribution(s:readbuf,o:mutbuf,w:mutbuf,p:u64,r:u64) -> u32:
    if p == 1957 and r == 18446744073709551612:
        return call(o,w,1957,1,1,7340032+ctl(w,84),ctl(w,82)-ctl(w,84),0,0,0,12)
    if failed(r):
        return finish(o,w,74)
    if p == 1910:
        setctl(w,5,0)
        return resume(s,o,w,1911)
    if p == 1911:
        if ctl(w,5) == 9:
            setctl(w,76,0)
            return resume(s,o,w,1830)
        i = ctl(w,5)
        base = choose(i == 8,ctl(w,3),ctl(w,2))
        return audit_file(s,o,w,const(40+i),zlen(w,const(40+i),256),base,67108864,program(i),program(i)+16,1912)
    if p == 1912:
        setctl(w,5,ctl(w,5)+1)
        return resume(s,o,w,1911)
    if p == 1920:
        if ctl(w,76) == ctl(w,44):
            setctl(w,76,0)
            return resume(s,o,w,1930)
        row = member(ctl(w,76))
        if append_path(w,path(19),path(16),row+64) == 0:
            return finish(o,w,65)
        return audit_file(s,o,w,path(19),zlen(w,path(19),8192),18446744073709551516,268435456,row+192,row+32,1921)
    if p == 1921:
        row = member(ctl(w,76))
        if get(w,row+200) != get(w,row+16) or getn(w,row+264,4) & 4095 != get(w,row+8) or get(w,row+256) != 1:
            return finish(o,w,65)
        setctl(w,76,ctl(w,76)+1)
        return resume(s,o,w,1920)
    if p == 1930:
        index = ctl(w,76)
        if index == choose(ctl(w,90) != 0,6,24):
            return resume(s,o,w,1940)
        stage = index//3
        stream = index%3
        if stage_executed(w,stage) == 0:
            setctl(w,76,index+1)
            return resume(s,o,w,1930)
        row = evidence(32+index)
        name = const(64+stage+stream*8)
        return audit_file(s,o,w,name,zlen(w,name,256),ctl(w,4),choose(stream == 0,1048576,choose(stream == 1,16777216,128)),row,row+16,1931)
    if p == 1931:
        setctl(w,76,ctl(w,76)+1)
        return resume(s,o,w,1930)
    if p == 1940:
        setctl(w,76,0)
        return resume(s,o,w,1941)
    if p == 1941:
        i = ctl(w,76)
        if i == choose(ctl(w,90) != 0,8,15):
            setctl(w,93,0)
            return resume(s,o,w,1960)
        index = choose(i == 0,8,9)
        parent = path(4)
        leaf = choose(i == 0,21,20)
        maximum = 1048576
        if i == 2 or i == 3:
            index = 13+i
            leaf = 144+i
        if i >= 4 and i <= 6:
            index = 16+i
            parent = path(5)
            leaf = choose(i == 4,29,26+i)
        if i == 7:
            index = 18
            parent = path(2)
            leaf = 190
            maximum = 4194304
        if i == 8 or i == 10:
            index = choose(i == 8,12,14)
            parent = choose(i == 8,path(7),path(9))
            leaf = 28
            maximum = 1073872896
        if i == 9:
            index = 13
            parent = path(10)
            leaf = 54
            maximum = 1079115776
        if i >= 11:
            index = 15+i
            parent = path(6)
            leaf = choose(i == 11,29,choose(i == 12,31,choose(i == 13,32,33)))
        if append_path(w,path(19),parent,const(leaf)) == 0:
                return finish(o,w,65)
        row = evidence(index)
        return audit_file(s,o,w,path(19),zlen(w,path(19),8192),18446744073709551516,maximum,row,row+16,1942)
    if p == 1942:
        setctl(w,76,ctl(w,76)+1)
        return resume(s,o,w,1941)
    if p == 1960:
        i = ctl(w,93)
        if i == 4:
            return resume(s,o,w,1965)
        return open_path(s,o,w,path(i),zlen(w,path(i),8192),18446744073709551516,0,1961)
    if p == 1961:
        setctl(w,94,get(w,2592))
        return call(o,w,1962,5,ctl(w,94),1200,0,0,0,0,12)
    if p == 1962:
        if root_identity_matches(w,ctl(w,93)) == 0:
            return finish(o,w,65)
        return call(o,w,1963,3,ctl(w,94),0,0,0,0,0,0)
    if p == 1963:
        setctl(w,93,ctl(w,93)+1)
        return resume(s,o,w,1960)
    if p == 1965:
        n = final_document(w)
        if n == 0:
            return finish(o,w,65)
        setctl(w,82,n)
        return call(o,w,1950,257,ctl(w,4),const(55),655554,384,0,0,12)
    if p == 1950:
        if r < 3:
            return finish(o,w,74)
        setctl(w,83,r)
        return writing(o,w,r,7340032,ctl(w,82),1951)
    if p == 1951:
        return call(o,w,1952,74,ctl(w,83),0,0,0,0,0,0)
    if p == 1952:
        return reading(o,w,ctl(w,83),7864320,ctl(w,82),0,1953)
    if p == 1953:
        if same(w,7864320,7340032,ctl(w,82)) == 0:
            return finish(o,w,74)
        return call(o,w,1954,91,ctl(w,83),256,0,0,0,0,0)
    if p == 1954:
        return call(o,w,1955,3,ctl(w,83),0,0,0,0,0,0)
    if p == 1955:
        return call(o,w,1956,74,ctl(w,4),0,0,0,0,0,0)
    if p == 1956:
        setctl(w,84,0)
        return call(o,w,1957,1,1,7340032,ctl(w,82),0,0,0,12)
    if p == 1957:
        if r == 0 or r > ctl(w,82)-ctl(w,84):
            return finish(o,w,74)
        setctl(w,84,ctl(w,84)+r)
        if ctl(w,84) < ctl(w,82):
            return call(o,w,1957,1,1,7340032+ctl(w,84),ctl(w,82)-ctl(w,84),0,0,0,12)
        return finish(o,w,0)
    return finish(o,w,65)
'''


CONSTANTS = {
    0: "--source", 1: "--bootstrap", 2: "--frontend", 3: "--output", 4: "--cold",
    10: "toolchain", 11: "source-bootstrap", 12: "release", 13: "depot",
    14: "installed-rebuild", 15: "wheel", 16: "home", 17: "tmp", 19: "cold",
    20: "qualification/base/B3.flat", 21: "final-cold.json", 22: "cold-bundle.hiadat",
    23: "hia-cold", 24: "hia-source-bootstrap", 25: "hia-release-build",
    26: "hia-release-set", 27: "hia-wheel-build", 28: "store.hiapack",
    29: "build.receipt", 30: "examples/hia_bootstrap/cold_build_sources.hiadat",
    31: "source.manifest.hiasxm", 32: "toolchain.manifest.hiasxm", 33: "cold-inputs.receipt",
    34: "--toolchain", 35: "--bundle", 36: "--compiler", 37: "--cold-report",
    38: "--timeout-seconds", 39: "1800", 49: "install", 50: "verify",
    51: "--package", 52: "--package-sha256", 53: "3600", 54: WHEEL_NAME,
    55: "distribution.json", 56: "PATH=", 57: "LANG=C", 58: "LC_ALL=C", 59: "TZ=UTC",
    96: "schema", 97: "passed", 98: "sha256", 99: "bytes", 100: "files",
    101: "volumes", 102: "published", 103: "source_attested",
    104: "source_and_package_fenced", 105: "dispatch_qualification",
    106: "exact_native_v2_cold_admitted", 107: "negative_admission_controls",
    108: "source_seed_reproduces_current_B3", 109: "ordinary_reproduced_equal",
    110: "layout_modes", 111: "zip_readback_verified", 112: "package", 113: "compiler",
    114: "cold", 115: "wheel", 116: "release_format", 117: "collection",
    118: "hepta.hia.release-set-finalize.v1", 119: "hepta.hia.release-set-install.v1",
    120: "hepta.hia.native-wheel-build.v1", 121: "hepta.hia.native-distribution-build.v1",
    122: "status", 123: "NATIVE_COLD_SELFHOST_REPLAY_PASS", 124: "limits",
    125: "qualification_seconds", 126: "cleanup_seconds", 127: "returncode",
    128: "hepta.hia.selfhost-cold-replay.v2", 129: "source_count", 130: "members",
    131: "wheel_members", 132: "name", 133: "mode", 134: "true", 135: "cold_fresh",
    136: "false", 137: "wheel_path", 138: "source_and_inputs_unchanged",
    139: "installed_rebuild_equal", 140: "whole_worker_or_public_qualification_claimed",
    141: "examples/hia_bootstrap/cold_build_recipe.hiadat", 142: "--cold-only",
    143: "qualification_wall_limit_seconds", 144: "cleanup_wall_limit_seconds",
    145: "generation_sha256", 146: "qualification/base/B1.flat",
    147: "qualification/base/B2.flat", 148: "scope", 149: "cold_only",
    150: "distribution", 151: "native_distribution_qualified",
    152: "hepta.hia.native-distribution-cold.v1", 153: "path", 154: "source_manifest",
    155: "cold_directory", 156: "generations", 157: "B1", 158: "B2", 159: "B3",
    160: "wheel_receipt", 161: "source", 162: "bootstrap", 163: "frontend",
    164: "output", 165: "source_bootstrap", 166: "installation_root", 167: "stages",
    168: "executed", 169: "wall_limit_seconds", 170: "cleanup_wall_limit_seconds",
    171: "stdout", 172: "stderr", 173: "receipt", 174: "wheel_qualification",
    175: "artifact", 176: "toolchain_manifest", 177: "frontend_inputs",
    178: "native_qualification_source_only", 179: "source_total_bytes",
    180: "installed_members_verified", 181: "installed_verify_passed",
    190: "hia-native-distribution",
}
for _index, _name in enumerate(FRONTEND_INPUTS):
    CONSTANTS[40 + _index] = _name
for _index, (_name, *_bounds) in enumerate(STAGES):
    CONSTANTS[192 + _index] = _name
    for _stream, _offset in (("stdout", 64), ("stderr", 72), ("receipt", 80)):
        CONSTANTS[_offset + _index] = f"{_index:02d}-{_name}.{_stream}"


def _replace(text: str, before: str, after: str, count: int = 1) -> str:
    if text.count(before) != count:
        raise ValueError("reviewed helper relationship changed: " + before[:80])
    return text.replace(before, after)


def _path_helpers(cold_cli: str) -> str:
    """Carry the existing nofollow and no-Git-output safeguards verbatim."""
    text = _literal_module(cold_cli, "SOURCE")
    text = text.replace("put(w,2370,", "put(w,2368,").replace("get(w,2370)", "get(w,2368)")
    text = text.replace("flags = 655360", "flags = 657408")
    text = re.sub(r"@[A-Z_]+@", "0", text)
    names = ("copy_input", "open_path", "paths", "seal_request", "sealing")
    text = _functions(text, names)
    start = text.index("def paths(")
    end = text.index("\ndef seal_request(", start)
    body = text[start:end]
    body = _replace(body, "if failed(r):",
                    "if failed(r) and (p != 306 or r != 18446744073709551614):")
    body = _replace(body, "        put(w,2556,1)\n        return resume(s,o,w,301)",
                    "        put(w,2556,1)\n        if get(w,2524) == 2:\n"
                    "            put(w,2580,301)\n"
                    "            return call(o,w,306,262,r,61360,1200,256,0,0,60)\n"
                    "        return resume(s,o,w,301)")
    body = _replace(body, "        put(w,2556,1)\n        if get(w,2564) == get(w,2508):",
                    "        put(w,2556,1)\n        if get(w,2524) == 2:\n"
                    "            put(w,2580,307)\n"
                    "            return call(o,w,306,262,get(w,2548),61360,1200,256,0,0,60)\n"
                    "        return resume(s,o,w,307)\n    if p == 306:\n"
                    "        if r != 18446744073709551614:\n"
                    "            return finish(o,w,65)\n"
                    "        return resume(s,o,w,get(w,2580))\n    if p == 307:\n"
                    "        if get(w,2564) == get(w,2508):")
    return text[:start] + body + text[end:]


def _common_helpers(release: str) -> str:
    names = ("writing", "writing_at", "reading", "copying", "transfer", "hash_view",
             "hashing", "resume", "sha", "call", "finish", "minimum", "same",
             "same_input", "copyw", "failed", "uint", "get", "getn", "put")
    text = _functions(_literal_module(release, "POLICY"), names)
    old = _functions(text, ("uint",)).strip()
    text = _replace(text, old, """def uint(s:readbuf,at:u64,count:u64) -> u64:
    value = 0
    i = 0
    while i < count:
        value = value | (byte(s,at+i) << (i*8))
        i = i+1
    return value""")
    text = _replace(text, "return getn(w, at, 8)", "return word_load(w, at)")
    # This distinct coordinator profile streams a potentially four-volume input.
    # No request to sendfile exceeds the existing 64 KiB hash chunk size.
    text = _replace(text, "target, source, 872, count, 0, 0, 48",
                    "target, source, 872, minimum(count, 65536), 0, 0, 48")
    text = _replace(text, "get(w, 848), 872, get(w, 864), 0, 0, 48",
                    "get(w, 848), 872, minimum(get(w, 864), 65536), 0, 0, 48", 2)
    text = _replace(text, "failed(r) or r == 0 or r > get(w, 864)",
                    "failed(r) or r == 0 or r > minimum(get(w, 864), 65536)")
    return text


def _capture_helpers(cold_build: str) -> str:
    text = re.sub(r"@[A-Z_]+@", "0", _literal_module(cold_build, "SOURCE"))
    text = _functions(text, ("regular_capture", "capture_stable", "start_capture",
                             "capture", "lexical", "zeros"))
    text = _replace(text,
        "(links != 1 and (get(w,2424) == 0 or links != 0))",
        "(links != 1 and (get(w,2424) == 0 or links != 0) and (ctl(w,68) != 1 or links == 0))")
    return text


def _json_helpers(release_entry: str) -> str:
    original = _literal_module(release_entry, "POLICY_SOURCE")
    selected = ("json_parse", "json_value", "json_separator", "close_container",
                "value_done", "new_node", "number_end", "string_end", "whitespace",
                "text_equal", "string_compare", "kind", "token_start", "token_end",
                "following", "decoded", "hex4")
    nodes = ast.parse(_functions(original, selected)).body
    signatures = {node.name: [arg.arg for arg in node.args.args] for node in nodes}
    names = {name: name if name.startswith("json_") else "json_" + name for name in selected}

    class OneWorkspace(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            old = node.name
            node.name = names[old]
            args = []
            buffer_seen = False
            for arg in node.args.args:
                if arg.arg in ("s", "o", "w"):
                    if buffer_seen:
                        continue
                    buffer_seen = True
                    arg.arg = "w"
                    arg.annotation = ast.Name(id="mutbuf", ctx=ast.Load())
                args.append(arg)
            node.args.args = args
            node.body = [self.visit(child) for child in node.body]
            return node

        def visit_Call(self, node):
            original_name = node.func.id if isinstance(node.func, ast.Name) else None
            if original_name in signatures:
                args = []
                buffer_seen = False
                for parameter, value in zip(signatures[original_name], node.args, strict=True):
                    if parameter in ("s", "o", "w"):
                        if buffer_seen:
                            continue
                        buffer_seen = True
                    args.append(self.visit(value))
                node.args = args
                node.func.id = names[original_name]
                return node
            if original_name == "uint":
                node.func.id = "getn"
            return self.generic_visit(node)

        def visit_Name(self, node):
            if node.id in ("s", "o"):
                node.id = "w"
            return node

        def visit_Constant(self, node):
            if type(node.value) is int:
                if node.value == 1048576:
                    node.value = 5242880
                elif node.value == 262144:
                    node.value = 32768
            return node

    tree = ast.Module(body=[OneWorkspace().visit(node) for node in nodes], type_ignores=[])
    ast.fix_missing_locations(tree)
    return ast.unparse(tree) + "\n"


def _constants() -> str:
    items = [(61000, b"hia-native-distribution\0"), (61032, b"/\0"),
             (61040, b"\0"), (61360, b".git\0"), (61400, b"/proc/self/exe\0")]
    for index, value in sorted(CONSTANTS.items()):
        raw = value.encode("ascii") + b"\0"
        if not 0 <= index < 256 or len(raw) > 256:
            raise ValueError("distribution constant does not fit")
        items.append((900000 + 256 * index, raw))
    statements = []
    for at, raw in items:
        for offset in range(0, len(raw), 8):
            statements.append(f"    put(w,{at+offset},{int.from_bytes(raw[offset:offset+8], 'little')})")
    count = (len(statements) + 63) // 64
    text = "def constants(w:mutbuf) -> u64:\n"
    text += "".join(f"    constants_{index}(w)\n" for index in range(count))
    text += "    return 0\n"
    for index in range(count):
        text += f"\ndef constants_{index}(w:mutbuf) -> u64:\n"
        text += "\n".join(statements[index*64:(index+1)*64]) + "\n    return 0\n"
    return text


def source(root: Path = ROOT) -> str:
    """Return the native policy, with each inherited author read and pinned."""
    inputs = {name: _read(root, name) for name in INPUT_PINS if name.endswith(".py")}
    # Also bind the actual shared helper-author declaration, rather than relying
    # on an unpinned hosted helper imported from a different checkout.
    helper_tree = ast.parse(inputs["tools/generate_hia_cold_master_common.py"])
    declared = next(ast.literal_eval(node.value) for node in helper_tree.body
                    if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "HELPER_NAMES" for t in node.targets))
    if len(declared) != 20 or declared[0] != "writing" or declared[-1] != "put":
        raise ValueError("cold helper declaration differs")
    text = POLICY
    magic = {"ARGV": b"HIAARG01", "MANIFEST": b"HIASXM01", "AUTHORITY": b"HIATBS01",
             "SUB": b"HIASUB03", "SUB_OK": b"HIASBR01", "BOOT_OK": b"HIATBOK1",
             "POST_OK": b"HIASBOK1", "POST_INPUTS": b"HIASBIN1",
             "COLD_ADMIT": b"HIAADC01", "SET": b"HIASET01"}
    for key, value in magic.items():
        text = text.replace("@" + key + "@", str(int.from_bytes(value, "little")))
    if re.search(r"@[A-Z_]+@", text):
        raise ValueError("unresolved native constant")
    text += "\n" + _path_helpers(inputs["tools/generate_hia_cold_cli.py"])
    text += "\n" + _capture_helpers(inputs["tools/generate_hia_cold_build_entry.py"])
    text += "\n" + _common_helpers(inputs["tools/generate_hia_release_owner.py"])
    text += "\n" + _json_helpers(inputs["tools/generate_hia_release_build_entry.py"])
    text += "\ndef hex_digit(value:u64) -> u64:\n    return choose(value < 10,48+value,87+value)\n"
    text += "\n" + _constants()
    nodes = ast.parse(text).body
    names = [node.name for node in nodes if isinstance(node, ast.FunctionDef)]
    if len(names) != len(nodes) or len(set(names)) != len(names):
        raise ValueError("policy contains a duplicate or hosted statement")
    return text


MINI = r'''
def partial(s:readbuf,at:u64,count:u64) -> u64:
    value = 0
    i = 0
    while i < count:
        value = value | (byte(s,at+i) << (i*8))
        i = i+1
    return value

def put(w:mutbuf,at:u64,value:u64) -> u64:
    i = 0
    while i < 8:
        store(w,at+i,(value >> (i*8)) & 255)
        i = i+1
    return 0

def copy(s:readbuf,o:mutbuf,to:u64,start:u64,n:u64) -> u64:
    i = 0
    while i < n:
        store(o,to+i,byte(s,start+i))
        i = i+1
    return 0
'''


def template(root: Path = ROOT):
    path = root / "tools/hia_cold_build_entry_syscalls.S"
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != INPUT_PINS["tools/hia_cold_build_entry_syscalls.S"]:
        raise ValueError("distribution carrier source differs")
    with tempfile.TemporaryDirectory(prefix="hia-distribution-carrier-") as directory:
        obj = Path(directory) / "entry.o"
        binary = Path(directory) / "entry.bin"
        subprocess.run(["as", "--64", str(path), "-o", str(obj)], check=True, capture_output=True)
        subprocess.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(binary)], check=True, capture_output=True)
        symbols = {name: int(address, 16) for address, _, name in
                   (line.split() for line in subprocess.check_output(["nm", "-n", str(obj)], text=True).splitlines())}
        if symbols["_start"] != 0 or "R_X86_64" in subprocess.check_output(["objdump", "-r", str(obj)], text=True):
            raise ValueError("distribution carrier is not a closed mechanical image")
        code = binary.read_bytes()
    header = (b"\x7fELF\x02\x01\x01" + bytes(9)
              + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
              + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
              + struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    return header + code, {name: 176 + symbols[name] for name in
                           ("policy_hole", "sha_hole", "entry_pins", "entry_metadata")}


def packing_sources(root: Path = ROOT):
    """A source-build packer plus an independent nine-pin HIA binder."""
    prefix, offsets = template(root)
    policy_hole, sha_hole = offsets["policy_hole"], offsets["sha_hole"]
    metadata = offsets["entry_metadata"]
    pins = offsets["entry_pins"]
    text = f'''def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 26 or partial(s,0,8) != {int.from_bytes(b'HIADFP01','little')}:
        return 4294967295
    policy = partial(s,8,8)
    sha = partial(s,16,8)
    if policy == 0 or sha == 0 or policy > 1048576 or sha > 1048576 or length(s) != 24+policy+sha:
        return 4294967295
    size = {len(prefix)}+policy+sha
    if size > 4194304 or length(o) < size:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        piece = prefix[at:at+8]
        if len(piece) == 8:
            text += f"    put(o,{at},{int.from_bytes(piece,'little')})\n"
        else:
            text += "".join(f"    store(o,{at+index},{value})\n" for index, value in enumerate(piece))
    text += f'''    put(o,96,size)
    put(o,104,size)
    put(o,{metadata+8},policy)
    put(o,{metadata+16},sha)
    displacement = {len(prefix)-policy_hole-4}
'''
    for at, expression in ((policy_hole, str(len(prefix)-policy_hole-4)),
                           (sha_hole, f"{len(prefix)-sha_hole-4}+policy")):
        text += f"    displacement = {expression}\n"
        text += "".join(f"    store(o,{at+i},(displacement >> {8*i}) & 255)\n" for i in range(4))
    text += f"    copy(s,o,{len(prefix)},24,policy+sha)\n    return size\n" + MINI
    # Stateful source-build filter ABI: select `build`, feed one complete frame,
    # then finish.  Template bytes are independently fixed before inserting pins.
    bind = f'''def bind(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) < 256:
        return 17
    phase = word_load(w,0)
    mode = word_load(w,16)
    if phase == 0 and mode == 0:
        if length(s) != 21 or partial(s,0,8) != 1 or partial(s,8,8) != 5 or partial(s,16,5) != {int.from_bytes(b'build','little')}:
            return 16
        put(w,16,1)
        return 0
    if phase == 2 and mode == 3:
        return 3
    if phase != 1 or mode != 1 or length(s) < {296+len(prefix)+2} or partial(s,0,8) != {int.from_bytes(b'HIADFBD1','little')}:
        return 16
    size = length(s)-296
    if size > 4194304 or size > length(o):
        return 17
    policy = partial(s,{296+metadata+8},8)
    sha = partial(s,{296+metadata+16},8)
    if policy == 0 or sha == 0 or policy > 1048576 or sha > 1048576 or size != {len(prefix)}+policy+sha:
        return 16
    if partial(s,392,8) != size or partial(s,400,8) != size:
        return 16
    if partial(s,{296+policy_hole},4) != {len(prefix)-policy_hole-4} or partial(s,{296+sha_hole},4) != {len(prefix)-sha_hole-4}+policy:
        return 16
'''
    skip = set(range(96, 112)) | set(range(metadata+8, metadata+24))
    for at in (policy_hole, sha_hole):
        skip.update(range(at, at+4))
    checks = []
    at = 0
    while at < len(prefix):
        if at in skip:
            at += 1
            continue
        end = at+1
        while end < len(prefix) and end not in skip and end-at < 8:
            end += 1
        checks.append(f"    if partial(s,{296+at},{end-at}) != {int.from_bytes(prefix[at:end],'little')}:\n        return 0\n")
        at = end
    helpers = ""
    for index, start in enumerate(range(0, len(checks), 40)):
        bind += f"    if prefix_{index}(s) == 0:\n        return 16\n"
        helpers += f"\ndef prefix_{index}(s:readbuf) -> u64:\n" + "".join(checks[start:start+40]) + "    return 1\n"
    bind += f'''    i = 0
    while i < 9:
        at = 8+i*32
        if partial(s,at,8) | partial(s,at+8,8) | partial(s,at+16,8) | partial(s,at+24,8) == 0:
            return 16
        i = i+1
    copy(s,o,0,296,size)
    copy(s,o,{pins},8,288)
    put(w,88,size)
    put(w,16,3)
    return 0
''' + MINI + helpers
    return {"native_distribution_entry_packer": text,
            "native_distribution_entry_bind": bind}, {
        "prefix_bytes": len(prefix), "offsets": offsets,
        "carrier_sha256": sha256(prefix[176:]).hexdigest(),
        "binding_order": list(FRONTEND_INPUTS), "profile_maximum_elf_bytes": 4194304,
        "original_cold_entry_profile_unchanged": True,
    }


def outputs(root: Path = ROOT):
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_release_build_entry import document
    texts = {"native_distribution_entry": source(root)}
    packers, metadata = packing_sources(root)
    texts.update(packers)
    result = {}
    for name, policy in texts.items():
        doc = document(policy, name)
        result[f"examples/hia_bootstrap/{name}.hepta"] = render_assembly(doc).encode()
    metadata["sources"] = INPUT_PINS
    return result, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered, metadata = outputs(args.source)
    for name, raw in rendered.items():
        target = args.output / name
        if args.check:
            if target.read_bytes() != raw:
                raise ValueError("native distribution source is stale: " + name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        print(name, len(raw), sha256(raw).hexdigest(), flush=True)
    print(json.dumps(metadata, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
