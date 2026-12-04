"""Construct exact clean D26/D27 Git input objects for the original ABBA gate."""
from pathlib import Path
import ast
import base64
import datetime
import hashlib
import json
import struct
import zlib
import yaml
from pair_common import pin,object_id,trees,derived_inventory,F26,F26_TREE,F27,F27_TREE

ROOT=Path(__file__).resolve().parent
SCRATCH=Path('/tmp/hia-f27-paired-build-data-a0c846c577cc-v1')
D26='4cbb60195bc18eb7c9d82d08a5813b2e6b3de64f'
D27='631af998eeee403f6cb0e26c9677eb6128e68f72'
D26_TREE='58c0fd66fe006cba4925273971bec23b716a371f'
D27_TREE='0e2479bbeaeec211c361165ed27c94724b4d3e71'


def encoded(value):return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()


def canonical_commit(name,head,tree,parent):
    api=json.loads((ROOT/'reference'/name).read_bytes())
    assert api['sha']==head and api['tree']['sha']==tree and [p['sha'] for p in api['parents']]==[parent]
    lines=['tree '+tree,'parent '+parent]
    for kind in ('author','committer'):
        row=api[kind]
        timestamp=int(datetime.datetime.fromisoformat(row['date'].replace('Z','+00:00')).timestamp())
        assert all(c not in row['name']+row['email'] for c in '\r\n\0')
        lines.append(f"{kind} {row['name']} <{row['email']}> {timestamp} -0500")
    raw=('\n'.join(lines)+'\n\n'+api['message']).encode()
    # GitHub preserves the submitted commit message bytes; admit only the exact object ID.
    choices=[raw,raw+b'\n']
    matching=[b for b in choices if object_id('commit',b)==head]
    assert len(matching)==1
    return matching[0]


def pack_header(kind,size):
    byte=(kind<<4)|(size&15);size>>=4;out=bytearray()
    while size:
        out.append(byte|128);byte=size&127;size>>=7
    out.append(byte);return out


