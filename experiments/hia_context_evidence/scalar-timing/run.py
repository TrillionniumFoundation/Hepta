"""Only the 141 reviewed, pinned, register-only bodies are admitted."""
import hashlib, itertools, json, os, platform, random, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent/'scalar-compare'/'comparison.json'
SOURCE = HERE.parent/'scalar-general'/'campaign.json'
PROOF = 'bb545accdc9c5d525319a3eb15b7fed1fc9d32bf1374ed79849f68d0f8ed42ce'
CAMPAIGN = '03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be'
LANG = ['hia','rust','cpp']
COUNT = 262144
ROUNDS = 12
MASK = (1<<64)-1
ENV = dict(PATH='/usr/bin:/bin',LANG='C',LC_ALL='C',TZ='UTC')
FLAGS = ['-std=c11','-Wall','-Wextra','-Werror','-O3','-fno-pie','-no-pie','-fno-lto',
         '-fcf-protection=none','-Wl,-z,noexecstack,-z,relro,-z,now,--build-id=none']

def check(ok):
    if not ok: raise ValueError('benchmark invariant failed')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def cmd(argv, cwd):
    return subprocess.check_output(argv, cwd=cwd, env=ENV, text=True, timeout=180)

def oracle(row, xs):
    f, = json.loads(row['canonical_core'])['functions']
    b, = f['blocks']
    regs = {p['name']:v for p,v in zip(f['params'],xs)}
    for op in b['ops']:
        if op['op']=='const':
            v=op['attrs']['value']
        else:
            a,c=(regs[x] for x in op['args'])
            v={'int.add.wrap':a+c,'int.sub.wrap':a-c,'int.mul.wrap':a*c}[op['op']] & MASK
        dst, = op['out']
        regs[dst['name']]=v
    return regs[b['term']['values'][0]]

def matrix(rows):
    return '{'+',\n'.join('{'+','.join(str(v)+'ULL' for v in row)+'}' for row in rows)+'}'

def fixture(proofs,source):
    rng=random.Random(47141123)
    edge=[0,1,2,255,(1<<32)-1,1<<32,(1<<63)-1,1<<63,MASK-1,MASK]
    inputs=[[v]*6 for v in edge]
    inputs+=[[rng.choice(edge) for _ in range(6)] for _ in range(54)]
    inputs+=[[rng.getrandbits(64) for _ in range(6)] for _ in range(192)]
    expected=[[oracle(row,xs) for xs in inputs] for row in source]
    pre=['#define CALLS '+str(COUNT)]
    for n in range(1,7):pre.append('#define T'+str(n)+' '+','.join(['U']*n))
    pre.append('typedef union {'+''.join(f'U (*f{n})(T{n});' for n in range(1,7))+'} func;')
    table=[]
    for i,p in enumerate(proofs):
        n=p['arguments']
        check(p['name']==source[i]['case'] and n in range(1,7))
        pre.extend(f'extern U body_{i}_{k}(T{n});' for k in range(3))
        table.append('{'+','.join(f'{{.f{n}=body_{i}_{k}}}' for k in range(3))+'}')
    pre.append('static const func functions[][3]={'+',\n'.join(table)+'};')
    pre.append('static const unsigned arity[]={'+','.join(str(x['arguments']) for x in proofs)+'};')
    pre.append('static const U inputs[][6]='+matrix(inputs)+';')
    pre.append('static const U expected[][256]='+matrix(expected)+';')
    return pre,expected

