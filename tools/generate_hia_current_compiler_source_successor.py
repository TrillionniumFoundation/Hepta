"""Freeze the explicit current compiler profile from actual source and Git bytes.

This author cannot qualify a cold construction.  It retains the prior reader
code and compares all seven generated construction plans to the original Git
plans, then publishes a separate source relation and native component binding.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as current

SELF = 'tools/generate_hia_current_compiler_source_successor.py'


def git_blob(commit, name):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    selector = commit + ':' + name
    raw = subprocess.run(['git', '--no-replace-objects', '-C', str(ROOT), 'cat-file', 'blob', selector],
                         check=True, capture_output=True, timeout=30, env=env).stdout
    oid = subprocess.run(['git', '--no-replace-objects', '-C', str(ROOT), 'rev-parse', selector],
                         check=True, capture_output=True, timeout=30, env=env).stdout.decode().strip()
    current.require(sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == oid,
                    'actual Git blob readback differs')
    return raw, oid


def create():
    source = (ROOT / current.SOURCE).read_bytes()
    old, old_blob = git_blob(current.PREVIOUS_HEAD, current.SOURCE)
    new, new_blob = git_blob(current.CURRENT_HEAD, current.SOURCE)
    current.require(source == new and current.source_predecessor(source) == old,
                    'whole current/previous compiler Git source endpoints differ')
    readers = current._original_readers()
    scope = current._selected_scope()
    catalog = scope['checked_sources'](ROOT)
    current.require(len(catalog) == 60 and sum(row['node_count'] for row in catalog) == 479890,
                    'complete sixty-phase qualification topology differs')
    build = scope['graph'](ROOT)
    current.require(len(build.stages) == 7 and all(len(stage.bindings) <= 64 for stage in build.stages),
                    'original construction topology differs')
    plans, git_plans = {}, {}
    for stage in build.stages:
        name = f'{stage.index:02d}-{stage.name}.hiacases'
        path = build.plan_prefix + name
        raw = stage.p.pack()
        original, oid = git_blob(current.PREVIOUS_HEAD, path)
        current.require(raw == original == (ROOT / path).read_bytes(),
                        'complete current plan differs from the original complete Git plan: ' + name)
        plans[name] = current.pin(raw)
        git_plans[path] = {'commit': current.PREVIOUS_HEAD, 'blob': oid, **current.pin(raw)}
    execution = {}
    for module_name, module in tuple(sys.modules.items()):
        filename = getattr(module, '__file__', None)
        if filename is None or module is current:
            continue
        path = Path(filename).resolve()
        if path.is_relative_to(ROOT) and path.is_file() and path.suffix == '.py':
            relative = path.relative_to(ROOT).as_posix()
            if current._module_name(relative) == module_name:
                raw = path.read_bytes()
                current._verify_module(module, raw)
                execution[relative] = current.pin(raw)
    fixed_names = {
        current.SOURCE, current.borrowed.METADATA, current.borrowed.CATALOG,
        current.borrowed.BUNDLE,
        *('examples/hia_bootstrap/cold_plans/' + row['id'] + '.hiacases' for row in catalog),
    }
    fixed = {name: current.pin((ROOT / name).read_bytes()) for name in sorted(fixed_names)}
    sources = sorted({row['source'] for stage in build.stages for row in stage.bindings if row['kind'] == 1})
    front = current.borrowed.service.prior.front
    reference = current.borrowed.service.prior.reference
    extra = {front.original.BUNDLE_RECIPE, front.CURRENT_BUNDLE,
             current.borrowed.prior_history.FIXTURE}
    for role in front.front.PARENTS:
        extra.update((front.original.BOOT + role + '.hepta',
                      front.original.BOOT + front.front.selected_role(role) + '.hepta'))
    for record in reference.words.PROFILES.values():
        extra.update((record['parent'], record['output']))
    physical = sorted(set(fixed) | set(sources) | extra)
    # Every input owned by this relation must still have its actual physical bytes.
    before = {name: current._read(ROOT / name) for name in sorted(set(physical) | set(execution))}
    record = json.loads((ROOT / current.CONSTRUCTION).read_bytes())
    current.require(record['passed'] is True and record['generations'] == [dict(label=label, **current.CURRENT_COMPILER)
                    for label in ('B1', 'B2', 'B3')], 'actual current compiler component construction is absent')
    own = (ROOT / current.SELF).read_bytes()
    result = {
        'schema': 'hepta.hia.current-compiler-source-successor.v1', 'profile': current.PROFILE,
        'reader_template': current.pin(current.template(own)),
        'previous_source': current.PREVIOUS_SOURCE, 'current_source': current.CURRENT_SOURCE,
        'previous_compiler': current.PREVIOUS_COMPILER, 'current_compiler': current.CURRENT_COMPILER,
        'call_target_offsets': list(current.CALL_TARGET_OFFSETS),
        'retained_readers': {name: current.pin(raw) for name, raw in readers.items()},
        'execution_inputs': dict(sorted(execution.items())),
        'fixed_inputs': fixed, 'physical_input_paths': physical,
        'construction_plans': plans, 'construction_source_paths': sources,
        'construction': current.pin((ROOT / current.CONSTRUCTION).read_bytes()),
        'git_source_endpoints': {
            'previous': {'commit': current.PREVIOUS_HEAD, 'blob': old_blob, **current.pin(old)},
            'current': {'commit': current.CURRENT_HEAD, 'blob': new_blob, **current.pin(new)}},
        'git_construction_plans': git_plans,
        'qualification': {'source_relation_only': True, 'historical_qualification_transferred': False,
                          'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
                          'whole_program_retirement': False},
    }
    current.require(all(current._read(ROOT / name) == row for name, row in before.items())
                    and (ROOT / current.SELF).read_bytes() == own,
                    'physical compiler inputs changed during profile authoring')
    return result, own


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    profile, own = create()
    raw = (json.dumps(profile, indent=2, sort_keys=True) + '\n').encode()
    expected = current.pin(raw)
    if args.write:
        selected, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
                                 ('PROFILE_PIN = ' + repr(expected)).encode(), own)
        current.require(count == 1 and current.template(selected) == current.template(own),
                        'current compiler profile pin publication differs')
        target = ROOT / current.FIXTURE
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        (ROOT / current.SELF).write_bytes(selected)
        current.require(target.read_bytes() == raw and (ROOT / current.SELF).read_bytes() == selected,
                        'current compiler source/profile publication readback differs')
    else:
        current.require((ROOT / current.FIXTURE).read_bytes() == raw and current.PROFILE_PIN == expected,
                        'current compiler source profile requires regeneration')
    print(json.dumps({'profile': current.FIXTURE, **expected,
                      'retained_readers': len(profile['retained_readers']),
                      'retained_execution_inputs': len(profile['execution_inputs']),
                      'construction_source_paths': len(profile['construction_source_paths']),
                      'fixed_inputs': len(profile['fixed_inputs']),
                      'whole_cold_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
