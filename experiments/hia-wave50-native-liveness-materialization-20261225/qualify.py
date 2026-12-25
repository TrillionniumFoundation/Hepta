"""Bounded native materializer: existing actual liveness witness and independent full verifier retained."""
from pathlib import Path
import base64,copy,ctypes,gzip,hashlib,json,struct,sys
W=Path(__file__).resolve().parent;ROOT=W.parent
H=lambda b:hashlib.sha256(b).hexdigest()
HIST=ROOT/'hia-wave17-recovered/historical-source';CURRENT=Path('/tmp/hia-wave41-immutable-byte-author-joint/source');HIST_ROOT=HIST.parent
B3=HIST_ROOT/'recovered-historical-B3.image.bin';COLD=HIST_ROOT/'2017-cold.json';OBS=ROOT/'hia-evidence-integrated1559-cold312-archive/qualification.evidence/native-observer.elf'
SOURCE=W/'liveness-materialization.hepta';CORPUS=W/'CORPUS.json.gz';CAPTURE=ROOT/'hia-wave48-native-transform-materialization-capture/ACTUAL-CAPTURE.json.gz'
PINS={B3:'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',COLD:'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f',OBS:'830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30',SOURCE:'da9377986325e54084d122ddd15ab11171c626e4f9532613fdf2bb8f4e2e3067',CORPUS:'9ce468ed748d8f2501e948dc82d2abd37f1476f2855ed80982341edef2b40ee3',CAPTURE:'0f6f31e41778d2734960b01334087c0c8238d49a89f11d819a18143cae59cad1'}
for path,digest in PINS.items():assert H(path.read_bytes())==digest,(path,digest)
for name,digest in [('hepta/hia_program.py','67c71705496427272407f63549798963b74ac8d32ec2251e04f146859aa34ddd'),('hepta/hia_agent_assembly.py','1c118aa592b7381949e212ba2225885660c5c9c08b9a5f5ce9ad5ac81cb8f7c6'),('hepta/hia_author_liveness_frame.py','7d597fdf613bf24ecb30ca87ada432cd046f331ab610ae78799f75ccce3d3458')]:
    assert H((HIST/name).read_bytes())==H((CURRENT/name).read_bytes())==digest
cr=gzip.decompress(CORPUS.read_bytes());assert H(cr)=='68e6b26ad95108f31bd958939c1357facef07ddbaeadf00e116ccdcbcbd3d059';corpus=json.loads(cr)
capraw=gzip.decompress(CAPTURE.read_bytes());assert H(capraw)=='1074c404c80a1e7d40a4bf153cf3bd7ad1e0174bbca562d75ee1e969ed4a059f';capture=json.loads(capraw)
def data(row):
    b=base64.b64decode(capture['actual_byte_objects'][row['sha256']]['base64'],validate=True)
    assert len(b)==row['bytes'] and H(b)==row['sha256'];return b
oldraw=data(capture['graphs']['input_verified']);wanted=data(capture['graphs']['after_liveness'])
assert H(oldraw)=='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463' and H(wanted)=='ee63ea26f2eb62b960a507a83e7f0976e4a07e4762a5399cac5f24dda693f962'
sys.path.insert(0,str(HIST))
from tools import qualify_hia_selfhost as build
from tools.build_hia_json_preflight import admit_cold_build
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_author_liveness_frame import build as frame_build,edges,verify_native_witness,TYPES
from hepta.hia_json_preflight_native import NativeHiaJsonImage
assert assemble_program(SOURCE.read_bytes()).sha256=='ffc45686872cf8eb608407c4a6d3fd00e322fe0b28bf9fc66cb37722d31c4ba7'
before=verify_program(oldraw);assert before.canonical_bytes==oldraw;assert verify_program(wanted).canonical_bytes==wanted
doc=before.as_dict();original=copy.deepcopy(doc);admitted=admit_cold_build(B3.read_bytes(),COLD.read_bytes());assert len(admitted)==5418
D=W/'actual-proof';D.mkdir(exist_ok=False);build.NATIVE_OBSERVER=OBS
first,r0=build.compile_stage(D,'first',B3,SOURCE.read_bytes())
second,r1=build.compile_stage(D,'second',B3,SOURCE.read_bytes(),workspace_fill=255)
image=first.read_bytes();assert image==second.read_bytes();native=NativeHiaJsonImage(image,H(image))
GUARD=bytes(range(32));MAGIC=int.from_bytes(b'HIALMR01','little');OUT=int.from_bytes(b'HIALMO01','little')
def rx():
    assert ctypes.string_at(native._image_address,native._image_size)==image
    found=[]
    for line in Path('/proc/self/maps').read_text().splitlines():
        lo,hi=(int(v,16) for v in line.split()[0].split('-'))
        if lo<=native._image_address and native._image_address+native._image_size<=hi:found.append(line.split()[1])
    assert len(found)==1 and found[0].startswith('r-x')
