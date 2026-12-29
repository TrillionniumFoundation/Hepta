"""Finite functional checks on repository inputs, using valid disjoint internal buffers."""
import ctypes as ct
from pathlib import Path
import json
import runpy
import struct
from plan import need


def triple(lib):
    fn=lib.f0
    fn.argtypes=(ct.c_void_p,ct.c_uint64)*3
    fn.restype=ct.c_uint32

    def call(raw,before=b'',seed=0):
        third=struct.pack('<Q',seed)
        pad=b'~'*32
        src,dst,aux=[ct.create_string_buffer(pad+x+pad) for x in (raw,before,third)]
        code=fn(ct.byref(src,32),len(raw),ct.byref(dst,32),len(before),ct.byref(aux,32),8)
        need(src.raw==pad+raw+pad+b'\0' and aux.raw==pad+third+pad+b'\0','input or seed write')
        need(dst.raw[:32]==pad and dst.raw[-33:]==pad+b'\0','output extent')
        return code,dst.raw[32:-33]
    return call


def scalar(lib,name):
    if 'hia_upstream_factorial' in name:
        fn=lib.target
        fn.argtypes=(ct.c_int32,ct.c_int32)
        fn.restype=ct.c_int32
        count=0
        for i in range(-128,129):
            for j in range(-16,17):
                if not j:
                    continue
                expected=i%abs(j) if 'mod_eucl' in name else i//j
                need(fn(i,j)==expected,'defined integer case')
                count+=1
        return count
    if name.endswith('/components.hepta'):
        f=lib.ascii_digit
        f.argtypes=(ct.c_uint8,)
        f.restype=ct.c_uint8
        for n in range(256):
            need(f(n)==int(48<=n<=57),'digit')
        return 256
    if name.endswith('/root_coin.hepta'):
        f=lib.root_action
        f.argtypes=(ct.c_uint32,ct.c_uint32)
        f.restype=ct.c_uint8
        values=[0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff]
        for a in values:
            for b in values:
                need(f(a,b)==(1 if a<b else 4),'threshold')
        return len(values)**2
    if name.endswith('/scalars.hepta'):
        f=lib.hia_region_fold
        f.argtypes=(ct.c_uint64,ct.c_uint64)
        f.restype=ct.c_uint64
        values=[0,1,2,2**32,2**63,2**64-1]
        for a in values:
            for b in values:
                need(f(a,b)==(a+b)%(2**64),'wrapping')
        return len(values)**2
    raise ValueError(name)


def cross_compiler(lib,name,fixtures):
    from hashlib import sha256
    manifest=(fixtures/'manifest.json').read_bytes()
    need(sha256(manifest).hexdigest()=='5c2151e00ae022e9cf19ed126111ea99557e22bbeaaa713f1e07d291737f918a',
         'fixture inventory')
    fn=lib.f0
    fn.argtypes=(ct.c_void_p,ct.c_uint64)*3
    fn.restype=ct.c_uint32
    count=0
    pad=b'~'*32
    for case,c in json.loads(manifest)['cases'].items():
        if c['compiler']!=name:
            continue
        raw=(fixtures/(case+'.in')).read_bytes()
        need(sha256(raw).hexdigest()==c['input_sha256'],'fixture input')
        x,y,z=[ct.create_string_buffer(pad+s+pad) for s in (raw,
            bytes([c['output_fill']])*c['output_capacity'],
            bytes([c['workspace_fill']])*c['workspace_capacity'])]
        n=fn(ct.byref(x,32),len(raw),ct.byref(y,32),c['output_capacity'],
             ct.byref(z,32),c['workspace_capacity'])
        need(n==c['expected_return'] and sha256(y.raw[32:32+n]).hexdigest()==c['expected_sha256'],
             'output '+case)
        need(x.raw==pad+raw+pad+b'\0' and all(buf.raw.startswith(pad) and
             buf.raw.endswith(pad+b'\0') for buf in (y,z)),'extent '+case)
        count+=1
    need(count in (2,8),'fixture count')
    return count


def controls(root,name,key,so,fixtures):
    lib=ct.CDLL(str(so))
    if key=='f0':
        return cross_compiler(lib,name,fixtures)
    if key=='scalar':
        return scalar(lib,name)
    fn=triple(lib)
    if key in ('count_lf','count_starts'):
        scan=runpy.run_path(str(root/'benchmarks/hia_source_scan/run.py'))
        for raw in (b'',b'\0\r\n',bytes(range(256)),b'\n'*scan['EXTENT'],'汉字🌐'.encode()):
            need(fn(raw)==(scan['oracle'](raw,key),b''),'scan')
        return 5
    if key in ('histogram','json_marks'):
        tasks=runpy.run_path(str(root/'experiments/hia_state_workloads/cases.py'))
        if key=='histogram':
            for raw in (b'',bytes(range(256))*3,b'\xff'*tasks['LIMIT']):
                expect=struct.pack('<256Q',*tasks['bins'](raw))
                need(fn(raw,bytes(2048))==(0,expect),'histogram')
            return 3
        for state in range(3):
            for byte in range(256):
                if state==2:
                    result,end=0,1
                elif state==1:
                    result,end={34:(2,0),92:(0,2)}.get(byte,(0,1))
                else:
                    result,end=(1,1) if byte==34 else ((byte if byte in b'{}[]:,' else 0),0)
                need(fn(bytes([byte]),b'X',state)==(end,bytes([result])),'JSON state')
        return 768
    folder=(root/name).parent
    if key=='patch_f32':
        cases=json.loads((folder/'SYNTHETIC_FIXTURE.json').read_bytes())['cases']
        for c in cases:
            need(fn(bytes.fromhex(c['patch_hex']),bytes.fromhex(c['payload_hex']))==
                 (c['status'],bytes.fromhex(c['expected_hex'])),'patch')
    elif key=='affine159_q96':
        cases=json.loads((folder.parent/'FIXTURE.private.json').read_bytes())['rows']
        for c in cases:
            code,data=fn(bytes.fromhex(c['input_hex']),b'\xa5'*232)
            need(not code and data[:200]==bytes.fromhex(c['expected_hex']),'affine')
    else:
        need(key in ('program_read_bias','program_maxmargin'),'unrecognized fixture')
        cases=json.loads((folder/'FIXTURE.private.json').read_bytes())['cases']
        for c in cases:
            need(fn(bytes.fromhex(c['input_hex']),b'\xa5'*c['output_length'])==
                 (c['expected_status'],bytes.fromhex(c['expected_hex'])),key)
    return len(cases)
