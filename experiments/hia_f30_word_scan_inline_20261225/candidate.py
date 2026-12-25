"""Explicit pure f30 word-loop inlining, never selects ordinary/default."""
import argparse,ast,json,textwrap
from pathlib import Path
from hashlib import sha256
PINS={
 'tools/generate_hia_selfhost.py':'c787053c81b789bf929f93ab5f716b31358f934ce01107434c6bcc784f653fb3',
 'tools/generate_hia_selfhost_keyword_modules.py':'dfbc6a6ce1f59eb40ffdb10ea8c9bc0dfa0273f833635d4e0188b0c6f62501a2',
 'examples/hia_bootstrap/selfhost.hepta':'30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35',
 'examples/hia_bootstrap/selfhost_keyword_core.hepta':'d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942'}
LOW=288054454291267584
HIGH=576460745995190270
OLD="""while pos < n and is_word(byte(s, pos)) == 1:
    pos = pos + 1"""
NEW=f"""scan = 1
scan_byte = 0
scan_mask = 0
while pos < n and scan == 1:
    scan_byte = byte(s, pos)
    scan_mask = choose(scan_byte < 64, {LOW}, {HIGH})
    scan = (scan_mask >> (scan_byte & 63)) & 1
    scan = choose(scan_byte < 128, scan, 0)
    pos = pos + scan"""
sha=lambda b:sha256(b).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def transform(node):
    original=ast.unparse(node);old=textwrap.indent(OLD,'    ');new=textwrap.indent(NEW,'    ')
    need(original.count(old)==1,'exact old scanner loop changed')
    replaced=original.replace(old,new,1)
    need(ast.dump(ast.parse(replaced.replace(new,old,1)).body[0])==ast.dump(node),'exact inverse AST')
    out=ast.parse(replaced).body[0]
    before=[n for n in ast.walk(node) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='is_word']
    after=[n for n in ast.walk(out) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='is_word']
    underscore=ast.parse('is_word(byte(s, pos + 1))',mode='eval').body
    old_loop_call=ast.parse('is_word(byte(s, pos))',mode='eval').body
    need(len(before)==2 and len(after)==1
         and {ast.dump(n) for n in before}=={ast.dump(underscore),ast.dump(old_loop_call)}
         and ast.dump(after[0])==ast.dump(underscore),'exact underscore probe retained; only loop call removed')
    return out
def select(nodes):
    need(len(nodes)==126 and nodes[30].name=='next_token' and nodes[32].name=='is_word','exact original function inventory')
    old_membership=ast.unparse(nodes[32])
    need(str(LOW) in old_membership and str(HIGH) in old_membership,'original exact membership constants')
    next_nodes=list(nodes);next_nodes[30]=transform(nodes[30])
    need([i for i,(a,b) in enumerate(zip(nodes,next_nodes,strict=True)) if ast.dump(a)!=ast.dump(b)]==[30],'only f30 author AST')
    return next_nodes
def fixture(nodes,lower,module):
    defs={n.name:n for n in nodes};wanted={'next_token'}
    while True:
        new=wanted | {c.func.id for name in wanted for c in ast.walk(defs[name])
                      if isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id in defs}
        if new==wanted:break
        wanted=new
    entry=ast.parse('def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    return next_token(s, w)\n').body[0]
    return lower([entry]+[n for n in nodes if n.name in wanted],module)
def generate(root,out):
    import sys
    sys.path.insert(0,str(root))
    from tools import generate_hia_selfhost as legacy
    from tools import generate_hia_selfhost_keyword_modules as keyword
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    for rel,h in PINS.items():need(sha((root/rel).read_bytes())==h,'exact source pin '+rel)
    out.mkdir(mode=0o700);records={}
    for profile,module,nodes in (('classic','selfhost',ast.parse(legacy.source_program()).body),
                                 ('keyword','selfhost_keyword_core',keyword.semantic_nodes())):
        changed=select(nodes);old_doc=keyword.lower(nodes,module);new_doc=keyword.lower(changed,module)
        old=render_assembly(old_doc).encode();new=render_assembly(new_doc).encode()
        need(old==(root/'examples/hia_bootstrap'/(module+'.hepta')).read_bytes(),'ordinary original exact '+profile)
        need([b['name'] for a,b in zip(old_doc['functions'],new_doc['functions'],strict=True) if a!=b]==['f30'],'only f30 generated Core '+profile)
        old_blocks=sum(len(fn['blocks']) for fn in old_doc['functions']);new_blocks=sum(len(fn['blocks']) for fn in new_doc['functions'])
        # Save exact author result before checking original capacity. If refusal,
        # retain distinct generated candidate and negative record, no compile.
        for name,raw in (('original.hepta',old),('candidate.hepta',new)):
            with (out/(profile+'-'+name)).open('xb') as f:f.write(raw)
        old_probe=render_assembly(fixture(nodes,keyword.lower,'word_scan_probe')).encode()
        new_probe=render_assembly(fixture(changed,keyword.lower,'word_scan_probe')).encode()
        for name,raw in (('original-probe.hepta',old_probe),('candidate-probe.hepta',new_probe)):
            assemble_program(raw)
            with (out/(profile+'-'+name)).open('xb') as f:f.write(raw)
        records[profile]={'old_source_sha256':sha(old),'new_source_sha256':sha(new),'old_blocks':old_blocks,'new_blocks':new_blocks,
                          'changed_function':'f30','old_probe_sha256':sha(old_probe),'new_probe_sha256':sha(new_probe)}
        if new_blocks<=1536:assemble_program(new)
    need(render_assembly(legacy.document()[0]).encode()==(root/'examples/hia_bootstrap/selfhost.hepta').read_bytes(),
         'ordinary classic unchanged')
    need(render_assembly(keyword.lower(keyword.semantic_nodes(),'selfhost_keyword_core')).encode()==
         (root/'examples/hia_bootstrap/selfhost_keyword_core.hepta').read_bytes(),'ordinary keyword unchanged')
    admitted=all(v['new_blocks']<=1536 for v in records.values())
    with (out/'generation.json').open('x') as f:json.dump({'status':'SOURCE_CANDIDATE_WITHIN_ORIGINAL_BLOCK_LIMIT' if admitted else 'ORIGINAL_BLOCK_LIMIT_REFUSAL',
        'source_pins':PINS,'profiles':records,'default_unchanged':True,'original_block_cap':1536},f,sort_keys=True,indent=2);f.write('\n')
    need(admitted,'candidate exceeds original 1536 blocks, no native compile')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--explicit-f30-word-scan',action='store_true',required=True)
    a=p.parse_args();generate(a.root.resolve(),a.output.resolve())
