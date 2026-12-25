"""Separate source-only HIAEXT02 extension, preserving frozen prior HIAEXT01."""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAEXT02','little');PARSER=int.from_bytes(b'HIAEXP02','little');FAIL=0xfffffffd
BASE=Path(__file__).resolve().parents[1]/'hia-wave56-native-expression-neutral-tape-prep/expression-tape.source.dsl'
SHA='d44533895406f55239cd63ef6b58a60b750a568e341dbf4acb62ace1c6634b5b'
def source():
    b=BASE.read_bytes();assert hashlib.sha256(b).hexdigest()==SHA;s=b.decode('ascii')
    repl={
    'store_word(o,8,1)\n    store_word(o,16,nodes(s))':'store_word(o,8,2)\n    store_word(o,16,nodes(s))',
    'store_word(o,40,pos(b)-64)\n    store_word(o,48,0)\n    store_word(o,56,0)':'store_word(o,40,pos(b)-tape_start(s))\n    store_word(o,48,32)\n    store_word(o,56,tape_start(s))',
    'if load_word(s,0)!=MAGIC or load_word(s,8)!=1 or load_word(s,48)!=0 or load_word(s,56)!=0:':'if load_word(s,0)!=MAGIC or load_word(s,8)!=2 or load_word(s,48)!=0 or load_word(s,56)!=0:',
    'st=begin(o,m,64)\n    st=lit_schema(o,m,st)':'st=begin(o,m,tape_start(s))\n    st=lit_schema(o,m,st)',
    'while steps<2*n:\n        st=segment(s,o,m,st,i,phase)':'while steps<2*n:\n        if m!=0 and phase==0:\n            span_begin(s,o,st,i)\n        st=segment(s,o,m,st,i,phase)',
    'else:\n            if i==q:\n                return end(o,m,st)\n            p=parent(s,i,n)':'else:\n            if m!=0:\n                span_end(s,o,st,i)\n            if i==q:\n                if steps+1!=2*n-1:\n                    return 0\n                return end(o,m,st)\n            p=parent(s,i,n)',
    }
    for a,z in repl.items():assert s.count(a)==1,a;s=s.replace(a,z)
    # Output table indexed by native descriptor ordinal, never by hosted node kind.
    s+='''
def tape_start(s:readbuf)->u64:
    return 64+32*nodes(s)
def span_begin(s:readbuf,o:mutbuf,st:u64,i:u64)->u64:
    p=64+32*(i-1)
    store_word(o,p,pos(st)-tape_start(s))
    store_word(o,p+16,count(st))
    return 1
def span_end(s:readbuf,o:mutbuf,st:u64,i:u64)->u64:
    p=64+32*(i-1)
    store_word(o,p+8,pos(st)-tape_start(s))
    store_word(o,p+24,count(st))
    return 1
'''
    return s
def generate(root,output):
    R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    constants={'MAGIC':MAGIC,'PARSER':PARSER,'FAIL':FAIL}
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(source()))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_expression_neutral_spans','functions':fs});mx=max(len(b['params'])for f in doc['functions']for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs),'core_blocks':sum(len(f['blocks'])for f in doc['functions'])}
if __name__=='__main__':
    if sys.argv[1]=='--source-only':
        p=Path(sys.argv[2]);assert not p.exists();s=source();nodes=ast.parse(s).body;assert all(isinstance(x,ast.FunctionDef)for x in nodes)
        old={n.name:ast.dump(n,include_attributes=False)for n in ast.parse(BASE.read_bytes()).body};new={n.name:ast.dump(n,include_attributes=False)for n in nodes}
        assert set(old)<=set(new) and {k for k in old if old[k]!=new[k]}=={'tape','valid','walk'} and set(new)-set(old)=={'tape_start','span_begin','span_end'}
        p.write_text(s);print(json.dumps({'dsl_sha256':hashlib.sha256(s.encode()).hexdigest(),'functions':len(nodes),'changed_old_functions':['tape','valid','walk'],'new_functions':['tape_start','span_begin','span_end'],'native_compile':False}))
    else:print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
