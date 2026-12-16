"""Read only seven original construction journals to validate the new independent data parser."""
import hashlib, io, json, struct, time, traceback, zipfile
from pathlib import Path

def require(condition, message):
    if not condition:
        raise ValueError(message)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def parse_manifest(raw):
    require(raw[:8] == b'HIASXM01' and len(raw) >= 32, 'HIASXM header differs')
    count, version, reserved = struct.unpack_from('<3Q', raw, 8)
    require(version == 1 and reserved == 0 and count <= 20000, 'HIASXM extent differs')
    rows, offset = {}, 32
    for unused in range(count):
        require(len(raw) - offset >= 48, 'HIASXM entry header truncated')
        size, extent = struct.unpack_from('<2Q', raw, offset)
        require(0 < size <= 4096 and size <= len(raw) - offset - 48, 'HIASXM path extent differs')
        name = raw[offset + 48:offset + 48 + size].decode('ascii')
        require(name not in rows and not name.startswith('/')
                and all(part not in ('', '.', '..') for part in name.split('/')), 'unsafe HIASXM path')
        rows[name] = {'bytes': extent, 'sha256': raw[offset + 16:offset + 48].hex()}
        offset += 48 + size
    require(offset == len(raw) and list(rows) == sorted(rows), 'HIASXM complete ordering differs')
    return rows


def parse_plan(raw):
    require(raw[:8] == b'HIAQPL01' and len(raw) >= 32, 'HIAQPL header differs')
    count, first, second = struct.unpack_from('<3Q', raw, 8)
    require(first == second == 0 and count <= 1000000, 'HIAQPL reserved fields differ')
    rows, offset = [], 32
    for index in range(count):
        require(len(raw) - offset >= 32, 'HIAQPL node header truncated')
        operation, target, argc, size = struct.unpack_from('<4Q', raw, offset)
        require(1 <= operation <= 17 and target <= 4096 and argc <= 128 and size <= 1048576,
                'HIAQPL node bounds differ')
        end = offset + 32 + argc * 8 + size
        require(end <= len(raw), 'HIAQPL node input truncated')
        rows.append({'index': index, 'operation': operation, 'target': target, 'argc': argc,
            'payload_bytes': size, 'input': raw[offset + 32:end]})
        offset = end
    require(offset == len(raw), 'HIAQPL trailing bytes')
    return rows


