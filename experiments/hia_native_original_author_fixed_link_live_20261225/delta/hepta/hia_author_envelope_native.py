"""Explicit closed original-author native envelope writer and live numeric-data relay."""
import json,struct
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_author_envelope_frame import frame,numeric,TYPES
from .hia_author_layout_frame import OUT as LAYOUT_OUT
from .hia_author_layout_native import AuthorBranchLayoutImage,make_branch_layout_author_builder
from .hia_author_operation_record_native import AuthorOperationRecordImage
SOURCE=Path(__file__).with_name('hia_author_envelope_writer.hepta')
SCHEMA='hepta.hia.original-author-envelope-writer.v1'
SOURCE_SHA256='fa971350e18a14ca02ddac91454d40479f88b79071957456ec925de1cf5129c2'
CORE_SHA256='276ef234389195f5410a32a8a3dee381901ce0d28bb7bb5a5efda4e0fa299090'
IMAGE_SHA256='8fdf723b8690094c2c26084b298883181bfe6c3cab0bf25786e753ee7baa1267'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-envelope.image.bin'
def sha(b):return sha256(b).hexdigest()
def require(ok,why):
    if not ok:raise ValueError('native original author envelope: '+why)
def ordered(v):return json.dumps(v,separators=(',',':'),ensure_ascii=True).encode('ascii')
def _admit(manifest,manifest_sha256):
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==manifest_sha256,'manifest differs')
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    m=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs);require(type(m) is dict and m==expected and m['matching_current_cold'] is False,'exact historical tuple differs')
    require(sha(regular_bytes(SOURCE,1<<20))==SOURCE_SHA256,'source differs')
    image=regular_bytes(p.parent/IMAGE_NAME,1<<20);require(sha(image)==IMAGE_SHA256,'image differs')
    return raw,image

class AuthorEnvelopeImage:
    def __init__(self,*,manifest,manifest_sha256):
        self.manifest=manifest;self.manifest_sha256=manifest_sha256;self.records=[];self.parts={};self.complete=False;self.used=False
    def __enter__(self):
        require(not self.used,'owner cannot be reused');self.used=True;self.raw,self.image=_admit(self.manifest,self.manifest_sha256);self.owner=NativeHiaJsonImage(self.image,IMAGE_SHA256)
        try:self.owner._bind_manifest_source(SOURCE_SHA256);self.owner.admitted_manifest_sha256=sha(self.raw)
        except BaseException:self.owner._mapping.close();raise
        return self
    def __exit__(self,kind,error,tb):
        self.owner._mapping.close()
        if kind is None:require(_admit(self.manifest,self.manifest_sha256)==(self.raw,self.image),'admission changed');self.complete=True
    def part(self,b):
        h=sha(b)
        if h in self.parts:require(self.parts[h]==b.hex(),'part collision')
        else:self.parts[h]=b.hex()
        return {'sha256':h,'bytes':len(b)}
    def _call_packet(self,p):
        return _invoke(self.owner,self.image,p,1024,16)
    def emit(self,label,p,opbytes=None):
        status,out,w=self._call_packet(p);require(1<=status<=1024 and out[status:]==b'\xa5'*(1024-status) and w==b'\x6b'*16,'selected native envelope refusal or extent differs')
        b=out[:status];h=struct.unpack_from('<16Q',p);sizes=[128,h[6],h[7],40*h[8],80*h[9],h[10],h[11],h[12]]
        require(sum(sizes)==len(p),'selected envelope packet parts differ');offset=0;parts=[]
        for n in sizes:parts.append(self.part(p[offset:offset+n]));offset+=n
        rec={'label':label,'packet_parts':parts,'packet_sha256':sha(p),'packet_bytes':len(p),'actual_fragment_hex':b.hex(),'actual_fragment_sha256':sha(b),'actual_fragment_bytes':len(b),'native_return':status,'workspace_sha256':sha(w),'input_and_guards_unchanged':True}
        if opbytes is not None:rec['unchanged_existing_op_rows_part']=self.part(opbytes)
        self.records.append(rec);return b
    def receipt(self,assembled):
        require(self.complete,'completed envelope owner required')
        return {'schema':SCHEMA,'manifest_sha256':sha(self.raw),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'records':self.records,'actual_packet_or_untouched_op_parts_hex_by_sha256':self.parts,'actual_native_fragments':len(self.records),'selected_raw_core_hex':assembled.hex(),'selected_raw_core_sha256':sha(assembled),'selected_raw_core_bytes':len(assembled),'runtime_execution':False,'default_changed':False,'matching_current_cold':False,'hosted_envelope_serialization':False,'operation_json_from_actual_native_produced_rows':True}

