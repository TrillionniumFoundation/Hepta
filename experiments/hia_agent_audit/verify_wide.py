"""Verify the original wide compiler trial against every current MCP role and link each object."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root, folder = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
sys.path.insert(0,str(root))
from tools.qualify_hia_selfhost import inspect_selfhost_object

def git(*args):
    return subprocess.check_output(['git','-C',root,*args]).decode().strip()

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def check():
    head = git('rev-parse','HEAD')
    need(not git('status','--porcelain'),'clean source')
    original = root/'experiments/hia_wide_direct'
    expected = json.loads((original/'direct.json').read_bytes())['products']
    author = root/'docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json'
    roles = json.loads(author.read_bytes())['author_closure']['roles']
    names = {Path(p).stem for p in roles.values()}
    need(len(roles)==64 and len(names)==62 and names==set(expected),'author inventory')
    for suff in ('o','raw'):
        need({p.stem for p in folder.glob('*.'+suff)}==names,'product inventory')
    need(digest(original/'native.list')==digest(folder/'native.list'),'workload pin')
    for label in ('wide','bounded'):
        need(len({digest(folder/(label+str(i))) for i in (1,2,3)})==1,'fixed point '+label)
    need(all(digest(folder/(label+'.flat'))=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
             for label in ('shim','wide','bounded')), 'original compiler output')
    totals = Counter()
    links = []
    with tempfile.TemporaryDirectory() as temp:
        for name in sorted(names):
            row = expected[name]
            need(digest(root/'examples/hia_bootstrap'/(name+'.hepta'))==row['source'], 'input '+name)
            flat, obj = [folder/(name+'.'+e) for e in ('raw','o')]
            need(digest(flat)==row['flat_sha256']==inspect_selfhost_object(obj.read_bytes())['text_sha256']
                 and digest(obj)==row['object_sha256'], 'machine output '+name)
            target = Path(temp)/(name+'.so')
            subprocess.run(['ld','-m','elf_x86_64','-shared','-z','defs','-z','noexecstack',
                            '-z','relro','-z','now','--build-id=none',obj,'-o',target],check=True,timeout=20)
            links.append(dict(name=name,linked_sha256=digest(target),matches=digest(target)==row['linked_sha256']))
            totals.update(flat_bytes=flat.stat().st_size,object_bytes=obj.stat().st_size,
                          functions=row['functions'],text_equal=1,linked=1)
    need(head==git('rev-parse','HEAD') and not git('status','--porcelain'), 'source changed')
    return dict(head=head,source_manifest=digest(author),roles=len(roles),unique_sources=len(names),
        native_driver=digest(original/'native.sh'), native_inventory=digest(original/'native.list'),
        reference=digest(original/'direct.json'),seed=digest(folder/'seed'),
        compiler_images={k:digest(folder/k) for k in ('shim1','wide3','bounded3')},
        metered=[s.split()[0] for s in (original/'native.list').read_text().splitlines() if s.split()[1]=='HBR1'],
        sums=totals,ld=subprocess.check_output(['ld','--version'],text=True).splitlines()[0],
        linked_reference_matches=sum(item['matches'] for item in links),
        linked_observations_sha256=sha256(json.dumps(links,sort_keys=True).encode()).hexdigest(),
        scope='Existing experimental wide calling profiles, complete source and machine comparisons. Linked libraries were not executed or activated.')

print(json.dumps(check(),sort_keys=True,indent=2))
