"""Reconcile two independent SSH runs and check the published compiler behavior."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
HEPTA = {'commit': 'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e',
         'tree': 'e328d8229e0cfeb39a149c1518c5c253786b29f2'}
RUNTIME = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'
PINS = {
    'cross_controller': 'b13cf50c357bb7bd7f22651a4afff2f00ac199b4151813da06e5f897813b7cf4',
    'cross_worker': '0f507f64c2addcf5b9fb77a0002be2c3b50783064ce2806115eb19f9024c649d',
    'local_controller': 'd29702e07dc09aaa48bfbb3e60092caf2dfddcdcbe77237cd92e075c61f0c042',
    'local_worker': '5ebbba8faba10ae901b1b7820fe093b1559be4df7c5b07ace6a045fe0f00f66b',
}
CODE = {
    'controller.py': '22a6c47e592cac952b6f43583fb8a97a175044c8c61a2805505f8246efaa8536',
    'f0_coordinator.py': '109059f8904cee4db02308142e6eace945ecc5022f2293a1e39c50262e95ac06',
    'audit.py': 'b98232de9b1414fa7910fc35846b96fc7a5c2b85e627bf84841406ef49cf4bbb',
    'prepare.py': '810d98f75f6a48bb2bb705ab985e70215a4a5fdb20166fb1ca69c869f3f46cc4',
    'loopback.py': '27ae3e2f62dd546b72e7abe430a225d9d46e685f52bea638c0df5832c013f0a3',
    'replay_private.py': '0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c',
}
ORDER = ('describe read artifact artifact artifact context artifact candidate artifact artifact artifact '
         'context candidate verify emit emit verify verify evaluate read read slot_status adopt adopt '
         'slot_status rollback slot_status read slot_status').split()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def pin(obj):
    return digest(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                             allow_nan=False).encode())


def valid(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def proof(kind, c, w):
    local = kind == 'local'
    require(c['schema'] == 'hepta.audit.compiler-buffer-ssh.v1'
            and w['schema'] == 'hia.compiler-buffer-worker-ssh-audit.v1'
            and c['environment'] == ('private-local-ssh-v1' if local else 'independent-mac-linux')
            and c['sources'] == dict(hepta=HEPTA, runtime=RUNTIME)
            and all(w[k] == v for k,v in HEPTA.items())
            and c['coordinator_sha256'] == CODE['f0_coordinator.py'], 'source or route')
    require(c['production'] is w['production_adoption'] is w['remote_mcp_endpoint_qualified'] is False
            and c['unchanged_inventory'] is w['request_replay_identical'] is True
            and w['qualification'] == 'PASS_SCOPED_NONPRODUCTION_LIFECYCLE', 'boundary')
    require(valid(c['binary_sha256']) and valid(w['raw_terminal_set_sha256'])
            and all(valid(record['journal_sha256']) for record in (c,w))
            and all(valid(c[k]) and c[k] == w[k] for k in
                    ('qualification_sha256','profile_sha256','config_sha256','receipt_set_sha256'))
            and (valid(w['private_ssh_cleanup_sha256']) if local else w['private_ssh_cleanup_sha256'] is None),
            'identity')
    require(0 < int(w['wall_ns']) < c['elapsed_ns'] and int(w['wall_ns']) < 600_000_000_000,
            'time accounting')
    rows = c['sequence']
    order = ['hia_' + t for t in ORDER]
    require(rows == w['sequence'] and [x['tool'] for x in rows] == order
            and Counter(order) == c['tool_counts'] == w['tool_counts'] and w['worker_calls'] == 29
            and all(x['status'] == 'completed' and valid(x['report_sha256']) for x in rows), 'logical calls')
    ids = [x['report_sha256'] for x in rows]
    require(len(set(ids)) == c['terminal_jobs'] == w['terminal_jobs'] == 28 and ids[22] == ids[23]
            and pin(sorted(set(ids))) == c['receipt_set_sha256'], 'typed Worker output')
    require(c['restart_report_sha256'] == [ids[j-1] for j in (15,16,19,22,23,25,26,27,29)],
            'restart replay')
    require(w['installation'] == dict(
        backend_sha256='2d7ee6ba97585b3840f092e2d41fa083325d15c158052d9c60d1526bd6bc9f23',
        catalog_sha256='e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9',
        worker_sha256='b1c73a93644d074c186c790aa8d18690ed2b343f741a434e42d1ad84779e6a02')
        and w['driver_sha256'] == '8692a42b8245d47154e9017871500aa258bf1c927c7da0a9f325c0b949e4fc3a'
        and w['compiler_source_sha256'] == '30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
        and w['compiler_core_sha256'] == '9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e',
        'compiler')
    require(w['claims'] == dict(core_admission='proved', behavior_equivalence='proved',
            encoding_check='proved', lowering_refinement='unsupported')
            and w['same_core_activation_outcome'] == 'unchanged'
            and w['context'] == 'hepta.hia.agent.workload.v2'
            and w['foreign_buffer_exports'] == [dict(function='f0', max_buffer_bytes=1048576)]
            and w['codegen_backend'] == 'hia-direct' and w['linker_used'] is True
            and w['compiler_native_bytes'] == '719784' and
            w['compiler_native_sha256'] == '453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7',
            'compiler activation and proof boundary')
    require(w['consumer_processes'] == 6 and w['fresh_lease_generation'] == '0'
            and w['retained_lease_generation'] == '1'
            and w['released_lease'] == dict(code='E_HIA_LEASE', status='rejected')
            and w['states'] == [dict(epoch=str(i), generation=g) for i,g in enumerate('010')]
            and w['slot_snapshots'] == [
                dict(label=k, present=i>0, leases=n, generation=g, epoch=e)
                for i,(k,n,g,e) in enumerate(zip(('absent','held','restored','released'),
                                                  (0,1,1,0),'0100','0122'))], 'consumer generations')
    require(pin(w['vm_native_agreement']) == '13d696cb151c1edf6a36b1516ca5e38443877143bff5cb245e7a774911179036'
            and w['compiled_image_sha256'] == 'f8d84b4da959e70490bd246d66bbbec650201407e42e6316d88c4377ef7fe048'
            and w['compiled_image_bytes'] == 361 and w['output_untouched_tail_bytes'] == 7831
            and w['compiled_program'] == [dict(input_byte=i, output_byte=i, returned_u32=v)
                for i,v in ((0,4000000007), (1,700000001), (255,700000001))], 'compiled program')
    return set(ids)


def verify(data):
    inventory = []
    for kind in ('local','cross'):
        inventory.append(proof(kind, data[kind+'_controller'], data[kind+'_worker']))
    require(inventory[0].isdisjoint(inventory[1]) and all(
        data['local_controller'][k] != data['cross_controller'][k]
        for k in ('binary_sha256','profile_sha256','config_sha256','journal_sha256','qualification_sha256')),
        'runs must be independent')


def run(folder):
    for name,expected in CODE.items():
        require(digest((HERE / name).read_bytes()) == expected, 'source mismatch ' + name)
    data = {}
    for name,expected in PINS.items():
        raw = ((folder or HERE) / (name + '.json')).read_bytes()
        if folder is None:
            require(digest(raw) == expected, 'published file mismatch ' + name)
        data[name] = json.loads(raw)
    verify(data)
    rejected = 0
    for name,row in data.items():
        for field in row:
            mutated = deepcopy(data)
            mutated[name][field] = None
            if field == 'binary_sha256':
                mutated[name][field] = data['cross_controller' if name.startswith('local') else 'local_controller'][field]
            if field in ('journal_sha256','raw_terminal_set_sha256'):
                mutated[name][field] = ''
            if field == 'private_ssh_cleanup_sha256' and not name.startswith('local'):
                mutated[name][field] = '0'*64
            try:
                verify(mutated)
            except (ValueError,TypeError,KeyError):
                rejected += 1
            else:
                raise ValueError('unchecked field ' + name + '.' + field)
    contradictions = 0
    for kind in ('local','cross'):
        for defect in ('stale_adoption','duplicate_job','split_logs','wrong_replay','VM_only',
                       'lowering_overclaim','bad_epoch','released_lease','altered_image','wrong_result'):
            bad = deepcopy(data)
            c,w = bad[kind+'_controller'], bad[kind+'_worker']
            for item in (c,w):
                seq = item['sequence']
                if defect == 'stale_adoption':
                    seq[23]['report_sha256'] = seq[25]['report_sha256']
                elif defect == 'duplicate_job':
                    seq[27]['report_sha256'] = seq[1]['report_sha256']
            if defect == 'split_logs':
                w['sequence'][27]['report_sha256'] = 'a'*64
            elif defect == 'wrong_replay':
                c['restart_report_sha256'][2] = c['sequence'][13]['report_sha256']
            elif defect == 'VM_only':
                w['vm_native_agreement'][1]['returned_u32'] = 361
            elif defect == 'lowering_overclaim':
                w['claims']['lowering_refinement'] = 'proved'
            elif defect == 'bad_epoch':
                w['slot_snapshots'][2]['epoch'] = '1'
            elif defect == 'released_lease':
                w['released_lease']['status'] = 'completed'
            elif defect == 'altered_image':
                w['output_untouched_tail_bytes'] = 7830
            elif defect == 'wrong_result':
                w['compiled_program'][2]['output_byte'] = 1
            try:
                verify(bad)
            except ValueError:
                contradictions += 1
            else:
                raise ValueError('accepted contradiction ' + defect)
    print(json.dumps(dict(verified='original' if folder is None else 'rerun', cases=2, terminal_jobs=56,
          cold_consumers=12, restart_replays=18, field_mutations_rejected=rejected, contradictions_rejected=contradictions,
          production=False, universal_compiler_refinement=False), sort_keys=True))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rerun', type=Path, help='Use new redacted JSON summaries in a separate directory')
    run(p.parse_args().rerun)
