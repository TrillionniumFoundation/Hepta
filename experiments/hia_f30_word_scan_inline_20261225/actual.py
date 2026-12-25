"""Exact old/new explicit f30 native and VM correctness, no timing."""
import sys,pathlib,hashlib,json,runpy,re,struct
P=pathlib.Path;home=P(__file__).resolve().parent
base=P('/workspace/scratch/686d2b155c4e/hia-wave17-recovered');root=base/'historical-source'
sys.path[:0]=[str(home),str(root)]
from tools import qualify_hia_selfhost as stage
from tools import build_hia_selfhost_keyword_bundle as builder
from tools import generate_hia_selfhost_keyword_modules as keyword
from hepta.hia_agent_assembly import assemble_program
from reference import prove,cases,old_word
sha=lambda b:hashlib.sha256(b).hexdigest();LIMIT=1<<20
def need(v,m):
    if not v:raise ValueError(m)
def dump(p,x):
    with p.open('x') as f:json.dump(x,f,sort_keys=True,indent=2);f.write('\n')
b3=base/'recovered-historical-B3.image.bin';cold=base/'2017-cold.json'
before,classic,coldraw=builder.require_cold(b3,cold)
need(len(before)==5418 and sha(classic)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
     and sha(coldraw)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f','exact historical recovered admitted B3/cold/source')
generated=home/'generated-corrected';gen=json.loads((generated/'generation.json').read_bytes())
need(gen['status']=='SOURCE_CANDIDATE_WITHIN_ORIGINAL_BLOCK_LIMIT','actual original block limit')
old_inputs=P('/workspace/scratch/686d2b155c4e/hia-recovered-2036-1225/recovered-raw/actual-inputs')
native_harness=old_inputs/'historical-native-vm-observer.py'
need(sha(native_harness.read_bytes())=='005c6ee7ff6bb86c58d670499c46d24abce89ebf529d2d2f9752682a0b83d6d4','exact recovered published prior native observation helper')
h=runpy.run_path(str(native_harness));native=h['native'];vm=h['vm']
for profile,module in (('classic','selfhost'),('keyword','selfhost_keyword_core')):
    need((generated/(profile+'-original.hepta')).read_bytes()==(root/'examples/hia_bootstrap'/(module+'.hepta')).read_bytes(),'exact original source equal historical '+profile)
def info(r):
    outcome,output,w=r
    return {'outcome':outcome,'output_sha256':sha(output),'workspace_sha256':sha(w),'workspace_bytes':len(w),'output_bytes':len(output),
            'cursor0':int.from_bytes(w[:4],'little') if len(w)>=4 else None,
            'kind8':int.from_bytes(w[8:12],'little') if len(w)>=12 else None,
            'prior_error40':int.from_bytes(w[40:44],'little') if len(w)>=44 else None}
def preserved():
    need(builder.require_cold(b3,cold)==(before,classic,coldraw),'historical exact gate/custody after actual')
def initial_workspace(size,pos,prior,fill,profile):
    w=bytearray(bytes([fill])*size)
    def write(at,raw):
        if at<len(w):w[at:min(at+len(raw),len(w))]=raw[:min(len(raw),len(w)-at)]
    write(0,pos.to_bytes(4,'little'));write(40,prior.to_bytes(4,'little'))
    if profile=='keyword':write(keyword.TABLE_START,keyword.table_bytes())
    return bytes(w)
def helpers(out):
    out.mkdir();build=out/'compiled';build.mkdir()
    p=prove();dump(out/'independent-membership-trace-proof.json',p)
    rows=[];counts={'actual_native_calls':0,'actual_vm_calls':0,'native_trap_cases':0,'word_byte_positions_checked':0};receipts=[]
    initial_out=b'\xa5'*16
    for profile in ('classic','keyword'):
        images={};vms={}
        for side in ('original','candidate'):
            source=(generated/(profile+'-'+side+'-probe.hepta')).read_bytes()
            image,r=stage.compile_stage(build,profile+'-'+side+'-probe',b3,source)
            images[side]=image.read_bytes();vms[side]=assemble_program(source)
            receipts.append({'profile':profile,'side':side,'source_sha256':sha(source),'image_sha256':sha(images[side]),'actual_build':r})
        need(images['original']!=images['candidate'],'actual native probe images differ '+profile)
        for name,source,pos,size,prior,fill in cases():
            workspace=initial_workspace(size,pos,prior,fill,profile)
            result=[native(images[s],source,initial_out,workspace) for s in ('original','candidate')]
            need(result[0]==result[1],('actual native complete output/workspace differs',profile,name,info(result[0]),info(result[1])))
            counts['actual_native_calls']+=2
            row={'profile':profile,'id':name,'source_hex':source.hex(),'source_sha256':sha(source),'initial_workspace_sha256':sha(workspace),'initial_cursor':pos,
                 'initial_error':prior,'fill':fill,'actual_complete_native_pair_exact':True,**info(result[0])}
            if result[0][0][0]=='trapped':counts['native_trap_cases']+=1
            if name.startswith('word-byte-'):
                byte=int(name.rsplit('-',1)[1]);expected=pos+(3 if old_word(byte) else 1)
                need(result[0][0]==('returned',0) and row['cursor0']==expected,'exact independent word byte stop position '+profile+' '+name)
                counts['word_byte_positions_checked']+=1;row['independent_expected_cursor']=expected
            # Preserve unchanged VM bounds, fixed all-256 membership and all
            # short/quote/prior controls; first-byte full native all256, VM
            # independent representative first 32 + lexical boundaries.
            use_vm=not name.startswith('first-byte-') or int(name.rsplit('-',1)[1])<32 or int(name.rsplit('-',1)[1]) in (32,34,45,48,57,58,64,65,90,95,96,97,122,127,128,255)
            if use_vm:
                v=[vm(vms[s],source,initial_out,workspace) for s in ('original','candidate')]
                need(v[0]==v[1]==result[0],('actual VM complete native oracle mismatch',profile,name,info(v[0]),info(v[1]),info(result[0])))
                counts['actual_vm_calls']+=2;row['actual_complete_VM_pair_exact']=True
            else:row['actual_complete_VM_pair_exact']=None
            if name in ('word-byte-0','word-byte-65','word-byte-255','past-end','short-123-4121','prior-quote-46'):
                for k,data in (('input',workspace),('old',result[0][2]),('new',result[1][2])):
                    (out/(profile+'-'+name+'-'+k+'.bin')).write_bytes(data)
            rows.append(row)
        print('actual helpers complete',profile, len(rows),flush=True)
    dump(out/'helper-builds.json',receipts)
    dump(out/'helper-qualification.json',{'status':'SCOPED_NATIVE_VM_COMPLETE_SCANNER_EQUIVALENCE_PASS','profiles':2,'fixture_rows':len(rows),'records':rows,**counts,'original_B3_sha256':sha(classic),'historical_cold_sha256':sha(coldraw),'default_unchanged':True,'current_cold_qualified':False,'timing_executed':False})
    preserved()
def full(out,helper):
    out.mkdir();build=out/'compiled';build.mkdir()
    hp=json.loads((helper/'helper-qualification.json').read_bytes());need(hp['status']=='SCOPED_NATIVE_VM_COMPLETE_SCANNER_EQUIVALENCE_PASS','actual helper prerequisite')
    ci={};sem={};bundles={};receipts=[]
    for side in ('original','candidate'):
        for profile,images in (('classic',ci),('keyword',sem)):
            raw=(generated/(profile+'-'+side+'.hepta')).read_bytes();p,r=stage.compile_stage(build,profile+'-'+side,b3,raw);images[side]=p
            receipts.append({'profile':profile,'side':side,'source_sha256':sha(raw),'image_sha256':sha(p.read_bytes()),'receipt':r})
        im={'initializer':old_inputs/'B3-initializer.image.bin','semantic':sem[side],'packer':old_inputs/'B3-packer.image.bin'}
        p,r,ins,fsha=builder.pack_components(build,side+'-keyword',im);bundles[side]=p
        receipts.append({'profile':'keyword-bundle','side':side,'image_sha256':sha(p.read_bytes()),'receipt':r,'inspection':ins,'frame_sha256':fsha})
    need(ci['original'].read_bytes()==classic and sem['original'].read_bytes()==(old_inputs/'B3-semantic.image.bin').read_bytes()
         and bundles['original'].read_bytes()==(old_inputs/'B3-bundle.image.bin').read_bytes(),'actual original classic and exact old keyword images reproduced')
    need(ci['candidate'].read_bytes()!=classic and bundles['candidate'].read_bytes()!=bundles['original'].read_bytes(),'actual distinct full candidate images')
    dump(out/'full-builds.json',receipts)
    # Actual exact archived original nested #2017 contains literal independent
    # reference source bytes. No missing old raw archives are synthesized.
    nested=P('/workspace/scratch/686d2b155c4e/hia-recovered-2019-1225/recovered-receipts/2017-nested.json')
    nr=nested.read_bytes();need(sha(nr)=='2c7ca72d49a10559785a2a97aa948ac0ed079eda624a0a248690e15f79b12010','exact original nested input archive')
    nd=json.loads(nr);cases0=[];seen=set()
    def add(name,src,cap=LIMIT,origin='explicit'):
        key=(sha(src),cap)
        if key not in seen:seen.add(key);cases0.append((name,src,cap,origin))
    for family in ('independent_function_name_reference','independent_explicit_export_reference','independent_keyword_reference','independent_explicit_trap_reference'):
        for key in ('cases','refusals','programs'):
            for i,row in enumerate(nd[family].get(key,[])):
                src=row.get('source')
                if isinstance(src,str):add(family+'-'+key+'-'+str(i),src.encode(),origin='exact historical nested '+family)
    # Fixed first eight distinct source rows per signed/cast reference, choose
    # by source SHA (not observed outcome) to add lexical/decimal controls.
    for family in ('independent_signed_reference','independent_scalar_cast_reference'):
        choices={sha(r['source'].encode()):r['source'].encode() for key in ('cases','refusals','traps')
                 for r in nd[family].get(key,[]) if isinstance(r.get('source'),str)}
        for h in sorted(choices)[:8]:add(family+'-'+h[:12],choices[h],origin='exact historical nested '+family)
    for profile in ('classic','keyword'):
        for side in ('original','candidate'):add(profile+'-'+side+'-self-source',(generated/(profile+'-'+side+'.hepta')).read_bytes())
    source=(root/'examples/hia_bootstrap/bytesum.hepta').read_bytes()
    for cap in (LIMIT,0,1):add('bytesum-output-'+str(cap),source,cap)
    for i,raw in enumerate((b'hia-asm.v1 hepta.hia.program.v9 selfhost\nfn ???\n',source.replace(b'"value":0}',b'"value":00}',1),
                            source.replace(b'"value":0}',b'"value":18446744073709551616}',1),
                            b'\xff\x00\n',b' '*64+b'fn')):
        add('explicit-malformed-'+str(i),raw)
    rows=[]
    for profile,images in (('classic',ci),('keyword',bundles)):
        raw_images={s:images[s].read_bytes() for s in ('original','candidate')}
        for name,src,cap,origin in cases0:
            o=bytes([0xa5])*cap;w=bytes(LIMIT)
            result=[native(raw_images[s],src,o,w) for s in ('original','candidate')]
            need(result[0]==result[1],('actual full compiler exact bytes/status/workspace mismatch',profile,name,info(result[0]),info(result[1])))
            if name==profile+'-original-self-source':
                expected=classic if profile=='classic' else sem['original'].read_bytes()
                need(result[0][0]==('returned',len(expected)) and result[0][1][:len(expected)]==expected,'actual original full-source fixed point '+profile)
            if name==profile+'-candidate-self-source':
                expected=ci['candidate'].read_bytes() if profile=='classic' else sem['candidate'].read_bytes()
                need(result[0][0]==('returned',len(expected)) and result[0][1][:len(expected)]==expected,'actual candidate self-source fixed point '+profile)
            rows.append({'profile':profile,'id':name,'source_sha256':sha(src),'source_bytes':len(src),'origin':origin,'output_capacity':cap,'actual_pair_exact':True,**info(result[0])})
        print('actual full compiler profile complete',profile,len(cases0),flush=True)
    preserved()
    dump(out/'qualification.json',{'status':'SCOPED_ACTUAL_F30_NATIVE_CORRECTNESS_PASS','historical_B3_sha256':sha(classic),'historical_cold_sha256':sha(coldraw),
         'exact_original_nested_sha256':sha(nr),'actual_author_generation':gen,'helper_qualification_sha256':sha((helper/'helper-qualification.json').read_bytes()),
         'full_compiler_pairs':len(rows),'full_compiler_actual_calls':len(rows)*2,'full_compiler_rows':rows,
         'default_unchanged':True,'current_cold_qualified':False,'timing_executed':False,'runtime_authority':False})
if __name__=='__main__':
    op=sys.argv[1]
    if op=='helpers':helpers(P(sys.argv[2]))
    elif op=='full':full(P(sys.argv[2]),P(sys.argv[3]))
    else:raise ValueError('explicit scoped stage required')
