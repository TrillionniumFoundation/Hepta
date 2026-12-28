"""Run the checked-release campaign via a Rust stdio controller and real OpenSSH."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import select
import shlex
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
HEPTA = 'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e'
RUNTIME = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'
COORDINATOR = 'df40201d84a62f96f1e04ac85597fa6b29825d7791f5c405d7e8e50a9ff8361c'


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def save(path, obj):
    with path.open('x') as stream:
        json.dump(obj, stream, indent=2, sort_keys=True)
        stream.write('\n')


def campaign(home, binary, binary_sha, config, config_sha, *, loopback=False, environment=None):
    start = time.monotonic_ns()
    require(sha(binary) == binary_sha and sha(config) == config_sha, 'operator input')
    require(sha(HERE / 'hia_agent_native_transport.py') ==
            '86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4' and
            sha(HERE / 'replay_private.py') == '0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c',
            'controller transport or replay observer')
    sys.path.insert(0, str(HERE))
    from hia_agent_native_transport import MCPStdio
    from replay_private import digest, encode, report_for

    config_data = json.loads(config.read_bytes())
    profile = config_data['hia_worker']
    profile_sha = digest(encode(profile))
    dev = config_data['hosts'][profile['host']]
    state = Path(config_data['state_dir'])
    require(state == home / 'controller' and not any(state.iterdir()) and
            profile['timeout_seconds'] == 120, 'fresh controller')
    stage = Path(profile['state_root']).parent
    require(dev['remote_state_dir'] == str(stage / 'owner') and
            dev['allowed_write_path_prefixes'] == [str(stage)] and
            profile['artifact_roots'] == [str(stage / 'inputs')], 'private Worker')
    transport = [str(binary), 'mcp', '--runtime-config', str(config)]
    driver = stage.parent / 'checked_driver.py'
    coordinator = [profile['python_executable'], '-IB', str(driver),
                   profile['working_directory'], HEPTA, str(stage)]
    companion = driver.with_name('checked_prepare.py')
    companion_pin = '76e20e2315ef2ff444de497f51ad9e82ed1f7d55de26b930679acb49a2eb74db'
    if loopback:
        require(sha(driver) == COORDINATOR and sha(companion) == companion_pin, 'coordinator source')
    else:
        target = dev['ssh_target']
        require(target and not target.startswith('-'), 'development destination')
        checks = ('test "$(sha256sum ' + shlex.quote(str(driver)) + ' | cut -d" " -f1)" = ' + COORDINATOR +
                  ' && test "$(sha256sum ' + shlex.quote(str(companion)) + ' | cut -d" " -f1)" = ' + companion_pin +
                  ' && export TMPDIR=' + shlex.quote(str(stage / 'temp')) +
                  ' && exec ' + shlex.join(coordinator))
        coordinator = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15',
                       '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no', target, checks]

    def owners():
        return {f.name: sha(f) for f in (state / 'jobs').glob('*.json')}

    def client():
        return MCPStdio(transport, cwd=home, env=environment)

    rows = []
    with (home / 'controller.jsonl').open('xb') as journal, (home / 'coordinator.stderr').open('xb') as log:
        def record(row):
            journal.write(encode(row) + b'\n')
            journal.flush()
            os.fsync(journal.fileno())

        with client() as server:
            listing = server.list_tools()
            proc = subprocess.Popen(coordinator, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=log, bufsize=0, cwd=home)
            try:
                while True:
                    ready, _, _ = select.select([proc.stdout], [], [], 180)
                    require(ready, 'coordinator timed out, preserve original jobs')
                    raw = proc.stdout.readline(4 * 1024 * 1024)
                    require(raw.endswith(b'\n'), 'coordinator report incomplete')
                    item = json.loads(raw)
                    if 'status' in item:
                        require(item['status'] == 'CHECKED_EXECUTION_COMPLETE'
                                and item['calls'] == len(rows)
                                and item['profile'] == profile['checked_encoding']['execution_profile']
                                and item['calls'] - item['driver_calls'] in (1,3)
                                and item['source']['commit'] == HEPTA, 'lifecycle coverage')
                        completion = item
                        break
                    require(item['sequence'] == len(rows) + 1 and item['tool'].startswith('hia_')
                            and raw[:-1] == encode(item), 'coordinator request')
                    record(dict(phase='intent', **item))
                    answer = server.call(item['tool'], item['arguments'])
                    obj = dict(**item, response=answer)
                    record(dict(phase='response', **obj))
                    rows.append(obj)
                    outgoing = encode(dict(sequence=item['sequence'], response=answer,
                                           request_sha256=digest(raw[:-1]))) + b'\n'
                    view = memoryview(outgoing)
                    while view:
                        sent = proc.stdin.write(view)
                        require(sent, 'coordinator lost its reply')
                        view = view[sent:]
                    proc.stdin.flush()
            finally:
                proc.stdin.close()
                rc = proc.wait(timeout=100)
            require(rc == 0 and not proc.stdout.read(), 'coordinator exit')
        require(server.process.returncode == 0, 'controller exit')
        save(home / 'completion.json', completion)
        stable = owners()
        expected = {}
        ledger = []
        for row in rows:
            req = dict(schema='hia-agent-worker-request-v1', tool=row['tool'], arguments=row['arguments'],
                       profile_sha256=profile_sha, catalog_sha256=profile['catalog_sha256'])
            sig = digest(encode(req))
            if sig in expected:
                require(row['tool'] in ('hia_emit','hia_evaluate','hia_adopt','hia_verify','hia_rollback')
                        and row['response'] == expected[sig]['response'],
                        'unexpected repeated operation')
            expected[sig] = row
            ledger.append(sig)
        require(len(ledger) - len(expected) == 5 and len(expected) == len(stable), 'unique owner count')
        replays = []
        with client() as controller:
            require(controller.list_tools() == listing, 'catalog drift')
            for sig, row in expected.items():
                if row['tool'] in ('hia_adopt', 'hia_rollback', 'hia_slot_status', 'hia_evaluate', 'hia_emit', 'hia_verify'):
                    record(dict(phase='replay', request_sha256=sig))
                    require(controller.call(row['tool'], row['arguments']) == row['response'] and
                            owners() == stable, 'replay response or new owner')
                    replays.append(sig)
        require(controller.process.returncode == 0, 'restart exit')
        found = {}
        directory = home / 'retained'
        directory.mkdir(mode=0o700)
        with client() as reader:
            for name in sorted(stable):
                owner = json.loads((state / 'jobs' / name).read_bytes())
                require(owner['host'] == profile['host'], 'owner destination')
                original = report_for(reader, dict(host=owner['host'], job_id=owner['id']))
                receipt = json.loads(original)
                sig = receipt['request_sha256']
                require(sig in expected and sig not in found and receipt['profile_sha256'] == profile_sha and
                        receipt['schema'] == 'hia-agent-worker-report-v1' and receipt['complete'] is True and
                        receipt['tool'] == expected[sig]['tool'] and receipt['response'] == expected[sig]['response']
                        and all(receipt[k] == profile[k] for k in ('worker_sha256', 'backend_sha256', 'catalog_sha256')),
                        'retained request or installation drift')
                (directory / (sig + '.json')).write_bytes(original)
                found[sig] = digest(original)
        require(reader.process.returncode == 0 and set(found) == set(expected) and owners() == stable,
                'missing terminal jobs')
    result = dict(
        schema='hepta.audit.checked-execution-ssh.v1', sources=dict(hepta=completion['source'], runtime=RUNTIME),
        binary_sha256=binary_sha, config_sha256=config_sha, profile_sha256=profile_sha,
        coordinator_sha256=COORDINATOR, driver_sha256=completion['driver_report_sha256'],
        case=completion['case'], profile=completion['profile'], driver_calls=completion['driver_calls'],
        runtime_tree='bbc319055b711f569106284406e083f36961cca1',
        environment='private-local-ssh-v1' if loopback else 'independent-mac-linux',
        terminal_jobs=len(stable), unchanged_inventory=True, production=False,
        journal_sha256=sha(home / 'controller.jsonl'), elapsed_ns=time.monotonic_ns() - start,
        tool_counts=Counter(row['tool'] for row in rows),
        sequence=[dict(tool=expected[sig]['tool'], status=expected[sig]['response']['status'],
                       report_sha256=found[sig]) for sig in ledger],
        restart_report_sha256=[found[sig] for sig in replays],
        receipt_set_sha256=digest(encode(sorted(found.values()))))
    save(home / 'controller-summary.json', result)
    print(sha(home / 'controller-summary.json'), len(stable), len(replays))


if __name__ == '__main__':
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('home', type=Path)
    p.add_argument('binary', type=Path)
    p.add_argument('binary_sha256')
    p.add_argument('config_sha256')
    a = p.parse_args()
    campaign(a.home.resolve(), a.binary.resolve(), a.binary_sha256,
             a.home.resolve() / 'runtime-config.json', a.config_sha256)