def call(packet,rc,want,cap,wc,ofill,wfill):
    init=(packet,bytes([ofill])*cap,bytes([wfill])*wc)
    buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addresses=[ctypes.addressof(x)+len(GUARD) for x in buffers]
    status=int(native._entry(addresses[0],len(packet),addresses[1],cap,addresses[2],wc));actual=[bytes(x.raw[:-1]) for x in buffers]
    guards=all(x[:32]==GUARD and x[-32:]==GUARD for x in actual)
    inp,out,work=(x[32:-32] for x in actual)
    if not guards or inp!=packet or work!=init[2] or (status,out)!=(rc,want+init[1][len(want):]):
        (D/'FIRST-MISMATCH.json').write_text(json.dumps({'packet_hex':packet.hex(),'expected_status':rc,'actual_status':status,'expected_hex':want.hex(),'actual_output_hex':out.hex(),'actual_input_hex':inp.hex(),'actual_workspace_hex':work.hex(),'actual_guards_exact':guards,'output_capacity':cap,'workspace_capacity':wc,'output_fill':ofill,'workspace_fill':wfill},indent=2)+'\n')
        raise AssertionError('native actual bytes/status/guard mismatch')
    return {'actual_status':status,'packet_sha256':H(inp),'actual_output_sha256':H(out[:len(want)]),'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(work),'actual_result_bytes':len(want),'actual_result_hex':out[:len(want)].hex(),'output_capacity':cap,'workspace_capacity':wc,'output_fill':ofill,'workspace_fill':wfill,'all_guards_input_workspace_tail_exact':True},out[:len(want)]
def id_num(value,prefix):
    assert value.startswith(prefix) and value[len(prefix):].isdigit();n=int(value[len(prefix):])+1;assert value==prefix+str(n-1);return n
def words(raw,pos,count):
    assert pos+8*count<=len(raw);return struct.unpack_from('<'+'Q'*count,raw,pos),pos+8*count
def typed_vals(block):
    return {id_num(v['name'],'v'):(v['name'],TYPES[v['type']]) for v in block['params']+[v for op in block['ops'] for v in op['out']]}
def bind_input(fn,packet,row):
    head,pos=words(packet,0,10);magic,version,fid,n,bcount,ecount,entry,fl,ml,reserved=head
    blocks=fn['blocks'];bi={b['id']:i for i,b in enumerate(blocks)}
    assert (magic,version,fid,bcount,entry,reserved)==(MAGIC,1,id_num(fn['name'],'f'),len(blocks),bi[fn['entry']],0)
    assert n==sum(len(b['params'])for b in blocks) and ecount==sum(len(edges(b))for b in blocks)
    fr,mask=packet[pos:pos+fl],packet[pos+fl:pos+fl+ml];pos+=fl+ml
    actual_frame,binding=frame_build(fn);assert actual_frame==fr==data(row['frame']) and mask==data(row['native_result']) and verify_native_witness(fr,mask,data(row['workspace']))
    assert row['function']==fn['name'] and row['native_return']==len(mask)==row['original_receipt_native_return']
    first=0
    for b in blocks:
        rec,pos=words(packet,pos,4);assert rec==(id_num(b['id'],'b'),first,len(b['params']),len(edges(b)));first+=len(b['params'])
    for b in blocks:
        for p in b['params']:
            rec,pos=words(packet,pos,2);assert rec==(id_num(p['name'],'v'),TYPES[p['type']])
    for i,b in enumerate(blocks):
        vals=typed_vals(b)
        for j,e in enumerate(edges(b)):
            rec,pos=words(packet,pos,4);assert rec==(i+1,j,bi[e['target']]+1,len(e['args']))
            for v in e['args']:
                rec,pos=words(packet,pos,2);assert rec==(id_num(v,'v'),vals[id_num(v,'v')][1])
    assert pos==len(packet)
def ordered_subsequence(values,sequence):
    cursor=0
    for value in values:
        while cursor<len(sequence) and sequence[cursor]!=value:cursor+=1
        assert cursor<len(sequence);cursor+=1
def apply_native(fn,out):
    # Numeric returned records alone choose rows; host binds existing exact
    # names/types and writes graph fields. Never recompute mask/keep decision.
    blocks=fn['blocks'];blockmap={id_num(b['id'],'b'):b for b in blocks}
    head,pos=words(out,0,6);magic,version,fid,kept,bcount,ecount=head
    assert (magic,version,fid,bcount,ecount)==(OUT,1,id_num(fn['name'],'f'),len(blocks),sum(len(edges(b))for b in blocks))
    original_values={b['id']:typed_vals(b)for b in blocks};original_params={b['id']:copy.deepcopy(b['params'])for b in blocks};actual_total=0;resource=0
    for b in blocks:
        rec,pos=words(out,pos,2);bid,count=rec;assert bid==id_num(b['id'],'b')
        old=original_params[b['id']];mapping={id_num(p['name'],'v'):p for p in old};chosen=[]
        for _ in range(count):
            rec,pos=words(out,pos,2);vid,typ=rec;p=mapping[vid];assert TYPES[p['type']]==typ;chosen.append(p)
            resource+=int(6<=typ<=9)
        ordered_subsequence(chosen,old);assert len({p['name']for p in chosen})==count
        b['params']=chosen;actual_total+=count
    assert actual_total==kept
    all_edges=0
    for b in blocks:
        vals=original_values[b['id']]
        for j,e in enumerate(edges(b)):
            rec,pos=words(out,pos,4);bid,arm,target,count=rec
            assert (bid,arm,target)==(id_num(b['id'],'b'),j,id_num(e['target'],'b'))
            args=[]
            assert count==len(blockmap[target]['params'])
            for formal in blockmap[target]['params']:
                rec,pos=words(out,pos,2);vid,typ=rec;v,t=vals[vid];assert typ==t==TYPES[formal['type']];args.append(v)
            ordered_subsequence(args,e['args']);e['args']=args;all_edges+=count
    assert pos==len(out)
    return actual_total,all_edges,resource
rows=[];controls=[];native_outputs=[];global_counts=[0,0,0]
try:
    rx()
    for i,row in enumerate(corpus['rows']):
        packet=bytes.fromhex(row['packet_hex']);want=bytes.fromhex(row['expected_hex'])
        assert H(packet)==row['packet_sha256'] and H(want)==row['expected_sha256'] and row['expected_status']==len(want)
        cap=len(want)+(17 if i%2 else 0);wc=(0,32,4096)[i%3];ofill=(0xa5,0x5a)[i%2];wfill=(0x6b,0x94)[i%2]
        if row['kind']=='actual':
            fn=doc['functions'][i];assert row['label']==fn['name'];bind_input(fn,packet,capture['records']['liveness'][i])
        rec,actual=call(packet,len(want),want,cap,wc,ofill,wfill);rec.update(label=row['label'],kind=row['kind'])
        if row['kind']=='actual':
            counts=apply_native(fn,actual);global_counts=[a+b for a,b in zip(global_counts,counts)];native_outputs.append(actual)
            rec['actual_parameter_edge_resource_counts']=counts
        rows.append(rec)
    for row in corpus['controls']:
        packet=bytes.fromhex(row['packet_hex']);assert H(packet)==row['packet_sha256']
        rec,actual=call(packet,row['expected_status'],b'',row['output_capacity'],row['workspace_capacity'],0xa5,0x6b);assert actual==b''
        rec.update(label=row['label'],expected_status=row['expected_status']);controls.append(rec)
    rx()
finally:native._mapping.close()
assert len(native_outputs)==126 and len(rows)==130 and len(controls)==62
# Original bodies, function metadata, condition/target/return fields and ops
# unchanged. Only native-returned parameter and edge-argument lists differ.
for old,new in zip(original['functions'],doc['functions'],strict=True):
    for b0,b1 in zip(old['blocks'],new['blocks'],strict=True):
        c=copy.deepcopy(b1);c['params']=b0['params']
        for e0,e1 in zip(edges(b0),edges(c),strict=True):e1['args']=e0['args']
        assert c==b0
checked=verify_program(doc);assert checked.canonical_bytes==wanted and checked.sha256==H(wanted)
for path,digest in PINS.items():assert H(path.read_bytes())==digest
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
rawrows=can(rows);rawcontrols=can(controls);joined=b''.join(native_outputs)
for name,content in [('ROWS.json.gz',rawrows),('CONTROLS.json.gz',rawcontrols),('NATIVE-MATERIALIZATION.bin.gz',joined),('ACTUAL-RECOMPOSED-AFTER-LIVENESS.json.gz',checked.canonical_bytes)]:(D/name).write_bytes(gzip.compress(content,compresslevel=9,mtime=0))
assert global_counts==[8087,9843,3391]
report={'status':'PASS_ACTUAL_NATIVE_TYPED_LIVENESS_MATERIALIZATION','source_sha256':H(SOURCE.read_bytes()),'image_sha256':H(image),'image_bytes':len(image),'compiler_sha256':PINS[B3],'cold_report_sha256':PINS[COLD],'native_observer_sha256':PINS[OBS],'historical_admitted_sources':len(admitted),'two_native_builds_exact':True,'image_rx_before_after_exact':True,'actual_original_functions':len(native_outputs),'actual_format_bounds_positive':len(rows)-len(native_outputs),'actual_refusal_controls':len(controls),'actual_native_bytes_total':len(joined),'native_materialization_sha256':H(joined),'all_guards_no_write_exact':True,'actual_rows_raw_sha256':H(rawrows),'actual_controls_raw_sha256':H(rawcontrols),'actual_input_verified_graph_sha256':H(oldraw),'actual_after_liveness_graph_sha256':H(checked.canonical_bytes),'actual_original_full_verifier_exact':True,'actual_original_witness_verified_every_function':True,'actual_retained_parameter_count':global_counts[0],'actual_retained_edge_argument_count':global_counts[1],'actual_retained_resource_parameter_count':global_counts[2],'host_numeric_to_original_graph_only':True,'host_reference_used_for_comparison_only':True,'liveness_fixed_point_recomputed':False,'all_other_graph_fields_preserved':True,'semantic_verification_replaced':False,'runtime_execution':False,'default_changed':False,'matching_current_cold':False,'corpus_raw_sha256':H(cr)}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
