"""Complete byte relations for the two explicitly selected service workflows.

These returned predecessor bytes are retained test inputs. They are never
execution receipts or evidence that the successor source has been qualified.
"""
import json
from pathlib import Path

from tools import hia_front_word_c2_service_profile as current

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = "tests/fixtures/hia_service_source_profile_v1.json"
FIXTURE_PIN = (13754, "229d1747a2e57660aed7b8a662d66f94d0ab7684b68be72bf14d974354f6917c")
IDENTITIES = {
    ".github/workflows/hia-native-source-derivation.yml": (
        (30202, "8a68436c93568690577d44e597eeb267d052521ba509d5ceacc2774b3563fe6c"),
        (32812, "30c69836057ab3e313839cd62ded7aa0fc3ff1338aea466c6c71a4a6f872a08a")),
    ".github/workflows/hia-release-input-custody.yml": (
        (10554, "bd579fd060f743e329277d5b7d4001ae52b3ad21787bc5388d5e51fc214f2fe1"),
        (14932, "c3a0b3eb1d85a1737c259438afded4eb103c2489ad728ec8f9b6c85453403c18")),
}


def workflow_predecessor(name, raw):
    current.require(name in IDENTITIES, "registered service workflow required")
    before, after = IDENTITIES[name]
    current.require(type(raw) is bytes and current.pin(raw) == after,
                    "unreviewed complete service workflow")
    relation = (ROOT / FIXTURE).read_bytes()
    current.require(current.pin(relation) == FIXTURE_PIN, "complete service workflow relation changed")
    value = json.loads(relation)
    current.require(value["schema"] == "hepta.hia.service-source-profile-history.v1"
                    and value["qualification_granted"] is False
                    and value["predecessor_commit"] == "3468b306640f490e3b673a44117db00fc349d7ae"
                    and set(value["files"]) == set(IDENTITIES), "service workflow relation scope differs")
    row = value["files"][name]
    current.require(row["predecessor"] == dict(zip(("bytes", "sha256"), before))
                    and row["current"] == dict(zip(("bytes", "sha256"), after)),
                    "service workflow endpoints differ")
    text = raw.decode("utf-8")
    for change in reversed(row["replacements"]):
        current.require(text.count(change["after"]) == change["count"],
                        "complete service workflow inverse inventory differs")
        text = text.replace(change["after"], change["before"])
    predecessor = text.encode("utf-8")
    current.require(current.pin(predecessor) == before, "complete predecessor workflow bytes differ")
    for change in row["replacements"]:
        current.require(text.count(change["before"]) == change["count"],
                        "complete service workflow forward inventory differs")
        text = text.replace(change["before"], change["after"])
    current.require(text.encode("utf-8") == raw, "complete service workflow forward replay differs")
    return predecessor
