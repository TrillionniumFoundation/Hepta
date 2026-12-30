"""Worker observations and an in-memory JSON graph, all fixed inputs."""
from hashlib import sha256
from types import SimpleNamespace
import ctypes
import json
from drive import BOOT,MIB,need,word,q,record,digest


def receipt(d):
    for label,mode,stored,chunk,error,written,trunc in [
        ('normal',0,100,65536,0,65536,0),
        ('exact',1,16*MIB-20,20,0,20,0),
        ('partial',1,16*MIB-20,100,0,20,1),
        ('full',1,16*MIB,1,0,0,1),
        ('failure',1,16*MIB-20,100,1,0,1),
    ]:
        request=b'HIAJLG01'+q(mode,stored,chunk,error,0)
        d.expect(label,request,q(written,trunc),out=16,denied=bool(error))
    d.expect('over-limit',b'HIAJLG01'+q(1,16*MIB+1,1,0,0),b'',out=16,denied=True)
    d.expect('plan',b'HIAJSP01'+q(11,12,13,14,0),q(12,0,13,1,14,2,3,7),out=64)
    d.expect('duplicate',b'HIAJSP01'+q(11,12,12,14,0),b'',out=64,denied=True)


def terminal(d):
    for label,fields,state in [
        ('pending',dict(exit_code=None),0),
        ('unknown',dict(exit_code=0,effect_outcome='unknown',timed_out=True),1),
        ('timeout',dict(exit_code=0,timed_out=True,cancelled=True),2),
        ('cancel',dict(exit_code=5,cancelled=True),3),
        ('nonzero',dict(exit_code=-1),4),
        ('missing',{},4),
        ('volatile',dict(exit_code=0,output_durable=False),4),
        ('incomplete',dict(exit_code=0,output_complete=False),4),
        ('durable',dict(exit_code=0,output_durable=True,output_complete=True),5),
        ('wrong-kind',dict(exit_code=False),None),
        ('wrong-event',dict(timed_out=1),None),
    ]:
        packet=json.dumps(fields,sort_keys=True).encode()
        target=b'HIAJTV01'+q(state) if state is not None else b''
        d.expect(label,packet,target,out=8192,work=65536,code=None if target else 4294967280,denied=state is None)
        d.facts(state=state)


def config(d):
    json_text='{"worker":"算术🔧","records":[1,2]}'
    for encoding,kind in [('utf-8-sig',1),('utf-16-le',2),('utf-16-be',3),('utf-32-le',4),('utf-32-be',5)]:
        payload=(('' if kind==1 else '\ufeff')+json_text).encode(encoding)
        want=json_text.encode()
        state=d.expect('convert-'+encoding,payload,want,code=0,initial=q(1,-1))
        need(state[8:40]==q(len(payload),kind,1,len(want)),'encoding state')
    d.expect('invalid-utf8',b'"\xff"',b'',code=65,initial=q(1,-1),denied=True)
    d.expect('absent-close',b'{"worker":[1,2]',b'',code=65,initial=q(7),denied=True)
    state=d.expect('message-size',b'{"worker":[{"id":1},{"id":2}]}',b'HIAWCQ01'+q(3,3),code=0,initial=q(7))
    need(word(state,32)==32,'measurement')
    roots=q(2)+record(b'/fixture')+record(b'/other')
    st=d.expect('roots',roots,roots,code=0,initial=q(5))
    need(word(st,32)==len(roots),'path vector')
    keys=('worker_sha256','backend_sha256','catalog_sha256','native_helpers_sha256')
    data={key:sha256(key.encode()).hexdigest() for key in keys}
    target=b'HIAWCP01'+q(4)+b''.join(bytes.fromhex(v) for v in data.values())
    packet=json.dumps(data,sort_keys=True).encode()
    st=d.expect('digests',packet,target,out=8192,initial=q(3,0,8,32),code=0)
    need(word(st,32)==144,'pinset')
    bad=packet.replace(data[keys[1]].encode(),b'z'*64)
    d.expect('not-hex',bad,b'',out=8192,initial=q(3,0,8,32),code=65,denied=True)


def wire(d):
    from hepta.hia_json_wire_native import WireSession,ForeignGraphObserver,HIAEditRejected
    def entry(source,size,output,nout,scratch,nwork):
        need(step[0]<400 and size<=65536 and nout<=256 and nwork<=131072,'wire bounds')
        step[0]+=1
        raw=ctypes.string_at(source,size)
        status,out,w=d(label+'-'+str(step[0]),raw,work=nwork,out=nout,
                       initial=ctypes.string_at(scratch,nwork),saved=ctypes.string_at(output,nout),
                       denied=False)
        d.facts(sequence=word(w,16),opcode=word(w,8))
        if status>=100:
            d.checks[-1]['denied']=True
        ctypes.memmove(output,out,nout)
        ctypes.memmove(scratch,w,nwork)
        return status
    loop=[]
    loop.append(loop)
    value={'z':-12345678901234567890,'a':'算术\n🔧','x':[True,False,None]}
    for label,doc,ascii,sort,budget,code in [
        ('utf8',value,False,False,256,2),
        ('ascii-sort',value,True,True,256,2),
        ('collision',{'1':42,1:43},False,False,128,107),
        ('recursive',loop,False,False,128,104),
        ('size','x'*9,False,False,10,108),
    ]:
        observer=ForeignGraphObserver()
        session=WireSession(SimpleNamespace(_entry=entry),observer,observer.register(doc),budget,
                            ensure_ascii=ascii,sort_keys=sort)
        step=[0]
        try:
            result=session.run()
        except HIAEditRejected:
            need(code!=2,'unexpected wire rejection')
        else:
            expected=json.dumps(doc,sort_keys=sort,ensure_ascii=ascii,separators=(',',':')).encode()
            need(code==2 and result==expected,(label,result,expected))
            d.facts(encoded=digest(result),size=len(result))
        need(d.checks[-1]['status']==code,(label,d.checks[-1]['status'],code))


def tests():
    cases=dict(job_receipt=receipt,job_terminal_receipt=terminal,worker_config_json=config,json_wire=wire)
    return {BOOT+name+'.hepta':f for name,f in cases.items()}
