"""Bounded exact original/explicit candidate native and independent scalar/VM proof."""
import sys,pathlib,hashlib,json,runpy,re,struct
P=pathlib.Path
home=P(__file__).resolve().parent
root=P('/tmp/hia24d-current/2017-cold.cold/source')
sys.path[:0]=[str(home),str(root)]
from tools import qualify_hia_selfhost as stage
from tools import build_hia_selfhost_keyword_bundle as builder
from hepta.hia_agent_assembly import assemble_program
from reference import fixtures,reference,LIMIT,G,R,END,graph_word_activity
sha=lambda x:hashlib.sha256(x).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def dump(p,data):
    with p.open('x') as f:json.dump(data,f,sort_keys=True,indent=2);f.write('\n')
def result_info(result):
    outcome,o,w=result
    return {'outcome':outcome,'output_sha256':sha(o),'workspace_sha256':sha(w),
            'workspace_bytes':len(w),'output_bytes':len(o),
            'error':int.from_bytes(w[40:44],'little') if len(w)>=44 else None,
            'cursor':int.from_bytes(w[104:108],'little') if len(w)>=108 else None}
# Reuse unchanged previously published actual native mapped-image fork and
# independent original VM observation of complete shared source/output/work.
old_harness=P('/tmp/hia-lookup-hash-prefilter-1702-1224/qualify_lookup.py')
helpers=runpy.run_path(str(old_harness))
native,vm=helpers['native'],helpers['vm']
b3=root.parent/'qualification.evidence/B3.image.bin'
cold=root.parent.parent/'2017-cold.json'
before,classic,coldraw=builder.require_cold(b3,cold)
need(sha(classic)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','historical exact B3')
need(sha(coldraw)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f','historical exact cold')
generated=home/'generated'
out=P(sys.argv[1]);out.mkdir()
build=out/'compiled';build.mkdir()
old_input=P('/tmp/hia-keyword-pack-intervals-1224/timing-prep/campaign-inputs-corrected/old/inputs')
gen=json.loads((generated/'generation.json').read_bytes())
for profile,module in (('classic','selfhost'),('keyword','selfhost_keyword_core')):
    need((generated/(profile+'-original.hepta')).read_bytes()==
         (root/'examples/hia_bootstrap'/(module+'.hepta')).read_bytes(),'exact historical/current generated original '+profile)
need((generated/'classic-original-probe.hepta').read_bytes()==(generated/'keyword-original-probe.hepta').read_bytes()
     and (generated/'classic-candidate-probe.hepta').read_bytes()==(generated/'keyword-candidate-probe.hepta').read_bytes(),
     'same exact actual checker closure')
probes={};vms={};receipts={}
for side in ('original','candidate'):
    source=(generated/('classic-'+side+'-probe.hepta')).read_bytes()
    p,r=stage.compile_stage(build,side+'-probe',b3,source)
    probes[side]=p.read_bytes();vms[side]=assemble_program(source);receipts[side]=r
need(probes['original']!=probes['candidate'],'distinct actual native checker images')
dump(out/'helper-builds.json',receipts)
rows=[];vm_count=0;traps=0;source=b'x';initial_output=b'\xa5'*64
# Each native arm is a fresh disjoint mapping; retain full raw exact witnesses.
for name,workspace in fixtures():
    outcome,work=reference(workspace)
    expected=(outcome,initial_output,work)
    results=[native(probes[side],source,initial_output,workspace) for side in ('original','candidate')]
    need(all(r==expected for r in results),('native complete output/workspace mismatch',name,[result_info(r) for r in results],result_info(expected)))
    row={'id':name,'input_sha256':sha(workspace),'input_bytes':len(workspace),
         'count_byte':workspace[64] if len(workspace)>64 else None,'native_pair_exact':True,**result_info(expected)}
    # Fixed VM subset selected by original bounded source domain and fixture
    # identity, not timing/results. Long cycles intentionally remain native+
    # independent scalar model, no VM cap expansion or hidden refusal.
    count=row['count_byte']
    use_vm=(name.startswith('short-') or name.startswith('late-short') or name.startswith('first-invalid')
            or name.startswith('later-row') or name.startswith('invalid-')
            or count is not None and count<=9)
    if use_vm:
        v=[vm(vms[side],source,initial_output,workspace) for side in ('original','candidate')]
        need(all(r==expected for r in v),('VM complete output/workspace mismatch',name,[result_info(r) for r in v],result_info(expected)))
        row['vm_pair_exact']=True;vm_count+=2
    else:row['vm_pair_exact']=None
    if outcome[0]=='trapped':traps+=1
    if name in ('late-short-prefix','later-row-invalid-after-successful-write','first-invalid-same-word',
                'premarked-cycle-9','dirty-128'):
        for suffix,data in (('input',workspace),('old',results[0][2]),('new',results[1][2])):
            (out/(name+'-'+suffix+'.bin')).write_bytes(data)
    rows.append(row)
    if len(rows)%64==0:print('helper rows',len(rows),flush=True)
dump(out/'helper-cases.json',{'cases':rows,'actual_native_calls':2*len(rows),'actual_vm_calls':vm_count,'trap_cases':traps})
# Compile both full classic and keyword candidates from exact historical B3;
# actual old exact image is independently regenerated then equality checked.
classic_images={};semantic={};bundles={};full_build=[]
for side in ('original','candidate'):
    for profile,images in (('classic',classic_images),('keyword',semantic)):
        src=(generated/(profile+'-'+side+'.hepta')).read_bytes()
        p,r=stage.compile_stage(build,profile+'-'+side,b3,src)
        images[side]=p
        full_build.append({'profile':profile,'side':side,'source_sha256':sha(src),'image_sha256':sha(p.read_bytes()),'receipt':r})
    im={'initializer':old_input/'B3-initializer.image.bin','semantic':semantic[side],'packer':old_input/'B3-packer.image.bin'}
    p,r,ins,frame=builder.pack_components(build,side+'-keyword',im)
    bundles[side]=p;full_build.append({'profile':'keyword-bundle','side':side,'receipt':r,'inspection':ins,'frame_sha256':frame,'image_sha256':sha(p.read_bytes())})
need(classic_images['original'].read_bytes()==classic,'fresh original classic exact historical B3')
need(semantic['original'].read_bytes()==(old_input/'B3-semantic.image.bin').read_bytes()
     and bundles['original'].read_bytes()==(old_input/'B3-bundle.image.bin').read_bytes(),'fresh original keyword exact archived generation')
need(classic_images['candidate'].read_bytes()!=classic and bundles['candidate'].read_bytes()!=bundles['original'].read_bytes(),'distinct candidate full images')
dump(out/'full-builds.json',full_build)
# Ordinary names exact original independent reference + dual profile flat/
# object, large self-source and capacity/refusal controls. No input altered
# conditional on behavior; record exact complete output/workspace on both.
names=json.loads((old_input/'independent-keyword-names-reference.json').read_bytes())['ordinary']
cases=[];seen=set()
for item in names['cases']:
    if item['program'] in seen:continue
    seen.add(item['program']);raw=item['source'].encode()
    cases.append(('names-flat-'+item['program'],raw,LIMIT))
    cases.append(('names-object-'+item['program'],raw.replace(b'v8 selfhost\n',b'v8 selfhost_elf\n',1),LIMIT))
for profile in ('classic','keyword'):
    for side in ('original','candidate'):
        cases.append((profile+'-'+side+'-self-source',(generated/(profile+'-'+side+'.hepta')).read_bytes(),LIMIT))
sample=(root/'examples/hia_bootstrap/bytesum.hepta').read_bytes()
cases += [('bytesum',sample,LIMIT),('zero-output',sample,0),('short-output',sample,1),
          ('malformed',b'hia-asm.v1 hepta.hia.program.v9 selfhost\nfn ???\n',LIMIT),
          ('malformed-number',sample.replace(b'"value":0}',b'"value":00}',1),LIMIT)]
full=[]
for profile,images in (('classic',classic_images),('keyword',bundles)):
    raw_images={k:v.read_bytes() for k,v in images.items()}
    for name,src,cap in cases:
        output=bytes([0xa5])*cap;workspace=bytes(LIMIT)
        results=[native(raw_images[s],src,output,workspace) for s in ('original','candidate')]
        need(results[0]==results[1],('full compiler raw mismatch',profile,name,*[result_info(r) for r in results]))
        if name==profile+'-original-self-source':
            expected=classic if profile=='classic' else semantic['original'].read_bytes()
            need(results[0][0]==('returned',len(expected)) and results[0][1][:len(expected)]==expected,'exact original full-source compile '+profile)
        if name==profile+'-candidate-self-source':
            expected=classic_images['candidate'].read_bytes() if profile=='classic' else semantic['candidate'].read_bytes()
            need(results[0][0]==('returned',len(expected)) and results[0][1][:len(expected)]==expected,'exact candidate fixed point '+profile)
        full.append({'profile':profile,'id':name,'source_sha256':sha(src),'output_capacity':cap,'actual_pair_exact':True,**result_info(results[0])})
    print('full compiler',profile,len(cases),flush=True)
# Exact original same-source and input artifacts remain unchanged.
after,classic_after,cold_after=builder.require_cold(b3,cold)
need((after,classic_after,cold_after)==(before,classic,coldraw),'historical admission artifacts changed')
dump(out/'qualification.json',{'status':'SCOPED_ACTUAL_CORRECTNESS_PASS','authority':'DENY_ALL',
  'historical_original_cold_sha256':sha(coldraw),'historical_original_B3_sha256':sha(classic),
  'current_author_only':gen,'historical_native_harness_sha256':sha(old_harness.read_bytes()),
  'helper_cases':len(rows),'actual_helper_native_calls':2*len(rows),'actual_helper_vm_calls':vm_count,
  'actual_helper_trap_cases':traps,'full_compiler_pairs':len(full),'full_compiler_rows':full,
  'no_current_cold_claim':True,'default_unchanged':True,'timing_executed':False,'runtime_authority':False})
