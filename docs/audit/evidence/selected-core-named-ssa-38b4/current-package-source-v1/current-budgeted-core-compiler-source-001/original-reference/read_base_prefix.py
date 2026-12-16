"""Read an existing cold journal prefix as data; execute no project code."""
from pathlib import Path
import hashlib
import json
import os
import stat
import struct
import time
import traceback

HERE = Path(__file__).resolve().parent
OLD = Path('/workspace/scratch/38b49c2e4241/native-continuation-001/fullcold-original-001')
BASE = OLD / 'archive-inputs/qualification/base'
PLAN = OLD / 'archive-inputs/source/examples/hia_bootstrap/cold_plans/base.hiacases'
SOURCE = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-002/source/examples/hia_bootstrap/selfhost.hepta')
CANONICAL = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-002/author-attempt001/complete-original.core.json')
OUT = HERE / 'reference-base-prefix-001'
U64 = (1 << 64) - 1


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def capture(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    raw = path.read_bytes()
    after = path.lstat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    a, b = ({k: getattr(s, k) for k in fields} for s in (before, after))
    assert a == b and len(raw) == a['st_size']
    return raw, {'path': str(path), 'pin': pin(raw), 'physical': a}


def save(name, raw):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert path.read_bytes() == raw
    return {'path': name, **pin(raw)}


def q(raw, at=0):
    return struct.unpack_from('<Q', raw, at)[0]


def read_plan(raw):
    assert raw[:8] == b'HIAQPL01' and raw[16:32] == bytes(16)
    count, at, nodes = q(raw, 8), 32, []
    for index in range(count):
        op, target, argc, size = struct.unpack_from('<4Q', raw, at)
        end = at + 32 + argc * 8 + size
        assert 1 <= op <= 17 and argc <= 128 and size <= 1 << 20 and end <= len(raw)
        body = raw[at + 32:end]
        args = list(struct.unpack_from('<' + 'Q' * argc, body))
        nodes.append({'index': index, 'op': op, 'target': target, 'args': args,
                      'argc': argc, 'payload': body[argc * 8:], 'input': body, 'size': size})
        at = end
    assert at == len(raw)
    return nodes


def decode_chunk(raw):
    magic, size, payload, mode = struct.unpack_from('<4Q', raw)
    assert raw[:8] in (b'HIAQAZ01', b'HIAQAZ02')
    assert 1 <= size <= 65504 and len(raw) == payload + 32 and mode <= 2
    if mode == 0:
        assert size == payload
        return raw[32:]
    out, at = bytearray(), 32
    while at < len(raw):
        if mode == 1:
            assert len(raw) - at >= 8
            token = q(raw, at)
            amount, kind = token >> 1, token & 1
            at += 8
            assert amount > 0
            if kind == 0:
                assert amount <= len(raw) - at and amount <= size - len(out)
                out.extend(raw[at:at + amount]); at += amount
            else:
                assert len(raw) - at >= 8 and amount <= (size - len(out)) // 8
                word = raw[at:at + 8]; at += 8
                out.extend(word * amount)
        else:
            assert raw[:8] == b'HIAQAZ02' and len(raw) - at >= 3
            kind, amount = raw[at], int.from_bytes(raw[at + 1:at + 3], 'little')
            at += 3
            assert amount > 0 and amount <= size - len(out)
            if kind == 0:
                assert amount <= len(raw) - at
                out.extend(raw[at:at + amount]); at += amount
            else:
                assert kind == 1 and amount >= 8 and len(raw) - at >= 2
                distance = int.from_bytes(raw[at:at + 2], 'little'); at += 2
                assert 0 < distance <= len(out)
                pattern = bytes(out[-distance:])
                out.extend((pattern * ((amount + distance - 1) // distance))[:amount])
    assert at == len(raw) and len(out) == size
    return bytes(out)


def fingerprint(raw):
    value, at = 14695981039346656037, 0
    while len(raw) - at >= 8:
        value = ((value ^ q(raw, at)) * 1099511628211) & U64
        at += 8
    while at < len(raw):
        value = ((value ^ raw[at]) * 1099511628211) & U64
        at += 1
    return value


def chunks(raw):
    at, cache = 0, [None] * 8192
    while at < len(raw):
        assert len(raw) - at >= 32
        size, payload, mode = struct.unpack_from('<3Q', raw, at + 8)
        assert 1 <= size <= 65504
        if raw[at:at + 8] == b'HIAQAZ03':
            assert payload == 8 and mode == 3 and at + 40 <= len(raw)
            prior = q(raw, at + 32)
            assert prior < at and at - prior >= 64
            encoded = 32 + q(raw, prior + 16)
            assert encoded >= 64 and prior + encoded <= at and q(raw, prior + 8) == size
            body = raw[prior:prior + encoded]
            fp = fingerprint(body)
            assert cache[fp & 8191] == (fp, prior + 1, encoded)
            used = 40
        else:
            encoded = 32 + payload
            assert 1 <= payload <= 65504 and at + encoded <= len(raw)
            body, used = raw[at:at + encoded], encoded
            if encoded >= 64:
                fp = fingerprint(body)
                cache[fp & 8191] = (fp, at + 1, encoded)
        decoded = decode_chunk(body)
        assert len(decoded) == size
        yield decoded, at + used
        at += used


def result_parts(raw):
    assert raw[:8] == b'HIAQRR01' and len(raw) >= 64
    out, err, receipt, shared, mode, request, zero = struct.unpack_from('<7Q', raw, 8)
    assert zero == 0 and mode in (0, 1)
    assert len(raw) == 64 + out + err + receipt + shared + request
    cursor, parts = 64, []
    for length in (receipt, out, err, shared, request):
        parts.append(raw[cursor:cursor + length]); cursor += length
    return parts


def observe_prefix(journal, nodes, retained, source, canonical):
    handles, records, calls, publications = {}, [], [], []
    buffered, index, logical = bytearray(), 0, 0
    for decoded, consumed in chunks(journal):
        buffered.extend(decoded)
        while index < 147 and len(buffered) >= 64:
            header = struct.unpack_from('<8Q', buffered)
            assert buffered[:8] == b'HIAQJL01' and header[1] == index
            node = nodes[index]
            assert header[2:6] == (node['op'], node['target'], node['argc'], node['size'])
            total = 64 + len(node['input']) + header[6]
            if len(buffered) < total:
                break
            original = bytes(buffered[:total]); del buffered[:total]
            assert original[64:64 + len(node['input'])] == node['input'] and header[7] == 0
            raw = original[64 + len(node['input']):]
            op, target, args, payload = node['op'], node['target'], node['args'], node['payload']
            row = {'index': index, 'logical_offset': logical, 'op': op, 'target': target,
                   'args': args, 'payload': pin(payload), 'result': pin(raw), 'status': header[7]}
            if op == 1:
                row['input_role'] = payload.decode('ascii')
                if payload == b'source': assert raw == source
            elif op == 2:
                assert raw == payload
            elif op == 3:
                base, offset, count = args
                assert raw == handles[base][offset:None if count == U64 else offset + count]
            elif op == 4:
                assert raw == b''.join(handles[h] for h in args)
            elif op == 5:
                image, stdin = handles[args[0]], handles[args[1]]
                parts = result_parts(raw)
                receipt = parts[0]
                assert len(receipt) == 128 and receipt[:8] == b'HIASBR01'
                assert struct.unpack_from('<q', receipt, 8)[0] == 0
                assert q(receipt, 16) == 0 and q(receipt, 96) == 1 and q(receipt, 104) == 1 and q(receipt, 120) == 1
                assert parts[2] == b'' and args[4] == 0
                call = {'node': index, 'args': args, 'image': pin(image), 'stdin': pin(stdin),
                        'raw_result': pin(raw), 'receipt': pin(receipt), 'stdout': pin(parts[1]),
                        'stderr': pin(parts[2]), 'elapsed_ns': q(receipt, 112),
                        'exit_code': 0, 'request': pin(parts[4])}
                if stdin[:8] == b'HIAOBS02':
                    image_n, source_n, cap, work, fill, output_fd = struct.unpack_from('<6Q', stdin, 8)
                    assert len(stdin) == 56 + image_n + source_n
                    selected = stdin[56:56 + image_n]
                    actual_source = stdin[56 + image_n:]
                    assert actual_source == source and cap == work == 1 << 20
                    assert selected in (retained['B0.flat'], retained['B1.flat'], retained['B2.flat'])
                    call['actual_observer_frame'] = {'image': pin(selected), 'source': pin(actual_source),
                                                   'output_capacity': cap, 'workspace': work,
                                                   'fill': fill, 'output_fd': output_fd}
                if index in (43, 62, 80, 98, 116, 134):
                    for label, value in [('stdin', stdin), ('receipt', receipt), ('stdout', parts[1]), ('request', parts[4])]:
                        save('calls/' + str(index).zfill(4) + '.' + label, value)
                calls.append(call)
            elif op == 6:
                assert (handles[args[0]] != handles[args[1]]) == bool(args[2])
            elif op == 7:
                value = int.from_bytes(handles[args[0]][args[1]:args[1] + args[2]], 'little')
                assert value & args[4] == args[3]
            elif op == 10:
                assert raw == struct.pack('<Q', len(handles[args[0]]))
            elif op == 11:
                for h in args: del handles[h]
            elif op == 12:
                name = payload.decode('ascii')
                actual = handles[args[0]]
                assert name in retained and actual == retained[name]
                if name == 'seed.core.json': assert actual == canonical
                publications.append({'node': index, 'name': name, 'handle': args[0], 'actual_bytes_equal_retained_file': True, **pin(actual)})
            elif op == 14:
                assert raw == result_parts(handles[args[0]])[args[1]]
            else:
                raise AssertionError(('unexpected prefix operation', index, op))
            if target:
                handles[target] = raw
            records.append(row)
            index += 1; logical += total
        if index == 147:
            assert [x['name'] for x in publications] == ['seed.core.json', 'seed.reference-wire', 'B0.flat', 'B1.flat', 'B2.flat', 'B3.flat']
            assert retained['B1.flat'] == retained['B2.flat'] == retained['B3.flat']
            return {'records': records, 'calls': calls, 'publications': publications,
                    'complete_prefix_records': index, 'plan_nodes': len(nodes),
                    'complete_plan_or_cold_qualification_claimed': False,
                    'physical_bytes_consumed_to_prefix': consumed, 'logical_prefix_bytes': logical,
                    'additional_decoded_bytes_not_interpreted': len(buffered),
                    'all_prefix_input_bytes_match_plan': True, 'all_prefix_status_zero': True,
                    'actual_full_source_and_core_equal_current_939ff': True,
                    'retained_B1_B2_B3_complete_bytes_equal': True}
    raise AssertionError('original journal did not contain the complete first 147 records')


def main():
    OUT.mkdir(mode=0o700)
    started = time.monotonic_ns()
    before, errors = {}, []
    result = {'schema': 'hepta.current-core.original-reference-prefix-data.v1',
              'artifact_id': 16952804621, 'original_run': 49697254040,
              'original_overall_cold_passed': False, 'new_product_calls': 0,
              'target_executed': False, 'passed': False}
    try:
        paths = {'plan': PLAN, 'journal': BASE / 'evidence.hiaqj', 'source': SOURCE,
                 'canonical': CANONICAL, 'reader': Path(__file__).resolve()}
        for name in ('seed.core.json', 'seed.reference-wire', 'B0.flat', 'B1.flat', 'B2.flat', 'B3.flat'):
            paths[name] = BASE / name
        raws = {}
        for name, path in paths.items():
            raws[name], before[name] = capture(path)
        assert pin(raws['plan'])['git_blob'] == '280ca09032c9d2ec0a8052123b33b7703dfba6a0'
        assert pin(raws['journal'])['git_blob'] == '744125ae8780afaeca2db9dcea5bb4e1983fb88d'
        assert pin(raws['source'])['git_blob'] == '939ff2b759465793faab3d48725ef51a84fb9028'
        assert pin(raws['canonical'])['git_blob'] == 'aa9e47ca8e17fa67f7c6d16584a9ccc260e7e1ad'
        result.update(observe_prefix(raws['journal'], read_plan(raws['plan']), raws, raws['source'], raws['canonical']))
        result['passed'] = True
    except BaseException as error:
        result['exception'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        after = {}
        for name, row in before.items():
            try:
                _, after[name] = capture(Path(row['path']))
                if after[name] != row: errors.append({'input': name, 'error': 'input changed'})
            except BaseException as error:
                errors.append({'input': name, 'error': type(error).__name__ + ': ' + str(error)})
        result['input_before'] = before
        result['input_after'] = after
        result['after_errors'] = errors
        result['all_input_content_and_physical_identity_unchanged'] = not errors and before == after
        result['passed'] = result['passed'] and result['all_input_content_and_physical_identity_unchanged']
        result['elapsed_ns'] = time.monotonic_ns() - started
        result['result'] = save('RESULT.json', (json.dumps(result, indent=2, sort_keys=True) + '\n').encode())
        print(json.dumps({k: result.get(k) for k in ('passed', 'exception', 'complete_prefix_records', 'elapsed_ns', 'result')}))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
