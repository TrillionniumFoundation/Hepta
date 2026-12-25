"""Detached historical fixed pure compiler format controls; never selected output input."""
from pathlib import Path
import ctypes,gzip,hashlib,json,struct
H=lambda b:hashlib.sha256(b).hexdigest()
GUARD=bytes(range(32))
PINNED={
'fbt':('hia-wave43-postfold-final-fragment-prep','CORPUS.json.gz','54fbaacf843be4f0d4c53128aed36236f4a9d1bc8b6ea2d9ee46cb45f45d8469','e310440fc47dcee1c3616e8ebf139014fd31958846740c7448be98f1d4cb57ea',5,68),
'fop':('hia-wave44-postfold-final-operation-prep','CORPUS.json.gz','7166d43624c86512547541ecd5fd3467e5b2687094e15ec026cab4b849eec4bd','d1788266f1e9950dc5e0dd3b9f236c201a392e22314e6b686d2748929f4ad742',22,99),
'fen':('hia-wave44-postfold-envelope-fragment-prep','ENVELOPE-CORPUS.json.gz','c3d70747d7504cc3f8d8e7e68454c436eecd062708b0727aa621e03d9b4e6d2b','4e47e5ad8e645eff1a47ef12a321d97a053f34d78a6315830a471bc1ace5a202',13,100)}
def actual_controls(proof_root,final_pairs):
    """Exact historical synthetic corpus checked only after actual selected bytes."""
    from hepta import hia_author_final_bytes_native as owner
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    controls=[]
    for k,(directory,filename,gzipsha,rawsha,np,nr) in PINNED.items():
        z=(Path(proof_root)/directory/filename).read_bytes();assert H(z)==gzipsha
        raw=gzip.decompress(z);assert H(raw)==rawsha
        doc=json.loads(raw);positives=doc['format_boundaries'] if k=='fen' else [x for x in doc['rows'] if x['kind']=='format-boundary']
        assert len(positives)==np and len(doc['controls'])==nr
        manifest,ms=final_pairs[k]
        admitted=owner._admit_fixed_leaf(k,manifest,ms);image=admitted[1];sha=H(image)
        native=NativeHiaJsonImage(image,sha)
        try:
            native._bind_manifest_source(owner._SPECS[k]['source_sha256']);native.admitted_manifest_sha256=H(admitted[0])
            def call(p,cap,work,ofill,wfill):
                assert type(p) is bytes and len(p)<=owner._SPECS[k]['packet_bound']+8 and 0<=cap<=4097 and 0<=work<=4097
                init=(p,bytes([ofill])*cap,bytes([wfill])*work)
                buf=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addr=[ctypes.addressof(x)+32 for x in buf]
                assert ctypes.string_at(native._image_address,native._image_size)==image
                rc=int(native._entry(addr[0],len(p),addr[1],cap,addr[2],work))
                assert ctypes.string_at(native._image_address,native._image_size)==image
                actual=[bytes(x.raw[:-1]) for x in buf];assert all(x[:32]==GUARD and x[-32:]==GUARD for x in actual)
                src,out,w=(x[32:-32] for x in actual);assert src==p and w==init[2]
                if rc in (0xffffffff,0xfffffffe):assert out==init[1];b=b''
                else:assert 0<rc<=cap and out[rc:]==init[1][rc:];b=out[:rc]
                return {'packet_hex':src.hex(),'packet_sha256':H(src),'actual_status':rc,'actual_output_hex':b.hex(),'actual_output_sha256':H(b),'actual_output_bytes':len(b),'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(w),'output_capacity':cap,'workspace_capacity':work,'output_fill':ofill,'workspace_fill':wfill,'all_guards_input_workspace_tail_exact':True},b
            for i,c in enumerate(positives):
                p=bytes.fromhex(c['packet_hex']);assert H(p)==c['packet_sha256']
                rec,b=call(p,4096,(0,32,4096)[i%3],0xa5,0x6b)
                assert rec['actual_status']==len(b)==c['expected_bytes'] and H(b)==c['expected_sha256'] and b==bytes.fromhex(c['expected_hex'])
                rec.update(role=k,label=c['label'],kind='format-boundary');controls.append(rec)
            for c in doc['controls']:
                p=bytes.fromhex(c['packet_hex']);assert H(p)==c['packet_sha256']
                rec,b=call(p,c['output_capacity'],c['workspace_capacity'],0xa5,0x6b)
                assert rec['actual_status']==c['expected_status'] and b==b'' and c['expected_untouched'] is True
                rec.update(role=k,label=c['label'],kind='refusal');controls.append(rec)
            assert owner._admit_fixed_leaf(k,manifest,ms)==admitted
        finally:native._mapping.close()
    assert len(controls)==307 and sum(x['kind']=='format-boundary' for x in controls)==40
    return controls
