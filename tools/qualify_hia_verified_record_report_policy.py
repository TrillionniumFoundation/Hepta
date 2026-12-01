"""Independent execution of the native report continuation ABI and refusals."""
from pathlib import Path
import argparse, ctypes as C, hashlib, json, mmap, struct


def word(data, offset):
    return struct.unpack_from('<Q', data, offset)[0]


def request(mode=0, feedback=0, scalar=0, version=14, query=0, magic=b'HIAVRQ01'):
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

    def invoke(source, work=bytes(48), output_length=64, work_length=None):
        nonlocal calls
        calls += 1
        s = C.create_string_buffer(b'a'*16+source+b'b'*16)
        o = C.create_string_buffer(b'c'*16+b'\xa5'*64+b'd'*16)
        w = C.create_string_buffer(b'e'*16+work+b'f'*16)
        rc = int(entry(C.addressof(s)+16, len(source), C.addressof(o)+16, output_length,
                       C.addressof(w)+16, len(work) if work_length is None else work_length))
        assert s.raw[:16+len(source)+16] == b'a'*16+source+b'b'*16
        assert o.raw[:16] == b'c'*16 and o.raw[80:96] == b'd'*16
        assert w.raw[:16] == b'e'*16 and w.raw[16+len(work):32+len(work)] == b'f'*16
        return rc, o.raw[16:80], w.raw[16:16+len(work)]

    paths, pending = [], {}
    for version in (12, 14):
        for mode in range(8):
            choices = range(16) if mode == 3 else range(4) if mode in (2, 4, 5, 6) else range(2)
            for choice in choices:
                for elements in ((0, 1, 3) if mode >= 4 else (0,)):
                    work = bytes(48)
                    feedback = scalar = next_count = branch_count = yielded = 0
                    effects = []
                    for _ in range(1024):
                        rc, result, work = invoke(request(mode, feedback, scalar, version), work)
                        if rc == 0:
                            assert word(work, 32) == 2
                            break
                        assert rc == 1 and result[:8] == b'HIAVRE01' and word(result, 56) == 0
                        op = word(result, 8)
                        assert 128 <= op <= 152, op
                        args = [word(result, n) for n in (16, 24, 32, 40)]
                        effects.append([op, *args])
                        pending[(version, mode, word(work, 8))] = work
                        feedback, scalar = 1, 0
                        if op == 142:
                            scalar = int(next_count < elements)
                            next_count += scalar
                            branch_count = 0
                        elif op in (137, 138, 139, 140):
                            scalar = (choice >> branch_count) & 1
                            branch_count += 1
                        elif op == 149:
                            yielded += 1
                    else:
                        raise AssertionError('finite report ABI scenario did not terminate')
                    assert effects[0][0] == 152
                    if mode < 4:
                        assert effects[-1][0] == 148
                    else:
                        assert effects[-1][0] == 151 and next_count == elements
                    if mode == 0:
                        assert [r[0] for r in effects] == [152, 128, 129, 128, 128, 136, 145, 145, 145, 145, 148]
                    if mode == 1:
                        assert sum(r[0] == 150 for r in effects) == int(not (choice & 1))
                    if mode == 2:
                        assert sum(r[0] == 147 for r in effects) == 10
                        assert sum(r[0] == 136 for r in effects) == int(not (choice & 1))
                    if mode == 3:
                        assert sum(r[0] == 147 for r in effects) == 27
                        assert sum(r[0] == 135 for r in effects) == 2
                        assert sum(r[0] == 139 for r in effects) == 4
                    if mode == 4:
                        assert yielded == (elements if choice == 3 else 0)
                    if mode in (5, 6, 7):
                        assert yielded == elements
                    rc, result, after = invoke(request(mode, 1, 0, version), work)
                    assert rc == 0xffffffff and result == b'\xa5'*64 and after == work
                    paths.append(dict(version=version, mode=mode, choice=choice,
                                      elements=elements, yields=yielded, effects=effects))

    faults = []
    for (version, mode, node), before in pending.items():
        for stop_iteration in ((False, True) if mode >= 4 else (False,)):
            rc, result, work = invoke(request(mode, 2, 0, version), before)
            handler = []
            if mode >= 4:
                assert rc == 1 and word(result, 8) == 153
                handler.append(153)
                rc, result, work = invoke(request(mode, 1, int(stop_iteration), version), work)
                assert rc == 1 and word(result, 8) == (154 if stop_iteration else 155)
                handler.append(word(result, 8))
                rc, result, work = invoke(request(mode, 2, 0, version), work)
            assert rc == 2 and word(work, 32) == 3 and result == b'\xa5'*64
            rc, result, after = invoke(request(mode, 1, 0, version), work)
            assert rc == 0xffffffff and result == b'\xa5'*64 and after == work
            faults.append(dict(version=version, mode=mode, node=node,
                               stop_iteration=stop_iteration, handler=handler))

    throw_paths = []
    for version in (12, 14):
        for started in (False, True):
            for stop_iteration in (False, True):
                work, feedback, scalar = bytes(48), 0, 0
                effects = []
                for _ in range(12):
                    rc, result, work = invoke(request(9, feedback, scalar, version), work)
                    if rc == 2:
                        assert word(work, 32) == 3 and result == b'\xa5'*64
                        break
                    assert rc == 1
                    op = word(result, 8)
                    effects.append(op)
                    feedback = 2 if op in (154, 155) else 1
                    scalar = int(started) if op == 137 else int(stop_iteration) if op == 153 else 0
                else:
                    raise AssertionError('throw control did not terminate')
                expected = [152, 137] + ([153] if started else []) + [154 if started and stop_iteration else 155]
                assert effects == expected
                throw_paths.append(dict(version=version, started=started,
                                        stop_iteration=stop_iteration, effects=effects))

    invalid = []
    for offset, value in ((0, 0), (8, 10), (16, 3), (24, 2), (32, 0),
                          (32, 11), (32, 13), (32, 15), (40, 1)):
        source = bytearray(request())
        struct.pack_into('<Q', source, offset, value)
        invalid.append((bytes(source), bytes(48), 64, None))
    invalid += [(request()[:size], bytes(48), 64, None) for size in (0, 1, 8, 40, 47)]
    invalid += [(request()+b'\0', bytes(48), 64, None)]
    invalid += [(request(), bytes(48), size, None) for size in (0, 1, 8, 32, 63)]
    invalid += [(request(), bytes(48), 64, size) for size in (0, 1, 40, 47, 49)]
    invalid += [(request(feedback=1), bytes(48), 64, None),
                (request(scalar=1), bytes(48), 64, None)]
    for offset in range(0, 48, 8):
        work = bytearray(48)
        struct.pack_into('<Q', work, offset, 1)
        invalid.append((request(), bytes(work), 64, None))
    _, _, active = invoke(request())
    for offset, value in ((0, 0), (8, 0), (8, 255), (8, 1 << 32), (16, 1), (24, 12), (32, 2), (40, 1)):
        work = bytearray(active)
        struct.pack_into('<Q', work, offset, value)
        invalid.append((request(feedback=1), bytes(work), 64, None))
    for magic in (b'HIAVPQ01', b'HIAVHQ01', b'HIAVSQ01'):
        invalid.append((request(feedback=1, magic=magic), active, 64, None))
        _, _, foreign = invoke(request(magic=magic))
        invalid.append((request(feedback=1), foreign, 64, None))
    invalid += [(request(8, version=14), bytes(48), 64, None),
                (request(8, version=0, query=80), bytes(48), 64, None),
                (request(8, feedback=1, version=0), bytes(48), 64, None),
                (request(8, scalar=1, version=0), bytes(48), 64, None)]
    for source, work, outn, wn in invalid:
        rc, result, after = invoke(source, work, outn, wn)
        assert rc == 0xffffffff and result == b'\xa5'*64 and after == work

    expected = (
        'self', 'decode_internal_canonical', 'canonical_bytes', 'MAX_NODES',
        'MAX_DEPTH', 'max_nodes', 'max_depth', 'as_dict', 'document', 'exports',
        'frozenset', 'functions', 'all', 'params', 'returns', 'name', 'type', 'str',
        'SCALARS', 'verify_program', 'checked', 'core', 'original', 'structured_bytes',
        'input_sha256', 'sha256', 'schema', 'profile_for_schema', 'sorted',
        'scalar_entrypoints', 'core_sha256', 'input_schema', 'input_profile',
        'core_schema', 'core_profile', 'structured_elaboration_rechecked',
        'primitive_core_rechecked', 'source_ast_required', 'public_scalar_entrypoints',
        'data', 'profile', 'hepta.hia.program-verification.v1', 'ok',
        'program_sha256', 'normalization', 'normalization_report', 'WORD_BITS',
        'word_bits', 'len', 'functions_checked', 'sum', 'blocks', 'blocks_checked',
        'source_required', 'claims', 'typed_closed_ssa_checked',
        'linear_resources_and_loan_provenance_checked', 'whole_language_soundness_proved',
        'backend_refinement_proved', 'foreign_code_supported', 'escaping_loans_supported',
        'supports_feature', 'parameter_loan_returns', 'parameter_bound_loan_returns_supported',
        'concurrency_supported', 'nominal_products_and_enums_checked',
        'local_stored_loan_identity_checked', 'record_field_borrow_provenance_checked',
        'cooperative_task_protocol_checked', 'background_tasks_supported',
        'recursive_heap_adts_supported', 'recursive_chain', 'recursive_buffer_chains_supported',
        'preemptive_or_async_cancellation_supported', '.0', 'fn', 'p', 't', 'f',
        'generator raised StopIteration')
    literals = []
    for index, name in enumerate(expected):
        rc, result, after = invoke(request(8, version=0, query=index))
        raw_name = name.encode()
        assert rc == 3 and result[:8] == b'HIAVRL01' and after == bytes(48)
        assert word(result, 8) == len(raw_name)
        assert result[16:] == raw_name+bytes(48-len(raw_name))
        literals.append(name)
    report = dict(schema='hepta.verified-record-reports-abi.v1', passed=True,
                  image=dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()),
                  actual_native_calls=calls, paths=paths, throw_paths=throw_paths, fault_position_controls=faults,
                  refusal_controls=len(invalid), literals=literals,
                  original_record_wire_unchanged=True, source_output_workspace_canaries_preserved=True)
    (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True, calls=calls, paths=len(paths), throw_paths=len(throw_paths),
                          faults=len(faults), refusals=len(invalid), literals=len(literals))), flush=True)
    del entry, view
    mapping.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('image', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    qualify(args.image, args.output)
