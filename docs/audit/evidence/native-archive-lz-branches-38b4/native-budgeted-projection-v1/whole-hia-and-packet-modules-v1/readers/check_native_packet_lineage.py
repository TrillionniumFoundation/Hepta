"""Check the frozen new data relations without importing the project or calling native code."""
from pathlib import Path
import hashlib
import json
import runpy
import sys
import time
import traceback

D = Path('/tmp/hia-native-budgeted-projection-001')
R = D / 'native-packet-module-v2'
O = R / 'lineage-preflight-v1'


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def main():
    O.mkdir(mode=0o700)
    result = {'schema':'hepta.native-packet-module-lineage-data-check.v1',
              'passed':False,'project_imports':0,'native_calls':0,'cases':[]}
    start = time.monotonic_ns()
    try:
        for name in ['inline8724','capacity8262']:
            here = R/name
            sys.path.insert(0,str(here))
            config = json.loads((here/'INPUTS.json').read_bytes())
            outer = runpy.run_path(str(here/'observe_module_build.py'),run_name='source_data_check')
            helper = runpy.run_path(str(here/'native_packet_lineage.py'),run_name='lineage_data_check')
            files = {label:Path(row['path']).read_bytes()
                     for label,row in config['native_lineage']['files'].items()}
            source = Path(config['source_root'])
            lineage, modules = helper['validate_native_lineage'](
                config,files,(source/config['actual_program_source']).read_bytes(),
                (source/config['actual_partition']).read_bytes(),
                (source/config['actual_core_source']).read_bytes())
            author = outer['verify_retained_author'](config)
            refs = outer['verify_reference_products'](config)
            requests = json.loads(Path(config['core_reference']['requests']['path']).read_bytes())
            expected = tuple(json.dumps(row['json_input'],sort_keys=True,separators=(',',':'),
                                        ensure_ascii=False,allow_nan=False).encode()
                             for row in requests['module_requests'])
            assert expected == modules
            assert not (here/'attempt001').exists()
            result['cases'].append({'name':name,'config':pin((here/'INPUTS.json').read_bytes()),
                'native_lineage':lineage,'immutable_author':author,'reference_products':refs,
                'complete_host_reference_requests_equal_native_slices':True})
        result['passed'] = True
    except BaseException as error:
        result['error'] = {'type':type(error).__name__,'message':str(error),
                           'traceback':traceback.format_exc()}
    result['elapsed_ns'] = time.monotonic_ns()-start
    (O/'RESULT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps(result if not result['passed'] else {
        'passed':True,'cases':len(result['cases']),'elapsed_ns':result['elapsed_ns'],
        'project_imports':0,'native_calls':0,'result':pin((O/'RESULT.json').read_bytes())}))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
