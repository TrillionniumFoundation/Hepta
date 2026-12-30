# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Integer/byte packers. Markers are printable characters, never callable code."""
from hashlib import sha256
from struct import pack_into,unpack_from

from support import q,need,word

FORMATS = {
    "h12":("HIALPK01",1),
    "h14":("HIA4PK01",4),
    "h20":("HIA3PK01",3),
    "h21":("HIAWPK01",1),
    "h23":("HIAJPK01",1),
    "h25":("HIASUPK1",1),
    "h164":("HIAJSN01",1),
    "h167":("HIAAGNT2",4,0),
    "h170":("HIAUBPK1",4),
    "h199":("HIAPUB01",2),
    "h241 h242":("HIACTPK1",3),
    "h245":("HIACTIK1",3),
    "h247":("HIAMCPK1",1),
    "h250":("HIACV001",1),
    "h261":("HIAJCLI1",2,0),
    "h303":("HIAPCLI1",2),
    "h304":("HIARCLI1",2),
    "h305":("HIAWCLI1",2,1),
    "h307 h309":("HIAWJS01",1),
    "h311":("HIAWCP02",4,1),
    "h330":("HIAJCK02",3),
    "h332":("HIAJEK01",2),
    "h335":("HIAJLNK1",3),
    "h338":("HIAJOK01",2),
    "h343":("HIAJSBK1",4),
    "h345":("HIAJOPK1",2),
    "h381 r44 r108":("HIAJBP01",18),
    "h406 r67 r131":("HIARAU05",21),
    "h426 r85 r148":("HIAMSP03",24),
    "h436 h518 h519 h521 h522 h523 h525 h527 h528 h531 r290 r365 r543 r588 r607 r611":("HIAFLT01",1),
    "h442 h443":("HIAINS01",2),
    "h445":("HIASPK01",3),
    "h456":("HIAKWB01",2,(2<<32)|1),
    "h464":("HIASBL01",3),
    "r255":("HIAATPK1",1),
    "r301":("HCFGMCP3",17,0),
    "r303 r304 r308":("HCFGPCK2",11,0),
    "r306":("HRCVPK71",7),
    "r337":("HIAENTP1",1),
    "r353":("HFLKPK01",1),
    "r355":("HFLKSPK1",3),
    "r357":("HFLSPK01",1),
    "r363":("HFSPPK02",1),
    "r384":("HIAIOP01",1),
    "r398":("HLCREPK1",1),
    "r400":("HLCSPPK1",7),
    "r477":("HPRTMCP1",17,0),
    "r493 r498 r501":("HRGELF01",2),
    "r496":("HRGPK601",6),
    "r503":("HRAMELF1",3),
    "r505":("HRAPELF1",4),
    "r507":("HRASELF1",5),
    "r511":("HRRFELF1",4),
    "r519":("HRDSElf1",1),
    "r522":("HRPPCK01",1),
    "r532":("HRCNPK01",3),
    "r555":("HSCFPK01",1),
    "r557":("HSCMPK01",1),
    "r560":("HSCPPK01",4),
    "r562":("HSHFGPK1",3),
    "r566 r568":("HSHPPK01",1),
    "r626":("HFWCPK01",8),
    "r783":("HIALODP1",1),
}
TEMPLATES = (528,630,642,651,679,743,764)


def frame(tag,count,tail,width):
    parts = [bytes([65+j])*width for j in range(count)]
    header = tag.encode()+q(*map(len,parts),*tail)
    if tag == "HIAUBPK1":
        header = tag.encode()+q(1,4,0,*map(len,parts),0,0,0,0)
    elif tag == "HIAMCPK1":
        header = tag.encode()+q(0)
    elif tag == "HIACTPK1":
        header = tag.encode()+q(width,1,1024,128,64,3,1,width,width,1,0)
    elif tag == "HSHFGPK1":
        header = tag.encode()+q(count,*map(len,parts))
    elif tag == "HIAMSP03":
        header += sha256(parts[-2]).digest()+sha256(parts[-1]).digest()
    return header+b"".join(parts),parts


def check(idx,tag,n,out,parts):
    need(128 <= n <= len(out),"package extent")
    data = out[:n]
    if tag == "HIAUBPK1":
        need(data[8:16] == b"HIAUNIT1","unit header")
    elif idx == "h241":
        need(data[:24] == b"HIAINP01"+q(1,176),"in-process header")
    else:
        kind = 1 if idx == "r562" else 2
        need(data[:7] == b"\x7fELF\2\1\1" and unpack_from("<HHI",data,16) == (kind,62,1),"container")
        if kind == 2:
            need(word(data,96) == n,"load extent")
    if idx in ("r560","r562"):
        offset = 7536 if idx == "r560" else 64
        for value in parts:
            need(data[offset:offset+len(value)] == value,"aligned field")
            offset += (len(value)+15) & -16
    else:
        need(data.endswith(b"".join(parts)),"ordered components")
    if tag == "HIAMSP03":
        need(all(sha256(value).digest() in data[:n-sum(map(len,parts))] for value in parts[-2:]),"payload tags")


def packers(t):
    for group,(tag,count,*tail) in FORMATS.items():
        for idx in group.split():
            for width in (24,40):
                request,parts = frame(tag,count,tail,width)
                n,o,_ = t.call(idx,"width-"+str(width),request)
                check(idx,tag,n,o,parts)
            n,o,_ = t.call(idx,"short-header",request[:7],negative=True)
            expected = 16 if idx in {"h12","h14","h20","h21","h170"} else 0xffffffff
            need(n == expected and not any(o),"short package")
    templates(t)


def templates(t):
    # A structural data fixture with no code at the designated address.
    image = bytearray(256)
    image[:7] = b"\x7fELF\2\1\1"
    pack_into("<HHIQQQIHHHHHH",image,16,2,62,1,4194536,64,0,0,64,56,3,0,0,0)
    pack_into("<II6Q",image,64,1,5,0,4194304,4194304,256,256,4096)
    pack_into("<II6Q",image,120,1,6,256,4194560,4194560,0,0,4096)
    pack_into("<II6Q",image,176,0x6474e551,6,0,0,0,0,0,16)
    for i in TEMPLATES:
        for size in (5,37):
            raw = b"HIAIMG02"+q(256,1,0,0)+image+q(size)+b"D"*size
            n,o,_ = t.call("r"+str(i),"payload-"+str(size),raw)
            want = image.copy()
            want[96:112] = q(256+size,256+size)
            want[128:152] = q(4096,4198400,4198400)
            expected = b"HIAIMR02"+q(0,4096,0)+want+b"D"*size
            need(n == 32 and o == expected.ljust(len(o),b"\0"),"projection")
