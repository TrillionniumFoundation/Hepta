"""Read exact frozen positive observations as data; do not import project or run targets."""
from pathlib import Path
import ast
import hashlib
import json
import os
import stat
import struct
import sys
import time
import traceback
P=Path('/tmp/hia-private-header-core128-001')
R=P/'ordinary-experiment-v2'
sys.path.insert(0,str(P/'ordinary-original'))
from observation_io import capture,parse_json,pin,require_pin,snapshot_paths,snapshot_tree
started=time.monotonic_ns()
record={'schema':'hepta.audit.private-header-ordinary-frozen-readback.v1','passed':False,
        'project_imports':0,'native_calls':0,'original_product_calls_repeated':0}
try:
    paths=[]
    configs={}
    for case in ('original','candidate'):
        d=R/case
        cfg=parse_json((d/'INPUTS.json').read_bytes());configs[case]=cfg
        manifest=parse_json((d/'OBSERVER_FILES.json').read_bytes())
        for n,p in manifest['files'].items():
            require_pin((d/n).read_bytes(),p)
        assert not (d/'attempt001').exists()
        paths.extend(x for x in d.iterdir() if x.is_file())
        paths.extend(Path(cfg['build_root'])/n for n in cfg['build']['selected_files'])
        paths.extend(Path(cfg[k]) for k in ['build_readback_path','reference_readback_path',
            'reference_path','reference_workspace_path','predecessor_compiler_path'])
        paths.extend(Path(v['path']) for v in cfg['monolithic_originals'].values())
    paths.extend(x for x in Path(configs['original']['source_root']).rglob('*') if x.is_file())
    paths=sorted(set(paths))
    before=snapshot_paths(paths)
    assert before['errors']=={}
    record['before']=before
    summaries={}
    for case,cfg in configs.items():
        text=(R/case/'observe_compiler.py').read_text()
        nodes=[n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='verify_originals']
        assert len(nodes)==1
        fn=ast.get_source_segment(text,nodes[0])
        env={'Path':Path,'capture':capture,'parse_json':parse_json,'pin':pin,'require_pin':require_pin,'struct':struct}
        exec(compile(fn,'<only-frozen-pure-data-reference-function>','exec'),env)
        summaries[case]=env['verify_originals'](cfg)
    after=snapshot_paths(paths)
    record['after']=after
    assert after==before
    record['cases']=summaries
    record['complete_files']=len(paths)
    record['complete_bytes']=sum(v['bytes'] for v in before['files'].values())
    record['all_full_bytes_modes_physical_unchanged']=True
    record['passed']=True
except BaseException as e:
    record['first_exception']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
finally:
    record['elapsed_ns']=time.monotonic_ns()-started
    output=R/'FROZEN_READBACK.json'
    with output.open('xb') as f:f.write((json.dumps(record,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps({k:record.get(k) for k in ('passed','complete_files','complete_bytes','elapsed_ns','first_exception','project_imports','native_calls')},sort_keys=True))
raise SystemExit(0 if record['passed'] else 1)

