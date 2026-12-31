"""Actual canonical-source and complete-file controls for the selected table."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_schema import SCHEMA_V9
from tools import generate_hia_current_selected_release_members as author
from tools import generate_hia_current_release_member_sources as members

ROOT = Path(__file__).resolve().parents[1]


def identity_module(module):
    return render_assembly({
        'schema': SCHEMA_V9, 'module': module,
        'functions': [{'name': 'entrypoint', 'params': [{'name': 'value', 'type': 'u64'}],
                       'returns': ['u64'], 'effects': [], 'entry': 'entry',
                       'blocks': [{'id': 'entry', 'params': [{'name': 'value', 'type': 'u64'}],
                                   'ops': [], 'term': {'op': 'ret', 'values': ['value']}}]}],
    }).encode()


class SelectedMemberControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='selected-member-control-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.core, self.release, self.worker, self.out = (self.base / x for x in ('Core', 'release', 'worker', 'out'))
        for path in (self.core, self.release, self.worker, self.out):
            path.mkdir(mode=0o700)
        (self.core / members.PROGRAMS).mkdir(parents=True, mode=0o700)
        for name in (members.HISTORICAL_TABLE, members.CURRENT_TABLE):
            (self.core / name).write_bytes((ROOT / name).read_bytes())
        for stem, canonical, directory in (('current_release', 'release', self.release),
                                            ('current_worker_install', 'worker_install', self.worker)):
            for part in author.PARTS:
                (directory / (stem + '_' + part + '.hepta')).write_bytes(identity_module(canonical + '_' + part))
        self.plan = self.base / 'PLAN.json'
        self.plan.write_text(json.dumps({'schema': 'hepta.hia.release-source-plan.v1',
            'member_recipe': members.SELECTED_TABLE,
            'stage_paths': [members.PROGRAMS + 'release_stage_current_collection.hiastd']}) + '\n')
        self.output = self.out / Path(members.SELECTED_TABLE).name

    def selected(self):
        return author.selected_table(self.core, self.release, self.worker, self.plan)

    def test_actual_canonical_table_and_fresh_author_output(self):
        result = author.author(self.core, self.release, self.worker, self.plan, self.output)
        rows = members.parse_table(self.output.read_bytes(), 201)
        original = members.parse_table((self.core / members.CURRENT_TABLE).read_bytes(), 201)
        self.assertEqual(sum(a == b for a, b in zip(rows, original, strict=True)), 199)
        self.assertEqual(result['unchanged_rows'], 199)
        self.assertEqual(set(result['dynamic_sources']), set(members.DYNAMIC_SOURCES))
        self.assertFalse(result['release_qualified'])
        with self.assertRaises(ValueError):
            author.author(self.core, self.release, self.worker, self.plan, self.output)

    def test_wrong_canonical_module_rejected(self):
        (self.release / 'current_release_owner.hepta').write_bytes(identity_module('other_owner'))
        with self.assertRaises(ValueError): self.selected()

    def test_noncanonical_complete_source_rejected(self):
        path = self.release / 'current_release_owner.hepta'
        path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaises(ValueError): self.selected()

    def test_missing_owner_source_rejected(self):
        (self.worker / 'current_worker_install_dag.hepta').unlink()
        with self.assertRaises(ValueError): self.selected()

    def test_extra_owner_source_rejected(self):
        (self.release / 'unlisted.hepta').write_bytes(b'x')
        with self.assertRaises(ValueError): self.selected()

    def test_another_plan_member_table_rejected(self):
        value = json.loads(self.plan.read_bytes()); value['member_recipe'] = members.CURRENT_TABLE
        self.plan.write_text(json.dumps(value))
        with self.assertRaises(ValueError): self.selected()

    def test_current_table_source_drift_rejected(self):
        path = self.core / members.CURRENT_TABLE
        path.write_bytes(path.read_bytes().replace(b'hia-directory-package-build', b'hia-other-package-build', 1))
        with self.assertRaises(ValueError): self.selected()

    def test_same_bytes_new_source_inode_rejected(self):
        _, _, capture = self.selected()
        source = self.release / 'current_release_owner.hepta'
        replacement = self.base / 'replacement'; replacement.write_bytes(source.read_bytes()); replacement.replace(source)
        with self.assertRaises(ValueError): capture.close()

    def test_directory_changed_after_source_capture_rejected(self):
        _, _, capture = self.selected()
        (self.worker / 'new-file').write_bytes(b'x')
        with self.assertRaises(ValueError): capture.close()

    def test_hardlinked_owner_source_rejected(self):
        os.link(self.release / 'current_release_owner.hepta', self.base / 'hardlink')
        with self.assertRaises(ValueError): self.selected()


if __name__ == '__main__': unittest.main()
