"""Bind the decoded failing comparison to original F27 and actual D27 bytes."""
from pathlib import Path
import hashlib
import json
import zipfile
from read_original_journals import pin,read_plan,read_journal,OUT,ROOT


def main():
    source_root=ROOT.parent/'d27-original-derivation-v1'
    frozen=json.loads((source_root/'frozen-source-tree.json').read_bytes())
    assert frozen['sha']=='54b331580154dbe37902e4cba9ac246a026d9b46' and not frozen['truncated']
    inventory={r['path']:r for r in frozen['tree'] if r['type']=='blob'}
    with zipfile.ZipFile('/tmp/hia-d27-original-derivation-a0c846c577cc-v1/evidence.zip') as z:
        metadata=z.read('preparation/development-plans/examples/hia_bootstrap/cold_build_plans/build-plan.json')
    plan_meta=json.loads(metadata)
    assert len(plan_meta['bootstrap'])==7
    publications={}
    import_checks=[]
    for stage,name in enumerate(('00-semantic-roots.json','01-orchestration.json')):
        raw,plan=read_plan(name)
        decoded=(OUT/f's{stage}.decoded.bin').read_bytes()
        records,unused=read_journal(decoded,plan)
        bindings={r['alias']:r for r in plan_meta['stages'][stage]['bindings']}
        live={}
        for row in records:
            if row['op']==1:
                alias=row['data'].decode('ascii');bind=bindings[alias]
                if bind['kind']==0:
                    name_=plan_meta['bootstrap'][bind['index']]
                    assert isinstance(name_,str)
                    path='native/bootstrap/linux-x86_64/bin/'+name_
                    expected=inventory[path]
                    assert pin(row['result'])['git_blob']==expected['sha'] and len(row['result'])==expected['size']
                elif bind['kind']==1:
                    path=bind['source'];expected=inventory[path]
                    assert pin(row['result'])['git_blob']==expected['sha'] and len(row['result'])==expected['size']
                else:
                    assert bind['kind']==2
                    path=plan_meta['publications'][bind['index']]['name']
                    assert row['result']==publications[path]
                import_checks.append({'stage':stage,'ordinal':row['ordinal'],'alias':alias,'kind':bind['kind'],'bound_path':path,'actual':pin(row['result'])})
            if row['op']==12:
                assert len(row['args'])==1
                name_=row['data'].decode('ascii');assert name_ not in publications
                publications[name_]=live[row['args'][0]]['result']
            if row['id']:live[row['id']]=row
            if row['op']==11:
                for ident in row['args']:del live[ident]
        if stage==1:
            pending=plan[len(records)]
            assert len(records)==211 and pending['op']==6 and pending['args']==[21,9,0]
            actual=live[21]['result'];old=live[9]['result']
            assert actual!=old and len(actual)==363045 and len(old)==334491
            assert live[9]['data']==b'bootstrap-4'
            assert actual==Path('/tmp/hia-d27-original-derivation-a0c846c577cc-v1/decoded/native/bootstrap/linux-x86_64/bin/hia-cold-qualification-driver').read_bytes()
            assert pin(actual)['git_blob']=='54e16c53556688790e41de05c42c140879dd7f85'
    cause={'schema':'hepta.f27.original-cold-whole-driver-mismatch.v1','native_executed':False,
           'source_head':'1d17ce8134866bf737cbdb595f7779a735153e21','source_tree':frozen['sha'],
           'derived_head':'631af998eeee403f6cb0e26c9677eb6128e68f72','derived_tree':'0e2479bbeaeec211c361165ed27c94724b4d3e71',
           'original_plan_metadata':pin(metadata),'all_recorded_source_bootstrap_and_prior_imports_bound':True,
           'imports':import_checks,'first_unjournaled_ordinal':211,'original_comparison_opcode':6,'original_comparison_args':[21,9,0],
           'current_emitted_driver':pin(actual),'frozen_original_bootstrap_driver':pin(old),
           'current_full_bytes_equal_actual_D27_delivery':True,'whole_image_equality_preserved':True,
           'source_location':'tools/generate_hia_cold_toolchain_build.py stage_orchestration: bootstrap-driver-entire-image-equality',
           'exact_driver_refusal':'compare_step phase340: result lengths differ, original equality argument2=0, finish code1 before journaling node211',
           'minimal_input_binding_remedy':'Use actual clean D27 thirteen-file derived delivery, whose bootstrap driver is the full current emitted image; keep the original whole-image comparison and budgets.',
           'D27_whole_cold_pass_claimed':False,'decoded_original_report':pin((ROOT/'original-failure-decoded.json').read_bytes()),
           'first_reader_failure':'The previous owner data reader admitted only statuses0/2; status1 handling added from official owner source, original reader and traceback preserved.'}
    (ROOT/'failure-binding-report.json').write_text(json.dumps(cause,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in cause.items() if k!='imports'},sort_keys=True))


if __name__=='__main__':main()
