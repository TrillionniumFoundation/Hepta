#!/usr/bin/env python3
"""Read original HIAQAZ01/02/03 bytes only; no product import or execution.

01/02 uses the exact independent specification decode function extracted by AST.
03 follows the current master archive's validated physical-boundary/cache rules.
This diagnostic reports failing nodes; it does not turn them into admission.
"""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys
import time
import zipfile

SOURCE=Path('/home/hia-explicit-env-source-20261204-b1359-v1/source')
ARCHIVE=Path('/home/hia-formal-original-47400591951-b1359-v1/ORIGINAL.zip')
OUT=Path(__file__).resolve().parent
started=time.monotonic_ns()
codec_path=SOURCE/'tools/qualify_hia_cold_qualification_codec_lz.py'
codec_raw=codec_path.read_bytes(); tree=ast.parse(codec_raw)
decode_node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='decode')
ns={'struct':struct,'OLD':b'HIAQAZ01','NEW':b'HIAQAZ02','MAX_ENCODED':65536,'MAX_RAW':65504}
exec(compile(ast.Module(body=[decode_node],type_ignores=[]),str(codec_path),'exec'),ns)
decode=ns['decode']

def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def fingerprint(b):
    v=14695981039346656037; at=0
    while at+8<=len(b):
        v=((v^struct.unpack_from('<Q',b,at)[0])*1099511628211)&((1<<64)-1);at+=8
    while at<len(b):v=((v^b[at])*1099511628211)&((1<<64)-1);at+=1
    return v

def chunks(raw,summary):
    at=0; boundaries={}; cache={}; counts=Counter(); logical=hashlib.sha256(); logical_size=0
    while at<len(raw):
        assert len(raw)-at>=32
        magic,size,payload,mode=struct.unpack_from('<8s3Q',raw,at)
        assert 1<=size<=65504 and payload<=65504 and at+32+payload<=len(raw)
        if magic==b'HIAQAZ03':
            assert payload==8 and mode==3
            prior=struct.unpack_from('<Q',raw,at+32)[0]
            assert prior<at and at-prior>=64 and prior in boundaries
            old=boundaries[prior]; assert old['encoded_size']>=64 and old['encoded_size']<=at-prior
            assert old['raw_size']==size
            encoded=raw[prior:prior+old['encoded_size']]
            h=fingerprint(encoded)
            assert cache[h&8191]==(h,prior,len(encoded))
            data=decode(encoded);end=at+40
        else:
            assert magic in (b'HIAQAZ01',b'HIAQAZ02') and payload>0
            end=at+32+payload;encoded=raw[at:end];data=decode(encoded)
            boundaries[at]={'encoded_size':len(encoded),'raw_size':size}
            if len(encoded)>=64:
                h=fingerprint(encoded);cache[h&8191]=(h,at,len(encoded))
        assert len(data)==size
        counts[magic.decode()]+=1;logical.update(data);logical_size+=len(data)
        yield data
        at=end
    assert at==len(raw)
    summary.update(physical_chunks=dict(counts),logical_bytes=logical_size,logical_sha256=logical.hexdigest(),
        physical_boundaries_and_master_cache_checked=True)

def records(raw,summary):
    data=bytearray(); index=0;offset=0
    for part in chunks(raw,summary):
        data.extend(part)
        while len(data)>=64:
            h=struct.unpack_from('<8Q',data)
            assert h[0]==int.from_bytes(b'HIAQJL01','little') and h[1]==index
            assert 1<=h[2]<=17 and h[3]<=4096 and h[4]<=128 and h[5]<=1048576
            total=64+h[4]*8+h[5]+h[6]
            if len(data)<total:break
            begin=64+h[4]*8;middle=begin+h[5]
            row={'index':index,'logical_offset':offset,'op':h[2],'id':h[3],
                'args':list(struct.unpack_from('<'+'Q'*h[4],data,64)),
                'payload':bytes(data[begin:middle]),'result':bytes(data[middle:total]),'failure':h[7]}
            yield row
            del data[:total];index+=1;offset+=total
    assert not data, ('incomplete final node',len(data),index)
    summary['records']=index

def public(row):
    result={k:v for k,v in row.items() if k not in ('payload','result')}
    result.update(payload=pin(row['payload']),result=pin(row['result']))
    if len(row['payload'])<=512:
        try: result['payload_text']=row['payload'].decode('utf-8')
        except UnicodeDecodeError:result['payload_hex']=row['payload'].hex()
    if len(row['result'])<=256:result['result_hex']=row['result'].hex()
    result['result_header_hex']=row['result'][:128].hex()
    return result

def main():
    z=zipfile.ZipFile(ARCHIVE); all_names=z.namelist();assert len(all_names)==len(set(all_names))==112
    archive_raw=ARCHIVE.read_bytes()
    assert pin(archive_raw)=={'bytes':31156607,'sha256':'40a1c5c53209a09e630190bece645222d54bed752d319f98ee4d0dc29d902533'}
    stages=[int(v) for v in sys.argv[1:]] or [6]
    result={'schema':'hepta.native-owner-original-journal-diagnostic.v1','archive':pin(archive_raw),
        'read_only':True,'native_reexecutions':0,'model_calls':0,'codec_source':pin(codec_raw),
        'master_archive_source':pin((SOURCE/'tools/generate_hia_cold_master_archive.py').read_bytes()),
        'backref_source':pin((SOURCE/'tools/hia_cold_journal_backrefs.py').read_bytes()),'stages':[]}
    for stage in stages:
        prefix=f'hia-formal-cold.native-cold/toolchain/build-evidence/s{stage}/'
        raw=z.read(prefix+'evidence.hiaqj'); summary={'stage':stage,'journal':pin(raw),'nodes':[]};handles={}
        for row in records(raw,summary):
            summary['nodes'].append(public(row))
            if row['id']:handles[row['id']]=row
            if row['failure']:
                summary.setdefault('failures',[]).append(public(row))
                for value in row['args']:
                    if value in handles:
                        item=handles[value]
                        name=f's{stage}-failure-node{row["index"]}-handle{value}.bin'
                        (OUT/name).write_bytes(item['result'])
                        summary.setdefault('failure_referenced_handles',[]).append({'file':name,'node':public(item)})
        if prefix+'driver.receipt' in all_names:
            receipt=z.read(prefix+'driver.receipt');words=list(struct.unpack('<8Q',receipt))
            assert receipt[:8]==b'HIAQOK01' and words[1]==summary['records'] and words[3]==len(raw)
            assert receipt[32:]==hashlib.sha256(raw).digest()
            summary['driver']={'pin':pin(receipt),'words':words,'journal_hash_matches':True}
        else:summary['driver']=None
        result['stages'].append(summary)
    result['started_ns']=started;result['ended_ns']=time.monotonic_ns()
    name='JOURNAL-'+ '-'.join(map(str,stages))+'.json'
    (OUT/name).write_bytes((json.dumps(result,sort_keys=True,separators=(',',':'))+'\n').encode())
    print(json.dumps({'report':name,'pin':pin((OUT/name).read_bytes()),'stages':[
        {k:s.get(k) for k in ('stage','journal','physical_chunks','logical_bytes','logical_sha256','records','driver','failures','failure_referenced_handles')}
        for s in result['stages']]}))

if __name__=='__main__':main()
