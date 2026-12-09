"""Exact current1918 workflow relations to the complete F5 service workflows.

Returned predecessors are compatibility data.  Neither relation nor count
grants current source, native execution or cold qualification.
"""
import json
from pathlib import Path

from tools import hia_front_word_c2_extended_profile as current
from tools import hia_merge_source_history_v2 as complete
from tools import hia_service_source_history as prior

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = "tests/fixtures/hia_extended_source_profile_v1.json"
FIXTURE_PIN = (23736, 'e14f6c1e184823a2f7d69b599bc2d8dea4aec1add89ea5e739e4e3c55e14a83e')
IDENTITIES = {'.github/workflows/hia-native-source-derivation.yml': {'current': {'bytes': 34045,
                                                                    'git_blob': '9ae7bef3fa642eca26387473fd623148b372c70f',
                                                                    'sha256': '675213ea1e791a7dae51e78dfb81aea4613bac141b3fc0d164a4d8d1a284316d'},
                                                        'prior': {'bytes': 32985,
                                                                  'git_blob': '479b503e2ef41ff92cd8aaed9321457f377f2eff',
                                                                  'sha256': 'd434e41fc4ebe684f95c0e789de732657b3667d125da967d491315ac6ceb3dd0'}},
 '.github/workflows/hia-release-input-custody.yml': {'current': {'bytes': 17222,
                                                                 'git_blob': '262a6a53a457d33d46bb5db0591adafaca50795f',
                                                                 'sha256': '80fcd01aa8ce7833c4128928ce4fa8e06ad19d4720917320b4fa32cfd38488b3'},
                                                     'prior': {'bytes': 14932,
                                                               'git_blob': 'ce188f1577f3c9854a2fb8be06060be955e14347',
                                                               'sha256': 'c3a0b3eb1d85a1737c259438afded4eb103c2489ad728ec8f9b6c85453403c18'}}}


def workflow_predecessor(name, raw):
    current.require(type(name) is str and name in IDENTITIES,
                    "registered extended workflow required")
    expected = IDENTITIES[name]
    current.require(type(raw) is bytes and complete._identity(raw) == expected["current"],
                    "complete current extended workflow changed")
    relation = (ROOT / FIXTURE).read_bytes()
    current.require(current.pin(relation) == FIXTURE_PIN,
                    "complete extended workflow fixture changed")
    value = json.loads(relation, object_pairs_hook=complete._pairs)
    current.require(type(value) is dict and set(value) == {
        "schema", "predecessor_commit", "qualification_granted", "files"}
        and value["schema"] == "hepta.hia.extended-source-profile-history.v1"
        and value["predecessor_commit"] == "18fe607db5f0c0b0b1ff950c7115e5d15e282095"
        and value["qualification_granted"] is False
        and type(value["files"]) is dict and set(value["files"]) == set(IDENTITIES),
        "extended workflow relation scope differs")
    row = value["files"][name]
    current.require(row["prior"] == expected["prior"] and row["current"] == expected["current"],
                    "extended workflow complete endpoints differ")
    old = complete.predecessor(raw, row)
    reverse = dict(row, current=row["prior"], prior=row["current"],
                   current_middle=row["prior_middle"], prior_middle=row["current_middle"])
    current.require(complete.predecessor(old, reverse) == raw,
                    "extended workflow complete forward replay differs")
    # This separately fixed old relation must still accept every old byte.
    prior.workflow_predecessor(name, old)
    current.require((ROOT / FIXTURE).read_bytes() == relation,
                    "extended workflow fixture changed during the complete read")
    return old
