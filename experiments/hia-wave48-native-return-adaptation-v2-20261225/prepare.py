"""Freeze actual selected return adaptation and unchanged original typed expression corpora."""
from pathlib import Path
import collections,gzip,hashlib,json,re,struct
W=Path(__file__).resolve().parent;ROOT=W.parent;D=ROOT/'hia-wave47-selected-return-cast-observation-prep/actual-observation'
H=lambda b:hashlib.sha256(b).hexdigest();CANON=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
RET_MAGIC=int.from_bytes(b'HIARET02','little');ACT_MAGIC=int.from_bytes(b'HIAACT01','little');EXP_MAGIC=int.from_bytes(b'HIAEXP01','little');FAIL=0xfffffffd
TYPES={'u64':1,'u32':3};ROLES={'RETURN':1,'IF_RETURN_SELECT.then':2,'IF_RETURN_SELECT.else':3}
capture_raw=gzip.decompress((D/'CAPTURE.json.gz').read_bytes());assert H(capture_raw)=='02359cb7f8086568494a8b4de54fb827ebe95a359da862f9a0906e38adc0040e'
report_raw=(D/'REPORT.json').read_bytes();assert H(report_raw)=='4b2bac282a8417dc8ef1588a8a4d8d53c75adb553106c12fbdbc7435b9cff983'
observed=json.loads(capture_raw);obs_report=json.loads(report_raw)
orig_gz=(D/'unchanged-qualifier-output/REPORT.json.gz').read_bytes();orig_raw=gzip.decompress(orig_gz);assert H(orig_gz)=='cb8ef90b60b34b80b33b6fb7d8bf9d8a2480a66c6c58eea075e1bd3b77d54a86' and H(orig_raw)=='58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3'
original=json.loads(orig_raw);actions={(x['function'],x['statement']):x for x in original['actual_statement_action_receipt']['records'] if x['mode']==1 and x['action'] in ('RETURN','IF_RETURN_SELECT')};assert len(actions)==404
def ident(s,p,bound):
    assert re.fullmatch(p+'(?:0|[1-9][0-9]*)',s);n=int(s[1:])+1;assert 1<=n<=bound;return n
def frame(fi,bi,stmt,arm,role,slot,t,dest,action):
    assert len(action)==128
    return struct.pack('<12Q',RET_MAGIC,2,fi,bi,stmt,arm,role,slot,t,dest,0,0)+action
def receipt(choice,fi,bi,stmt,arm,role,slot,t,dest):
    op,mode=(0,0) if choice==1 else (26,1)
    return struct.pack('<14Q',RET_MAGIC,2,choice,fi,bi,stmt,arm,role,slot,t,dest,op,mode,0)
def reference(packet,oc=184,wc=16):
    if len(packet)!=224 or not (112<=oc<=256 and 16<=wc<=64):return None
    m,v,f,b,stmt,arm,role,slot,t,dest,r0,r1=struct.unpack_from('<12Q',packet,0)
    am,action,astmt,a,z,target,n,q1,f1,q2,f2,g1,g2,x0,x1,x2=struct.unpack_from('<16Q',packet,96)
    if (m,v,r0,r1)!=(RET_MAGIC,2,0,0) or (am,astmt,target,g1,g2,x0,x1,x2)!=(ACT_MAGIC,stmt,0,0,0,0,0,0):return None
    if not (1<=f<=126 and 1<=b<=256 and 1<=stmt<=512 and 1<=arm<=512 and 1<=slot<=2048 and t==1):return None
    if dest!=({1:3}.get(f,1)):return None
    if action==4:
        if (role,arm,a,z,n,q1,f1,q2,f2)!=(1,stmt,0,0,0,0,0,0,0):return None
    elif action==7:
        if not (1<=a<=512 and 1<=z<=512 and len({a,z,stmt})==3 and role in (2,3) and arm==({2:a,3:z}[role]) and n==2 and 1<=q1<=24576 and 1<=q2<=24576 and f1==f2==1):return None
    else:return None
    return receipt(1 if t==dest else 2,f,b,stmt,arm,role,slot,t,dest)
def record(label,packet,expected,**fields):
    return {'label':label,'packet_hex':packet.hex(),'packet_sha256':H(packet),'expected_hex':expected.hex(),'expected_sha256':H(expected),'expected_bytes':len(expected),**fields}
