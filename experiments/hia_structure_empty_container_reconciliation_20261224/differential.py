"""Original _structure AST vs explicit candidate, exact budgets and first error."""
import argparse,ast,hashlib,itertools,json,os,random,sys
from pathlib import Path
from unittest.mock import patch
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def require(test,msg):
    if not test:raise AssertionError(msg)
def main(a):
    sys.path[:0]=[str(a.package),str(a.root)]
    from hepta import hia_program as p
    require(Path(p.__file__).resolve()==a.package/'hepta/hia_program.py','selected local module')
    baseline=a.original.read_bytes();candidate=Path(p.__file__).read_bytes()
    old_tree=ast.parse(baseline);new_tree=ast.parse(candidate)
    def scope(t):return next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='_structure')
    old,new=scope(old_tree),scope(new_tree)
    old_tree.body.remove(old);new_tree.body.remove(new)
    require(ast.dump(old_tree)==ast.dump(new_tree),'outside _structure source changed')
    ns=dict(p.__dict__);exec(compile(ast.Module(body=[old],type_ignores=[]),str(a.original),'exec'),ns)
    baseline_fn=ns['_structure'];candidate_fn=p._structure
    # Functions share all exact original globals except the three adjustable
    # budgets. Monkeypatch the original namespace as well for direct tests.
    def observe(fn,v,limits):
        try:
            with patch.multiple(p,MAX_BYTES=limits[0],MAX_NODES=limits[1],MAX_DEPTH=limits[2]):
                ns.update(MAX_BYTES=limits[0],MAX_NODES=limits[1],MAX_DEPTH=limits[2])
                result=fn(v)
            return ['ok',result]
        except Exception as e:
            return ['error',type(e).__name__,str(e),getattr(e,'code',None)]
    rng=random.Random(937221)
    atoms=[None,False,True,0,-9,10,-10,(1<<64)-1, -((1<<63)-1),1<<256,'','a','🌊','\t','"','\\','\x00','\ud800','\udfff',1.5,(),object()]
    keys=['','a','b','🌊','\t','\x00','\ud800',7,False]
    def tree(depth):
        if not depth or rng.randrange(3)==0:return rng.choice(atoms)
        if rng.randrange(2):return [tree(depth-1) for _ in range(rng.randrange(5))]
        return {rng.choice(keys):tree(depth-1) for _ in range(rng.randrange(5))}
    alias=[];alias2={};cycle=[];cycle.append(cycle);dict_cycle={};dict_cycle['self']=dict_cycle
    cases=[[],{},[[],{}],{'a':[],'b':{}},[alias,alias],{'x':alias2,'y':alias2},cycle,dict_cycle,
           [[],cycle],{'a':{},'b':cycle},[object(),{}],[{},object()],{'a':[],'\ud800':{}},{'a':[],'x':object()},
           {'left':{'late':{}}},[[],[],[],{}],[{},[],[],{}],[{'a':[]},{'a':[]}]]
    cases.extend(tree(5) for _ in range(2400))
    limits=[(p.MAX_BYTES,p.MAX_NODES,p.MAX_DEPTH),(0,1,0),(1,1,0),(2,1,0),(3,2,1),(4,3,1),(8,4,2),(12,9,3),(32,24,4),(96,128,8)]
    h=hashlib.sha256(); counts={'ok':0,'error':0}
    for i,v in enumerate(cases):
        for l in limits:
            x=observe(baseline_fn,v,l);y=observe(candidate_fn,v,l)
            require(x==y,('structure differential',i,l,x,y));counts[x[0]]+=1;h.update(enc([i,l,x]))
    # _decode still owns strict preflight, detached snapshot, canonicalization,
    # caller-owned alias handling and selected path dispatch. Compare exact
    # canonical bytes and exception order, with baseline AST plugged only at
    # the location changed by the candidate.
    def decode(v,fn):
        try:
            with patch.object(p,'_structure',fn): data,raw=p._decode(v)
            return ['ok',data,raw.hex()]
        except Exception as e:return ['error',type(e).__name__,str(e),getattr(e,'code',None)]
    ns.update(MAX_BYTES=p.MAX_BYTES,MAX_NODES=p.MAX_NODES,MAX_DEPTH=p.MAX_DEPTH)
    wire=['[]','{}','[[],{}]',' {"b": [],"a":{}} ','{"a":[],"a":{}}','[{},NaN]','[[]','["\\ud800",{}]','["\\u0000",{}]','[1.2,[]]','{"x":[],"y":{},"z":[[],{},false]}','[{}] trailing']
    ds=cases[:18]+[x for w in wire for x in (w,w.encode())]
    from hepta.hia_json_decode_native import NativeJsonDecoder
    from hepta.hia_json_canonical_native import NativeJsonCanonicalizer
    original_decode=NativeJsonDecoder.decode;original_canonical=NativeJsonCanonicalizer.canonicalize
    actual_calls=[]
    def observed_decode(self,*args,**kwargs):
        actual_calls.append('native_decode')
        return original_decode(self,*args,**kwargs)
    def observed_canonical(self,*args,**kwargs):
        actual_calls.append('native_canonical')
        return original_canonical(self,*args,**kwargs)
    selected=bool(os.environ.get('HEPTA_HIA_JSON_DECODE_MANIFEST'))
    require(selected==bool(os.environ.get('HEPTA_HIA_JSON_CANONICAL_MANIFEST')),'both explicit routes or neither')
    pins={}
    if selected:
        for role,key in [('decode','HEPTA_HIA_JSON_DECODE_MANIFEST'),('canonical','HEPTA_HIA_JSON_CANONICAL_MANIFEST')]:
            path=Path(os.environ[key]);raw=path.read_bytes();manifest=json.loads(raw);image=path.parent/manifest['image_path']
            require(sha(image.read_bytes())==manifest['image_sha256'],'actual selected image bytes')
            pins[role]={'manifest_sha256':sha(raw),'image_sha256':manifest['image_sha256'],'source_sha256':manifest['source_sha256']}
    decode_counts={'ok':0,'error':0};native_counts={'native_decode':0,'native_canonical':0}
    for i,v in enumerate(ds):
        with patch.object(NativeJsonDecoder,'decode',observed_decode),patch.object(NativeJsonCanonicalizer,'canonicalize',observed_canonical):
            actual_calls.clear();x=decode(v,baseline_fn);old_calls=tuple(actual_calls)
            actual_calls.clear();y=decode(v,candidate_fn);new_calls=tuple(actual_calls)
        require(old_calls==new_calls,('selected native path changed',i,old_calls,new_calls))
        for k in old_calls:native_counts[k]+=1
        require(x==y,('decode differential',i,x,y));decode_counts[x[0]]+=1;h.update(enc([i,x]))
    require(all(v>0 for v in native_counts.values()) if selected else not any(native_counts.values()),'actual selected/default call truth')
    r={'native_selection':selected,'native_calls_each_side':native_counts,'native_pins':pins,'status':'EXACT_STRUCTURE_EMPTY_DIFFERENTIAL_PASS','structure_cases':len(cases),'budgets':len(limits),'structure_checks':len(cases)*len(limits),'structure_counts':counts,'decode_checks':len(ds),'decode_counts':decode_counts,'comparison_sha256':h.hexdigest(),'original_sha256':sha(baseline),'candidate_sha256':sha(candidate),'outside_structure_ast_exact':True,'original_private_detached_contract':True,'authority':'DENY_ALL','candidate_matching_cold_qualified':False}
    a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('root','package','original','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();main(a)
