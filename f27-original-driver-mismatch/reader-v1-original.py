"""Decode only original artifact bytes and exact frozen plan bytes; never execute artifacts."""
from pathlib import Path
import base64
import hashlib
import importlib.util
import json
import struct
import time
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent
RAW_ROOT = Path('/tmp/hia-current-original-failures-a0c846c577cc')
PLAN_ROOT = Path('/workspace/scratch/a0c846c577cc/d27-original-derivation-v1/original-plan-git')
OUT = Path('/tmp/hia-f27-cold-failure-decoded-a0c846c577cc-v1')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def q(raw, at, n=1):
    assert 0 <= at <= len(raw) and 8*n <= len(raw)-at
    return struct.unpack_from('<'+'Q'*n, raw, at)


def plain_chunk(raw):
    assert 33 <= len(raw) <= 65536
    magic, size, payload, mode = q(raw, 0, 4)
    assert raw[:8] in (b'HIAQAZ01', b'HIAQAZ02') and 0 < size <= 65504
    assert payload == len(raw)-32 and mode <= 2
    encoded = raw[32:]
    if mode == 0:
        assert payload == size
        return encoded
    out = bytearray()
    pos = 0
    while pos < len(encoded):
        if mode == 1:
            token, = q(encoded, pos)
            pos += 8
            amount = token >> 1
            assert amount > 0
            if token & 1:
                assert len(encoded)-pos >= 8 and amount <= (size-len(out))//8
                out.extend(encoded[pos:pos+8]*amount)
                pos += 8
            else:
                assert amount <= len(encoded)-pos and amount <= size-len(out)
                out.extend(encoded[pos:pos+amount])
                pos += amount
        else:
            assert raw[:8] == b'HIAQAZ02' and len(encoded)-pos >= 3
            token = encoded[pos]
            amount = int.from_bytes(encoded[pos+1:pos+3], 'little')
            pos += 3
            assert amount > 0 and amount <= size-len(out)
            if token == 0:
                assert amount <= len(encoded)-pos
                out.extend(encoded[pos:pos+amount])
                pos += amount
            else:
                assert token == 1 and amount >= 8 and len(encoded)-pos >= 2
                distance = int.from_bytes(encoded[pos:pos+2], 'little')
                pos += 2
                assert 0 < distance <= len(out)
                seed = bytes(out[-distance:])
                out.extend((seed*((amount+distance-1)//distance))[:amount])
    assert pos == len(encoded) and len(out) == size
    return bytes(out)


def decode_chunks(raw):
    rows = []
    boundaries = {}
    out = bytearray()
    pos = 0
    while pos < len(raw):
        assert len(raw)-pos >= 32
        magic, size, payload, mode = q(raw, pos, 4)
        end = pos+32+payload
        assert end <= len(raw) and 0 < size <= 65504
        chunk = raw[pos:end]
        backref = None
        if chunk[:8] == b'HIAQAZ03':
            assert mode == 3 and payload == 8
            backref, = q(chunk, 32)
            assert backref in boundaries and backref < pos
            old_end, old_size, old_pin = boundaries[backref]
            assert old_size == size and raw[backref:backref+8] != b'HIAQAZ03'
            original = raw[backref:old_end]
            assert pin(original) == old_pin
            decoded = plain_chunk(original)
        else:
            decoded = plain_chunk(chunk)
        assert len(decoded) == size
        rows.append({'encoded_offset': pos, 'decoded_offset': len(out),
                     'encoded': pin(chunk), 'decoded': pin(decoded), 'mode': mode,
                     'magic': chunk[:8].decode('ascii'), 'backref': backref})
        boundaries[pos] = (end, size, pin(chunk))
        out.extend(decoded)
        pos = end
    assert pos == len(raw)
    return bytes(out), rows


def read_plan(name):
    response = json.loads((PLAN_ROOT/name).read_bytes())
    raw = base64.b64decode(response['content'].replace('\n', ''), validate=True)
    assert pin(raw)['git_blob'] == response['sha'] and raw[:8] == b'HIAQPL01'
    count, a, b = q(raw, 8, 3)
    assert a == b == 0
    pos = 32
    rows = []
    for ordinal in range(count):
        op, ident, argc, size = q(raw, pos, 4)
        start = pos
        pos += 32
        args = q(raw, pos, argc)
        pos += argc*8
        assert size <= len(raw)-pos
        data = raw[pos:pos+size]
        pos += size
        rows.append({'ordinal': ordinal, 'op': op, 'id': ident, 'args': list(args),
                     'data': data, 'raw': raw[start:pos], 'offset': start})
    assert pos == len(raw)
    return raw, rows


def record_view(row):
    return {k: pin(v) if k in ('data', 'raw', 'result') else v for k,v in row.items()}


def read_journal(decoded, plan):
    records = []
    handles = {}
    pos = 0
    while pos < len(decoded):
        start = pos
        magic, seq, op, ident, argc, size, result_size, status = q(decoded, pos, 8)
        assert decoded[pos:pos+8] == b'HIAQJL01' and seq == len(records)
        assert seq < len(plan)
        pos += 64
        args = list(q(decoded, pos, argc)); pos += argc*8
        assert size <= len(decoded)-pos
        data = decoded[pos:pos+size]; pos += size
        assert result_size <= len(decoded)-pos
        result = decoded[pos:pos+result_size]; pos += result_size
        expected = plan[seq]
        assert (op, ident, args, data) == (expected['op'], expected['id'], expected['args'], expected['data'])
        row = {'ordinal':seq, 'op':op, 'id':ident, 'args':args, 'data':data,
               'result':result, 'status':status, 'offset':start, 'raw':decoded[start:pos]}
        if op == 5:
            assert result[:8] == b'HIAQRR01'
            stdout, stderr, receipt, shared, owner_kind, request, reserved = q(result,8,7)
            assert reserved == 0 and owner_kind <= 1
            assert len(result) == 64+stdout+stderr+receipt+shared+request
            at = 64
            parts={}
            for name, size_ in (('receipt',receipt),('stdout',stdout),('stderr',stderr),('shared',shared),('request',request)):
                parts[name] = pin(result[at:at+size_]); at += size_
            row['process']={'owner_kind':owner_kind,'parts':parts}
        if ident:
            assert ident not in handles
            handles[ident]=row
        if op == 11:
            for ident_ in args:
                assert ident_ in handles
                del handles[ident_]
        records.append(row)
    assert pos == len(decoded)
    return records, handles


def main():
    started=time.monotonic_ns()
    OUT.mkdir(exist_ok=True)
    inventory=json.loads((RAW_ROOT/'f27-inventory.json').read_bytes())
    zipped=(RAW_ROOT/'f27-verified-native-cold-evidence-original.zip').read_bytes()
    assert len(zipped)==inventory['size'] and pin(zipped)['sha256']==inventory['sha256']
    report={'schema':'hepta.f27.original-cold-failure-journal-reader.v1','native_executed':False,
            'artifact':{k:v for k,v in inventory.items() if k!='members'},'stages':[]}
    with zipfile.ZipFile(RAW_ROOT/'f27-verified-native-cold-evidence-original.zip') as z:
        expected={x['name']:x for x in inventory['members']}
        assert set(z.namelist())==set(expected)
        for name in z.namelist():
            data=z.read(name); row=expected[name]
            assert pin(data)=={'bytes':row['size'],'sha256':row['sha256'],'git_blob':row['git_blob']}
            assert '%08x'%(zlib.crc32(data)&0xffffffff)==row['crc32']
        for stage,name in enumerate(('00-semantic-roots.json','01-orchestration.json')):
            raw_plan,plan=read_plan(name)
            member=f'verified-native-cold.native-cold/toolchain/build-evidence/s{stage}/evidence.hiaqj'
            raw=z.read(member)
            decoded,chunks=decode_chunks(raw)
            records,handles=read_journal(decoded,plan)
            (OUT/f's{stage}.decoded.bin').write_bytes(decoded)
            (ROOT/f's{stage}-chunks.json').write_text(json.dumps(chunks,indent=2,sort_keys=True)+'\n')
            (ROOT/f's{stage}-records.json').write_text(json.dumps([record_view(r) for r in records],indent=2,sort_keys=True)+'\n')
            last=records[-1]
            detail={'stage':stage,'journal':pin(raw),'plan':pin(raw_plan),'decoded':pin(decoded),
                    'chunks':len(chunks),'plan_nodes':len(plan),'completed_records':len(records),
                    'all_completed_records_exact_original_plan_inputs':True,'last_record':record_view(last)}
            receipt_name=member.removesuffix('evidence.hiaqj')+'driver.receipt'
            if receipt_name in expected:
                receipt=z.read(receipt_name)
                assert receipt[:8]==b'HIAQOK01' and len(receipt)==64
                assert q(receipt,8,3)==(len(plan),len(raw_plan),len(raw))
                assert receipt[32:]==hashlib.sha256(raw).digest() and len(records)==len(plan)
                detail['complete_driver_receipt']=pin(receipt)
            if len(records)<len(plan):
                pending=plan[len(records)]
                detail['first_unjournaled_plan_node']=record_view(pending)
                operands=[]
                if pending['op']==6:
                    for ident in pending['args'][:2]:
                        row=handles[ident]
                        operands.append(record_view(row))
                        (OUT/f's{stage}-compare-handle-{ident}.bin').write_bytes(row['result'])
                    detail['pending_comparison_results_equal']=handles[pending['args'][0]]['result']==handles[pending['args'][1]]['result']
                detail['pending_live_operand_records']=operands
            report['stages'].append(detail)
        owner_raw=z.read('verified-native-cold.native-cold/toolchain/process-owner.receipt')
        spec=importlib.util.spec_from_file_location('original_owner_decoder','/workspace/scratch/a0c846c577cc/d27-original-derivation-v1/decode_cold_receipts.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        report['owner']=module.decode_owner(owner_raw)
    report['elapsed_ns']=time.monotonic_ns()-started
    (ROOT/'original-failure-decoded.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(report,sort_keys=True))


if __name__=='__main__':main()
