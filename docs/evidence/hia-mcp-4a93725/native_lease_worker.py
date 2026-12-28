"""Audit the four private lease snapshots directly on the Linux development Worker."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from matrix_terminals import check_record, digest, require, wire


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('worker_root', type=Path)
    args = parser.parse_args()
    d = args.worker_root.resolve(strict=True)
    config = (d / 'prepared/runtime-config.json').read_bytes()
    candidate = (d / 'prepared/candidate.json').read_bytes()
    pins = json.loads(candidate)
    profile = json.loads(config)['hia_worker']
    profile_sha = digest(wire(profile))
    require(profile_sha == pins['worker_profile_sha256'] and
            digest(config) == pins['configuration_sha256'] and
            pins['production_deployed'] is False and
            digest(Path(profile['native_helpers_manifest']).read_bytes()) == profile['native_helpers_sha256'],
            'preparation identity')
    states, files, counts = {}, [], Counter()
    for directory in (d / 'owner/jobs').iterdir():
        entry, parts, signature, outcome = check_record(directory)
        req = json.loads((directory / 'stdin.bin').read_bytes())
        wr = json.loads((directory / 'stdout.log').read_bytes())
        require(entry['exit_code'] == 0 and wr['profile_sha256'] == profile_sha and
                all(wr[k] == profile[k] for k in ('catalog_sha256','worker_sha256','backend_sha256')),
                'installed source or terminal identity')
        files.append(parts[2])
        counts[outcome] += 1
        if outcome == 'rejected':
            require(req['tool'] == 'hia_adopt', 'unexpected refusal')
        if req['tool'] != 'hia_slot_status':
            continue
        body = req['arguments']
        result = wr['response']['result']
        if '/probe/' not in body['request_key']:
            continue
        label = body['request_key'].rsplit('/', 1)[-1]
        require(label not in states and result['request_key'] == body['request_key']
                and result['target_slot'] == body['target_slot'] and
                result['snapshot_is_adoption_authority'] is False, 'slot request binding')
        observed = result['native_observation']
        journal, ledger = observed['journal'], observed['slot_ledger']
        require(journal['request_digest'] == digest(wire(dict(tool='hia_slot_status', arguments=body)))
                and journal['tool_ordinal'] == 13 and journal['action'] == 1 and journal['stage'] == 5
                and ledger['opcode'] == 2 and observed['is_formal_proof'] is False and
                observed['execution_authority_granted'] is False, 'native provenance')
        states[label] = dict(present=result['present'], version=result['current'],
                             held=result['in_flight_leases'], ledger=ledger['receipt_sha256'],
                             journal=journal['state_sha256'])
    require(len(files) == len(set(files)) == 46 and counts == {'completed':45, 'rejected':1} and
            set(states) == {'missing','held','restored','released'}, 'terminal evidence')
    print(json.dumps(dict(candidate_sha256=digest(candidate), config_sha256=digest(config),
        source_pair_sha256=pins['source_pair_sha256'], profile_sha256=profile_sha,
        native_helpers_sha256=profile['native_helpers_sha256'], terminal_jobs=len(files),
        receipts_sha256=digest(wire(sorted(files))), outcomes=counts, snapshots=states),
        sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
