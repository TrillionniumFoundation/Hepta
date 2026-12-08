"""Keep the distinct installed and streaming capsule authoring profiles.

The historical pins are complete source bytes from 7694a778, before the added
catalog document. Restoring only the old document inventory must reproduce
those owners exactly; a newly accepted route or a changed SHA owner fails.
"""
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_discovery_bootstrap_plan as bootstrap
from tools import generate_hia_readonly_worker_capsule as capsule
from tools import generate_hia_worker_capsule_check as streaming

ROOT = Path(__file__).resolve().parents[1]
RETAINED = {
    'source_worker_capsule_check_read': 'f4db02bf7e133220fadd7c64e11e99f3fa73aff33396f65477f4957076326b36',
    'source_worker_capsule_check_readonly': '3f4d815d4b6b71e1e47f5b842346489d7488453a4dd193b4cf0866a16f8e6522',
    'source_worker_capsule_check_native': '2c7530fc8701abcb7a77082d3a3a139cf94f591a87bffcb8531d109c7fba82f1',
    'source_worker_capsule_check_evaluate_replay': 'a390e13c932d6ebefe7e51877b1d299838b0126786a7a9419c8454a505eb2ba8',
    'source_worker_capsule_check_evaluate_intake': '821f3176bb283daa1db026e21c2aeba4bf3f6892d64bcd6b8dc616f38e49d3ec',
    'source_worker_capsule_check_evaluate_full': 'b92b7361cd85a77722cad3ce2c386763af7d81e817028827d82f1f5d0046eead',
    'worker_evaluate_replay_capsule': '3960bf3b9bf5c4287c09ee730a4a71c1e750dd838d8ec0c8e8b90acb64d725e9',
    'worker_evaluate_intake_capsule': '765b8e389fa4b36d6e23fd087eb0ecd556d7f7dc4813cb0a28dcb708d4c2889e',
}


def rendered_owners():
    for kind in streaming.KINDS:
        name = 'source_worker_capsule_check_' + kind.replace('-', '_')
        yield name, streaming.render(kind)[0].encode('ascii')
    for name, flags in ((Path(capsule.REPLAY_SOURCE).stem, {'evaluate_replay': True}),
                        (Path(capsule.INTAKE_SOURCE).stem, {'evaluate_intake': True})):
        yield name, render_assembly(document(capsule.source_program(artifact=True, **flags), name)).encode('ascii')


class CapsuleAuthorProfileTests(unittest.TestCase):
    def test_all_current_owners_reproduce_without_importing_new_routes(self):
        for name, raw in rendered_owners():
            with self.subTest(owner=name):
                self.assertEqual(raw, (ROOT / 'examples/hia_bootstrap' / (name + '.hepta')).read_bytes())

    def test_original_inventory_recovers_every_complete_retained_owner(self):
        original = tuple(row for row in bootstrap.BOOTSTRAP_FILES if row[0] != 'tool_catalog')
        self.assertEqual(len(original), 10)
        with patch.object(bootstrap, 'BOOTSTRAP_FILES', original):
            owners = dict(rendered_owners())
        self.assertEqual(set(owners), set(RETAINED))
        for name, raw in owners.items():
            with self.subTest(owner=name):
                self.assertEqual(sha256(raw).hexdigest(), RETAINED[name])


if __name__ == '__main__':
    unittest.main()
