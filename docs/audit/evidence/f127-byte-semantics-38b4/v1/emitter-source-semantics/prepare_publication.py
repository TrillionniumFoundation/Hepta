from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parent
OLD=Path('/workspace/scratch/38b49c2e4241/platform-private-offset-001')
PREFIX='docs/audit/evidence/f127-byte-semantics-38b4/v1/emitter-source-semantics/'

def git(kind,data):
    return hashlib.sha1(kind.encode()+b' '+str(len(data)).encode()+b'\0'+data).hexdigest()

def full_tree(rows):
    root={}
    for row in rows:
        node=root;parts=row['path'].split('/')
        for p in parts[:-1]:node=node.setdefault(p,{})
        assert parts[-1] not in node
        node[parts[-1]]=(row['mode'],row['sha'])
    def walk(node):
        packed=b''
        for name in sorted(node,key=lambda n:n.encode()+(b'/' if isinstance(node[n],dict) else b'')):
            value=node[name]
            mode,sha=('40000',walk(value)) if isinstance(value,dict) else value
            packed+=mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)
        return git('tree',packed)
    return walk(root)

public={x['name']:x['structured'] for x in json.loads((OLD/'PUBLIC_COMPLETE_READBACK.json').read_text())}
commit=json.loads(public['commit']['content']);base=json.loads(public['tree']['content'])
assert commit['sha']=='5bd4118cde88a289b2bd5ccc43b1f337677c0b51'
assert commit['tree']['sha']=='93c1b7739f0e78097faa0c5434c5f150acc18865' and not base['truncated']
old=[r for r in base['tree'] if r['type']!='tree']
assert len(old)==2428 and full_tree(old)==commit['tree']['sha']
names=set()
for pattern in ['*.py','*.diff','*.md','CHECKER_*.json','SOURCE_EXTRACTION.json','EMITTER_PATHS*.json',
                'RUNTIME_SEMANTICS_BINDING.json','PRODUCER_*_PUBLIC.json','source/formal/*.lean',
                'checker-restoration-001/*.json','checker-restoration-001/*.txt',
                'checkpoint001/FAILURE.json','checkpoint002/MANIFEST.json','checkpoint002/READBACK.json',
                'checkpoint002/PARTS.json','checkpoint002/*.b64']:
    names.update(f.relative_to(ROOT).as_posix() for f in ROOT.glob(pattern) if f.is_file())
for folder in sorted((ROOT/'attempts').iterdir()):
    result=json.loads((folder/'RESULT.json').read_text())
    for name in ['RESULT.json','OWNER.json','stdout.txt','stderr.txt','CHECKER_BEFORE.json','CHECKER_AFTER.json',
                 'work/'+result['module']+'.lean']:
        names.add((folder/name).relative_to(ROOT).as_posix())
rows=[]
for name in sorted(names):
    data=(ROOT/name).read_bytes();data.decode('utf-8')
    rows.append({'path':name,'public_path':PREFIX+name,'bytes':len(data),
                 'sha256':hashlib.sha256(data).hexdigest(),'git_blob':git('blob',data)})
added=[{'path':r['public_path'],'type':'blob','mode':'100644','sha':r['git_blob'],'size':r['bytes']} for r in rows]
assert not {r['path'] for r in old}&{r['path'] for r in added}
expected=old+added
plan={'repository':'TrillionniumFoundation/Hepta','branch':'audit/hia-release-entry-parent-source-evidence-38b4-v1',
      'parent':commit['sha'],'base_tree':commit['tree']['sha'],'prefix':PREFIX,'files':rows,
      'expected_tree':full_tree(expected),'expected_files':len(expected),
      'expected_bytes':sum(r['size'] for r in expected),'old_leaves_all_unchanged':True,'old_files':len(old)}
(ROOT/'PUBLICATION_PLAN.json').write_text(json.dumps(plan,indent=2)+'\n')
(ROOT/'EXPECTED_PUBLIC_TREE.json').write_text(json.dumps({'tree':expected,'root':plan['expected_tree']},indent=2)+'\n')
print(json.dumps({k:v for k,v in plan.items() if k!='files'},indent=2))
print('new paths',len(rows),'unique blobs',len({r['git_blob'] for r in rows}),'new logical bytes',sum(r['bytes'] for r in rows))
