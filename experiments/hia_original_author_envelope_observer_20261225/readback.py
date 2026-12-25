"""Independent ordered envelope/raw native output readback; no op transformation."""
import gzip,hashlib,json,struct,sys
from pathlib import Path
from collections import Counter,defaultdict
d=Path(__file__).parent;w=d.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
ordered=lambda v:json.dumps(v,separators=(',',':'),ensure_ascii=True).encode('ascii')
rpath=d/'actual-corrected312/REPORT.json.gz';raw=gzip.decompress(rpath.read_bytes());r=json.loads(raw);s=json.loads((d/'actual-corrected312/summary.json').read_bytes());assert sha(raw)==s['raw_sha256'] and sha(rpath.read_bytes())==s['gzip_sha256']
p=w/'hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz';priorraw=gzip.decompress(p.read_bytes());prior=json.loads(priorraw);assert sha(priorraw)==r['prior16_raw_sha256']
R=w/'hia-wave29-header-statement-live-joint/source';sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
from hepta.hia_author_layout_frame import decode,OUT,MAGIC
from hepta.hia_original_author_header_table import project
data=r['actual_raw_core_ordered_json'].encode('ascii');original=json.loads(data);assert ordered(original)==data and verify_program(original).sha256==r['actual_raw_core_sha256']
assert tuple(original)==('schema','module','functions')
lex=gzip.decompress((w/'hia-wave20-native-author-lexer-prep/actual312/actual-original-token-ledger.bin.gz').read_bytes());source=(w/'hia-wave20-native-author-lexer-prep/author-312.source').read_bytes();header=bytes.fromhex(r['header_capture']['header_raw_hex'])
names,sigs,b1=project(source,lex,header);assert sha(lex)==r['header_capture']['lex_sha256'] and sha(header)==r['header_capture']['header_sha256'] and json.loads(ordered(b1))==r['header_capture']['ordered_projection']
normal=defaultdict(list);branch=[];contexts=defaultdict(list)
for i,x in enumerate(r['actual_native_layout_entries']):
    assert x['coordinate']==i;p=bytes.fromhex(x['packet_hex']);o=bytes.fromhex(x['actual_output_hex']);ev=x['actual_receipt']
    assert sha(p)==ev['frame_sha256'] and sha(o)==ev['result_sha256'] and len(o)==ev['return']
    mg,ver,op,*_=struct.unpack_from('<8Q',p);assert (mg,ver,op)==(MAGIC,1,ev['op']);decode(o,op)
    if x['branch_context'] is None:normal[x['function']].append(ev)
    else:branch.append((x['branch_context'],ev))
    if 'envelope_coordinate' in x:contexts[x['envelope_coordinate']].append(x)
assert dict(normal)==prior['actual_layout_receipt']['events'] and len(branch)==len(prior['actual_branch_receipt']['events'])==1360
for (ctx,e),v in zip(branch,prior['actual_branch_receipt']['events'],strict=True):assert all(v[k]==x for k,x in ctx.items()) and all(v[k]==x for k,x in e.items())
byfunc={x['function']:x for x in r['actual_ordered_function_block_term_envelopes']}; reverse={v:k for k,v in names.items()}
def pvector(x):return [{'name':p['name'],'type':p['type']} for p in x]
def term(x):
 if x['op']=='ret':return {'op':'ret','values':x['values']}
 if x['op']=='jump':return {'op':'jump','target':x['target'],'args':x['args']}
 assert x['op']=='branch';return {'op':'branch','cond':x['cond'],'then':{'target':x['then']['target'],'args':x['then']['args']},'else':{'target':x['else']['target'],'args':x['else']['args']}}
recomposed={'schema':original['schema'],'module':original['module'],'functions':[]};counts=Counter();param=0;ops=0
for f in original['functions']:
    assert tuple(f)==('name','params','returns','effects','entry','blocks') and all(tuple(x)==('name','type') for x in f['params'])
    ob=byfunc[reverse[f['name']]];assert ob['name']==f['name'] and ob['params']==f['params'] and ob['returns']==f['returns'] and ob['effects']==f['effects'] and ob['entry']==f['entry']
    assert [p['type'] for p in f['params']]==sigs[ob['function']][0] and f['returns']==[sigs[ob['function']][1]]
    fs={'name':ob['name'],'params':pvector(ob['params']),'returns':ob['returns'],'effects':ob['effects'],'entry':ob['entry'],'blocks':[]}
    for b,z in zip(f['blocks'],ob['ordered_block_envelopes'],strict=True):
        assert tuple(b)==('id','params','ops','term') and all(tuple(x)==('name','type') for x in b['params'])
        assert tuple(b['term'])==tuple(z['ordered_term_keys']) and b['term']==term(z['ordered_term'])
        if b['term']['op']=='branch':assert tuple(b['term']['then'])==tuple(b['term']['else'])==('target','args')
        assert z['id']==b['id'] and z['params']==b['params'] and z['operation_count']==len(b['ops']) and z['operation_list_sha256']==sha(ordered(b['ops']))
        fs['blocks'].append({'id':z['id'],'params':pvector(z['params']),'ops':b['ops'],'term':term(z['ordered_term'])});counts[b['term']['op']]+=1;param+=len(z['params']);ops+=len(b['ops'])
    recomposed['functions'].append(fs)
assert ordered(recomposed)==data and verify_program(recomposed).sha256==prior['original_raw_core_sha256']
assert len(recomposed['functions'])==126 and sum(counts.values())==1777 and param==12993 and ops==8227
report={'status':'PASS_INDEPENDENT_ORIGINAL_ORDERED_CORE_ENVELOPE_RECOMPOSITION','ordered_raw_core_bytes':len(data),'ordered_raw_core_json_sha256':sha(data),'verified_core_sha256':verify_program(recomposed).sha256,'actual_raw_source_observer_sha256':sha(raw),'actual_raw_source_observer_gzip_sha256':sha(rpath.read_bytes()),'actual_functions':126,'actual_blocks':1777,'actual_block_params':param,'actual_terms':dict(sorted(counts.items())),'original_unchanged_operation_rows':ops,'native_layout_frames_outputs':len(r['actual_native_layout_entries']),'native_packet_and_output_hashes_equal_prior16':True,'original_exact_field_order_and_bytes_recomposed':True,'native_envelope_implemented':False,'runtime_execution':False}
print(json.dumps(report,sort_keys=True,indent=2))
