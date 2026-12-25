"""Explicit selected developer layout owner; no default or runtime authority."""
from __future__ import annotations
import ctypes,json
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_layout_frame import Binding,TYPES,frame,decode,value_pair,numeric,require,INVALID,NO_SPACE,MAX_OUT
SOURCE=Path(__file__).with_name('hia_author_layout.hepta')
SCHEMA='hepta.hia.author-numeric-layout-native.v1'
SOURCE_SHA256='c880231148a462e561ee77a120b1058a83161432d189039a54bbbbebe02dd2f2'
IMAGE_SHA256='f2cd7ffc2da587208fe71a56caeafa15c19fcafce77f50633d0df399fd09b493'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-layout.image.bin'
GUARD=bytes(range(32))
def _sha(raw):return sha256(raw).hexdigest()
def _admit(manifest,manifest_sha256):
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact explicit manifest digest')
    path=Path(manifest);raw=regular_bytes(path,4096)
    require(_sha(raw)==manifest_sha256,'manifest digest differs')
    m=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    require(type(m) is dict and m==expected and m['matching_current_cold'] is False,'exact historical manifest tuple differs')
    require(_sha(regular_bytes(SOURCE,1<<20))==SOURCE_SHA256,'exact source differs')
    image=regular_bytes(path.parent/IMAGE_NAME,1<<20)
    require(_sha(image)==IMAGE_SHA256,'exact image differs')
    return raw,image
class AuthorLayoutImage:
    def __init__(self,*,manifest,manifest_sha256):
        self.manifest=manifest;self.manifest_sha256=manifest_sha256
        self._owner=None;self._used=False;self._complete=False;self._bindings={};self._events={}
    def __enter__(self):
        require(not self._used,'owner cannot be reused')
        self._raw,self._image=_admit(self.manifest,self.manifest_sha256)
        self._owner=NativeHiaJsonImage(self._image,IMAGE_SHA256);self._used=True
        try:
            self._owner._bind_manifest_source(SOURCE_SHA256);self._owner.admitted_manifest_sha256=_sha(self._raw)
        except BaseException:
            self._owner._mapping.close();self._owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self._owner is not None:self._owner._mapping.close();self._owner=None
        if kind is None:
            require(_admit(self.manifest,self.manifest_sha256)==(self._raw,self._image),'pin changed during execution')
            self._complete=True
    def binding(self,name):
        require(self._owner is not None and type(name) is str and bool(name),'live function scope')
        if name not in self._bindings:self._bindings[name]=Binding();self._events[name]=[]
        return self._bindings[name]
    def _invoke_layout(self,name,op,nxt,blocks,target,rows,keys=()):
        self.binding(name)
        packet=frame(op,nxt,blocks,target,rows,keys);cap=MAX_OUT+17
        initial=(packet,b'\xa5'*cap,b'\x6b'*32)
        buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial]
        addresses=[ctypes.addressof(x)+32 for x in buffers]
        def check_image():require(ctypes.string_at(self._owner._image_address,len(self._image))==self._image,'loaded native bytes differ')
        check_image()
        status=int(self._owner._entry(addresses[0],len(packet),addresses[1],cap,addresses[2],32))
        check_image()
        actual=[bytes(x.raw[:-1]) for x in buffers]
        require(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'buffer guard changed')
        src,out,w=(x[32:-32] for x in actual)
        require(src==packet and w==initial[2],'immutable input/workspace changed')
        if status in (INVALID,NO_SPACE):
            require(out==initial[1],'native refusal changed output')
            raise ValueError('selected author layout native refusal: '+str(status))
        require(56<=status<=MAX_OUT and out[status:]==initial[1][status:],'native output extent/padding')
        result=decode(out[:status],op)
        event={'op':op,'frame_sha256':_sha(packet),'result_sha256':_sha(out[:status]),'workspace_sha256':_sha(w),'return':status}
        return result,event
    def plan(self,name,op,nxt,blocks,target,rows,keys=()):
        result,event=self._invoke_layout(name,op,nxt,blocks,target,rows,keys)
        self._events[name].append(event)
        return result
    def receipt(self):
        require(self._complete and self._owner is None,'completed native owner required')
        counts={k:sum(r['op']==n for rows in self._events.values() for r in rows) for n,k in enumerate(('value','param','fresh','jump'),1)}
        return {'schema':'hepta.hia.author-numeric-layout-plan.v1','status':'SCOPED_NATIVE_AUTHOR_NUMERIC_LAYOUT','manifest_sha256':_sha(self._raw),
            'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,
            'actual_functions':len(self._events),'counts':counts,'native_calls':sum(counts.values()),'events':self._events,
            'native_entry_observed':True,'hosted_layout_recomputed':False,'default_changed':False,'matching_current_cold':False,'runtime_authority':False}
