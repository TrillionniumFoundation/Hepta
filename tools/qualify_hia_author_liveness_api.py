"""Explicit local source/installed author liveness qualification, no default."""
import argparse,hashlib,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def run(a):
    sys.path[:0]=[str(a.package_root),str(a.root)]
    from hepta import hia_author_liveness_native as native
    from hepta import hia_author_liveness_frame as frame
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from hepta.hia_program import verify_program
    from tools import generate_hia_selfhost as author
    from tests.test_hia_author_liveness_native import DEAD,CYCLE,TRAP
    from tools.generate_hia_author_liveness import generate
    need(Path(native.__file__).resolve().parent==a.package_root/'hepta','actual requested package origin')
    need(Path(author.__file__).resolve()==a.root/'tools/generate_hia_selfhost.py','exact requested developer author source')
    manifest=a.manifest.read_bytes()
    need(sha(manifest)==a.manifest_sha256,'selected exact manifest bytes')
    frozen=(a.root/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
    need(sha(frozen)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35','original frozen complete author')
    with tempfile.TemporaryDirectory() as d:
        output=Path(d)/'new';generate(a.root,output)
        need((output/'author_liveness_worklist.hepta').read_bytes()==native.SOURCE.read_bytes(),'actual selected package source regenerated')
    raw,names=author.document(compact=False)
    with patch.object(native,'_plan_verified_function',side_effect=AssertionError('ordinary author selected native')):
        original_compact=author.compact_authoring_cfg(raw)
        ordinary,ordinary_names=author.document()
    need(ordinary_names==names and render_assembly(ordinary).encode()==frozen,'ordinary exact default unchanged')
    native_receipts=[]
    no_hosted_closure=AssertionError('selected route recomputed hosted fixed point or BFS')
    with patch.multiple(frame,reference=lambda *a,**k: (_ for _ in ()).throw(no_hosted_closure),
                        workspace_reference=lambda *a,**k: (_ for _ in ()).throw(no_hosted_closure),
                        original_keep=lambda *a,**k: (_ for _ in ()).throw(no_hosted_closure)):
        selected_compact=author.compact_authoring_cfg(raw,liveness_manifest=a.manifest,liveness_manifest_sha256=a.manifest_sha256,_liveness_receipts=native_receipts)
        need(selected_compact==original_compact,'explicit selected exact whole compact Core before fold')
        final,selected_names,selected_receipts=author.document_native_liveness(manifest=a.manifest,manifest_sha256=a.manifest_sha256)
    need(final==ordinary and selected_names==names and render_assembly(final).encode()==frozen,'explicit selected exact full original author')
    need(list(selected_receipts)==native_receipts and len(native_receipts)==126,'actual native all functions each selected full author route')
    need([x['function'] for x in native_receipts]==[f['name'] for f in raw['functions']],'actual native exact author inventory')
    for f,r in zip(raw['functions'],native_receipts,strict=True):
        packet,binding=frame.build(f);n=len(binding);code,expected=frame.reference(packet,32+n+17,(2*n+1)*8+24)
        need(expected is not None and code==32+n and r['frame_sha256']==sha(packet) and r['result_sha256']==sha(expected) and r['workspace_sha256']==sha(frame.workspace_reference(packet,(2*n+1)*8+24)),'separate exact original reference readback of actual selected result and entire workspace')
        need(r['hosted_fixed_point_recomputed'] is False and r['independent_reachability_witness_checked'] is True,'explicit selected proof not hosted closure')
    rows=[]
    for label,source in [('dead',DEAD),('cycle',CYCLE),('trap',TRAP)]:
        program=assemble_program(source);doc=program.as_dict()
        ordinary_small=author.compact_authoring_cfg(doc)
        receipts=[];selected_small=author.compact_authoring_cfg(doc,liveness_manifest=a.manifest,liveness_manifest_sha256=a.manifest_sha256,_liveness_receipts=receipts)
        keep,public=native.plan_author_liveness(program,function='f0',manifest=a.manifest,manifest_sha256=a.manifest_sha256)
        need(selected_small==ordinary_small and public['program_sha256']==program.sha256 and len(receipts)==1,'public pure plan and selected compactor agree')
        need({k:v for k,v in public.items() if k!='program_sha256'}==receipts[0],'actual public verified plan same native result')
        rows.append({'fixture':label,'keep':keep,'receipt':public,'selected_compact_sha256':sha(render_assembly(selected_small).encode())})
    fixture=assemble_program(DEAD).as_dict();negative=[]
    def refuses(label,callback):
        with patch.object(native,'_invoke',side_effect=AssertionError('invalid pin reached native')):
            try:callback()
            except (ValueError,OSError) as e:negative.append({'case':label,'error_type':type(e).__name__,'error':str(e).split(':')[0]})
            else:raise AssertionError(('selected invalid input fell back',label))
    def select(path,digest):
        return author.compact_authoring_cfg(fixture,liveness_manifest=path,liveness_manifest_sha256=digest)
    refuses('wrong-manifest-digest',lambda:select(a.manifest,'0'*64))
    refuses('partial-manifest',lambda:author.compact_authoring_cfg(fixture,liveness_manifest=a.manifest))
    refuses('partial-digest',lambda:author.compact_authoring_cfg(fixture,liveness_manifest_sha256=a.manifest_sha256))
    refuses('missing-selected-manifest',lambda:select(a.manifest.parent/'missing.json',a.manifest_sha256))
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);original=json.loads(manifest);image=(a.manifest.parent/original['image_path']).read_bytes()
        for key,value in [('schema','wrong'),('source_sha256','0'*64),('image_sha256','0'*64),('compiler_sha256','0'*64),('image_path','wrong.bin')]:
            raw=json.dumps({**original,key:value},sort_keys=True).encode();x=p/'manifest.json';x.write_bytes(raw)
            refuses('changed-'+key,lambda:select(x,sha(raw)))
        duplicate=manifest.rstrip().removesuffix(b'}')+b', "schema":"wrong"}';x.write_bytes(duplicate)
        refuses('duplicate-field',lambda:select(x,sha(duplicate)))
        x.write_bytes(manifest)
        refuses('missing-image',lambda:select(x,sha(manifest)))
        (p/original['image_path']).write_bytes(image[:-1]+bytes([image[-1]^1]))
        refuses('wrong-image-bytes',lambda:select(x,sha(manifest)))
        invalid_source=p/'source.hepta';invalid_source.write_bytes(b'wrong')
        with patch.object(native,'SOURCE',invalid_source):refuses('wrong-package-source',lambda:select(a.manifest,a.manifest_sha256))
    a.output.write_text(json.dumps({'status':'SCOPED_EXPLICIT_NATIVE_AUTHOR_LIVENESS_API_PASS','source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','original_frozen_source_sha256':sha(frozen),'package_source_sha256':sha(native.SOURCE.read_bytes()),'manifest_sha256':sha(manifest),'native_image_sha256':native.IMAGE_SHA256,'default_native_calls':0,'default_full_source_equal':True,'selected_full_source_equal':True,'selected_compact_before_fold_equal':True,'selected_hosted_fixed_point_calls':0,'selected_independent_witness_checked':True,'separate_exact_original_reference_calls':len(native_receipts),'actual_selected_native_author_calls':len(native_receipts)+len(selected_receipts),'author_functions':len(native_receipts),'selected_author_receipts':native_receipts,'public_fixtures':rows,'actual_fixture_native_calls':len(rows)*2,'negative':negative,'candidate_matching_cold_qualified':False,'authority':'DENY_ALL'},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','package-root','manifest','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--manifest-sha256',required=True);a=p.parse_args()
    for k in ('root','package_root','manifest','output'):setattr(a,k,getattr(a,k).resolve())
    run(a)
