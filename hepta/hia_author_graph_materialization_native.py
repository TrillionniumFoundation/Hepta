"""Private explicit closed original compiler graph materialization.

Fresh original semantic native decisions and original witnesses/structural
checks. Three fixed compiler-only native typed record materializers; the host
only binds returned numeric records to the original graph, and the former
original graph relay is an independent comparison. No historical checkout/
corpus/expected-output bytes, target/runtime selector, generic loader or
default route. Old public semantic API signatures remain unchanged.
"""
from pathlib import Path
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import collections,ctypes,json,struct
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_program import verify_program
from .hia_author_liveness_frame import build as live_frame,edges
from . import hia_author_liveness_native as live
from . import hia_author_forwarding_native as forward
from . import hia_author_constant_fold_native as fold
from . import hia_author_liveness_materialization_frame as L
from . import hia_author_forwarding_materialization_frame as F
from . import hia_author_fold_materialization_frame as C
HERE=Path(__file__).resolve().parent
H=lambda b:sha256(b).hexdigest()
GRAPH={'input_verified':'d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463','after_liveness':'ee63ea26f2eb62b960a507a83e7f0976e4a07e4762a5399cac5f24dda693f962','after_forwarding':'1ebdd5a1ddc3ec49a7059fa1500b362edf937a8f8dcb02cbe9c73c142219820c','after_fold':'9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'}
_SPECS={'fmr': {'compiler_sha256': 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96', 'core_sha256': 'e09de429c0ea598177a3fbd73364b2a8c537515ce5bd86893c8f15d896586cd2', 'count': 1520, 'historical_cold_sha256': '17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f', 'historical_leaf_report_sha256': 'e539b0c280521c0e14d17909e3971068f2ab172e55cde41ae8607d731494b7fb', 'historical_pr': 2271, 'image_bytes': 62762, 'image_path': 'native-author-fold-materialization.image.bin', 'image_sha256': 'aaa404eed44663dbdab4fc7c84537e9c482ab805d668f1b98a3614a19f94508f', 'manifest_sha256': 'e8bd839f2e6d5b16f282c7d239f1c83d7d3163c7239aced4e8753ca2419564a4', 'matching_current_cold': False, 'min_packet': 168, 'packet_bound': 262144, 'schema': 'hepta.hia.author-fold-materialization-native.v1', 'source_file': 'hia_author_fold_materialization.hepta', 'source_sha256': '0a61c2d3999c9fd70aafc30e42e748e827e7750681b0e109962fb1a128212a04', 'wire_magic': 'HIAFMR01'}, 'fwm': {'compiler_sha256': 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96', 'core_sha256': '3a104f883c83e6f75d77378bfc32f89512ec3634b26aac0696afb1322ad048e9', 'count': 126, 'historical_cold_sha256': '17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f', 'historical_leaf_report_sha256': 'fc6138421e3a78726d86db74e3bd330a7c3a8c7b393a07a8f1e6b96ce05f66e2', 'historical_pr': 2273, 'image_bytes': 67778, 'image_path': 'native-author-forwarding-materialization.image.bin', 'image_sha256': 'd148babfde4ed866841c0f665bc18521a64bcb1b53465757b50d824ca9ab3163', 'manifest_sha256': 'fbacc8a028821e12d3e0818722a558ce917b3df7b961aeb5abd60af7eeeb4b56', 'matching_current_cold': False, 'min_packet': 240, 'packet_bound': 524288, 'schema': 'hepta.hia.author-forwarding-materialization-native.v1', 'source_file': 'hia_author_forwarding_materialization.hepta', 'source_sha256': '127c57f16c26133283fd46342892e7df94a8b9372d3e31e9b2050ed684492f8a', 'wire_magic': 'HIAFWM01'}, 'lmr': {'compiler_sha256': 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96', 'core_sha256': 'ffc45686872cf8eb608407c4a6d3fd00e322fe0b28bf9fc66cb37722d31c4ba7', 'count': 126, 'historical_cold_sha256': '17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f', 'historical_leaf_report_sha256': '45b78cc76c68ada9d81a72540cb980f9d47e46022f2647f360c7595aebf57521', 'historical_pr': 2272, 'image_bytes': 64143, 'image_path': 'native-author-liveness-materialization.image.bin', 'image_sha256': '4436cad5ac6c7643a83a433d8e452f81efa9b71fdebccc9f5dd3de03d83ec011', 'manifest_sha256': 'fb0f435f671f32dff995d9bf6973bc80a4c83242c67fac7895fbc5583931ed4f', 'matching_current_cold': False, 'min_packet': 184, 'packet_bound': 262144, 'schema': 'hepta.hia.author-liveness-materialization-native.v1', 'source_file': 'hia_author_liveness_materialization.hepta', 'source_sha256': 'da9377986325e54084d122ddd15ab11171c626e4f9532613fdf2bb8f4e2e3067', 'wire_magic': 'HIALMR01'}}
GUARD=bytes(range(32))
def need(ok,msg):
    if not ok:raise ValueError('closed original graph materialization: '+msg)
def _admit_fixed_leaf(role,manifest,manifest_sha256):
    spec=_SPECS[role]
    need(type(manifest_sha256)is str and manifest_sha256==spec['manifest_sha256'],'exact fixed materialization manifest digest required')
    path=Path(manifest);raw=regular_bytes(path,4096);need(H(raw)==manifest_sha256,'fixed materialization manifest bytes differ')
    expected={k:spec[k]for k in ('schema','source_sha256','image_path','image_sha256','compiler_sha256','historical_cold_sha256','historical_leaf_report_sha256','matching_current_cold')}
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    need(type(value)is dict and value==expected and value['matching_current_cold'] is False,'fixed historical materialization tuple differs')
    need(H(regular_bytes(HERE/spec['source_file'],1<<20))==spec['source_sha256'],'fixed packaged materializer source bytes')
    image=regular_bytes(path.parent/spec['image_path'],1<<20)
    need(len(image)==spec['image_bytes'] and H(image)==spec['image_sha256'],'fixed historical materializer image bytes')
    return raw,image
def _admit_graph_materializer_set(*,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256):
    return {r:_admit_fixed_leaf(r,m,h)for r,m,h in (('lmr',lmr_manifest,lmr_manifest_sha256),('fwm',fwm_manifest,fwm_manifest_sha256),('fmr',fmr_manifest,fmr_manifest_sha256))}
class _Leaf:
    def __init__(self,role,manifest,manifest_sha256,admitted):
        self.role=role;self.s=_SPECS[role];self.manifest=manifest;self.manifest_sha256=manifest_sha256;self.admitted=admitted;self.rows=[]
    def __enter__(self):
        need(_admit_fixed_leaf(self.role,self.manifest,self.manifest_sha256)==self.admitted,'materializer pin changed before mapping')
        self.image=self.admitted[1];self.native=NativeHiaJsonImage(self.image,self.s['image_sha256'])
        try:self.native._bind_manifest_source(self.s['source_sha256']);self.native.admitted_manifest_sha256=H(self.admitted[0]);self._rx()
        except BaseException:self.native._mapping.close();raise
        return self
    def __exit__(self,kind,error,tb):
        try:
            if kind is None:
                self._rx();need(_admit_fixed_leaf(self.role,self.manifest,self.manifest_sha256)==self.admitted,'fixed materializer pin changed')
        finally:self.native._mapping.close()
    def _rx(self):
        need(ctypes.string_at(self.native._image_address,self.native._image_size)==self.image,'fixed materializer loaded bytes differ')
        found=[]
        for line in Path('/proc/self/maps').read_text().splitlines():
            lo,hi=(int(v,16)for v in line.split()[0].split('-'))
            if lo<=self.native._image_address and self.native._image_address+self.native._image_size<=hi:found.append(line.split()[1])
        need(len(found)==1 and found[0].startswith('r-x'),'fixed materializer RX image')
    def _produce(self,p,label):
        i=len(self.rows);need(type(p)is bytes and self.s['min_packet']<=len(p)<=self.s['packet_bound'] and p[:8]==self.s['wire_magic'].encode('ascii') and i<self.s['count'],'fixed original typed graph packet shape')
        cap=262144;work=(0,32,4096)[i%3];ofill=(0xa5,0x5a)[i%2];wfill=(0x6b,0x94)[i%2]
        init=(p,bytes([ofill])*cap,bytes([wfill])*work);buf=[ctypes.create_string_buffer(GUARD+x+GUARD)for x in init];addr=[ctypes.addressof(x)+32 for x in buf]
        self._rx();status=int(self.native._entry(addr[0],len(p),addr[1],cap,addr[2],work));self._rx()
        actual=[bytes(x.raw[:-1])for x in buf];need(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'materializer outer guard changed')
        src,out,w=(x[32:-32]for x in actual);need(src==p and w==init[2],'materializer immutable input/workspace changed')
        if status in (0xffffffff,0xfffffffe):
            need(out==init[1],'materializer nontransactional refusal');raise ValueError('closed original native graph materializer refusal')
        need(0<status<=cap and out[status:]==init[1][status:],'materializer output extent/tail differs')
        result=out[:status];self.rows.append({'ordinal':i,'label':label,'packet_sha256':H(src),'packet_bytes':len(src),'actual_status':status,'actual_result_sha256':H(result),'actual_result_bytes':len(result),'full_output_sha256':H(out),'workspace_sha256':H(w),'output_capacity':cap,'workspace_capacity':work,'output_fill':ofill,'workspace_fill':wfill,'guards_exact':True,'input_unchanged':True,'workspace_unchanged':True,'output_tail_exact':True})
        return result
def _materialize_closed_original_graph(document,*,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256):
    """New private explicit developer route for only the original closed verified compiler graph.
    Returns selected folded graph, three old-format semantic receipts, separate
    actual graph materialization receipt. No externally supplied callback,
    packet, target, image selector beyond the six exact original/leaf manifests.
    """
    need(__debug__,'active verified private decoder checks required')
    checked=verify_program(document);need(checked.structured_bytes is None and checked.sha256==GRAPH['input_verified'],'original closed verified input only')
    selected=checked.as_dict();need(selected['schema']=='hepta.hia.program.v9' and selected['module']=='selfhost' and len(selected['functions'])==126,'original closed graph inventory')
    sem_pins={'liveness':(liveness_manifest,liveness_manifest_sha256),'forward':(forward_manifest,forward_manifest_sha256),'fold':(fold_manifest,fold_manifest_sha256)}
    sem_modules={'liveness':live,'forward':forward,'fold':fold}
    sem_admitted={k:sem_modules[k]._admit(*v)for k,v in sem_pins.items()}
    material_pins={'lmr':(lmr_manifest,lmr_manifest_sha256),'fwm':(fwm_manifest,fwm_manifest_sha256),'fmr':(fmr_manifest,fmr_manifest_sha256)}
    admitted=_admit_graph_materializer_set(lmr_manifest=lmr_manifest,lmr_manifest_sha256=lmr_manifest_sha256,fwm_manifest=fwm_manifest,fwm_manifest_sha256=fwm_manifest_sha256,fmr_manifest=fmr_manifest,fmr_manifest_sha256=fmr_manifest_sha256)
    observed={k:[]for k in sem_pins};semantic_rows={k:[]for k in sem_pins};graph_hashes={'input_verified':{'sha256':checked.sha256,'bytes':len(checked.canonical_bytes)}}
    def observer(role):
        # Internal closure only; original API invokes after all existing local
        # guard/geometry/witness/structural apply checks. No patching globals.
        def record(frame,result,full_output,workspace,receipt):
            need(all(type(x)is bytes for x in (frame,result,full_output,workspace)) and full_output[:len(result)]==result,'actual original immutable invocation bytes')
            need(receipt['frame_sha256']==H(frame) and receipt['result_sha256']==H(result) and receipt['workspace_sha256']==H(workspace),'actual original semantic receipt binding')
            row={'ordinal':len(observed[role]),'function':receipt['function'],'native_return':len(result),'frame':{'sha256':H(frame),'bytes':len(frame)},'native_result':{'sha256':H(result),'bytes':len(result)},'full_result_buffer':{'sha256':H(full_output),'bytes':len(full_output)},'workspace':{'sha256':H(workspace),'bytes':len(workspace)}}
            if 'block'in receipt:row['block']=receipt['block']
            if 'native_return'in receipt:need(receipt['native_return']==len(result),'original return differs')
            observed[role].append((frame,result,workspace));semantic_rows[role].append(row)
        return record
    def verified(doc,key):
        v=verify_program(doc);need(v.structured_bytes is None and v.sha256==GRAPH[key],'original verified stage identity '+key);graph_hashes[key]={'sha256':v.sha256,'bytes':len(v.canonical_bytes)};return v
    def kwargs(role):
        m,h=sem_pins[role];return {'manifest':m,'manifest_sha256':h}
    with ExitStack()as stack:
        leaves={r:stack.enter_context(_Leaf(r,*material_pins[r],admitted[r]))for r in ('lmr','fwm','fmr')}
        ll,ff,cc=(leaves[r]for r in ('lmr','fwm','fmr'))
        original_liveness=deepcopy(selected);lr=[];tot=[0,0,0];observe_live=observer('liveness')
        for i,fn in enumerate(selected['functions']):
            old=original_liveness['functions'][i];need(fn==old,'independent original liveness reference input differs')
            keep_reference,receipt=live._plan_verified_function(fn,**kwargs('liveness'),_observe=observe_live);lr.append(receipt)
            need(len(observed['liveness'])==i+1 and semantic_rows['liveness'][-1]['function']==fn['name'],'actual original liveness call inventory')
            frame,mask,workspace=observed['liveness'][i]
            need(live_frame(fn)[0]==frame and receipt['independent_reachability_witness_checked'] is True,'original checked liveness witness/neutral binding')
            for b in old['blocks']:
                for edge in edges(b):edge['args']=[edge['args'][j]for j in keep_reference[edge['target']]]
                b['params']=[b['params'][j]for j in keep_reference[b['id']]]
            output=ll._produce(L.actual_packet(fn,frame,mask),fn['name']);counts=L.apply_native(fn,output);tot=[a+b for a,b in zip(tot,counts)]
            need(fn==old,'native-selected liveness graph differs from independent reference')
        need(tot==[8087,9843,3391],'original liveness graph counts');lv=verified(selected,'after_liveness');need(verify_program(original_liveness).canonical_bytes==lv.canonical_bytes,'original liveness reference full verifier')
        selected=lv.as_dict();forward_reference,fr=forward._forward_authoring_cfg_native(deepcopy(selected),**kwargs('forward'),_observe=observer('forward'))
        need(len(fr['functions'])==len(observed['forward'])==126,'original forward call roster')
        for i,(fn,(frame,result,work),receipt)in enumerate(zip(selected['functions'],observed['forward'],fr['functions'],strict=True)):
            need(fn['name']==semantic_rows['forward'][i]['function']==receipt['function'],'original forward function identity')
            output=ff._produce(F.packet(fn,frame,result),fn['name']);new=F.decode(output,fn,int(fn['name'][1:])+1)
            need(new==forward_reference['functions'][i],'native-selected forwarding graph differs from independent reference');selected['functions'][i]=new
        fv=verified(selected,'after_forwarding');need(verify_program(forward_reference).canonical_bytes==fv.canonical_bytes,'original forwarding reference full verifier')
        fc={'blocks':sum(len(f['blocks'])for f in selected['functions']),'edges':sum(len(edges(b))for f in selected['functions']for b in f['blocks'])};need(fc=={'blocks':1520,'edges':1796},'original forwarding graph counts')
        selected=fv.as_dict();fold_reference,cr=fold._fold_authoring_constants_native(deepcopy(selected),**kwargs('fold'),_observe=observer('fold'))
        need(len(cr['blocks'])==len(observed['fold'])==1520,'original fold call roster');ordinal=0;actions=collections.Counter()
        for fi,f in enumerate(selected['functions']):
            for bi,b in enumerate(f['blocks']):
                frame,result,work=observed['fold'][ordinal];receipt=cr['blocks'][ordinal];row=semantic_rows['fold'][ordinal]
                need((f['name'],b['id'])==(receipt['function'],receipt['block'])==(row['function'],row['block']),'original fold block identity')
                output=cc._produce(C.packet(f['name'],b,frame,result),f['name']+'/'+b['id']);new=C.decode(output,b,int(f['name'][1:])+1,int(b['id'][1:])+1)
                need(new==fold_reference['functions'][fi]['blocks'][bi],'native-selected fold graph differs from independent reference')
                for i in range(len(b['ops'])):
                    action,_=struct.unpack_from('<2Q',result,32+16*i);need(action in (0,1,3),'original closed identity-only fold action');actions[action]+=1
                f['blocks'][bi]=new;ordinal+=1
        need(ordinal==1520 and actions=={0:4568,1:3489,3:170},'original fold counts')
        final=verified(selected,'after_fold');need(verify_program(fold_reference).canonical_bytes==final.canonical_bytes,'original independent fold full verifier')
        need([len(leaves[k].rows)for k in ('lmr','fwm','fmr')]==[126,126,1520],'actual fixed materializer call roster')
        graph_receipt={'schema':'hepta.hia.closed-original-typed-graph-materialization-native.v1','actual_graphs':graph_hashes,'actual_semantic_rows':semantic_rows,'actual_materializer_rows':{k:v.rows for k,v in leaves.items()},'actual_materializer_identity':{k:{'manifest_sha256':H(v.admitted[0]),'image_sha256':H(v.image),'source_sha256':v.s['source_sha256']}for k,v in leaves.items()},'counts':{'liveness':tot,'forward':fc,'fold':dict(actions)},'original_full_verifier_before_after_each_stage':True,'original_native_witness_and_structural_checks_retained':True,'hosted_graph_relay_independent_reference_only':True,'selected_records_actual_native_only':True,'prior_corpus_or_expected_output_replayed':False,'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
    need({k:sem_modules[k]._admit(*v)for k,v in sem_pins.items()}==sem_admitted,'original semantic admission changed')
    return selected,tuple(lr),fr,cr,graph_receipt
