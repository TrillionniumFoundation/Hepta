"""Prepare the complete, Git-proven original keyword regression input domain."""
from __future__ import annotations
import argparse
import ast
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import zlib

from tools import hia_keyword_source_history as history


def generate(*, check=False):
    root = history.ROOT
    def git(*args):
        result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(root), *args],
            env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'GIT_NO_LAZY_FETCH': '1',
                 'GIT_OPTIONAL_LOCKS': '0', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull},
            capture_output=True, timeout=30)
        history.require(result.returncode == 0, 'actual historical Git object is unavailable')
        return result.stdout
    def encoded(raw):
        return {**history.pin(raw), 'zlib_base64': base64.b64encode(zlib.compress(raw, 9)).decode()}
    commit = git('cat-file', 'commit', history.BASE_COMMIT)
    history.require(history.object_hash('commit', commit) == history.BASE_COMMIT,
                    'historical Git commit content differs')
    trees = {}
    names = {''}
    for name in history.PATHS:
        names.update(str(parent) for parent in Path(name).parents if str(parent) != '.')
    for name in sorted(names):
        revision = history.BASE_COMMIT + (':' + name if name else '^{tree}')
        identity = git('rev-parse', revision).decode().strip()
        raw = git('cat-file', 'tree', identity)
        history.require(history.object_hash('tree', raw) == identity, 'historical tree bytes differ')
        trees[identity] = encoded(raw)
    proof = {'commit_base64': base64.b64encode(commit).decode(), 'trees': trees}
    members = history.git_members(proof)
    inputs, files = {}, {}
    for name in history.PATHS:
        raw = git('cat-file', 'blob', members[name])
        history.require(history.object_hash('blob', raw) == members[name], 'historical blob bytes differ')
        inputs[name] = raw
        files[name] = {**encoded(raw), 'git_blob': members[name], 'mode': '100644'}
    ids = []
    for name in history.SHARED_TESTS:
        module = name[:-3].replace('/', '.')
        tree = ast.parse(inputs[name])
        for node in sorted((node for node in tree.body if isinstance(node, ast.ClassDef)), key=lambda row: row.name):
            for method in sorted((item.name for item in node.body
                                  if isinstance(item, ast.FunctionDef) and item.name.startswith('test_'))):
                ids.append(module + '.' + node.name + '.' + method)
    source_ids = [name for name in ids if '.KeywordDeliveryNativeTests.' not in name]
    history.require(len(ids) == 17 and len(source_ids) == 13, 'complete original test plan differs')
    value = {'schema': 'hepta.hia.keyword-source-history.v1', 'base_commit': history.BASE_COMMIT,
             'reader_template': history.pin(history.reader_template((root / history.SELF).read_bytes())),
             'child_pin': history.pin((root / history.CHILD).read_bytes()),
             'code_identity_pin': history.pin((root / history.CODE_IDENTITY).read_bytes()),
             'files': files, 'git': proof, 'original_ordered_ids': ids, 'source_ordered_ids': source_ids,
             'prior_table': {'tokens': 98, 'bytes': 5296, 'version': 1, 'start': 1016592, 'end': 1021888,
                             'sha256': '834e88f4a28568bf2ef6e2b6483f69221aa68af43236d846c6154e82a1cf3672'},
             'qualification': history.QUALIFICATION}
    raw = history.canonical(value)
    reader = (root / history.SELF).read_bytes()
    reader, count = re.subn(rb'(?m)^FIXTURE_PIN = [^\n]+$',
                           ('FIXTURE_PIN = ' + repr(history.pin(raw))).encode(), reader)
    history.require(count == 1, 'historical reader fixture binding differs')
    if check:
        history.require((root / history.FIXTURE).read_bytes() == raw
                        and (root / history.SELF).read_bytes() == reader,
                        'historical keyword Git proof or reader is stale')
    else:
        (root / history.FIXTURE).write_bytes(raw)
        (root / history.SELF).write_bytes(reader)
    return {'input_files': len(files), 'original_tests': len(ids), 'fixture': history.pin(raw),
            'actual_git_tree_objects': len(trees), 'historical_qualification_transferred': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(check=args.check), sort_keys=True))
