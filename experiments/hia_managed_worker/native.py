"""Replay the pinned native owner checks against an idle private Worker store."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import sys


def need(x, name):
    if not x:
        raise ValueError(name)


def digest(raw):
    return sha256(raw).hexdigest()


def check(src, chain, root, kind):
    sys.path.insert(0, str(src))
    from hepta.hia_agent_store import wire
    from hepta.hia_module_compiler_v9_generation_json_producer import ModuleV9GenerationJsonSelection
    from hepta.hia_module_compiler_v9_core_producer import validate_observation
    from hepta.hia_module_core_json_intake import validate_intake
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from tools.hia_word_memory_cases import owned_program
    from jsonschema import Draft202012Validator
    need(kind in ('word', 'complete'), 'selection')
    reference = json.loads((chain/'json-worker/report.json').read_bytes())
    manifest = chain/'json/installation-files/module-generation-json-core-manifest.json'
    pin = 'f9349de627ec5f7835c5475258f7dc41f9fcb88951c3d4df6a95d87170e524aa'
    selection = ModuleV9GenerationJsonSelection(manifest, pin)
    composition, policy = selection.core_selection.identity(), selection.identity()
    need(composition == reference['native_core_installation']
         and policy == reference['native_json_installation']
         and selection.helper_sha256 == reference['installation']['native_helpers_sha256'],
         'changed composition')
    catalog = (src/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
    need(digest(catalog) == reference['installation']['catalog_sha256'], 'changed catalog')
    schemas = {t['name']: t['outputSchema'] for t in json.loads(catalog)['tools']}
    db = root/'state.sqlite3'
    need(root.resolve(strict=True) == root and root.stat().st_uid == os.getuid()
         and (root.stat().st_mode & 0o077) == 0 and db.resolve(strict=True) == db,
         'private database')
    need(not Path(str(db)+'-wal').exists(), 'active journal')
    before = digest(db.read_bytes())
    con = sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1', uri=True)
    try:
        tools = {}
        for tool, body in con.execute('SELECT tool,response FROM requests'):
            reply = json.loads(body)
            Draft202012Validator(schemas[tool]).validate(reply)
            if reply['status'] == 'completed':
                tools.setdefault(tool, []).append(reply['result'])
            else:
                need(kind == 'complete' and tool == 'hia_candidate'
                     and reply['error']['code'] == 'E_HIA_TYPE', 'unexpected refusal')
        artifacts = set(con.execute('SELECT id,sha256,uri FROM artifacts'))
    finally:
        con.close()
    seen = set()

    def read(ref):
        need((ref['id'], ref['sha256'], ref['uri']) in artifacts and
             re.fullmatch('[0-9a-f]{64}', ref['sha256']), 'unissued artifact')
        path = root/'artifacts'/ref['sha256']
        need(path.resolve(strict=True) == path, 'artifact path')
        raw = path.read_bytes()
        need(digest(raw) == ref['sha256'], 'changed artifact')
        seen.add(ref['sha256'])
        return raw

    def document(ref):
        return json.loads(read(ref))

    if kind == 'word':
        program = verify_program(owned_program())
        source_raw = wire(owned_program())
        expect = (7496, '6af2c2c76e9db504a7545068e84e25592cd984ecfae55b0e587cd79c00503b99')
    else:
        source = (src/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
        need(digest(source) == '30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35',
             'complete source')
        program = assemble_program(source)
        source_raw = program.canonical_bytes
        expect = (629272, 'f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6')
    imported, = tools['hia_candidate']
    emitted, = tools['hia_emit']
    source_ref, = [x['artifact'] for x in tools['hia_artifact']
                   if x['artifact']['sha256'] == digest(source_raw)]
    need(read(source_ref) == source_raw, 'program input')
    admitted, = [x for x in tools['hia_verify'] if x['subject']['kind'] == 'core']
    encoded, = [x for x in tools['hia_verify'] if x['subject']['kind'] == 'native_artifact']
    ref = imported['candidate']
    binary = read(emitted['native_artifact'])
    need(imported['core_admitted'] is True and imported['adopted'] is False
         and (len(binary), digest(binary)) == expect and emitted['codegen_backend'] == 'hia-selfhost'
         and emitted['linker_used'] is False and emitted['candidate'] == ref,
         'candidate or output')
    for result in (admitted, encoded):
        receipt = document(result['verification_receipt'])
        need(receipt['installation'] == reference['installation']
             and receipt['candidate'] == ref == result['candidate']
             and receipt['checks'] == result['checks'] and len(result['checks']) == 1
             and result['checks'][0]['status'] == 'proved', 'proof receipt')
    need(encoded['subject']['build_receipt'] == emitted['build_receipt']
         and encoded['subject']['native_artifact'] == emitted['native_artifact'], 'proof subject')
    built = document(emitted['build_receipt'])
    receipt = built['native_build']['producer_receipt']
    evidence = document(admitted['checks'][0]['evidence_artifact'])
    need(evidence['core_admission_owner'] == 'HIA' and evidence['core_sha256'] == program.sha256
         and evidence['input_sha256'] == program.input_sha256
         and evidence['canonical_bytes'] == str(len(program.canonical_bytes)), 'Core evidence')
    need(receipt['module_installation'] == selection.module_selection.identity()
         and receipt['native_core_installation'] == composition
         and receipt['native_json_installation'] == policy
         and receipt['capture']['execution'] == 'sealed-memfd-exec'
         and receipt['capture']['leader_reaped'] is True
         and receipt['artifact_sha256'] == digest(binary)
         and receipt['core_sha256'] == program.sha256 and built['output_kind'] == 'object',
         'producer receipt')
    validate_observation(evidence['module_native_core_admission'], program, composition)
    validate_observation(receipt['native_core_admission'], program, composition)
    raw = read(ref)
    intake = document(imported['diagnostics'])['raw_core_intake_observation']
    validate_intake(intake, source_raw, program.canonical_bytes, source_ref, policy['owner_binding'])
    need(intake['caller_kind'] == 'agent_candidate_import', 'import owner')
    for stage in (evidence, built):
        observation = stage['raw_core_intake_observation']
        validate_intake(observation, raw, program.canonical_bytes, ref, policy['owner_binding'])
        need(observation['caller_kind'] == 'agent_program', 'program owner')
    if kind == 'complete':
        exports = sorted(program.scalar_entrypoints)
        need(exports == receipt['exports'] and 'f0' not in exports
             and receipt['compiler_wire_sha256'] == digest(wire({**program.as_dict(), 'exports': exports})),
             'scalar exports')
    need(before == digest(db.read_bytes()), 'journal changed')
    return dict(schema='hepta.audit.managed-owner-observations.v1', case=kind,
                database_sha256=before, artifact_contents=len(seen), object_sha256=digest(binary),
                verified_core_observations=2, verified_json_intakes=3,
                helper_sha256=selection.helper_sha256, manifest_sha256=pin,
                canonical_sha256=program.sha256, canonical_bytes=len(program.canonical_bytes),
                target_executions=0)


if __name__ == '__main__':
    print(json.dumps(check(*map(Path, sys.argv[1:4]), sys.argv[4]), sort_keys=True))
