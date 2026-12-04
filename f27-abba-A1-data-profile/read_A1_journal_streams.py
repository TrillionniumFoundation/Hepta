"""Bounded, data-only reading of existing A1 journals. No artifact execution."""
from pathlib import Path
from collections import Counter, OrderedDict
import argparse
import base64
import hashlib
import json
import os
import stat
import struct
import tempfile
import time

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f27-paired-cold-a0c846c577cc-v1')
SOURCE = BASE/'worktrees/A1'
NATIVE = BASE/'results/A1/runtime/hia-cold.native-cold'
INVENTORY_SHA = 'cf482d6b75001c9d68998cce9b72bd990a88de4c7754520eb39e2b7ce78dc24a'
PHASE_SHA = 'f30ebe35c532e6cc2b363770154ac266baadb767fe8f98dbc995a792b0bad4ec'
TREE = '58c0fd66fe006cba4925273971bec23b716a371f'
HEAD = '4cbb60195bc18eb7c9d82d08a5813b2e6b3de64f'
STAMP_FIELDS = ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def stamp(value):
    return tuple(getattr(value, field) for field in STAMP_FIELDS)


def read_fixed(path, limit=268435456):
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= limit
        with os.fdopen(fd,'rb',closefd=False) as opened:
            raw = opened.read(before.st_size+1)
        assert len(raw) == before.st_size
        assert stamp(before) == stamp(os.fstat(fd)) == stamp(path.lstat())
        return raw
    finally:
        os.close(fd)


def tree_id(rows):
    top = {}
    for row in rows:
        parts = row['path'].split('/')
        assert all(part not in ('','.','..') for part in parts)
        assert row['mode'] in ('100644','100755')
        node = top
        for part in parts[:-1]:
            node = node.setdefault(part,{})
        assert parts[-1] not in node
        node[parts[-1]] = row['mode'],row['git_blob']
    def encode(node):
        entries = []
        for name,value in node.items():
            mode,oid = ('40000',encode(value)) if isinstance(value,dict) else value
            entries.append((name.encode()+(b'/' if mode=='40000' else b''),
                            mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)))
        raw = b''.join(value for _,value in sorted(entries))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return encode(top)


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

class DecodedEnd(Exception):
    pass


