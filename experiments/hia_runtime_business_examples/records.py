"""Pure synthetic record transformations. All path strings are illustrative."""
from struct import unpack_from
import json
import business as d
from business import call,need

PACK={
    255:('HIAATPK1',1),301:('HCFGMCP3',17),303:('HCFGPCK2',11),304:('HCFGPCK2',11),
    306:('HRCVPK71',7),308:('HCFGPCK2',11),337:('HIAENTP1',1),353:('HFLKPK01',1),
    355:('HFLKSPK1',3),357:('HFLSPK01',1),363:('HFSPPK02',1),384:('HIAIOP01',1),
    398:('HLCREPK1',1),400:('HLCSPPK1',7),477:('HPRTMCP1',17),493:('HRGELF01',2),
    496:('HRGPK601',6),498:('HRGELF01',2),501:('HRGELF01',2),503:('HRAMELF1',3),
    505:('HRAPELF1',4),507:('HRASELF1',5),511:('HRRFELF1',4),519:('HRDSElf1',1),
    522:('HRPPCK01',1),532:('HRCNPK01',3),555:('HSCFPK01',1),557:('HSCMPK01',1),
    560:('HSCPPK01',4),562:('HSHFGPK1',3),566:('HSHPPK01',1),568:('HSHPPK01',1),
    626:('HFWCPK01',8),783:('HIALODP1',1),
}


def images():
    # Byte containers only. Payloads are printable text. No produced image is executed.
    for i,(tag,count) in PACK.items():
        for width in (8,23):
            fields=[bytes([65+j])*width for j in range(count)]
            raw=tag.encode()+(d.q(count) if i==562 else b'')+d.q(*map(len,fields))
            if i in (301,303,304,308,477):
                raw+=bytes(8)
            raw+=b''.join(fields)
            n,a,b,c=call(i,'packed-bytes','width-'+str(width),raw)
            kind=1 if i==562 else 2
            need(64<n<len(a) and a[:7]==b'\x7fELF\2\1\1' and unpack_from('<HHI',a,16)==(kind,62,1),
                 ('identity',i,n,a[:24]))
            if i==562:
                starts=[64+k*((width+15)&~15) for k in range(count)]
            elif i==560:
                starts=[7536+k*((width+15)&~15) for k in range(count)]
            else:
                starts=[n-(count-k)*width for k in range(count)]
            if kind==2:
                need(d.word(a,96)==n,'ELF file extent')
            for start,field in zip(starts,fields,strict=True):
                need(start>=64 and start+width<=n and a[start:start+width]==field,('payload',i,start))
            c.update(offsets=starts,width=width)
        n,a,b,c=call(i,'packed-bytes','truncated-header',raw[:7],deny=True)
        need(n==0xffffffff and not any(a),('short frame',i,n))


def events():
    for i in (387,390,393,726,731,732):
        for stamp,name in [(42,'item'),(130,'中文 "abc"')]:
            values=(b'synthetic',name.encode(),b'write')
            raw=b'HJAERQ01'+d.q(stamp,0,*map(len,values),0,0)+b''.join(values)
            n,a,b,c=call(i,'event-json','at-'+str(stamp),raw)
            event=dict(host='synthetic',subject=name,action='native_binary_write',at_unix_ms=stamp,
                       outcome=dict(op='write'))
            need(32<n<len(a) and a[:32]==b'HRCFGM01'+d.q(0,0,n-32)
                 and a[n-1]==10 and json.loads(a[32:n])==event,('event',i,n,a[:64]))
        n,a,b,c=call(i,'event-json','short',raw[:-1],deny=True)
        need(n==0xffffffff,'event truncation')


def errors():
    # A formatting operation is successful if it serializes the requested error.
    for i in (276,628,676,738,762):
        for mode,name in [(1,b'ValueError'),(2,b'PermissionError'),(3,b'OSError'),(14,b'ConnectionRefusedError')]:
            packet=b'HBRDS001'+d.q(3,0,mode,0,4,0,4)+b'demo'
            n,a,b,c=call(i,'error-text','type-'+str(mode),packet)
            need(a[:n]==name+b': demo',('format',i,n))


