"""Actual native differential controls for bounded index word observations.

The independent scalar key routine is read from the original pinned author.
The original scalar zero/hex routines remain the shared source definitions.
No query budget, page schema, I/O continuation or commit rule is changed here.
"""
from __future__ import annotations
import argparse, ast, ctypes, gzip, json, random, struct, subprocess
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_mcp_service import document
from tools.generate_hia_mcp_request_audit_common import authored
from tools.generate_hia_mcp_request_audit_index_tree import SOURCE as TREE
from tools.generate_hia_mcp_request_audit_index_state import SOURCE as INDEX

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_INDEX_AUTHOR_SHA256 = '1ebfe4a9ea6de1bbfde6fe771475345ff836227c88a622faea2aff7b5d050249'
REJECT = 4294967295

def function(source, name):
    found = [node for node in ast.parse(source).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    assert len(found) == 1, name
    return ast.get_source_segment(source, found[0])

def harness(original):
    if original is None:
        names = ('tree_lowerhex', 'tree_zeroes')
        tail = '\n'.join(function(TREE, name)
                         for name in ('tree_hex_word', *names))
        tail += '\n'+function(INDEX, 'index_key_order')
    else:
        names = ('lowerhex', 'zeroes')
        tail = function(original, 'index_key_order')
    main = '''def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 16 or length(s) > 4112 or length(o) < 8 or length(w) < 8192:
        return 4294967295
    operation = uint(s,0)
    size = uint(s,8)
    if operation > 2 or size > 4096:
        return 4294967295
    if operation == 2:
        if size != 64 or length(s) != 144:
            return 4294967295
    elif length(s) != 16+size:
        return 4294967295
    copy_input(s,w,16,32,length(s)-16)
    if operation == 0:
        value = choose(HEX(w,32,size),1,0)
    elif operation == 1:
        value = choose(ZERO(w,32,size),1,0)
    else:
        value = index_key_order(w,32,96)
    word_store(o,0,value)
    return 8
'''
    return authored(main.replace('HEX(', names[0]+'(').replace('ZERO(', names[1]+'(')+'\n'+tail)

def cases():
    spans = list(range(18))+[31,32,33,63,64,65,127,128,129,4095,4096]
    alphabet = b'0123456789abcdef'
    for size in spans:
        value = (alphabet*((size+15)//16))[:size]
        yield 'hex-span-'+str(size), 0, value, None
        yield 'zero-span-'+str(size), 1, bytes(size), None
        if size:
            for at in sorted({0,size//2,size-1}):
                for value in [1,2,64,128,255]:
                    data = bytearray(size); data[at] = value
                    yield f'zero-edge-{size}-{at}-{value}', 1, bytes(data), None
    for at in range(64):
        for value in range(256):
            data = bytearray(alphabet*4); data[at] = value
            yield f'hex-every-byte-{at}-{value}', 0, bytes(data), None
    for at in range(4096):
        data=bytearray(4096);data[at]=1 << (at%8)
        yield 'zero-page-bit-'+str(at), 1, bytes(data), None
    pairs=[(0,255),(255,0),(47,48),(57,58),(96,97),(102,103),(127,128),(128,127)]
    for at in range(64):
        for left,right in pairs:
            a=bytearray(b'0'*64);b=bytearray(a)
            a[at]=left;b[at]=right
            if at<63:a[at+1]=255;b[at+1]=0
            yield f'key-first-difference-{at}-{left}-{right}', 2, bytes(a), bytes(b)
    rng=random.Random(426280105)
    for number in range(2048):
        size=rng.choice(spans)
        data=bytes(rng.choice(alphabet) for _ in range(size))
        if size and number%3:
            at=rng.randrange(size);data=data[:at]+bytes([rng.randrange(256)])+data[at+1:]
        yield 'hex-mixed-'+str(number),0,data,None
        a=bytes(rng.randrange(256) for _ in range(64))
        prefix=rng.randrange(65)
        b=a[:prefix]+bytes(rng.randrange(256) for _ in range(64-prefix))
        yield 'key-mixed-'+str(number),2,a,b

def qualify(compiler, original_index_author, output):
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    compiler_raw=compiler.read_bytes()
    original_raw=original_index_author.read_bytes()
    assert sha256(original_raw).hexdigest()==ORIGINAL_INDEX_AUTHOR_SHA256
    module=ast.parse(original_raw.decode())
    original=next(ast.literal_eval(node.value) for node in module.body
                  if isinstance(node,ast.Assign)
                  and any(isinstance(x,ast.Name) and x.id=='SOURCE' for x in node.targets))
    report={'schema':'hepta.hia.index-word-native-differential.v1','passed':False,
            'scope':'actual native bounded scalar/word observations; not whole cold',
            'compiler':{'bytes':len(compiler_raw),'sha256':sha256(compiler_raw).hexdigest()},
            'original_index_author_sha256':sha256(original_raw).hexdigest(),
            'sources':{},'images':{},'cases':0,'counts':{}}
    selected=[ROOT/'tools/generate_hia_mcp_request_audit_index_tree.py',
              ROOT/'tools/generate_hia_mcp_request_audit_index_state.py',
              ROOT/'tools/generate_hia_mcp_request_audit_common.py',
              ROOT/'tools/generate_hia_mcp_service_owner_common.py']
    captured={str(path.relative_to(ROOT)):path.read_bytes() for path in selected}
    report['sources']={name:sha256(raw).hexdigest() for name,raw in captured.items()}
    images={}
    workspace=ctypes.create_string_buffer(8192+64)
    address=ctypes.addressof(workspace)+32
    answer=ctypes.create_string_buffer(8+32)
    stream_hash=sha256()
    try:
        for name, old in [('original',original),('word',None)]:
            text=render_assembly(document(harness(old),'index_words_'+name)).encode()
            (output/(name+'.hepta')).write_bytes(text)
            run=subprocess.run([str(compiler),'compile'],input=text,capture_output=True,
                               env={'PATH':''},cwd=ROOT,timeout=240)
            assert run.returncode==0 and not run.stderr and 0<len(run.stdout)<=1<<20,(name,run.returncode,run.stderr)
            (output/(name+'.flat')).write_bytes(run.stdout)
            images[name]=NativeHiaJsonImage(run.stdout,sha256(run.stdout).hexdigest())
            report['images'][name]={'source_sha256':sha256(text).hexdigest(),
                                   'bytes':len(run.stdout),'sha256':sha256(run.stdout).hexdigest()}
        with gzip.GzipFile(filename=str(output/'observations.jsonl.gz'),mode='wb',mtime=0) as stream:
            for label,kind,a,b in cases():
                payload=a if b is None else a+b
                request=struct.pack('<2Q',kind,len(a))+payload
                raw=ctypes.create_string_buffer(request)
                expected=(all(ch in b'0123456789abcdef' for ch in a) if kind==0 else
                          not any(a) if kind==1 else 0 if a<b else 2 if a>b else 1)
                observations={}
                states=[]
                for name,image in images.items():
                    ctypes.memset(workspace,0xa5,len(workspace))
                    ctypes.memset(answer,0xa7,len(answer))
                    status=image._entry(raw,len(request),answer,8,address,8192)
                    emitted=answer.raw[:8]
                    assert status==8 and struct.unpack('<Q',emitted)[0]==expected,(label,name,status,emitted.hex(),expected)
                    assert answer.raw[8:]==b'\xa7'*32 and raw.raw[:len(request)]==request,(label,name,'output/input')
                    assert workspace.raw[:32]==workspace.raw[-32:]==b'\xa5'*32,(label,name,'workspace edges')
                    state=ctypes.string_at(address,8192)
                    assert state[:32]==b'\xa5'*32 and state[32:32+len(payload)]==payload
                    assert state[32+len(payload):]==b'\xa5'*(8192-32-len(payload)),(label,name,'pure observation')
                    states.append(state)
                    observations[name]={'status':status,'output_hex':emitted.hex()}
                assert states[0]==states[1],label
                row={'case':label,'input_hex':request.hex(),'native':observations}
                line=(json.dumps(row,separators=(',',':'))+'\n').encode()
                stream.write(line);stream_hash.update(line)
                report['cases']+=1
                report['counts'][str(kind)]=report['counts'].get(str(kind),0)+1
        assert compiler.read_bytes()==compiler_raw
        assert original_index_author.read_bytes()==original_raw
        assert all((ROOT/name).read_bytes()==raw for name,raw in captured.items())
        report.update(passed=True,raw_observation_sha256=stream_hash.hexdigest(),
                      compressed_sha256=sha256((output/'observations.jsonl.gz').read_bytes()).hexdigest())
        return report
    finally:
        (output/'qualification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('compiler','original-index-author','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    report=qualify(args.compiler.resolve(),args.original_index_author.resolve(),args.output.resolve())
    print(json.dumps({key:report[key] for key in ('passed','cases','counts','raw_observation_sha256')}))

if __name__=='__main__':
    main()
