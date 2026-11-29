"""Execute the real policy image through all effect/error/ABI continuations."""
from pathlib import Path
import argparse, ctypes, hashlib, json, struct
from hepta.hia_json_preflight_native import NativeHiaJsonImage

BAD = 0xffffffff
EFFECTS = [
    (1,0,2,0,0), (2,3,0,4,1), (3,2,0,5,0), (3,1,0,6,0),
    (4,5,6,7,2), (5,6,0,0,0), (5,5,0,0,0), (6,4,7,8,0),
    (5,4,0,0,0), (5,7,0,0,0), (5,8,0,0,0),
]

def request(operation=0, feedback=0, query=0):
    return struct.pack('<8sQQQ', b'HIAECQ01', operation, feedback, query)

def qualify(image, output):
    output.mkdir(mode=0o700, exist_ok=False)
    raw = image.read_bytes()
    native = NativeHiaJsonImage(raw, hashlib.sha256(raw).hexdigest())
    rows = []
    def call(name, source, state, expected_status, expected_output=None, expected_state=None, out_n=64):
        s = ctypes.create_string_buffer(b'S'*16+source+b'S'*16, len(source)+32)
        o = ctypes.create_string_buffer(b'O'*16+b'\xa7'*out_n+b'O'*16, out_n+32)
        w = ctypes.create_string_buffer(b'W'*16+state+b'W'*16, len(state)+32)
        result = native._entry(ctypes.addressof(s)+16, len(source), ctypes.addressof(o)+16, out_n,
                               ctypes.addressof(w)+16, len(state))
        actual_o, actual_w = o.raw[16:-16], w.raw[16:-16]
        passed = (result == expected_status and s.raw == b'S'*16+source+b'S'*16
                  and o.raw[:16] == o.raw[-16:] == b'O'*16 and w.raw[:16] == w.raw[-16:] == b'W'*16
                  and actual_o == (b'\xa7'*out_n if expected_output is None else expected_output)
                  and actual_w == (state if expected_state is None else expected_state))
        row = {'name': name, 'status': result, 'expected_status': expected_status,
               'source_hex': source.hex(), 'state_before_hex': state.hex(),
               'output_after_hex': actual_o.hex(), 'state_after_hex': actual_w.hex(), 'passed': passed}
        rows.append(row)
        if not passed:
            save(False)
            raise AssertionError(row)
        return actual_w
    def save(passed):
        report = {'schema': 'hepta.core-exception-policy-qualification.v1', 'passed': passed,
                  'image_bytes': len(raw), 'image_sha256': hashlib.sha256(raw).hexdigest(),
                  'buffer_precondition': 'all source/output/work regions are disjoint', 'cases': rows}
        (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    zero = bytes(32)
    for i, literal in enumerate((b'code', b'__init__', b': ', b'E_HIA_PROGRAM', b'super')):
        flags = int(i in (0,1,4))
        expected = struct.pack('<8sQQQ', b'HIAECL01',len(literal),flags,i)+literal+bytes(32-len(literal))
        call('literal-'+str(i),request(1,0,i),b'preserve-work',3,expected)
    states = [zero]
    for i, effect in enumerate(EFFECTS):
        expected = struct.pack('<8sQQQQQQQ',b'HIAECE01',*effect,0,i)
        next_state = struct.pack('<8sQQQ',b'HIAECS01',i+1,i+1,0)
        states.append(call('effect-'+str(i),request(feedback=int(i>0)),states[-1],1,expected,next_state))
    complete = struct.pack('<8sQQQ',b'HIAECS01',12,11,0)
    call('complete',request(feedback=1),states[-1],0,expected_state=complete)
    call('terminal-cannot-resume',request(feedback=1),complete,BAD)
    for i in range(1,12):
        failed = struct.pack('<8sQQQ',b'HIAECS01',13,i,i)
        call('error-after-effect-'+str(i-1),request(feedback=2),states[i],2,expected_state=failed)
        call('failed-cannot-resume-'+str(i),request(feedback=1),failed,BAD)
        call('missing-feedback-'+str(i),request(),states[i],BAD)
        call('invalid-feedback-'+str(i),request(feedback=3),states[i],BAD)
    for n in range(32):
        call('short-request-'+str(n),request()[:n],zero,BAD)
        call('short-state-'+str(n),request(),zero[:n],BAD)
    for n in range(64):
        call('short-output-'+str(n),request(),zero,BAD,out_n=n)
    for at in (0,7,8,15,16,23,24,31):
        changed = bytearray(request());changed[at] ^= 0x80
        call('mutated-request-'+str(at),bytes(changed),zero,BAD)
    for at in range(32):
        changed = bytearray(zero);changed[at]=1
        call('mutated-fresh-state-'+str(at),request(),bytes(changed),BAD)
    call('long-request',request()+b'x',zero,BAD)
    call('long-state',request(),zero+b'x',BAD)
    call('literal-out-of-range',request(1,0,5),zero,BAD)
    call('literal-feedback-refused',request(1,1,0),zero,BAD)
    if image.read_bytes() != raw:
        raise AssertionError('image changed')
    save(True)
    print(json.dumps({'passed':True,'native_calls':len(rows)}),flush=True)

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();qualify(args.image,args.output)
