"""Offline and one-step client for the monitored development Worker transcript.

Only the caller can dispatch. This file has no transport or subprocess support.
Each invocation replays the complete prefix and emits one exact next request.
"""
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

PIN = {
    "source": "439ec91e217a13deec50d91043088c2dd1ffaeb1",
    "tree": "09fcacc9a08b6f51678bfe22a67bcd1b526547ab",
    "manifest": "f9349de627ec5f7835c5475258f7dc41f9fcb88951c3d4df6a95d87170e524aa",
    "profile": "module-built-classic-v9-generational-native-json-core-object-development-v1"
}
INSTALLATION = {
    "backend_sha256": "ad7ba8da26e7ccc25ce345c83bebde286de216983279d8e1bb165b97f5734960",
    "catalog_sha256": "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
    "native_helpers_sha256": "2ff08919415dbdaf6fd118b679bd117579f05d6b6029af11254f163df7405307",
    "worker_sha256": "b23b47994c2eb6ffa31dc50dcc177db6f6122ecdf32b7d44e1d51009d5c1f530"
}
PROGRAM_SHA = "6396cbe396a6bb0207e00a2dd53d83306cb184387aa33ad843ddf665a52ed0e4"
WORKLOAD_SHA = "2b594f0a14cb04c3d336f52834276fb843dbeff0486123500e92b416bd11b902"
WORD_SHA = "6af2c2c76e9db504a7545068e84e25592cd984ecfae55b0e587cd79c00503b99"
LIMIT = 8 * 1024**2


class Hold(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Hold(message)


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':')).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def matches(a, b):
    return wire(a) == wire(b)


def check_owner(row, owners):
    owner, terminal = row['owner'], row['terminal']
    job = owner['id']
    require(job and job not in owners and job == terminal['job_id'], 'process identity')
    require(owner['execution_mode'] == 'operator' and
            re.fullmatch('[0-9a-f]{64}', owner['request_digest']), 'operator digest')
    require(terminal['state'] == 'succeeded' and type(terminal['exit_code']) is int
            and terminal['exit_code'] == 0, 'process status')
    for field in ('audit_recorded', 'terminal_publication_confirmed', 'output_complete',
                  'output_durable'):
        require(terminal[field] is True, field)
    for field in ('automatic_retry', 'cancelled', 'timed_out'):
        require(terminal[field] is False, field)
    raw = row['stdout'].encode()
    for stream, n in [('stdout', len(raw)), ('stderr', 0)]:
        require(matches(terminal['log_bytes'][stream], {'stored': n, 'seen': n})
                and terminal['log_truncated'][stream] is False
                and terminal['log_errors'][stream] is None
                and terminal['log_synced'][stream] is True, stream)
    owners.add(job)
    return raw


def check_response(request, raw):
    packet = json.loads(raw)
    require(wire(packet) + b'\n' == raw, 'noncanonical Worker report')
    require(packet['schema'] == 'hia-agent-worker-report-v1'
            and packet['complete'] is True, 'report')
    for key in ('tool', 'catalog_sha256', 'profile_sha256', 'request_sha256'):
        require(packet[key] == request[key], key)
    for key, value in INSTALLATION.items():
        require(packet[key] == value, key)
    reply = packet['response']
    require(reply['status'] == 'completed' and reply['request_id']
            and reply['contract_version'] == 'hepta.hia.agent-native.v1',
            'Worker response')
    return reply


def read_artifact(ref):
    data, seen = bytearray(), set()
    args = {'artifact': ref, 'max_bytes': 65536, 'catalog_sha256': INSTALLATION['catalog_sha256']}
    while True:
        reply = yield 'hia_read', dict(args)
        page = reply['result']
        require(matches(page['artifact'], ref), 'page reference')
        require(page['encoding'] in ('utf8', 'base64'), 'page encoding')
        chunk = (page['content'].encode() if page['encoding'] == 'utf8'
                 else base64.b64decode(page['content'], validate=True))
        require(len(chunk) <= args['max_bytes'] and len(data) + len(chunk) <= LIMIT,
                'page length')
        data.extend(chunk)
        following = page['next_cursor']
        if following is None:
            break
        require(chunk and type(following) is str and following and following not in seen,
                'cursor')
        args['cursor'] = following
        seen.add(following)
    require(digest(data) == ref['sha256'], 'artifact digest')
    return bytes(data)


