"""Prospective independent original raw branch/paired-fresh corpus capture.
No program execution; do not run during exclusive CPU until parent release.
"""
import argparse,gzip,hashlib,json,sys,struct,re
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
TRACE='b914cb168ffe7ce00a611773bf3daacc28a3ac1365082988bbbfa175639310c7'
LAYOUT='9ddd1b871083570044cfbbff3bb9593b372512d9d10d75d86a342dc739a80e4b'
RAW='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463'
TYPES={k:i+1 for i,k in enumerate(('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit'))}
MAGIC=int.from_bytes(b'HIALAY01','little');OUT=int.from_bytes(b'HIALYO01','little')
def need(x,m):
    if not x:raise AssertionError(m)
def label(s,p):
    need(type(s) is str and re.fullmatch(p+r'(0|[1-9][0-9]*)',s) is not None,'exact numeric label')
    return int(s[1:])+1
def build(op,nxt,blocks,target,rows,keys):
    return struct.pack('<8Q',MAGIC,1,op,nxt,blocks,target,len(rows),len(keys))+b''.join(struct.pack('<3Q',*v) for v in rows)+b''.join(struct.pack('<Q',k) for k in keys)
def result(op,nxt,blocks,target,rows):
    return struct.pack('<7Q',OUT,1,op,nxt,blocks,len(rows),target)+b''.join(struct.pack('<3Q',*v) for v in rows)
def main():
    p=argparse.ArgumentParser()
    for k in ('root','trace','layout','output'):p.add_argument('--'+k,type=lambda x:Path(x).resolve(),required=True)
    a=p.parse_args();sys.path.insert(0,str(a.root))
    from tools import generate_hia_selfhost as gen
    from hepta.hia_program import verify_program
    trace_raw=gzip.decompress(a.trace.read_bytes());layout_raw=gzip.decompress(a.layout.read_bytes())
    need(H(trace_raw)==TRACE and H(layout_raw)==LAYOUT,'exact observed original trace/ledger')
    tr=json.loads(trace_raw);lo=json.loads(layout_raw);o=[r for r in tr['original'] if r['depth']==0]
    pairs={}
    for i,(x,y) in enumerate(zip(o,o[1:])):
        if x['op']==y['op']=='fresh' and x['function']==y['function'] and x['after']==y['before'] and x['input']==y['input'] and x['before']['current_block']==y['before']['current_block']:
            key=(x['function'],x['before']['current_block'])
            need(key not in pairs,'unique actual predecessor pair')
            pairs[key]=(i,x,y)
    need(len(pairs)==680,'exact predeclared candidate count')
    raw,names=gen.document(compact=False);checked=verify_program(raw)
    need(checked.sha256==RAW,'exact original uncompact raw Core digest')
    original_names={v:k for k,v in names.items()};seen=set();rows=[]
    reverse=0;aliases=0
    for fn in raw['functions']:
        function=original_names[fn['name']];blocks={b['id']:b for b in fn['blocks']}
        for block in fn['blocks']:
            term=block['term']
            if term['op']!='branch':continue
            key=(function,block['id']);need(key in pairs and key not in seen,'every raw branch has exactly one candidate pair')
            seen.add(key);i,x,y=pairs[key]
            env=x['input'];fresh={f['result']['block']['id']:f for f in (x,y)}
            targets=[term['then']['target'],term['else']['target']]
            need(len(set(targets))==2 and set(targets)==set(fresh),'exact raw target set from observed pair')
            if targets[0]!=x['result']['block']['id']:reverse+=1
            if len(set(v[0] for k,v in env))!=len(env):aliases+=1
            names_map=lo['local_key_names_in_first_observed_order'][function]
            neutral=[(names_map[k]+1,label(v[0],'v'),TYPES[v[1]]) for k,v in env]
            keys=[r[0] for r in neutral]
            nxt=y['after']['serial']+1;count=y['after']['block_count']
            for side in ('then','else'):
                edge=term[side];target=edge['target'];expected_ids=edge['args']
                need(expected_ids==[v[0] for k,v in env],'exact original ordered source values')
                f=fresh[target];params=blocks[target]['params']
                need(params==f['result']['block']['params'] and len(params)==len(env),'exact original fresh typed formal params')
                need([p['type'] for p in params]==[v[1] for k,v in env],'exact actual target typing')
                packet=build(4,nxt,count,label(target,'b'),neutral,keys)
                # Output values originate from the independently verified raw
                # original branch, never from native plan or candidate IDs.
                expected=result(4,nxt,count,label(target,'b'),[(k,label(v,'v'),t) for (k,_,t),v in zip(neutral,expected_ids,strict=True)])
                rows.append({'function':function,'source_block':block['id'],'condition':term['cond'],'side':side,
                    'target':target,'args':expected_ids,'original_typed_target_params':params,'outer_pair_index':i,
                    'original_env':env,'post_pair_state':y['after'],'frame_hex':packet.hex(),'frame_sha256':H(packet),
                    'expected_hex':expected.hex(),'expected_sha256':H(expected)})
    need(seen==set(pairs) and len(rows)==2*len(pairs),'complete actual branch/trace bijection')
    a.output.mkdir();body=json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
    (a.output/'BRANCH-FRAMES.json.gz').write_bytes(gzip.compress(body,mtime=0))
    r={'status':'ACTUAL_VERIFIED_ORIGINAL_RAW_BRANCH_FRAME_CAPTURE','original_raw_core_sha256':checked.sha256,
       'prior_trace_sha256':TRACE,'prior_original_layout_ledger_sha256':LAYOUT,'raw_frames_sha256':H(body),
       'branches':len(seen),'frames':len(rows),'reverse_fresh_order':reverse,'alias_fresh':aliases,
       'functions':len(set(f for f,b in seen)),'maximum_env':max(len(x['original_env']) for x in rows),
       'original_branch_choice_changed':False,'native_replay_performed':False,'generated_program_execution':False}
    (a.output/'REPORT.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r,sort_keys=True))
if __name__=='__main__':main()