rows=[];count=collections.Counter()
for i,row in enumerate(observed):
    action=actions[(row['function'],row['statement'])];ar=bytes.fromhex(action['actual_output_hex'])
    assert H(ar)==row['action_output_sha256']==action['actual_output_sha256'] and row['action_packet_sha256']==action['packet_sha256']
    f=ident(row['core_function'],'f',126);b=ident(row['block'],'b',256);s=row['statement'];a=row['adapted_return_statement'];r=ROLES[row['site']];slot=ident(row['pre_slot_type'][0],'v',2048);t=TYPES[row['pre_slot_type'][1]];dest=TYPES[row['target_type']]
    assert row['post_slot_type'][1]==row['target_type']
    if row['category']=='identity':
        assert row['pre_slot_type']==row['post_slot_type'] and row['original_returned_same_object'] and row['actual_operation_delta']==[] and row['before_op_count']==row['after_op_count'];choice=1
    else:
        assert row['category']=='emitted-cast' and not row['original_returned_same_object'] and row['actual_operation_delta']==[{'op':'int.cast','args':[row['pre_slot_type'][0]],'out':[{'name':row['post_slot_type'][0],'type':row['target_type']}],'attrs':{'mode':'wrap'}}] and row['after_op_count']==row['before_op_count']+1;choice=2
    count[row['category']]+=1
    packet=frame(f,b,s,a,r,slot,t,dest,ar);want=receipt(choice,f,b,s,a,r,slot,t,dest);assert reference(packet)==want
    rows.append(record(f"{row['function']}:{row['statement']}:{row['site']}",packet,want,actual_capture_ordinal=i,actual_action_output_sha256=H(ar),actual_action_packet_sha256=action['packet_sha256'],actual_observed_post_slot_type=row['post_slot_type'],actual_observed_op_delta=row['actual_operation_delta'],category=row['category']))
assert len(rows)==412 and count=={'identity':403,'emitted-cast':9}
# Separate actual old typed expression plans unchanged; all physical prior
# HIAEXP01 392-byte frames and native 184-byte receipts.
legacy=[];expr=original['actual_legacy_seven']['expression_receipt']
assert expr['actual_events']==4068 and len(expr['events'])==4068
for i,e in enumerate(expr['events']):
    p=bytes.fromhex(e['frame_hex']);w=bytes.fromhex(e['receipt_hex']);assert len(p)==392 and len(w)==184 and struct.unpack_from('<Q',p)[0]==EXP_MAGIC and struct.unpack_from('<Q',w)[0]==EXP_MAGIC
    legacy.append(record('legacy:'+str(i),p,w,actual_scope=e['scope'],actual_plan=e['plan']))
# Synthetic boundaries are format/typed-relation controls, never claimed
# original actions or compiler executions.
def ar_ret(stmt):return struct.pack('<16Q',ACT_MAGIC,4,stmt,*([0]*13))
def ar_select(stmt,a,z,q1,q2):return struct.pack('<16Q',ACT_MAGIC,7,stmt,a,z,0,2,q1,1,q2,1,0,0,0,0,0)
bounds=[
    ('direct-max-identity',frame(126,256,512,512,1,2048,1,1,ar_ret(512))),
    ('direct-min-cast',frame(1,1,1,1,1,1,1,3,ar_ret(1))),
    ('direct-max-cast',frame(1,256,512,512,1,2048,1,3,ar_ret(512))),
    ('select-then-max',frame(126,256,510,511,2,2048,1,1,ar_select(510,511,512,24575,24576))),
    ('select-else-max',frame(126,256,510,512,3,2048,1,1,ar_select(510,511,512,24575,24576))),
]
positives=[record(name,p,reference(p),format_relation_only=True) for name,p in bounds]
assert all(r['expected_bytes']==112 for r in positives)
def alter(p,i,v):
    z=bytearray(p);struct.pack_into('<Q',z,8*i,v);return bytes(z)
controls=[]
def control(name,p,oc=184,wc=16,kind='return-v2'):
    if kind=='return-v2':assert reference(p,oc,wc) is None
    controls.append({'label':name,'packet_hex':p.hex(),'packet_sha256':H(p),'output_capacity':oc,'workspace_capacity':wc,'expected_status':FAIL,'expected_untouched':True,'kind':kind})
direct=bounds[0][1];sel=bounds[-1][1]
for field,ix,vals in [('magic',0,[0,RET_MAGIC^1]),('version',1,[0,1,3]),('function',2,[0,127,2**64-1]),('block',3,[0,257,2**64-1]),('statement',4,[0,513,2**64-1]),('arm',5,[0,511,513]),('role',6,[0,2,3,4]),('slot',7,[0,2049,2**64-1]),('source-type',8,[0,2,3,4,5,6,7,16]),('declared-return',9,[0,2,3,4,5,16]),('reserved0',10,[1,2**64-1]),('reserved1',11,[1,2**64-1]),('action-magic',12,[0,ACT_MAGIC^1]),('action-code',13,[0,1,2,3,7,8,11]),('action-statement',14,[0,511,513]),('action-arm',15,[1,512]),('action-other',16,[1]),('action-target',17,[1]),('action-query-count',18,[1,2]),('action-query1',19,[1]),('action-query1-flag',20,[1]),('action-query2',21,[1]),('action-query2-flag',22,[1]),('action-guard1',23,[1]),('action-guard2',24,[1]),('action-reserved0',25,[1]),('action-reserved1',26,[1]),('action-reserved2',27,[1])]:
    for val in vals:control(field+'-'+str(val),alter(direct,ix,val))
