from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'native-custody-final'
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def main():
    OUT.mkdir(exist_ok=False)
    export=json.loads((ROOT/'actual-native-export-report.json').read_bytes())
    full=json.loads((ROOT/'native-full-raw/independent-readback.json').read_bytes())
    assert full['passed'] and full['all_raw_member_crc_sha_git_mode_checks']
    assert full['original_member_count']==266 and full['original_raw_bytes']==53434891
    names=['actual-native-export-report.json','native-upload-report.json','native-full-raw/independent-readback.json',
           'read_complete_native_carriers.py','upload_existing_native_carriers.py','prepare_native_full_custody.py']
    rows=[]
    for name in names:
        path=ROOT/name;body=path.read_bytes()
        rows.append({'path':'d31-zero-sample-native-author-v1/full-original-custody/'+name,
                     'local_path':str(path),'mode':'100644',**pin(body)})
    carriers=[]
    for index,row in enumerate(export['carriers']):
        current=pin((ROOT/'native-full-raw'/('carrier-%04d.b64'%index)).read_bytes())
        assert current=={k:row['carrier'][k] for k in current}
        carriers.append({'path':'d31-zero-sample-native-author-v1/full-original-custody/carriers/carrier-%04d.b64'%index,
                         'number':index,'offset':row['offset'],'mode':'100644','decoded':row['decoded'],**current})
    assert len(carriers)==18 and sum(r['decoded']['bytes'] for r in carriers)==9046025
    result={'schema':'hepta.d31-zero-sample.native-author-full-original-git-custody.v1',
            'passed':True,'sole_parent':'3b722d284f851bf4497b2013f3aaae5ae2b10f9b',
            'parent_tree':'a77aa569511ffac85d90d6c012a2aa5638777b05',
            'namespace':'d31-zero-sample-native-author-v1/full-original-custody',
            'actual_native_author_job':'1a244233866-e37d-cfba','candidate_source_tree':'4cf68d695c5e35463d2c28fa2bf124c43805f86c',
            'subsequent_frozen_source_commit':'dd415780d8abe91c151800e22daffd82ddbab7fd',
            'complete_original_archive':full['archive'],'original_members':266,'original_raw_bytes':53434891,
            'all266_original_bytes_crc_sha_git_and_modes_verified':True,'all18_git_carriers_created_and_fresh_fetched_in_full':True,
            'all_three_original_owners_actual_complete_reap_echild':full['all_original_owners'],
            'all_five_actual_source_before_after_full_bytes_bound':True,
            'files':rows,'carriers':carriers,'native_or_tests_executed_by_custody':False,
            'qualification_boundary':'Original source9, preseed53, native preparation9 all pass; no full sixty-phase cold claimed.',
            'whole_cold_qualified':False,'whole_native_delivery_qualified':False,
            'original393_actual_pass_retained_in_parent':{'job':'1a2442c692a-e37d-d092','tests':393,'original_budget_seconds':900,
                'report_git_blob':'49ba7744c4d49323313238caf798dca21ab430a0','complete_original393_raw_custody_still_pending':True}}
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode();(OUT/'CUSTODY.json').write_bytes(raw)
    rows.append({'path':result['namespace']+'/CUSTODY.json','local_path':str(OUT/'CUSTODY.json'),'mode':'100644',**pin(raw)})
    (OUT/'upload-files.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps({'files':len(rows),'carrier_count':len(carriers),'custody':pin(raw),'output':str(OUT)}))
if __name__=='__main__':main()
