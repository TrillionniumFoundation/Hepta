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
    require(sources['worker_files']==528,'measured Worker inventory')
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


def incident(folder,configs):
    row = json.loads((folder/'observation.json').read_bytes())
    require(row['config_sha256'] not in configs and row['preserved_jobs']==19
            and row['schema']=='hepta.audit.checked-read-observation.v1'
            and row['status']=='unknown' and row['code']=='HIA_OBSERVATION_UNAVAILABLE'
            and row['retry_action']=='observe_original' and row['original_terminal']=='completed'
            and row['operation']=='hia_read' and row['production'] is False
            and row['adoption_attempts']==row['additional_jobs']==0
            and row['terminal_sha256']=='9b2f098131c7cc1f237c3c6394a1ecac815bb2775d7e64a342d9d22434087dbc',
            'independent incomplete campaign')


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
        configs = checked(folder,binding['builds'])
    if opts.rerun is None:
        incident(HERE,configs)
    print('PASS discovery pins and release proof identifiers match all eight campaigns')


if __name__=='__main__':
    main()
