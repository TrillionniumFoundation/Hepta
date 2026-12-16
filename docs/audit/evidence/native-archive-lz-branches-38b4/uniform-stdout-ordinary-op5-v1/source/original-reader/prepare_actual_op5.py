"""Extract three actual successful normal compiler requests; execute no product."""
from pathlib import Path
import hashlib,importlib.util,json,os,stat,struct,time,zipfile
HERE=Path(__file__).resolve().parent
OLD=Path('/tmp/hepta-native-continuation-38b4-current-cold-original-001')
OUT=HERE/'op5-pair'
SELECTED=(28,78,299)
U64=(1<<64)-1

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def identity(p):
    s=p.stat(follow_symlinks=False)
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def write(name,raw):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    os.chmod(p,0o600);assert p.read_bytes()==raw
    return dict(path=str(p),**pin(raw))

class Complete(Exception):pass

class Extract:
    def __init__(self,nodes):
        self.nodes=nodes;self.index=0;self.header=bytearray();self.current=None;self.logical=0;self.outputs={};self.rows=[]
        self.selected={5,12,*SELECTED,*(i-1 for i in SELECTED)}
    def finish(self):
        c=self.current;h=c['header']
        assert c['seen']==c['body_bytes']
        if c['index'] in self.selected:
            raw=bytes(c['result']);assert len(raw)==h[6]
            self.outputs[c['index']]=raw
            self.rows.append(dict(index=c['index'],op=h[2],target=h[3],argc=h[4],payload_bytes=h[5],result_bytes=h[6],status=h[7],result=pin(raw),input=pin(self.nodes[c['index']]['input'])))
        self.index+=1;self.current=None
        if self.index==max(SELECTED)+1:raise Complete
    def feed(self,data):
        at=0
        while at<len(data):
            if self.current is None:
                n=min(64-len(self.header),len(data)-at);self.header.extend(data[at:at+n]);self.logical+=n;at+=n
                if len(self.header)<64:continue
                h=struct.unpack('<8Q',self.header);node=self.nodes[self.index]
                assert bytes(self.header[:8])==b'HIAQJL01' and h[1]==self.index and h[7]==0
                assert h[2:6]==(node['op'],node['target'],node['argc'],node['payload_bytes'])
                self.current=dict(index=self.index,header=h,input_bytes=h[4]*8+h[5],body_bytes=h[4]*8+h[5]+h[6],seen=0,result=bytearray())
                self.header.clear()
                if self.current['body_bytes']==0:self.finish()
            else:
                c=self.current;n=min(c['body_bytes']-c['seen'],len(data)-at);part=data[at:at+n];begin=c['seen'];end=begin+n
                if begin<c['input_bytes']:
                    take=min(n,c['input_bytes']-begin)
                    assert part[:take]==self.nodes[c['index']]['input'][begin:begin+take]
                if c['index'] in self.selected and end>c['input_bytes']:c['result'].extend(part[max(0,c['input_bytes']-begin):])
                at+=n;self.logical+=n;c['seen']=end
                if c['seen']==c['body_bytes']:self.finish()

