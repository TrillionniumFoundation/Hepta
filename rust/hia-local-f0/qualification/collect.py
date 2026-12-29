"""Produce redacted bridge records from two completed private states."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def collect(previous, runtime, stage):
    source = previous/'audit_owned.py'
    if sha256(source.read_bytes()).hexdigest() != 'c4b19d5eded9561df8261a51b18edb89e200bcaf10b9b92f02f4566fb2feb5c7':
        raise ValueError('private audit source')
    audit = runpy.run_path(str(source))
    digest,load = audit['digest'],audit['load']
    cases = {}
    for lane in ('local','cross'):
        d = stage/lane/'trial/managed'
        original = audit['raw'](runtime,stage,lane)
        rows = {k:load(d/(k+'.json')) for k in audit['ACTIONS']}
        cases[lane] = dict(original,bridge_checks={k:x['bridge_checks'] for k,x in rows.items()},
                           bridge_denials={k:x['bridge_denials'] for k,x in rows.items() if x['bridge_denials']})
    pins = {k:digest(stage/k) for k in ('owned.py','owned_coordinator.py','owned_controller.py','ordinary_audit.py',
                                         'owned_loopback.py','libhia_local_f0.so','local_f0.py')}
    return dict(schema='hepta.audit.trusted-local-f0.v1',drivers=pins,lanes=cases,production=False,
                remote_managed_api=False,runtime_validator_sha256=audit['VALIDATOR'])


if __name__=='__main__':
    print(json.dumps(collect(*(Path(x).resolve() for x in sys.argv[1:])),sort_keys=True,indent=2))
