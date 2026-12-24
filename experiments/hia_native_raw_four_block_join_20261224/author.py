"""Author separate bounded raw four-block pure diamond-join native DFA and descriptor."""
from pathlib import Path
import ast,sys,json
CORE,LEX,OUT=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
# Each emitted lookup record: next16, expected8, mode8, role8, opcode8.
rows=[];counter=1
def node():
 global counter
 x=counter;counter+=1;return x
def edge(a,b,n,mode=1,role=0,op=0):
 z={'id':a,'byte':b,'next':n,'mode':mode,'role':role,'op':op}
 if any(r['id']==a and r['byte']==b for r in rows):assert z in rows
 else:rows.append(z)
def lit(a,text,end=None,mode=1,role=0,op=0):
 if isinstance(text,str):text=text.encode()
 for i,b in enumerate(text):
  final=i==len(text)-1;r=next((x for x in rows if x['id']==a and x['byte']==b),None)
  if r:
   n=r['next'];assert not final or end is None or end==n
  else:
   n=end if final and end is not None else node();edge(a,b,n,mode if final else (6 if mode==7 else mode),role if final else 0,op if final else 0)
  a=n
 return a
def name(a,delim,role,end=None,mode=2):
 n=node() if end is None else end;edge(a,ord(delim),n,mode,role);return n
def fixed(a,s,end=None):return lit(a,s,end)
def choices(a,options,end,role):
 # opcode trie preserving explicit actual opening-paren event, even shared prefixes
 for op,word in options:lit(a,word+'(',end,7,role,op)
 return end
def params(a,base,n):
 for i in range(n):
  a=name(a,':',base+i);a=fixed(a,'u64,' if i<n-1 else 'u64)')
 return a
start=node();assert start==1
a=fixed(start,'hia-asm.v');version=a;after_ver=node();edge(version,0,after_ver,3)
a=fixed(after_ver,' hepta.hia.program.v8 ');a=name(a,'\n',1);a=fixed(a,'exports(');a=name(a,')',2);a=fixed(a,'\nfn ');a=name(a,'(',3);a=params(a,4,4);a=fixed(a,' -> (u64) effects() entry(');a=name(a,')',8);a=fixed(a,'\nblock ');a=name(a,'(',9)
entry_choice=a;explicit=node();star=node();edge(entry_choice,0,explicit,4,10);a=params(explicit,10,4);first_line=node();fixed(a,'\n  ',first_line);fixed(star,')\n  ',first_line)
# First destination type chooses unsigned/equality comparison or first signed cast.
a=name(first_line,':',20);u=node();si=node();edge(a,ord('b'),u,6);edge(a,ord('i'),si,6)
u=fixed(u,'ool = ');args=node();choices(u,[(7,'compare.eq'),(8,'compare.lt')],args,20);a=name(args,',',21);a=name(a,')',22);branch=node();fixed(a,'\n  ',branch)
si=fixed(si,'64 = ');args=node();choices(si,[(10,'int.cast')],args,20);a=name(args,')',21);a=fixed(a,' {"mode":"wrap"}\n  ');a=name(a,':',22);a=fixed(a,'i64 = ');args=node();choices(a,[(10,'int.cast')],args,22);a=name(args,')',23);a=fixed(a,' {"mode":"wrap"}\n  ');a=name(a,':',24);a=fixed(a,'bool = ');args=node();choices(a,[(9,'compare.lt')],args,24);a=name(args,',',25);a=name(a,')',26);fixed(a,'\n  ',branch)
a=fixed(branch,'branch ');a=name(a,' ',30);a=name(a,'(',31)
for i in range(4):a=name(a,',' if i<3 else ')',32+i)
a=fixed(a,' ');a=name(a,'(',36)
for i in range(4):a=name(a,',' if i<3 else ')',37+i)
a=fixed(a,'\nblock ')
ops=[(1,'int.add.wrap'),(2,'int.sub.wrap'),(3,'int.mul.wrap'),(4,'bit.and'),(5,'bit.or'),(6,'bit.xor')]
special={}
def arm(a,base):
 a=name(a,'(',base);a=params(a,base+1,4);line=fixed(a,'\n  ')
 dest=node();keyword=node();edge(line,0,dest,5,base+5,1);special[line]=keyword
 a=fixed(dest,'u64 = ');arg=node();choices(a,ops,arg,base+5);a=name(arg,',',base+6);a=name(a,')',base+7);fixed(a,'\n  jump ',keyword)
 # identity path consumes exact "jump " in mode5; assignment path fixed jump.
 a=name(keyword,'(',base+8);a=name(a,',',base+9);a=name(a,')',base+10);return fixed(a,'\nblock ')
