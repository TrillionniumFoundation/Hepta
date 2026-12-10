"""Current-bundle identity controls; no native image is executed."""
from __future__ import annotations

import unittest

from hepta import hia_agent_typed_workspace as typed
from hepta.hia_agent_inspection_native import SELECTOR as INSPECTION
from hepta.hia_agent_store import AgentRejected
from tests.test_hia_agent_typed_workspace import importer, selected, linked_callbacks


class TypedAgentBundleIdentityControls(unittest.TestCase):
    def test_other_importer_with_identical_bytes_is_not_current_worker(self):
        with selected() as (active, _):
            actual, other = importer(), importer()
            active.native_candidate_import = actual
            active.selections[INSPECTION] = actual._diagnostics
            self.assertEqual(actual._nominal, other._nominal)
            with self.assertRaisesRegex(AgentRejected, 'current Worker importer'):
                typed._scope(other)

    def test_current_importer_cannot_choose_another_diagnostic_manifest(self):
        with selected() as (active, _):
            actual = importer()
            active.native_candidate_import = actual
            active.selections[INSPECTION] = '/other-pinned-inspection'
            with self.assertRaisesRegex(AgentRejected, 'current Worker importer'):
                typed._scope(actual)

    def test_capability_does_not_advertise_a_foreign_importer(self):
        with selected() as (active, _):
            actual = importer()
            active.native_candidate_import = actual
            active.selections[INSPECTION] = actual._diagnostics
            self.assertEqual(typed.capability(actual)['selection'], 'explicit_complete_bundle')
            self.assertEqual(typed.capability(importer())['selection'], 'unavailable_in_this_selection')

    def test_late_worker_importer_rebinding_refuses(self):
        def change(value, nominal, receipt):
            from hepta import hia_native_helpers as helpers
            helpers._ACTIVE.native_candidate_import = importer()
        with linked_callbacks(diagnostic_callback=change) as item:
            from hepta import hia_native_helpers as helpers
            helpers._ACTIVE.native_candidate_import = item[0]
            helpers._ACTIVE.selections[INSPECTION] = item[0]._diagnostics
            with self.assertRaisesRegex(ValueError, 'current Worker importer'):
                typed.admit_workspace(item[0], item[1])

    def test_late_selected_inspection_rebinding_refuses(self):
        def change(value, nominal, receipt):
            from hepta import hia_native_helpers as helpers
            helpers._ACTIVE.selections[INSPECTION] = '/changed-selection'
        with linked_callbacks(diagnostic_callback=change) as item:
            from hepta import hia_native_helpers as helpers
            helpers._ACTIVE.native_candidate_import = item[0]
            helpers._ACTIVE.selections[INSPECTION] = item[0]._diagnostics
            with self.assertRaisesRegex(ValueError, 'current Worker importer'):
                typed.admit_workspace(item[0], item[1])


if __name__ == '__main__':
    unittest.main()
