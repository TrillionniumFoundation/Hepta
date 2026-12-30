"""Negative controls for the recorded evidence. Only local inert JSON is processed."""
from pathlib import Path
import argparse
import importlib.util
import json
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('continuation_audit',HERE/'analyze.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def check(entries,ledger,tests,observed):
    def reject(group,mutate):
        filename=observed/(group+'.jsonl')
        rows=list(map(json.loads,filename.read_bytes().splitlines()))
        mutate(rows)
        malformed=b'\n'.join(json.dumps(row).encode() for row in rows)+b'\n'
        original=Path.read_bytes
        with patch.object(Path,'read_bytes',lambda p:malformed if p==filename else original(p)):
            try:
                audit.inspect(entries,ledger,tests,observed)
            except ValueError:
                return
            raise AssertionError('inconsistent record admitted for '+group)

    audit.inspect(entries,ledger,tests,observed)
    reject('states',lambda rows:rows[7].update(elf='0'*64))
    reject('states',lambda rows:rows[8].update(calls=rows[8]['calls']+1))
    reject('states',lambda rows:next(r for r in rows if r.get('prior_gap')).update(input_bytes=0))
    reject('machine',lambda rows:rows[1].update(elf='0'*64))
    reject('machine',lambda rows:rows[-1].update(nonempty=0))
    reject('machine',lambda rows:rows[4]['calls'][0].update(add=0))
    reject('probe',lambda rows:next(r for r in rows if r['path'].endswith('/core_patch.hepta'))
           ['checks'][0]['facts'].update(vm=[1234,1234]))
    reject('probe',lambda rows:next(r for r in rows if r['path'].endswith('/execution_budget.hepta'))
           ['checks'][1].update(initial='0'*64))
    reject('build',lambda rows:rows[-1].update(pair='0'*64))
    reject('build',lambda rows:rows[-1]['checks'][-1].update(action=2))
    print('10 negative controls rejected')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for option in ('entries','ledger','tests','observed'):
        p.add_argument('--'+option,type=Path,required=True)
    check(**vars(p.parse_args()))
