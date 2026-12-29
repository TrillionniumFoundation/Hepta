"""Hold an empty private HIA store's writer lock through one original terminal event."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time


def require(ok,label):
    if not ok:
        raise ValueError(label)


def run(root,case,pin):
    require(case in ('cancel','timeout'),'dedicated case')
    home = Path(__file__).resolve().parent/case
    config = home/'prepared/runtime-config.json'
    require(sha256(config.read_bytes()).hexdigest()==pin,'configuration')
    profile = json.loads(config.read_bytes())['hia_worker']
    require(profile['state_root']==str(home/'state') and profile['working_directory']==str(root)
            and not any((home/'owner').iterdir()) and not any((home/'state').iterdir()),'new private case')
    sys.path.insert(0,str(root))
    from hepta.hia_agent_store import AgentStore
    store = AgentStore(home/'state')
    try:
        store.db.execute('BEGIN IMMEDIATE')
        started = time.monotonic()
        with (home/'lock.ready').open('x') as out:
            out.write(pin+'\n')
        try:
            while True:
                candidates = list((home/'owner/jobs').glob('*/exit.json'))
                if candidates:
                    require(len(candidates)==1,'one terminal')
                    break
                require(time.monotonic()-started<150,'original job did not terminate')
                time.sleep(.025)
        finally:
            store.db.execute('ROLLBACK')
        counts = {key:store.db.execute('SELECT COUNT(*) FROM '+key).fetchone()[0]
                  for key in ('slots','versions','leases','requests','costs')}
        require(not any(counts.values()),'unexpected mutation')
        result = dict(config_sha256=pin,case=case,held_through_exit=True,counts=counts,
                      exit_sha256=sha256(candidates[0].read_bytes()).hexdigest())
    finally:
        store.close()
    with (home/'lock-result.json').open('x') as out:
        json.dump(result,out,sort_keys=True)
    print('CLOSED',case,flush=True)


if __name__=='__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3])
