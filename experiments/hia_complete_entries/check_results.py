"""Read-only validation of the two bounded execution receipts. No binary loading."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay_entries import COMPILER, LEDGER, MIB, cases, digest, pin, require

STATIC = '7653f7b2ac0c8530290462638ec3baff93054113f9b4bb42dac73554a66b6627'
COMPILED = 'f6a2b1635aa22b21671f81dd8d0774d91a421f432be0482a51d48b4faccea2b8'
CORE_TEXT = b'''hia-asm.v1 hepta.hia.program.v8 sample
fn zero() -> (u8) effects() entry(s)
block s()
  v:u8 = const() {"value":7}
  ret(v)
end
'''


def sdk(data):
    """Little-endian HIASDK01 for only the five literal in-memory envelopes."""
    request = json.loads(data)
    identity = request.get('id')
    if type(identity) is bool:
        return bytes(1)

    def span(key):
        if key not in request:
            return 0
        value = json.dumps(request[key],separators=(',',':')).encode()
        prefix = b'"'+key.encode()+b'":'
        at = data.index(prefix)+len(prefix)
        require(data[at:at+len(value)] == value,'changed envelope')
        return ((at+len(value)) << 24) | (at+1)

    role = {'notifications/initialized':2,'ping':3,'tools/list':4,'resources/list':6}[request['method']]
    kind = 2 if identity is None else 1
    idkind = {type(None):0,int:1,str:2}[type(identity)]
    numeric = identity % (1 << 64) if idkind == 1 else 0
    return b'HIASDK01'+struct.pack('<19Q',kind,role,span('id'),span('method'),span('params'),
                                    0,0,idkind,numeric,0,0,0,3,0,0,0,0,0,0)


def arena(data):
    """Header, six preorder node records and two key bytes for the fixed JSON case."""
    require(json.loads(data) == {'b':[1,2,3],'a':True},'changed JSON fixture')
    none = (1<<64)-1
    base = 64+6*56
    header = struct.pack('<8Q',5208772604367785521,6,base,base+2,base+2,len(data),1,0)
    nodes = [(6,none,none,1,2,0,0),(5,0,5,2,3,base,1)]
    for i in (1,2,3):
        nodes.append((3,1,i+2 if i<3 else none,data.index(str(i).encode()),1,0,0))
    nodes.append((2,0,none,data.index(b'true'),4,base+1,1))
    return header+b''.join(struct.pack('<7Q',*node) for node in nodes)+b'ba'


def fixture(key,label,data,row):
    """Additional checks independent of interpreting HIA, except the compiler comparison."""
    module = Path(key).stem
    if module in ('runtime_digest','sha256'):
        output = sha256(data).digest()
    elif module == 'bytesum':
        acc = 5381
        for n in data:
            acc = ((33*acc)^n) & 0xffffffff
        output = bytes([acc & 255])+bytes(acc-1)
    elif label == 'empty':
        return None
    elif label.startswith('sdk-'):
        output = sdk(data)
    elif label == 'unaligned-swap':
        output = data[1:9][::-1]
    elif label == 'unaligned-word':
        output = bytes(1)+data[17:25][::-1]
    elif label == 'assembly':
        output = data
    elif label == 'assembly-short':
        output = data.replace(b'hia-asm.v2',b'hia-asm.v1').replace(b'start(*)',b'start(a:u8)').replace(b'  ret',b'ret')
    elif label == 'compile':
        require(row['sha256'] == row['direct'] == COMPILED and row['size'] == row['native_u32'] == 223,
                'tiny compiler output changed')
        return 'direct-compiler'
    elif label == 'core-unconfigured':
        require(row['native_u32'] == 0xfffffffd,'unconfigured scratch')
        return 'error-code'
    elif label == 'core-ready':
        output = CORE_TEXT
    elif module == 'json_preflight':
        output = bytes(4 if label == 'duplicate-key' else 0)
    elif label == 'duplicate-key':
        require(row['native_u32'] == 0xfffffffc,'expected duplicate-key result')
        return 'error-code'
    elif module == 'json_decode':
        output = arena(data)
    elif module == 'json_canonical':
        output = json.dumps(json.loads(data),sort_keys=True,separators=(',',':')).encode()
    else:
        raise ValueError((key,label))
    require(row['native_u32'] == row['size'] == len(output) and row['sha256'] == digest(output),
            (key,label,'fixture differs'))
    return 'byte-expectation'


def verify(key,profile,check,label,data):
    require(check['ran'] is True and check['match'] is True and check['case'] == label and
            check['input_sha256'] == digest(data) and check['vm']['ticks'] > 0, (key,label))
    setup = (5 if label.startswith('sdk-') else 4 if label == 'compile' else
             3 if label in ('core-ready','duplicate-key','json-ready') else 0)
    require(check['setup'] == setup,'wrong setup')
    wide = profile == 'exec-wide'
    if 'trap' in check['vm']:
        require(label == 'empty' and 'native_u32' not in check and check['vm']['trap']=='bounds',
                (key,'unexpected trap'))
        status,size = -4,0
    else:
        result = check['native_u32']
        require(type(result) is int and result == check['vm']['return_u32'] and 0 <= result < (1<<32),
                (key,'return mismatch'))
        capacity = MIB if wide else 8*MIB
        if result <= capacity:
            status,size = 0,result
        elif wide:
            status,size = (2 if result==0xffffffff else 3),0
        else:
            status,size = (3 if result==0xfffffffe else 2),0
    require(check['status'] == status and check['size'] == size and
            (size or check['sha256']==digest(b'')),(key,label,'filter differs'))
    return fixture(key,label,data,check)


def collect(raw, ledger, prior):
    labels = defaultdict(Counter)
    examples = []
    traps = []
    extra_checks = Counter()
    rows = [json.loads(line) for line in raw.splitlines()]
    flat = {r['path']:r for r in ledger if r['command'][0] in ('flat','exec-wide','bounded-flat')}
    require(len(ledger)==441 and len(flat)==420 and list(flat)==[r['path'] for r in rows],'incomplete inventory')
    paired = {item['path'] for item in prior['paired']['selected']}
    static = paired | {item['source'] for item in prior['baseline']}
    require(prior['compiler']==COMPILER and len(static)==82 and not static.intersection(flat) and
            paired == {r['path'] for r in ledger}.difference(flat),'source overlap')
    for r in rows:
        key = r['path']
        profile = r['profile']
        require(flat[key]['command'] == [profile] and len(bytes.fromhex(r['elf']))==32,'ABI mismatch')
        if profile == 'exec-wide':
            require(r['elf']==flat[key]['sha256'],'wide image mismatch')
        for (label,data),check in zip(cases(key),r['checks'],strict=True):
            kind = verify(key,profile,check,label,data)
            if kind:
                extra_checks[kind] += 1
            if label=='empty':
                labels[profile][str(check['status'])] += 1
                if check['status']==-4:
                    traps.append(key)
            else:
                examples.append(dict(path=key,case=label,comparison=kind,return_u32=check['native_u32']))
    nonempty = {c['path'] for c in examples}
    outcomes = sum(labels.values(),Counter())
    require(outcomes == {'0':101,'2':288,'3':22,'-4':9} and len(nonempty)==11 and len(examples)==20,
            'changed count')
    total = sum(len(r['checks']) for r in rows)
    scalars = total-len(traps)
    return dict(compiler=COMPILER,entries_sha256=digest(raw),ledger=LEDGER,static_report=STATIC,
                empty=dict(statuses=outcomes,profiles=labels,vm_bounds_and_sigill=traps),
                other_checks=dict(extra_checks),finite_packets=examples,
                counts=dict(entry_paths=len(flat),distinct_ordinary_elf=len({r['elf'] for r in rows}),
                            only_empty_paths=len(flat)-len(nonempty),nonempty_paths=len(nonempty),
                            nonempty_cases=len(examples),vm_cases=total,scalar_probes=scalars,
                            entry_processes=total+scalars,static_paths=len(static),
                            static_processes=prior['counts']['runs'],union_paths=len(static|flat.keys())))


def negative_checks(raw,ledger,prior):
    """Mutate only copies of the receipt. These checks never launch a child process."""
    tests = ['omitted-path','status','scalar-high-bit','skipped','trap-label','sdk-role','input','v2-output']
    for test in tests:
        rows = [json.loads(line) for line in raw.splitlines()]
        first = rows[0]['checks'][0]

        def case(label):
            return next(c for r in rows for c in r['checks'] if c['case']==label)

        if test == 'omitted-path':
            rows.pop()
        if test == 'status':
            first['status'] ^= 1
        if test == 'scalar-high-bit':
            first['native_u32'] ^= 1<<31
        if test == 'skipped':
            first['ran'] = False
        if test == 'trap-label':
            trap = next(c for r in rows for c in r['checks'] if 'trap' in c['vm'])
            trap['vm']['trap'] = 'user'
        if test == 'sdk-role':
            case('sdk-ping')['sha256'] = case('sdk-list')['sha256']
        if test == 'input':
            case('abc')['input_sha256'] = digest(b'abd')
        if test == 'v2-output':
            case('assembly-short')['sha256'] = case('assembly')['sha256']
        modified = b'\n'.join(json.dumps(r).encode() for r in rows)
        try:
            collect(modified,ledger,prior)
        except ValueError:
            continue
        raise ValueError('missed negative check '+test)
    return tests


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--entries',required=True,type=Path)
    p.add_argument('--ledger',required=True,type=Path)
    p.add_argument('--static',required=True,type=Path)
    args=p.parse_args()
    ledger = [json.loads(line) for line in pin(args.ledger,LEDGER).splitlines()]
    raw = args.entries.read_bytes()
    prior = json.loads(pin(args.static,STATIC))
    result = collect(raw,ledger,prior)
    result['rejected_receipt_changes'] = negative_checks(raw,ledger,prior)
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__ == '__main__':
    main()
