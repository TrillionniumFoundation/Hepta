"""Source-only prereg candidate: fresh fixed original native decisions -> native typed materialization.
Former hosted graph relay runs only as independent structural/reference check. No fallback.
One closed original compiler graph and exact historical images; no generic loader/target/default.
"""
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from copy import deepcopy
import base64,collections,ctypes,gzip,hashlib,json,struct,sys
W=Path(__file__).resolve().parent;ROOT=W.parent;SOURCE=Path('/tmp/hia-wave41-immutable-byte-author-joint/source')
H=lambda b:hashlib.sha256(b).hexdigest()
CORE_RAW=ROOT/'hia-wave35-independent-native-core-byte-recomposition/ACTUAL-NATIVE-FRAGMENTS-RECOMPOSED-CORE.json.gz'
PRIOR=ROOT/'hia-wave48-native-transform-materialization-capture/ACTUAL-CAPTURE.json.gz'
GRAPH={'input_verified':'d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463','after_liveness':'ee63ea26f2eb62b960a507a83e7f0976e4a07e4762a5399cac5f24dda693f962','after_forwarding':'1ebdd5a1ddc3ec49a7059fa1500b362edf937a8f8dcb02cbe9c73c142219820c','after_fold':'9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'}
SUPPORT='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
SOURCE_PINS={'hepta/hia_author_liveness_native.py':'9bf947d228f4c8165d29e9fdc9369eacb71f8731dea5c68b2ca8f00fb9e23f02','hepta/hia_author_liveness_frame.py':'7d597fdf613bf24ecb30ca87ada432cd046f331ab610ae78799f75ccce3d3458','hepta/hia_author_forwarding_native.py':'06b139934ca4240c8398fbf534197e84939a1644e8e896a25e308145fe236432','hepta/hia_author_forwarding_frame.py':'e28b88acb9dfcc085d1b9e1ebdb7ff59bec266474552b78c1307607985ad894a','hepta/hia_author_constant_fold_native.py':'085f11d5e7a410385c0680fcef8284d39152b20e69121356d2aa17480ec8949b','hepta/hia_author_constant_fold_frame.py':'7ca08085a6ac91be6b3b10bbd97e6473562fe0119fabc5fa9e54f43b5a1d328e','hepta/hia_json_preflight_native.py':'1e7815a10f6e9318240def68b03a53fc01a43ceea410d840b369073475f462e0','hepta/hia_program.py':'67c71705496427272407f63549798963b74ac8d32ec2251e04f146859aa34ddd','tools/generate_hia_selfhost.py':'9454004c21dff109b6022ac55311613dd88a8714f3bb5de8c06307dd548b404a','docs/HIA_SELFHOST_CORE_SUPPORT.json':SUPPORT}
SPEC={
'liveness':('hia-wave50-liveness-materialization-prep','liveness-materialization.hepta','da9377986325e54084d122ddd15ab11171c626e4f9532613fdf2bb8f4e2e3067','4436cad5ac6c7643a83a433d8e452f81efa9b71fdebccc9f5dd3de03d83ec011','45b78cc76c68ada9d81a72540cb980f9d47e46022f2647f360c7595aebf57521',262144,126),
'forward':('hia-wave50-forward-materialization-prep','forward-materialization.hepta','127c57f16c26133283fd46342892e7df94a8b9372d3e31e9b2050ed684492f8a','d148babfde4ed866841c0f665bc18521a64bcb1b53465757b50d824ca9ab3163','fc6138421e3a78726d86db74e3bd330a7c3a8c7b393a07a8f1e6b96ce05f66e2',524288,126),
'fold':('hia-wave49-fold-materialization-prep','fold-materialization.hepta','0a61c2d3999c9fd70aafc30e42e748e827e7750681b0e109962fb1a128212a04','aaa404eed44663dbdab4fc7c84537e9c482ab805d668f1b98a3614a19f94508f','e539b0c280521c0e14d17909e3971068f2ab172e55cde41ae8607d731494b7fb',262144,1520)}
SEM={
'liveness':('d724f80324b60a4492c3724cde1f7ecd7938dad6de7faa407adcd67adc6c7d8c','77109bd417bc4a5f35edb3eeb36de71338a372ce7e1426e2ecff184ab6309ddd'),
'forward':('3e249705d95e7e1c0fb617dc57a89fce1a168f5b6da17063c1ef441fa136f911','cf6ec6d0ee80e5f0cb576538961494a9ceada7578a96da96efdc75ba1fddef5d'),
'fold':('860682152f8314e50b2d6df72f81984a920fbacb982b980c7bfdbac325ff36bc','48fef5fd66feb77550b4c79e9185fefe992c42659ed3fd4fefc644c552b4597d')}
GUARD=bytes(range(32))
def checked_sources():
    for name,digest in SOURCE_PINS.items():assert H((SOURCE/name).read_bytes())==digest,(name,digest)
