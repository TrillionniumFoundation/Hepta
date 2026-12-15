"""Finite source/data controls for a separate, still unbound package profile."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from tools import hia_build_profile_package_relation as relation


DATA = Path(os.environ['HIA_PACKAGE_RELATION_DATA']).resolve()


def read_pair(label):
    return {name: (DATA / 'inputs' / label / name).read_bytes()
            for name in relation.REGISTRATION}


def index(files, executable=()):
    return {name: {'mode': '100755' if name in executable else '100644',
                   'git_blob': relation.pin(raw)['git_blob']}
            for name, raw in files.items()}


class PackageSourceRelationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packed = (DATA / 'old-history.json.gz').read_bytes()
        cls.previous, cls.registration = relation.retained_history(cls.packed)
        cls.current = json.loads((DATA / 'inputs/native307-index.json').read_bytes())

    def test_complete_real_history_and_original_registration_replay(self):
        self.assertEqual(len(self.previous), 10492)
        self.assertEqual(relation.git_tree(self.previous),
                         '5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc')
        before = read_pair('legacy-base')
        after = relation.legacy_registration(before, self.registration)
        self.assertEqual(sha256(after['MANIFEST.in']).hexdigest(),
                         '601590650707ea48ed73c02d88c98c901eaad136bb49d3d5dc45f34b58896db2')
        self.assertEqual(sha256(after['tools/hia_selfhost_contract.py']).hexdigest(),
                         'd9727456b7f0abbb303cf1dc479fcc6cd518761b087599ec816e80cd1f642014')
        self.assertEqual((len(after['MANIFEST.in']),
                          len(after['tools/hia_selfhost_contract.py'])), (234602, 399812))
        self.assertEqual(before, read_pair('legacy-base'))

    def test_original_history_and_registration_first_rejections(self):
        with self.assertRaisesRegex(ValueError, 'complete retained package history differs'):
            relation.retained_history(self.packed[:-1])
        rows = deepcopy(self.registration)
        rows['MANIFEST.in']['edits'][0]['new_offset'] += 1
        with self.assertRaisesRegex(ValueError, 'coordinates differ'):
            relation.legacy_registration(read_pair('legacy-base'), rows)
        with self.assertRaisesRegex(ValueError, 'base bytes differ'):
            relation.legacy_registration(read_pair('current-before'), self.registration)

    def test_real_registration_matches_preexisting_frozen_two_file_draft(self):
        before = read_pair('current-before')
        after = relation.registration_successor(before)
        self.assertEqual(after, read_pair('current-draft'))
        names = relation.manifest_names(after['MANIFEST.in'])
        self.assertTrue(all(names.count(name) == 1 for name in relation.BUILD_PROFILE_SUPPORT))
        with self.assertRaisesRegex(ValueError, 'fixed native307 input'):
            relation.registration_successor(after)
        mixed = dict(before)
        mixed['tools/hia_selfhost_contract.py'] = read_pair('legacy-base')['tools/hia_selfhost_contract.py']
        with self.assertRaisesRegex(ValueError, 'fixed native307 input'):
            relation.registration_successor(mixed)

    def test_complete_actual_git_domain_is_larger_than_registration_delta(self):
        self.assertEqual(len(self.current), 11250)
        self.assertEqual(relation.git_tree(self.current),
                         '39b5a497fcc637141674e1d05c0ac973175a1c37')
        domain = relation.endpoint_domain(self.previous, self.current)
        self.assertEqual({k: len(v) for k, v in domain.items()},
                         {'changed': 327, 'added': 758, 'removed': 0})
        self.assertEqual(relation.checked_relation_domain(
            self.previous, self.current, domain['changed'], domain['removed']), domain)
        with self.assertRaisesRegex(ValueError, 'every changed/removed endpoint'):
            relation.checked_relation_domain(self.previous, self.current,
                                             relation.REGISTRATION, ())
        changed = deepcopy(self.current)
        changed['MANIFEST.in']['mode'] = '120000'
        with self.assertRaisesRegex(ValueError, 'ordinary complete Git blob'):
            relation.checked_index(changed)

    def test_named_views_preserve_complete_added_removed_and_mode_only_data(self):
        before = {'same': b'same', 'changed': b'old', 'retired': b'retired', 'mode': b'mode'}
        after = {'same': b'same', 'changed': b'new', 'added': b'added', 'mode': b'mode'}
        old, new = index(before), index(after, ('mode',))
        links = {name: relation.SourceRelation(name, before[name], after[name])
                 for name in ('changed', 'mode')}
        view = relation.NamedPackageView(old, new, after, links, {'retired': before['retired']})
        self.assertEqual(view.domain, {'changed': ('changed', 'mode'),
                                      'added': ('added',), 'removed': ('retired',)})
        self.assertEqual({name: view.base_read(name) for name in before}, before)
        self.assertEqual({name: view.actual_read(name) for name in after}, after)
        after['same'] = b'caller later changed dictionary'
        self.assertEqual(view.actual_read('same'), b'same')
        with self.assertRaises(KeyError):
            view.base_read('added')
        with self.assertRaises(KeyError):
            view.actual_read('retired')

    def test_missing_or_mixed_endpoint_is_rejected_before_any_claim(self):
        before, after = {'a': b'old', 'b': b'same'}, {'a': b'new', 'b': b'same'}
        old, new = index(before), index(after)
        with self.assertRaisesRegex(ValueError, 'every changed/removed endpoint'):
            relation.NamedPackageView(old, new, after, {}, {})
        with self.assertRaisesRegex(ValueError, 'endpoints differ from Git'):
            relation.NamedPackageView(old, new, after,
                {'a': relation.SourceRelation('a', b'other', b'new')}, {})
        with self.assertRaisesRegex(ValueError, 'every current indexed source'):
            relation.NamedPackageView(old, new, {'a': b'new'},
                {'a': relation.SourceRelation('a', b'old', b'new')}, {})

    def test_current_support_requires_exact_disjoint_manifest_roles(self):
        files = {'MANIFEST.in': b'include resource.bin\ninclude support.py\n',
                 'resource.bin': b'resource', 'support.py': b'pass\n'}
        view = relation.NamedPackageView(index(files), index(files), files, {}, {})
        self.assertEqual(view.current_sdist_support(('resource.bin',), ('support.py',)),
                         ('support.py',))
        for resources, support in (((), ('support.py',)),
                                   (('resource.bin',), ('resource.bin', 'support.py'))):
            with self.assertRaisesRegex(ValueError, 'exactly match'):
                view.current_sdist_support(resources, support)
        with self.assertRaisesRegex(ValueError, 'explicit unique tuples'):
            view.current_sdist_support(('resource.bin',), ('support.py', 'support.py'))

    def test_git_tree_mode_and_commit_subject_are_independent_bindings(self):
        raw = b'content\n'
        rows = index({'x': raw})
        tree = relation.git_tree(rows)
        executable = relation.git_tree(index({'x': raw}, ('x',)))
        self.assertNotEqual(tree, executable)
        commit = ('tree ' + tree + '\nauthor A <a@example.invalid> 0 +0000\n'
                  'committer A <a@example.invalid> 0 +0000\n\nsource data\n').encode()
        from hashlib import sha1
        head = sha1(b'commit ' + str(len(commit)).encode() + b'\0' + commit).hexdigest()
        self.assertEqual(relation.checked_commit(commit, head, tree), head)
        with self.assertRaisesRegex(ValueError, 'complete expected tree'):
            relation.checked_commit(commit, head, executable)

    def test_unfrozen_production_profile_stays_closed(self):
        self.assertIsNone(relation.CURRENT_COMPOSITION_PROFILE)
        with self.assertRaisesRegex(ValueError, 'not yet frozen and bound'):
            relation.require_bound_composition()
        self.assertTrue(all(value is False for value in relation.QUALIFICATION.values()))


if __name__ == '__main__':
    unittest.main()