class EncodedJournal:
    """At most 64 decoded frames in memory; result bodies remain streamed."""
    def __init__(self,path,expected=None):
        self.path = path
        self.fd = os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
        self.before = os.fstat(self.fd)
        assert stat.S_ISREG(self.before.st_mode) and self.before.st_nlink == 1
        if expected is not None:
            for name,field in (('bytes','st_size'),('dev','st_dev'),('ino','st_ino'),
                               ('mtime_ns','st_mtime_ns'),('ctime_ns','st_ctime_ns'),('nlink','st_nlink')):
                assert expected[name] == getattr(self.before,field),(path,name)
        self.file = os.fdopen(self.fd,'rb',closefd=False)
        self.size = self.before.st_size
        self.raw_sha = hashlib.sha256()
        self.raw_git = hashlib.sha1(b'blob '+str(self.size).encode()+b'\0')
        self.decoded_sha = hashlib.sha256()
        self.boundaries = {}
        self.cache = OrderedDict()
        self.modes = Counter()
        self.encoded_position = self.decoded_bytes = self.chunk_count = self.consumed = 0
        self.physical_partial = None
        self.buffer = b''
        self.buffer_at = 0
        self.ended = False

    def raw_read(self,n):
        data = self.file.read(n)
        assert len(data) == n
        self.raw_sha.update(data)
        self.raw_git.update(data)
        self.encoded_position += n
        return data

    def cache_put(self,offset,decoded):
        self.cache[offset] = decoded
        self.cache.move_to_end(offset)
        while len(self.cache)>64:
            self.cache.popitem(last=False)

    def next_chunk(self):
        if self.ended or self.encoded_position == self.size:
            self.ended = True
            raise DecodedEnd
        start = self.encoded_position
        if self.size-start < 32:
            tail = self.raw_read(self.size-start)
            self.physical_partial = {'offset':start,'kind':'partial_header','available':pin(tail)}
            self.ended = True
            raise DecodedEnd
        header = self.raw_read(32)
        magic,decoded_size,payload,mode = q(header,0,4)
        assert header[:8] in (b'HIAQAZ01',b'HIAQAZ02',b'HIAQAZ03')
        assert 0 < decoded_size <= 65504 and payload <= 65504 and mode <= 3
        if payload > self.size-self.encoded_position:
            tail = self.raw_read(self.size-self.encoded_position)
            self.physical_partial = {'offset':start,'kind':'partial_payload','header_hex':header.hex(),
                                     'declared_payload':payload,'available':pin(header+tail)}
            self.ended = True
            raise DecodedEnd
        encoded = header+self.raw_read(payload)
        if header[:8] == b'HIAQAZ03':
            assert mode == 3 and payload == 8
            backref, = q(encoded,32)
            assert backref in self.boundaries and backref < start
            old_end,old_size,old_sha,old_magic = self.boundaries[backref]
            assert old_size == decoded_size and old_magic != b'HIAQAZ03'
            if backref in self.cache:
                decoded = self.cache[backref]
                self.cache.move_to_end(backref)
            else:
                original = os.pread(self.fd,old_end-backref,backref)
                assert len(original) == old_end-backref and hashlib.sha256(original).hexdigest() == old_sha
                decoded = plain_chunk(original)
                self.cache_put(backref,decoded)
        else:
            decoded = plain_chunk(encoded)
            self.cache_put(start,decoded)
        assert len(decoded) == decoded_size
        self.boundaries[start] = (self.encoded_position,decoded_size,hashlib.sha256(encoded).hexdigest(),header[:8])
        self.chunk_count += 1
        self.modes[str(mode)] += 1
        self.decoded_bytes += len(decoded)
        self.decoded_sha.update(decoded)
        self.buffer,self.buffer_at = decoded,0

    def consume(self,n,callback):
        left = n
        while left:
            if self.buffer_at == len(self.buffer):
                self.next_chunk()
            take = min(left,len(self.buffer)-self.buffer_at)
            block = self.buffer[self.buffer_at:self.buffer_at+take]
            callback(block)
            self.buffer_at += take
            self.consumed += take
            left -= take

    def read(self,n):
        assert n <= 65536
        chunks = []
        self.consume(n,chunks.append)
        return b''.join(chunks)

    def close_report(self):
        assert self.ended and self.encoded_position == self.size
        assert stamp(self.before) == stamp(os.fstat(self.fd)) == stamp(self.path.lstat())
        self.file.close()
        os.close(self.fd)
        return {'encoded':{'bytes':self.size,'sha256':self.raw_sha.hexdigest(),'git_blob':self.raw_git.hexdigest()},
                'decoded_complete_chunks_bytes':self.decoded_bytes,'decoded_complete_chunks_sha256':self.decoded_sha.hexdigest(),
                'physical_complete_chunks':self.chunk_count,'modes':dict(self.modes),'partial_physical_chunk':self.physical_partial,
                'complete_original_encoded_file_read':True,'full_nine_field_identity_unchanged':True,
                'maximum_decoded_frames_cached':64}


class Plan:
    def __init__(self,raw):
        assert raw[:8] == b'HIAQPL01' and len(raw)>=32
        self.count,a,b = q(raw,8,3)
        assert a == b == 0
        self.raw,self.at,self.sequence = raw,32,0

    def peek(self):
        if self.sequence == self.count:
            assert self.at == len(self.raw)
            return None
        op,ident,argc,size = q(self.raw,self.at,4)
        args_start = self.at+32
        assert argc <= (len(self.raw)-args_start)//8
        args = q(self.raw,args_start,argc)
        data_start = args_start+argc*8
        assert size <= len(self.raw)-data_start
        end = data_start+size
        return {'sequence':self.sequence,'op':op,'id':ident,'args':args,'argc':argc,'data_size':size,
                'data':self.raw[data_start:end],'body':self.raw[args_start:end],'offset':self.at,'end':end}

    def advance(self,row):
        assert row['sequence'] == self.sequence
        self.at,self.sequence = row['end'],self.sequence+1


def view_plan(row):
    if row is None:
        return None
    return {key:(pin(value) if key in ('data','body') else value) for key,value in row.items()}


def consume_part(stream,n,record_hash,result_hash,capture_limit=0,expected=None):
    sha = hashlib.sha256()
    git = hashlib.sha1(b'blob '+str(n).encode()+b'\0')
    position = 0
    capture = bytearray()
    def take(raw):
        nonlocal position
        if expected is not None:
            assert raw == expected[position:position+len(raw)]
        sha.update(raw);git.update(raw);record_hash.update(raw)
        if result_hash is not None:
            result_hash.update(raw)
        if len(capture)<capture_limit:
            capture.extend(raw[:capture_limit-len(capture)])
        position += len(raw)
    stream.consume(n,take)
    return {'bytes':n,'sha256':sha.hexdigest(),'git_blob':git.hexdigest()},bytes(capture)


