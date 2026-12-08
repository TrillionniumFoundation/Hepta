from pathlib import Path
import hashlib, json, os, subprocess, time

source = Path('/home/qq/hia-audit-96e358051fdd-backend-source-S4-native-v2/source')
output = Path('/home/qq/hia-audit-96e358051fdd-backend-F4-publication-v1')
parent = '17cd3de53a8da933cbe3425a3e5e11c2469c747e'
parent_tree = 'af2d4aac2771c2867d3b4ab1657e191ef795f538'
job = '1a25763eca3-e37d-1e1c2'
digest = '74ea7d1058961f67eb5c6d2a2fcd8559dc2a82fdc6e67894bc4949d605c56c97'
env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')


def git(*args, raw=None):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(source), *args],
                                   input=raw, env=env, timeout=60)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def git_id(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


publication_raw = (output / 'PUBLICATION.json').read_bytes()
publication = json.loads(publication_raw)
assert publication['native_source_derivation_passed'] is True
assert publication['source_parent'] == parent and publication['source_parent_tree'] == parent_tree
assert publication['parents'] == [parent] and publication['delivery_members'] == 13
assert publication['operator_job_id'] == job and publication['operator_request_digest'] == digest
assert publication['complete_source_files'] == 9324
assert publication['actual_source_head_and_active_index_unchanged'] is True
assert publication['final_commit_created'] is False and publication['final_head_fresh_cold_qualified'] is False
full_raw = (output / 'FULL-FILES.json').read_bytes()
assert pin(full_raw) == publication['full_file_manifest']
full = json.loads(full_raw)
tree = publication['tree']
assert full['base'] == parent and full['tree'] == tree
rows = {row['path']: row for row in full['files']}
assert len(rows) == len(full['files']) == 9324
assert sum(row['bytes'] for row in rows.values()) == publication['complete_source_bytes']
actual = {}
for entry in git('ls-tree', '-r', '-z', tree).split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t', 1)
    mode, kind, blob = meta.decode().split()
    assert kind == 'blob'
    actual[name.decode()] = (mode, blob)
assert actual == {name: (row['git_mode'], row['git_blob']) for name, row in rows.items()}
assert git('rev-parse', 'HEAD').decode().strip() == parent
assert git('write-tree').decode().strip() == parent_tree
assert git('status', '--porcelain=v1', '-z') == b''
active_index_before = pin((source / '.git/index').read_bytes())
parent_raw = git('cat-file', 'commit', parent)
assert git_id('commit', parent_raw) == parent
assert parent_raw.splitlines()[0] == ('tree ' + parent_tree).encode()
stamp = int(time.time())
message = ('Derive native delivery from the reviewed S4 source\n\n'
           'Bind the thirteen original delivery members to exact S4 after all fifteen operator run blocks passed '
           'within the original 1200-second aggregate and unchanged 180+3/360 construction gates. '
           'The first fourteen original scripts are unchanged; only the final GitHub provenance metadata is '
           'represented as the actual operator execution.\n\n'
           'Native source job: ' + job + '\nRequest digest: ' + digest + '\n\n'
           'This derived child does not inherit exact-child cold, formal, native component, installation, '
           'or whole Worker qualification from older source pairs.\n')
raw = ('tree ' + tree + '\nparent ' + parent + '\n'
       'author Hepta audit <hia-audit@example.invalid> ' + str(stamp) + ' -0500\n'
       'committer Hepta audit <hia-audit@example.invalid> ' + str(stamp) + ' -0500\n\n' + message).encode()
head = git_id('commit', raw)
assert git('hash-object', '-w', '-t', 'commit', '--stdin', raw=raw).decode().strip() == head
assert git('cat-file', 'commit', head) == raw
with (output / 'COMMIT.raw').open('xb') as stream:
    stream.write(raw)
private_ref = 'refs/audit/hia-derived-F4-96e358-v1'
git('update-ref', private_ref, head, '0' * 40)
pack = git('pack-objects', '--stdout', '--revs', '--thin', raw=(head + '\n^' + parent + '\n').encode())
with (output / 'candidate-from-S4.thin.pack').open('xb') as stream:
    stream.write(pack)
assert pin((source / '.git/index').read_bytes()) == active_index_before
assert git('rev-parse', 'HEAD').decode().strip() == parent
assert git('write-tree').decode().strip() == parent_tree
assert git('status', '--porcelain=v1', '-z') == b''
result = {'schema': 'hepta.audit.actual-native-derived-F4-private-commit.v1',
          'head': head, 'tree': tree, 'parents': [parent], 'private_ref': private_ref,
          'commit': pin(raw), 'thin_pack': pin(pack), 'publication': pin(publication_raw),
          'source_files': 9324, 'source_bytes': publication['complete_source_bytes'],
          'source_full_manifest': pin(full_raw), 'changed_paths': publication['changed_paths'],
          'operator_job_id': job, 'operator_request_digest': digest,
          'source_head_index_tree_and_raw_active_index_unchanged': True,
          'git_objects_and_private_ref_written': True, 'public_branch_updated': False,
          'derived_head_fresh_cold_qualified': False, 'whole_worker_qualified': False}
with (output / 'COMMIT-RESULT.json').open('x') as stream:
    json.dump(result, stream, sort_keys=True, indent=2)
    stream.write('\n')
print(json.dumps(result, sort_keys=True))
