"""Optional standalone comparison against the 565-source manifest."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import extension as e

EXTENDED='bbbffb2326316a60d094db25c5d2dd836ee51d9cdad58d7991e807571cba7bfa'


def main():
    args=e.parse(optional=True)
    doc=json.loads(e.pin(args.extended,EXTENDED))
    with e.setup(args):
        base=json.loads(e.pin(e.exp/'hia_dispatch_release/additional.json',e.EXTRA))
        e.need(doc['branch_files']==565 and doc['baseline_files']==502 and doc['additional_files']==63
               and doc['additional_emissions']==294 and doc['explicit_buffer_requests']==23,'565 inventory')
        e.need(all(doc[k]==base[k] for k in ('seed','latest','previous')),'compiler inventory')
        index={item['path']:item for item in doc['additional']}
        e.need(len(index)==len(doc['additional'])==63,'duplicates')
        for row in e.rows:
            e.need(index.pop(row['path'])==row,'frozen 60')
        files={'experiments/hia_native_help/help.hepta':args.help_source,
               'experiments/hia_win64_coff/assemble.hepta':args.coff,
               'experiments/hia_win64_source/assemble.hepta':args.source64}
        e.need(files.keys()==index.keys(),'delta')
        for name,path in files.items():
            row=index[name]
            program,obj=e.compile_only(row,e.pin(path,row['source']))
            fn=program.as_dict()['functions'][0]
            print(json.dumps(dict(path=name,source=row['source'],core=row['core'],output=e.digest(obj),
                                  symbol=fn['name'],args=[p['type'] for p in fn['params']],returns=fn['returns'],
                                  measured='fixed emission only'),sort_keys=True,separators=(',',':')))


if __name__=='__main__':
    main()