def semantic_prefix(path,plan_raw,expected=None,global_deadline=None,process_output=None):
    plan = Plan(plan_raw)
    stream = EncodedJournal(path,expected)
    handles,operations,statuses = {},Counter(),Counter()
    records = calls = ordinary_elapsed_ns = 0
    earliest_start = latest_end = None
    partial = None
    last = []
    current = None
    while True:
        current = plan.peek()
        record_start = stream.consumed
        try:
            header = stream.read(64)
            assert current is not None
            magic,seq,op,ident,argc,size,result_size,status = q(header,0,8)
            assert header[:8] == b'HIAQJL01' and seq == records
            assert (op,ident,argc,size) == (current['op'],current['id'],current['argc'],current['data_size'])
            record_hash = hashlib.sha256(header)
            consume_part(stream,len(current['body']),record_hash,None,expected=current['body'])
            result_hash = hashlib.sha256()
            process = None
            prefix = b''
            if op == 5:
                assert result_size >= 64
                result_header = stream.read(64)
                record_hash.update(result_header);result_hash.update(result_header)
                assert result_header[:8] == b'HIAQRR01'
                stdout,stderr,receipt,shared,owner_kind,request,reserved = q(result_header,8,7)
                assert reserved == 0 and owner_kind <= 1
                assert result_size == 64+stdout+stderr+receipt+shared+request
                parts,retained = {},{}
                for name,amount in (('receipt',receipt),('stdout',stdout),('stderr',stderr),('shared',shared),('request',request)):
                    parts[name],retained[name] = consume_part(stream,amount,record_hash,result_hash,
                                                            capture_limit=65536 if name in ('receipt','request') else 16)
                process = {'sequence':seq,'owner_kind':owner_kind,'parts':parts,
                           'receipt_capture_base64':base64.b64encode(retained['receipt']).decode(),
                           'request_capture_base64':base64.b64encode(retained['request']).decode(),
                           'receipt_capture_complete':len(retained['receipt'])==receipt,
                           'request_capture_complete':len(retained['request'])==request,
                           'plan_seconds':current['args'][2],'status':status}
                if owner_kind == 0:
                    assert receipt == 128 and len(retained['receipt']) == 128
                    words = q(retained['receipt'],0,16)
                    assert words[0] == 3544423351558687048
                    request_header = retained['request']
                    assert len(request_header)>=128 and q(request_header,0)[0] == 3544405840977021256
                    deadline = q(request_header,16)[0]
                    code = words[1] if words[1] < (1<<63) else words[1]-(1<<64)
                    process.update(returncode=code,timed_out=bool(words[2]),recorded_elapsed_ns=words[14],
                                   reaped=words[15]==1,capture_complete=words[12]==1,
                                   request_deadline_ns=deadline,
                                   request_construction_time_ns=(deadline-current['args'][2]*1000000000)
                                   if global_deadline is not None and deadline<global_deadline else None,
                                   global_deadline_clamped=(deadline==global_deadline) if global_deadline is not None else None)
                    ordinary_elapsed_ns += words[14]
                    start = process['request_construction_time_ns']
                    if start is not None:
                        earliest_start = start if earliest_start is None else min(earliest_start,start)
                        end = start+words[14]
                        latest_end = end if latest_end is None else max(latest_end,end)
                for label,index in (('image_origin',0),('input_origin',1)):
                    process[label] = handles.get(current['args'][index])
                calls += 1
                if process_output is not None:
                    process_output.write(json.dumps(process,sort_keys=True,separators=(',',':'))+'\n')
                prefix = result_header[:16]
            else:
                ignored,prefix = consume_part(stream,result_size,record_hash,result_hash,capture_limit=16)
            row = {'sequence':seq,'op':op,'id':ident,'args':list(current['args']),
                   'input':pin(current['data']),'result':{'bytes':result_size,'sha256':result_hash.hexdigest()},
                   'result_prefix_hex':prefix.hex(),'status':status,'decoded_record_offset':record_start,
                   'decoded_record_bytes':stream.consumed-record_start,'record_sha256':record_hash.hexdigest()}
            if process is not None:
                row['process_summary'] = {key:value for key,value in process.items()
                                          if key not in ('receipt_capture_base64','request_capture_base64','image_origin','input_origin')}
            if ident:
                assert ident not in handles
                handles[ident] = {'sequence':seq,'op':op,'result':row['result'],'prefix_hex':prefix.hex(),
                                 'input':pin(current['data'])}
                if op == 1:
                    handles[ident]['import_data_hex'] = current['data'].hex()
            if op == 11:
                for dropped in current['args']:
                    assert dropped in handles
                    del handles[dropped]
            operations[str(op)] += 1;statuses[str(status)] += 1
            records += 1;plan.advance(current)
            last.append(row)
            if len(last)>5:
                last.pop(0)
        except DecodedEnd:
            if stream.consumed != record_start:
                partial = {'record_start':record_start,'available_decoded_record_bytes':stream.consumed-record_start,
                           'expected_plan_node':view_plan(current)}
            break
    codec = stream.close_report()
    pending = plan.peek()
    operands = []
    if pending is not None:
        operands = [{'id':ident,'origin':handles[ident]} for ident in pending['args'][:2] if ident in handles]
    return {'schema':'hepta.A1.original-journal-bounded-prefix.v1','journal':codec,'plan':pin(plan_raw),
            'planned_records':plan.count,'complete_records':records,'all_complete_record_inputs_equal_original_plan':True,
            'whole_plan_consumed':records==plan.count and partial is None and codec['partial_physical_chunk'] is None,
            'partial_decoded_record':partial,'first_unjournaled_plan_node':view_plan(pending),
            'pending_first_two_argument_live_origins':operands,'last_complete_records':last,
            'operation_counts':dict(operations),'status_counts':dict(statuses),'process_calls':calls,
            'sum_recorded_ordinary_process_elapsed_ns':ordinary_elapsed_ns,
            'earliest_unclamped_ordinary_request_start_ns':earliest_start,
            'latest_unclamped_ordinary_process_end_ns':latest_end,
            'per_process_elapsed_sum_is_not_phase_wall':True,'native_executed':False,
            'original_gate_reclassified':False,'qualification_granted':False}


