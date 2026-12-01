"""Independent native replacement wire, branch observations and fault controls."""
from pathlib import Path
import argparse, ctypes as C, hashlib, itertools, json, mmap, struct


def word(raw, at): return struct.unpack_from('<Q', raw, at)[0]
def request(mode=0, feedback=0, scalar=0, version=14, query=0, magic=b'HIAVXQ01'):
    return struct.pack('<8s5Q', magic, mode, feedback, scalar, version, query)


def qualify(image, output):
    output.mkdir(mode=0o700, exist_ok=False)
    raw = image.read_bytes()
    mapping = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ|mmap.PROT_WRITE)
    mapping.write(raw)
    view = (C.c_ubyte*len(raw)).from_buffer(mapping)
    address = C.addressof(view)
    libc = C.CDLL(None, use_errno=True)
    libc.mprotect.argtypes = [C.c_void_p, C.c_size_t, C.c_int]
    if libc.mprotect(address, len(raw), mmap.PROT_READ|mmap.PROT_EXEC):
        raise OSError(C.get_errno(), 'mprotect')
    entry = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint64, C.c_void_p, C.c_uint64,
                       C.c_void_p, C.c_uint64)(address)
    calls = 0
    def invoke(source, work=bytes(48), outn=64, wn=None):
        nonlocal calls
        calls += 1
        s = C.create_string_buffer(b'a'*16+source+b'b'*16)
        o = C.create_string_buffer(b'c'*16+b'\xa5'*64+b'd'*16)
        w = C.create_string_buffer(b'e'*16+work+b'f'*16)
        rc = int(entry(C.addressof(s)+16, len(source), C.addressof(o)+16, outn,
                       C.addressof(w)+16, len(work) if wn is None else wn))
        assert s.raw[:16+len(source)+16] == b'a'*16+source+b'b'*16
        assert o.raw[:16] == b'c'*16 and o.raw[80:96] == b'd'*16
        assert w.raw[:16] == b'e'*16 and w.raw[16+len(work):32+len(work)] == b'f'*16
        return rc, o.raw[16:80], w.raw[16:16+len(work)]

    shapes = list(itertools.product(('normal', 'classvar', 'initvar'), (False, True),
                                    (False, True), (False, True)))
    scenarios = [[]] + [[shape] for shape in shapes]
    scenarios += [[('normal', True, False, False), ('classvar', False, True, True),
                   ('initvar', True, True, True), ('normal', True, False, False)],
                  [('normal', True, False, False), ('initvar', True, False, True)]]
    paths, pending = [], {}
    for version in (12, 14):
        for fields in scenarios:
            # This expected observation is an independent field-level model,
            # not an import of the source author's state table.
            expected_copies = expected_visits = 0
            expected_error = False
            for kind, init, changed, missing in fields:
                expected_visits += 1
                if kind == 'classvar': continue
                if not init:
                    if changed: expected_error = True; break
                    continue
                if not changed:
                    if kind == 'initvar' and missing: expected_error = True; break
                    expected_copies += 1
            work, feedback, scalar = bytes(48), 0, 0
            visited = copied = constructed = 0
            current = None
            last_global = None
            effects = []
            for _ in range(4096):
                rc, result, work = invoke(request(feedback=feedback, scalar=scalar, version=version), work)
                if rc in (0, 2):
                    assert rc == (2 if expected_error else 0)
                    assert word(work, 32) == (3 if expected_error else 2)
                    break
                assert rc == 1 and result[:8] == b'HIAVXE01' and word(result, 56) == 0
                op, a, b, c, d = [word(result, at) for at in (8, 16, 24, 32, 40)]
                assert op in (128, 129, 131, 133, 134, 135, 137, 138, 140,
                              141, 142, 145, 148, 152, *range(160, 166)), op
                effects.append([op, a, b, c, d])
                pending[(version, word(work, 8))] = work
                feedback, scalar = 1, 0
                if op == 142:
                    scalar = int(visited < len(fields))
                    if scalar: current = fields[visited]; visited += 1
                elif op == 128:
                    last_global = a
                    if a in (13, 20): assert a == (20 if version == 12 else 13)
                elif op == 138:
                    kind, init, changed, missing = current
                    assert last_global in (7, 10, 12)
                    scalar = int(kind == 'classvar' if last_global == 7 else
                                 kind == 'initvar' if last_global == 10 else missing)
                elif op == 137: scalar = int(current[1])
                elif op == 140: scalar = int(current[2])
                elif op == 160: copied += 1
                elif op == 161: constructed += 1
                elif op == 165: feedback = 2
            else: raise AssertionError('finite replacement scenario did not terminate')
            assert visited == expected_visits and copied == expected_copies
            assert constructed == int(not expected_error)
            assert [row[0] for row in effects[:2]] == [152, 152]
            assert effects[-1][0] == (165 if expected_error else 148)
            rc, result, after = invoke(request(feedback=1, version=version), work)
            assert rc == 0xffffffff and result == b'\xa5'*64 and after == work
            paths.append(dict(version=version, fields=fields, visited=visited, copied=copied,
                              constructor_calls=constructed, expected_error=expected_error, effects=effects))
    faults = []
    for (version, node), before in pending.items():
        rc, result, work = invoke(request(feedback=2, version=version), before)
        assert rc == 2 and word(work, 32) == 3 and result == b'\xa5'*64
        assert work[:32] == before[:32] and work[40:] == before[40:]
        rc, result, after = invoke(request(feedback=1, version=version), work)
        assert rc == 0xffffffff and result == b'\xa5'*64 and after == work
        faults.append(dict(version=version, node=node))
    invalid = []
    for offset, value in ((0, 0), (8, 2), (16, 3), (24, 2), (32, 0), (32, 11),
                          (32, 13), (32, 15), (40, 1)):
        source = bytearray(request()); struct.pack_into('<Q', source, offset, value)
        invalid.append((bytes(source), bytes(48), 64, None))
    invalid += [(request()[:n], bytes(48), 64, None) for n in (0, 1, 8, 40, 47)]
    invalid += [(request()+b'\0', bytes(48), 64, None)]
    invalid += [(request(), bytes(48), n, None) for n in (0, 1, 8, 32, 63)]
    invalid += [(request(), bytes(48), 64, n) for n in (0, 1, 40, 47, 49)]
    invalid += [(request(feedback=1), bytes(48), 64, None), (request(scalar=1), bytes(48), 64, None)]
    for offset in range(0, 48, 8):
        work = bytearray(48); struct.pack_into('<Q', work, offset, 1)
        invalid.append((request(), bytes(work), 64, None))
    _, _, active = invoke(request())
    for offset, value in ((0, 0), (8, 0), (8, 255), (8, 1 << 32), (16, 1), (24, 12), (32, 2), (40, 1)):
        work = bytearray(active); struct.pack_into('<Q', work, offset, value)
        invalid.append((request(feedback=1), bytes(work), 64, None))
    for magic in (b'HIAVPQ01', b'HIAVHQ01', b'HIAVSQ01', b'HIAVRQ01'):
        invalid.append((request(feedback=1, magic=magic), active, 64, None))
        _, _, foreign = invoke(request(magic=magic))
        invalid.append((request(feedback=1), foreign, 64, None))
    invalid += [(request(1, version=14), bytes(48), 64, None),
                (request(1, version=0, query=21), bytes(48), 64, None),
                (request(1, feedback=1, version=0), bytes(48), 64, None),
                (request(1, scalar=1, version=0), bytes(48), 64, None)]
    for source, work, outn, wn in invalid:
        rc, result, after = invoke(source, work, outn, wn)
        assert rc == 0xffffffff and result == b'\xa5'*64 and after == work
    names = ('self', 'changes', 'f', 'getattr', '_FIELDS', 'values', '_field_type',
             '_FIELD_CLASSVAR', 'init', 'name', '_FIELD_INITVAR', 'default', 'MISSING',
             'TypeError', 'field ', ' is declared with init=False, it cannot be ',
             'specified with replace()', 'InitVar ', ' must be specified with replace()',
             '__class__', 'ValueError')
    for index, name in enumerate(names):
        rc, result, after = invoke(request(1, version=0, query=index))
        assert rc == 3 and result[:8] == b'HIAVXL01' and after == bytes(48)
        assert word(result, 8) == len(name)
        assert result[16:] == name.encode()+bytes(48-len(name))
    report = dict(schema='hepta.verified-record-replacement-abi.v1', passed=True,
                  image=dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()),
                  actual_native_calls=calls, paths=paths, fault_controls=faults,
                  refusal_controls=len(invalid), literal_controls=len(names),
                  all_canaries_preserved=True, legacy_protocols_kept_separate=True)
    (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True, calls=calls, paths=len(paths), faults=len(faults),
                          refusals=len(invalid), literals=len(names))), flush=True)
    del entry, view
    mapping.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('image', 'output'): p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(); qualify(a.image, a.output)
