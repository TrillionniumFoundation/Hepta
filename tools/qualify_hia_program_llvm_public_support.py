"""Shared real native fixture for public LLVM qualification."""
from pathlib import Path
import ctypes as C,os,json,hashlib,struct
from tools import qualify_hia_generation_lease_owner as q
from tools.hia_program_llvm_public_root_fixture import Global,sidecar
from tools.qualify_hia_native_runtime_resources import ready,retired
from tools.qualify_hia_result_value_exceptions import Values,ZERO,frame

WORK=538968064
PU=310378496
GUARD=310394872

def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def wire(magic,op=0,n=128):
    out=bytearray(n);out[:8]=magic;struct.pack_into('<Q',out,8,op);return out
def native(lib,name):
    result=getattr(lib,name);result.argtypes=[C.c_void_p,C.c_uint64]*3;result.restype=C.c_uint32;return result
def call(function,data,output,context,extent):
    raw=bytes(data);source=C.create_string_buffer(raw)
    rc=int(function(source,len(raw),output,len(output),context,extent))
    assert source.raw==raw+b'\0'
    return rc

class Fixture:
    def __init__(self,root_build,public_build):
        self.root_build=Path(root_build);self.public_build=Path(public_build)
        self.root_path=self.root_build/'install/hia-generation-component-root.so'
        self.path=self.public_build/'build/public-llvm.so'
        for path,base in [(self.root_path,self.root_build),(self.path,self.public_build)]:
            assert pin(path.read_bytes())==json.loads((base/'build.json').read_text())['products'][path.name]
        self.owner=q.Owner(self.root_path);self.owner.initialize()
        self.fds=set(os.listdir('/proc/self/fd'))
        self.g=Global(self.owner);ready(self.g.call(0));assert sidecar(self.owner,0)['status']==0
        self.v=Values(q.ValueTransport(self.owner));self.lib=C.CDLL(str(self.path))
        self.front_bind=native(self.owner.lib,'hia_generation_runtime_frontend_bind')
        self.public_bind=native(self.lib,'hia_program_llvm_public_bind_owner')
        self.entry=native(self.lib,'hia_program_llvm_public')
        self.active=q.get(self.owner.context,72);self.sessions=[];self.calls=[]
        catalog=(self.public_build/'build/catalog.component').read_bytes()
        assert catalog[:8]==b'HIACLST1' and q.get(catalog,24)==len(catalog)
        at=32;names=[];digest=hashlib.sha256()
        for _ in range(q.get(catalog,16)):
            n=q.get(catalog,at);at+=8;name=catalog[at:at+n];at+=n
            data=(self.public_build/'source'/name.decode()).read_bytes()
            digest.update(struct.pack('<Q',len(name)));digest.update(name)
            digest.update(struct.pack('<Q',len(data)));digest.update(hashlib.sha256(data).digest())
            names.append(name.decode())
        assert at==len(catalog) and names==sorted(set(names))
        self.implementation=digest.hexdigest();self.sources=names
    def session(self):
        front=C.create_string_buffer(1<<20)
        rc=call(self.front_bind,wire(b'HIARTBQ1'),front,self.owner.context,2048)
        assert rc==0 and front.raw[1024:1032]==b'HIARTBR1' and q.get(front,1032)==0
        w=C.create_string_buffer(WORK);out=C.create_string_buffer(1049088)
        fd=os.open(self.public_build/'source',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
        try:rc=call(self.public_bind,wire(b'HIACVB03',fd,32),w,self.owner.context,2048)
        finally:os.close(fd)
        assert rc==0 and q.get(w,136)==1 and q.get(w,GUARD)==1 and q.get(self.owner.context,72)==self.active+2
        rc=call(self.front_bind,wire(b'HIARTBQ1',1),front,self.owner.context,2048)
        assert rc==0 and q.get(front,1032)==0 and q.get(front,1128)==1
        assert q.get(self.owner.context,72)==self.active+1
        self.sessions.append((w,out))
        return w,out
    def run(self,mode,program,*,ir=ZERO,output=ZERO,clang=ZERO,log=ZERO,target=ZERO,layout=ZERO,kind=ZERO):
        w,out=self.session();raw=wire(b'HIACVPU1',mode,256)
        for at,cap in [(16,program),(40,ir),(64,output),(88,clang),(112,log),(136,target),(160,layout),(184,kind)]:
            struct.pack_into('<3Q',raw,at,*cap)
        rc=call(self.entry,raw,out,w,WORK);data=out.raw
        row={key:q.get(data,off)for key,off in dict(status=8,mode=16,disposition=48,pending=80,known=88,delivered=96,cleanup=104,cleanup_errno=112,retired=120).items()}
        row.update(rc=rc,magic=data[:8].decode('ascii','replace'),outer_phase=q.get(w,256),outer_state=q.get(w,136),
                   outer_error=q.get(w,272),outer_errno=q.get(w,280),inner_phase=q.get(w,2097152),inner_error=q.get(w,2097168),
                   inner_errno=q.get(w,2097176),inner_error_phase=q.get(w,2097848),guard=q.get(w,GUARD),root_active=q.get(self.owner.context,72))
        self.calls.append(row)
        assert rc==0 and data[:8]==b'HIAPLUR1',row
        cap=ZERO
        if row['delivered']==1:
            assert row['known']==1 and all(struct.unpack_from('<3Q',data,24)),row
            cap=self.v.keep(data)
        else:assert data[24:48]==bytes(24),row
        assert row['retired']==1 and row['pending']==row['cleanup']==row['cleanup_errno']==row['guard']==0,row
        assert row['root_active']==self.active,row
        self.sessions.pop()
        return cap,row,data
    def value(self,obj):
        if type(obj)in(list,tuple):
            values=[self.value(x)for x in obj]
            result=self.v.tuple(values)if type(obj)is tuple else self.v.lst(values)
            for item in values:self.v.drop(item)
            return result
        if type(obj)is dict:
            result=self.v.dictionary([])
            for key,value in obj.items():
                k=self.value(key);v=self.value(value);self.v.raw(10,a=result,b=k,c=v);self.v.drop(k);self.v.drop(v)
            return result
        return self.v.scalar(obj)
    def record(self,fields,cls=ZERO):
        args=self.value(tuple(fields));result=self.v.keep(self.v.raw(100,a=args,b=cls));self.v.drop(args);return result
    def record_fields(self,record):
        values=[]
        for i in range(9):
            cap=self.v.field(record,i);values.append(self.v.python_value(cap));self.v.drop(cap)
        return values
    def exception(self,cap):
        ns,args,name=self.v.parts(cap)
        actual=dict(name=self.v.python(name),args=self.v.python_value(args),namespace=self.v.python_value(ns))
        for item in (ns,args,name):self.v.drop(item)
        cls=self.v.keep(self.v.raw(36,a=cap));n=self.v.keep(self.v.raw(38,a=cls))
        assert self.v.python(n)==actual['name']
        self.v.drop(n);self.v.drop(cls)
        return actual
    def discard_new(self,held):
        for cap in list(self.v.held):
            if cap not in held:self.v.drop(cap)
    def close(self):
        assert not self.sessions
        for cap in list(self.v.held):self.v.drop(cap)
        assert sidecar(self.owner,1)['retired']==1
        retired(self.g.call(1));last=self.owner.call(3)
        assert last['status']==0 and last['state']==3,last
        assert set(os.listdir('/proc/self/fd'))==self.fds
