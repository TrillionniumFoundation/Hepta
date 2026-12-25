"""Closed original author only: actual folded graph -> three fixed native format leaves.

No frozen packet/byte replay in production. The only graph accepted is the
original verified self-author graph. Prior rows and partition are checked
after the complete actual native byte stream has been made and verified.
No public packet/target selector, new loader or native execution of a user
program. Existing historical native image helper only.
"""
from pathlib import Path
from contextlib import ExitStack
import collections,ctypes,gzip,hashlib,json,re,struct
ROOT=Path(__file__).resolve().parent.parent
H=lambda b:hashlib.sha256(b).hexdigest()
CORE='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
OP_NAMES=('const','int.add.checked','int.add.wrap','int.sub.checked','int.sub.wrap','int.mul.checked','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor','bit.not','int.neg.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','bool.not','bool.and','bool.or','int.cast','select','buffer.new','buffer.try_new','buffer.len','chain.empty','chain.try_push','chain.pop','chain.is_empty','chain.head_read','chain.head_mut','borrow.read','borrow.mut','loan.end','owner.move','owner.drop','buffer.load','buffer.store','buffer.fill','buffer.copy','buffer.move_within','buffer.swap','buffer.copy_range','buffer.fill_range','call','buffer.load.u64.le','buffer.load.u64.be','buffer.store.u64.le','buffer.store.u64.be')
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
OPS={k:i+1 for i,k in enumerate(OP_NAMES)};TYPES={k:i+1 for i,k in enumerate(TYPE_NAMES)}
PARAM={'u64':1,'bool':5,'readbuf':6,'mutbuf':7};RETURN={'u64':1,'u32':3};TERM={'ret':1,'jump':2,'branch':3}
KIND={'module-begin':1,'module-end':2,'function-begin':3,'function-end':4,'block-begin':5,'ops-end':6,'block-end':7,'op-comma':8}
MAGIC={k:int.from_bytes(v,'little') for k,v in {'fbt':b'HIAFBT01','fop':b'HIAFOP01','fen':b'HIAFEN01'}.items()}
# Fixed exact historical source/compiled artifact/receipt only; no caller-supplied paths.
_SPECS={
'fbt':{'dir':'hia-wave43-postfold-final-fragment-prep','source':'postfold-final-fragment.hepta','source_sha':'09bcf2d3fe6ff597c671203974eeec5500dd856d23b7e458d883e0e108c6c702','image_sha':'ce76ba065fb40d676ce5370ed13cbbad2c35bf7c7b9fddf7dad6ca9c5dc3cdf8','image_bytes':42893,'report_sha':'42af64258f5754b88448196e837d40242cf9df226278760dc1fac8eb9d962d36','rows_sha':'e4abef21b023cd8690610eb0340670286d7fe4acbc787e8edd45ba18a8dc2cc0','concat_sha':'eaf5ef293a5db87fdc4e76636cd8857ee1b0d02e4d85160d4541c4f5e102a347','corpus':'CORPUS.json.gz','corpus_sha':'54fbaacf843be4f0d4c53128aed36236f4a9d1bc8b6ea2d9ee46cb45f45d8469','corpus_raw_sha':'e310440fc47dcee1c3616e8ebf139014fd31958846740c7448be98f1d4cb57ea','count':1520,'extent':380073,'packet_bound':608,'min_packet':96,'positive_count':5,'refusal_count':68,'pr':2251},
'fop':{'dir':'hia-wave44-postfold-final-operation-prep','source':'final-operation.hepta','source_sha':'75b7c24e0861bb16c437d17748d22bb8ad82dd3c6f9230d0b381de3593dc9506','image_sha':'cde8833c983d19973a9a644072fe6dc44dff3d2c03cea5b27e9adec1b6ef2279','image_bytes':66768,'report_sha':'c6c63c997f263550d2672b24bc1509251e643f688f2235415083227ff7c23343','rows_sha':'87cc1f0578769eaa32353097e98cfffa29b531d5a1e843db2db0acfcfaf714c5','concat_sha':'01b4b994637d17c3ee066e5c437513941ba1b8af2b445dc2ae8bf64f51918463','corpus':'CORPUS.json.gz','corpus_sha':'7166d43624c86512547541ecd5fd3467e5b2687094e15ec026cab4b849eec4bd','corpus_raw_sha':'d1788266f1e9950dc5e0dd3b9f236c201a392e22314e6b686d2748929f4ad742','count':8057,'extent':725603,'packet_bound':360,'min_packet':104,'positive_count':22,'refusal_count':99,'pr':2254},
'fen':{'dir':'hia-wave44-postfold-envelope-fragment-prep','source':'postfold-envelope-fragment.hepta','source_sha':'0a7fd20b34f05991eb6ed931ff620fbcc07de86e51737411ec4c0e1a6405d270','image_sha':'33d35bd6944c3e8371a3eabc02ed8f25a2a920e48e2267e4d77cd8c05a5a5eac','image_bytes':37732,'report_sha':'7cd9b751299440e0c59bcb64f0404d8b3c599f2694a135665e8fee7c00ecd620','rows_sha':'a05e988a4858c7fc132c4c9171fcf9041f732f91a2f77b0471d447b6adea56bc','concat_sha':'1996113b755a5556b6c50161d3483ba53372dc4aabcab73bef972aadf2c0e395','corpus':'ENVELOPE-CORPUS.json.gz','corpus_sha':'c3d70747d7504cc3f8d8e7e68454c436eecd062708b0727aa621e03d9b4e6d2b','corpus_raw_sha':'4e47e5ad8e645eff1a47ef12a321d97a053f34d78a6315830a471bc1ace5a202','count':11456,'extent':65238,'packet_bound':352,'min_packet':96,'positive_count':13,'refusal_count':100,'pr':2255}}
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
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
def _admit(role):
    s=_SPECS[role];d=ROOT/s['dir'];proof=d/'actual-proof'
    source=(d/s['source']).read_bytes();image=(proof/'first.image.bin').read_bytes();second=(proof/'second.image.bin').read_bytes();raw=(proof/'REPORT.json').read_bytes()
    need(H(source)==s['source_sha'] and image==second and len(image)==s['image_bytes'] and H(image)==s['image_sha'] and H(raw)==s['report_sha'],'fixed historical source/image/report identity')
    r=json.loads(raw);need(r['image_sha256']==s['image_sha'] and r['source_sha256']==s['source_sha'] and r['compiler_sha256']==B3 and r['cold_report_sha256']==COLD and r['two_native_builds_exact'] is True and r['historical_admitted_sources']==5418 and r['matching_current_cold'] is False,'historical exact leaf scope')
    return source,image,raw