def decode_journal_chunk(raw):
    require(33 <= len(raw) <= 65536 and raw[:8] in (b'HIAQAZ01', b'HIAQAZ02'), 'journal chunk header differs')
    size, extent, mode = struct.unpack_from('<3Q', raw, 8)
    require(1 <= size <= 65504 and extent == len(raw) - 32 and mode in (0, 1, 2),
            'journal chunk complete extent differs')
    if mode == 0:
        require(extent == size, 'literal journal chunk extent differs')
        return raw[32:]
    output, offset = bytearray(), 32
    if mode == 1:
        while offset < len(raw):
            require(len(raw) - offset >= 8, 'RLE token truncated')
            token = struct.unpack_from('<Q', raw, offset)[0]
            amount = token >> 1
            offset += 8
            require(amount > 0, 'zero RLE token')
            if token & 1:
                require(len(raw) - offset >= 8 and amount <= (size - len(output)) // 8,
                        'RLE word repetition extent differs')
                output.extend(raw[offset:offset + 8] * amount)
                offset += 8
            else:
                require(amount <= len(raw) - offset and amount <= size - len(output), 'RLE literal extent differs')
                output.extend(raw[offset:offset + amount])
                offset += amount
    else:
        require(raw[:8] == b'HIAQAZ02', 'LZ mode requires second journal format')
        while offset < len(raw):
            require(len(raw) - offset >= 3, 'LZ token truncated')
            token, amount = raw[offset], int.from_bytes(raw[offset + 1:offset + 3], 'little')
            offset += 3
            require(amount > 0 and amount <= size - len(output), 'LZ output extent differs')
            if token == 0:
                require(amount <= len(raw) - offset, 'LZ literal truncated')
                output.extend(raw[offset:offset + amount])
                offset += amount
            else:
                require(token == 1 and amount >= 8 and len(raw) - offset >= 2, 'LZ copy token differs')
                distance = int.from_bytes(raw[offset:offset + 2], 'little')
                offset += 2
                require(0 < distance <= len(output), 'LZ backward distance differs')
                period = bytes(output[-distance:])
                output.extend((period * ((amount + distance - 1) // distance))[:amount])
    require(offset == len(raw) and len(output) == size, 'complete journal chunk decoding differs')
    return bytes(output)


def chunk_fingerprint(raw):
    value, offset = 14695981039346656037, 0
    while len(raw) - offset >= 8:
        value = ((value ^ struct.unpack_from('<Q', raw, offset)[0]) * 1099511628211) & ((1 << 64) - 1)
        offset += 8
    for item in raw[offset:]:
        value = ((value ^ item) * 1099511628211) & ((1 << 64) - 1)
    return value


class CompleteJournal:
    def __init__(self, nodes):
        self.nodes = nodes
        self.header = bytearray()
        self.current = None
        self.records = []
        self.logical_bytes = 0

    def finish(self):
        current = self.current
        require(current['seen'] == current['input_bytes'] + current['result_bytes'], 'journal result truncated')
        row = {key: current[key] for key in ('index', 'operation', 'target', 'input_bytes', 'result_bytes', 'status')}
        row['result'] = {'bytes': current['result_bytes'], 'sha256': current['sha'].hexdigest(),
                         'git_blob': current['git'].hexdigest()}
        row['result_prefix'] = bytes(current['prefix']).hex()
        if current['operation'] == 5:
            prefix, suffix = bytes(current['prefix']), bytes(current['suffix'])
            require(len(prefix) >= 320 and prefix[:8] == b'HIAQRR01', 'native call result header differs')
            stdout, stderr, receipt, shared, mode, request, reserved = struct.unpack_from('<7Q', prefix, 8)
            require(reserved == 0 and mode in (0, 1) and request <= 65536
                    and 128 <= request <= len(suffix) and receipt >= 128
                    and 64 + stdout + stderr + receipt + shared + request == current['result_bytes'],
                    'native call result complete extent differs')
            request_raw = suffix[-request:]
            receipt_raw = prefix[64:64 + min(receipt, 256)]
            require((request_raw[:8], receipt_raw[:8]) == ((b'HIASUB01', b'HIASBR01') if mode == 0
                    else (b'HIACOW01', b'HIACOR01')), 'native call request/receipt mode differs')
            row['native_call'] = {'mode': mode, 'stdout_bytes': stdout, 'stderr_bytes': stderr,
                'receipt_bytes': receipt, 'shared_bytes': shared, 'request': pin(request_raw),
                'request_header': list(struct.unpack_from('<16Q', request_raw)),
                'receipt_header': list(struct.unpack_from('<16Q' if mode == 0 else '<32Q', receipt_raw)),
                'historical_complete_descendant_inventory_claimed': False}
        self.records.append(row)
        self.current = None

    def feed(self, raw):
        offset = 0
        self.logical_bytes += len(raw)
        while offset < len(raw):
            if self.current is None:
                size = min(64 - len(self.header), len(raw) - offset)
                self.header.extend(raw[offset:offset + size])
                offset += size
                if len(self.header) < 64:
                    continue
                require(self.header[:8] == b'HIAQJL01', 'logical journal record signature differs')
                index, operation, target, argc, payload, result, status = struct.unpack_from('<7Q', self.header, 8)
                require(index == len(self.records) and index < len(self.nodes) and status == 0,
                        'logical record index or native status differs')
                node = self.nodes[index]
                require((operation, target, argc, payload) == (node['operation'], node['target'], node['argc'], node['payload_bytes']),
                        'logical record does not match original complete plan node')
                require(result <= 1 << 30, 'logical result exceeds reader data envelope')
                self.current = {'index': index, 'operation': operation, 'target': target,
                    'input_bytes': argc * 8 + payload, 'result_bytes': result, 'status': status, 'seen': 0,
                    'sha': hashlib.sha256(), 'git': hashlib.sha1(b'blob ' + str(result).encode() + b'\0'),
                    'prefix': bytearray(), 'suffix': bytearray()}
                self.header.clear()
                if not self.current['input_bytes'] + result:
                    self.finish()
            else:
                current = self.current
                amount = min(current['input_bytes'] + current['result_bytes'] - current['seen'], len(raw) - offset)
                piece = raw[offset:offset + amount]
                first, last = current['seen'], current['seen'] + amount
                if first < current['input_bytes']:
                    extent = min(amount, current['input_bytes'] - first)
                    require(piece[:extent] == self.nodes[current['index']]['input'][first:first + extent],
                            'complete logical record input differs from fixed plan')
                if last > current['input_bytes']:
                    body = piece[max(0, current['input_bytes'] - first):]
                    current['sha'].update(body)
                    current['git'].update(body)
                    current['prefix'].extend(body[:max(0, 512 - len(current['prefix']))])
                    if current['operation'] == 5:
                        current['suffix'] = (current['suffix'] + body)[-65536:]
                current['seen'] = last
                offset += amount
                if last == current['input_bytes'] + current['result_bytes']:
                    self.finish()


def read_complete_journal(raw, nodes):
    replay = CompleteJournal(nodes)
    offset, chunks, backrefs = 0, 0, 0
    cache = [None] * 8192
    logical = hashlib.sha256()
    modes = {0: 0, 1: 0, 2: 0, 3: 0}
    while offset < len(raw):
        require(len(raw) - offset >= 32, 'physical journal chunk header truncated')
        size, payload, mode = struct.unpack_from('<3Q', raw, offset + 8)
        require(1 <= size <= 65504, 'physical chunk raw size differs')
        signature = raw[offset:offset + 8]
        if signature == b'HIAQAZ03':
            require(payload == 8 and mode == 3 and len(raw) - offset >= 40, 'journal backref extent differs')
            prior = struct.unpack_from('<Q', raw, offset + 32)[0]
            require(prior < offset and offset - prior >= 64 and raw[prior:prior + 8] in (b'HIAQAZ01', b'HIAQAZ02'),
                    'journal backref target differs')
            old_size, old_payload = struct.unpack_from('<2Q', raw, prior + 8)
            require(old_size == size and 32 <= old_payload <= 65504 and old_payload + 32 <= offset - prior,
                    'journal backref target complete extent differs')
            encoded = raw[prior:prior + old_payload + 32]
            fingerprint = chunk_fingerprint(encoded)
            require(cache[fingerprint & 8191] == (fingerprint, prior + 1, len(encoded)), 'journal backref cache identity differs')
            advance = 40
            backrefs += 1
        else:
            require(signature in (b'HIAQAZ01', b'HIAQAZ02') and 1 <= payload <= 65504
                    and payload + 32 <= len(raw) - offset, 'physical journal chunk extent differs')
            encoded = raw[offset:offset + payload + 32]
            if len(encoded) >= 64:
                fingerprint = chunk_fingerprint(encoded)
                cache[fingerprint & 8191] = (fingerprint, offset + 1, len(encoded))
            advance = len(encoded)
        decoded = decode_journal_chunk(encoded)
        require(len(decoded) == size, 'physical-to-logical journal chunk size differs')
        replay.feed(decoded)
        logical.update(decoded)
        modes[mode] += 1
        chunks += 1
        offset += advance
    require(offset == len(raw) and replay.current is None and not replay.header
            and len(replay.records) == len(nodes), 'complete journal records do not cover the full fixed plan')
    return {'journal': pin(raw), 'physical_bytes_consumed': offset, 'logical_bytes': replay.logical_bytes,
        'logical_sha256': logical.hexdigest(), 'chunks': chunks, 'backrefs': backrefs,
        'chunk_modes': modes, 'complete_records': len(replay.records), 'records': replay.records,
        'all_record_headers_and_full_inputs_match_complete_plan': True,
        'all_record_result_bytes_fully_hashed': True, 'all_record_native_statuses_zero': True,
        'historical_complete_descendant_inventory_claimed': False}

def main():
    root = Path('/tmp/hia-joint-native-source-domain-001')
    out = root / 'construct-wire-reader-control001'
    out.mkdir(mode=0o700)
    result = {'schema': 'hepta.audit.complete-construct-wire-reader-original-control.v1',
        'status': 'FAIL', 'target_calls': 0, 'new_native_execution_qualified': False,
        'historical_qualification_transferred': False, 'schema_control_prior_run': 49852873575}
    started = time.monotonic_ns()
    try:
        raw = Path('/tmp/runtime-vm-word-access-001/original-construct.zip').read_bytes()
        require(pin(raw) == {'bytes':111495575,'sha256':'4a30feab898b3b38bd45d228c84d85fc8ebd0c3c7331c533ce96219f2a29eb8a',
            'git_blob':'bc2adca859ca28cfd5a6b6d2a34a53b2340d65e8'}, 'fixed original schema artifact differs')
        plan_raw = (root/'cold-source-domain/source/examples/hia_bootstrap/cold_build_plans/build-plan.json').read_bytes()
        require(pin(plan_raw)['sha256'] == 'fa5a81fb76e97db9b20e279055fb9810dde00940ba100406bd6445345b1e1f9c', 'whole current plan spec differs')
        plan = json.loads(plan_raw)
        summaries = []
        with zipfile.ZipFile(io.BytesIO(raw)) as opened:
            report = json.loads(opened.read('build/qualification.json'))
            for stage, declared in zip(plan['stages'], report['stages']):
                require(stage['id'] == declared['id'] and stage['nodes'] == declared['nodes']
                    and stage['plan_sha256'] == declared['plan_sha256'], 'original/current plan static schema differs')
                plan_body = opened.read('export/run/source/' + stage['plan'])
                require(pin(plan_body)['sha256'] == stage['plan_sha256'] and len(plan_body) == stage['plan_bytes'], 'complete stage plan differs')
                nodes = parse_plan(plan_body)
                stem = 'build/toolchain/build-evidence/s' + str(stage['id'])
                journal = opened.read(stem + '/evidence.hiaqj')
                require(all(pin(journal)[key] == declared['journal'][key] for key in ('bytes','sha256')), 'whole recorded original journal differs')
                value = read_complete_journal(journal, nodes)
                require(value['complete_records'] == stage['nodes'], 'complete original node coverage differs')
                records = value.pop('records')
                (out/('STAGE_%s_RECORDS.json'%stage['id'])).write_text(json.dumps(records,sort_keys=True,indent=2)+'\n')
                value.update(stage=stage['id'], native_call_records=sum(row['operation']==5 for row in records))
                summaries.append(value)
                print(json.dumps({'stage':stage['id'],'records':len(records),'native_call_records':value['native_call_records']},sort_keys=True),flush=True)
        require(len(summaries)==7 and sum(row['complete_records'] for row in summaries)==5049, 'complete seven stage catalog differs')
        result.update(status='PASS',complete_original_journals=summaries,reader_source=pin(Path(__file__).read_bytes()))
    except BaseException:
        result['error']=traceback.format_exc()
    result['reader_elapsed_ns']=time.monotonic_ns()-started
    (out/'RESULT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps({key:result[key] for key in ('status','reader_elapsed_ns','error') if key in result},sort_keys=True),flush=True)
    return 0 if result['status']=='PASS' else 1

if __name__ == '__main__':
    raise SystemExit(main())
