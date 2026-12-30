"""Inspect two frozen recordings. This command never executes target code."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json

PINS=['d4409759b8bd98b8ab902bcc0c1721bfb13116ae5c403530bab38d5f322e6c59','30db64f757786ec01adfc40cc98b72e9a6e8e3f7e5fe77266ba10c2d5d668aa8']
VIEW=1<<20


def need(flag,why):
    if not flag:
        raise ValueError(why)


def group(rows):
    checks=[c for row in rows for c in row['checks']]
    accepted=[c for c in checks if not c['denied']]
    refused=[c for c in checks if c['denied']]
    coupled=[c for c in checks if 'integrated' in c]
    return dict(paths=len(rows),calls=len(checks),accepted=len(accepted),refused=len(refused),
                integrated=len(coupled),integrated_refusals=sum(c['denied'] for c in coupled),
                compared_bytes=sum(c['bytes_compared'] for c in checks),
                output_nonzero=sum(bool(c['nonzero_output']) for c in checks),
                work_nonzero=sum(bool(c['nonzero_work']) for c in checks),
                returned_bytes=sum(c['result'] for c in accepted),
                refused_with_output=sum(bool(c['nonzero_output']) for c in refused),
                coff=sum('coff' in c for c in accepted),
                vm_steps=sum(c['steps'] for c in checks),
                above_default=sum(c['budget']>3_000_000 for c in checks),
                max_steps=max(c['steps'] for c in checks))


def verify(data,revised):
    expected=list(range(60,68 if revised else 66))
    need([r['index'] for r in data]==expected,'indices')
    for row in data:
        i=row['index']
        need(row['source_group']==('module' if i>65 else 'repository'),'group')
        need(row['format']==('flat' if i in (61,66,67) else 'exec'),'image')
        need(row['abi']=={'f0':['readbuf','mutbuf','mutbuf','u32']},'signature')
        checks=row['checks']
        need(len({c['case'] for c in checks})==len(checks),'duplicate label')
        need({c['denied'] for c in checks}=={False,True},'controls')
        for c in checks:
            need(c['symbol']=='f0' and c['bytes_sent']>0,'call target')
            need(c['capacity']==[VIEW,VIEW] and c['bytes_compared']==2*VIEW+4,'full comparison')
            need(0<=c['nonzero_output']<=VIEW and 0<=c['nonzero_work']<=VIEW,'nonzero count')
            need(0<c['steps']<=c['budget']<=4_000_000,'budget')
            if c['budget']>3_000_000:
                need(i in (63,65) and c['exhausted_at']==3_000_000<c['steps'],'fold budget')
            if c['denied']:
                need(c['result']==0xffffffff and 'used' not in c,'refusal')
            else:
                need(0<c['result']<=VIEW and c['nonzero_output'] and len(c['used'])==64,'accepted')
            if 'integrated' in c:
                x=c['integrated']
                if c['denied']:
                    need(x['status']==2 and not x['output_bytes'] and
                         x['response']==sha256(b'').hexdigest(),'partial output published')
                elif i==61:
                    need(c['case']=='catalog' and x['status']==0 and x['output_bytes']==c['result']-16,'catalog')
                else:
                    need(x['status']==0 and x['output_bytes']==c['result'] and x['response']==c['used'],'output')
    base=group(data[:6])
    need(base['above_default']==2 and base['coff']==5,'counts')
    answer=dict(repository=base)
    if revised:
        extra=group(data[6:])
        need(extra['coff']==4 and extra['above_default']==0,'generated')
        answer['generated_modules']=extra
    return answer


def controls(rows):
    count=0
    for mode in ('missing','target','state','refused','integrated','budget','views','group'):
        copy=deepcopy(rows)
        denied=next(c for c in copy[2]['checks'] if c['denied'])
        if mode=='missing':
            copy.pop()
        elif mode=='target':
            copy[0]['checks'][0]['symbol']='other'
        elif mode=='state':
            copy[1]['checks'][0]['nonzero_work']=VIEW+1
        elif mode=='refused':
            denied['used']='0'*64
        elif mode=='integrated':
            denied['integrated']['output_bytes']=1
        elif mode=='budget':
            copy[1]['checks'][0]['steps']=4_000_001
        elif mode=='views':
            copy[3]['checks'][0]['bytes_compared']-=1
        else:
            copy[6]['source_group']='repository'
        try:
            verify(copy,True)
        except ValueError:
            count+=1
        else:
            raise ValueError('missed control '+mode)
    return count


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--initial',type=Path,required=True)
    cli.add_argument('--write',type=Path,required=True)
    args=cli.parse_args()
    tables=[]
    report={}
    for i,(path,key) in enumerate(((args.initial,'initial'),(args.write,'write'))):
        raw=path.read_bytes()
        rows=[json.loads(line) for line in raw.splitlines()]
        report[key]=verify(rows,bool(i))
        report[key]['sha256']=sha256(raw).hexdigest()
        need(report[key]['sha256']==PINS[i],'changed evidence '+key)
        tables.append(rows)
    a,b=tables
    need(a[2:]==b[2:6] and all(a[k]['source']!=b[k]['source'] for k in (0,1)),'scope')
    report['negative_report_checks']=controls(b)
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
