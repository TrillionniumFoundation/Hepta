"""Review two new local adapter trials and the continued cross-host readback."""
from argparse import ArgumentParser
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SO = 'libhia_local_f0.so'
LIVE_PIN = 'a4e8797dda9b8b76a259c0d95429711a5afde53c9603e542f8523f4f3a345f33'
HELPERS = {
    'check.py':'47f72801278278dbff965527fb712857433544c42fb680beb92b579812f3ae5d',
    'stage.py':'c22266abeb6768e275e88268881a0138d57f424cfdc4dbc53a5b0b0eb060d5dd',
    'audit_owned.py':'c4b19d5eded9561df8261a51b18edb89e200bcaf10b9b92f02f4566fb2feb5c7',
}
READERS = {
    'check.py':'dbb69c10ad88778dfdddefa4855174433ceffd1ca232fdb1de349660ece35c4b',
    'owner.py':'97b5740e589e228ef761e7c5f2a7d6677f54df73712384dc5a3bd7dfc02d2f77',
    'reader.py':'1fdf7d9a040cde2353b59a1776e1ad5ff30a586c0d638bc4390f13d7889b3064',
    'recheck_private.py':'0c00ecea79239376731b49a00af96ba97df50d0114d9348f0205eed9c7d3558c',
    'reconcile.py':'fcc555e4875819ee4755acc5011b4fb6dd16b398aa941ade9ac39443bd4846a0',
}
EXPECTED = {
    'acquire-a':[2,1,257], 'acquire-b':[2,1,257], 'ordinary-release':[],
    'lookup':[2,5,2,258,2,258], 'invoke':[2,3,259,2,258], 'pending-lookup':[2,2,258],
    'pending-release':[2,4], 'pending-replay':[2,3], 'replay':[2,3,259,2,258],
    'release-a':[2,4,260], 'release-b':[2,4,260], 'closed-invoke':[],
    'close':[2,5,2,258,261], 'final-lookup':[2,2,258],
}
CONTROLS = {'lookup':['default-off','wrong-library','wrong-session','close-with-active-lease']}


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def pin(p):
    return sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def check_bridge(bridge,tools,pins,source,driver_pins):
    prior,audit,stage,ordinary = tools
    match = prior['match']
    match(bridge,schema='hepta.audit.trusted-local-f0.v1',drivers=driver_pins,
          production=False,remote_managed_api=False,runtime_validator_sha256=audit['VALIDATOR'])
    require(set(bridge['lanes'])=={'local','cross'},'both private states')
    observations = []
    for lane,m in bridge['lanes'].items():
        c,w = source[lane+'_controller'],source[lane+'_worker']
        match(c,binary_sha256=prior['BINS'][lane])
        match(m,bridge_checks=EXPECTED,bridge_denials=CONTROLS,config_sha256=c['config_sha256'],
              worker_report_sha256=pins[lane+'_worker'],consumer_sha256=driver_pins['owned.py'],
              cold_managed_processes=14,launch_barriers=2,active=0,owner='closed',lease='released',
              call='complete',pending=0,acquisitions=1,completed_calls=1,release_results=1,
              matching_replay=True,denials=audit['REFUSALS'])
        prior['verify_events'](m['events'])
        require(len(m['snapshots'])==4 and prior['pin'](m['buffers'])==
                '6663671a24446e62114ab43a8a5fa9221fd12a869053093e43bd7ac9c70ab83b','retained buffers')
        for snapshot,seq,row in zip(m['snapshots'],(22,25,27,29),w['slot_snapshots']):
            match(snapshot,sequence=seq,**{k:row[k] for k in ('label','generation','epoch','leases')})
            observations.append(snapshot)
    for key in ('binding','database','records','result'):
        values = {r[key+'_sha256'] for r in bridge['lanes'].values()}
        require(len(values)==2 and all(map(prior['valid'],values)),'independent stores')
    for k in ('request_sha256','journal_state_sha256','ledger_receipt_sha256'):
        values = [s[k] for s in observations]
        if k=='ledger_receipt_sha256':
            require(values[0]==values[4],'empty slots')
            values.pop(4)
        require(all(map(prior['valid'],values)) and len(values)==len(set(values)),'distinct observations')


