"""Validate the exact standalone AArch64 objects before building a PIE."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import struct

HERE=Path(__file__).resolve().parent
NAMES=("hia_scalar","hia_neon","rust_scalar","rust_swar")
CORE="5186de13e14d4b2739cfd76e5e43c46281edfb2062926bd0c8488f865c26a79a"
SOURCE="eda584d83bb825a466cafcbc3acecb951e0a8d27fda0b62c05afb706aa94420b"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(b):
    return sha256(b).hexdigest()


def header(raw,kind):
    ident,k,machine,ver,entry,ph,sh,flags,hs,ps,pn,ss,sn,strings=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    require(ident[:7]==b"\x7fELF\x02\x01\x01" and (k,machine,ver,hs,ss)==(kind,183,1,64,64),"unknown binary")
    require(1<=sn<=256 and sh+sn*ss<=len(raw),"bad section table")
    sections=[struct.unpack_from("<IIQQQQIIQQ",raw,sh+i*ss) for i in range(sn)]
    return sections,entry,ph,ps,pn


def symbols(raw,sections):
    tab,=[s for s in sections if s[1]==2]
    require(tab[9]==24 and tab[5]%24==0 and tab[4]+tab[5]<=len(raw),"bad symbol table")
    name=sections[tab[6]]
    names=raw[name[4]:name[4]+name[5]]
    for off in range(tab[4],tab[4]+tab[5],24):
        key,info,_,idx,addr,n=struct.unpack_from("<IBBHQQ",raw,off)
        if key:
            yield names[key:].split(b"\0",1)[0].decode(),info,idx,addr,n


def body(raw,name):
    sections,*_=header(raw,1)
    index,=[i for i,s in enumerate(sections) if s[2]&4 and s[5]>0]
    sec=sections[index]
    require(sec[1]==1 and sec[2]&3==2 and sec[4]+sec[5]<=len(raw),"bad executable section")
    require(not any(s[1] in (4,9) and s[7]==index and s[5] for s in sections),"text relocations")
    exported=[(k,t,i,a,n) for k,t,i,a,n in symbols(raw,sections) if t>>4 in (1,2)]
    require(exported==[(name,18,index,0,sec[5])],"unexpected import, alias or extent")
    return raw[sec[4]:sec[4]+sec[5]]


def load():
    data=json.loads((HERE/"objects.json").read_bytes())
    require(data["core_sha256"]==CORE and data["source_sha256"]==SOURCE,"wrong HIA program")
    require(set(data["objects"])==set(NAMES),"incomplete object set")
    binaries={}
    for key,record in data["objects"].items():
        raw=b64decode(record["elf"],validate=True)
        require(digest(raw)==record["sha256"] and digest(body(raw,key))==record["text_sha256"],"changed "+key)
        if key.startswith("rust"):
            require(digest((HERE/(key+".rs")).read_bytes())==record["rust"]["source_sha256"],"wrong Rust source")
        binaries[key]=raw
    return binaries
