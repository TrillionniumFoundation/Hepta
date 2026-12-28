"""Four original rank-range segments travel in one framed response."""
from collections import Counter
from hashlib import sha256
from struct import pack, pack_into, unpack_from
import subprocess


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def joined(parts):
    need(len(parts)==4 and all(p[:1]==b"\x01" for p in parts),"segment success")
    raw=pack("<4Q",*map(len,parts))+b"".join(parts)
    need(len(raw)<=1048576,"grouped capacity")
    return raw


def split(raw):
    need(36<=len(raw)<=1048576,"length header")
    widths=unpack_from("<4Q",raw)
    need(min(widths)>0 and sum(widths)+32==len(raw),"segment sizes")
    out=[]
    pos=32
    for width in widths:
        need(raw[pos]==1,"success byte")
        out.append(raw[pos:pos+width])
        pos+=width
    return out


def combine(item):
    name,raw,answer,requests=item
    plan=answer[1]
    first=next(i for i,v in enumerate(requests) if v[0]==3)
    work=requests[first:]
    groups=len(work)//4
    need(len(work)==4*groups and groups>0,"four modules")
    physical=list(requests[:first])
    for j in range(groups):
        data=work[j][1]
        replies=[]
        for part in range(4):
            stage,request,reply=work[part*groups+j]
            need(stage==3 and request==plan+pack("<Q",part)+data[len(plan)+8:],"rank range")
            replies.append(reply)
        physical.append((3,data,joined(replies)))
    return name,raw,answer,physical


def transport(command,writer,logical):
    # The stock producer still constructs and hashes every logical request.
    # Only the first writer round crosses the process boundary. A fresh
    # closure per source retains the remaining three slices until requested.
    groups=len(logical)//4
    saved=[]
    index=0

    def send(path,sha,data):
        nonlocal index
        if path!=writer:
            return command(path,sha,data)
        need(index<len(logical) and data==logical[index][1],"logical writer request")
        part,rank=divmod(index,groups)
        if part==0:
            saved.append(split(command(path,sha,data)))
        reply=saved[rank][part]
        index+=1
        return reply

    return send


def cases(frame):
    for n in (4,17,101,256):
        owners=[(n-1-i)*4//n for i in range(n)]
        edges={(i,i+1) for i in range(n-1)}|{(i,n-1) for i in range(0,n-1,4)}
        plan=frame(n,4,owners,edges)
        name=b"x"+b"_z3"*15+b"99"
        for v in (8,9):
            for step in (n,1 if n<100 else 29):
                for lo in range(0,n,step):
                    hi=min(n,lo+step)
                    body=b""
                    for i in range(lo,hi):
                        record=b'{"name":"f%d"}'%i
                        body+=pack("<Q",len(record))+record
                    yield "valid",plan+pack("<4QB",0,lo,hi,len(name),v)+name+body,True
    p=frame(4,4,[3,2,1,0],{(0,3),(1,2)})
    h=len(p)
    prefix=p+pack("<4QB",0,0,4,1,9)+b"x"
    good=prefix+(pack("<Q",2)+b"{}")*4
    yield "valid",good,True
    for cap in (899999,900000,900001):
        lead=prefix+(pack("<Q",2)+b"{}")*3
        n=cap-len(lead)-8
        yield "cap",lead+pack("<Q",n)+b"{"+b" "*(n-2)+b"}",cap<=900000
    for msg in (b"x",good[:h],good[:-1],good+b"x"):
        yield "short",msg,False
    for pos,x in ((0,257),(8,1),(16,2),(16,5),(16,65),(48,4),(56,0),(96,9),(h,1),(h,2),
                  (h,3),(h,4),(h+8,4),(h+16,5),(h+24,0),(h+24,49),(h+34,0),(h+34,(1<<64)-1)):
        raw=bytearray(good)
        pack_into("<Q",raw,pos,x)
        yield "header",bytes(raw),False
    for pos,x in ((h+32,7),(h+33,95),(h+42,32),(h+43,32),(h-16,1),(h-15,2),(h-7,1)):
        raw=bytearray(good)
        raw[pos]=x
        yield "byte",bytes(raw),False
    # Part zero alone is admissible. A later part exceeds the interface cap.
    for count in (128,129):
        n=count+3
        p=frame(n,4,[3]*count+[2,1,0],set())
        yield "late",p+pack("<4QB",0,0,n,1,9)+b"x"+(pack("<Q",2)+b"{}")*n,count==128


def controls(frame,tools):
    counts=Counter()
    transcript=sha256()

    def invoke(name,request):
        p=subprocess.run([tools/name],input=request,capture_output=True,cwd=tools,timeout=8,
                         env={"PATH":"","LANG":"C"})
        return p.returncode,p.stdout,p.stderr

    for tag,msg,ok in cases(frame):
        expected=b""
        if ok or tag=="late":
            n=unpack_from("<Q",msg)[0]
            h=24+40*n+n*n
            segments=[]
            for part in range(4):
                request=msg[:h]+pack("<Q",part)+msg[h+8:]
                code,answer,err=invoke("writer_opt",request)
                if tag=="late" and not ok and part==3:
                    need((code,answer,err)==(2,b"",b""),"later refusal")
                else:
                    need(code==0 and answer[:1]==b"\x01" and not err,"original writer")
                    segments.append(answer)
            if ok:
                expected=joined(segments)
                need(split(expected)==segments,"framing round trip")
        for key in ("wave_seed","wave","wave_rust","wave_cpp"):
            need(invoke(key,msg)==(0 if ok else 2,expected,b""),(key,tag,len(msg),ok))
        counts[tag+("_ok" if ok else "_refused")]+=1
        transcript.update(sha256(msg).digest()+sha256(expected).digest()+bytes([0 if ok else 2]))
    return dict(counts=dict(counts),transcript=transcript.hexdigest())
