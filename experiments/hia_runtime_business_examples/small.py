"""Independent math and wire checks for compact leaf functions."""
import json
from struct import pack
import business as d
from business import call,need


def numbers():
    for i in (366,673):
        for k,want in enumerate((3.,-1.,2.,.5)):
            n,a,b,c=call(i,'finite-binary64','op-'+str(k),pack('<Qdd',k,1.,2.))
            need(n==8 and a[:8]==pack('<d',want) and not any(a[8:]),('binary64',i,k,n))
        n,a,b,c=call(i,'finite-binary64','invalid',pack('<Qdd',5,1.,2.),deny=True)
        need(n==0xffffffff and not any(a),('opcode',i,n))
    for elapsed in (500000000,1000000000):
        raw=b'HBELRQ01'+d.q(2,2+elapsed,0)
        n,a,b,c=call(667,'elapsed','interval-'+str(elapsed),raw)
        need(n==24 and a[:n]==b'HBELRS01'+pack('<dQ',elapsed/1e9,elapsed),'elapsed seconds')


def formatted():
    for i,magic in [(382,b'HPRPQ001'),(481,b'SVCPJ001')]:
        for k,src in enumerate((b'{"a":1}',b'{"id":7,"rows":[true,null]}')):
            pretty=json.dumps(json.loads(src),indent=2).encode()
            raw=magic+d.q(1,len(src))+src
            n,a,b,c=call(i,'json-indent','example-'+str(k),raw)
            if i==382:
                need(n==len(pretty) and a[:n]==pretty,'JSON indentation')
            else:
                need(n==32 and a[:32]==b'HRCFGM01'+d.q(0,0,len(pretty)) and a[32:32+len(pretty)]==pretty,
                     ('service text',n,a[:86]))
    for tag in (b'abc',b'example'):
        msg=b'multi-file read rejected: '+tag+b'\n'
        n,a,b,c=call(457,'error-message',tag.decode(),b'HMRFQ001'+d.q(1,len(tag))+tag)
        need(n==32 and a[:32]==b'HMRFR001'+d.q(1,len(msg),0) and a[32:32+len(msg)]==msg,'multi-file')


def tagged():
    q=d.q
    for code in (1,2,3):
        tag=b'HBIWQ00'+bytes([48+code])
        n,a,b,c=call(452,'inode-prefix',str(code),tag,deny=code==1)
        need(n==int(code in (2,3)) and not any(a) and not any(b),'inode prefix')
    for enabled in (0,1):
        raw=b'HCPOLQ01'+q(1,enabled,3)+b'abc'
        n,a,b,c=call(317,'context-policy',str(enabled),raw,deny=not enabled)
        need((n==32 and a[:32]==b'HCPOLS01'+q(1,1,0)) if enabled else n==0xffffffff,
             'context policy')
    n,a,b,c=call(541,'sdk-eof','signal',b'HRSQ0001'+q(1,0,0,0,0,0,0))
    need(n==96 and a[:64]==b'HRSS0001'+q(1,1,0,0,0,5000,0) and b[:16]==b'HRST0001'+q(1),
         'shutdown observation')
    for i in (601,768):
        for flag in (0,1):
            body=b'"hello"'
            raw=b'HRTCRQ01'+q(1,flag,0,len(body),0,0,0)+body
            n,a,b,c=call(i,'text-record',str(flag),raw)
            size=d.word(a,40)
            value=dict(resultType='complete',content=[dict(type='text',text=body.decode())],isError=bool(flag))
            need(n==64 and a[:64]==b'HRTCRS01'+q(0,flag,0,64,size,0,0) and
                 json.loads(a[64:64+size])==value,('text record',i,n,a[:64]))


def state_records():
    # These two repository test doubles initialize a synthetic state only.
    for i in (784,788):
        for code in (9,27):
            raw=b'HRTESTE1'+d.q(1,code,2,2,0)
            n,a,b,c=call(i,'test-state',str(code),raw,128,128)
            need(n==0 and b[:32]==b'HETEST01'+d.q(code,2,2) and not any(a),('fixture',i,n))
    for data in (b'abc',b'ABC',b'\x01\x02\x03'):
        value=2166136261
        for ch in data:
            value=((value^ch)*16777619)&0xffffffff
        want=0
        for byte in value.to_bytes(4,'little'):
            want^=byte
        raw=b'HRTKERN1'+d.q(1,0,0,0)+data
        n,a,b,c=call(523,'byte-fold',data.hex(),raw)
        need(n==2 and a[:n]==f'{want:02x}'.encode(),('fold',n,a[:n]))
