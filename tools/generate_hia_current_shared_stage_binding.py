"""Freeze explicit shared graph identities from the pinned actual native run."""
from __future__ import annotations

import argparse
from hashlib import sha1
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_shared_stage_binding as current


def original(name):
    raw = subprocess.check_output(['/usr/bin/git', 'show', current.BASE + ':' + name],
                                  cwd=ROOT, timeout=30)
    return raw


def generate(observation):
    raw = Path(observation).read_bytes()
    current.require(current.pin(raw) == current.OBSERVATION_PIN,
                    'the fixed complete actual native report is required')
    report = json.loads(raw, object_pairs_hook=current.compiler._unique)
    current.require(current.canonical(report) == raw and report['passed'] is True,
                    'actual successful canonical report required')
    roots = [name[:-len(current.observer.SELF) - 1] for name in report['input_captures']
             if name.endswith('/' + current.observer.SELF)]
    current.require(len(roots) == 1, 'one actual source root required')
    observed_root = roots[0]
    profile = {
        'schema': 'hepta.hia.current-shared-stage-binding.v1',
        'profile': current.PROFILE_NAME, 'base_commit': current.BASE,
        'reader_template': current.pin(current.template(current.read(current.SELF))),
        'observation': current.pin(raw), 'compiler_profile': current.previous.PROFILE_PIN,
        'public_proof_profile': current.proof.PROFILE_PIN, 'ndu_profile': current.ndu.PROFILE_PIN,
        'source_binding_only': True, 'native_authority_paths_added': [],
        'observed_source_root': observed_root,
        'executed_sources': {name: row['source'] for name, row in report['actual_executed_sources'].items()},
        'dependencies': report['dependencies'], 'graphs': {},
        **{key: False for key in current.FALSE_CLAIMS},
    }
    retained = {current.observer.SELF, current.observer.ORIGINAL,
        current.component.SELF, current.component.OBSERVATION,
        current.layout.SELF, current.layout.PROFILE,
        current.previous.SELF, current.previous.PROFILE,
        current.proof.SELF, current.proof.PROFILE, current.ndu.SELF, current.ndu.PROFILE}
    profile['retained_inputs'] = {name: current.pin(current.read(name)) for name in sorted(retained)}
    graph_paths = {current.observer.BOOT + 'release_stage_' + stage + '.hiastd' for stage in report['graphs']}
    prefix = observed_root + '/'
    profile['physical_native_inputs'] = {
        name[len(prefix):]: {key: row[key] for key in ('bytes', 'sha256')}
        for name, row in report['input_captures'].items()
        if name.startswith(prefix) and name[len(prefix):] not in graph_paths}
    for stage in current.STAGES:
        name = current.previous.graph_path(stage)
        before = original(name)
        discovery = report['discovery'][stage]
        current.require(current.pin(before) == discovery['graph'],
                        'actual observation does not select the complete Git graph')
        row = {'path': name, 'before': current.pin(before),
            'after': {key: report['candidate_graphs'][stage][key] for key in ('bytes', 'sha256')},
            'git_before_blob': sha1(b'blob ' + str(len(before)).encode() + b'\0' + before).hexdigest(),
            'edits': discovery['literal_edits'], 'subjects': discovery['subjects'],
            'nodes': discovery['nodes'], 'comparisons': len(discovery['comparisons']),
            'publications': discovery['publications']}
        profile['graphs'][stage] = row
        after = current.forward(before, stage, profile=profile)
        current.require(current.predecessor(after, stage, profile=profile) == before,
                        'complete observed graph inverse differs')
    return profile, raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observation', type=Path, default=ROOT / current.OBSERVATION)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    profile, observation = generate(args.observation)
    raw = current.canonical(profile)
    own = current.read(current.SELF)
    selected, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
        ('PROFILE_PIN = ' + repr(current.pin(raw))).encode(), own)
    current.require(count == 1 and current.template(selected) == current.template(own),
                    'reader freezing changed a complete executable statement')
    if args.write:
        (ROOT / current.OBSERVATION).write_bytes(observation)
        (ROOT / current.PROFILE).write_bytes(raw)
        (ROOT / current.SELF).write_bytes(selected)
    else:
        current.require(current.read(current.OBSERVATION) == observation
            and current.read(current.PROFILE) == raw and current.read(current.SELF) == selected,
            'explicit shared-stage profile generation required')
    print(json.dumps({'profile': current.pin(raw), 'graphs': len(profile['graphs']),
        'whole_cold_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
