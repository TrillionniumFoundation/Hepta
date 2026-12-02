"""Independently execute the host generator wire, its effects and refusals."""
from pathlib import Path
import argparse, ctypes as C, hashlib, json, mmap, struct


def word(data, offset):
    return struct.unpack_from('<Q', data, offset)[0]


def request(mode=4, feedback=0, scalar=0, profile=1, query=0, magic=b'HIAVGQ01'):
    return struct.pack('<8s5Q', magic, mode, feedback, scalar, profile, query)


def qualify(image, output):
    output.mkdir(mode=0o700, exist_ok=False)
    raw = image.read_bytes()
    mapping = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    mapping.write(raw)
    view = (C.c_ubyte * len(raw)).from_buffer(mapping)
    address = C.addressof(view)
    libc = C.CDLL(None, use_errno=True)
    libc.mprotect.argtypes = [C.c_void_p, C.c_size_t, C.c_int]
    if libc.mprotect(address, len(raw), mmap.PROT_READ | mmap.PROT_EXEC):
        raise OSError(C.get_errno(), 'mprotect')
    entry = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint64, C.c_void_p, C.c_uint64,
                       C.c_void_p, C.c_uint64)(address)
    calls = 0

    def invoke(source, work=bytes(48), output_length=64, work_length=None):
        nonlocal calls
        calls += 1
        s = C.create_string_buffer(b'a' * 16 + source + b'b' * 16)
        o = C.create_string_buffer(b'c' * 16 + b'\xa5' * 64 + b'd' * 16)
        w = C.create_string_buffer(b'e' * 16 + work + b'f' * 16)
        rc = int(entry(C.addressof(s) + 16, len(source), C.addressof(o) + 16, output_length,
                       C.addressof(w) + 16, len(work) if work_length is None else work_length))
        assert s.raw[:16 + len(source) + 16] == b'a' * 16 + source + b'b' * 16
        assert o.raw[:16] == b'c' * 16 and o.raw[80:96] == b'd' * 16
        assert w.raw[:16] == b'e' * 16 and w.raw[16 + len(work):32 + len(work)] == b'f' * 16
        return rc, o.raw[16:80], w.raw[16:16 + len(work)]

    paths, pending, faults, throw_paths = [], {}, [], []
    for profile in (1, 2, 3):
        for mode in (4, 5, 6, 7):
            for choice in range(4):
                for elements in (0, 1, 3):
                    work = bytes(48)
                    feedback = scalar = consumed = branches = yields = 0
                    effects = []
                    for _ in range(1024):
                        rc, result, work = invoke(request(mode, feedback, scalar, profile), work)
                        if rc == 0:
                            assert word(work, 32) == 2
                            break
                        assert rc == 1 and result[:8] == b'HIAVGE01' and word(result, 56) == 0
                        op, a, b, c, d = [word(result, n) for n in (8, 16, 24, 32, 40)]
                        effects.append([op, a, b, c, d])
                        pending[(profile, mode, word(work, 8))] = work
                        feedback, scalar = 1, 0
                        if op == 142:
                            scalar = int(consumed < elements)
                            consumed += scalar
                            branches = 0
                        elif op in (137, 138, 140):
                            scalar = (choice >> branches) & 1
                            branches += 1
                        elif op == 149:
                            yields += 1
                        assert 128 <= op <= 152
                    else:
                        raise AssertionError('finite generator scenario did not terminate')
                    assert effects[0] == [152, 0, 74, 0, 0]
                    if profile == 2:
                        assert effects[1:4] == [[141, 0, 0, 62, 0], [145, 0, 0, 0, 0], [144, 62, 0, 0, 0]]
                    assert sum(row[0] == 141 and row[1] == 0 for row in effects) == int(profile == 2)
                    assert effects[-1][0] == 151 and consumed == elements
                    assert yields == (elements if mode != 4 or choice == 3 else 0)
                    rc, result, after = invoke(request(mode, 1, 0, profile), work)
                    assert rc == 0xffffffff and result == b'\xa5' * 64 and after == work
                    paths.append(dict(profile=profile, mode=mode, choice=choice, elements=elements,
                                      yields=yields, effects=effects))
        for started in (False, True):
            for stop in (False, True):
                work, feedback, scalar = bytes(48), 0, 0
                effects = []
                for _ in range(12):
                    rc, result, work = invoke(request(9, feedback, scalar, profile), work)
                    if rc == 2:
                        assert word(work, 32) == 3 and result == b'\xa5' * 64
                        break
                    assert rc == 1 and result[:8] == b'HIAVGE01'
                    op = word(result, 8)
                    effects.append(op)
                    feedback = 2 if op in (154, 155) else 1
                    scalar = int(started) if op == 137 else int(stop) if op == 153 else 0
                else:
                    raise AssertionError('throw scenario did not terminate')
                checks_stop = started or profile == 3
                assert effects == [152, 137] + ([153] if checks_stop else []) + [154 if checks_stop and stop else 155]
                throw_paths.append(dict(profile=profile, started=started, stop=stop, effects=effects))
    for (profile, mode, node), before in pending.items():
        for stop in (False, True):
            rc, result, work = invoke(request(mode, 2, 0, profile), before)
            assert rc == 1 and word(result, 8) == 153
            rc, result, work = invoke(request(mode, 1, int(stop), profile), work)
            assert rc == 1 and word(result, 8) == (154 if stop else 155)
            rc, result, work = invoke(request(mode, 2, 0, profile), work)
            assert rc == 2 and word(work, 32) == 3 and result == b'\xa5' * 64
            rc, result, after = invoke(request(mode, 1, 0, profile), work)
            assert rc == 0xffffffff and result == b'\xa5' * 64 and after == work
            faults.append(dict(profile=profile, mode=mode, node=node, stop=stop))
    invalid = []
    for offset, value in ((0, 0), *((8, n) for n in (0, 1, 2, 3, 10)), (16, 3), (24, 2),
                          *((32, n) for n in (0, 4, 11, 12, 13, 14, 2**64-1)), (40, 1)):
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
    for offset, value in ((0, 0), (8, 0), (8, 255), (8, 2**32), (16, 5), (24, 2), (32, 2), (40, 1)):
        work = bytearray(active); struct.pack_into('<Q', work, offset, value)
        invalid.append((request(feedback=1), bytes(work), 64, None))
    for magic in (b'HIAVPQ01', b'HIAVHQ01', b'HIAVSQ01', b'HIAVRQ01', b'HIAVXQ01'):
        invalid.append((request(feedback=1, magic=magic), active, 64, None))
        _, _, foreign = invoke(request(mode=0, profile=12, magic=magic))
        invalid.append((request(feedback=1), foreign, 64, None))
    invalid += [(request(8), bytes(48), 64, None), (request(8, profile=0, query=80), bytes(48), 64, None),
                (request(8, feedback=1, profile=0), bytes(48), 64, None), (request(8, scalar=1, profile=0), bytes(48), 64, None)]
    for source, work, outn, wn in invalid:
        rc, result, after = invoke(source, work, outn, wn)
        assert rc == 0xffffffff and result == b'\xa5' * 64 and after == work
    for query in range(80):
        rc, result, work = invoke(request(8, profile=0, query=query))
        old_rc, old_result, old_work = invoke(request(8, profile=0, query=query, magic=b'HIAVRQ01'))
        assert rc == old_rc == 3 and result[:8] == b'HIAVGL01'
        assert result[8:] == old_result[8:] and work == old_work == bytes(48)
    report = dict(schema='hepta.verified-record-host-generator-abi.v1', passed=True,
                  image=dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()),
                  actual_native_calls=calls, paths=paths, throw_paths=throw_paths, fault_controls=faults,
                  refusal_controls=len(invalid), literal_controls=80, all_canaries_preserved=True,
                  existing_wire_guards_unchanged=True)
    (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True, calls=calls, paths=len(paths), throws=len(throw_paths),
                          faults=len(faults), refusals=len(invalid))), flush=True)
    del entry, view
    mapping.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    qualify(args.image, args.output)
