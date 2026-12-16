"""Normal assembly reconstruction and actual capacity/resource-edge comparison."""
from pathlib import Path
import argparse,copy,json,os,platform,struct,sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from observation_io import capture,error_record,pin,require_pin,save_json,save_raw,snapshot_paths
from component_runner import native_call
CONFIG_PIN={'bytes': 34713, 'sha256': 'ce7b8a563184540c3ad68dc22e8ceff7dd64e8f2397776e489b6c9cf23d6b3ce', 'git_blob': 'b37353341d865bb181edbca14dc2d7b9ecd3070e'}
ENV={'PATH':'','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
def require(ok,message):
    if not ok:raise ValueError(message)
def configuration():
    raw,_=capture(HERE/'INPUTS.json');require_pin(raw,CONFIG_PIN);cfg=json.loads(raw)
    require((cfg['build_calls'],cfg['comparison_calls'],cfg['total_calls'],cfg['call_seconds'],cfg['qualification_seconds'],cfg['cleanup_seconds'])==(12,32,44,20,180,3),'original call/owner scope changed')
    require(cfg['source_head']=='27cf72205df9af0c740f13c1f54acc078ee2b0df','original source identity changed')
    values,paths={},{}
    for group in ('inputs','source_proofs','code'):
        for key,row in cfg[group].items():
            name=key if group=='inputs' else group+':'+key
            p=Path(row['path']);b,_=capture(p);require_pin(b,row);paths[name]=p;values[name]=b
    require(len(cfg['cases'])==16 and len({c['id'] for c in cfg['cases']})==16,'original case inventory changed')
    require(sum(c['returncode']==2 for c in cfg['cases'])==8,'original compiler-refusal inventory changed')
    return cfg,values,paths
def frozen_paths(paths):
    return [*paths.values(),*(HERE/n for n in ('INPUTS.json','observe.py','component_runner.py','observation_io.py','hia_selfhost_process_owner.py'))]
def metrics(doc):
    fs=doc['functions'];blocks=[b for f in fs for b in f['blocks']]
    count={'functions':len(fs),'blocks':len(blocks),'operations':sum(len(b['ops']) for b in blocks)}
    require(count['functions']<=128 and count['blocks']<=1536 and count['operations']<=8192,'original Core capacity exceeded')
    return count
def assembly_frame(front):
    require(len(front)==9 and all(type(b) is bytes and b for b in front),'complete nine frontend fragments required')
    offsets=[48+sum(map(len,front[3:3+i])) for i in range(6)]
    require(all(48<=n<=64<<20 for n in offsets),'original offset bound exceeded')
    inner=struct.pack('<6Q',*offsets)+b''.join(front[3:])
    sections=[*front[:3],inner]
    require(all(len(b)<=64<<20 for b in sections),'original section bound exceeded')
    return b'HIASBA01'+struct.pack('<4Q',*(len(b) for b in sections))+b''.join(sections)
def build(label,cfg,values,paths,out,result):
    def call(suffix,image,data,argv=('child',)):
        return native_call(label+'-'+suffix,paths[image],argv,data,out,result)
    core=call('core','assembly',values[label+'_hia'],('hia-seed-assembly','--agent-compact'))
    require(core==values[label+'_core'],'complete actual native Core differs from fixed source-derived Core: '+label)
    doc=json.loads(core);require(doc['schema']=='hepta.hia.program.v9','whole original frontend Core version changed')
    counts=metrics(doc)
    projected=call('project','projector',b'['+core+b',"f0",1]')
    require(len(projected)>=64 and projected[:8]==b'HIAERW02' and struct.unpack_from('<Q',projected,56)[0]==0,'complete normal reference projection header differs')
    if label=='old':require(projected==values['old_projected'],'whole original projected packet differs')
    emitted={}
    for kind,backend in (('bootstrap','word_backend'),('cold','cold_backend')):
        flat=call(kind+'-flat',backend,projected)
        require(bool(flat),'normal backend produced no machine code')
        if label=='old':require(flat==values[kind+'_front_1'],'original complete frontend machine code differs: '+kind)
        emitted[kind]=flat
    images={};records={}
    for kind in ('bootstrap','cold'):
        front=[values[k] for k in cfg['fragments'][kind]]
        require(len(front)==9,'original fragment inventory changed')
        front[1]=emitted[kind];frame=assembly_frame(front)
        if label=='old':require(frame==values['old_'+kind+'_frame'],'complete original assembly frame differs: '+kind)
        image=call(kind+'-pack','packer',frame)
        require(image.startswith(b'\x7fELF'),'normal packer did not produce ELF')
        if label=='old':require(image==values['old_'+kind+'_image'],'complete original assembly product differs: '+kind)
        p=out/(label+'-'+kind+'.elf');save_raw(p,image)
        if kind=='cold':p.chmod(0o500)
        observed=capture(p)[1];images[kind]=p
        records[kind]={'flat':pin(emitted[kind]),'frame':pin(frame),'image':pin(image),'image_before':observed,'path':str(p),'executed_in_comparisons':kind=='cold'}
    result['builds'].append({'label':label,'source':pin(values[label+'_hia']),'core':pin(core),'projected':pin(projected),'counts':counts,'products':records})
    return images,doc
def inner(out):
    started=time.monotonic_ns();os.umask(0o077)
    require(out==HERE/'attempt002/component','fixed component output changed')
    out.mkdir(mode=0o700);(out/'calls').mkdir(mode=0o700);(out/'work').mkdir(mode=0o700)
    result={'schema':'hepta.scalar-edge-normal-assembly-component.v1','success':False,'calls':[],'builds':[],'comparisons':[],
        'installed_entry_executed':False,'whole_cold_qualified':False,'statistical_speed_qualification':False,'candidate_integrated':False,'executed_python_code_attested':False}
    fixed,before,derived=[],None,[];error=None
    try:
        require(platform.system()=='Linux' and platform.machine()=='x86_64','ordinary compiler host differs')
        cfg,values,paths=configuration();fixed=frozen_paths(paths);before=snapshot_paths(fixed)
        save_json(out/'INPUTS_BEFORE.json',before);require(not before['errors'],'complete frozen input custody failed')
        old,old_core=build('old',cfg,values,paths,out,result);derived.extend(old.values())
        new,new_core=build('new',cfg,values,paths,out,result);derived.extend(new.values())
        require(len(result['calls'])==12,'original normal build inventory differs')
        require(old_core.keys()==new_core.keys() and len(old_core['functions'])==len(new_core['functions'])==96,'whole Core inventory changed')
        changed=[a['name'] for a,b in zip(old_core['functions'],new_core['functions']) if a!=b]
        require(changed==['f70'],'native Core change leaves the original transfer function')
        restored=copy.deepcopy(new_core)
        for field in ('name','params','returns','effects','entry'):
            require(new_core['functions'][70][field]==old_core['functions'][70][field],'transfer interface changed')
        restored['functions'][70]=copy.deepcopy(old_core['functions'][70])
        require(restored==old_core,'whole native Core inverse differs')
        result['complete_core_changed_functions']=changed
        result['original_two_full_products_exact']=True
        for case in cfg['cases']:
            name=case['id'];expected=values[name+'_stdout'];stderr=values[name+'_stderr'];require(stderr==b'','original stderr changed')
            elapsed=[];observed=[]
            for variant,image in (('old',old['cold']),('new',new['cold'])):
                label=name+'-'+variant
                stdout=native_call(label,image,case['argv'],values[name+'_input'],out,result,expected_returncode=case['returncode'])
                require(stdout==expected,'whole original assembly output differs: '+label)
                require(capture(out/'calls'/label/'stderr.bin')[0]==stderr,'whole original assembly stderr differs: '+label)
                doc=json.loads(stdout)
                if case['returncode']==0:
                    require(doc['schema'] in ('hepta.hia.program.v8','hepta.hia.program.v9'),'accepted original output is not complete Core')
                    count=metrics(doc)
                else:
                    require(doc.get('ok') is False and doc.get('status')=='error','original refusal diagnostic shape changed')
                    count=None
                elapsed.append(result['calls'][-1]['wall_ns']);observed.append({'variant':variant,'returncode':case['returncode'],'stdout':pin(stdout),'core_counts':count})
            result['comparisons'].append({'case':name,'source':pin(values[name+'_input']),'original_run_node':case['original_run_node'],
                'original_returncode':case['returncode'],'full_stdout_and_stderr_exact':True,'observed':observed,
                'old_ns':elapsed[0],'new_ns':elapsed[1],'single_pair_ratio':elapsed[0]/elapsed[1]})
        require(len(result['calls'])==44 and len(result['comparisons'])==16,'complete finite comparison inventory changed')
        result['success']=True
    except BaseException as exc:
        error=exc;result['error']=error_record(exc)
    finally:
        after=snapshot_paths(fixed);save_json(out/'INPUTS_AFTER.json',after)
        result['all_frozen_inputs_unchanged']=before is not None and before==after and not after['errors']
        images=snapshot_paths(derived);result['derived_images_after']=images
        result['derived_images_unchanged']=not images['errors'] and all(images['files'].get(p['path'])==p['image_before'] for b in result['builds'] for p in b['products'].values())
        result['success']=result['success'] and result['all_frozen_inputs_unchanged'] and result['derived_images_unchanged']
        result['wall_ns']=time.monotonic_ns()-started;save_json(out/'RESULT.json',result)
    print(json.dumps({'success':result['success'],'calls':len(result['calls']),'wall_ns':result['wall_ns'],'error':result.get('error')}))
    if error is not None:raise error
    require(result['success'],'normal component or custody failed')
def outer():
    started=time.monotonic_ns();os.umask(0o077)
    out=HERE/'attempt002';out.mkdir(mode=0o700)
    cfg,values,paths=configuration();fixed=frozen_paths(paths);before=snapshot_paths(fixed)
    save_json(out/'INPUTS_BEFORE.json',before)
    result={'schema':'hepta.scalar-edge-normal-assembly-owner.v1','success':False,'qualification_seconds':180,'cleanup_seconds':3,
        'installed_entry_executed':False,'whole_cold_qualified':False,'candidate_integrated':False}
    try:
        require(not before['errors'],'owner input custody failed')
        import hia_selfhost_process_owner as owner
        require(Path(owner.__file__).resolve()==HERE/'hia_selfhost_process_owner.py','original owner selection differs')
        receipt=owner.run_owned([sys.executable,'-I','-S','-B',str(HERE/'observe.py'),'--inner'],cwd=str(out),env=ENV,
            stdout_path=out/'component.stdout',stderr_path=out/'component.stderr',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
        result['owner']=receipt
        require(receipt.get('status')=='OWNED_PROCESS_COMPLETED' and receipt.get('returncode')==receipt.get('supervisor_returncode')==0
            and receipt.get('cleanup',{}).get('complete') is True and receipt.get('cleanup',{}).get('observed_echild') is True,'original owner did not finish and reap')
        raw,_=capture(out/'component/RESULT.json');result['component_result']=pin(raw)
        require(json.loads(raw)['success'] is True,'normal component failed');result['success']=True
    except BaseException as exc:result['error']=error_record(exc)
    finally:
        after=snapshot_paths(fixed);save_json(out/'INPUTS_AFTER.json',after)
        result['all_frozen_inputs_unchanged']=before==after and not after['errors']
        result['success']=result['success'] and result['all_frozen_inputs_unchanged']
        result['wall_ns']=time.monotonic_ns()-started;save_json(out/'RESULT.json',result)
    print(json.dumps({'success':result['success'],'wall_ns':result['wall_ns'],'error':result.get('error')}))
    require(result['success'],'normal assembly observation or original owner failed')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--inner',action='store_true');args=parser.parse_args()
    if args.inner:inner(HERE/'attempt002/component')
    else:outer()
