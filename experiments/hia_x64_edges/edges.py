"""Offline structural checker of direct transfers in the frozen x86-64 corpus.

This is a translation check for a particular output layout, not a proof of
the instruction semantics. No product is linked, loaded or executed.
"""
from bisect import bisect_right
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

if not __debug__:
    raise RuntimeError("assertions required")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect import digest, load

PROLOGUE = bytes.fromhex('55 48 89 e5')
JUMP = {b'jmp',b'ja',b'jb',b'je',b'jne',b'jae',b'jbe',b'jl',b'jle',b'jg',b'jge',b'js',b'jns',b'jno',b'jo',b'jp',b'jnp'}
OPS = set(b'''push mov movzx movsx movabs movsxd lea and or xor not add sub neg mul imul div idiv cqo cdq
              test cmp shr shl sar shld shrd rol ror bsr bsf popcnt lzcnt tzcnt
              sete setne seta setb setae setbe setg setl setge setle seto setno
              cmove cmovne cmova cmovb cmovae cmovbe cmovl cmovg
              ud2 leave ret cld std rep bswap'''.split())
END = {b'jmp', b'ud2', b'ret'}


def expected(raw):
    """Read declaration and lexical call order directly from pinned v1 text."""
    funcs = {}
    for line in raw.splitlines():
        if line.startswith(b'fn '):
            name = re.match(br'fn (\w+)\(',line)[1]
            assert name not in funcs
            funcs[name] = []
        if b'call(' in line:
            match = re.fullmatch(br'\s*.*?\bcall\([^)]*\) {"function":"(\w+)"}',line)
            assert match and line.count(b'call(')==1
            funcs[name].append(match[1])
    assert funcs and all(callee in funcs for calls in funcs.values() for callee in calls)
    return funcs


def sections(raw, opts, image):
    mode = opts[0]
    if mode == 'exec-wide':
        assert image[:7] == b'\x7fELF\2\1\1' and image[16:20]==b'\2\0\x3e\0'
        assert struct.unpack_from('<QQ',image,24)==(0x4000b0,64)
        assert struct.unpack_from('<HH',image,54)==(56,2)
        assert struct.unpack_from('<IIQQQQQQ',image,64)==(1,5,0,0x400000,0x400000,len(image),len(image),4096)
        assert struct.unpack_from('<II',image,120)==(0x6474e551,6)
        return image[176:], {}, 176
    if mode in ('flat','bounded-flat'):
        return image, {}, 0
    assert mode in ('elf','v6-elf','exports')
    assert image[:7]==b'\x7fELF\2\1\1' and image[16:20]==b'\1\0\x3e\0'
    header = struct.unpack_from('<Q',image,40)[0]
    assert struct.unpack_from('<HHH',image,58)==(64,7,4)
    assert header + 7*64 == len(image)
    def section(i,section_type):
        h = header + 64*i
        assert struct.unpack_from('<I',image,h+4)[0] == section_type
        offset,size = struct.unpack_from('<QQ',image,h+24)
        assert offset+size<=header
        return image[offset:offset+size]
    code,table,names = section(1,1),section(2,2),section(3,3)
    assert struct.unpack_from('<Q',image,header+88)[0]==64
    assert struct.unpack_from('<Q',image,header+72)[0]==6
    assert len(table)>=72 and len(table)%24==0 and section(6,4)==b''
    symbols = {}
    for pos in range(48,len(table),24):
        at,kind,visibility,target,start,size = struct.unpack_from('<IBBHQQ',table,pos)
        assert (kind,visibility,target)==(18,0,1)
        name = names[at:names.index(0,at)]
        assert name and 0<start<start+size<=len(code) and start not in symbols
        symbols[start] = (name,size)
    required = (opts[2].encode() if mode=='exports' else re.search(br'^exports\(([^)]*)\)$',raw,re.M)[1])
    assert sorted(name for name,_ in symbols.values())==sorted(required.split(b','))
    return code,symbols,64


def decode(code):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)/'text'
        path.write_bytes(code)
        proc = subprocess.run(['/usr/bin/objdump','-D','-w','-z','-b','binary','-mi386:x86-64',
                               '-Mintel',path],capture_output=True,env={'LC_ALL':'C','PATH':'/usr/bin:/bin'},
                              timeout=90,check=True)
        assert not proc.stderr
    cursor = 0
    for line in proc.stdout.splitlines():
        if b'\t' not in line:
            continue
        addr,data,asm = line.split(b'\t')
        offset = int(addr.strip()[:-1],16)
        encoded = bytes.fromhex(data.decode('ascii'))
        assert offset==cursor and encoded and code.startswith(encoded,offset)
        cursor += len(encoded)
        yield offset, cursor, asm.split(None,1), encoded
    assert cursor==len(code)


