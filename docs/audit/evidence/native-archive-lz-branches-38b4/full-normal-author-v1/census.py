from pathlib import Path
import ast,json,sys,hashlib
ROOT=Path('/workspace/scratch/38b49c2e4241/native-1913-38b4/archive-lz-normal-author-v1')
BASE=ROOT/'source-original'
def locate(m):
    if not(m in ('hepta','tools') or m.startswith(('hepta.','tools.'))):return None
    p=BASE.joinpath(*m.split('.')).with_suffix('.py')
    if p.is_file():return p
    p=BASE.joinpath(*m.split('.'),'__init__.py')
    return p if p.is_file() else None
def imports(nodes):
    for s in nodes:
        if isinstance(s,(ast.Import,ast.ImportFrom)):yield s
        elif not isinstance(s,(ast.FunctionDef,ast.AsyncFunctionDef)):
            for f in ('body','orelse','finalbody'):
                v=getattr(s,f,None)
                if isinstance(v,list):yield from imports(v)
            for h in getattr(s,'handlers',[]):yield from imports(h.body)
def main():
    seen={};missing=set();queue=['tools.generate_hia_cold_master_archive']
    while queue:
        m=queue.pop(0)
        if m in seen or m in missing:continue
        p=locate(m)
        if p is None:
            missing.add(m);continue
        edges=[]
        for node in imports(ast.parse(p.read_bytes()).body):
            names=[]
            if isinstance(node,ast.Import):names=[v.name for v in node.names]
            else:
                if node.level:
                    prefix=m.split('.') if p.name=='__init__.py' else m.split('.')[:-1]
                    prefix=prefix[:len(prefix)-node.level+1]
                    target='.'.join(prefix+([node.module] if node.module else []))
                else:target=node.module or ''
                names.append(target)
                for a in node.names:
                    q=target+'.'+a.name
                    if locate(q):names.append(q)
            for n in names:
                if n in ('hepta','tools') or n.startswith(('hepta.','tools.')):
                    edges.append(n);queue.append(n)
        raw=p.read_bytes()
        seen[m]={'path':str(p.relative_to(BASE)),'bytes':len(raw),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),'imports':sorted(set(edges))}
    label=sys.argv[1]
    output=ROOT/('DEPENDENCY_CENSUS.'+label+'.json')
    output.write_text(json.dumps({'source_commit':'307db4c5cc79d931f86914a502f2dde0895095b8','scope':'conservative non-function import traversal; actual main reads captured separately','modules':seen,'missing':sorted(missing)},indent=2,sort_keys=True)+'\n')
    print(json.dumps({'modules':len(seen),'missing':sorted(missing),'report':str(output)}))
if __name__=='__main__':main()