def main():
    os.umask(0o077);start=time.monotonic();OUT.mkdir(mode=0o700)
    original_decoder=OLD/'analysis/read_journals_actual.py';common=OLD/'analysis/common.py'
    plan_author=HERE.parent/'reference/tools/generate_hia_cold_qualification_plan.py'
    sourcepaths=(Path(__file__),original_decoder,common,plan_author,OLD/'readback/MANIFEST.json')
    before={str(p):dict(physical=identity(p),**pin(p.read_bytes())) for p in sourcepaths}
    archive_stamp=identity(OLD/'original.zip')
    assert pin(original_decoder.read_bytes())['git_blob']=='cabc5dcbc1cb7e9837d2700b7c8904bdb17f1164'
    assert pin(common.read_bytes())['git_blob']=='a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2'
    manifest_raw=(OLD/'readback/MANIFEST.json').read_bytes()
    assert pin(manifest_raw)['git_blob']=='e3dacee79405a11a14ac7580feb82e9b21aef29c'
    manifest=json.loads(manifest_raw);members={r['path']:r for r in manifest['members']}
    assert manifest['artifact_id']==16978330555 and manifest['member_count']==2028
    spec=importlib.util.spec_from_file_location('fixed_pure_data_original_decoder',original_decoder)
    decoder=importlib.util.module_from_spec(spec);spec.loader.exec_module(decoder)
    rows={};read_members=[]
    with zipfile.ZipFile(OLD/'original.zip') as z:
        def read(name):
            raw=z.read(name);row=members[name]
            assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
            read_members.append(dict(member=name,**pin(raw)));return raw
        plan=read('chain/cold/source/examples/hia_bootstrap/cold_plans/original-signed.hiacases')
        journal=read('chain/cold/qualification/original-signed/evidence.hiaqj')
        observer=read('chain/cold/qualification/base/native-observer.elf')
        compiler=read('chain/cold/qualification/base/B3.flat')
    assert pin(plan)['git_blob']=='5c79f82c1d1185e93bda1fda9db7379db5c5fc88'
    assert pin(journal)['git_blob']=='dd481ea77999f0898f4cb7c7a7dab6cdcf1adb82'
    nodes=decoder.plan(plan);extract=Extract(nodes);cache=[None]*8192;at=chunks=refs=0
    while at<len(journal):
        assert len(journal)-at>=32
        magic,size,payload,mode=struct.unpack_from('<4Q',journal,at);signature=journal[at:at+8]
        assert 1<=size<=65504
        if signature==b'HIAQAZ03':
            assert payload==8 and mode==3 and len(journal)-at>=40
            prior=decoder.q(journal,at+32);assert prior<at and at-prior>=64
            assert journal[prior:prior+8] in (b'HIAQAZ01',b'HIAQAZ02')
            prior_size=decoder.q(journal,prior+8);prior_payload=decoder.q(journal,prior+16);encoded=32+prior_payload
            assert 32<=prior_payload<=65504 and encoded<=at-prior and prior_size==size
            body=journal[prior:prior+encoded];fp=decoder.fingerprint(body);old=cache[fp&8191]
            assert old is not None and old[:3]==(fp,prior+1,encoded) and old[3]==body
            decoded=old[4];advance=40;refs+=1
        else:
            assert signature in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
            encoded=32+payload;assert encoded<=len(journal)-at
            body=journal[at:at+encoded];decoded=decoder.decode(body)
            if encoded>=64:
                fp=decoder.fingerprint(body);cache[fp&8191]=(fp,at+1,encoded,body,decoded)
            advance=encoded
        assert len(decoded)==size;at+=advance;chunks+=1
        try:extract.feed(decoded)
        except Complete:break
    assert extract.index==300 and extract.outputs[5]==observer and extract.outputs[12]==compiler
    assert len(observer)==1107 and len(compiler)==650214
    outputs={}
    outputs['inputs/observer.elf']=write('inputs/observer.elf',observer)
    outputs['inputs/compiler.flat']=write('inputs/compiler.flat',compiler)
    records=[]
    for index in SELECTED:
        n=nodes[index];prior=nodes[index-1];request=extract.outputs[index-1];golden=extract.outputs[index]
        assert n['op']==5 and n['args']==[6,prior['target'],20,0,0] and prior['op']==4
        assert n['payload']==struct.pack('<QQ',1,5)+b'child'
        assert request[:8]==b'HIAOBS02' and len(request)>=56
        h=struct.unpack_from('<7Q',request)
        image_n,source_n,output_n,work_n,fill,output_fd=h[1:]
        assert image_n==len(compiler) and len(request)==56+image_n+source_n
        assert (output_n,work_n,fill,output_fd)==(1048576,1048576,0,U64)
        assert request[56:56+image_n]==compiler
        source=request[56+image_n:];assert source.startswith(b'hia-asm.')
        rr=struct.unpack_from('<8Q',golden);assert golden[:8]==b'HIAQRR01' and rr[2:]==(0,128,0,0,215,0)
        assert len(golden)==64+sum(rr[k] for k in (1,2,3,4,6))
        receipt=golden[64:192];stdout=golden[192:192+rr[1]];original_request=golden[-215:]
        assert receipt[:8]==b'HIASBR01' and original_request[:8]==b'HIASUB01'
        returned,elapsed=struct.unpack_from('<2Q',stdout,8)
        assert stdout[:8]==b'HIAOBR02' and 0<returned<=output_n and 0<elapsed<20_000_000_000
        assert len(stdout)==24+source_n+output_n+work_n and stdout[24:24+source_n]==source
        outputs[f'inputs/node{index}-request.bin']=write(f'inputs/node{index}-request.bin',request)
        outputs[f'inputs/node{index}-golden-result.bin']=write(f'inputs/node{index}-golden-result.bin',golden)
        records.append(dict(original_node_index=index,original_input_producer_node=index-1,original_image_import_node=5,
            original_compiler_import_node=12,original_node={k:v for k,v in n.items() if k not in ('payload','input')},
            image=pin(observer),request=pin(request),compiler=pin(compiler),source=pin(source),golden_result=pin(golden),
            golden_stdout=pin(stdout),golden_receipt=pin(receipt),original_job_request=pin(original_request),
            frame_words=[str(x) for x in h],return_u64=returned,original_native_elapsed_ns=elapsed,
            stdout_dynamic_field=dict(offset=16,bytes=8,meaning='monotonic elapsed nanoseconds; all other stdout bytes require complete equality'),
            capacity=output_n,workspace_size=work_n,workspace_fill=fill,output_fd=None,shared=0,owned=False,per_target_seconds=20))
    assert extract.outputs[28]==(HERE.parent/'journal-pair/inputs/sample-result.bin').read_bytes()
    outputs['normal_plan.py']=write('normal_plan.py',plan_author.read_bytes())
    outputs['retained_decoder_reader.py']=write('retained_decoder_reader.py',original_decoder.read_bytes())
    outputs['common.py']=write('common.py',common.read_bytes())
    spec=importlib.util.spec_from_file_location('fixed_normal_data_plan',OUT/'normal_plan.py')
    pm=importlib.util.module_from_spec(spec);spec.loader.exec_module(pm)
    p=pm.Plan();image=p.imported('target');request=p.imported('request')
    for _ in range(32):
        result=p.run(image,request,seconds=20,shared=0,owned=False,argv=('child',));p.drop(result)
    p.drop(image,request);finite=p.pack();assert not p.live and len(p.nodes)==67
    fnodes=decoder.plan(finite);assert [n['op'] for n in fnodes].count(5)==32 and set(n['op'] for n in fnodes)=={1,5,11}
    outputs['plan.hiacases']=write('plan.hiacases',finite)
    after={str(p):dict(physical=identity(p),**pin(p.read_bytes())) for p in sourcepaths}
    assert before==after and identity(OLD/'original.zip')==archive_stamp
    report=dict(schema='hepta.uniform-stdout-actual-op5-prepared-inputs.v1',status='ACTUAL_NORMAL_OP5_DATA_PREPARATION_PASS',passed=True,native_calls=0,product_imports=0,
        source_head='1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0',artifact_id=16978330555,run_id=49752910836,
        original_archive=manifest['archive'],original_archive_full_hash_repeated=False,original_archive_physical_unchanged=True,
        full_selected_members_crc_and_pins_equal=True,original_members=read_members,all_first_300_header_and_input_bytes_verified=True,
        selected_original_records=extract.rows,physical_prefix_bytes=at,logical_prefix_bytes=extract.logical,chunks=chunks,backreferences=refs,
        original_imported_images_full_bytes_equal_actual_base=True,source_files_before=before,source_files_after=after,records=records,outputs=outputs,
        nodes=67,repetitions=32,target_execution_operations=32,planned_driver_calls=6,planned_target_calls=192,
        planned_qualification_seconds=180,planned_cleanup_seconds=3,per_target_seconds=20,installed_entry_executed=False,
        full_op5_result_bytes_expected_equal=False,whole_cold_qualified=False,performance_claimed=False,
        limitations='Focused ordinary positive compiler requests from original nodes 28, 78, 299. PID, descriptors, deadlines, receipt elapsed and HIAOBR02 elapsed are protocol observations; each must be validated explicitly, never normalized away wholesale. Other complete stdout bytes must match the original golden. This finite plan is not the full cold phase.',
        seconds=time.monotonic()-start)
    raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();write('PREPARED_INPUTS.json',raw)
    print(json.dumps(dict(status=report['status'],report=pin(raw),files=len(outputs),bytes=sum(r['bytes'] for r in outputs.values()),seconds=report['seconds'],physical_prefix_bytes=at,logical_prefix_bytes=extract.logical,
        nodes=67,planned_native_calls=6,planned_target_calls=192,records=[dict(node=r['original_node_index'],request=r['request'],source=r['source'],returned=r['return_u64'],golden=r['golden_result']) for r in records])))

if __name__=='__main__':main()
