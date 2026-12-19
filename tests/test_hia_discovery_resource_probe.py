"""Bounded discovery reads through the preflight's existing MCP client contract.

The clients below are protocol fixtures. They do not qualify an installed
endpoint, producer, native execution or deployment.
"""
from __future__ import annotations

import copy
import unittest
from unittest import mock

from tools import hia_candidate_preflight as preflight


PINS = {"worker_sha256": "1" * 64, "backend_sha256": "2" * 64, "catalog_sha256": "3" * 64}


def fixture():
    profile = preflight.canonical({"schema": "fixture-profile", "catalog_sha256": PINS["catalog_sha256"],
                                   "implementation": PINS})
    reference = {"id": "profile", "sha256": preflight.sha256(profile), "uri": "hia://artifacts/profile"}
    text = "A complete resource with a non-ASCII character: θ.\n".encode()
    document = {"id": "document", "sha256": preflight.sha256(text), "uri": "hia://artifacts/document"}
    manifest = {"schema": "hepta.hia.agent.manifest.v1", "catalog_sha256": PINS["catalog_sha256"],
                "installation": copy.deepcopy(PINS),
                "profiles": {"backend": {"id": "backend", "sha256": reference["sha256"]}},
                "profile_manifests": {"backend": reference}, "resources": {"guide": document}}
    return manifest, {reference["id"]: profile, document["id"]: text}


class Client:
    def __init__(self, data, page_characters=20):
        self.data, self.page_characters, self.calls = data, page_characters, []

    def call(self, tool, arguments):
        self.calls.append((tool, copy.deepcopy(arguments)))
        text = self.data[arguments["artifact"]["id"]].decode()
        offset = int(arguments.get("cursor", "0"))
        content = text[offset:offset + self.page_characters]
        end = offset + len(content)
        return {"status": "completed", "result": {"artifact": copy.deepcopy(arguments["artifact"]),
                "encoding": "utf8", "content": content,
                "next_cursor": str(end) if end < len(text) else None}}


