"""Read-only path, ABI and coverage accounting for the 791-source snapshot."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import json
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run
from run import need

HISTORY={
 'meaningful':'ded55e491f0fb23b117c388422d0d1399554ee13524b4125cff31de933694bd6',
 'driver':'3bb3f1c259b9b71fa0081599d7d3cf9ebc5ec107a8e0a0c598822407450604e3',
 'protocol':'b1fed04b95c2a05ff93d5bcbcb244c1054349ec644fd932b1976be9f975f7572',
 'coverage':'2248aee9e4f24e4a7c28fe8c5234be0a15d61f9c031e8622f2d16b3e7b79df55',
 'scaled':'9b1f0195372bb1c33fc13cd4446e14864d1fd290560c0356d38058588c25f434',
}
RUN='ba7bed4e44a368a79bec8f2ce00ebb706c952e467fd34646103c7f43f02d3c3c'


def pin(path,sha):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==sha,'digest '+str(path))
    return raw


def items(file,sha):
    return list(map(json.loads,pin(file,sha).splitlines()))


def history(root):
    exp=root/'experiments'
    prior=items(exp/'hia_complete_nominal/native-pairs.jsonl',
                '271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681')
    baseline=items(exp/'hia_complete_entries/entries.jsonl',
                   'e372a9035401ef55c4ba1f0ea6c2aea4e08fb04327015c00dbebe714762af499')
    # Historical reuse is defined only by the fixed primary ledger and by
    # recorded executions below. No evolving whole-tree manifest is needed.
    details={}
    for key,sha in HISTORY.items():
        for row in items(exp/('hia_'+key+'_entries')/'observed.jsonl',sha):
            details[row['path']]=(key,row)
    special='examples/hia_bootstrap/mcp_sdk_request.hepta'
    original={r['path']:r for r in baseline}
    sdk=next(c for c in original[special]['checks'] if c['case']=='sdk-ping')
    need(sdk['ran'] and sdk['match'] and sdk['vm']['return_u32']==sdk['native_u32']==160,'sdk-ping')
    by_source={r['v1_sha256']:r for r in prior}
    by_object={r['sha256']:r['path'] for r in prior}
    for row in run.e.rows:
        key=row['source']
        if key not in by_source:
            continue
        old=by_source[key]
        path=old['path']
        pin(root/path,key)
        need(path in original and old['sha256']==row['output'],'matching source and image')
        if path==special:
            proof='complete.sdk-ping'
        else:
            group,r=details[path]
            need(r['object']==row['output'] and r['checks'],'historical observation')
            nonempty=any(c['bytes'] and not c.get('denied',False) for c in r['checks'])
            proof=group+('.input' if nonempty else '.zero-readbuf')
        row.update(history=proof,previous=path)
    for row in run.e.rows:
        if 'history' not in row and row['output'] in by_object:
            row['image_only']=by_object[row['output']]


# These four pinned images were inspected as ELF64 ET_REL. Their sole
# global f0 starts at text offset zero and imports calloc and free.
REL={
    'ac1a651a5e3ff167ab717e286bba680d1faff592d9072a1b75b2d15556ec4bb2':(21,70),
    'b5cc8078d41e864eddae6e19d71579d3ecf200231b917ddfea3374cdbea58e7f':(6,18),
    'ac09c57ca233078124727d7128fda7dc5dc9cb1e94e490c6a2be072e5736baa3':(12,39),
    'af53072fda2a4e545b46ee5e83051bf6dc770a7b6c84e98f3df36b029aacde18':(15,28),
}


def signature(raw,r):
    if r['route']=='fragment':
        return 'fragment',{}
    module=raw.splitlines()[0].split()[-1]
    matches=re.findall(rb'^fn (\w+)\(([^)]*)\) -> \(([^)]*)\)',raw,re.M)
    need(matches,'signature')
    symbols={f.decode():[p.split(b':')[1].decode() for p in ps.split(b',') if p]+[ret.decode()]
             for f,ps,ret in matches}
    header=bytes.fromhex(r['header'])
    names=re.findall(rb'^exports\(([^)]*)\)',raw,re.M)
    if header.startswith(b'HBE1'):
        names=re.findall(rb'exports\(([^)]*)\)',header)
    chosen=names[0].decode().split(',') if names else [matches[0][0].decode()]
    abi={s:symbols[s] for s in chosen}
    if r['route']=='research':
        kind='research-f64'
    elif names:
        if header==b'HBW1':
            kind='wide'
        elif any('readbuf' in sig for sig in abi.values()):
            kind='paired-views'
        else:
            kind='scalar'
    else:
        need(list(abi.values())==[['readbuf','mutbuf','mutbuf','u32']],'three views')
        obj=r['output'] in REL
        need(obj==(module==b'selfhost_elf'),'unexpected object family')
        kind='elf-object' if obj else 'flat'
    return kind,abi


def report(args):
    run.e=SimpleNamespace(pin=pin,u=lambda n:n.to_bytes(4,'little'))
    run.e.rows=rows=run.manifest(args)
    run.batch=args.runtime
    history(args.root)
    cases=items(args.observed,RUN)
    need([r['index'] for r in cases]==list(run.selected()),'fixture set')
    observed={r['index']:r for r in cases}
    outcomes=[]
    counts=Counter()
    families=Counter()
    shared=set()
    unique=set()
    for i,r in enumerate(rows):
        raw=run.source(i)
        form,abi=signature(raw,r)
        kinds={k:r[k] for k in ('history','previous','image_only') if k in r}
        if form=='elf-object':
            kinds['relocations']=dict(zip(('calloc','free'),REL[r['output']],strict=True))
        if i in observed:
            item=observed[i]
            need(not kinds and item['checks'] and item['source']==r['source'] and
                 item['path']==r['path'] and item['image']==r['output'] and
                 item['abi']==abi and item['core']==r['core'],'case binding')
            kinds['measured']=item['kind']
            if item['kind']=='handoff-only':
                group='handoff-only'
            elif item['kind']=='nullary-allocation':
                group='nullary'
            elif item['kind']=='wide-abi':
                group='numeric-abi'
            else:
                group='paired'
        elif form=='fragment':
            group='incomplete'
        elif 'history' in r:
            shared.add(r['source'])
            group='prior.zero-readbuf' if r['history'].endswith('.zero-readbuf') else 'prior.input'
        elif form=='research-f64':
            group='separate-reference'
        elif 'image_only' in r:
            group='different-source'
        else:
            group='no-fixture'
        if form!='fragment':
            unique.add(r['source'])
        counts[group]+=1
        families[form]+=1
        outcomes.append(dict(index=i,path=r['path'],abi=abi,form=form,group=group,**kinds))
    need(len(unique)==634 and len(shared)==61 and counts['incomplete']==2,'snapshot')
    checks=[c for r in cases for c in r['checks']]
    excluded=('handoff-only','numeric-abi','nullary')
    holes={'no-fixture','different-source','separate-reference'}
    covered={'paired','prior.input','prior.zero-readbuf'}
    def uniques(groups):
        return len({rows[r['index']]['source'] for r in outcomes if r['group'] in groups})
    totals=dict(paths=len(rows),unique_complete=len(unique),known_source_and_image=len(shared),
                complete=len(rows)-counts['incomplete'],abi_counts=dict(families),
                entries=sum(len(r['abi']) for r in outcomes),evidence=dict(counts),
                prior_source_and_image_paths=sum('history' in r for r in rows),
                direct_paths=len(cases),direct_unique=len({r['source'] for r in cases}),
                direct_entry_count=sum(len(r['abi']) for r in cases),
                calls=len(checks),refusals=sum(c.get('denied',False) for c in checks),
                caller_controls=sum(c.get('control',False) for c in checks),
                bytes_compared=sum(c.get('bytes_compared',0) for c in checks),
                budget_cases=sum(c.get('budget',0)>3_000_000 for c in checks),
                direct_and_history=sum(counts[g] for g in covered|set(excluded)),
                direct_and_history_unique=uniques(covered|set(excluded)),
                no_regular_vm_comparison=sum(counts[g] for g in holes),
                no_regular_vm_comparison_unique=uniques(holes),
                missing_nonempty_workload=len(rows)-counts['incomplete']-counts['paired']-counts['prior.input'],
                paths_by_form_and_group={form:dict(Counter(r['group'] for r in outcomes if r['form']==form))
                                         for form in families})
    return totals,outcomes


def inspect_objects(args):
    # Compile only the four fixed inputs. Do not load or invoke their outputs.
    from tempfile import TemporaryDirectory
    from struct import unpack_from
    base=args.root/'experiments/hia_x64_allocator'
    pin(base/'limits.py','f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    pin(base/'check_link.py','c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    sys.path.insert(0,str(base))
    from check_link import parts
    from limits import limited
    seen=set()
    with TemporaryDirectory(dir=args.scratch) as folder:
        compiler=Path(folder)/'dispatch'
        compiler.write_bytes(pin(args.inspect_objects,run.DISPATCH))
        compiler.chmod(0o500)
        for i,row in enumerate(run.e.rows):
            sha=row['output']
            if sha not in REL:
                continue
            proc=limited(compiler,run.source(i),build=True,mib=128)
            need(proc.returncode==0 and not proc.stderr and sha256(proc.stdout).hexdigest()==sha,'ELF image')
            need(unpack_from('<HH',proc.stdout,16)==(1,62),'ET_REL')
            body,defs,calls=parts(proc.stdout)
            alloc,free=REL[sha]
            need(body and defs=={'f0':0} and Counter(s for _,s in calls)=={'calloc':alloc,'free':free},
                 'allocation ABI')
            seen.add(sha)
    need(seen==REL.keys(),'four images')


def main():
    cli=ArgumentParser(description=__doc__)
    for name in ('root','runtime','ledger','observed'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--list',action='store_true')
    cli.add_argument('--inspect-objects',type=Path)
    cli.add_argument('--scratch',type=Path,default=Path.cwd())
    args=cli.parse_args()
    totals,rows=report(args)
    if args.inspect_objects:
        inspect_objects(args)
    if args.list:
        for row in rows:
            print(json.dumps(row,sort_keys=True,separators=(',',':')))
    else:
        print(json.dumps(totals,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
