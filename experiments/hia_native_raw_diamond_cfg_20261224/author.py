"""Author finite variable-name canonical diamond DFA and exact HCFG6401 projection."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import argparse,ast,json,sys
from pathlib import Path
from hashlib import sha256
H=Path(__file__).resolve().parent
PRIOR="f11af98afc5b7e49773c5e24e51c828ace2285305965da40d36cc733bd56a7a4"
BUILDER="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
EXPORTS=["lex_start","lex_step","lex_finish","pair_start","pair_step","pair_finish","lookup_start","lookup_request","lookup_step","lookup_finish","raw_start","raw_step","raw_event","raw_finish","op_desc","branch_desc","jump_desc","return_desc","header_word","packet_word"]
SOURCE=r'''
def raw_start(tag:u64) -> u64:
    if tag == 40:
        return 1
    return 0

def advance(pos:u64,length:u64,count:u64) -> u64:
    return pos | (length * 65536) | (count * 16777216)

def raw_step(tag:u64,state:u64,byte:u64) -> u64:
    if tag != 40 or state == 0 or state >= 274877906944 or byte > 127:
        return 0
    pos=state&65535
    length=(state>>16)&255
    offset=(state>>24)&16383
    if offset>=8192 or length>128:
        return 0
    rule=raw_lookup(pos,byte)
    nxt=rule&65535
    expected=(rule>>16)&255
    mode=(rule>>24)&255
    if mode==2:
        if ascii_name(byte,length==0):
            if length==128:
                return 0
            return advance(pos,length+1,offset+1)
        if length==0 or byte!=expected:
            return 0
        return advance(nxt,0,offset+1)
    if length!=0:
        return 0
    if mode==3:
        if byte==49 or byte==50:
            return advance(nxt,0,offset+1)
        return 0
    if mode==1 or mode==5 or mode==6:
        if byte==expected:
            return advance(nxt,0,offset+1)
    return 0

def raw_event(tag:u64,state:u64,byte:u64) -> u64:
    if tag!=41 or raw_step(40,state,byte)==0:
        return 18446744073709551615
    pos=state&65535
    length=(state>>16)&255
    offset=(state>>24)&16383
    rule=raw_lookup(pos,byte)
    mode=(rule>>24)&255
    role=(rule>>32)&255
    opcode=(rule>>40)&255
    if mode==2 and ascii_name(byte,length==0)==False:
        return role | 256 | ((offset-length)*65536) | (offset*4294967296)
    if mode==6:
        oplen=(rule>>48)&255
        return role | 512 | ((offset-oplen)*65536) | (offset*4294967296) | (opcode*281474976710656)
    return 0

def raw_finish(tag:u64,state:u64) -> u64:
    if tag!=40 or state>=274877906944:
        return 0
    if (state&65535)==61000 and ((state>>16)&255)==0 and ((state>>24)&16383)<=8192:
        return 1
    return 0

def op_ok(block:u64,word:u64) -> bool:
    code=word&15
    lhs=(word>>4)&3
    rhs=(word>>6)&3
    if block>3 or (word>>8)!=0 or lhs>1 or rhs>1:
        return False
    if block==0:
        return code>=5 and code<=7
    return code>=2 and code<=4

def op_desc(tag:u64,block:u64,code:u64,lhs:u64,rhs:u64) -> u64:
    if tag!=42 or lhs==0 or lhs>2 or rhs==0 or rhs>2 or code>7:
        return 18446744073709551615
    w=code|((lhs-1)*16)|((rhs-1)*64)
    if op_ok(block,w):
        return w
    return 18446744073709551615

def branch_desc(tag:u64,cond:u64,t0:u64,a:u64,b:u64,t1:u64,c:u64,d:u64) -> u64:
    if tag!=42 or cond!=3 or t0<2 or t0>3 or t1<2 or t1>3 or t0==t1:
        return 18446744073709551615
    if a<1 or a>2 or b<1 or b>2 or c<1 or c>2 or d<1 or d>2:
        return 18446744073709551615
    return 3 | 16 | ((t0-1)*32) | 256 | ((t1-1)*512) | 4096 | ((a-1)*8192) | ((b-1)*32768) | ((c-1)*131072) | ((d-1)*524288)

def jump_desc(tag:u64,block:u64,target:u64,a:u64,b:u64) -> u64:
    if tag!=42 or block<1 or block>2 or target!=4 or a<1 or a>3 or b<1 or b>3:
        return 18446744073709551615
    return 2 | 96 | 256 | ((a-1)*8192) | ((b-1)*32768)

def return_desc(tag:u64,slot:u64) -> u64:
    if tag!=42 or slot<1 or slot>3:
        return 18446744073709551615
    return 1 | ((slot-1)*8)

def term_ok(block:u64,word:u64) -> bool:
    if (word>>21)!=0:
        return False
    k=word&7
    cond=((word>>3)&3)+1
    t0=((word>>5)&3)+1
    cnt0=(word>>7)&3
    t1=((word>>9)&3)+1
    cnt1=(word>>11)&3
    a=((word>>13)&3)+1
    b=((word>>15)&3)+1
    c=((word>>17)&3)+1
    d=((word>>19)&3)+1
    if block==0:
        return k==3 and cnt0==2 and cnt1==2 and branch_desc(42,cond,t0,a,b,t1,c,d)==word
    if block==1 or block==2:
        return k==2 and cnt0==2 and jump_desc(42,block,t0,a,b)==word
    if block==3:
        return k==1 and return_desc(42,cond)==word
    return False

def header_word(tag:u64,index:u64) -> u64:
    if tag!=42:
        return 18446744073709551615
    if index==0:
        return 3544390314469245768
    if index==1:
        return 4
    if index==2:
        return 2
    if index==3:
        return 0
    return 18446744073709551615

def packet_word(tag:u64,block:u64,op:u64,term:u64,index:u64) -> u64:
    if tag!=42 or op_ok(block,op)==False or term_ok(block,term)==False or index>31:
        return 18446744073709551615
    if index==0:
        return 2
    if index==1:
        return 1
    if index==2:
        return term&7
    if index==3:
        return (term>>3)&3
    if index==4:
        return (term>>5)&3
    if index==5:
        return (term>>7)&3
    if index==6:
        return (term>>9)&3
    if index==7:
        return (term>>11)&3
    if index==8:
        return (term>>13)&3
    if index==9:
        return (term>>15)&3
    if index==12:
        return (term>>17)&3
    if index==13:
        return (term>>19)&3
    if index==16:
        return op&15
    if index==17:
        return (op>>4)&3
    if index==18:
        return (op>>6)&3
    return 0
'''
def generate(root,prior):
    from hashlib import sha256
    def sha(b):return sha256(b).hexdigest()
    if sha(prior.read_bytes())!=PRIOR or sha((root/"tools/generate_hia_selfhost.py").read_bytes())!=BUILDER:raise ValueError("exact prior source")
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
    # Reuse exact original lexical/pair/lookup Core function bodies.
    p=assemble_program(prior.read_bytes()).as_dict()
    keep={"ascii_name","lex_start","lex_step","lex_finish","pair_start","pair_step","pair_finish","lookup_count","lookup_progress","lookup_match","lookup_ok","lookup_start","lookup_request","lookup_step","lookup_finish"}
    allfn={x["name"]:x for x in p["functions"]}
    while True:
        found={o["attrs"]["function"] for name in keep for b in allfn[name]["blocks"] for o in b["ops"] if o["op"]=="call"}
        if found<=keep:break
        keep|=found
    inherited=[x for x in p["functions"] if x["name"] in keep]
    assert {x["name"] for x in inherited}==keep
    rows=[];roles={};pos=1;auto=2
    def new():
        nonlocal auto
        v=auto;auto+=1;return v
    def edge(start,next,mode,byte,role=0,op=0,length=0):
        rows.append(dict(pos=start,nxt=next,mode=mode,byte=byte,role=role,op=op,length=length))
    def fixed(text):
        nonlocal pos
        for b in text.encode("ascii"):
            nxt=new();edge(pos,nxt,1,b);pos=nxt
    def version():
        nonlocal pos
        nxt=new();edge(pos,nxt,3,0);pos=nxt
    def name(label,delim,path=None):
        nonlocal pos
        role=len(roles)+1;roles[label]={"role":role,"path":path};nxt=new();edge(pos,nxt,2,ord(delim),role);pos=nxt
    def opcode(block,codes):
        nonlocal pos
        prefixes={b"":pos};end=new();seen=set()
        for code,text in codes:
            raw=text.encode()
            for i,b in enumerate(raw):
                a=raw[:i];c=raw[:i+1]
                if c not in prefixes:prefixes[c]=new()
                key=(prefixes[a],b)
                if key not in seen:edge(prefixes[a],prefixes[c],5,b);seen.add(key)
            edge(prefixes[raw],end,6,40,block+1,code,len(raw))
        pos=end
    fixed("hia-asm.v");version();fixed(" hepta.hia.program.v8 ");name("module","\n","/module");fixed("exports(");name("export",")");fixed("\nfn ");name("function","(")
    for j in range(2):name(f"formal{j}",":",f"/functions/0/params/{j}");fixed("u64," if j==0 else "u64) -> (u64) effects() entry(")
    name("entry",")");fixed("\n")
    for i in range(4):
        bp=f"/functions/0/blocks/{i}"
        fixed("block ");name(f"b{i}_label","(")
        for j in range(2):name(f"b{i}_p{j}",":",bp+f"/params/{j}");fixed("u64," if j==0 else "u64)\n  ")
        name(f"b{i}_out",":",bp+"/ops/0/out/0");fixed("bool = " if i==0 else "u64 = ")
        opcode(i,[(5,"compare.eq"),(6,"compare.ne"),(7,"compare.lt")] if i==0 else [(2,"int.add.wrap"),(3,"int.sub.wrap"),(4,"int.mul.wrap")])
        name(f"b{i}_lhs",",",bp+"/ops/0/args/0");name(f"b{i}_rhs",")",bp+"/ops/0/args/1");fixed("\n  ")
        if i==0:
            fixed("branch ");name("cond"," ",bp+"/term/cond")
            for branch in ("then","else"):
                name(branch+"_target","(",bp+f"/term/{branch}/target");name(branch+"_a",",",bp+f"/term/{branch}/args/0");name(branch+"_b",")",bp+f"/term/{branch}/args/1")
                fixed(" " if branch=="then" else "\n")
        elif i<3:
            fixed("jump ");name(f"b{i}_target","(",bp+"/term/target");name(f"b{i}_a",",",bp+"/term/args/0");name(f"b{i}_b",")",bp+"/term/args/1");fixed("\n")
        else:
            fixed("ret(");name("ret",")",bp+"/term/values/0");fixed("\nend\n")
    assert max(r["nxt"] for r in rows)==pos
    rows[-1]["nxt"]=61000
    # One flat pure lookup based on each fixed-position rule/trie edge.
    text='hia-asm.v1 hepta.hia.program.v8 lookup_only\nexports(raw_lookup)\nfn raw_lookup(pos:u64,byte:u64) -> (u64) effects() entry(entry)\nblock entry(pos:u64,byte:u64)\n  z:u64 = const() {"value":0}\n'
    prev="z"
    for i,r in enumerate(rows):
        val=r["nxt"]+(r["byte"]<<16)+(r["mode"]<<24)+(r["role"]<<32)+(r["op"]<<40)+(r["length"]<<48)
        text+=f'  p{i}:u64 = const() {{"value":{r["pos"]}}}\n  v{i}:u64 = const() {{"value":{val}}}\n  hitp{i}:bool = compare.eq(pos,p{i})\n'
        h=f"hitp{i}"
        if r["mode"] in (5,6):
            text+=f'  b{i}:u64 = const() {{"value":{r["byte"]}}}\n  hb{i}:bool = compare.eq(byte,b{i})\n  hit{i}:bool = bool.and(hitp{i},hb{i})\n';h=f"hit{i}"
        text+=f'  out{i}:u64 = select({h},v{i},{prev})\n';prev=f"out{i}"
    text+=f"  ret({prev})\nend\n"
    lookup=assemble_program(text).as_dict()["functions"][0]
    nodes=ast.parse(SOURCE).body;signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    signatures.update({"raw_lookup":(["u64","u64"],"u64"),"ascii_name":(["u64","bool"],"bool")})
    names={n:n for n in signatures};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":n.name,"params":[b.param(x) for x in b.params],"returns":[b.returns],"effects":["trap"] if n.name not in ("advance","raw_start","header_word") else [],"entry":"b0","blocks":b.blocks})
    doc=compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"canonical_raw_diamond_cfg","exports":EXPORTS,"functions":inherited+[lookup]+fs})
    grammar=json.dumps({"schema":"hepta.experimental.canonical-raw-diamond.v1","raw_cap":8192,"name_cap":128,"roles":roles,"rows":rows},sort_keys=True,indent=2)+"\n"
    return render_assembly(doc),grammar
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-root",type=Path,required=True);p.add_argument("--prior",type=Path,required=True);p.add_argument("--check",action="store_true");a=p.parse_args()
    data,grammar=generate(a.source_root.resolve(),a.prior.resolve())
    for n,s in (("front.hepta",data),("grammar.json",grammar)):
        f=H/n
        if a.check:
            if f.read_text()!=s:raise ValueError("source differs "+n)
        else:f.write_text(s)
    print(json.dumps({"source_sha256":sha256(data.encode()).hexdigest(),"bytes":len(data.encode())}))
if __name__=="__main__":main()
