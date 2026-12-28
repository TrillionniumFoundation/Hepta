"""Keep the original checked-release drivers and route their transport through Rust MCP."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from checked_prepare import PROFILES, HEPTA, MANIFEST, git, require, sha


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',',':')).encode()


class RemoteTools:
    def __init__(self, output, state, identities, *, encoding_args, borrowed_profile=None):
        global active
        self.profile = json.loads((output / 'runtime-config.json').read_bytes())['hia_worker']
        self.count = 0
        self.calls = []
        self.log = (output / 'coordinator.jsonl').open('xb')
        selection = self.profile['checked_encoding']
        lane = 'borrowed-word' if borrowed_profile else 'scalar-call'
        require(str(state) == self.profile['state_root'] and all(self.profile[k] == x for k,x in identities.items())
                and selection['execution_profile'] == (borrowed_profile or self.profile['scalar_call_execution_profile'])
                and list(map(str,encoding_args)) == [
                    '--'+lane+'-encoding-manifest', selection['manifest'],
                    '--'+lane+'-encoding-manifest-sha256', selection['manifest_sha256']], 'driver selection')
        require(active is None, 'a single Worker authority')
        active = self

    def __call__(self, tool, arguments):
        self.count += 1
        body = dict(tool=tool,arguments=arguments,sequence=self.count)
        raw = wire(body)
        self.log.write(raw + b'\n')
        self.log.flush()
        os.fsync(self.log.fileno())
        sys.stdout.buffer.write(raw + b'\n')
        sys.stdout.buffer.flush()
        response = sys.stdin.buffer.readline(4*1024*1024)
        answer = json.loads(response)
        require(answer['sequence'] == self.count and answer['request_sha256'] == sha256(raw).hexdigest(),
                'controller response binding')
        self.log.write(response)
        self.log.flush()
        os.fsync(self.log.fileno())
        self.calls.append((tool,arguments,answer['response']))
        return answer['response']


def main(root, expected, d):
    require(expected == HEPTA == git(root, 'rev-parse','HEAD') and not git(root, 'status', '--porcelain'),
            'checkout')
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
            not any(k.startswith('HEPTA_HIA_') for k in os.environ), 'isolated source')
    require(d.stat().st_uid == os.getuid() and not d.stat().st_mode & 0o077, 'private work area')
    os.chdir(root)
    sys.path.insert(0,str(root))
    from tools import qualify_hia_agent_borrowed_execution as borrowed
    from tools import qualify_hia_agent_scalar_call_execution as scalar
    case = (d/'selection').read_text()
    profile = PROFILES[case]
    selected = json.loads((d/'runtime-config.json').read_bytes())['hia_worker']['checked_encoding']
    manifest = Path(selected['manifest'])
    require(profile == selected['execution_profile'] and sha(manifest) == selected['manifest_sha256'] == MANIFEST,
            'operator pin')
    started = time.monotonic_ns()
    if profile == PROFILES['depth4']:
        scalar.WorkerTransport = RemoteTools
        result = scalar.run_case(d,case,transport='worker',expected_head=expected,
                                 encoding_manifest=str(manifest),encoding_manifest_sha256=MANIFEST)
    else:
        borrowed.WorkerTransport = RemoteTools
        result = borrowed.qualify(d,profile,manifest,MANIFEST,expected)
    require(result['complete'] is True and result['installation'] == json.loads((d/'installation.json').read_bytes())
            and result['original_native_cap_ms'] == 10000 and result['original_memory_cap_bytes'] == 536870912
            and result['released_lease_rejected'] == 'E_HIA_LEASE' and result['actual_owned_children'] == 3,
            'original execution criteria')
    original = active.count
    require(len(json.loads((d/'tool-records.json').read_bytes())) == original, 'driver coverage')
    adoption = [(args,r['result']) for name,args,r in active.calls if name == 'hia_adopt']
    require(len(adoption) == 2 and adoption[0] == adoption[1], 'adoption replay')
    args, receipt = adoption[0]
    common = dict(catalog_sha256=args['catalog_sha256'],target_slot=args['target_slot'])
    if profile == PROFILES['depth4']:
        restore = dict(**common, request_key='operator/'+case+'/rollback',context=args['context'],
                       expected_current=receipt['current'],retained_generation='0',reason='close the private trial')
        rollback = active('hia_rollback',restore)
        require(rollback == active('hia_rollback',restore)
                and rollback['result']['current'] == dict(generation='0',epoch='2'), 'restore')
    observation = active('hia_slot_status',dict(**common,request_key='operator/'+case+'/end'))['result']
    require(observation['current'] == dict(generation='0',epoch='2') and observation['in_flight_leases'] == 0
            and observation['snapshot_is_adoption_authority'] is False, 'final snapshot')
    active.log.close()
    require(not git(root,'status','--porcelain') and sha(manifest) == MANIFEST, 'source or manifest drift')
    print(json.dumps(dict(status='CHECKED_EXECUTION_COMPLETE',case=case,profile=profile,
                          calls=active.count,driver_calls=original,driver_report_sha256=sha(d/'report.json'),
                          source=dict(commit=expected,tree=git(root,'rev-parse','HEAD^{tree}')),
                          wall_ns=time.monotonic_ns()-started)),flush=True)


if __name__ == '__main__':
    os.umask(0o077)
    active = None
    main(Path(sys.argv[1]).resolve(strict=True),sys.argv[2],Path(sys.argv[3]).resolve(strict=True))