class EnvelopeCollector:
    """Actual live native upstream record custody; no previously observed trace/oracle inputs."""
    def __init__(self,source,lex,header,projection):
        self.source,self.lex,self.header,self.projection=source,lex,header,projection
        self.params={};self.fresh={};self.terms={};self.types={};self.operations={}
    def type_slot(self,f,v,t):
        types=self.types.setdefault(f,{})
        if v in types:require(types[v]==t,'live native SSA type changed')
        else:types[v]=t
    def type_of(self,f,slot):
        return self.types[f][slot]
    def layout(self,f,op,raw,result,context,side):
        nxt,blocks,target,rows=result
        if op in (1,2,3):
            for key,v,t in rows:self.type_slot(f,v,t)
        if op==2:self.params.setdefault(f,[]).append(raw)
        elif op==3:
            dst=self.fresh.setdefault(f,[]);require(target==len(dst)+2,'native fresh block order differs');dst.append(raw)
        elif op==4:
            for key,v,t in rows:require(self.type_of(f,v)==t,'live native edge type differs')
            require(context is not None and context['function']==f,'native edge source context missing')
            if context['kind']=='jump':
                require(side is None,'unexpected branch side');context['raw'].append(raw)
            else:
                require(context['kind']=='branch' and side in ('then','else'),'native branch side missing')
                context['raw'].append((side,raw))
    def edge(self,context):
        f=context['function'];block=context['block'];key=(f,block);require(key not in self.terms,'duplicate envelope term')
        if context['kind']=='jump':
            require(len(context['raw'])==1,'native jump row count');self.terms[key]=('jump',context['raw'][0])
        else:
            a=context['raw'];require(len(a)==2 and a[0][0]=='then' and a[1][0]=='else','native branch pair order')
            value=context['cond'];typ=self.type_of(f,value);require(typ==5,'native branch condition type')
            self.terms[key]=('branch',value,typ,a[0][1],a[1][1])
    def ret(self,builder,s,plan,val,action):
        f=builder.node.name;k=(f,numeric(builder.block['id'],'b'));require(k not in self.terms,'duplicate return envelope')
        record=action.records[-1];require(record['function']==f and record['statement']==plan['statement'] and record['mode']==1 and record['action']==plan['action'],'actual return statement action coordinate')
        raw=bytes.fromhex(record['actual_output_hex']);require(sha(raw)==record['actual_output_sha256'],'actual return action byte identity')
        value=numeric(val[0],'v');typ=self.type_of(f,value);require(typ==TYPES[val[1]],'native return value type differs')
        self.terms[k]=('ret',value,typ,raw,record['statement'])
    def operation(self,builder,record):
        # Keep actual native-produced record reference. Existing live17 adds the
        # typed output row to this same record before appending; no rawdoc input.
        if record is not None:self.operations.setdefault((builder.node.name,numeric(builder.block['id'],'b')),[]).append(record)
    def token_table(self,row):
        n=row[8];ids=sorted(set([row[1],row[2],*row[16:16+2*n]]))
        require(len(ids)==2+2*n,'native header token identity differs')
        return b''.join(struct.pack('<Q',i)+self.lex[64+32*i:64+32*(i+1)] for i in ids)
    def compose(self,writer,opjson=None):
        out=[writer.emit('module-open',frame('module_open'))];used_terms=set();used_ops=set();opcount=0;separator=None
        for fi,p in enumerate(self.projection):
            f=p['name'];ordinal=p['ordinal']+1;require(fi+1==ordinal,'native function order differs')
            row=struct.unpack_from('<48Q',self.header,64+(ordinal-1)*384);n=row[8];pp=self.params.get(f,[])
            require(len(pp)>=2*n,'native formal params missing');initial=pp[:n];final=pp[-n:] if n else []
            if fi:
                comma=writer.emit(f+':function-comma',frame('comma'));out.append(comma)
                if separator is None:separator=comma
                else:require(comma==separator,'native separator differs')
            out.append(writer.emit(f+':function',frame('function',ordinal=ordinal,source=self.source,headers=self.header,tokens=self.token_table(row),params=tuple(final))))
            blocks=self.fresh.get(f,[])
            for bi in range(1,2+len(blocks)):
                label=f+':b'+str(bi-1);key=(f,bi)
                if bi!=1:
                    comma=writer.emit(label+':block-comma',frame('comma'));out.append(comma)
                    if separator is None:separator=comma
                    else:require(comma==separator,'native separator differs')
                block_packet=frame('initial',ordinal=ordinal,block=1,params=tuple(initial)) if bi==1 else frame('fresh',ordinal=ordinal,a=blocks[bi-2])
                rows=self.operations.get(key,[]);used_ops.add(key);opcount+=len(rows)
                if opjson is None:
                    opfragments=[ordered(r) for r in rows]
                else:
                    opfragments=opjson.fragments.get((f,'b'+str(bi-1)),[])
                    require(len(opfragments)==len(rows) and all(type(x) is bytes for x in opfragments),'native operation byte fragment inventory')
                index=len(writer.records);out.append(writer.emit(label+':block',block_packet))
                # No operation row JSON separators from host: materialize later
                # with the actual native comma from one of the unchanged 1776
                # envelope separator calls; keep original native call order.
                out.append((index,opfragments))
                t=self.terms[key];used_terms.add(key);kind=t[0]
                if kind=='jump':term_packet=frame('jump',ordinal=ordinal,block=bi,a=t[1])
                elif kind=='branch':term_packet=frame('branch',ordinal=ordinal,block=bi,slot=t[1],typ=t[2],a=t[3],b=t[4])
                else:
                    require(kind=='ret','unknown live native term');term_packet=frame('ret',ordinal=ordinal,block=bi,slot=t[1],typ=t[2],a=t[3],return_type=p['return_type'].encode('ascii'),stmt=t[4])
                out.append(writer.emit(label+':term',term_packet))
            out.append(writer.emit(f+':function-close',frame('function_close')))
        out.append(writer.emit('module-close',frame('module_close')))
        require(used_terms==set(self.terms) and set(self.operations)<=used_ops and opcount==8227 and separator==b',','closed actual envelope/operation inventory differs')
        if opjson is not None:
            require(sum(len(v) for v in opjson.fragments.values())==opcount,'closed native operation JSON inventory')
        result=[]
        for x in out:
            if type(x) is tuple:
                index,opfragments=x;opbytes=separator.join(opfragments)
                writer.records[index]['unchanged_existing_op_rows_part']=writer.part(opbytes);result.append(opbytes)
            else:result.append(x)
        return b''.join(result)