def target(end, ins, encoded):
    if encoded[:1] in (b'\xe8', b'\xe9'):
        assert len(encoded)==5 and ins[0]==(b'call' if encoded[0]==232 else b'jmp')
        displacement = encoded[1:]
    elif encoded[:1]==b'\x0f':
        assert len(encoded)==6 and 128<=encoded[1]<=143 and ins[0] in JUMP
        displacement = encoded[2:]
    else:
        assert len(encoded)==2 and (112<=encoded[0]<=127 or encoded[0]==235) and ins[0] in JUMP
        displacement = encoded[1:]
    result = end + int.from_bytes(displacement,'little',signed=True)
    assert result==int(ins[1],16)
    return result



def tail(raw, name, body, start, stop, jumps):
    """Independently recognize the two supported self-tail signatures."""
    lines = raw.split(b'\nfn '+name+b'(',1)[1].split(b'\nend',1)[0].splitlines()
    kinds = lines[0].split(b')',1)[0]
    assert kinds in (b'v0:mutbuf,v1:mutbuf', b'v0:mutbuf,v1:mutbuf,v2:u64,v3:u64')
    assert lines[0].endswith(b' entry(b0)') and lines[1]==b'block b0('+kinds+b')'
    marker = b'{"function":"'+name+b'"}'
    pos, = [i for i,line in enumerate(lines) if line.endswith(marker)]
    returned = lines[pos].strip().split(b':')[0]
    assert lines[pos+1].strip()==b'ret('+returned+b')'
    frame, pc = 0, start + len(PROLOGUE)
    while body.startswith(bytes.fromhex('4881ec'),pc):
        amount = struct.unpack_from('<I',body,pc+3)[0]
        assert 0<amount<=4096 and amount%16==0
        assert body[pc+7:pc+11]==bytes.fromhex('488b0424')
        frame += amount
        pc += 11
    assert 608<=frame<131072 and body.startswith(bytes.fromhex('4889b5f8ffffff'),pc)
    pc += 7
    reloads = bytearray()
    def disp(x):
        return struct.pack('<i',x)
    for i,kind in enumerate(kinds.split(b',')):
        for j in range(2 if kind.endswith(b'mutbuf') else 1):
            offset = i*16 + j*8
            save = bytes.fromhex('488985') + disp(-32-i*16+j*8)
            assert body.startswith(bytes.fromhex('488b87')+disp(offset)+save,pc)
            pc += 14
            reloads += bytes.fromhex('488b85')+disp(offset-frame)+save
    matches = [(site,dest) for site,dest in jumps if start<=site<stop and
               site-len(reloads)>=pc and body[site-len(reloads):site]==reloads and body[site]==233]
    (site,dest), = matches
    assert dest==pc, ('tail target',dest,pc)
    return site


def inspect(raw, opts, image, evidence=None):
    functions = expected(raw)
    body, symbols, base = sections(raw, opts, image)
    starts, calls, jumps, syscalls = [], [], [], []
    boundaries = set()
    previous = {}
    for ip, end, ins, packed in decode(body):
        op = ins[0]
        boundaries.add(ip)
        previous[end] = op
        if op==b'push':
            assert body.startswith(PROLOGUE,ip)
            starts.append(ip)
        if op==b'call':
            calls.append((ip,target(end,ins,packed)))
        elif op in JUMP:
            jumps.append((ip,target(end,ins,packed)))
        elif op==b'syscall':
            syscalls.append(ip)
        else:
            assert op in OPS, (op,hex(ip))
    launch = opts[0]=='exec-wide'
    assert starts and starts[0]==(366 if launch else 0)
    assert (len(syscalls)==6 and max(syscalls)<starts[0]) if launch else not syscalls
    assert len(starts)==len(functions)+(len(symbols) or 1), (len(starts),len(functions),len(symbols))
    external = {}
    if symbols:
        assert sorted(symbols)==starts[len(functions):]
        for begin,end in zip(starts[len(functions):],starts[len(functions)+1:]+[len(body)]):
            symbol,size = symbols[begin]
            assert size==end-begin and symbol in functions
            external[begin] = [symbol]
        entries = starts[:len(functions)]
    else:
        external[starts[0]] = [next(iter(functions))]
        entries = starts[1:]
    prefix = bytes.fromhex('81 ea') if opts[0]=='bounded-flat' else bytes.fromhex('48 81 ec')
    assert all(body.startswith(PROLOGUE+prefix,e) for e in entries)
    regions = ([0] if launch else []) + starts
    assert all(previous[end] in END for end in regions[1:]+[len(body)])
    addresses = dict(zip(functions,entries,strict=True))
    source_calls = {addresses[name]:[addresses[c] for c in children] for name,children in functions.items()}
    plans = {addr:[addresses[name] for name in names] for addr,names in external.items()}
    plans.update(source_calls)
    if launch:
        plans[0] = [starts[0]]
    seen = {start:[] for start in regions}
    for site, dest in calls:
        seen[regions[bisect_right(regions,site)-1]].append(dest)
    tails = []
    for name, names in functions.items():
        if name in names and opts[0]!='bounded-flat':
            assert names.count(name)==1
            start = addresses[name]
            stop = (regions+[len(body)])[bisect_right(regions,start)]
            site = tail(raw,name,body,start,stop,jumps)
            index = sum(start<=ip<site for ip,_ in calls)
            assert index==names.index(name)
            seen[start].insert(index,start)
            tails.append(site)
    for start, destinations in seen.items():
        assert destinations==plans[start], ('call identity',start,destinations[:4],plans[start][:4])
    for site,dest in jumps:
        assert dest in boundaries, ('instruction boundary',site,dest)
        assert bisect_right(regions,site)==bisect_right(regions,dest), ('branch region',site,dest)
    if evidence is not None:
        evidence.update(entries=entries, external=external, calls=calls, jumps=jumps, base=base,tails=tails)
    return dict(functions=len(entries),exports=len(symbols),entry_calls=len(external),
                launch_calls=int(launch),direct_source_calls=sum(map(len,functions.values()))-len(tails),tail_transfers=len(tails),
                branches=len(jumps),instructions=len(boundaries),code_bytes=len(body))


