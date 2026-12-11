#!/usr/bin/env python3
"""Read-only static identity review; never executes repository or native code."""
import argparse
import ast
import hashlib
import json
import pathlib
import struct
import subprocess


COMMIT = '6727d9d655e8465c165568669fd1ea4976cdf773'
SUBJECTS = {'hia-nominal-constructor', 'hia-rank-public-proof.bin'}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def graph(raw):
    assert raw[:8] == b'HIASTD01' and len(raw) >= 24
    count, published = struct.unpack_from('<2Q', raw, 8)
    at, nodes = 24, []
    for _ in range(count):
        op, handle, nargs, nbytes = struct.unpack_from('<4Q', raw, at)
        at += 32
        args = struct.unpack_from('<' + 'Q' * nargs, raw, at)
        at += nargs * 8
        payload = raw[at:at+nbytes]
        at += nbytes
        assert 1 <= op <= 19 and len(payload) == nbytes
        nodes.append((op, handle, args, payload))
    assert at == len(raw) and sum(n[0] == 7 for n in nodes) == published
    return published, nodes


def node_record(index, node):
    op, handle, args, payload = node
    return dict(node=index, operation=op, handle=handle,
                args=list(args), payload_hex=payload.hex())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=pathlib.Path, required=True)
    p.add_argument('--output', type=pathlib.Path, required=True)
    a = p.parse_args()
    captured = {}

    def source(path):
        raw = subprocess.check_output(['git', '-C', str(a.repo), 'show', COMMIT+':'+path])
        captured[path] = pin(raw)
        return raw

    owner = ast.parse(source('tools/generate_hia_release_owner.py'))
    stages = [ast.literal_eval(n.value) for n in owner.body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == 'RELEASE_DAGS' for t in n.targets)]
    assert len(stages) == 1 and len(stages[0]) == 30
    records = []
    for stage in stages[0]:
        path = 'examples/hia_bootstrap/release_stage_' + stage + '.hiastd'
        raw = source(path)
        published, nodes = graph(raw)
        producers = {n[1]: (i, n) for i, n in enumerate(nodes) if n[1]}
        imports = []
        for index, n in enumerate(nodes):
            if n[0] != 11 or n[3].decode('ascii') not in SUBJECTS:
                continue
            subject = n[1]
            views = {h: (i, op) for i, (op, h, args, _) in enumerate(nodes)
                     if op in (13, 17) and args == (subject,)}
            checks = []
            for i, item in enumerate(nodes):
                op, _, args, payload = item
                if op == 9 and args == (subject,):
                    checks.append(dict(kind='inline_sha256_assertion', **node_record(i, item)))
                elif op == 7 and args[0] == subject:
                    pi, producer = producers[args[1]]
                    checks.append(dict(kind='direct_publication', **node_record(i, item),
                                       expected_producer=node_record(pi, producer)))
                elif op == 8:
                    for j, handle in enumerate(args):
                        if handle in views and len(args) == 2:
                            other = producers.get(args[1-j])
                            if other and other[1][0] == 12:
                                vi, vop = views[handle]
                                checks.append(dict(kind='sha256_equality' if vop == 13 else 'length_equality',
                                    **node_record(i, item), view_node=vi,
                                    expected_producer=node_record(*other)))
            imports.append(dict(name=n[3].decode(), node=index, handle=subject, checks=checks))
        counts = {str(op): sum(n[0] == op for n in nodes) for op in range(1, 20) if any(n[0] == op for n in nodes)}
        records.append(dict(stage=stage, path=path, **pin(raw), nodes=len(nodes), operation_counts=counts,
                            publications=published, relevant_imports=imports))

    contract_path = 'docs/HIA_NATIVE_NDU_RANK_BUILD.json'
    contract = json.loads(source(contract_path))
    sources = []
    for path, expected in contract['source_files'].items():
        raw = source(path)
        sources.append(dict(path=path, **pin(raw), expected_sha256=expected,
                            match=pin(raw)['sha256'] == expected))
    assert len(sources) == 89
    result = dict(schema='hepta.hia.static-live-proof-consumer-review.v1', source_commit=COMMIT,
                  native_execution_performed=False, runtime_failure_reproduced=False,
                  qualification_transferred=False, all_registered_dags_count=len(records),
                  graphs=records, rank_contract=dict(path=contract_path, **captured[contract_path]),
                  rank_products=contract['products'], rank_bound_sources=sources,
                  rank_source_mismatches=[x for x in sources if not x['match']],
                  source_pins=captured,
                  scope='Static direct identity consumers and exact source hashes only; embedded catalogs are reviewed separately.')
    a.output.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')
    print('READ_ONLY_STATIC_REVIEW', COMMIT)
    print('registered_dags', len(records), 'rank_bound_sources', len(sources),
          'source_mismatches', len(result['rank_source_mismatches']))
    for row in records:
        for imp in row['relevant_imports']:
            print(row['stage'], imp['name'], 'node', imp['node'],
                  'identity_checks', [(c['kind'], c['node']) for c in imp['checks']])
    print('result', json.dumps(pin(a.output.read_bytes()), sort_keys=True))


if __name__ == '__main__':
    main()