def main():
    before_raw=(SCRATCH/'source-before.json').read_bytes()
    after_raw=(SCRATCH/'source-after.json').read_bytes()
    before,after=json.loads(before_raw),json.loads(after_raw)
    assert trees(before)[0]==F26_TREE and trees(after)[0]==F27_TREE
    a0={r['path']:r for r in before};b0={r['path']:r for r in after}
    changes=sorted(name for name in b0 if a0.get(name)!=b0[name])
    assert len(changes)==8 and set(a0)<=set(b0)
    d26_report=json.loads(Path('/tmp/hia-d26-clean-delivery-recovery-a0c846c577cc-v1/selected-delivery-readback.json').read_bytes())
    d27_report=json.loads((ROOT.parent/'d27-original-derivation-v1/derived-freeze.json').read_bytes())
    assert d26_report['passed'] and d27_report['all_thirteen_original_bytes_and_modes_checked']
    delivery_a=[]
    for row in d26_report['delivery_files']:
        delivery_a.append({**{k:row[k] for k in ('path','bytes','sha256','git_blob')},'mode':row['git_mode']})
    delivery_b=[{k:row[k] for k in ('path','mode','bytes','sha256','git_blob')} for row in d27_report['delivery']]
    a=derived_inventory(before,delivery_a,D26_TREE)
    b=derived_inventory(after,delivery_b,D27_TREE)
    objects={}
    def add(kind,raw,oid):
        assert object_id(kind,raw)==oid
        assert oid not in objects or objects[oid]==(kind,raw)
        objects[oid]=(kind,raw)
    baseline_trees=trees(before)[1]
    for rows in (after,a,b):
        for oid,raw in trees(rows)[1].items():
            if oid not in baseline_trees:add('tree',raw,oid)
    for name in changes:
        raw=(ROOT.parent/'cold-fixed-writes-native-v2-recovery/actual-source/after'/name).read_bytes()
        assert pin(raw)=={k:b0[name][k] for k in ('bytes','sha256','git_blob')}
        add('blob',raw,b0[name]['git_blob'])
    for rows,base in ((delivery_a,Path('/tmp/hia-d26-clean-delivery-recovery-a0c846c577cc-v1/delivery')),
                      (delivery_b,Path('/tmp/hia-d27-original-derivation-a0c846c577cc-v1/decoded'))):
        for row in rows:
            raw=(base/row['path']).read_bytes()
            assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
            # Baseline already contains most unchanged original delivery objects.
            if not any(old['git_blob']==row['git_blob'] for old in before):add('blob',raw,row['git_blob'])
    commits=[]
    for name,head,tree,parent in (('f27-commit-api.json',F27,F27_TREE,F26),('d26-commit-api.json',D26,D26_TREE,F26),('d27-commit-api.json',D27,D27_TREE,F27)):
        raw=canonical_commit(name,head,tree,parent);add('commit',raw,head)
        commits.append({'head':head,'tree':tree,'parent':parent,'raw':pin(raw)})
    ordered=[(kind,oid,raw) for oid,(kind,raw) in sorted(objects.items())]
    pack=bytearray(b'PACK'+struct.pack('>II',2,len(ordered)))
    for kind,oid,raw in ordered:
        pack.extend(pack_header({'commit':1,'tree':2,'blob':3}[kind],len(raw)))
        pack.extend(zlib.compress(raw,9))
    pack.extend(hashlib.sha1(pack).digest())
    pos=12;decoded=[]
    for _ in ordered:
        byte=pack[pos];pos+=1;kind=(byte>>4)&7;size=byte&15;shift=4
        while byte&128:
            byte=pack[pos];pos+=1;size|=(byte&127)<<shift;shift+=7
        decoder=zlib.decompressobj();remaining=bytes(pack[pos:-20]);raw=decoder.decompress(remaining)
        assert decoder.eof and len(raw)==size
        pos+=len(remaining)-len(decoder.unused_data)
        tag={1:'commit',2:'tree',3:'blob'}[kind];decoded.append((tag,object_id(tag,raw),raw))
    assert decoded==ordered and pos==len(pack)-20 and hashlib.sha1(pack[:-20]).digest()==pack[-20:]
    workflow=(ROOT/'reference/hia-core.yml').read_bytes()
    original=(ROOT/'reference/original-cold.sh').read_bytes()
    assert pin(workflow)['git_blob']=='d8c89453f4f81244c5442abefa0b51c0145e7cd8'
    assert yaml.safe_load(workflow)['jobs']['native']['steps'][5]['run'].encode()==original
    assert pin(original)['sha256']=='7088d078d3f7c5e8f59dd16a343b89b2fc46e8135fdef60545d544eb844f7dce'
    original_report=(ROOT.parent/'f26-original-ci-outcomes-v1/formal/selected/hia-formal-cold.json').read_bytes()
    phase_fields=('id','kind','family','label','plan_sha256','node_count')
    phases=[{k:r[k] for k in phase_fields} for r in json.loads(original_report)['phases']]
    assert len(phases)==60 and sum(r['node_count'] for r in phases)==479882
    for phase in phases:
        paths=[r['path'] for r in before if r['sha256']==phase['plan_sha256'] and r['path'].endswith('.hiacases')]
        assert paths and all(b0[name]['sha256']==phase['plan_sha256'] for name in paths)
    (ROOT/'expected-phases.json').write_bytes(encoded(phases))
    parts=[]
    for number,start in enumerate(range(0,len(pack),524288)):
        raw=bytes(pack[start:start+524288]);name=f'source-objects-{number:04d}.packpart'
        (SCRATCH/name).write_bytes(raw);parts.append({'name':name,'offset':start,**pin(raw)})
    request={'schema':'hepta.original-cold-abba-materialization-input.v1','baseline_source':{'head':F26,'tree':F26_TREE},
             'candidate_source':{'head':F27,'tree':F27_TREE},'source_before':pin(before_raw),'source_after':pin(after_raw),
             'changed_source_paths':changes,'commits':commits,'delivery':{'A':delivery_a,'B':delivery_b},
             'trees':{'A':D26_TREE,'B':D27_TREE},'heads':{'A':D26,'B':D27},
             'source_counts':{'A':{'files':len(a),'bytes':sum(r['bytes'] for r in a)},'B':{'files':len(b),'bytes':sum(r['bytes'] for r in b)}},
             'pack':pin(bytes(pack)),'pack_parts':parts,
             'packed_objects':[{'kind':kind,'git_object':oid,**pin(raw)} for kind,oid,raw in ordered],
             'order':['A1','B1','B2','A2'],'original_cold_script':pin(original),'original_workflow':pin(workflow),
             'expected_static_phases':pin(encoded(phases)),
             'static_phase_origin_report':pin(original_report),'static_phase_inputs_all_bound_both_sources':True,
             'whole_cold_work_seconds':180,'whole_cold_cleanup_seconds':3,'native_observer_seconds':756,
             'phase_count':60,'qualification_nodes':479882,'phase_workers':2,'archive_workers':1,
             'owned_outer_seconds':3600,'native_executed_by_input_builder':False}
    (ROOT/'materialization-input.json').write_bytes(encoded(request))
    (ROOT/'source-input-review.json').write_bytes(encoded({'schema':'hepta.original-cold-abba-exact-input-review.v1',
        'all_four_trees_reconstructed':True,'all_three_new_canonical_commits_exact':True,
        'all_original_thirteen_inputs_per_delivery_complete_bytes_verified':True,'pack_independent_decode_exact':True,
        'original_script_full_equal':True,'input':pin(encoded(request)),'pack':pin(bytes(pack)),
        'parts':parts,'objects':len(ordered),'native_executed':False}))
    print(json.dumps({'input':pin(encoded(request)),'pack':pin(bytes(pack)),'parts':len(parts),'objects':len(ordered),'counts':request['source_counts']}))


if __name__=='__main__':main()