def sequence(inputs):
    # Match the qualification's workload, cost policy, budget and ordered claims.
    def fixture(name, expected):
        raw = base64.b64decode(inputs[name], validate=True)
        require(digest(raw) == expected and wire(json.loads(raw)) == raw, name)
        return raw

    word, workload = fixture('word', PROGRAM_SHA), fixture('workload', WORKLOAD_SHA)
    discovery = (yield 'hia_describe', {'section': 'manifest'})['result']
    catalog = INSTALLATION['catalog_sha256']
    require(discovery['catalog_sha256'] == catalog, 'catalog')
    manifest = json.loads((yield from read_artifact(discovery['manifest'])))
    profiles, refs = manifest['profiles'], manifest['profile_manifests']
    compiler = json.loads((yield from read_artifact(refs['compiler'])))
    backend = json.loads((yield from read_artifact(refs['backend'])))
    producer = compiler['producer']
    check_producer(compiler, backend, producer)
    selected = discovery['backend_profiles'][0]
    number = 0

    def mutable(**fields):
        nonlocal number
        number += 1
        return dict(fields, catalog_sha256=catalog,
                    request_key='managed-module-word/%d/call' % number)

    def artifact(raw):
        source = {'kind': 'utf8', 'text': raw.decode()}
        submitted = yield 'hia_artifact', mutable(artifact_profile=profiles['artifact'], source=source)
        result = submitted['result']
        require(result['artifact']['sha256'] == digest(raw) and result['byte_length'] == str(len(raw))
                and result['execution_authority_granted'] is False
                and result['content_admitted_as_program'] is False, 'input artifact')
        return result['artifact']

    cost = {'schema': 'hepta.hia.agent.cost-policy.v1', 'external_costs': {
        'model_tokens': None, 'model_wall_ns': None, 'discovery_wall_ns': None},
        'external_costs_complete': False, 'expected_invocations': '0'}
    objective = {'schema': 'hepta.hia.agent.objective.v1', 'metric': 'artifact_bytes',
                 'required_claims': ['core_admission', 'encoding_check'],
                 'allow_unchanged': True, 'min_improvement_ratio': 0.0}
    cost_ref = yield from artifact(wire(cost))
    workload_ref = yield from artifact(workload)
    objective_ref = yield from artifact(wire(objective))
    # Submit the exact owned source before starting the fixed wall clock.
    source = yield from artifact(word)
    limits = {'max_candidates': 128, 'max_model_tokens': 0, 'max_total_wall_ms': 600000,
              'max_native_wall_ms': 10000, 'max_memory_bytes': '536870912', 'cost_policy': cost_ref}
    frozen = yield 'hia_context', mutable(
        compiler_profile=profiles['compiler'], target_profile=profiles['target'],
        baseline_program=None, workload=workload_ref, objective=objective_ref, budget=limits)
    context = frozen['result']['context']
    change = {'kind': 'import', 'format': 'core-json', 'source': source}
    imported = yield 'hia_candidate', mutable(context=context, change=change)
    candidate = imported['result']['candidate']

    def verification(subject, claim):
        reply = yield 'hia_verify', mutable(
            context=context, candidate=candidate, base_program=None,
            validation_profile=profiles['validation'], subject=subject, claims=[claim])
        result = reply['result']
        require(len(result['checks']) == 1 and result['checks'][0]['status'] == 'proved', claim)
        return result['verification_receipt']

    admitted = yield from verification({'kind': 'core'}, 'core_admission')
    emit = mutable(context=context, candidate=candidate, backend_profile=selected, output_kind='object',
                   codegen={'kind': 'canonical', 'lowering_profile': profiles['lowering']},
                   verification_receipts=[admitted])
    first = yield 'hia_emit', emit
    result = first['result']
    obj, build = result['native_artifact'], result['build_receipt']
    require(obj['sha256'] == WORD_SHA, 'object identity')
    checked = yield from verification(
        {'kind': 'native_artifact', 'backend_profile': selected, 'native_artifact': obj,
         'build_receipt': build}, 'encoding_check')
    repeated = yield 'hia_emit', emit
    require(matches(repeated, first), 'keyed reply changed')
    built = json.loads((yield from read_artifact(build)))
    raw = built['native_build']['producer_receipt']
    require(matches(raw['module_installation'], producer['module_installation'])
            and raw['capture']['execution'] == 'sealed-memfd-exec'
            and raw['capture']['leader_reaped'] is True, 'producer receipt')
    content = yield from read_artifact(obj)
    require(len(content) == 7496 and digest(content) == WORD_SHA, 'word object')
    for issued in (admitted, checked):
        yield from read_artifact(issued)
    return {'schema': 'hepta.audit.hia-managed-word-replay.v1',
            'source': PIN, 'installation': INSTALLATION,
            'compiler_producer_sha256': digest(wire(producer)), 'word_sha256': PROGRAM_SHA,
            'workload_sha256': WORKLOAD_SHA, 'keys': number, 'object_bytes': len(content),
            'object_sha256': WORD_SHA, 'target_executed': False,
            'registered_route': False, 'controller_restart': False,
            'process_transport_only': True, 'keyed_response_equal': True,
            'sealed_memfd': True, 'core_admission': 'proved', 'encoding_check': 'proved'}


