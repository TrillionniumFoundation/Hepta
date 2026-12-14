"""Author bounded HIA release collections without widening HIAREL01/02.

HIASET01 binds each legacy volume and every member with SHA256. The legacy
volume domains remain 384 members and 256 MiB. A collection has at most four
volumes and 400 total members. All views are disjoint; a mechanical transport
must freeze the complete source before entry. Python only authors HIA source.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document

ROOT = Path(__file__).resolve().parents[1]

CONSTANTS = {"WORK_BYTES":65536,"MEMBER_LIMIT":400,"VOLUME_MEMBERS":384,"VOLUME_COUNT":4,"VOLUME_LIMIT":268435456,"LEGACY_LIMIT":134217728,"MANIFEST_LIMIT":131072,"SET_LIMIT":1073872896,"REQUEST_LIMIT":1073741888,"STATE":2048,"TABLE":4096,"ROW":96,"VOL_TABLE":42496,"DIGEST":1280,"INVALID":4294967295,"SPACE":4294967294,"IDENTITY":4294967293}
# Fixed storage shared with the directory producer, attestation and installer.
# The original per-volume and legacy file-count bounds remain in force.
def check_layout():
    count = CONSTANTS["MEMBER_LIMIT"]
    if (CONSTANTS["TABLE"] + count * CONSTANTS["ROW"] != CONSTANTS["VOL_TABLE"]
        or CONSTANTS["VOL_TABLE"] + CONSTANTS["VOLUME_COUNT"] * 64 > CONSTANTS["WORK_BYTES"]
        or CONSTANTS["VOL_TABLE"] + count * 32 > CONSTANTS["WORK_BYTES"]
        or 8192 + count * 256 > 110592 or 110592 + count * 8 > 131072
        or count * (1 + 127 + 32) > 65536):
        raise ValueError("overlapping or insufficient HIASET01 work areas")

check_layout()
MAGICS = {"REQUEST_MAGIC":"HIASETQ1","SET_MAGIC":"HIASET01","RECEIPT_MAGIC":"HIASETS1","PLAN_MAGIC":"HIASETP1","PLAN_REPLY_MAGIC":"HIASPLN1","LEGACY_MAGIC":"HIAREL01","EXTENDED_MAGIC":"HIAREL02"}

COMMON = r'''
def scan_volume(s:readbuf,w:mutbuf,base:u64,size:u64,number:u64) -> u64:
    if size < 24 or size > VOLUME_LIMIT or base > length(s) or size > length(s) - base:
        return 0
    magic = word_load(s,base)
    count = word_load(s,base+8)
    if word_load(s,base+16) != 0 or count == 0 or count > VOLUME_MEMBERS:
        return 0
    if magic != LEGACY_MAGIC and magic != EXTENDED_MAGIC:
        return 0
    extended = count > 256 or size > LEGACY_LIMIT
    if (magic == EXTENDED_MAGIC) != extended:
        return 0
    first = word_load(w,STATE)
    if first > MEMBER_LIMIT or count > MEMBER_LIMIT - first:
        return 0
    at = 24
    index = 0
    while index < count:
        if at > size or size - at < 24:
            return 0
        n = word_load(s,base+at)
        mode = word_load(s,base+at+8)
        extent = word_load(s,base+at+16)
        at = at+24
        if n == 0 or n > 127 or n > size-at or (mode != 256 and mode != 320):
            return 0
        name = base+at
        if name_ok(s,name,n) == 0:
            return 0
        if first+index != 0:
            previous = TABLE+(first+index-1)*ROW
            if ordered(s,word_load(w,previous),word_load(w,previous+8),name,n) != 1:
                return 0
        at = at+n
        if extent > size-at:
            return 0
        row = TABLE+(first+index)*ROW
        word_store(w,row,name)
        word_store(w,row+8,n)
        word_store(w,row+16,mode)
        word_store(w,row+24,extent)
        word_store(w,row+32,number)
        word_store(w,row+40,at)
        word_store(w,row+48,base+at)
        word_store(w,row+56,0)
        sha_read(s,base+at,extent,w)
        copy_within(w,DIGEST,row+64,32)
        total = word_load(w,STATE+8)
        if total > SET_LIMIT or extent > SET_LIMIT-total:
            return 0
        word_store(w,STATE+8,total+extent)
        at = at+extent
        index = index+1
    if at != size:
        return 0
    row = VOL_TABLE+number*64
    word_store(w,row,base)
    word_store(w,row+8,size)
    word_store(w,row+16,first)
    word_store(w,row+24,count)
    sha_read(s,base,size,w)
    copy_within(w,DIGEST,row+32,32)
    word_store(w,STATE,first+count)
    return 1

def manifest_size(w:mutbuf,count:u64,volumes:u64) -> u64:
    total = 64+volumes*64
    index = 0
    while index < count:
        total = total+72+word_load(w,TABLE+index*ROW+8)
        index = index+1
    return total

def name_ok(s:readbuf,at:u64,n:u64) -> u64:
    i = 0
    while i < n:
        ch = byte(s,at+i)
        allowed = (ch >= 48 and ch <= 57) or (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122)
        if allowed == False:
            if i == 0 or (ch != 46 and ch != 95 and ch != 45):
                return 0
        i = i+1
    return 1

def ordered(s:readbuf,a:u64,an:u64,b:u64,bn:u64) -> u64:
    i = 0
    while i < an and i < bn:
        av = byte(s,a+i)
        bv = byte(s,b+i)
        if av < bv:
            return 1
        if av > bv:
            return 0
        i = i+1
    if an < bn:
        return 1
    return 0

def same_digest(s:readbuf,at:u64,w:mutbuf,other:u64) -> u64:
    i = 0
    while i < 32:
        if word_load(s,at+i) != word_load(w,other+i):
            return 0
        i = i+8
    return 1

def same_name(s:readbuf,a:u64,b:u64,n:u64) -> u64:
    i = 0
    while i < n:
        if byte(s,a+i) != byte(s,b+i):
            return 0
        i = i+1
    return 1

def copy_read(s:readbuf,src:u64,o:mutbuf,dst:u64,size:u64) -> u64:
    i = 0
    while size-i >= 8:
        word_store(o,dst+i,word_load(s,src+i))
        i = i+8
    while i < size:
        store(o,dst+i,byte(s,src+i))
        i = i+1
    return 0

def copy_within(w:mutbuf,src:u64,dst:u64,size:u64) -> u64:
    i = 0
    while i < size:
        store(w,dst+i,byte(w,src+i))
        i = i+1
    return 0

def copy_work(w:mutbuf,src:u64,o:mutbuf,dst:u64,size:u64) -> u64:
    i = 0
    while size-i >= 8:
        word_store(o,dst+i,word_load(w,src+i))
        i = i+8
    while i < size:
        store(o,dst+i,byte(w,src+i))
        i = i+1
    return 0
'''

MAKE = r'''
def make(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) != WORK_BYTES or length(s) < 64 or length(s) > REQUEST_LIMIT:
        return INVALID
    if word_load(s,0) != REQUEST_MAGIC or word_load(s,8) != 1 or word_load(s,24) != 0:
        return INVALID
    volumes = word_load(s,16)
    if volumes == 0 or volumes > VOLUME_COUNT:
        return INVALID
    index = volumes
    while index < VOLUME_COUNT:
        if word_load(s,32+index*8) != 0:
            return INVALID
        index = index+1
    word_store(w,STATE,0)
    word_store(w,STATE+8,0)
    at = 64
    index = 0
    while index < volumes:
        size = word_load(s,32+index*8)
        if scan_volume(s,w,at,size,index) == 0:
            return INVALID
        at = at+size
        index = index+1
    if at != length(s):
        return INVALID
    count = word_load(w,STATE)
    manifest = manifest_size(w,count,volumes)
    if manifest > MANIFEST_LIMIT:
        return INVALID
    total = manifest+length(s)-64
    if total > SET_LIMIT:
        return INVALID
    if length(o) < total:
        return SPACE
    word_store(o,0,SET_MAGIC)
    word_store(o,8,1)
    word_store(o,16,volumes)
    word_store(o,24,count)
    word_store(o,32,manifest)
    word_store(o,40,total)
    word_store(o,48,word_load(w,STATE+8))
    word_store(o,56,0)
    at = manifest
    index = 0
    while index < volumes:
        row = VOL_TABLE+index*64
        target = 64+index*64
        size = word_load(w,row+8)
        word_store(o,target,at)
        word_store(o,target+8,size)
        word_store(o,target+16,word_load(w,row+16))
        word_store(o,target+24,word_load(w,row+24))
        copy_work(w,row+32,o,target+32,32)
        copy_read(s,word_load(w,row),o,at,size)
        at = at+size
        index = index+1
    at = 64+volumes*64
    index = 0
    while index < count:
        row = TABLE+index*ROW
        n = word_load(w,row+8)
        word_store(o,at,n)
        word_store(o,at+8,word_load(w,row+16))
        word_store(o,at+16,word_load(w,row+24))
        word_store(o,at+24,word_load(w,row+32))
        word_store(o,at+32,word_load(w,row+40))
        copy_work(w,row+64,o,at+40,32)
        copy_read(s,word_load(w,row),o,at+72,n)
        at = at+72+n
        index = index+1
    return total
'''

ADMIT = r'''
def admit(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) != WORK_BYTES or length(s) < 64 or length(s) > SET_LIMIT:
        return INVALID
    if word_load(s,0) != SET_MAGIC or word_load(s,8) != 1 or word_load(s,56) != 0:
        return INVALID
    volumes = word_load(s,16)
    count = word_load(s,24)
    manifest = word_load(s,32)
    if volumes == 0 or volumes > VOLUME_COUNT or count == 0 or count > MEMBER_LIMIT:
        return INVALID
    if word_load(s,40) != length(s) or manifest > MANIFEST_LIMIT or manifest > length(s):
        return INVALID
    if manifest < 64+volumes*64+count*73:
        return INVALID
    word_store(w,STATE,0)
    word_store(w,STATE+8,0)
    at = manifest
    index = 0
    while index < volumes:
        declared = 64+index*64
        if word_load(s,declared) != at or word_load(s,declared+16) != word_load(w,STATE):
            return INVALID
        size = word_load(s,declared+8)
        if scan_volume(s,w,at,size,index) == 0:
            return INVALID
        row = VOL_TABLE+index*64
        if word_load(s,declared+24) != word_load(w,row+24):
            return INVALID
        if same_digest(s,declared+32,w,row+32) == 0:
            return IDENTITY
        at = at+size
        index = index+1
    if at != length(s) or word_load(w,STATE) != count or word_load(s,48) != word_load(w,STATE+8):
        return INVALID
    if manifest_size(w,count,volumes) != manifest:
        return INVALID
    at = 64+volumes*64
    index = 0
    while index < count:
        row = TABLE+index*ROW
        n = word_load(w,row+8)
        if at > manifest or manifest-at < 72 or n > manifest-at-72:
            return INVALID
        if word_load(s,at) != n or word_load(s,at+8) != word_load(w,row+16):
            return INVALID
        if word_load(s,at+16) != word_load(w,row+24) or word_load(s,at+24) != word_load(w,row+32):
            return INVALID
        if word_load(s,at+32) != word_load(w,row+40):
            return INVALID
        if same_digest(s,at+40,w,row+64) == 0:
            return IDENTITY
        if same_name(s,at+72,word_load(w,row),n) == 0:
            return INVALID
        at = at+72+n
        index = index+1
    if at != manifest:
        return INVALID
    if length(o) < 96:
        return SPACE
    sha_read(s,0,length(s),w)
    word_store(o,0,RECEIPT_MAGIC)
    word_store(o,8,1)
    word_store(o,16,volumes)
    word_store(o,24,count)
    word_store(o,32,length(s))
    word_store(o,40,word_load(w,STATE+8))
    word_store(o,48,manifest)
    word_store(o,56,0)
    copy_work(w,DIGEST,o,64,32)
    return 96
'''

PLAN = r'''
def plan(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) != WORK_BYTES or length(s) < 32 or length(s) > MANIFEST_LIMIT:
        return INVALID
    if word_load(s,0) != PLAN_MAGIC or word_load(s,8) != 1 or word_load(s,24) != 0:
        return INVALID
    count = word_load(s,16)
    if count == 0 or count > MEMBER_LIMIT:
        return INVALID
    at = 32
    index = 0
    volume = 0
    first = 0
    current = 24
    payload = 0
    previous_name = 0
    previous_size = 0
    while index < count:
        if at > length(s) or length(s)-at < 56:
            return INVALID
        n = word_load(s,at)
        mode = word_load(s,at+8)
        size = word_load(s,at+16)
        if n == 0 or n > 127 or n > length(s)-at-56 or (mode != 256 and mode != 320):
            return INVALID
        if size > VOLUME_LIMIT-24-24-n or name_ok(s,at+56,n) == 0:
            return INVALID
        if index != 0:
            if ordered(s,previous_name,previous_size,at+56,n) != 1:
                return INVALID
        previous_name = at+56
        previous_size = n
        extent = 24+n+size
        if index-first >= VOLUME_MEMBERS or extent > VOLUME_LIMIT-current:
            row = VOL_TABLE+volume*32
            word_store(w,row,first)
            word_store(w,row+8,index-first)
            word_store(w,row+16,current)
            word_store(w,row+24,payload)
            volume = volume+1
            if volume >= VOLUME_COUNT:
                return INVALID
            first = index
            current = 24
            payload = 0
        current = current+extent
        payload = payload+size
        at = at+56+n
        index = index+1
    if at != length(s):
        return INVALID
    row = VOL_TABLE+volume*32
    word_store(w,row,first)
    word_store(w,row+8,count-first)
    word_store(w,row+16,current)
    word_store(w,row+24,payload)
    volumes = volume+1
    size = 64+volumes*32
    if length(o) < size:
        return SPACE
    sha_read(s,0,length(s),w)
    word_store(o,0,PLAN_REPLY_MAGIC)
    word_store(o,8,1)
    word_store(o,16,volumes)
    word_store(o,24,count)
    copy_work(w,DIGEST,o,32,32)
    copy_work(w,VOL_TABLE,o,64,volumes*32)
    return size
'''

SHA_HELPERS = r'''def sha_read(s: readbuf, at: u64, size: u64, w: mutbuf) -> u64:
    sha_init(w)
    padded = size + 72 & 18446744073709551552
    block = 0
    while block < padded:
        if block < size and size - block >= 64:
            i = 0
            while i < 64:
                word_store(w, 1112 + i, word_load(s, at + block + i))
                i = i + 8
        else:
            i = 0
            while i < 64:
                index = block + i
                value = 0
                if index < size:
                    value = byte(s, at + index)
                elif index == size:
                    value = 128
                elif index >= padded - 8:
                    value = size << 3 >> (padded - 1 - index) * 8 & 255
                store(w, 1112 + i, value)
                i = i + 1
        sha_compress(w)
        block = block + 64
    i = 0
    while i < 8:
        value = word_load(w, 1024 + i * 8)
        j = 0
        while j < 4:
            store(w, 1280 + i * 4 + j, value >> (3 - j) * 8 & 255)
            j = j + 1
        i = i + 1
    return 0

def sha_init(w: mutbuf) -> u64:
    word_store(w, 0, 1116352408)
    word_store(w, 8, 1899447441)
    word_store(w, 16, 3049323471)
    word_store(w, 24, 3921009573)
    word_store(w, 32, 961987163)
    word_store(w, 40, 1508970993)
    word_store(w, 48, 2453635748)
    word_store(w, 56, 2870763221)
    word_store(w, 64, 3624381080)
    word_store(w, 72, 310598401)
    word_store(w, 80, 607225278)
    word_store(w, 88, 1426881987)
    word_store(w, 96, 1925078388)
    word_store(w, 104, 2162078206)
    word_store(w, 112, 2614888103)
    word_store(w, 120, 3248222580)
    word_store(w, 128, 3835390401)
    word_store(w, 136, 4022224774)
    word_store(w, 144, 264347078)
    word_store(w, 152, 604807628)
    word_store(w, 160, 770255983)
    word_store(w, 168, 1249150122)
    word_store(w, 176, 1555081692)
    word_store(w, 184, 1996064986)
    word_store(w, 192, 2554220882)
    word_store(w, 200, 2821834349)
    word_store(w, 208, 2952996808)
    word_store(w, 216, 3210313671)
    word_store(w, 224, 3336571891)
    word_store(w, 232, 3584528711)
    word_store(w, 240, 113926993)
    word_store(w, 248, 338241895)
    word_store(w, 256, 666307205)
    word_store(w, 264, 773529912)
    word_store(w, 272, 1294757372)
    word_store(w, 280, 1396182291)
    word_store(w, 288, 1695183700)
    word_store(w, 296, 1986661051)
    word_store(w, 304, 2177026350)
    word_store(w, 312, 2456956037)
    word_store(w, 320, 2730485921)
    word_store(w, 328, 2820302411)
    word_store(w, 336, 3259730800)
    word_store(w, 344, 3345764771)
    word_store(w, 352, 3516065817)
    word_store(w, 360, 3600352804)
    word_store(w, 368, 4094571909)
    word_store(w, 376, 275423344)
    word_store(w, 384, 430227734)
    word_store(w, 392, 506948616)
    word_store(w, 400, 659060556)
    word_store(w, 408, 883997877)
    word_store(w, 416, 958139571)
    word_store(w, 424, 1322822218)
    word_store(w, 432, 1537002063)
    word_store(w, 440, 1747873779)
    word_store(w, 448, 1955562222)
    word_store(w, 456, 2024104815)
    word_store(w, 464, 2227730452)
    word_store(w, 472, 2361852424)
    word_store(w, 480, 2428436474)
    word_store(w, 488, 2756734187)
    word_store(w, 496, 3204031479)
    word_store(w, 504, 3329325298)
    word_store(w, 1024, 1779033703)
    word_store(w, 1032, 3144134277)
    word_store(w, 1040, 1013904242)
    word_store(w, 1048, 2773480762)
    word_store(w, 1056, 1359893119)
    word_store(w, 1064, 2600822924)
    word_store(w, 1072, 528734635)
    word_store(w, 1080, 1541459225)
    return 0

def sha_compress(w: mutbuf) -> u64:
    i = 0
    while i < 16:
        value = 0
        j = 0
        cold_word_at = 1112 + i * 4
        value = byte(w, cold_word_at) << 24 | byte(w, cold_word_at + 1) << 16 | byte(w, cold_word_at + 2) << 8 | byte(w, cold_word_at + 3)
        word_store(w, 512 + i * 8, value)
        i = i + 1
        value = 0
        j = 0
        cold_word_at = 1112 + i * 4
        value = byte(w, cold_word_at) << 24 | byte(w, cold_word_at + 1) << 16 | byte(w, cold_word_at + 2) << 8 | byte(w, cold_word_at + 3)
        word_store(w, 512 + i * 8, value)
        i = i + 1
        value = 0
        j = 0
        cold_word_at = 1112 + i * 4
        value = byte(w, cold_word_at) << 24 | byte(w, cold_word_at + 1) << 16 | byte(w, cold_word_at + 2) << 8 | byte(w, cold_word_at + 3)
        word_store(w, 512 + i * 8, value)
        i = i + 1
        value = 0
        j = 0
        cold_word_at = 1112 + i * 4
        value = byte(w, cold_word_at) << 24 | byte(w, cold_word_at + 1) << 16 | byte(w, cold_word_at + 2) << 8 | byte(w, cold_word_at + 3)
        word_store(w, 512 + i * 8, value)
        i = i + 1
    while i < 64:
        x = word_load(w, 512 + (i - 15) * 8)
        y = word_load(w, 512 + (i - 2) * 8)
        sx = (x >> 7 | x << 25 & 4294967295) ^ (x >> 18 | x << 14 & 4294967295) ^ x >> 3
        sy = (y >> 17 | y << 15 & 4294967295) ^ (y >> 19 | y << 13 & 4294967295) ^ y >> 10
        value = word_load(w, 512 + (i - 16) * 8) + sx + word_load(w, 512 + (i - 7) * 8) + sy & 4294967295
        word_store(w, 512 + i * 8, value)
        i = i + 1
        x = word_load(w, 512 + (i - 15) * 8)
        y = word_load(w, 512 + (i - 2) * 8)
        sx = (x >> 7 | x << 25 & 4294967295) ^ (x >> 18 | x << 14 & 4294967295) ^ x >> 3
        sy = (y >> 17 | y << 15 & 4294967295) ^ (y >> 19 | y << 13 & 4294967295) ^ y >> 10
        value = word_load(w, 512 + (i - 16) * 8) + sx + word_load(w, 512 + (i - 7) * 8) + sy & 4294967295
        word_store(w, 512 + i * 8, value)
        i = i + 1
        x = word_load(w, 512 + (i - 15) * 8)
        y = word_load(w, 512 + (i - 2) * 8)
        sx = (x >> 7 | x << 25 & 4294967295) ^ (x >> 18 | x << 14 & 4294967295) ^ x >> 3
        sy = (y >> 17 | y << 15 & 4294967295) ^ (y >> 19 | y << 13 & 4294967295) ^ y >> 10
        value = word_load(w, 512 + (i - 16) * 8) + sx + word_load(w, 512 + (i - 7) * 8) + sy & 4294967295
        word_store(w, 512 + i * 8, value)
        i = i + 1
        x = word_load(w, 512 + (i - 15) * 8)
        y = word_load(w, 512 + (i - 2) * 8)
        sx = (x >> 7 | x << 25 & 4294967295) ^ (x >> 18 | x << 14 & 4294967295) ^ x >> 3
        sy = (y >> 17 | y << 15 & 4294967295) ^ (y >> 19 | y << 13 & 4294967295) ^ y >> 10
        value = word_load(w, 512 + (i - 16) * 8) + sx + word_load(w, 512 + (i - 7) * 8) + sy & 4294967295
        word_store(w, 512 + i * 8, value)
        i = i + 1
    a = word_load(w, 1024)
    b = word_load(w, 1032)
    c = word_load(w, 1040)
    d = word_load(w, 1048)
    e = word_load(w, 1056)
    f = word_load(w, 1064)
    g = word_load(w, 1072)
    h = word_load(w, 1080)
    i = 0
    while i < 64:
        s1 = (e >> 6 | e << 26 & 4294967295) ^ (e >> 11 | e << 21 & 4294967295) ^ (e >> 25 | e << 7 & 4294967295)
        choose_bits = e & f ^ (4294967295 ^ e) & g
        t1 = h + s1 + choose_bits + word_load(w, i * 8) + word_load(w, 512 + i * 8) & 4294967295
        s0 = (a >> 2 | a << 30 & 4294967295) ^ (a >> 13 | a << 19 & 4294967295) ^ (a >> 22 | a << 10 & 4294967295)
        majority = a & b ^ a & c ^ b & c
        t2 = s0 + majority & 4294967295
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        i = i + 1
        s1 = (e >> 6 | e << 26 & 4294967295) ^ (e >> 11 | e << 21 & 4294967295) ^ (e >> 25 | e << 7 & 4294967295)
        choose_bits = e & f ^ (4294967295 ^ e) & g
        t1 = h + s1 + choose_bits + word_load(w, i * 8) + word_load(w, 512 + i * 8) & 4294967295
        s0 = (a >> 2 | a << 30 & 4294967295) ^ (a >> 13 | a << 19 & 4294967295) ^ (a >> 22 | a << 10 & 4294967295)
        majority = a & b ^ a & c ^ b & c
        t2 = s0 + majority & 4294967295
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        i = i + 1
        s1 = (e >> 6 | e << 26 & 4294967295) ^ (e >> 11 | e << 21 & 4294967295) ^ (e >> 25 | e << 7 & 4294967295)
        choose_bits = e & f ^ (4294967295 ^ e) & g
        t1 = h + s1 + choose_bits + word_load(w, i * 8) + word_load(w, 512 + i * 8) & 4294967295
        s0 = (a >> 2 | a << 30 & 4294967295) ^ (a >> 13 | a << 19 & 4294967295) ^ (a >> 22 | a << 10 & 4294967295)
        majority = a & b ^ a & c ^ b & c
        t2 = s0 + majority & 4294967295
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        i = i + 1
        s1 = (e >> 6 | e << 26 & 4294967295) ^ (e >> 11 | e << 21 & 4294967295) ^ (e >> 25 | e << 7 & 4294967295)
        choose_bits = e & f ^ (4294967295 ^ e) & g
        t1 = h + s1 + choose_bits + word_load(w, i * 8) + word_load(w, 512 + i * 8) & 4294967295
        s0 = (a >> 2 | a << 30 & 4294967295) ^ (a >> 13 | a << 19 & 4294967295) ^ (a >> 22 | a << 10 & 4294967295)
        majority = a & b ^ a & c ^ b & c
        t2 = s0 + majority & 4294967295
        h = g
        g = f
        f = e
        e = d + t1 & 4294967295
        d = c
        c = b
        b = a
        a = t1 + t2 & 4294967295
        i = i + 1
    word_store(w, 1024, word_load(w, 1024) + a & 4294967295)
    word_store(w, 1032, word_load(w, 1032) + b & 4294967295)
    word_store(w, 1040, word_load(w, 1040) + c & 4294967295)
    word_store(w, 1048, word_load(w, 1048) + d & 4294967295)
    word_store(w, 1056, word_load(w, 1056) + e & 4294967295)
    word_store(w, 1064, word_load(w, 1064) + f & 4294967295)
    word_store(w, 1072, word_load(w, 1072) + g & 4294967295)
    word_store(w, 1080, word_load(w, 1080) + h & 4294967295)
    return 0
'''

def source_program(kind):
    entries = {"plan": PLAN, "make": MAKE, "admit": ADMIT}
    if kind not in entries:
        raise ValueError("unknown native collection component")
    values = {**CONSTANTS, **{name: int.from_bytes(raw.encode("ascii"), "little")
                            for name, raw in MAGICS.items()}}
    class Resolve(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in values:
                return ast.copy_location(ast.Constant(values[node.id]), node)
            return node
    tree = ast.parse(entries[kind] + COMMON + SHA_HELPERS)
    tree = ast.fix_missing_locations(Resolve().visit(tree))
    return ast.unparse(tree) + "\n"

def render(kind):
    return render_assembly(document(source_program(kind), "release_collection_" + kind))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for kind in ("plan", "make", "admit"):
        raw = render(kind).encode()
        path = args.root / "examples/hia_bootstrap" / ("release_collection_" + kind + ".hepta")
        if args.check:
            if path.read_bytes() != raw:
                raise SystemExit("collection HIA source differs: " + kind)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        print(kind, len(raw), sha256(raw).hexdigest(), flush=True)

if __name__ == "__main__":
    main()
