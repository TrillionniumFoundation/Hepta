"""Own exactly one finite positive journal pair observation at original limits."""
from pathlib import Path
import hashlib,json,os,platform,sys,time
from observation_io import capture,error_record,pin,require_pin,save_json,snapshot_paths
HERE=Path(__file__).resolve().parent
INPUT_PIN={'bytes': 8008, 'sha256': '2e1899b3fff07587a801f330fb97e160d701a65ab4f7f187b6a8a84ec246e159', 'git_blob': '651fe66ac10de6edd9f9eb2c07460b6b6891bc8d'}

def main():
    os.umask(0o077);out=Path('/workspace/scratch/38b49c2e4241/native-uniform-op5-pair-001/attempt001');out.mkdir(mode=0o700)
    started=time.monotonic_ns();before=None;error=None
    result=dict(schema='hepta.private-uniform-stdout.ordinary-op5-observation.v1',status='STARTED',whole_cold_qualified=False,installed_entry_executed=False,normal_target_calls_planned=192,statistical_speedup_claimed=False,executed_python_code_attested=False)
    paths=[HERE/'INPUTS.json',HERE/'observe.py']
    try:
        raw,_=capture(HERE/'INPUTS.json');require_pin(raw,INPUT_PIN);config=json.loads(raw)
        if platform.system()!='Linux' or platform.machine()!='x86_64':raise ValueError('normal image target differs')
        if (config['native_calls'],config['qualification_seconds'],config['cleanup_seconds'])!=(6,180,3):raise ValueError('fixed normal component scope differs')
        for name,p in config['sources'].items():
            data,_=capture(HERE/name);require_pin(data,p);paths.append(HERE/name)
        paths.extend(Path(x['path']) for x in config['inputs'].values())
        before=snapshot_paths(paths);result['inputs_before']=before;save_json(out/'INPUTS_BEFORE.json',before)
        if before['errors']:raise ValueError('complete frozen input capture failed')
        import process_owner
        if (process_owner.QUALIFICATION_SECONDS,process_owner.CLEANUP_SECONDS)!=(180,3):raise ValueError('original owner changed')
        request=out/'owner.json.request.json'
        receipt=process_owner.run_owned([sys.executable,'-I','-S','-B',str(HERE/'phase_entry.py'),str(out/'phase'),hashlib.sha256(raw).hexdigest(),str(request)],
            cwd=HERE,env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1'},
            stdout_path=out/'phase.stdout',stderr_path=out/'phase.stderr',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
        result['owner']=receipt
        phase_raw,_=capture(out/'phase/RESULT.json');phase=json.loads(phase_raw);result['phase_result']=pin(phase_raw)
        if receipt.get('status')!='OWNED_PROCESS_COMPLETED' or receipt.get('returncode')!=0 or receipt.get('timed_out') or not receipt.get('cleanup',{}).get('complete') or not receipt.get('cleanup',{}).get('observed_echild'):
            raise RuntimeError('original owned component did not complete')
        if phase['status']!='ORDINARY_OP5_JOURNAL_PAIR_PASS' or len(phase['calls'])!=6 or len(phase['pairs'])!=3 or not phase['complete_frozen_input_bytes_and_physical_identity_unchanged']:
            raise RuntimeError('finite journal component did not pass')
        result['status']='ORDINARY_OP5_JOURNAL_PAIR_PASS'
    except BaseException as exc:
        error=exc;result['error']=error_record(exc);result['status']='FAIL'
    finally:
        after=snapshot_paths(paths);result['inputs_after']=after;save_json(out/'INPUTS_AFTER.json',after)
        result['complete_frozen_input_bytes_and_physical_identity_unchanged']=before is not None and before==after
        if not result['complete_frozen_input_bytes_and_physical_identity_unchanged']:result['status']='FAIL'
        result['wall_ns']=time.monotonic_ns()-started;save_json(out/'RESULT.json',result)
    print(json.dumps({k:result.get(k) for k in ('status','wall_ns','error')}))
    if error is not None:raise error
    if result['status']!='ORDINARY_OP5_JOURNAL_PAIR_PASS':raise RuntimeError('finite journal observation failed')

if __name__=='__main__':main()
