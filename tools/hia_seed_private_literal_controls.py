"""Independent read/kill reachability oracles and admitted raw-wire controls."""
import ast
import copy
import struct

from tools.hia_seed_private_literals import HELPERS

MASK = (1 << 64) - 1

class Wire:
 def __init__(self,registers=16):
  self.registers=registers;self.code=[];self.data=[];self.labels={};self.functions=[]
 def label(self,name,function=False):
  assert name not in self.labels;self.labels[name]=len(self.code)
  if function:self.functions.append(name)
 def words(self,values):
  p=('data',len(self.data));self.data.append(tuple(values));return p
 def op(self,*words):self.code.append(tuple(words)+(0,)*(8-len(words)))
 def constant(self,slot,value):self.op(32,slot,value)
 def scalar(self,op,dest,a,b=0,c=0,width=64):
  self.op(op,dest,a,b,c,width,0,{1:0,8:6,16:7,32:8,64:9}[width])
 def shift(self,dest=5,value=3,amount=4,width=64,op=10):
  self.scalar(op,dest,value,amount,width=width)
 def resource(self,code,inputs,outputs,kind=3):
  self.op(38,self.words((code,kind,len(inputs),len(outputs))),self.words(inputs),len(inputs),self.words(outputs),len(outputs))
 def edge(self,target,slots):
  p=self.words((0,0,0));self.data[p[1]]=(('code',target),self.words(slots),len(slots));return p
 def jump(self,target,slots=()):self.op(36,self.edge(target,slots))
 def branch(self,cond,yes,no,yes_slots=(),no_slots=()):
  self.op(37,cond,self.edge(yes,yes_slots),self.edge(no,no_slots))
 def call(self,function,inputs,result=8):
  self.op(33,function,self.words(inputs),len(inputs),self.words([result]),1)
 def returned(self,slot):self.op(34,self.words([slot]),1)
 def pack(self):
  start=64+len(self.functions)*8;code_end=start+len(self.code)*64;offsets=[];end=code_end
  for values in self.data:offsets.append(end);end+=len(values)*8
  def v(x):
   if type(x) is int:return x&MASK
   k,i=x;return offsets[i] if k=='data' else start+64*self.labels[i]
  words=[int.from_bytes(b'HIAERW02','little'),self.registers,64,end,1,1,0,0]
  words += [start+64*self.labels[x] for x in self.functions]
  words += [v(x) for row in self.code for x in row]
  words += [v(x) for row in self.data for x in row]
  words += [8]
  return struct.pack('<'+'Q'*len(words),*words),start,code_end

def scope(source=HELPERS):
 def word(raw,offset):
  assert 0<=offset<=len(raw)-8 and offset%8==0
  return struct.unpack_from('<Q',raw,offset)[0]
 def get(w,offset):
  assert 0<=offset<=(1<<20)-8 and offset%8==0
  return w.get(offset,0)
 def put(w,offset,value):
  assert 850000<=offset<=850512 and offset%8==0
  w[offset]=value&MASK
 env=dict(readbuf=object,mutbuf=object,u64=int,word=word,get=get,put=put)
 exec(compile(ast.parse(source),'<private-literal-native-oracle>','exec'),env)
 return env

def analyze(wire,literal,env):
 raw,start,end=wire.pack();w={40:start,48:end};entries=[wire.labels[x] for x in wire.functions]
 owner=max(i for i,at in enumerate(entries) if at<=literal)
 w[850000]=start+entries[owner+1]*64 if owner+1<len(entries) else end
 targets=set(entries)
 for row in wire.code:
  pointers=row[1:2] if row[0]==36 else row[2:4] if row[0]==37 else []
  for p in pointers:targets.add(wire.labels[wire.data[p[1]][0][1]])
 for target in targets:w[700000+8*target]=1<<63
 return env['private_shift_literal'](raw,w,start+literal*64)

def graph_case(nodes):
 w=Wire();w.label('entry',True);w.constant(3,0xEDFACE);at=len(w.code);w.constant(4,7);w.shift()
 for index,node in enumerate(nodes):
  w.label(str(index));kind,*targets=node
  if kind=='read':w.returned(4)
  elif kind=='kill':w.constant(4,0);w.returned(5)
  elif kind=='stop':w.returned(5)
  elif kind=='jump':w.jump(str(targets[0]))
  else:w.branch(3,str(targets[0]),str(targets[1]))
 return w,at

def oracle_dead(nodes):
 visited=set();pending=[0]
 while pending:
  i=pending.pop()
  if i in visited:continue
  visited.add(i);kind,*targets=nodes[i]
  if kind=='read':return False
  pending.extend(targets)
 return True