def self_test():
    def plan_bytes(nodes):
        return b'HIAQPL01'+struct.pack('<3Q',len(nodes),0,0)+b''.join(
            struct.pack('<4Q',op,ident,len(args),len(data))+struct.pack('<'+'Q'*len(args),*args)+data
            for op,ident,args,data,result in nodes)
    def journal(nodes):
        return b''.join(b'HIAQJL01'+struct.pack('<7Q',seq,op,ident,len(args),len(data),len(result),0)+
                        struct.pack('<'+'Q'*len(args),*args)+data+result
                        for seq,(op,ident,args,data,result) in enumerate(nodes))
    def literal(raw):
        return b'HIAQAZ02'+struct.pack('<3Q',len(raw),len(raw),0)+raw
    nodes=[(2,1,(),b'abc',b'xyz'),(11,0,(1,),b'',b'')]
    raw_plan=plan_bytes(nodes);raw=journal(nodes)
    with tempfile.TemporaryDirectory(prefix='a1-data-reader-controls-') as td:
        root=Path(td)
        p=root/'split';p.write_bytes(b''.join(literal(raw[i:i+7]) for i in range(0,len(raw),7)))
        got=semantic_prefix(p,raw_plan);assert got['complete_records']==2 and got['whole_plan_consumed']
        p=root/'record-partial';p.write_bytes(literal(raw[:-3]))
        got=semantic_prefix(p,raw_plan);assert got['complete_records']==1 and got['partial_decoded_record'] is not None
        p=root/'chunk-partial';p.write_bytes(b'HIAQAZ02'+struct.pack('<3Q',30,30,0)+b'x'*10)
        got=semantic_prefix(p,raw_plan);assert got['complete_records']==0 and got['journal']['partial_physical_chunk']['kind']=='partial_payload'
        p=root/'backref';first=literal(b'abc');p.write_bytes(first+b'HIAQAZ03'+struct.pack('<4Q',3,8,3,0))
        reader=EncodedJournal(p);assert reader.read(6)==b'abcabc'
        try:reader.read(1)
        except DecodedEnd:pass
        else:raise AssertionError('must end')
        assert reader.close_report()['physical_complete_chunks']==2
        p=root/'bad-backref';p.write_bytes(first+b'HIAQAZ03'+struct.pack('<4Q',3,8,3,1))
        reader=EncodedJournal(p)
        try:reader.read(6)
        except AssertionError:reader.file.close();os.close(reader.fd)
        else:raise AssertionError('bad physical offset accepted')
    print(json.dumps({'data_controls_passed':5,'native_executed':False}),flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--phase',action='append',default=[])
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.self_test:
        self_test();return
    assert args.output is not None and args.output.is_relative_to(BASE)
    assert not args.output.exists()
    started=time.monotonic_ns();args.output.mkdir(mode=0o700)
    metadata_raw=read_fixed(BASE/'data-A1-native-evidence-metadata.json')
    assert pin(metadata_raw)['sha256']==INVENTORY_SHA
    metadata=json.loads(metadata_raw)
    phases_raw=read_fixed(BASE/'inputs/expected-phases.json')
    assert pin(phases_raw)['sha256']==PHASE_SHA
    phases=json.loads(phases_raw);assert len(phases)==60 and sum(r['node_count'] for r in phases)==479882
    source_raw=read_fixed(BASE/'source-A.json')
    source_rows=json.loads(source_raw);assert len(source_rows)==8602 and tree_id(source_rows)==TREE
    owner_raw=read_fixed(NATIVE/'cold/process-owner.receipt')
    assert pin(owner_raw)['sha256']=='811c9588f7775c784e1324d29e0099cdac5672c67d376a1f275d1b4ae81e0217'
    global_deadline=q(owner_raw,40)[0]
    expected={row['id']:row for row in phases}
    journals={Path(row['path']).parts[-2]:row for row in metadata['phase_journal_and_archive_metadata']
              if row['path'].endswith('/evidence.hiaqj')}
    selected=args.phase or [row['id'] for row in phases if row['id'] in journals]
    assert selected and len(set(selected))==len(selected) and set(selected)<=set(journals)
    results=[]
    for name in selected:
        began=time.monotonic_ns();phase=expected[name]
        candidates=[row for row in source_rows if row['sha256']==phase['plan_sha256']]
        assert candidates
        item=candidates[0]
        plan_raw=read_fixed(SOURCE/item['path'])
        assert pin(plan_raw)=={key:item[key] for key in ('bytes','sha256','git_blob')}
        copied_raw=read_fixed(NATIVE/'cold/source'/item['path'])
        assert copied_raw==plan_raw
        processes=args.output/(name+'.processes.ndjson')
        with processes.open('x') as target:
            report=semantic_prefix(NATIVE/journals[name]['path'],plan_raw,journals[name],global_deadline,target)
        assert report['planned_records']==phase['node_count']
        report.update(phase=name,expected_phase=phase,matching_original_plan_paths=[r['path'] for r in candidates],
                      original_plan_physical_copy_equals_clean_D26=True,
                      process_report=pin(read_fixed(processes)),reader_elapsed_ns=time.monotonic_ns()-began)
        raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
        with (args.output/(name+'.json')).open('xb') as target:target.write(raw)
        results.append({'phase':name,'report':pin(raw),'complete_records':report['complete_records'],
                        'planned_records':report['planned_records'],'whole_plan_consumed':report['whole_plan_consumed'],
                        'first_unjournaled_plan_node':report['first_unjournaled_plan_node'],
                        'process_calls':report['process_calls'],'sum_recorded_ordinary_process_elapsed_ns':report['sum_recorded_ordinary_process_elapsed_ns'],
                        'earliest_unclamped_ordinary_request_start_ns':report['earliest_unclamped_ordinary_request_start_ns'],
                        'latest_unclamped_ordinary_process_end_ns':report['latest_unclamped_ordinary_process_end_ns'],
                        'encoded':report['journal']['encoded'],'decoded_bytes':report['journal']['decoded_complete_chunks_bytes']})
        print(json.dumps({'phase':name,'complete_records':report['complete_records'],'planned_records':report['planned_records'],
                          'reader_elapsed_ns':report['reader_elapsed_ns'],'native_executed':False},sort_keys=True),flush=True)
    summary={'schema':'hepta.A1.original-cold-bounded-phase-read.v1','source_head':HEAD,'source_tree':TREE,
             'metadata':pin(metadata_raw),'static_phases':pin(phases_raw),'source_inventory':pin(source_raw),
             'owner':pin(owner_raw),'global_deadline_ns':global_deadline,'phase_reports':results,
             'complete_records':sum(r['complete_records'] for r in results),'selected_phases':len(results),
             'all_original_record_inputs_verified':True,'native_executed':False,'qualification_granted':False,
             'original_A1_timeout_and_cleanup_failure_reclassified':False,
             'reader_elapsed_ns':time.monotonic_ns()-started}
    raw=(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode()
    with (args.output/'SUMMARY.json').open('xb') as target:target.write(raw)
    print(json.dumps({'summary':str(args.output/'SUMMARY.json'),'pin':pin(raw),'native_executed':False},sort_keys=True),flush=True)


if __name__=='__main__':
    main()
