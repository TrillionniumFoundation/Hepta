"""Run both original campaign checkers and bind all selected releases across reports."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stage import place, require


def checked(folder,builds):
    def read(name):
        return json.loads((folder/(name+'.json')).read_bytes())

    sources = read('sources')
    require(sources['worker_files']==530,'measured Worker inventory')
    seen = set()
    for lane in ('r3','l3'):
        controllers,workers = read(lane+'-controller'),read(lane+'-worker')
        for case in ('repeated','depth4','word','ranges'):
            discovery = read('depth4' if case=='repeated' else case)
            c,w = controllers[lane+'-'+case],workers[lane+'-'+case]
            require(discovery['checked_release']==w['acceptance_profile'] and
                    discovery['pins']==w['pins'] and discovery['profile']==w['profile']
                    and c['binary_sha256']==builds[lane], 'discovery and execution binding')
            require(c['config_sha256'] not in seen, 'reused configuration')
            seen.add(c['config_sha256'])
    return seen


def launcher(folder):
    evidence = json.loads((folder/'runner.json').read_bytes())
    require(evidence['production'] is False and evidence['schema']=='hepta.audit.external-runner-diagnostics.v1',
            'runner diagnostic')
    rows = evidence['records']
    expected = {
        'explicit-zero':'before-explicit-zero\n',
        'normal-return':'normal-return\n',
        'parallel-zero':'builtin\nok\nok\nok\n0\n',
        'parallel-probe':'', 'parallel-negative':'', 'parallel-checked':'',
    }

    def report(group,key):
        value = json.loads((folder/(group+'.json')).read_bytes())[key]
        return sha256((json.dumps(value,sort_keys=True,indent=2)+'\n').encode()).hexdigest()

    for case in ('depth4','ranges','word'):
        digest = sha256((folder/(case+'.json')).read_bytes()).hexdigest()
        expected['parallel-probe'] += f'probe-trials/{case}.log\n{digest} 56\n'
        failed = report('n3-negative','n3-'+case)
        expected['parallel-negative'] += f'negative-trials/{case}.log\n{failed}\n'
    for case in ('depth4','ranges','repeated'):
        expected['parallel-checked'] += f'checked-trials/{case}.log\n'
        key = 'l3-'+case
        for role in ('controller','worker'):
            pin = report('l3-'+role,key)
            expected['parallel-checked'] += f'{pin}  {key}/{role}-summary.json\n'
    require(set(rows)==set(expected),'launcher inventory')
    for key,stdout in expected.items():
        successful = key=='normal-return'
        require(rows[key]==dict(state='succeeded' if successful else 'failed',exit_code=0 if successful else 1,
                output_complete=True,output_durable=True,stdout=stdout),'launcher result '+key)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkout',type=Path,default=HERE.parents[2],help='Hepta repository root')
    parser.add_argument('--runtime-checkout',type=Path)
    parser.add_argument('--rerun',type=Path,help='directory of fresh redacted bundles')
    opts = parser.parse_args()
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        digest,name = line.split()
        require(Path(name).name==name and sha256((HERE/name).read_bytes()).hexdigest()==digest,
                'published digest '+name)
    source = opts.checkout.resolve(strict=True)
    folder = (opts.rerun or HERE).resolve(strict=True)
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)/'drivers'
        place(source,None,directory)
        runtime = ['--runtime-checkout',str(opts.runtime_checkout.resolve(strict=True))] if opts.runtime_checkout else []
        for script in ('preflight_check.py','check.py'):
            subprocess.run([sys.executable,'-IB',str(directory/script),'--rerun',str(folder),*runtime],
                           cwd=directory,check=True)
        binding = json.loads((directory/'runtime_binding.json').read_bytes())
        checked(folder,binding['builds'])
    if opts.rerun is None:
        launcher(HERE)
    print('PASS discovery pins and release proof identifiers match all eight campaigns')


if __name__=='__main__':
    main()