class DiscoveryResources(unittest.TestCase):
    def test_complete_paginated_profiles_and_unicode_resource(self):
        manifest, data = fixture()
        before = copy.deepcopy(manifest)
        client = Client(data)
        result = preflight.discovery_resources(client, manifest, PINS["catalog_sha256"])
        self.assertEqual(result["resource_count"], 2)
        self.assertEqual(result["total_bytes"], sum(map(len, data.values())))
        self.assertEqual(result["total_pages"], len(client.calls))
        self.assertGreater(result["total_pages"], 2)
        self.assertEqual(manifest, before)
        self.assertFalse(result["execution_observed"])
        for record in result["resources"]:
            joined = "".join(page["response"]["result"]["content"] for page in record["pages"]).encode()
            self.assertEqual(joined, data[record["artifact"]["id"]])
        self.assertTrue(all(tool == "hia_read" and args["catalog_sha256"] == PINS["catalog_sha256"]
                            for tool, args in client.calls))

    def test_exact_alias_is_read_once_without_dropping_either_name(self):
        manifest, data = fixture()
        manifest["resources"]["same-guide"] = copy.deepcopy(manifest["resources"]["guide"])
        result = preflight.discovery_resources(Client(data), manifest, PINS["catalog_sha256"])
        self.assertEqual(result["resource_count"], 2)
        self.assertEqual(result["reference_count"], 3)
        self.assertEqual(result["resources"][1]["names"], ["resources/guide", "resources/same-guide"])

    def test_conflicting_id_or_uri_is_rejected_before_any_read(self):
        for field in ("id", "uri"):
            with self.subTest(field=field):
                manifest, data = fixture()
                manifest["resources"]["guide"][field] = manifest["profile_manifests"]["backend"][field]
                client = Client(data)
                with self.assertRaisesRegex(ValueError, "conflict"):
                    preflight.discovery_resources(client, manifest, PINS["catalog_sha256"])
                self.assertEqual(client.calls, [])

    def test_missing_or_mismatched_profile_maps_cannot_pass_vacuously(self):
        for change in (lambda m: m.pop("resources"), lambda m: m.update(resources={}),
                       lambda m: m["profiles"].clear(),
                       lambda m: m["profiles"]["backend"].update(sha256="0" * 64)):
            with self.subTest(change=change):
                manifest, data = fixture()
                change(manifest)
                client = Client(data)
                with self.assertRaises(ValueError):
                    preflight.discovery_resources(client, manifest, PINS["catalog_sha256"])
                self.assertEqual(client.calls, [])

    def test_wrong_complete_bytes_and_early_terminal_page_are_rejected(self):
        for mutate in (lambda p: p.update(content=p["content"] + "!"),
                       lambda p: p.update(next_cursor=None)):
            with self.subTest(mutate=mutate):
                manifest, data = fixture()
                client = Client(data)
                original = client.call
                def changed(tool, args):
                    response = original(tool, args)
                    mutate(response["result"])
                    return response
                client.call = changed
                with self.assertRaisesRegex(ValueError, "retained identity"):
                    preflight.discovery_resources(client, manifest, PINS["catalog_sha256"])

    def test_wrong_artifact_encoding_or_missing_cursor_is_rejected(self):
        mutations = (lambda p: p["artifact"].update(id="other"), lambda p: p.update(encoding="base64"),
                     lambda p: p.pop("next_cursor"))
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                manifest, data = fixture()
                client = Client(data)
                original = client.call
                def changed(tool, args):
                    response = original(tool, args)
                    mutate(response["result"])
                    return response
                client.call = changed
                with self.assertRaisesRegex(ValueError, "page is incomplete"):
                    preflight.discovery_resources(client, manifest, PINS["catalog_sha256"])

    def test_repeated_cursor_or_empty_nonterminal_page_fails_promptly(self):
        for empty in (False, True):
            with self.subTest(empty=empty):
                manifest, data = fixture()
                client = Client(data)
                original = client.call
                def changed(tool, args):
                    response = original(tool, {key: value for key, value in args.items() if key != "cursor"})
                    response["result"]["next_cursor"] = "loop"
                    if empty:
                        response["result"]["content"] = ""
                    return response
                client.call = changed
                with self.assertRaisesRegex(ValueError, "bounded progress"):
                    preflight.discovery_resources(client, manifest, PINS["catalog_sha256"])
                self.assertLessEqual(len(client.calls), 2)

    def test_incomplete_second_page_keeps_exact_cursor_and_original_job(self):
        for status in ("accepted", "unknown"):
            with self.subTest(status=status):
                manifest, data = fixture()
                client = Client(data)
                original = client.call
                response = {"status": status, "operation": {"host": "worker", "job_id": "original"}}
                def changed(tool, args):
                    return response if "cursor" in args else original(tool, args)
                client.call = changed
                with self.assertRaises(preflight.IncompleteProbe) as raised:
                    preflight.discovery_resources(client, manifest, PINS["catalog_sha256"])
                recovery = raised.exception.recovery
                self.assertEqual(recovery["arguments"]["cursor"], "20")
                self.assertEqual(recovery["arguments"]["artifact"], manifest["profile_manifests"]["backend"])
                self.assertEqual(recovery["response"]["operation"]["job_id"], "original")
                self.assertEqual(recovery["retry_action"], "observe_original")
                response["operation"]["job_id"] = "changed"
                self.assertEqual(recovery["response"]["operation"]["job_id"], "original")

    def test_independent_resource_byte_page_and_count_bounds(self):
        for constant, limit in (("MAX_DISCOVERY_RESOURCES", 1), ("MAX_JSON_BYTES", 5),
                                ("DISCOVERY_PAGE_BYTES", 5), ("MAX_DISCOVERY_PAGES", 1)):
            with self.subTest(constant=constant):
                manifest, data = fixture()
                client = Client(data)
                with mock.patch.object(preflight, constant, limit), self.assertRaisesRegex(ValueError, "bound"):
                    preflight.discovery_resources(client, manifest, PINS["catalog_sha256"])

    def test_profile_claims_bind_the_original_catalog_and_installation(self):
        for field in ("catalog_sha256", "implementation"):
            with self.subTest(field=field):
                manifest, data = fixture()
                wrong = preflight.decode(data["profile"])
                wrong[field] = "different"
                data["profile"] = preflight.canonical(wrong)
                digest = preflight.sha256(data["profile"])
                manifest["profiles"]["backend"]["sha256"] = digest
                manifest["profile_manifests"]["backend"]["sha256"] = digest
                with self.assertRaisesRegex(ValueError, "selected installation"):
                    preflight.discovery_resources(Client(data), manifest, PINS["catalog_sha256"])


if __name__ == "__main__":
    unittest.main()
