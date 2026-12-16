"""Recover existing normal compiler inputs/results as data; no product calls."""
import ast, base64, hashlib, importlib.util, inspect, json, pathlib, struct, textwrap, time, zipfile
HERE=pathlib.Path(__file__).resolve().parent
BASE=HERE.parent
OUT=HERE/'originals'
OUT.mkdir(exist_ok=True)
P=BASE/'fullcold-original-001/analysis/read_journals_actual.py'
AUTHOR=pathlib.Path('/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source/tools/generate_hia_cold_toolchain_build.py')
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def save(name,b):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),name
    p.write_bytes(b);p.chmod(0o600);assert p.read_bytes()==b
    return dict(path=str(p),**pin(b))
def dump(name,obj):return save(name,(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode())
assert pin(P.read_bytes())['git_blob']=='f0d7e4662b45ec17ceb59148f89103cd59ce9d24'
assert pin(AUTHOR.read_bytes())['git_blob']=='2c29008fb121f0a14b464f48dd4804b10199117b'
spec=importlib.util.spec_from_file_location('existing_data_only_decoder',P)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
Original=m.Replay
class Extract(Original):
    wanted={};saved={};records=[]
    def __init__(self,nodes):super().__init__(nodes);self.parts={}
    def capture(self,c,b):
        if c['index'] in self.wanted:self.parts.setdefault(c['index'],bytearray()).extend(b)
    def finish(self):
        c=self.current;i=c['index'];assert c['status']==0
        record={k:c[k] for k in ('index','op','target','argc','payload_bytes','result_bytes','status')}
        record.update(sha256=c['hash'].hexdigest(),git_blob=c['git'].hexdigest())
        self.records.append(record)
        if i in self.wanted:
            raw=bytes(self.parts.pop(i,b''));assert len(raw)==c['result_bytes']
            assert pin(raw)['git_blob']==record['git_blob']
            self.saved[i]=save(self.wanted[i],raw)
        super().finish()
feed=textwrap.dedent(inspect.getsource(Original.feed))
needle="c['hash'].update(result);c['git'].update(result);c['prefix'].extend"
assert feed.count(needle)==1
modified=feed.replace(needle,'self.capture(c,result);'+needle)
assert modified.replace('self.capture(c,result);','',1)==feed
env={'struct':struct,'base64':base64,'hashlib':hashlib}
exec(compile(modified,'data-reader-feed-capture','exec'),env)
Extract.feed=env['feed'];m.Replay=Extract
def replay(z,planpath,journalpath,wanted,label):
    pb=z.read(planpath);jb=z.read(journalpath);nodes=m.plan(pb)
    Extract.wanted=wanted;Extract.saved={};Extract.records=[]
    result=m.read_journal(jb,nodes)
    assert set(Extract.saved)==set(wanted)
    assert result['complete_records']==len(nodes) and result['headers_received']==len(nodes)
    assert result['physical_partial'] is None and result['partial_body'] is None
    assert result['physical_bytes_consumed']==len(jb) and not result['nonzero_status_records']
    row={'plan':pin(pb),'journal':pin(jb),'summary':result,'saved':dict(Extract.saved)}
    dump(label+'/NODE_PINS.json',Extract.records)
    dump(label+'/PLAN_NODES.json',[m.public_node(n) for n in nodes])
    dump(label+'/READBACK.json',row)
    return nodes,row
def topology(nodes):
    live={};calls={};parts={};public={};imports={}
    for n in nodes:
        i,op,args=n['index'],n['op'],n['args']
        if op==1:imports[n['payload'].decode()]=i
        if op==5:calls[i]={'image_node':live[args[0]],'input_node':live[args[1]],'seconds':args[2],'shared':args[3],'owned':args[4],'argv':n['payload'].hex()}
        if op==14:parts[(live[args[0]],args[1])]=i
        if op==12:public[n['payload'].decode()]=live[args[0]]
        if n['target']:live[n['target']]=i
        if op==11:
            for handle in args:del live[handle]
    return calls,parts,public,imports
def split_sections(frame):
    assert frame[:8]==b'HIASBA01' and len(frame)>=40
    lengths=struct.unpack_from('<4Q',frame,8);assert sum(lengths)+40==len(frame)
    at=40;sections=[]
    for size in lengths:sections.append(frame[at:at+size]);at+=size
    inner=sections[-1];offsets=list(struct.unpack_from('<6Q',inner))
    assert offsets[0]==48 and offsets==sorted(set(offsets)) and offsets[-1]<len(inner)
    return sections[:3]+[inner[a:b] for a,b in zip(offsets,offsets[1:]+[len(inner)])]

started=time.monotonic_ns()
construct=BASE/'construct-original-recovery-001/original.zip'
cold=BASE/'fullcold-original-001/original.zip'
assert pin(construct.read_bytes())['git_blob']=='a5cb7020a2b63c638f0abf73f8f0a3f36d24d1ac'
assert pin(cold.read_bytes())['git_blob']=='6631cc4da0904e04cd77ce8a73224497bac43091'
report={'schema':'hepta.normal-assembly-actual-originals.v1','source_head':'27cf72205df9af0c740f13c1f54acc078ee2b0df',
        'construct_run':49670329044,'cold_run':49697254040,'product_executed':False,'whole_cold_qualified':False,'groups':{}}
with zipfile.ZipFile(construct) as z:
    root='export/run/source/examples/hia_bootstrap/'
    authority=z.read(root+'cold_build_sources.hiadat');at=32;paths=[]
    assert authority[:8]==b'HIATBS01' and struct.unpack_from('<Q',authority,8)[0]==1
    for _ in range(struct.unpack_from('<Q',authority,16)[0]):
        size=struct.unpack_from('<Q',authority,at)[0];at+=8
        paths.append(authority[at:at+size].decode());at+=(size+7)//8*8
    assert at==len(authority) and len(paths)==1913
    recipe=z.read(root+'cold_build_recipe.hiadat');h=struct.unpack_from('<10Q',recipe)
    assert recipe[:8]==b'HIATBR01' and h[1:3]==(1,7) and h[9]==len(recipe)
    stage=struct.unpack_from('<8Q',recipe,h[6]);assert stage[0]==0
    bindings={}
    for j in range(stage[2],stage[2]+stage[3]):
        at=h[7]+j*128;size,kind,index,zero=struct.unpack_from('<4Q',recipe,at)
        alias=recipe[at+32:at+32+size].decode();assert zero==0
        bindings[alias]={'kind':kind,'index':index,'source':paths[index] if kind==1 else None}
    planpath='export/run/source/'+paths[stage[1]];nodes=m.plan(z.read(planpath))
    calls,parts,public,imports=topology(nodes)
    parsed=ast.parse(AUTHOR.read_bytes());front=ast.literal_eval(next(n.value for n in parsed.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FRONT' for t in n.targets)))
    wanted={imports['bootstrap-0']:'s0/bootstrap-assembly.elf',imports['bootstrap-1']:'s0/projector.elf',
        public['tmp-seed-word']:'s0/word-backend.elf',public['tmp-seed-cold-bulk-word']:'s0/cold-bulk-word-backend.elf',
        public['hia-seed-assembly']:'s0/original-bootstrap-assembly.elf',public['tmp-cold-assembly']:'s0/original-cold-assembly.elf'}
    pairs=[]
    for fi,role in enumerate(front):
        sourcepath='examples/hia_bootstrap/'+role+'.hepta'
        alias=next(k for k,v in bindings.items() if v['source']==sourcepath)
        node=imports[alias];next_import=min([v for v in imports.values() if v>node],default=len(nodes))
        group=[(i,v) for i,v in calls.items() if node<i<next_import]
        assert len(group)==4 and all(v['seconds']==20 and v['shared']==v['owned']==0 for _,v in group)
        assert group[0][1]['image_node']==imports['bootstrap-0'] and group[0][1]['input_node']==node
        assert group[1][1]['image_node']==imports['bootstrap-1'] and group[3][1]['image_node']==public['tmp-seed-cold-bulk-word']
        pair={'role':role,'source_node':node,'core_node':parts[(group[0][0],1)],'projected_node':parts[(group[1][0],1)],
              'original_flat_node':parts[(group[2][0],1)],'cached_flat_node':parts[(group[3][0],1)],'calls':group}
        pairs.append(pair)
        if fi==1:
            wanted[node]='s0/original-admission.hepta'
            wanted[pair['core_node']]='s0/original-admission.core.json'
            wanted[pair['projected_node']]='s0/original-admission.projected.bin'
    for label,pub in (('bootstrap','hia-seed-assembly'),('cold','tmp-cold-assembly')):
        output=public[pub];run=next(i for (i,part),n in parts.items() if part==1 and n==output)
        wanted[calls[run]['image_node']]='s0/assembly-packer.elf'
        wanted[calls[run]['input_node']]='s0/original-'+label+'.frame'
    _,row=replay(z,planpath,'build/toolchain/build-evidence/s0/evidence.hiaqj',wanted,'s0')
    nodepins={r['index']:r for r in Extract.records}
    for label,field in (('bootstrap','original_flat_node'),('cold','cached_flat_node')):
        frame=(OUT/('s0/original-'+label+'.frame')).read_bytes();sections=split_sections(frame)
        assert len(sections)==9
        for i,(section,pair) in enumerate(zip(sections,pairs)):
            p=nodepins[pair[field]];assert pin(section)=={'bytes':p['result_bytes'],'sha256':p['sha256'],'git_blob':p['git_blob']}
            save('s0/'+label+'-front-'+str(i)+'.flat',section)
    assert (OUT/'s0/bootstrap-assembly.elf').read_bytes()==(OUT/'s0/original-bootstrap-assembly.elf').read_bytes()
    assert pin((OUT/'s0/original-admission.hepta').read_bytes())['git_blob']=='2c6457f8d1b00129286bd30fbbcd469010aa39a6'
    assert pin((OUT/'s0/original-cold-assembly.elf').read_bytes())['git_blob']=='7687241bba68182d25f83e7a94bb05c173541016'
    report['groups']['s0']={'plan':row['plan'],'journal':row['journal'],'pairs':pairs,'bindings':bindings,
        'full_legacy_and_cached_frames_equal_original_nine_flat_results':True,'saved':row['saved']}
    print(json.dumps({'group':'s0','records':len(nodes),'saved':len(row['saved']),'seconds':(time.monotonic_ns()-started)/1e9}),flush=True)

with zipfile.ZipFile(cold) as z:
    for phase in ('reference-capacity','reference-resource'):
        pp='chain/cold/source/examples/hia_bootstrap/cold_plans/'+phase+'.hiacases';jp='chain/cold/qualification/'+phase+'/evidence.hiaqj'
        nodes=m.plan(z.read(pp));calls,parts,public,imports=topology(nodes)
        selected=[i for i,v in calls.items() if v['image_node']==imports['assembly']]
        if phase=='reference-capacity':selected=[i for i in selected if i in (148,170,199,221)]
        assert len(selected)==(4 if phase=='reference-capacity' else 14)
        wanted={imports['assembly']:phase+'/assembly.elf'}
        for i in selected:
            assert calls[i]['seconds']==20 and calls[i]['shared']==calls[i]['owned']==0
            wanted[calls[i]['input_node']]=phase+'/node'+str(i)+'.input'
            wanted[i]=phase+'/node'+str(i)+'.result.bin'
        _,row=replay(z,pp,jp,wanted,phase);cases=[]
        assert pin((OUT/(phase+'/assembly.elf')).read_bytes())['git_blob']=='7687241bba68182d25f83e7a94bb05c173541016'
        for i in selected:
            raw=(OUT/(phase+'/node'+str(i)+'.result.bin')).read_bytes();rr=struct.unpack_from('<8Q',raw)
            assert raw[:8]==b'HIAQRR01' and rr[5]==rr[7]==0 and rr[3]==128
            sizes=(rr[3],rr[1],rr[2],rr[4],rr[6]);assert 64+sum(sizes)==len(raw)
            at=64;streams={};payloads={}
            for kind,size in zip(('receipt','stdout','stderr','shared','request'),sizes):
                payload=raw[at:at+size];at+=size;payloads[kind]=payload
                streams[kind]=save(phase+'/node'+str(i)+'.'+kind,payload)
            receipt=payloads['receipt'];assert receipt[:8]==b'HIASBR01'
            rc=struct.unpack_from('<Q',receipt,8)[0];assert rc in (0,2)
            argvraw=bytes.fromhex(calls[i]['argv']);count=struct.unpack_from('<Q',argvraw)[0];at=8;argv=[]
            for _ in range(count):
                size=struct.unpack_from('<Q',argvraw,at)[0];at+=8;argv.append(argvraw[at:at+size].decode());at+=size
            assert at==len(argvraw)
            cases.append({'id':phase+'-'+str(i),'run_node':i,'input_node':calls[i]['input_node'],
                'input':row['saved'][calls[i]['input_node']],'original_returncode':rc,'argv':argv,'streams':streams})
        report['groups'][phase]={'plan':row['plan'],'journal':row['journal'],'cases':cases}
        print(json.dumps({'group':phase,'calls':len(cases),'returncodes':[r['original_returncode'] for r in cases]}),flush=True)
report['reader']=pin(pathlib.Path(__file__).read_bytes());report['decoder_reader']=pin(P.read_bytes())
report['original_cold_author']=pin(AUTHOR.read_bytes());report['wall_ns']=time.monotonic_ns()-started
dump('READBACK.json',report)
print(json.dumps({'readback':pin((OUT/'READBACK.json').read_bytes()),'product_calls':0,'wall_ns':report['wall_ns']}),flush=True)