def cases():
 rows=[];value=0xFEDCBA9876543210
 def begin(amount=7,width=64,dest=5,op=10):
  w=Wire();w.label('entry',True);w.constant(3,value);at=len(w.code);w.constant(4,amount);w.shift(dest=dest,width=width,op=op)
  return w,at
 def add(name,w,at,elide,result=None,trap=False):
  rows.append(dict(name=name,wire=w,literal=at,elide=elide,result=result,trap=trap))
 for width in (1,8,16,32,64):
  for amount in sorted({0,width-1,width,width+1,MASK}):
   for op in (9,10):
    w,at=begin(amount,width,op=op);w.returned(5);ok=amount<width
    result=((value<<amount) if op==9 else (value>>amount))&((1<<width)-1) if ok else None
    add(f'width-{width}-{amount}-{op}',w,at,int(ok),result,not ok)
 w,at=begin(dest=4);w.returned(4);add('shift-overwrites-amount',w,at,1,value>>7)
 w,at=begin();w.returned(4);add('return-reads-amount',w,at,0,7)
 for i in (0,1,2):
  w,at=begin();operands=[3,3,3];operands[i]=4;w.scalar(27,4,*operands);w.returned(4)
  add(f'scalar-read-before-write-{i}',w,at,0,7 if i==1 else value)
 w,at=begin();w.constant(4,42);w.returned(4);add('constant-overwrite',w,at,1,42)
 w,at=begin();w.scalar(1,4,3,3);w.returned(4);add('scalar-overwrite',w,at,1,value*2&MASK)
 w,at=begin();w.resource(3,[0],[4]);w.returned(4);add('resource-overwrite',w,at,1,64)
 w,at=begin();w.resource(24,[0,4],[4]);w.returned(4);add('resource-read-before-write',w,at,0,int.from_bytes(bytes(range(7,15)),'little'))
 for truth in (0,1):
  w,at=begin();w.constant(7,truth);w.branch(7,'kill','read')
  w.label('kill');w.constant(4,42);w.returned(4);w.label('read');w.returned(4)
  add(f'one-branch-reads-{truth}',w,at,0,42 if truth else 7)
  w,at=begin();w.constant(7,truth);w.branch(7,'left','right')
  w.label('left');w.constant(4,42);w.returned(4);w.label('right');w.constant(4,43);w.returned(4)
  add(f'both-branches-overwrite-{truth}',w,at,1,42 if truth else 43)
 w,at=begin();w.branch(4,'after','after');w.label('after');w.returned(5);add('branch-condition',w,at,0,value>>7)
 for mapping,elide,result,name in [((0,1,2,3,3),1,value,'overwrite'),((0,1,2,3,4),0,7,'read-before-write'),((0,1,2),0,7,'no-overwrite')]:
  w,at=begin();w.jump('after',mapping);w.label('after');w.returned(4);add('parallel-edge-'+name,w,at,elide,result)
 w,at=begin();w.call(1,(0,1,2));w.returned(5);w.label('callee',True);w.constant(9,5);w.returned(9)
 add('call-conservative',w,at,0,value>>7)
 w=Wire();w.label('entry',True);w.constant(3,0xED00);w.jump('literal',(0,1,2,3));w.label('literal');at=len(w.code);w.constant(4,7);w.shift();w.returned(5)
 add('literal-block-entry',w,at,1,0xED00>>7)
 w=Wire();w.label('entry',True);w.constant(3,0xED00);w.constant(4,2);w.jump('shift',(0,1,2,3,4));at=len(w.code);w.constant(4,7);w.label('shift');w.shift();w.returned(5)
 add('shift-block-entry',w,at,0,0xED00>>2)
 w,at=begin();w.label('loop');w.constant(7,0);w.branch(7,'loop','done');w.label('done');w.returned(5);add('dead-loop-exit',w,at,1,value>>7)
 w,at=begin();w.labels['shift']=at+1;w.constant(7,0);w.branch(7,'shift','done');w.label('done');w.returned(5);add('backedge-to-shift',w,at,0,value>>7)
 for count in (63,64,65):
  w,at=begin()
  for i in range(count):
   w.label(str(i))
   if i+1<count:w.jump(str(i+1))
   else:w.returned(5)
  add(f'queue-{count}',w,at,int(count<=64),value>>7)
 for count in (2047,2048):
  w,at=begin()
  for _ in range(count):w.constant(7,42)
  w.returned(5);add(f'steps-{count}',w,at,int(count<2048),value>>7)
 # The real public ABI returns u32; independently observe u64 in output too.
 for original in list(rows):
  if not original['name'].startswith('width-') or original['trap']:continue
  row=copy.deepcopy(original);w=row['wire'];ret=w.code.pop();assert ret[0]==34
  slot=w.data[ret[1][1]][0];w.constant(14,0);w.resource(26,[1,14,slot],[],kind=4);w.code.append(ret)
  row['name']='full-u64-'+row['name'];row['output']=struct.pack('<Q',row['result'])+b'\xa5'*56;rows.append(row)
 return rows