a=arm(a,50);a=arm(a,70);a=name(a,'(',90);a=params(a,91,2);line=fixed(a,'\n  ');dest=node();keyword=node();edge(line,0,dest,5,93,2);special[line]=keyword
a=fixed(dest,'u64 = ');arg=node();choices(a,ops,arg,93);a=name(arg,',',94);a=name(a,')',95);fixed(a,'\n  ret(',keyword)
a=name(keyword,')',96);terminal=fixed(a,'\nend\n')
assert counter<65536
# Actual helper DSL generates bounded dispatch groups. No raw source grammar logic in host at run time.
parts=[];groups=[]
for first in range(0,counter,24):
 fn='dfa_'+str(first//24);groups.append((fn,first));text=f'def {fn}(pos:u64,byte:u64)->u64:\n'
 for r in rows:
  if first<=r['id']<first+24:
   cond=f'pos=={r["id"]}'
   if r['mode'] in (6,7):cond+=f' and byte=={r["byte"]}'
   val=r['next']|(r['byte']<<16)|(r['mode']<<24)|(r['role']<<32)|(r['op']<<40)
   text+=f'    if {cond}:\n        return {val}\n'
 text+='    return 0\n';parts.append(text)
parts.append('def lookup(pos:u64,byte:u64)->u64:\n'+''.join(f'    if pos<{first+24}:\n        return {fn}(pos,byte)\n' for fn,first in groups)+'    return 0\n')
parts.append('def special_target(pos:u64)->u64:\n'+''.join(f'    if pos=={k}:\n        return {v}\n' for k,v in special.items())+'    return 0\n')
parts.append(f'''
def ascii_id(ch:u64,first:u64)->u64:
    if ch==95 or (ch>=65 and ch<=90) or (ch>=97 and ch<=122):
        return 1
    if first==0 and ch>=48 and ch<=57:
        return 1
    return 0

def keyword_char(kind:u64,n:u64,ch:u64)->u64:
    if kind==1:
        if (n==0 and ch==106) or (n==1 and ch==117) or (n==2 and ch==109) or (n==3 and ch==112):
            return 1
    else:
        if kind==2 and ((n==0 and ch==114) or (n==1 and ch==101) or (n==2 and ch==116)):
            return 1
    return 0

def raw_start(tag:u64)->u64:
    if tag==51:
        return 1
    return 0

def state_word(pos:u64,ln:u64,count:u64,flags:u64)->u64:
    return pos|(ln<<16)|(count<<24)|(flags<<40)

def raw_step(tag:u64,state:u64,ch:u64)->u64:
    if tag!=51 or state==0 or state>>43!=0 or ch>127:
        return 0
    pos=state&65535
    ln=(state>>16)&255
    count=(state>>24)&65535
    flags=state>>40
    if count>=16384 or ln>128:
        return 0
    v=lookup(pos,ch)
    if v==0:
        return 0
    nx=v&65535
    ex=(v>>16)&255
    mode=(v>>24)&255
    op=(v>>40)&255
    if mode==2:
        if ascii_id(ch,choose(ln==0,1,0))!=0:
            if ln==128:
                return 0
            return state_word(pos,ln+1,count+1,flags)
        if ch==ex and ln!=0:
            return state_word(nx,0,count+1,flags)
        return 0
    if mode==5:
        if ascii_id(ch,choose(ln==0,1,0))!=0:
            if ln==128:
                return 0
            ok=0
            if keyword_char(op,ln,ch)!=0 and (ln==0 or (flags&4)!=0):
                ok=4
            return state_word(pos,ln+1,count+1,(flags&3)|ok)
        if ln==0:
            return 0
        if ch==58:
            return state_word(nx,0,count+1,flags&3)
        if (flags&4)!=0 and ((op==1 and ln==4 and ch==32) or (op==2 and ln==3 and ch==40)):
            return state_word(special_target(pos),0,count+1,flags&3)
        return 0
    if ln!=0 or (flags&4)!=0:
        return 0
    if mode==3:
        if ch==49:
            return state_word(nx,0,count+1,flags)
        if ch==50:
            return state_word(nx,0,count+1,flags|1)
        return 0
    if mode==4:
        if ch==42 and (flags&1)!=0:
            return state_word({star},0,count+1,flags|2)
        if ascii_id(ch,1)!=0:
            return state_word(nx,1,count+1,flags)
        return 0
    if ch!=ex or (mode!=1 and mode!=6 and mode!=7):
        return 0
    return state_word(nx,0,count+1,flags)

def raw_finish(tag:u64,state:u64)->u64:
    if tag!=51 or state==0 or state>>43!=0 or (state&65535)!={terminal} or ((state>>16)&255)!=0 or ((state>>24)&65535)==0 or ((state>>24)&65535)>16384 or ((state>>40)&4)!=0:
        return 0
    return 1

def op_len(op:u64)->u64:
    if op==1 or op==2 or op==3:
        return 12
    if op==5:
        return 6
    if op==4 or op==6:
        return 7
    if op==10:
        return 8
    return 10

def raw_event(tag:u64,state:u64,ch:u64)->u64:
    if tag!=52 or raw_step(51,state,ch)==0:
        return 18446744073709551615
    pos=state&65535
    ln=(state>>16)&255
    off=(state>>24)&65535
    v=lookup(pos,ch)
    mode=(v>>24)&255
    role=(v>>32)&255
    op=(v>>40)&255
    if mode==7:
        sz=op_len(op)
        return role|512|((off-sz)<<16)|(off<<32)|(op<<48)
    if (mode==2 and ln!=0 and ascii_id(ch,0)==0) or (mode==5 and ch==58):
        return role|256|((off-ln)<<16)|(off<<32)
    return 0

def pair_guard(tag:u64,observed:u64,wanted:u64)->u64:
    if tag==53 and (wanted==1 or wanted==2) and observed==wanted:
        return 1
    return 0

def slot4(tag:u64,a:u64,b:u64,c:u64,d:u64)->u64:
    if tag!=53 or a<1 or a>2 or b<1 or b>2 or c<1 or c>2 or d<1 or d>2:
        return 5
    v=0
    n=0
    if a==1:
        v=0
        n=n+1
    if b==1:
        v=1
        n=n+1
    if c==1:
        v=2
        n=n+1
    if d==1:
        v=3
        n=n+1
    if n==0:
        return 4
    if n==1:
        return v
    return 5

def kind_word(tag:u64,first:u64,second:u64,third:u64)->u64:
    if tag!=53:
        return 18446744073709551615
    if (first==7 or first==8) and second==0 and third==0:
        return first-7
    if first==10 and second==10 and third==9:
        return 2
    return 18446744073709551615

def pack_head(tag:u64,kind:u64,a:u64,b:u64)->u64:
    if tag!=53 or kind>2 or a>3 or b>3:
        return 18446744073709551615
    return kind|(a<<2)|(b<<4)

def pack_arm(tag:u64,which:u64,op:u64,a:u64,b:u64)->u64:
    if tag!=53 or which>1 or op>6 or a>3 or b>3 or (op==0 and b!=0):
        return 18446744073709551615
    w=op|(a<<3)|(b<<5)
    return w<<(6+which*7)

def pack_tail(tag:u64,op:u64,true_carry:u64,false_carry:u64)->u64:
    if tag!=53 or op>6 or true_carry>3 or false_carry!=true_carry or (op==0 and true_carry!=0):
        return 18446744073709551615
    return (op<<20)|(true_carry<<23)

def pack_desc(tag:u64,h:u64,t:u64,f:u64,j:u64)->u64:
    if tag!=53 or h>>6!=0 or (t&18446744073709543487)!=0 or (f&18446744073708511231)!=0 or (j&18446744073677045759)!=0:
        return 18446744073709551615
    desc=h|t|f|j
    if desc>>25!=0:
        return 18446744073709551615
    if pack_head(tag,desc&3,(desc>>2)&3,(desc>>4)&3)!=h or pack_arm(tag,0,(desc>>6)&7,(desc>>9)&3,(desc>>11)&3)!=t or pack_arm(tag,1,(desc>>13)&7,(desc>>16)&3,(desc>>18)&3)!=f or pack_tail(tag,(desc>>20)&7,(desc>>23)&3,(desc>>23)&3)!=j:
        return 18446744073709551615
    return desc
''')
# Derive exact mask literals from width geometry, not handwritten guesses.
s='\n'.join(parts)
s=s.replace('18446744073709543487',str(((1<<64)-1)^(((1<<7)-1)<<6))).replace('18446744073708511231',str(((1<<64)-1)^(((1<<7)-1)<<13))).replace('18446744073677045759',str(((1<<64)-1)^(((1<<5)-1)<<20)))
nodes=ast.parse(s).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_raw_join_cfg_frontend','exports':['raw_start','raw_step','raw_event','raw_finish','pair_guard','slot4','kind_word','pack_head','pack_arm','pack_tail','pack_desc'],'functions':functions}
generated=render_assembly(doc)
# Exact original full-name lexical and pair source bodies retained; only module/exports framing changes.
prefix=LEX.read_text().replace('native_ascii_identifier_stream','detached_raw_join_cfg_frontend').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,raw_start,raw_step,raw_event,raw_finish,pair_guard,slot4,kind_word,pack_head,pack_arm,pack_tail,pack_desc)')
text=prefix+generated[generated.index('fn '):];OUT.write_text(text);p=assemble_program(text.encode())
(OUT.parent/'grammar.json').write_text(json.dumps({'schema':'hepta.experimental.raw-four-block-join.v1','nodes':counter,'rows':rows,'terminal':terminal,'star_state':star,'special_targets':special,'name_cap':128,'raw_cap':16384,'tag_raw':51,'tag_event':52,'tag_pack':53,'scope':'canonical ASCII LF, explicit pure four-block join, v1/v2 entry params or v2 star, exact ordered branch/jump slots only'},sort_keys=True,indent=2)+'\n')
print(p.sha256,counter,len(rows))
