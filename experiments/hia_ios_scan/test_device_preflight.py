"""Parser tests only. These data cannot authorize or run a device trial."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from device_preflight import summarize


def envelope(*rows):
    return {"info": {"commandType": "devicectl.list.devices", "jsonVersion": 5, "outcome": "success"},
            "result": {"devices": list(rows)}}


def row():
    return {
        "identifier": "private-marker",
        "properties": {
            "hardware": {"platform": "iOS", "reality": "physical", "serialNumber": "private-marker",
                         "supportedCPUTypes": [{"type": 0x0100000c, "subtype": 0}]},
            "state": {"bootState": "booted", "name": "private-marker",
                      "developerModeStatus": {"enabled": {"mode": 1}}},
            "software": {"osVersionNumber": {"components": [16, 1]}},
            "connection": {"pairingState": "paired", "state": "disconnected"},
        },
        "deviceProperties": {"ddiServicesAvailable": False},
    }


class InventoryTests(unittest.TestCase):
    def test_reject_wrong_envelope(self):
        for key, value in (("outcome", "failed"), ("commandType", "devicectl.device.info.details"),
                           ("jsonVersion", 4)):
            doc = envelope()
            doc["info"][key] = value
            with self.assertRaises(ValueError):
                summarize(doc)

    def test_disconnected_is_not_ready_and_does_not_expose_identifiers(self):
        facts, blockers = summarize(envelope(row()))
        self.assertEqual(blockers, ["TUNNEL_NOT_CONNECTED", "DDI_UNAVAILABLE"])
        self.assertNotIn("private-marker", json.dumps(facts))

    def test_simulator_does_not_count_and_two_phones_are_ambiguous(self):
        simulated = row()
        simulated["properties"]["hardware"]["reality"] = "simulated"
        self.assertEqual(summarize(envelope(simulated))[1], ["NO_PHYSICAL_IOS"])
        self.assertEqual(summarize(envelope(simulated, row(), row()))[1], ["AMBIGUOUS_PHYSICAL_IOS"])

    def test_unknown_ddi_and_inconsistent_tunnel_fail_closed(self):
        phone = row()
        phone["connectionProperties"] = {"tunnelState": "connected"}
        for val in [None, 1, "true"]:
            phone["deviceProperties"]["ddiServicesAvailable"] = val
            facts, blockers = summarize(envelope(phone))
            self.assertEqual(facts["tunnel"], "unknown")
            self.assertEqual(blockers, ["TUNNEL_NOT_CONNECTED", "DDI_UNCONFIRMED"])

    def test_platform_and_development_requirements(self):
        phone = row()
        props = phone["properties"]
        props["state"] = {}
        props["connection"] = {}
        props["hardware"]["supportedCPUTypes"] = []
        props["software"]["osVersionNumber"]["components"] = [15]
        self.assertEqual(summarize(envelope(phone))[1], [
            "ARM64_UNCONFIRMED", "IOS_16_REQUIRED", "PAIRING_UNCONFIRMED", "BOOT_UNCONFIRMED",
            "DEVELOPER_MODE_UNCONFIRMED", "TUNNEL_NOT_CONNECTED", "DDI_UNAVAILABLE"])


if __name__ == "__main__":
    unittest.main()