for field,ix,vals in [('select-role',6,[1,2,4]),('select-adapted-stmt',5,[510,511,513]),('select-action',13,[4,6,8]),('select-native-arm',15,[0,510,512,513]),('select-native-other',16,[0,510,511,513]),('select-query-count',18,[0,1,3]),('select-query1',19,[0,24577,2**64-1]),('select-query1-flag',20,[0,2]),('select-query2',21,[0,24577,2**64-1]),('select-query2-flag',22,[0,2])]:
    for val in vals:control(field+'-'+str(val),alter(sel,ix,val))
cast=bounds[1][1];control('compile-declared-return-u64',alter(cast,9,1))
for n in (0,1,95,96,223):control('truncated-'+str(n),direct[:n])
control('trailing-byte',direct+b'\0');control('trailing-word',direct+b'\0'*8)
control('new-schema-wrong-old-length',direct+b'\0'*(392-224))
for cap in (0,1,111,257):control('output-cap-'+str(cap),direct,cap,16)
for cap in (0,15,65):control('workspace-cap-'+str(cap),direct,184,cap)
# Original v1 refusals exercised through the same v2 entry, with known invalid
# header/cap values. The original v1 path remains unchanged by the addition.
old=bytes.fromhex(legacy[0]['packet_hex'])
for name,p,oc,wc in [('legacy-empty',b'',184,16),('legacy-short',old[:-1],184,16),('legacy-trailing',old+b'\0',184,16),('legacy-magic',alter(old,0,0),184,16),('legacy-kind0',alter(old,1,0),184,16),('legacy-kind4',alter(old,1,4),184,16),('legacy-n17',alter(old,3,17),184,16),('legacy-present2',alter(old,4,2),184,16),('legacy-return17',alter(old,6,17),184,16),('legacy-output-short',old,183,16),('legacy-output-over',old,257,16),('legacy-work-short',old,184,15),('legacy-work-over',old,184,65)]:control(name,p,oc,wc,'legacy-v1')
summary={'status':'HOST_REFERENCE_CORPUS_ONLY_NATIVE_V2_NOT_COMPILED_OR_EXECUTED','actual_capture_raw_sha256':H(capture_raw),'actual_capture_report_sha256':H(report_raw),'actual_original_full_report_raw_sha256':H(orig_raw),'actual_original_full_report_gzip_sha256':H(orig_gz),'actual_return_rows':len(rows),'observed_categories':dict(count),'actual_action_visits':len(actions),'all_return_inputs_u64':True,'new_return_format_boundary_positives':len(positives),'new_return_refusal_controls':sum(x['kind']=='return-v2' for x in controls),'legacy_refusal_controls':sum(x['kind']=='legacy-v1' for x in controls),'legacy_actual_expression_rows':len(legacy),'legacy_expression_input_bytes':392,'legacy_expression_receipt_bytes':184,'return_packet_bytes':224,'return_receipt_bytes':112,'bounded_output_capacity':256,'bounded_workspace_capacity':64,'native_action_shape_and_coordinate_bound':True,'native_action_authentication_claim':False,'existing_owner_count_unchanged':True,'native_executed':False}
def write(name,content):
    raw=CANON(content);z=gzip.compress(raw,compresslevel=9,mtime=0);(W/name).write_bytes(z);return {'raw_sha256':H(raw),'gzip_sha256':H(z),'gzip_bytes':len(z)}
summary['return_corpus']=write('RETURN-CORPUS.json.gz',{'status':'HOST_REFERENCE_ACTUAL_OBSERVED_RETURN_ADAPTATIONS','rows':rows,'format_positives':positives,'controls':controls})
summary['legacy_corpus']=write('LEGACY-EXPRESSION-CORPUS.json.gz',{'status':'EXACT_PRIOR_ACTUAL_NATIVE_EXPRESSION_PLAN_V1_FRAMES_AND_RECEIPTS','prior_report_sha256':H(orig_raw),'rows':legacy})
(W/'CORPUS-SUMMARY.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps(summary,sort_keys=True))
