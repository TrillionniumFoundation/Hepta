from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly,assemble_program
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
def p(n,t='u64'):return {'name':n,'type':t}
def op(k,args,out,t='u64',attrs=None):return {'op':k,'args':args,'out':[p(out,t)],'attrs':attrs or {}}
def edge(cond,y,ya,n,na):return {'op':'branch','cond':cond,'then':{'target':y,'args':ya},'else':{'target':n,'args':na}}
def source(name,k,exp):
 params=[p('a'),p('b'),p('c')]
 entry={'id':'entry','params':params,'ops':[op('const',[],'mask',attrs={'value':(1<<exp)-1}),op('bit.and',['a','mask'],'count'),op('const',[],'zero',attrs={'value':0}),op('compare.eq',['count','zero'],'done','bool')],'term':edge('done','exit',['b'],'loop',['count','b','c'])}
 loop={'id':'loop','params':[p('lc'),p('lv'),p('arg')],'ops':[op(OP[k],['lv','arg'],'nextv'),op('const',[],'one',attrs={'value':1}),op('int.sub.wrap',['lc','one'],'nextc'),op('const',[],'zero2',attrs={'value':0}),op('compare.eq',['nextc','zero2'],'done2','bool')],'term':edge('done2','exit',['nextv'],'loop',['nextc','nextv','arg'])}
 exit={'id':'exit','params':[p('r')],'ops':[],'term':{'op':'ret','values':['r']}}
 doc={'schema':'hepta.hia.program.v8','module':'bounded_pure_loop','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[entry,loop,exit]}]}
 p0=verify_program(doc);raw=render_assembly(doc).encode();assert assemble_program(raw).canonical_bytes==p0.canonical_bytes;return p0,raw
