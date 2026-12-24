"""Exact ordinary unsigned rotate identity using admitted checked shifts."""
from hepta.hia_program import verify_program,execute_program
from hepta.hia_agent_assembly import assemble_program,render_assembly
def cases():
    r=[]
    for width in (32,64):
        for mode in (1,2):r.append((f'rotate_{width}_dyn_{mode}',width,mode,0))
        for mode in (3,4):
            for s in range(width):r.append((f'rotate_{width}_fixed_{mode}_{s}',width,mode,s))
    return r
def fixture(name,width,mode,s):
    typ=f'u{width}';params=[{'name':'a','type':typ}]+([{'name':'count','type':typ}] if mode<3 else [])
    def op(k,args,out,attrs=None):return {'op':k,'args':args,'out':[{'name':out,'type':typ}],'attrs':attrs or {}}
    if mode<3:
        ops=[op('const',[],'mask',{'value':width-1}),op('bit.and',['count','mask'],'shift'),op('const',[],'zero',{'value':0}),op('int.sub.wrap',['zero','shift'],'neg'),op('bit.and',['neg','mask'],'other')]
    else:
        ops=[op('const',[],'shift',{'value':s}),op('const',[],'other',{'value':(-s)&(width-1)})]
    if mode in (1,3):ops.extend([op('int.shr.checked',['a','shift'],'r'),op('int.shl.checked',['a','other'],'l')])
    else:ops.extend([op('int.shl.checked',['a','shift'],'l'),op('int.shr.checked',['a','other'],'r')])
    ops.append(op('bit.or',['r','l'],'result'))
    f={'name':name,'params':params,'returns':[typ],'effects':['trap'],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':ops,'term':{'op':'ret','values':['result']}}]}
    doc={'schema':'hepta.hia.program.v8','module':'pure_unsigned_rotate_identity','exports':[name],'functions':[f]}
    c=verify_program(doc);raw=render_assembly(doc).encode();assert assemble_program(raw).canonical_bytes==c.canonical_bytes;return c,raw