def substitutions(data,verify):
    def visit(node):
        total = 0
        for key in (node if type(node) is dict else range(len(node))):
            value = node[key]
            if type(value) in (list,dict) and value:
                total += visit(value)
                continue
            node[key] = None
            try:
                verify(data)
            except (ValueError,TypeError,KeyError,IndexError):
                total += 1
            else:
                raise ValueError('unchecked field '+str(key))
            finally:
                node[key] = value
        return total
    return visit(data)


def check(checkout,previous,readers,folder):
    sums = [row.split('  ') for row in (ROOT/'SHA256SUMS').read_text().splitlines()]
    files = {str(p.relative_to(ROOT)) for pattern in ('Cargo.toml','Cargo.lock','local_f0.py','README.md',
             'qualification/*.py','qualification/*.json','src/*.rs','tests/*.json') for p in ROOT.glob(pattern)}
    require(len(sums)==len(files) and {name for _,name in sums}==files
            and all(pin(ROOT/name)==value for value,name in sums),'package hashes')
    require(all(pin(previous/file)==value for file,value in HELPERS.items())
            and all(pin(readers/file)==value for file,value in READERS.items()),'approved support')
    prior = runpy.run_path(str(previous/'check.py'))
    audit = runpy.run_path(str(previous/'audit_owned.py'))
    base = runpy.run_path(str(previous/'stage.py'))
    readers_api = runpy.run_path(str(readers/'check.py'))
    bridge = read(folder/'bridge.json')
    lib = bridge['drivers'][SO]
    require(folder!=HERE or lib==LIVE_PIN,'executed library')
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)/'drivers'
        with redirect_stdout(StringIO()):
            runpy.run_path(str(HERE/'stage.py'))['drivers'](checkout,previous,d,None,lib)
        names = ('owned_controller.py','owned_coordinator.py','ordinary_audit.py','owned_loopback.py',
                 'local_f0.py','owned.py')
        drivers = {name:pin(d/name) for name in names}
        drivers[SO] = lib
        ordinary = runpy.run_path(str(d/'ordinary_check.py'))
        stdout = StringIO()
        with redirect_stdout(stdout):
            ordinary['run'](folder)
        result = json.loads(stdout.getvalue())
    prior['match'](result,terminal_jobs=56,restart_replays=18,field_mutations_rejected=118,
                   contradictions_rejected=20,cold_consumers=12,production=False)
    # Use the exact new consumer pin in the previous verifier. All other binding and
    # report checks stay the same, including the original native event sequences.
    base['LIVE'] = dict(base['LIVE'],**{'owned.py':drivers['owned.py']})
    tools = prior,audit,base,ordinary
    reports = ('local_controller','local_worker','cross_controller','cross_worker',
               'reader-controller','reader-worker','readback')
    pins = {name:pin(folder/(name+'.json')) for name in reports}
    source = {name:read(folder/(name+'.json')) for name in reports}
    def verify(x):
        check_bridge(x,tools,pins,source,drivers)
    verify(bridge)
    changed = substitutions(bridge,verify)
    data = {k:v for k,v in source.items() if not k.startswith('local_')}
    managed = deepcopy(bridge['lanes']['cross'])
    del managed['bridge_checks'],managed['bridge_denials']
    data['cross_managed'] = managed
    readers_api['verify'](data,pins,tools)
    fields,semantic = readers_api['mutations'](data,pins,tools)
    failure = read(HERE/'first-failure.json')
    prior['match'](failure,qualification=False,production=False,reason='python-fcntl-missing-F_ADD_SEALS',
                   completed_invocations=0,failed_children=2,jobs=23,private_fixture_closed=True,
                   remaining_active=0,legacy_release_count=1,owner_closed=True)
    print(json.dumps(dict(lifecycle_jobs=56,restart_replays=18,managed_consumers=28,
          adapter_processes=24,accepted_rust_checks=2*sum(map(len,EXPECTED.values())),remaining_active=0,
          managed_execution_entries=2,readback_jobs=40,readback_replays=40,production=False,
          remote_managed_api=False,ordinary_rejections=138,bridge_rejections=changed,
          readback_rejections=fields+semantic,excluded_initial_jobs=23),sort_keys=True))


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--checkout',type=Path,default=ROOT.parent.parent)
    parser.add_argument('--previous',type=Path)
    parser.add_argument('--readers',type=Path)
    parser.add_argument('--rerun',type=Path,default=HERE)
    a = parser.parse_args()
    parent = a.previous or a.checkout/'docs/evidence/hia-mcp-67e4f77'
    check(a.checkout,parent,a.readers or parent/'readback',a.rerun)