class EnvelopeLayoutImage(AuthorBranchLayoutImage):
    def __init__(self,*,collector,**kw):
        super().__init__(**kw);self.collector=collector;self.context=None;self.side=None
    def _invoke_layout(self,name,op,nxt,blocks,target,rows,keys=()):
        result,event=super()._invoke_layout(name,op,nxt,blocks,target,rows,keys)
        a,b,c,r=result;raw=struct.pack('<7Q',LAYOUT_OUT,1,op,a,b,len(r),c)+b''.join(struct.pack('<3Q',*x) for x in r)
        require(sha(raw)==event['result_sha256'] and len(raw)==event['return'],'complete actual native layout output differs')
        self.collector.layout(name,op,raw,result,self.context,self.side)
        return result,event
    def plan_branch_arm(self,name,source_block,cond,side,nxt,blocks,target,rows,keys):
        require(self.context is not None and self.context['kind']=='branch' and self.side is None,'native branch relay context')
        self.side=side
        try:return super().plan_branch_arm(name,source_block,cond,side,nxt,blocks,target,rows,keys)
        finally:self.side=None

def make_envelope_layout_builder(base,owner):
    cls=make_branch_layout_author_builder(base,owner)
    class EnvelopeLayoutBuilder(cls):
        def jump(self,b,env,keys):
            require(owner.context is None,'nested native edge relay')
            c={'kind':'jump','function':self.node.name,'block':numeric(self.block['id'],'b'),'raw':[]}
            owner.context=c
            try:
                result=super().jump(b,env,keys);owner.collector.edge(c);return result
            finally:owner.context=None
        def branch_term(self,cond,then,otherwise,env):
            require(owner.context is None,'nested native branch relay')
            c={'kind':'branch','function':self.node.name,'block':numeric(self.block['id'],'b'),'cond':numeric(cond,'v'),'raw':[]};owner.context=c
            try:
                result=super().branch_term(cond,then,otherwise,env);owner.collector.edge(c);return result
            finally:owner.context=None
    return EnvelopeLayoutBuilder

class EnvelopeOperationImage(AuthorOperationRecordImage):
    def __init__(self,*,collector,**kw):
        super().__init__(**kw);self.collector=collector
    def plan(self,builder,memo,event,ordinal):
        record,value=super().plan(builder,memo,event,ordinal);self.collector.operation(builder,record);return record,value
