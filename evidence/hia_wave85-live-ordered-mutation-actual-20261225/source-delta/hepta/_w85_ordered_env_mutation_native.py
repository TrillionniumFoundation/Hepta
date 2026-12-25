"""Private W85 closed-author extension, never selected by ordinary compilation."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from collections import Counter
import ctypes,json,os,re,struct,types
from ._w83_four_observation import active_observer,Observer,sha,pack,typed,hx
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs

_ACTIVE=ContextVar('w85_private_mutation',default=None)
SOURCE='d948b2305e7e3bffcd7cf978d71579b37c3a62a7bf357f8e1cd8f35fcd512b2f'
IMAGE='ca9da00d2c9e2be7e9a358e112df3b17aafa571a32aafb247c9f9f6247cbdf2f'
CORE='9745b4d112dadfc483c97f12c045df2afed4d00e83fe5047b0a0d79e2d099630'
COMPILER='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
BUILD='ab2f34e4c6c2875030a4af0f091e79c80994258dfe11c98a9470eb7e6ad40ac2'
REPORT='b986969d4399a1b2b3ed262a024a62e60a1f5dde8505d2e000d9988a96393413'
SRC=Path(__file__).parent/'hia_author_ordered_env_mutation.hepta'
MAG=int.from_bytes(b'HIAENV01','little');OUT=int.from_bytes(b'HIAEVO01','little')
CAP=6240;WORK=16;GUARD=bytes(range(32))
def req(x):
    if not x:raise ValueError('W85 private ordered environment mutation refusal')
def manifest_value():
    return {'schema':'hepta.hia.w85-private-ordered-environment-mutation.v1','source_sha256':SOURCE,'image_sha256':IMAGE,'image_path':'native-ordered-env-mutation.image.bin','core_sha256':CORE,'compiler_sha256':COMPILER,'historical_cold_sha256':COLD,'historical_build_sha256':BUILD,'standalone_report_sha256':REPORT,'matching_current_cold':False}
def _admit(manifest,digest):
    req(__debug__ and manifest is not None and type(digest)is str and re.fullmatch('[0-9a-f]{64}',digest) is not None)
    p=Path(manifest);raw=regular_bytes(p,4096)
    actual=json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)
    req(sha(raw)==digest and type(actual)is dict and actual.get('matching_current_cold') is False and actual==manifest_value())
    req(sha(regular_bytes(SRC,1048576))==SOURCE)
    image=regular_bytes(p.parent/manifest_value()['image_path'],1048576)
    req(len(image)==36717 and sha(image)==IMAGE)
    return raw,image
def active_mutation(obs):
    m=_ACTIVE.get()
    if m is not None:req(m.obs is obs and active_observer() is obs and not m.used)
    return m
@contextmanager
def mutation_scope(obs,manifest,digest,path):
    req(type(obs)is Observer and active_observer() is obs and _ACTIVE.get() is None and obs.owners is None and obs.builder is None and obs.seq==0)
    m=_Mutation(obs,manifest,digest,path);t=_ACTIVE.set(m)
    try:
        yield m
        req(m.complete)
    finally:
        _ACTIVE.reset(t);m.file.close()

def _q(*x):return struct.pack('<'+'Q'*len(x),*x)
def _name(x):
    req(type(x)is str and x.isascii() and 1<=len(x)<=64 and re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',x) is not None)
    b=x.encode('ascii');return b+b'\0'*(64-len(b))
def _value(v,serial):
    a,t,_=typed(v);req(1<=a<=serial<=2048 and t in (1,5,6,7));return a,t
def _rows(items,serial):
    req(len(items)<=64)
    return b''.join(_q(i,len(k),*_value(v,serial))+_name(k) for i,(k,v) in enumerate(items,1))
def _same_items(a,b):
    return len(a)==len(b) and all(k is j and v is w for (k,v),(j,w) in zip(a,b,strict=True))

class _Mutation:
    def __init__(self,obs,manifest,digest,path):
        self.obs=obs;self.pair=(manifest,digest);self.raw,self.image=_admit(*self.pair)
        self.file=open(path,'xb')
        try:
            self.file.flush();os.fsync(self.file.fileno())
            fd=os.open(os.path.dirname(os.fspath(path)) or '.',os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
        except BaseException:
            self.file.close();raise
        self.owner=None;self.used=False;self.complete=False;self.bytes=0;self.seen=set();self.count=Counter();self.actions=Counter()
    def _write(self,row):
        b=pack(row)+b'\n';req(len(b)<=131072 and self.bytes+len(b)<=64*1024*1024)
        self.file.write(b);self.file.flush();os.fsync(self.file.fileno());self.bytes+=len(b)
    def __enter__(self):
        req(_ACTIVE.get() is self and active_observer() is self.obs and not self.used and self.obs.owners is None and self.obs.builder is None)
        req(_admit(*self.pair)==(self.raw,self.image));self.used=True
        self.owner=NativeHiaJsonImage(self.image,IMAGE)
        try:
            self.owner._bind_manifest_source(SOURCE);self.owner.admitted_manifest_sha256=sha(self.raw)
            self._write({'phase':'admitted','manifest':sha(self.raw),'source':SOURCE,'image':IMAGE,'build':BUILD})
        except BaseException:
            self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self.owner is not None:self.owner._mapping.close();self.owner=None
        if kind is None:
            req(self.count=={1:595,2:31,8:111,10:111,12:111} and self.actions=={1:450,2:398,3:111} and len(self.seen)==959 and _admit(*self.pair)==(self.raw,self.image))
            self._write({'phase':'complete','counts':dict(self.count),'actions':dict(self.actions),'calls':len(self.seen),'matching_current_cold':False})
            self.complete=True
    def _before(self,site,b,env,key,rhs,token,visit,tail,pop):
        obs=self.obs
        req(_ACTIVE.get() is self and active_observer() is obs and self.owner is not None and obs.builder is b and obs.pending==obs.seq and obs.pending not in self.seen and type(env)is dict and type(b.env)is dict)
        req(site in (1,2,8,10,12) and (env is not b.env if site==8 else env is b.env))
        ctx=obs.ctx(b,visit,tail);serial=b.serial;req(type(serial)is int and 0<serial<=2048)
        if site in (1,2):
            req(visit is None and tail==0 and ctx[6]==(2 if site==1 else 6) and type(token)is int and 1<=token<=32494)
            active=obs.owners[1].active[-1]
            req(obs.statements[id(active)][4]==token)
            binding=obs.owners[3].binding
            req(type(binding.lex)is bytes and type(binding.source)is bytes and 64+32*(token+1)<=len(binding.lex))
            _,span,_,_=struct.unpack_from('<4Q',binding.lex,64+32*token)
            start,end=span&0xffffffff,span>>32
            req(type(key)is str and key.isascii() and 0<=start<end<=len(binding.source) and binding.source[start:end]==key.encode('ascii'))
        else:
            req(token==0 and type(visit)is int and ctx[7]==visit+1 and 1<=tail and ctx[8]==tail)
        key_field=_name(key)
        if site==12:
            req(rhs is None and type(pop)is types.BuiltinMethodType and pop.__self__ is env and pop.__name__=='pop')
            meta=[hx(key)];a=t=0
        else:
            req(pop is None);a,t=_value(rhs,serial)
            meta=[hx(key),*typed(rhs)]+([token] if site in (1,2,10) else [])
        if site==10:meta[-1]=0
        # Re-read the actual most recent durable W83 BEFORE row from the same
        # physical ledger, never call snap/identity and never add clone IDs.
        stat=os.fstat(obs.file.fileno())
        with open(obs.file.name,'rb') as f:
            st=os.fstat(f.fileno());req((st.st_dev,st.st_ino,st.st_size)==(stat.st_dev,stat.st_ino,obs.bytes))
            f.seek(max(0,obs.bytes-131073));last=f.read().splitlines()[-1]
        original=json.loads(last);req(pack(original)==last and original['k']=='before' and original['seq']==obs.pending and original['slot']==obs.slot and original['site']==site and original['ctx']==ctx and original['meta']==meta)
        def existing_snap(target):
            k=obs.ids[id(target)];j=obs.ids[id(b.block)]
            req(obs.objects[k-1] is target and obs.objects[j-1] is b.block)
            return [j,k,hx(b.block['id']),int(b.block['id'][1:])+1,serial,len(b.blocks),obs.rows(target)]
        live=tuple(b.env.items());items=tuple(env.items())
        if site==8:
            req(_same_items(items,live) and original['snapshots']==[existing_snap(b.env),existing_snap(env)])
        else:req(original['snapshots']==[existing_snap(env)])
        seq=obs.pending;op=2 if site==12 else 1
        packet=_q(MAG,1,op,site,obs.slot,seq,serial,len(items),len(key),a,t,ctx[2],ctx[7],ctx[8],token,0)+key_field+_rows(items,serial)
        return seq,ctx,serial,items,live,packet,sha(last)
    def mutate(self,site,b,env,key,rhs,*,target_token=0,visit=None,tail=0,pop=None):
        seq=None
        try:
            seq,ctx,serial,items,live,packet,before_sha=self._before(site,b,env,key,rhs,target_token,visit,tail,pop)
            live_env=b.env;block=b.block
            initial=(packet,b'\xa5'*CAP,b'\x6b'*WORK)
            bufs=[ctypes.create_string_buffer(GUARD+x+GUARD)for x in initial];addr=[ctypes.addressof(x)+32 for x in bufs]
            before=[bytes(x.raw[:-1])for x in bufs];loaded=ctypes.string_at(self.owner._image_address,len(self.image))
            req(loaded==self.image and before==[GUARD+x+GUARD for x in initial])
            self._write({'phase':'before-entry','seq':seq,'site':site,'ctx':ctx,'w83_before_sha256':before_sha,'packet_hex':packet.hex(),'guarded_before_hex':[x.hex()for x in before],'image_before_sha256':sha(loaded)})
        except BaseException as exc:
            self._write({'phase':'pre-entry-refusal','seq':self.obs.pending,'site':site if type(site)is int else None,'entry_called':False,'status':None,'returned_buffers_available':False,'exception_type':type(exc).__name__})
            raise
        status=None;after=None;loaded_after=None
        try:
            status=int(self.owner._entry(addr[0],len(packet),addr[1],CAP,addr[2],WORK))
            after=[bytes(x.raw[:-1])for x in bufs];loaded_after=ctypes.string_at(self.owner._image_address,len(self.image))
            self._write({'phase':'returned','seq':seq,'site':site,'status':status,'guarded_after_hex':[x.hex()for x in after],'image_after_sha256':sha(loaded_after)})
            req(loaded_after==self.image and before[0]==after[0] and before[2]==after[2] and all(x[:32]==GUARD and x[-32:]==GUARD for x in after))
            out=after[1][32:-32]
            req(96<=status<=CAP and (status-96)%96==0 and out[status:]==b'\xa5'*(CAP-status))
            magic,version,op,si,slot,sq,sr,n,action,index,oldssa,oldtyp=struct.unpack_from('<12Q',out)
            req((magic,version,op,si,slot,sq,sr)==(OUT,1,2 if site==12 else 1,site,ctx[0],seq,serial) and status==96+n*96 and n<=64 and action in (1,2,3))
            req(b.env is live_env and b.block is block and b.serial==serial and _same_items(tuple(env.items()),items) and _same_items(tuple(live_env.items()),live))
            # Independent legacy semantics, AFTER durable actual native return.
            witness=dict(items)
            if site==12:
                old=witness.pop(key);expected_action=3;expected_index=next(i for i,(k,v) in enumerate(items,1) if k==key)
                expectold=_value(old,serial)
            else:
                witness[key]=rhs;old=None;expected_action=1 if len(witness)==len(items) else 2
                expected_index=next(i for i,(k,v) in enumerate(witness.items(),1) if k==key);expectold=(0,0)
            wanted=tuple(witness.items())
            req((action,index,oldssa,oldtyp)==(expected_action,expected_index,*expectold) and n==len(wanted) and out[96:status]==_rows(wanted,serial))
            self._write({'phase':'witness','seq':seq,'site':site,'action':expected_action,'index':expected_index,'old_value':None if old is None else typed(old),'ordered_rows_hex':_rows(wanted,serial).hex()})
            # Native-selected index/action drives mechanical dict storage; no
            # clear/rebuild or witness dictionary substituted for target.
            if action==3:
                req(site==12 and 1<=index<=len(items))
                k,v=items[index-1];req(k==key and v is old);result=pop(k);req(result is v)
            elif action==1:
                req(site!=12 and 1<=index<=len(items))
                k,_=items[index-1];req(k==key);env[k]=rhs;result=None
            else:
                req(site!=12 and index==len(items)+1);env[key]=rhs;result=None
            req(_same_items(tuple(env.items()),wanted) and b.env is live_env and (site!=8 or _same_items(tuple(live_env.items()),live)))
            req(b.block is block and b.serial==serial)
            self._write({'phase':'materialized','seq':seq,'site':site,'action':action,'index':index,'same_target_identity':True,'unchanged_other_identity':True,'ordered_rows_hex':_rows(tuple(env.items()),serial).hex(),'returned':None if result is None else typed(result)})
            self.seen.add(seq);self.count[site]+=1;self.actions[action]+=1
            return result
        except BaseException as exc:
            self._write({'phase':'exception','seq':seq,'site':site,'status':status,'returned_buffers_available':after is not None,'guarded_after_hex':None if after is None else [x.hex()for x in after],'image_after_sha256':None if loaded_after is None else sha(loaded_after),'exception_type':type(exc).__name__})
            raise
