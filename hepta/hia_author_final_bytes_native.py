"""Explicit fixed original author final canonical formatting only.

Private mechanical live shape bridge for the named closed original author
developer route. Existing per-leaf native image mapping; no target selector,
historical corpus/fixture input, public packet service or default.
"""
from pathlib import Path
from contextlib import ExitStack
import collections,ctypes,hashlib,json,re,struct
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
HERE=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
CORE='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
OP_NAMES=('const','int.add.checked','int.add.wrap','int.sub.checked','int.sub.wrap','int.mul.checked','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor','bit.not','int.neg.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','bool.not','bool.and','bool.or','int.cast','select','buffer.new','buffer.try_new','buffer.len','chain.empty','chain.try_push','chain.pop','chain.is_empty','chain.head_read','chain.head_mut','borrow.read','borrow.mut','loan.end','owner.move','owner.drop','buffer.load','buffer.store','buffer.fill','buffer.copy','buffer.move_within','buffer.swap','buffer.copy_range','buffer.fill_range','call','buffer.load.u64.le','buffer.load.u64.be','buffer.store.u64.le','buffer.store.u64.be')
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
OPS={k:i+1 for i,k in enumerate(OP_NAMES)};TYPES={k:i+1 for i,k in enumerate(TYPE_NAMES)}
PARAM={'u64':1,'bool':5,'readbuf':6,'mutbuf':7};RETURN={'u64':1,'u32':3};TERM={'ret':1,'jump':2,'branch':3}
KIND={'module-begin':1,'module-end':2,'function-begin':3,'function-end':4,'block-begin':5,'ops-end':6,'block-end':7,'op-comma':8}
MAGIC={k:int.from_bytes(v,'little') for k,v in {'fbt':b'HIAFBT01','fop':b'HIAFOP01','fen':b'HIAFEN01'}.items()}
_SPECS={'fbt': {'compiler_sha256': 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96', 'count': 1520, 'extent': 380073, 'historical_cold_sha256': '17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f', 'historical_leaf_report_sha256': '42af64258f5754b88448196e837d40242cf9df226278760dc1fac8eb9d962d36', 'historical_pr': 2251, 'image_bytes': 42893, 'image_path': 'native-author-final-block-terminal.image.bin', 'image_sha256': 'ce76ba065fb40d676ce5370ed13cbbad2c35bf7c7b9fddf7dad6ca9c5dc3cdf8', 'manifest_sha256': '3785ebe052222715961b578e107bd6834c00145f61ec3c3e4e28db05ebc14742', 'matching_current_cold': False, 'min_packet': 96, 'packet_bound': 608, 'schema': 'hepta.hia.author-final-block-terminal-native.v1', 'source_file': 'hia_author_final_block_terminal.hepta', 'source_sha256': '09bcf2d3fe6ff597c671203974eeec5500dd856d23b7e458d883e0e108c6c702'}, 'fen': {'compiler_sha256': 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96', 'count': 11456, 'extent': 65238, 'historical_cold_sha256': '17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f', 'historical_leaf_report_sha256': '7cd9b751299440e0c59bcb64f0404d8b3c599f2694a135665e8fee7c00ecd620', 'historical_pr': 2255, 'image_bytes': 37732, 'image_path': 'native-author-final-envelope.image.bin', 'image_sha256': '33d35bd6944c3e8371a3eabc02ed8f25a2a920e48e2267e4d77cd8c05a5a5eac', 'manifest_sha256': '71e20502b2b2bc677e94872f8bec430fb0dea1d0f8fff5075e02cc616c70b9d3', 'matching_current_cold': False, 'min_packet': 96, 'packet_bound': 352, 'schema': 'hepta.hia.author-final-envelope-native.v1', 'source_file': 'hia_author_final_envelope.hepta', 'source_sha256': '0a7fd20b34f05991eb6ed931ff620fbcc07de86e51737411ec4c0e1a6405d270'}, 'fop': {'compiler_sha256': 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96', 'count': 8057, 'extent': 725603, 'historical_cold_sha256': '17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f', 'historical_leaf_report_sha256': 'c6c63c997f263550d2672b24bc1509251e643f688f2235415083227ff7c23343', 'historical_pr': 2254, 'image_bytes': 66768, 'image_path': 'native-author-final-operation.image.bin', 'image_sha256': 'cde8833c983d19973a9a644072fe6dc44dff3d2c03cea5b27e9adec1b6ef2279', 'manifest_sha256': '2e89dd30f43b56489ce9a61358f06af77dda8dd04aab0674d0990e07ad999247', 'matching_current_cold': False, 'min_packet': 104, 'packet_bound': 360, 'schema': 'hepta.hia.author-final-operation-native.v1', 'source_file': 'hia_author_final_operation.hepta', 'source_sha256': '75b7c24e0861bb16c437d17748d22bb8ad82dd3c6f9230d0b381de3593dc9506'}}
GUARD=bytes(range(32))
def need(ok,msg):
    if not ok:raise ValueError('closed live final author: '+msg)
def ident(s,prefix,limit):
    need(type(s) is str and re.fullmatch(prefix+r'(?:0|[1-9][0-9]*)',s) is not None,'exact numeric label')
    n=int(s[len(prefix):])+1;need(1<=n<=limit,'original label bound');return n
def vp(s):return ident(s,'v',2048)
def bp(s):return ident(s,'b',256)
def fp(s):return ident(s,'f',126)
def _fen(kind,fi=0,bi=0,ordinal=0,params=(),ret=0,effects=0,entry=0):
    return struct.pack('<12Q',MAGIC['fen'],1,KIND[kind],fi,bi,ordinal,len(params),ret,effects,entry,0,0)+b''.join(struct.pack('<2Q',*x) for x in params)
def _fbt(fn,blk,params,term):
    p=[(vp(x['name']),PARAM[x['type']]) for x in params];k=TERM[term['op']]
    if k==1:c=d0=d1=0;a0=[vp(x) for x in term['values']];a1=[]
    elif k==2:c=d1=0;d0=bp(term['target']);a0=[vp(x) for x in term['args']];a1=[]
    else:c=vp(term['cond']);d0=bp(term['then']['target']);d1=bp(term['else']['target']);a0=[vp(x) for x in term['then']['args']];a1=[vp(x) for x in term['else']['args']]
    return struct.pack('<12Q',MAGIC['fbt'],1,fp(fn),bp(blk),len(p),k,c,d0,d1,len(a0),len(a1),0)+b''.join(struct.pack('<2Q',*x) for x in p)+b''.join(struct.pack('<Q',x) for x in a0+a1)
def _fop(fn,blk,idx,op,types):
    args=[(vp(x),TYPES[types[x]]) for x in op['args']];out=op['out'];need(len(out)<=1,'closed final out arity')
    res,typ=(vp(out[0]['name']),TYPES[out[0]['type']]) if out else (0,0)
    attrs=op['attrs'];need(len(attrs)<=1,'closed final attr arity');k=kind=value=0
    if attrs:
        key,v=next(iter(attrs.items()))
        if key=='value':need(type(v) is int and 0<=v<2**64,'canonical integer');k,kind,value=2,1,v
        elif key=='mode':need(v=='wrap','closed wrap');k,kind,value=1,3,1
        elif key=='function':k,kind,value=3,3,fp(v)-1
        else:raise ValueError('outside fixed original attribute shape')
    return struct.pack('<13Q',MAGIC['fop'],1,fp(fn),bp(blk),idx,OPS[op['op']],res,typ,len(args),k,kind,value,0)+b''.join(struct.pack('<2Q',*x) for x in args)
def _admit_fixed_leaf(role,manifest,manifest_sha256):
    spec=_SPECS[role]
    need(type(manifest_sha256) is str and manifest_sha256==spec['manifest_sha256'],'exact fixed final leaf manifest digest required')
    path=Path(manifest);raw=regular_bytes(path,4096)
    need(H(raw)==manifest_sha256,'fixed final leaf manifest bytes differ')
    expected={k:spec[k] for k in ('schema','source_sha256','image_path','image_sha256','compiler_sha256','historical_cold_sha256','historical_leaf_report_sha256','matching_current_cold')}
    val=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    need(type(val) is dict and val==expected and val['matching_current_cold'] is False,'fixed historical leaf tuple differs')
    need(H(regular_bytes(HERE/spec['source_file'],1<<20))==spec['source_sha256'],'exact packaged final leaf source bytes')
    image=regular_bytes(path.parent/spec['image_path'],1<<20)
    need(len(image)==spec['image_bytes'] and H(image)==spec['image_sha256'],'exact fixed historical leaf image bytes')
    return raw,image

def _admit_final_set(*,fbt_manifest,fbt_manifest_sha256,fop_manifest,fop_manifest_sha256,fen_manifest,fen_manifest_sha256):
    # Exact six values, all validated independently before any mapping.
    return {r:_admit_fixed_leaf(r,m,h) for r,m,h in (
        ('fbt',fbt_manifest,fbt_manifest_sha256),('fop',fop_manifest,fop_manifest_sha256),('fen',fen_manifest,fen_manifest_sha256))}

class _Leaf:
    def __init__(self,role,manifest,manifest_sha256):
        need(role in _SPECS,'closed original leaf role')
        self.role=role;self.s=_SPECS[role];self.manifest=manifest;self.manifest_sha256=manifest_sha256
        self.admitted=_admit_fixed_leaf(role,manifest,manifest_sha256)
    def __enter__(self):
        self.image=self.admitted[1];self.native=NativeHiaJsonImage(self.image,self.s['image_sha256'])
        try:
            self.native._bind_manifest_source(self.s['source_sha256']);self.native.admitted_manifest_sha256=H(self.admitted[0]);self._rx()
        except BaseException:self.native._mapping.close();raise
        return self
    def __exit__(self,kind,error,tb):
        try:
            if kind is None:self._rx();need(_admit_fixed_leaf(self.role,self.manifest,self.manifest_sha256)==self.admitted,'fixed final leaf pin changed')
        finally:self.native._mapping.close()
    def _rx(self):
        need(ctypes.string_at(self.native._image_address,self.native._image_size)==self.image,'actual immutable leaf image differs')
        found=[]
        for line in Path('/proc/self/maps').read_text().splitlines():
            lo,hi=(int(v,16) for v in line.split()[0].split('-'))
            if lo<=self.native._image_address and self.native._image_address+self.native._image_size<=hi:found.append(line.split()[1])
        need(len(found)==1 and found[0].startswith('r-x'),'original fixed leaf RX readback')
    def _produce(self,p,index):
        need(type(p) is bytes and self.s['min_packet']<=len(p)<=self.s['packet_bound'] and p[:8]==struct.pack('<Q',MAGIC[self.role]) and 0<=index<self.s['count'],'fixed original produced packet shape')
        cap=4096;work=(0,32,4096)[index%3];ofill=(0xa5,0x5a)[index%2];wfill=(0x6b,0x94)[index%2]
        init=(p,bytes([ofill])*cap,bytes([wfill])*work)
        buf=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addr=[ctypes.addressof(x)+32 for x in buf]
        need(ctypes.string_at(self.native._image_address,self.native._image_size)==self.image,'fixed final leaf loaded bytes differ before call')
        status=int(self.native._entry(addr[0],len(p),addr[1],cap,addr[2],work))
        need(ctypes.string_at(self.native._image_address,self.native._image_size)==self.image,'fixed final leaf loaded bytes differ after call')
        actual=[bytes(x.raw[:-1]) for x in buf]
        need(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'fixed final leaf buffer guards')
        src,out,w=(x[32:-32] for x in actual);need(src==p and w==init[2],'fixed immutable packet/workspace')
        if status in (0xffffffff,0xfffffffe):
            need(out==init[1],'fixed final leaf refusal changed output')
            raise ValueError('fixed original final leaf refused '+str(status))
        need(0<status<=cap and out[status:]==init[1][status:],'fixed actual output extent and tail')
        piece=out[:status]
        return {'packet_hex':src.hex(),'packet_sha256':H(src),'actual_status':status,'actual_output_hex':piece.hex(),'actual_output_sha256':H(piece),'actual_output_bytes':len(piece),'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(w),'output_capacity':cap,'workspace_capacity':work,'output_fill':ofill,'workspace_fill':wfill,'all_guards_input_workspace_tail_exact':True},piece

def _pack_json(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def _emit_live_original_final_bytes(folded,*,fbt_manifest,fbt_manifest_sha256,fop_manifest,fop_manifest_sha256,fen_manifest,fen_manifest_sha256):
    """Only called from fixed original selected author qualifier, not public API."""
    from hepta.hia_program import verify_program
    from hepta.hia_opcodes import OPCODES
    need(tuple(OPCODES)==OP_NAMES,'current exact static opcode vocabulary')
    reference=verify_program(folded).canonical_bytes
    need(len(reference)==1170914 and H(reference)==CORE,'original closed actual folded graph only')
    need(type(folded) is dict and folded['schema']=='hepta.hia.program.v9' and folded['module']=='selfhost','original final source shape')
    need(len(folded['functions'])==126,'original function range')
    # Fixed leaf pins all checked before any mapping. Earlier corpus/rows/partition
    # are not read at this stage; no expected bytes/offsets are output inputs.
    objs={r:_Leaf(r,m,h) for r,m,h in (('fbt',fbt_manifest,fbt_manifest_sha256),('fop',fop_manifest,fop_manifest_sha256),('fen',fen_manifest,fen_manifest_sha256))}
    pieces=[];rows=[];counts=collections.Counter();kinds=collections.Counter();owner_offsets=collections.Counter();owner_parts={k:[] for k in objs};cursor=0
    with ExitStack() as stack:
        owners={k:stack.enter_context(x) for k,x in objs.items()}
        def emit(role,label,part_label,packet,kind):
            nonlocal cursor
            i=counts[role]
            try:rec,b=owners[role]._produce(packet,i);need(rec['actual_status']==len(b)>0,'original production refused')
            except (ValueError,OverflowError) as e:
                raise ValueError('fixed live final leaf '+role+' at '+label+' packet '+H(packet)+': '+str(e)) from e
            rec.update(role=role,label=label,partition_label=part_label,kind=kind,owner_row=i,raw_offset=cursor,owner_concat_offset=owner_offsets[role])
            rows.append(rec);pieces.append(b);owner_parts[role].append(b);counts[role]+=1;owner_offsets[role]+=len(b);cursor+=len(b)
            if role=='fen':kinds[kind]+=1
        def envelope(kind,label,*args):
            emit('fen',label,label,_fen(kind,*args),kind)
        envelope('module-begin','module/begin')
        for fi,fn in enumerate(folded['functions'],1):
            name=fn['name'];need(fp(name)==fi and fn['entry']=='b0' and fn['effects']==['read','write','trap'] and len(fn['returns'])==1,'exact original function shape/order')
            blocks={b['id']:b for b in fn['blocks']};need(len(blocks)==len(fn['blocks']),'unique original block identities')
            types={x['name']:x['type'] for x in fn['params']}
            for blk in fn['blocks']:
                for x in blk['params']+[p for op in blk['ops'] for p in op['out']]:
                    need(x['name'] not in types or types[x['name']]==x['type'],'typed static SSA identity')
                    types[x['name']]=x['type']
            envelope('function-begin',name+'/begin',fi,0,fi)
            for ordinal,blk in enumerate(fn['blocks'],1):
                bi=bp(blk['id']);label=name+'/'+blk['id'];envelope('block-begin',label+'/begin',fi,bi,ordinal)
                for j,op in enumerate(blk['ops'],1):
                    if j>1:envelope('op-comma',label+'/op'+str(j-1)+'/comma',fi,bi,j)
                    emit('fop',label+'/'+str(j),label+'/op'+str(j-1),_fop(name,blk['id'],j,op,types),'actual')
                envelope('ops-end',label+'/ops-end',fi,bi,ordinal)
                term=blk['term'];k=term['op']
                if k=='branch':need(types[term['cond']]=='bool','original branch type');edges=(term['then'],term['else'])
                elif k=='jump':edges=(term,)
                else:need(k=='ret' and [types[x] for x in term['values']]==fn['returns'],'original return type');edges=()
                for edge in edges:need([types[x] for x in edge['args']]==[x['type'] for x in blocks[edge['target']]['params']],'original typed edge')
                emit('fbt',label,label,_fbt(name,blk['id'],blk['params'],term),'actual')
                envelope('block-end',label+'/end',fi,bi,ordinal)
            params=tuple((vp(x['name']),PARAM[x['type']]) for x in fn['params'])
            envelope('function-end',name+'/end',fi,0,fi,params,RETURN[fn['returns'][0]],14,1)
        envelope('module-end','module/end')
        native=b''.join(pieces)
        need(counts=={'fbt':1520,'fop':8057,'fen':11456} and owner_offsets=={'fbt':380073,'fop':725603,'fen':65238} and len(rows)==21033 and cursor==len(native)==1170914,'complete actual output inventory')
        # Public bytes verifier acts on actual concatenated native fragments
        # before the independent original host equality comparison.
        verified=verify_program(native)
        need(verified.canonical_bytes==native and native==reference and H(native)==CORE,'original full actual-byte verifier and independent folded equality')
    rr=_pack_json(rows)
    receipt={'schema':'hepta.hia.original-author-live-final-native-bytes.v1','status':'ACTUAL_LIVE_FOLDED_GRAPH_COMPLETE_NATIVE_FINAL_BYTES','actual_live_folded_graph_verified_before_native_formatting':True,'prior_packets_or_output_bytes_used_to_construct_selected_output':False,'mechanical_live_typed_numeric_projection_and_join_only':True,'postfold_graph_materialization_removed':False,'actual_native_fragment_counts':dict(counts),'actual_native_fragment_kind_counts':dict(kinds),'actual_native_fragment_bytes':dict(owner_offsets),'actual_total_fragments':len(rows),'actual_complete_native_core_bytes':len(native),'actual_complete_native_core_sha256':H(native),'actual_full_public_byte_verifier_exact':True,'independent_original_folded_canonical_equality':True,'actual_rows_raw_sha256':H(rr),'production_output_capacity':4096,'production_workspace_capacities':[0,32,4096],'actual_leaf_provenance':{role:{'historical_pr':s['historical_pr'],'source_sha256':s['source_sha256'],'image_sha256':s['image_sha256'],'historical_report_sha256':s['historical_leaf_report_sha256'],'manifest_sha256':s['manifest_sha256'],'native_fragment_bytes_sha256':H(b''.join(owner_parts[role]))} for role,s in _SPECS.items()},'matching_current_cold':False,'default_changed':False,'runtime_execution':False,'actual_rows':rows}
    return native,receipt
