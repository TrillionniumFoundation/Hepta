"""Verify the compiler assembly edits and exercise the restricted call boundary."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from regress import HERE, ROOT, asm, digest, need, verify_program


def cases(src):
    call = '  first:readbuf,second:readbuf = call(parent,parent,index) {"function":"pair"}\n'
    copy = '  _ = buffer.store(parent,index,byte)\n'
    end = '  _ = loan.end(first)\n'
    ready = '  a:u8 = buffer.load(first,index)\n'
    need(all(src.count(part)==1 for part in (call,copy,end,ready)), 'case template')
    yield 'write before returned views end', src.replace(call,call+copy)
    yield 'end parent first', src.replace(call,call+'  _ = loan.end(parent)\n')
    yield 'one returned view still live', src.replace(end,'')
    yield 'read after return', src.replace(end,end+'  later:u8 = buffer.load(first,index)\n')
    yield 'write through read view', src.replace(call,call+copy.replace('parent','first'))
    yield 'duplicate on non-call', src.replace(call,'  _ = buffer.copy(parent,parent,size)\n'+call)
    yield 'second call while suspended', src.replace(call,call+call.replace('first','third').replace('second','fourth')
        + '  _ = loan.end(fourth)\n  _ = loan.end(third)\n')
    yield 'wrong declared origin', src.replace('["left","right"]','["left","left"]')
    yield 'reversed valid origins', src.replace('["left","right"]','["right","left"]').replace(
        'ret(left,right_result)','ret(right_result,left)')
    yield 'mixed mutable formal', src.replace('right:readbuf,index:usize','right:mutbuf,index:usize')
    yield 'extra scalar outside profile', src.replace('right:readbuf,index:usize)',
        'right:readbuf,index:usize,extra:u8)').replace('parent,parent,index)', 'parent,parent,index,byte)')
    owner = '  other:buffer = buffer.new(size)\n  view:readbuf = borrow.read(other)\n'
    drop = '  _ = loan.end(view)\n  _ = owner.drop(other)\n'
    yield 'single coercion', src.replace(call,owner+call.replace('parent,parent','parent,view')).replace(end,end+drop)
    wrapper = ('hia-asm.v1 hepta.hia.program.v8 selfhost_elf\n'
               'fn through(a:readbuf,b:mutbuf,c:mutbuf) -> (u32) effects() entry(entry)\n'
               'block entry(a:readbuf,b:mutbuf,c:mutbuf)\n  n:u32 = const() {"value":0}\n  ret(n)\nend\n')
    yield 'non-exported entry', wrapper+src.split('\n',2)[2]


def verify(build):
    base = (build/'backend.inc').read_bytes()
    need(digest(base)=='a9796d726954295af7f5e68325c22e013777626daec4ad7af21b7843b7c70d1c', 'wide source')
    # Rebuild from semantic anchors, independently of the author's absolute offsets.
    for key, old in [('args','v129:u64 = call(v116,v110,v128) {"function":"f110"}'),
                     ('mode','v87:u64 = call(v53,v55,v86) {"function":"f4"}'),
                     ('type','v720:u64 = call(v685,v719) {"function":"f9"}'),
                     ('root','v129:bool = compare.eq(v125,v128)')]:
        line = ('  '+old+'\n').encode()
        need(base.count(line)==1,'anchor changed')
        base = base.replace(line,(HERE/(key+'.hia.inc')).read_bytes())
    original = (build/'wide.hepta').read_bytes()
    changed = (build/'shared.hepta').read_bytes()
    expected = original.replace((build/'backend.inc').read_bytes(),base) + (HERE/'shared.hia.inc').read_bytes()
    need(changed==expected and digest(changed)=='69235bf309cffbf8e4ca186132e5952c150ae3401ad226de4732d87904faa4ac',
         'unexpected compiler source')
    core = asm.assemble_program(changed)
    fns = core.as_dict()['functions']
    before = asm.assemble_program(original).as_dict()['functions']
    need(len(fns)==len(before)+2 and [a['name'] for a,b in zip(fns[:-2],before,strict=True) if a!=b] == ['f4','f6','f58']
         and [f['name'] for f in fns[-2:]]==['actual_type','shared_signature'], 'unrelated Core change')
    seed = build/'second'
    candidate = build/'candidate'
    need(digest(seed.read_bytes())=='34c20c3745ac26b636b7bebbee3e528009af1b8a3736f6595298d5a7c2837c7c'
         and digest(candidate.read_bytes())=='985c475ae14676f75d1083a8b85ab1fe44a62e40deb700f47ad543e7d4c11bc6', 'image')
    sample = ROOT/'formal/call_borrow_trace_cases/aliased_shared_mixed.hepta'
    src = asm.render_assembly(verify_program(sample.read_bytes()))
    rows = []
    with tempfile.TemporaryDirectory() as cwd:
        def run(app, data):
            return subprocess.run([app], input=data.encode(), env={'PATH':''}, cwd=cwd, timeout=20, capture_output=True)
        for app,code in ((seed,2),(candidate,0)):
            p = run(app,src)
            need(p.returncode==code and bool(p.stdout)==(code==0) and not p.stderr,'positive case')
        for name, text in cases(src):
            try:
                asm.assemble_program(text)
                general = 'accepted'
            except asm.HIAAssemblyRejected as exc:
                general = exc.code
            need(text!=src,'missing mutation')
            for app in (seed,candidate):
                p = run(app,text)
                need(p.returncode==2 and not p.stdout and not p.stderr, 'negative '+name)
            rows.append(dict(case=name, core=general, sha256=digest(text.encode())))
    return dict(schema='hepta.hia.shared-controls.v1',source_sha256=digest(changed),core_sha256=core.sha256,
                functions=len(fns), blocks=sum(len(f['blocks']) for f in fns),
                operations=sum(len(b['ops']) for f in fns for b in f['blocks']),
                controls=rows, negative_exit=2, driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True)), indent=2, sort_keys=True))