def make_layout_author_builder(base,owner):
    """Explicit developer builder. Only the four original layout methods selected."""
    class LayoutBuilder(base):
        def value(self,t):
            nxt,blocks,target,rows=owner.plan(self.node.name,1,self.serial+1,0,0,[(0,0,TYPES[t])])
            result=value_pair(rows[0]);self.serial=nxt-1
            return result
        def param(self,v):
            _,_,_,rows=owner.plan(self.node.name,2,0,0,0,[(0,numeric(v[0],'v'),TYPES[v[1]])])
            name,typ=value_pair(rows[0]);return {'name':name,'type':typ}
        def fresh(self,env):
            bind=owner.binding(self.node.name)
            nxt,blocks,target,rows=owner.plan(self.node.name,3,self.serial+1,len(self.blocks),0,bind.rows(env))
            new={};params=[]
            for row in rows:
                key=bind.name(row[0]);v=value_pair(row);new[key]=v;params.append({'name':v[0],'type':v[1]})
            b={'id':'b'+str(target-1),'params':params,'ops':[]}
            self.blocks.append(b);self.serial=nxt-1
            require(len(self.blocks)==blocks,'native block count readback differs')
            return b,new
        def jump(self,b,env,keys):
            bind=owner.binding(self.node.name)
            nxt,blocks,target,rows=owner.plan(self.node.name,4,self.serial+1,len(self.blocks),numeric(b['id'],'b'),bind.rows(env),[bind.key(k) for k in keys])
            require(self.serial+1==nxt and len(self.blocks)==blocks,'native jump state readback differs')
            self.block['term']={'op':'jump','target':'b'+str(target-1),'args':[value_pair(row)[0] for row in rows]}
    return LayoutBuilder


class AuthorBranchLayoutImage(AuthorLayoutImage):
    """Same explicit native owner, separate inline branch-arm observation ledger."""
    def __init__(self,*,manifest,manifest_sha256):
        super().__init__(manifest=manifest,manifest_sha256=manifest_sha256)
        self._branch_events=[]
    def plan_branch_arm(self,name,source_block,cond,side,nxt,blocks,target,rows,keys):
        require(side in ('then','else'),'original branch arm label')
        # Coordinates and condition are host observations only: the packet
        # is exactly the pre-existing op4 frame, not a branch decision.
        result,event=self._invoke_layout(name,4,nxt,blocks,target,rows,keys)
        next_after,count_after,target_after,result_rows=result
        require((next_after,count_after,target_after)==(nxt,blocks,target),'native arm state/target readback')
        self._branch_events.append({**event,'function':name,'source_block':source_block,
            'condition':cond,'side':side,'target':'b'+str(target_after-1),'next_before':nxt,
            'block_count_before':blocks,'next_after':next_after,'block_count_after':count_after})
        return result
    def branch_receipt(self):
        require(self._complete and self._owner is None,'completed native branch owner required')
        require(len(self._branch_events)%2==0,'complete pair count')
        for first,second in zip(self._branch_events[::2],self._branch_events[1::2],strict=True):
            require((first['function'],first['source_block'],first['condition'],first['side'])==
                (second['function'],second['source_block'],second['condition'],'then') and second['side']=='else','paired original arm order')
        old_count=sum(len(rows) for rows in self._events.values())
        return {'schema':'hepta.hia.author-inline-branch-edge-plan.v1','status':'SCOPED_NATIVE_AUTHOR_INLINE_BRANCH_EDGE',
            'manifest_sha256':_sha(self._raw),'image_sha256':IMAGE_SHA256,'source_sha256':SOURCE_SHA256,
            'original_layout_calls':old_count,'native_branch_arm_calls':len(self._branch_events),
            'native_total_layout_and_branch_calls':old_count+len(self._branch_events),
            'events':self._branch_events,'condition_or_polarity_decided_by_native':False,
            'default_changed':False,'matching_current_cold':False,'runtime_authority':False}


def make_branch_layout_author_builder(base,owner):
    """Explicit extension; old layout Builder and ordinary branch helper unchanged."""
    LayoutBuilder=make_layout_author_builder(base,owner)
    class BranchLayoutBuilder(LayoutBuilder):
        def branch_term(self,cond,then,otherwise,env):
            bind=owner.binding(self.node.name)
            rows=bind.rows(env);keys=[bind.key(k) for k in env]
            nxt=self.serial+1;blocks=len(self.blocks);source=self.block['id']
            def edge(side,target):
                result=owner.plan_branch_arm(self.node.name,source,cond,side,nxt,blocks,numeric(target['id'],'b'),rows,keys)
                next_after,count_after,target_after,out=result
                require((next_after,count_after)==(self.serial+1,len(self.blocks)),'branch did not change SSA/block state')
                return {'target':'b'+str(target_after-1),'args':[value_pair(row)[0] for row in out]}
            yes=edge('then',then);no=edge('else',otherwise)
            return {'op':'branch','cond':cond,'then':yes,'else':no}
    return BranchLayoutBuilder