def check_producer(compiler, backend, producer):
    require(compiler['backend'] == 'hia-selfhost' and matches(producer, backend['producer'])
            and digest(wire(producer)) == '87c9826510333ce9d8ffb83ba0976b41e9330427d823770bea1513a5405b8651',
            'pinned producer')
    module = producer['module_installation']
    native = producer['native_json_installation']
    core = producer['native_core_installation']
    require(module['manifest_sha256'] == '8b6891dda1c4084a37609f2af2c0cafd693103923cfd9b65965d50e5b5d65092'
            and module['generation']['generation'] == 3
            and module['generation']['native_calls'] == 175
            and module['qualification'] == 'development'
            and producer['compiler_cold_report_sha256'] is None, 'M3')
    require(core['manifest_sha256'] == '7a6ea9214f6d890a43740f4b881b9988bd9ea3a5d312d613d82f6366418093a8'
            and backend['native_core_admission'] is True
            and backend['primitive_core_declaration_and_body_policy_owner'] == 'HIA'
            and backend['hosted_primitive_core_declaration_and_body_policy'] is False, 'native Core')
    require(native['manifest_sha256'] == PIN['manifest']
            and backend['native_raw_core_json_intake'] is True
            and backend['json_environment_selectors'] is False
            and backend['private_json_owner_descriptor_sha256'] == native['private_json_owner_descriptor_sha256']
            and native['owner_binding']['compiler_sha256'] == core['core_admission']['compiler_sha256']
            and backend['hosted_boundaries'] == native['scope']['hosted_boundaries']
            and backend['output_kinds'] == ['object']
            and backend['core_schemas'] == ['hepta.hia.program.v8', 'hepta.hia.program.v9'],
            'native JSON')


def replay(rows, inputs):
    owners = set()
    install = check_owner(rows[0], owners)
    require(install == wire(INSTALLATION) + b'\n' and rows[0]['stdin'] == '', 'installation')
    profile = {'schema': 'hepta.audit.local-owned-module-worker-profile.v1',
               'installation': INSTALLATION, 'module_manifest_sha256': PIN['manifest'],
               'state_root': inputs['state_root'], 'profile': PIN['profile']}
    transcript = sequence(inputs)
    prev, tools = None, []
    for i in range(1, len(rows)+1):
        try:
            name, args = transcript.send(prev)
        except StopIteration as end:
            require(i == len(rows), 'extra record')
            return wire(dict(end.value, tools=tools, worker_processes=len(owners),
                             private_rows_sha256=digest(wire(rows))))
        body = {'schema': 'hia-agent-worker-request-v1', 'tool': name,
                'arguments': args, 'profile_sha256': digest(wire(profile)),
                'catalog_sha256': INSTALLATION['catalog_sha256']}
        request = dict(body, request_sha256=digest(wire(body)))
        if i == len(rows):
            return wire(request)
        require(rows[i]['stdin'].encode() == wire(request), 'request changed at %d' % i)
        prev = check_response(request, check_owner(rows[i], owners))
        tools.append(name)
    raise Hold('unexpected transcript state')


def save(path, data):
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def main():
    os.umask(0o077)
    root = Path.cwd()
    require((root.stat().st_mode & 0o777) == 0o700 and root.stat().st_uid == os.getuid(),
            'private workspace')
    require(matches(json.loads(Path('selected.json').read_bytes()), PIN), 'selection')
    index = int(sys.argv[1])
    require(0 <= index <= 64, 'index')
    incoming = json.load(sys.stdin)
    rows = [json.loads(Path('row-%02d.json' % n).read_bytes()) for n in range(index)]
    if index == 0:
        inputs = incoming['inputs']
    else:
        inputs = json.loads(Path('inputs.json').read_bytes())
        prior = Path('next-%02d.raw' % (index-1)).read_bytes()
        require(replay(rows, inputs) == prior == incoming['row']['stdin'].encode(), 'previous intent')
    raw = replay(rows+[incoming['row']], inputs)
    if index == 0:
        save(Path('inputs.json'), wire(inputs))
    save(Path('row-%02d.json' % index), wire(incoming['row']))
    save(Path('next-%02d.raw' % index), raw)
    sys.stdout.buffer.write(raw)


if __name__ == '__main__':
    main()