def plan(layout):
    rng=random.Random(47141124+layout)
    orders={}
    for i in range(47):
        orders[i]=list(itertools.permutations(range(3)))*(ROUNDS//6)
        rng.shuffle(orders[i])
    schedule=[]
    for r in range(ROUNDS):
        cases=list(range(47));rng.shuffle(cases)
        schedule.extend((i,*orders[i][r]) for i in cases)
    return schedule

def emit(proofs,layout):
    lines=['.text']
    bodies={}
    for i,p in enumerate(proofs):
        for slot in range(3):
            k=(slot+layout)%3
            code=bytes.fromhex(p['functions'][LANG[k]]['body_hex'])
            name=f'body_{i}_{k}'
            check(len(code)<=256 and code[-1]==195)
            bodies[name]=code
            lines+=['.p2align 8','.globl '+name,'.hidden '+name,'.type '+name+',@function',name+':',
                    '.byte '+','.join(map(str,code)),'.size '+name+',.-'+name]
    lines+=['.section .note.GNU-stack,"",@progbits','']
    return '\n'.join(lines),bodies

def validate(root,bodies):
    raw=(root/'time').read_bytes()
    h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw)
    check(h[0][:7]==b'\x7fELF\2\1\1' and h[1:3]==(2,62) and h[9]==56)
    segments=[struct.unpack_from('<IIQQQQQQ',raw,h[5]+i*56) for i in range(h[10])]
    check(all(not (s[1]&2 and s[1]&1) for s in segments))
    check([s[1] for s in segments if s[0]==0x6474e551]==[6])
    rx,=[s for s in segments if s[0]==1 and s[1]==5]
    symbols={}
    for row in cmd(['/usr/bin/nm','-n','-S','--defined-only','time'],root).splitlines():
        a=row.split()
        if len(a)==4 and a[-1].startswith('body_'):
            v,n=int(a[0],16),int(a[1],16)
            name=a[-1]
            check(name not in symbols and a[2] in ('t','T') and v%256==0 and rx[3]<=v<=rx[3]+rx[5]-n)
            off=v-rx[3]+rx[2]
            check(raw[off:off+n]==bodies[name])
            symbols[name]=v
    check(set(symbols)==set(bodies))
    start=min(symbols.values())
    check(list(symbols.values())==list(range(start,start+len(bodies)*256,256)))
    check(all(symbols[n]==start+256*i for i,n in enumerate(bodies)))
    return dict(binary_sha256=sha(raw),base=start,stride=256,bodies=len(bodies))

def run(cpus):
    check(sys.flags.isolated and sys.dont_write_bytecode and platform.machine()=='x86_64')
    check(len(set(cpus))==len(cpus)==2 and set(cpus)<=os.sched_getaffinity(0))
    data=REPORT.read_bytes()
    check(sha(data)==PROOF and sha(SOURCE.read_bytes())==CAMPAIGN)
    replay=json.loads(cmd([sys.executable,'-I','-B',REPORT.parent/'compare.py','replay',REPORT],HERE))
    check(replay['report_sha256']==PROOF and replay['summary']['functions_proved']==141 and replay['negative_controls']==6)
    proofs=json.loads(data)['proofs']
    source=[x for x in json.loads(SOURCE.read_bytes())['cases'] if x['mode']=='automatic']
    pre,expected=fixture(proofs,source)
    model=next(s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name'))
    result=dict(schema='hia.u64.body-timing.v1',cpus=cpus,cpu_model=model,raw_columns=['trial','case','lang','wall_ns','thread_ns','switches','checksum'],
                languages=LANG,case_names=[p['name'] for p in proofs],calls=COUNT,rounds_per_layout=ROUNDS,
                campaign_sha256=CAMPAIGN,report_sha256=PROOF,measure_sha256=sha((HERE/'measure.c').read_bytes()),
                run_sha256=sha(Path(__file__).read_bytes()),gcc=cmd(['/usr/bin/gcc','--version'],HERE).splitlines()[0],
                flags=FLAGS,layouts=[])
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/'measure.c').write_bytes((HERE/'measure.c').read_bytes())
        for layout in range(3):
            order=plan(layout)
            header='\n'.join(pre+['#define TRIALS '+str(len(order)),'static const unsigned schedule[][4]='+matrix(order)+';',''])
            (root/'fixed.h').write_text(header)
            asm,entries=emit(proofs,layout)
            (root/'bodies.S').write_text(asm)
            cmd(['/usr/bin/gcc',*FLAGS,'measure.c','bodies.S','-o','time'],root)
            bound=validate(root,entries)
            cap=dict(layout=layout,header_sha256=sha(header.encode()),assembly_sha256=sha(asm.encode()),image=bound,runs=[])
            for cpu in (cpus if layout!=1 else cpus[::-1]):
                rows=[list(map(int,l.split())) for l in cmd([root/'time',str(cpu)],root).splitlines()]
                check(len(rows)==len(order)*3 and validate(root,entries)==bound)
                for j,(trial,i,k,ns,thread,cs,total) in enumerate(rows):
                    check(trial==j//3 and i==order[trial][0] and k==order[trial][j%3+1])
                    check(ns>0 and thread>0 and cs>=0 and total==sum(expected[i])*(COUNT//256)&MASK)
                cap['runs'].append(dict(cpu=cpu,rows=rows))
            result['layouts'].append(cap)
    return result

if __name__=='__main__':
    print(json.dumps(run([int(s) for s in sys.argv[1:]]),sort_keys=True,separators=(',',':')))
