"""Bounded local static checker differential only; no runtime or native execution."""
import argparse,dataclasses,itertools,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from static_catalog_candidate import make_candidate

def observe(call,*args):
    try:
        value=call(*args)
    except BaseException as e:
        return ['error',type(e).__name__,getattr(e,'code',None),str(e)]
    return ['ok',sorted(value),type(value).__name__]

def run(root):
    sys.path.insert(0,str(root))
    from hepta import hia_opcodes as m
    original=m.check_instruction;candidate=make_candidate(m)
    assert candidate is not original, "candidate unexpectedly fell back at construction"
    plans=next(c.cell_contents for n,c in zip(candidate.__code__.co_freevars,candidate.__closure__) if n=='plans')
    assert len(plans)==len(m.OPCODES), (len(plans),len(m.OPCODES))
    types=sorted(m.TYPES)+['unknown','']
    counts={}
    def row(kind,spec,ops,results,attrs):
        a=observe(original,spec,ops,results,attrs);b=observe(candidate,spec,ops,results,attrs)
        assert a==b,(kind,spec.name,ops,results,attrs,a,b)
        counts[kind]=counts.get(kind,0)+1
        return a
    def pick(rule,ops):
        if rule.startswith('='):return ops[int(rule[1:])]
        group=rule.removeprefix('declared:')
        return sorted(m._GROUPS[group])[0] if group in m._GROUPS else group
    checked=0
    for spec in m.OPCODES.values():
        ops=[]
        for rule in spec.operands or ():
            ops.append(pick(rule,ops))
        results=[pick(rule,ops) for rule in spec.results or ()]
        attrs={name: ('wrap' if name=='mode' else 'callee' if name=='function' else 0) for name in spec.attributes}
        if spec.name=='const':
            attrs['value']=False if results[0]=='bool' else None if results[0]=='unit' else 0
        assert row('canonical',spec,ops,results,attrs)[0]=='ok',(spec.name,ops,results,attrs)
        checked+=1
        for i in range(len(ops)):
            for typ in types:
                x=ops.copy();x[i]=typ;row('operand_type_each_position',spec,x,results,attrs)
        for i in range(len(results)):
            for typ in types:
                x=results.copy();x[i]=typ;row('result_type_each_position',spec,ops,x,attrs)
        for x in ([],ops[:-1],ops+['u64']):
            row('operand_arity',spec,x,results,attrs)
        for x in ([],results[:-1],results+['u64']):
            row('result_arity',spec,ops,x,attrs)
        for a in ({},{**attrs,'unexpected':0},None,[],{k:v for i,(k,v) in enumerate(attrs.items()) if i}):
            row('attribute_shape_first',spec,ops+['unknown'],results+['unknown'],a)
        if spec.operands is not None and len(ops)<=2:
            for x in itertools.product(types,repeat=len(ops)):
                row('operand_product_small_arity',spec,x,results,attrs)
        if spec.results is not None and len(results)<=2:
            for x in itertools.product(types,repeat=len(results)):
                row('result_product_small_arity',spec,ops,x,attrs)
    const=m.OPCODES['const'];cast=m.OPCODES['int.cast']
    literals={None,False,True,-1,0,1,1<<64,-(1<<64), 'x', 2.5}
    for typ in sorted(m.WIDTHS):
        bits=m.WIDTHS[typ];lo,hi=(-(1<<(bits-1)),(1<<(bits-1))-1) if typ.startswith('i') else (0,(1<<bits)-1)
        for value in [lo-1,lo,lo+1,hi-1,hi,hi+1,*literals]:
            row('constant_exact_width',const,[],[typ],{'value':value})
    for typ in ('bool','unit','buffer','unknown'):
        for value in [None,False,True,0,1,'x',2.5]:
            row('constant_exact_kind',const,[],[typ],{'value':value})
    for mode in [None,False,0,'','checked','wrap','invalid',[],{}]:
        row('cast_mode_and_effect',cast,['u64'],['u8'],{'mode':mode})
    sample=m.OPCODES['int.add.wrap']
    for rule in ['=bad','=99','=','= -1','declared:','unknown','declared:integer','integer']:
        spec=dataclasses.replace(sample,operands=(rule,),results=('=0',))
        row('fabricated_rule_syntax_and_precedence',spec,['u64'],['u64'],{})
        row('fabricated_rule_syntax_and_precedence',spec,['u64'],['u64'],{'bad':1})
        row('fabricated_rule_syntax_and_precedence',spec,[],['u64'],{})
    for spec in [dataclasses.replace(sample),dataclasses.replace(sample,results=('unknown',)),dataclasses.replace(sample,attributes=('bad',))]:
        row('fabricated_spec_identity',spec,['u64','u64'],['u64'],{})
    class Custom(str):
        def __new__(cls,value,log):obj=super().__new__(cls,value);obj.log=log;return obj
        def __eq__(self,other):self.log.append(('eq',str(other)));return super().__eq__(other)
        def __hash__(self):self.log.append(('hash',str(self)));return super().__hash__()
    class Seq(list):
        def __init__(self,value,log):super().__init__(value);self.log=log
        def __len__(self):self.log.append(('len',));return super().__len__()
        def __iter__(self):self.log.append(('iter',));return super().__iter__()
        def __getitem__(self,i):self.log.append(('get',i));return super().__getitem__(i)
    for kind in ('custom_type','custom_sequence','custom_key'):
        observed=[]
        for fn in (original,candidate):
            log=[]
            if kind=='custom_type':ops=[Custom('u64',log),'u64'];attrs={}
            elif kind=='custom_sequence':ops=Seq(['u64','u64'],log);attrs={}
            else:ops=['u64','u64'];attrs={Custom('bad',log):1};log.clear()
            observed.append([observe(fn,sample,ops,['u64'],attrs),log])
        assert observed[0]==observed[1],(kind,observed);counts[kind]=1
    # Exact original mutable-module private monkeypatch controls. Restore each.
    saved=m._matches
    try:
        m._matches=lambda *x:False
        row('matcher_rebinding_fallback',sample,['u64','u64'],['u64'],{})
    finally:m._matches=saved
    saved=m._GROUPS
    try:
        m._GROUPS={**saved,'integer':frozenset()}
        row('group_rebinding_fallback',sample,['u64','u64'],['u64'],{})
    finally:m._GROUPS=saved
    saved=m.OPCODES
    try:
        m.OPCODES=dict(saved)
        row('catalog_rebinding_fallback',sample,['u64','u64'],['u64'],{})
    finally:m.OPCODES=saved
    old=sample.operands
    try:
        object.__setattr__(sample,'operands',('=bad',))
        row('spec_tuple_mutation_fallback',sample,['u64'],['u64'],{})
        row('spec_tuple_mutation_fallback',sample,['u64'],['u64'],{'bad':1})
    finally:object.__setattr__(sample,'operands',old)
    # Original version selector unchanged and separately observed across all.
    versions=0
    for schema in m.PRIMITIVE_PROFILES:
        for name in (*m.OPCODES,'unknown'):
            try:result=m.opcode_spec(name,schema)
            except m.OpcodeRejected:pass
            else:assert result is m.OPCODES[name]
            versions+=1
    return {'status':'PASS_STATIC_LOCAL_RULE_DIFFERENTIAL','actual_opcode_specs':checked,'compiled_plans':len(plans),'differential_rows':sum(counts.values()),'counts':counts,'original_version_observations':versions,
      'original_error_class_code_message_exact':True,'literal_custom_effect_order_exact':True,'runtime_execution':False,'native_execution':False,'timing_evidence':False,'full_program_owner_not_changed':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 r=run(a.root.resolve())
 with a.output.open('x') as f:json.dump(r,f,sort_keys=True,indent=2);f.write('\n')
 print(r)
