"""Existing ordinary checked shift/mask bit-permutation identities."""
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program,render_assembly
def cases():return [(f'bit_reverse_{w}_{style}',w,style) for w in (8,16,32,64) for style in (1,2)]
def fixture(name,w,style):
    typ=f'u{w}';params=[{'name':'a','type':typ}]
    def op(k,args,out,attrs=None):return {'op':k,'args':args,'out':[{'name':out,'type':typ}],'attrs':attrs or {}}
    full=(1<<w)-1;ops=[];v='a';s=1;n=0
    while s<w:
        mask=sum(((1<<s)-1)<<i for i in range(0,w,2*s));mk,sh,lo,hi,l,h,r=(f'{x}{n}' for x in ('mask','shift','lo','hi','l','h','r'))
        ops.extend([op('const',[],mk,{'value':mask}),op('const',[],sh,{'value':s}),op('bit.and',[v,mk],lo),op('int.shl.checked',[lo,sh],l)])
        if style==1:ops.extend([op('int.shr.checked',[v,sh],hi),op('bit.and',[hi,mk],h)])
        else:
            inv=f'inv{n}';ops.extend([op('const',[],inv,{'value':full^mask}),op('bit.and',[v,inv],hi),op('int.shr.checked',[hi,sh],h)])
        ops.append(op('bit.or',[l,h],r));v=r;s*=2;n+=1
    f={'name':name,'params':params,'returns':[typ],'effects':['trap'],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':ops,'term':{'op':'ret','values':[v]}}]}
    doc={'schema':'hepta.hia.program.v8','module':'pure_unsigned_bit_permutation','exports':[name],'functions':[f]};c=verify_program(doc);raw=render_assembly(doc).encode();assert assemble_program(raw).canonical_bytes==c.canonical_bytes;return c,raw