def pin_artifacts():
    m=json.loads((ROOT/'hia-wave17-author-helper-selections/selection-map.json').read_bytes())['selections'];out={}
    for role,(md,im) in SEM.items():
        r=m[role];manifest=ROOT/'hia-wave17-author-helper-selections'/role/'manifest.json'
        assert Path(r['manifest'])==manifest and r['manifest_sha256']==md and H(manifest.read_bytes())==md and r['image_sha256']==im
        image=Path(r['image_path']);assert image.parent==manifest.parent and H(image.read_bytes())==im
        out[role]=(manifest,md)
    for role,(folder,name,sd,idigest,rd,_,_) in SPEC.items():
        d=ROOT/folder;assert H((d/name).read_bytes())==sd and H((d/'actual-proof/REPORT.json').read_bytes())==rd
        assert H((d/'actual-proof/first.image.bin').read_bytes())==H((d/'actual-proof/second.image.bin').read_bytes())==idigest
    return out
# No prior bytes are ever input to a selected materializer. Prior rows are only
# matched to fresh observed actual semantic invocation bytes after each call.
def main(output):
    checked_sources();pins=pin_artifacts()
    sys.path.insert(0,str(SOURCE));sys.path.insert(0,str(W))
    from hepta.hia_program import verify_program
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from hepta import hia_author_liveness_native as live
    from hepta import hia_author_forwarding_native as forward
    from hepta import hia_author_constant_fold_native as fold
    from hepta.hia_author_liveness_frame import build as live_frame,verify_native_witness,edges
    from tools import generate_hia_selfhost as gen
    import liveness_relay as L,forward_relay as F,fold_relay as C
    raw=gzip.decompress(CORE_RAW.read_bytes());assert H(raw)=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
    initial=verify_program(raw);assert initial.sha256==GRAPH['input_verified']
    z=PRIOR.read_bytes();assert H(z)=='0f6f31e41778d2734960b01334087c0c8238d49a89f11d819a18143cae59cad1';p=gzip.decompress(z);assert H(p)=='1074c404c80a1e7d40a4bf153cf3bd7ad1e0174bbca562d75ee1e969ed4a059f'
    prior=json.loads(p)
    output.mkdir(exist_ok=False);records={r:[]for r in SEM};materials={r:[]for r in SEM};graphs={};objects={};sent=[];counts={}
    def keep(x):
        assert type(x)is bytes;d=H(x)
        if d in objects:assert objects[d]==x
        else:objects[d]=x
        return {'sha256':d,'bytes':len(x)}
    def capture(role,original,frame_index):
        def observed(*args,**kwargs):
            packet=args[frame_index];status,out,work=original(*args,**kwargs)
            assert type(packet)is bytes and type(status)is int and type(out)is bytes and type(work)is bytes
            rec={'ordinal':len(records[role]),'native_return':status,'frame':keep(packet),'full_result_buffer':keep(out),'workspace':keep(work)}
            if 0<status<=len(out):rec['native_result']=keep(out[:status])
            records[role].append(rec)
            return status,out,work
        return observed
    def actual(rec,key):
        row=rec[key];b=objects[row['sha256']];assert len(b)==row['bytes'];return b
    def match_semantic(role,rec,receipt):
        expected=prior['records'][role][rec['ordinal']]
        for key in ('frame','native_result','full_result_buffer','workspace'):
            assert rec[key]==expected[key],(role,rec['ordinal'],key)
        assert rec['native_return']==expected['native_return']
        assert receipt['frame_sha256']==rec['frame']['sha256'] and receipt['result_sha256']==rec['native_result']['sha256'] and receipt['workspace_sha256']==rec['workspace']['sha256']
        rec['function']=receipt['function'];assert rec['function']==expected['function']
        if 'block'in receipt:rec['block']=receipt['block'];assert rec['block']==expected['block']
        if 'native_return'in receipt:assert receipt['native_return']==rec['native_return']
    def verified(doc,key):
        x=verify_program(doc);assert x.structured_bytes is None and x.sha256==GRAPH[key]
        graphs[key]=keep(x.canonical_bytes);return x
    class Leaf:
        def __init__(self,role):
            self.role=role;folder,name,sd,idigest,rd,self.bound,self.count=SPEC[role];self.image=(ROOT/folder/'actual-proof/first.image.bin').read_bytes();assert H(self.image)==idigest
            self.native=NativeHiaJsonImage(self.image,idigest)
        def __enter__(self):self.rx();return self
        def __exit__(self,*a):self.native._mapping.close()
        def rx(self):
            n=self.native;assert ctypes.string_at(n._image_address,n._image_size)==self.image
            found=[]
            for line in Path('/proc/self/maps').read_text().splitlines():
                lo,hi=(int(v,16)for v in line.split()[0].split('-'))
                if lo<=n._image_address and n._image_address+n._image_size<=hi:found.append(line.split()[1])
            assert len(found)==1 and found[0].startswith('r-x')
        def call(self,packet,label):
            i=len(materials[self.role]);assert i<self.count and len(packet)<=self.bound
            # Fixed original leaf upper bound independent of expected result size.
            cap=262144;wc=(0,32,4096)[i%3];ofill=(0xa5,0x5a)[i%2];wfill=(0x6b,0x94)[i%2]
            init=(packet,bytes([ofill])*cap,bytes([wfill])*wc);buf=[ctypes.create_string_buffer(GUARD+x+GUARD)for x in init];addr=[ctypes.addressof(x)+len(GUARD)for x in buf]
            self.rx();status=int(self.native._entry(addr[0],len(packet),addr[1],cap,addr[2],wc));self.rx()
            rawbuf=[bytes(x.raw[:-1])for x in buf];src,out,work=(x[32:-32]for x in rawbuf);guards=all(x[:32]==GUARD and x[-32:]==GUARD for x in rawbuf)
            rec={'ordinal':i,'label':label,'packet':keep(packet),'actual_status':status,'output_capacity':cap,'workspace_capacity':wc,'output_fill':ofill,'workspace_fill':wfill,'full_output_sha256':H(out),'workspace_sha256':H(work),'guards_exact':guards,'input_unchanged':src==packet,'workspace_unchanged':work==init[2]}
            materials[self.role].append(rec)
            if not (guards and src==packet and work==init[2] and 0<status<=cap and out[status:]==init[1][status:]):
                rec.update(actual_full_output=keep(out),actual_input=keep(src),actual_workspace=keep(work),actual_guarded_buffers=[keep(x)for x in rawbuf],refusal_no_write=(status in (0xffffffff,0xfffffffe) and out==init[1]));raise ValueError('native materialization refusal or geometry failure: '+self.role)
            rec['actual_result']=keep(out[:status]);rec['output_tail_exact']=True
            return out[:status]
    def forbid(*a,**k):sent.append('hosted optimizer fallback');raise AssertionError(sent[-1])
    def kwargs(role):return {'manifest':pins[role][0],'manifest_sha256':pins[role][1]}
    def dump(name,report=None):
        x={'schema':'hepta.hia.closed-original-live-native-transform-materialization.v1','semantic_records':records,'materialization_records':materials,'graphs':graphs,'counts':counts,'actual_byte_objects':{k:{'bytes':len(v),'base64':base64.b64encode(v).decode()}for k,v in objects.items()},'hosted_optimizer_fallback_calls':sent}
        if report:x['report']=report
        b=json.dumps(x,sort_keys=True,separators=(',',':')).encode();(output/name).write_bytes(gzip.compress(b,mtime=0));return H(b)
    try:
        verified(initial.as_dict(),'input_verified');selected=initial.as_dict();original_liveness=deepcopy(selected);liveness_receipts=[];tot=[0,0,0]
        with ExitStack()as stack,patch.multiple(gen,compact_authoring_cfg=forbid,fold_authoring_constants=forbid):
            ll=stack.enter_context(Leaf('liveness'));ff=stack.enter_context(Leaf('forward'));cc=stack.enter_context(Leaf('fold'))
            # Entire original verified input/unchanged native liveness witness,
            # separate old keep-filter reference. Native materializer alone
            # selects new parameter/edge records.
            with patch.object(live,'_invoke',capture('liveness',live._invoke,1)):
                for i,fn in enumerate(selected['functions']):
                    old=original_liveness['functions'][i];assert fn==old
                    keep_reference,receipt=live._plan_verified_function(fn,**kwargs('liveness'));liveness_receipts.append(receipt)
                    observed=records['liveness'][-1];match_semantic('liveness',observed,receipt)
                    fr=actual(observed,'frame');mask=actual(observed,'native_result');work=actual(observed,'workspace')
                    assert live_frame(fn)[0]==fr and verify_native_witness(fr,mask,work)
                    # Reference computation only; never supplies selected bytes.
                    for b in old['blocks']:
                        for edge in edges(b):edge['args']=[edge['args'][j]for j in keep_reference[edge['target']]]
                        b['params']=[b['params'][j]for j in keep_reference[b['id']]]
                    packet=L.actual_packet(fn,fr,mask);result=ll.call(packet,fn['name']);n=L.apply_native(fn,result)
                    tot=[a+b for a,b in zip(tot,n)]
                    assert fn==old
            assert tot==[8087,9843,3391];counts['liveness']=tot
            lv=verified(selected,'after_liveness');assert verify_program(original_liveness).canonical_bytes==lv.canonical_bytes
            # Existing original selected forwarding API runs completely on
            # fresh native-materialized, full-verified liveness graph. Its
            # hosted apply is independent structural/reference validation only.
            selected=lv.as_dict();forward_reference_input=deepcopy(selected)
            with patch.object(forward,'_invoke',capture('forward',forward._invoke,2)):
                forward_reference,forward_receipt=forward.forward_authoring_cfg_native(forward_reference_input,**kwargs('forward'))
            assert len(forward_receipt['functions'])==len(records['forward'])==126
            for i,(fn,rec,receipt)in enumerate(zip(selected['functions'],records['forward'],forward_receipt['functions'],strict=True)):
                match_semantic('forward',rec,receipt);assert fn['name']==rec['function'];packet=F.packet(fn,actual(rec,'frame'),actual(rec,'native_result'));result=ff.call(packet,fn['name']);new=F.decode(result,fn,int(fn['name'][1:])+1)
                assert new==forward_reference['functions'][i];selected['functions'][i]=new
            fv=verified(selected,'after_forwarding');assert verify_program(forward_reference).canonical_bytes==fv.canonical_bytes
            counts['forward']={'blocks':sum(len(f['blocks'])for f in selected['functions']),'edges':sum(len(edges(b))for f in selected['functions']for b in f['blocks'])};assert counts['forward']=={'blocks':1520,'edges':1796}
            # Existing full original fold semantics/structural apply reference
            # from native-materialized forwarding graph, then selected graph
            # materialization exclusively from fresh decisions.
            selected=fv.as_dict();fold_reference_input=deepcopy(selected)
            with patch.object(fold,'_invoke',capture('fold',fold._invoke,2)):
                fold_reference,fold_receipt=fold.fold_authoring_constants_native(fold_reference_input,**kwargs('fold'))
            assert len(fold_receipt['blocks'])==len(records['fold'])==1520
            ordinal=0;action_counts=collections.Counter()
            for fi,f in enumerate(selected['functions']):
                for bi,b in enumerate(f['blocks']):
                    rec=records['fold'][ordinal];receipt=fold_receipt['blocks'][ordinal];match_semantic('fold',rec,receipt);assert (f['name'],b['id'])==(rec['function'],rec['block'])
                    fr=actual(rec,'frame');nr=actual(rec,'native_result');packet=C.packet(f['name'],b,fr,nr);result=cc.call(packet,f['name']+'/'+b['id']);new=C.decode(result,b,int(f['name'][1:])+1,int(b['id'][1:])+1)
                    assert new==fold_reference['functions'][fi]['blocks'][bi];f['blocks'][bi]=new
                    for i in range(len(b['ops'])):
                        a,v=struct.unpack_from('<2Q',nr,32+16*i);assert a in (0,1,3);action_counts[a]+=1
                    ordinal+=1
            assert ordinal==1520 and action_counts=={0:4568,1:3489,3:170};counts['fold']=dict(action_counts)
            final=verified(selected,'after_fold');assert verify_program(fold_reference).canonical_bytes==final.canonical_bytes
            for leaf in (ll,ff,cc):leaf.rx()
        assert not sent and [len(records[k])for k in SEM]==[126,126,1520] and [len(materials[k])for k in SEM]==[126,126,1520]
        checked_sources();assert pin_artifacts()==pins
        (output/'ACTUAL-FINAL-CORE.json.gz').write_bytes(gzip.compress(final.canonical_bytes,mtime=0))
        report={'status':'PASS_LIVE_ACTUAL_NATIVE_TYPED_GRAPH_MATERIALIZATION','actual_semantic_invocations':{k:len(v)for k,v in records.items()},'actual_materializer_invocations':{k:len(v)for k,v in materials.items()},'source_support_sha256':SUPPORT,'actual_graphs':graphs,'counts':counts,'all_original_fresh_actual_receipts_exact_prior':True,'all_original_witness_and_structural_checks_retained':True,'original_full_verifier_before_after_each_stage':True,'hosted_graph_relay_independent_reference_only':True,'selected_records_actual_native_only':True,'native_formatting_included':False,'no_prior_packet_or_output_replay':True,'default_changed':False,'matching_current_cold':False,'runtime_execution':False}
        report['capture_raw_sha256']=dump('ACTUAL-LIVE-CAPTURE.json.gz',report)
        (output/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
    except BaseException:
        dump('PARTIAL-LIVE-CAPTURE.json.gz');raise
if __name__=='__main__':
    assert len(sys.argv)==2;main(Path(sys.argv[1]))
