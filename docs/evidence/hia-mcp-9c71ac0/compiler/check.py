"""Verify the two independent ordinary-profile f0 campaigns at each candidate."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stage import CANDIDATES, stage, require


BUILD = dict(local='d261922517ce9639795906e47fa20fcd8ed71ab8e30f25a89a08c449cb9147f7',
             cross='6cec0b7b23f08c774ece5c25dd6c9a270dfc699ddf4ba61ccc0e2e767eb7a423')
DRIVERS = {
    "7ceaa79": {
        "audit.py": "b98232de9b1414fa7910fc35846b96fc7a5c2b85e627bf84841406ef49cf4bbb",
        "check.py": "70894df600fb3af0e1d237a601de1064313bba0084f5279e281f0cde2c9166bf",
        "controller.py": "a6b8e2260ef8c21886312e2420d1eb0950cf807acbee8c32faa19e753e01e98e",
        "f0_coordinator.py": "109059f8904cee4db02308142e6eace945ecc5022f2293a1e39c50262e95ac06",
        "loopback.py": "27ae3e2f62dd546b72e7abe430a225d9d46e685f52bea638c0df5832c013f0a3",
        "prepare.py": "dd6333d15d3498974409623a3883ca75567f7340088381375692e381071ab647",
        "replay_private.py": "0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c",
        "hia_agent_native_transport.py": "86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4"
    },
    "9c71ac0": {
        "audit.py": "b98232de9b1414fa7910fc35846b96fc7a5c2b85e627bf84841406ef49cf4bbb",
        "check.py": "190b04a6a1191fca2c73e631ee5834c2f04c66dfb7d0cd4c263f9385801fd4c4",
        "controller.py": "2ef8318bd84baf83c503f761875d0bb922ab25fd13e5d8aec4b8c9636f6c5ce4",
        "f0_coordinator.py": "109059f8904cee4db02308142e6eace945ecc5022f2293a1e39c50262e95ac06",
        "loopback.py": "27ae3e2f62dd546b72e7abe430a225d9d46e685f52bea638c0df5832c013f0a3",
        "prepare.py": "2f319d7071552f65afec2ac1a5b9db1ea84b1cc2b16375bb58c8bd10707b9695",
        "replay_private.py": "0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c",
        "hia_agent_native_transport.py": "86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4"
    }
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkout',type=Path,help='Hepta checkout containing historical evidence')
    parser.add_argument('--rerun',type=Path,help='fresh redacted outputs in both candidate subdirectories')
    args = parser.parse_args()
    checkout = args.checkout or next(p for p in HERE.parents if
            (p/'docs/evidence/hia-mcp-e61e613/compiler').is_dir())
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        pin,name = line.split()
        path = HERE/name
        require(path.resolve().is_relative_to(HERE) and sha256(path.read_bytes()).hexdigest()==pin,
                'published digest '+name)
    jobs,contexts = set(),set()
    with tempfile.TemporaryDirectory() as temp:
        for rev in CANDIDATES:
            directory = Path(temp)/rev
            with redirect_stdout(io.StringIO()):
                stage(checkout,directory,rev)
            for file,pin in DRIVERS[rev].items():
                require(sha256((directory/file).read_bytes()).hexdigest()==pin,'original staged driver '+file)
            folder = ((args.rerun or HERE)/rev).resolve(strict=True)
            out = subprocess.check_output([sys.executable,'-IB',str(directory/'check.py'),'--rerun',str(folder)],
                                           cwd=directory)
            result = json.loads(out)
            require(result==dict(verified='rerun',cases=2,terminal_jobs=56,cold_consumers=12,
                    restart_replays=18,field_mutations_rejected=118,contradictions_rejected=20,
                    production=False,universal_compiler_refinement=False),'full case checks')
            for lane in BUILD:
                c = json.loads((folder/(lane+'_controller.json')).read_bytes())
                require(c['binary_sha256']==BUILD[lane],'reviewed Rust executable')
                jobs.update(x['report_sha256'] for x in c['sequence'])
                contexts.update(c[k] for k in ('profile_sha256','config_sha256','journal_sha256'))
    require(len(jobs)==112 and len(contexts)==12,'original jobs and trial isolation')
    print('PASS 4 ordinary f0 cycles, 112 distinct jobs, 36 restart replays,',
          '24 cold consumers and 276 rejected variants')


if __name__=='__main__':
    main()