class _Leaf:
    def __init__(self,role):
        # Closed constant role only used by _emit_live; no caller target/path.
        need(role in _SPECS,'fixed original leaf role')
        self.role=role;self.s=_SPECS[role];self.admitted=_admit(role)
    def __enter__(self):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        self.image=self.admitted[1];self.native=NativeHiaJsonImage(self.image,self.s['image_sha'])
        try:self._rx()
        except BaseException:self.native._mapping.close();raise
        return self
    def __exit__(self,kind,error,tb):
        try:
            if kind is None:self._rx();need(_admit(self.role)==self.admitted,'leaf admission changed')
        finally:self.native._mapping.close()
    def _rx(self):
        need(ctypes.string_at(self.native._image_address,self.native._image_size)==self.image,'actual immutable leaf image differs')
        found=[]
        for line in Path('/proc/self/maps').read_text().splitlines():
            lo,hi=(int(v,16) for v in line.split()[0].split('-'))
            if lo<=self.native._image_address and self.native._image_address+self.native._image_size<=hi:found.append(line.split()[1])
        need(len(found)==1 and found[0].startswith('r-x'),'original fixed leaf RX readback')
    def _call_known(self,p,cap,work,ofill,wfill):
        # Private fixed owner call; caps only the original limits and exact
        # previously exercised over-cap refusal boundary. No target selection.
        need(type(p) is bytes and 0<=len(p)<=self.s['packet_bound']+8 and 0<=cap<=4097 and 0<=work<=4097,'original bounded fixed leaf call')
        init=(p,bytes([ofill])*cap,bytes([wfill])*work)
        buf=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addr=[ctypes.addressof(x)+32 for x in buf]
        need(ctypes.string_at(self.native._image_address,self.native._image_size)==self.image,'leaf image differs before call')
        status=int(self.native._entry(addr[0],len(p),addr[1],cap,addr[2],work))
        need(ctypes.string_at(self.native._image_address,self.native._image_size)==self.image,'leaf image differs after call')
        actual=[bytes(x.raw[:-1]) for x in buf]
        need(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'output buffer guards')
        src,out,w=(x[32:-32] for x in actual);need(src==p and w==init[2],'immutable input/workspace')
        if status in (0xffffffff,0xfffffffe):need(out==init[1],'refusal output changed');piece=b''
        else:need(0<status<=cap and out[status:]==init[1][status:],'actual output extent and untouched tail');piece=out[:status]
        return {'packet_hex':src.hex(),'packet_sha256':H(src),'actual_status':status,'actual_output_hex':piece.hex(),'actual_output_sha256':H(piece),'actual_output_bytes':len(piece),'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(w),'output_capacity':cap,'workspace_capacity':work,'output_fill':ofill,'workspace_fill':wfill,'all_guards_input_workspace_tail_exact':True},piece
    def produce(self,p,index):
        # Fixed legal original production budget, independent of any oracle
        # extent. No previous packet or expected bytes configure the call.
        need(self.s['min_packet']<=len(p)<=self.s['packet_bound'] and p[:8]==self.role_magic and 0<=index<self.s['count'],'fixed original produced packet shape')
        return self._call_known(p,4096,(0,32,4096)[index%3],(0xa5,0x5a)[index%2],(0x6b,0x94)[index%2])
    @property
    def role_magic(self):return struct.pack('<Q',MAGIC[self.role])
def _pack_json(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def _emit_live(folded,output):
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
    objs={r:_Leaf(r) for r in ('fbt','fop','fen')}
    pieces=[];rows=[];controls=[];counts=collections.Counter();kinds=collections.Counter();owner_offsets=collections.Counter();owner_parts={k:[] for k in objs};cursor=0
    with ExitStack() as stack:
        owners={k:stack.enter_context(x) for k,x in objs.items()}
        def emit(role,label,part_label,packet,kind):
            nonlocal cursor
            i=counts[role]
            try:rec,b=owners[role].produce(packet,i);need(rec['actual_status']==len(b)>0,'original production refused')
            except BaseException as e:
                (output/'FIRST-POSTFOLD-FAILURE.json').write_text(json.dumps({'role':role,'label':label,'packet_hex':packet.hex(),'error':str(e)},sort_keys=True,indent=2)+'\n');raise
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
        # ONLY NOW read historical rows and partition as equality oracles.
        oldpart=(ROOT/_SPECS['fen']['dir']/'DISJOINT-PARTITION.json.gz').read_bytes()
        need(H(oldpart)=='74739005f00e261602572260972a091bba6300f96e114a291abd718e676c78aa','prior disjoint partition gzip identity')
        part_raw=gzip.decompress(oldpart);need(H(part_raw)=='e618f7bfa2d947587bb70acfec7267e6964f3d7644c586dedcf8bd6f06d6f534','prior disjoint partition identity')
        part=json.loads(part_raw);need(len(part['sequence'])==len(rows),'prior disjoint partition extent')
        for r,o in zip(rows,part['sequence'],strict=True):
            need((r['role'],r['partition_label'],r['owner_row'],r['raw_offset'],r['owner_concat_offset'],r['actual_output_bytes'],r['actual_output_sha256'])==(o['owner'],o['label'],o['owner_row'],o['raw_offset'],o['owner_concat_offset'],o['bytes'],o['sha256']),'independent prior partition comparison')
        for role,s in _SPECS.items():
            proof=ROOT/s['dir']/'actual-proof';z=gzip.decompress((proof/'ROWS.json.gz').read_bytes());need(H(z)==s['rows_sha'],'prior actual leaf row identity')
            historical=json.loads(z);old=[x for x in historical if x.get('owner')=='fen'] if role=='fen' else [x for x in historical if x['kind']=='actual']
            now=[x for x in rows if x['role']==role];need(len(now)==len(old)==s['count'],'complete historical leaf comparison')
            for r,o in zip(now,old,strict=True):
                need((r['label'],r['packet_sha256'],r['actual_status'],r['actual_output_sha256'],r['actual_output_bytes'],r['raw_offset'])==(o['label'],o['packet_sha256'],o['actual_status'],o['actual_output_sha256'],o['actual_output_bytes'],o['raw_fragment_offset']),'independent prior packet/output identity')
            need(H(b''.join(owner_parts[role]))==s['concat_sha'],'actual per-leaf concatenated native bytes')
            # Separate known historical synthetic format controls, never part
            # of the selected live-byte output or its topology.
            zb=(ROOT/s['dir']/s['corpus']).read_bytes();need(H(zb)==s['corpus_sha'],'exact historical control corpus gzip')
            zr=gzip.decompress(zb);need(H(zr)==s['corpus_raw_sha'],'exact historical control corpus')
            corpus=json.loads(zr);positives=corpus['format_boundaries'] if role=='fen' else [c for c in corpus['rows'] if c['kind']=='format-boundary']
            need(len(positives)==s['positive_count'] and len(corpus['controls'])==s['refusal_count'],'known original synthetic controls inventory')
            for i,c in enumerate(positives):
                packet=bytes.fromhex(c['packet_hex']);need(H(packet)==c['packet_sha256'],'known synthetic positive packet pin')
                rec,b=owners[role]._call_known(packet,4096,(0,32,4096)[i%3],0xa5,0x6b)
                need(rec['actual_status']==len(b)==c['expected_bytes'] and H(b)==c['expected_sha256'] and b==bytes.fromhex(c['expected_hex']),'known synthetic positive exact')
                rec.update(role=role,label=c['label'],kind='format-boundary');controls.append(rec)
            for c in corpus['controls']:
                packet=bytes.fromhex(c['packet_hex']);need(H(packet)==c['packet_sha256'],'known synthetic refusal packet pin')
                rec,b=owners[role]._call_known(packet,c['output_capacity'],c['workspace_capacity'],0xa5,0x6b)
                need(rec['actual_status']==c['expected_status'] and b==b'' and c['expected_untouched'] is True,'known synthetic refusal/no-write exact')
                rec.update(role=role,label=c['label'],kind='refusal');controls.append(rec)
    rr=_pack_json(rows);cc=_pack_json(controls)
    (output/'POSTFOLD-ROWS.json.gz').write_bytes(gzip.compress(rr,mtime=0));(output/'POSTFOLD-CONTROLS.json.gz').write_bytes(gzip.compress(cc,mtime=0))
    receipt={'status':'PASS_ACTUAL_LIVE_FOLDED_GRAPH_COMPLETE_NATIVE_FINAL_BYTES','actual_live_folded_graph_verified_before_native_formatting':True,'prior_packets_or_output_bytes_used_to_construct_selected_output':False,'mechanical_live_typed_numeric_projection_and_join_only':True,'postfold_graph_materialization_removed':False,'actual_native_fragment_counts':dict(counts),'actual_native_fragment_kind_counts':dict(kinds),'actual_native_fragment_bytes':dict(owner_offsets),'actual_total_fragments':len(rows),'actual_complete_native_core_bytes':len(native),'actual_complete_native_core_sha256':H(native),'actual_full_public_byte_verifier_exact':True,'independent_original_folded_canonical_equality':True,'all_prior_2251_2254_2255_packet_and_output_observations_exact':True,'all_prior_2259_partition_offsets_extents_and_sha_exact':True,'actual_rows_raw_sha256':H(rr),'actual_rows_gzip_sha256':H((output/'POSTFOLD-ROWS.json.gz').read_bytes()),'actual_controls_raw_sha256':H(cc),'actual_controls_gzip_sha256':H((output/'POSTFOLD-CONTROLS.json.gz').read_bytes()),'actual_positive_controls':sum(r['kind']=='format-boundary' for r in controls),'actual_refusal_controls':sum(r['kind']=='refusal' for r in controls),'production_output_capacity':4096,'production_workspace_capacities':[0,32,4096],'actual_leaf_provenance':{role:{'historical_pr':s['pr'],'source_sha256':s['source_sha'],'image_sha256':s['image_sha'],'historical_report_sha256':s['report_sha'],'native_fragment_bytes_sha256':s['concat_sha']} for role,s in _SPECS.items()},'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
    need(receipt['actual_positive_controls']==40 and receipt['actual_refusal_controls']==267,'all independent format controls')
    return native,receipt
