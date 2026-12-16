"""Decode retained object bytes as inert data; never load or execute them.

This closed instruction-framing reader accepts only listed x86-64 integer
forms. It recovers E8 positions from complete anchored function ranges, not
from byte search. Source-call order remains an explicit producer premise.
"""
import hashlib
import json
from pathlib import Path
import re
import struct

BASE = Path('/workspace/scratch/38b49c2e4241/platform-private-offset-001')
ROOT = Path(__file__).resolve().parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
        'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def parse_one(data, start):
    pos = start
    rex = None
    if 0x40 <= data[pos] <= 0x4f:
        rex = data[pos]
        pos += 1
    op = data[pos]
    pos += 1
    kind, operand = 'integer', {}

    def need(n):
        assert pos + n <= len(data), ('truncated', start, data[start:].hex())

    def immediate(n, signed=False):
        nonlocal pos
        need(n)
        value = int.from_bytes(data[pos:pos+n], 'little', signed=signed)
        pos += n
        return value

    def modrm():
        nonlocal pos
        byte = immediate(1)
        mode, reg, rm = byte >> 6, (byte >> 3) & 7, byte & 7
        sib = None
        if mode != 3 and rm == 4:
            sib = immediate(1)
        if mode == 0 and (rm == 5 or (sib is not None and (sib & 7) == 5)):
            immediate(4)
        elif mode == 1:
            immediate(1)
        elif mode == 2:
            immediate(4)
        return mode, reg, rm, sib

    if op == 0x0f:
        second = immediate(1)
        if second == 0x0b:
            assert rex is None
            kind = 'ud2'
        elif 0x80 <= second <= 0x8f:
            assert rex is None
            operand = {'displacement': immediate(4, True), 'condition': second - 0x80}
            kind = 'conditional-branch'
        elif 0x90 <= second <= 0x9f:
            assert rex is None
            mode, reg, rm, sib = modrm()
            assert mode == 3 and reg == 0 and rm <= 3
        elif second in (0xb6, 0xaf, 0x44, 0x45):
            modrm()
        else:
            raise ValueError(('unsupported two-byte opcode', start, rex, second))
    elif op in (0xe8, 0xe9):
        assert rex is None
        operand = {'displacement': immediate(4, True)}
        kind = 'direct-call' if op == 0xe8 else 'branch'
    elif op == 0xeb or 0x70 <= op <= 0x7f:
        assert rex is None
        operand = {'displacement': immediate(1, True)}
        kind = 'branch' if op == 0xeb else 'conditional-branch'
    elif 0xb8 <= op <= 0xbf:
        immediate(8 if rex is not None and rex & 8 else 4)
    elif op in (0x55, 0xc9, 0xc3, 0x90):
        assert rex is None
        kind = {0x55:'push',0xc9:'leave',0xc3:'return',0x90:'nop'}[op]
    elif op in (0x01, 0x09, 0x21, 0x29, 0x31, 0x39, 0x85, 0x88, 0x89, 0x8a, 0x8b, 0x8d):
        modrm()
    elif op in (0x80, 0x81, 0x83):
        mode, reg, rm, sib = modrm()
        assert reg in (0, 1, 4, 5, 6, 7)
        immediate(4 if op == 0x81 else 1)
    elif op in (0xc0, 0xc1, 0xd3):
        mode, reg, rm, sib = modrm()
        assert reg in (4, 5, 7)
        if op != 0xd3:
            immediate(1)
    elif op == 0xf7:
        mode, reg, rm, sib = modrm()
        assert reg in (0, 2, 3, 6, 7)
        if reg == 0:
            immediate(4)
    elif op == 0xc7:
        mode, reg, rm, sib = modrm()
        assert reg == 0
        immediate(4)
    elif op == 0x25:
        # Actual scalar normalization: AND rAX, sign-extended imm32.
        assert rex in (None, 0x48)
        immediate(4)
    else:
        raise ValueError(('unsupported opcode', start, rex, op, data[start:start+16].hex()))
    assert 0 < pos - start <= 15 and pos <= len(data)
    if kind in ('direct-call', 'branch', 'conditional-branch'):
        operand['target'] = pos + operand['displacement']
    return {'offset':start, 'width':pos-start, 'hex':data[start:pos].hex(), 'kind':kind, **operand}


def main():
    relation = json.loads((BASE/'attempt001/RESULT.json').read_bytes())
    raw_packet = (BASE/'recovered/actual/inline8724/02-frontend1/output.bin').read_bytes()
    assembly = (BASE/'recovered/actual/inline8724/02-frontend1/packet-assembly.hepta').read_bytes()
    raw_object = (BASE/'recovered/actual/inline8724/04-object1/output.bin').read_bytes()
    assert pin(raw_packet) == relation['packet_pin'] and pin(raw_object) == relation['object_pin']
    assert raw_packet.endswith(assembly)
    elf = struct.unpack_from('<16sHHIQQQIHHHHHH',raw_object)
    sections = [struct.unpack_from('<IIQQQQIIQQ',raw_object,elf[6]+64*i) for i in range(elf[12])]
    assert sections[1][4] == 64 and sections[1][5] == 263382 and sections[6][5] == 0
    text = raw_object[64:64+263382]
    funcs = {name:body for body,name in re.findall(r'^(fn (f\d+)\(.*?^end\n)',assembly.decode(),re.M|re.S)}
    order = list(funcs)
    assert order == relation['source_relation']['source_order']
    starts = relation['source_relation']['known_starts']
    fresh = dict(starts)
    rows=[]
    for name in ('f27','f30','f111'):
        following = order[order.index(name)+1]
        start,end = starts[name], starts[following]
        instructions=[]
        pos=start
        while pos<end:
            item=parse_one(text,pos)
            assert pos+item['width']<=end
            instructions.append(item)
            pos+=item['width']
        assert pos==end
        boundaries={x['offset'] for x in instructions}
        for item in instructions:
            if item['kind'] in ('branch','conditional-branch'):
                assert item['target'] in boundaries, (name,item)
        calls=[x for x in instructions if x['kind']=='direct-call']
        wanted=re.findall(r' = call\([^\n]*\) \{"function":"(f\d+)"\}',funcs[name])
        assert len(calls)==len(wanted)
        associations=[]
        for callee,item in zip(wanted,calls,strict=True):
            target=item['target']
            assert 0<=target<len(text)
            if callee in fresh:assert fresh[callee]==target,(name,callee,fresh[callee],item)
            else:fresh[callee]=target
            associations.append({'callee':callee,**item})
        rows.append({'function':name,'start':start,'end':end,'body_pin':pin(text[start:end]),
            'source_pin':pin(funcs[name].encode()),'instructions':instructions,'calls':associations})
    assert len(fresh)==64 and all(fresh[a]<fresh[b] for a,b in zip(order,order[1:]))
    result={'schema':'hepta.private-call-boundary-exploration.v1', 'passed':True,
        'parent_metadata_starts':60,'conditional_starts':64,'call_order_is_producer_premise':True,
        'new_target_executions':0,'new_lean_checks':0,'source_calls_matched':sum(len(x['calls']) for x in rows),
        'resolved':{name:{'start':fresh[name], 'end':fresh[order[order.index(name)+1]],
            'body_pin':pin(text[fresh[name]:fresh[order[order.index(name)+1]]])}
            for name in ('f32','f33','f34','f116')},'callers':rows}
    with (ROOT/'EXPLORATION.json').open('x') as handle:json.dump(result,handle,indent=2,sort_keys=True);handle.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='callers'},sort_keys=True))


if __name__=='__main__':
    main()