def one(root, images, row):
    raw = (root/row['path']).read_bytes()
    image = (images/row['v1_sha256']).read_bytes()
    assert digest(raw)==row['v1_sha256'] and digest(image)==row['sha256']
    try:
        return inspect(raw,row['command'],image)
    except Exception as e:
        raise ValueError(row['path'], str(e)) from e


def controls(root, images, rows):
    """Check deliberately changed bytes without loading them or using hash pins."""
    refused = []
    def load_case(key):
        row, = [r for r in rows if r['path']==key]
        raw = (root/key).read_bytes()
        image = (images/row['v1_sha256']).read_bytes()
        assert digest(raw)==row['v1_sha256'] and digest(image)==row['sha256']
        info = {}
        inspect(raw,row['command'],image,info)
        def check(label, position, delta, reason):
            offset = info['base'] + position
            altered = bytearray(image)
            n = struct.unpack_from('<i',altered,offset)[0]
            struct.pack_into('<i',altered,offset,n+delta)
            assert bytes(altered)!=image
            try:
                inspect(raw,row['command'],bytes(altered))
            except AssertionError as error:
                assert error.args and error.args[0][0]==reason, (label,str(error))
                refused.append(label)
                return
            raise AssertionError('accepted '+label)
        return info,check,sections(raw,row['command'],image)[0]

    info,check,body = load_case('examples/hia_bootstrap/components.hepta')
    first = min(info['external'])
    one, two = info['entries'][:2]
    for label,wrapper in [('export',True),('internal',False)]:
        pc,dest = next((ip,t) for ip,t in info['calls'] if (ip>=first)==wrapper)
        other = two if dest==one else one
        check(label+'_other_function',pc+1,other-dest,'call identity')
        check(label+'_inside_prologue',pc+1,1,'call identity')
    pc,dest = next((ip,t) for ip,t in info['jumps'] if ip<first and body[ip]==233)
    check('branch_inside_instruction',pc+1,2-dest,'instruction boundary')
    check('branch_into_next_function',pc+1,first-dest,'branch region')

    info,check,body = load_case('experiments/hia_wide_direct/bounded.hepta')
    site, = info['tails']
    dest = dict(info['jumps'])[site]
    assert body[dest:dest+3]==bytes.fromhex('488b85')
    check('tail_skips_instruction',site+1,7,'tail target')
    assert info['base']==176
    ip,dest = info['calls'][0]
    check('launcher_bypasses_wrapper',ip+1,info['entries'][0]-dest,'call identity')
    return refused


def main():
    from collections import Counter
    root,images,ledger = [Path(arg).resolve(strict=True) for arg in sys.argv[1:]]
    corpus = load(ledger)
    rejected = controls(root,images,corpus)
    aggregates = {}
    totals = Counter()
    reports = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row,report in zip(corpus,pool.map(lambda x:one(root,images,x),corpus),strict=True):
            counts = dict(inputs=1,**report)
            totals.update(counts)
            aggregates.setdefault(row['command'][0],Counter()).update(counts)
            reports.append(dict(path=row['path'],sha256=row['sha256'],**report))
    print(json.dumps(dict(schema='hia.x64.direct-transfers.v1',inputs=digest(ledger.read_bytes()),
                          source='13127fddfeb53bae9c595f2df8f5b1cc92237fd9',
                          totals=totals,by_mode=aggregates,rejected_controls=rejected,
                          per_file_sha256=digest(json.dumps(reports,separators=(',',':'),sort_keys=True).encode()),
                          executed=False),indent=2,sort_keys=True))


if __name__=='__main__':
    main()