def binary():
    q=d.q
    domain='read-description'
    for i in (278,423,629,634,639,645,721,728,747,759):
        name=b'/demo/leaf.bin'
        def wire(root):
            return b'HBRDQ001'+q(1,0,1,len(root),len(name),0,0,0,0,0,len(name)+len(root))+root+name
        n,a,b,c=call(i,domain,'begin',wire(b'/demo'),512,300000)
        need(n==64 and a[:64]==b'HBRDS001'+q(1,1,1,0,0,0,0) and b[:16]==b'HBRDW001'+q(3)
             and b[4096:4115]==b'/demo'+name,('descriptor',i,n,a[:64]))
        # Return a synthetic ordinary number as the next observation. There
        # is no file descriptor and no operation is submitted to the host.
        resume=b'HBRDQ001'+q(2,1,123)+bytes(64)
        n,a,b,c=d.base.prior_state(d.tests[i],'observation',resume,a,b)
        need(n==64 and a[:64]==b'HBRDS001'+q(1,2,2,123,0,0,5)
             and b[:16]==b'HBRDW001'+q(7),('second descriptor',i,n,a[:64]))
        n,a,b,c=call(i,domain,'different-root',wire(b'/demo/root'),512,300000,deny=True)
        msg=b'file outside configured root'
        need(n==64 and a[:64]==b'HBRDS001'+q(3,0,2,0,len(msg),0,len(msg))
             and a[64:64+len(msg)]==msg and d.word(b,8)==99,'root error')


def audit():
    # The first handoff asks for an observation. No data is appended.
    q=d.q
    values=(b'/demo/logs',b'host1',b'subject',b'write')
    packet=b'HBAUQ001'+q(1,*map(len,values),0,0)+b''.join(values)
    for i in (386,388,389,392,725,729,730):
        n,a,b,c=call(i,'audit-handoff','small',packet,128,65536,deny=True)
        need(n==0xffffffef and d.word(b,208)==106623,('growth',i,n,d.word(b,208)))
        n,a,b,c=call(i,'audit-handoff','begin',packet,128,131072)
        need(n==0xfffffff0 and b[:24]==b'HJAUW001'+q(1,1) and b[64:96]==q(4096,29,16,10)
             and b[256:296]==b'HJAUA001'+q(1,1,544,16) and not any(a),('audit',i,n,b[256:296]))


def spans():
    for i in (107,126,147):
        t=d.trial(i,'json-tree')
        for key in (b'alpha',b'x'):
            work=bytearray(65536)
            work[48:64]=d.q(1024,48)
            raw=b'{"'+key+b'":17}'
            n,a,b,c=d.base.prior_state(t,key.decode(),raw,bytes(65536),work)
            need(n==208+len(key) and a[8:40]==d.q(2,208,n,n) and a[208:n]==key and
                 a[176:192]==d.q(208,len(key)) and a[160:176]==d.q(len(key)+4,2) and
                 raw[d.word(a,160):d.word(a,160)+d.word(a,168)]==b'17','JSON spans')


def image_template():
    from struct import pack_into
    # Structural header only. There is no program at the entry point.
    buf=bytearray(256)
    buf[:7]=b'\x7fELF\x02\x01\x01'
    pack_into('<HHIQQQIHHHHHH',buf,16,2,62,1,4194536,64,0,0,64,56,3,0,0,0)
    pack_into('<II6Q',buf,64,1,5,0,4194304,4194304,256,256,4096)
    pack_into('<II6Q',buf,120,1,6,256,4194560,4194560,0,0,4096)
    pack_into('<II6Q',buf,176,0x6474e551,6,0,0,0,0,0,16)
    for i in (528,630,642,651,679,743,764):
        for length in (5,37):
            data=b'D'*length
            raw=b'HIAIMG02'+d.q(256,1,0,0)+buf+d.q(length)+data
            n,a,b,c=call(i,'image-template','length-'+str(length),raw)
            want=bytearray(buf)
            want[96:112]=d.q(256+length,256+length)
            want[128:152]=d.q(4096,4198400,4198400)
            need(n==32 and a[:32]==b'HIAIMR02'+d.q(0,4096,0) and
                 a[32:288]==want and a[288:288+length]==data and not any(a[288+length:]),
                 ('image projection',i,n))
            c.update(extent=4096,text=256+length)
