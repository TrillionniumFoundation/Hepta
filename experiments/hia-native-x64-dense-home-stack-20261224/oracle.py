"""Exact original conditional fixture builder; extended independent ordinary graph reading only for new explicit 9–32 rows."""
from hepta.hia_program import verify_program
OP={1:"int.add.wrap",2:"int.sub.wrap",3:"int.mul.wrap",4:"bit.and",5:"bit.or",6:"bit.xor"}
def req(x,m):
 if not x:raise ValueError(m)
def core(name,rows,ret):
 params=[{'name':x,'type':'u64'} for x in ('a','b','c','d')];names=['a','b','c','d']+['v'+str(i) for i in range(len(rows))];body=[]
 for i,(op,a,b,c,d) in enumerate(rows):
  out=names[i+4]
  if op<=6:body.append({'op':OP[op],'args':[names[a],names[b]],'out':[{'name':out,'type':'u64'}],'attrs':{}})
  else:
   aa,bb=names[a],names[b]
   if op==8:
    for x,n in ((aa,'sa'+str(i)),(bb,'sb'+str(i))):body.append({'op':'int.cast','args':[x],'out':[{'name':n,'type':'i64'}],'attrs':{'mode':'wrap'}})
    aa,bb='sa'+str(i),'sb'+str(i)
   cond='cond'+str(i);body.extend([{'op':'compare.lt','args':[aa,bb],'out':[{'name':cond,'type':'bool'}],'attrs':{}},{'op':'select','args':[cond,names[c],names[d]],'out':[{'name':out,'type':'u64'}],'attrs':{}}])
 return verify_program({'schema':'hepta.hia.program.v8','module':'conditional_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':body,'term':{'op':'ret','values':[names[ret]]}}]}]})
def ordinary_descriptor(c):
 d=c.as_dict();req(d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1,'exact ordinary pure schema/function');f=d['functions'][0];req(not f['effects'] and f['returns']==['u64'] and len(f['params'])==4 and all(p['type']=='u64' for p in f['params']) and len(f['blocks'])==1 and d['exports']==[f['name']],'ordinary pure four-u64 ABI')
 b=f['blocks'][0];req(b['params']==f['params'] and b['id']==f['entry'] and b['term']['op']=='ret','exact ordinary one-entry block');names=[p['name'] for p in f['params']];rows=[];ops=b['ops'];i=0
 def rowcheck(z,op,outtype,argc,attrs={}):req(z['op']==op and z['attrs']==attrs and len(z['args'])==argc and len(z['out'])==1 and z['out'][0]['type']==outtype,'exact ordinary typed operation')
 while i<len(ops):
  z=ops[i];name=z['op']
  if name in OP.values():
   code=next(k for k,v in OP.items() if v==name);rowcheck(z,name,'u64',2);a,bv=[names.index(v) for v in z['args']];rows.append((code,a,bv,0,0));names.append(z['out'][0]['name']);i+=1;continue
  if name=='int.cast':
   req(i+3<len(ops),'signed compare complete sequence');ca,cb,co,se=ops[i:i+4];rowcheck(ca,'int.cast','i64',1,{'mode':'wrap'});rowcheck(cb,'int.cast','i64',1,{'mode':'wrap'});rowcheck(co,'compare.lt','bool',2);rowcheck(se,'select','u64',3)
   req(co['args']==[ca['out'][0]['name'],cb['out'][0]['name']] and se['args'][0]==co['out'][0]['name'],'exact signed cast/cmp/select adjacency and identity');a=names.index(ca['args'][0]);bv=names.index(cb['args'][0]);code=8;i+=4
  else:
   req(i+1<len(ops),'unsigned compare complete sequence');co,se=ops[i:i+2];rowcheck(co,'compare.lt','bool',2);rowcheck(se,'select','u64',3);req(se['args'][0]==co['out'][0]['name'],'exact unsigned compare/select binding');a,bv=[names.index(v) for v in co['args']];code=7;i+=2
  cv,dv=[names.index(v) for v in se['args'][1:]];rows.append((code,a,bv,cv,dv));names.append(se['out'][0]['name'])
 ret=names.index(b['term']['values'][0]);req(9<=len(rows)<=32,'ordinary finite semantic row count');desc=[op|(a<<4)|(b<<10)|(c<<16)|(d<<22) for op,a,b,c,d in rows]
 return desc,rows,ret
