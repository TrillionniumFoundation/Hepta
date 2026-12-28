# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Finite protocol controls for the v5 reader. No deployment or runtime is started."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import hia_candidate_cross_host_v5 as gate


def ref(raw, label="manifest"):
    return dict(id="a-"+label, uri="hia://artifacts/"+label, sha256=sha256(raw).hexdigest())


def page(artifact, content, cursor=None):
    return dict(status="completed", result=dict(artifact=artifact, encoding="utf8",
                                                content=content, next_cursor=cursor))


class Reader:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.calls = []
        self.protocol_records = []

    def list_tools(self):
        return [{"name": "unit-test-only"}]

    def call(self, name, args):
        self.calls.append((name,deepcopy(args)))
        value = next(self.replies)
        if isinstance(value, BaseException):
            raise value
        return deepcopy(value)


class PagedManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,_,cls.support,_,cls.implementation = gate.implementation()
        cls.catalog = "1"*64

    def setUp(self):
        self.artifact = ref(b"abc")

    def run_case(self, replies, artifact=None, **limits):
        support = SimpleNamespace(**{**vars(self.support), **limits})
        self.reader = Reader(replies)
        self.meter = gate.IssuedPages(self.reader, support, self.catalog)
        return self.meter.manifest(self.artifact if artifact is None else artifact)

    def test_separate_identity(self):
        self.assertEqual(gate.V4.PREFLIGHT_SCHEMA, "hepta.hia.candidate-preflight.v4")
        self.assertEqual(gate.PREFLIGHT_SCHEMA, "hepta.hia.candidate-preflight.v5")
        files = self.implementation["files"]
        self.assertEqual(files["hia_candidate_cross_host.py"], gate.V4_SHA256)
        self.assertEqual(len(files), 5)
        self.assertEqual(self.support.MAX_JSON_BYTES, 8*1024*1024)
        self.assertEqual(self.support.MAX_DISCOVERY_PAGES, 512)
        self.assertEqual(self.support.DISCOVERY_PAGE_BYTES, 65536)

    def test_legacy_single_page_keeps_original_calls_and_four_captures(self):
        s = self.support
        pins = dict(worker_sha256="a"*64, backend_sha256="b"*64, catalog_sha256=self.catalog)
        candidate = dict(source_pair=dict(installation=pins), worker_selection=dict(options={}))
        p = ref(b"{}", "profile")
        manifest = dict(schema="hepta.hia.agent.manifest.v1", catalog_sha256=self.catalog, installation=pins,
                        profiles=dict(p=dict(id="p",sha256=p["sha256"])), profile_manifests=dict(p=p),
                        resources=dict(other=p))
        raw = s.canonical(manifest)
        m = ref(raw)
        replies = [dict(status="completed", result=dict(catalog_sha256=self.catalog,manifest=m)),
                   page(m, raw.decode()), page(p, "{}")]
        client4, client5 = Reader(replies), Reader(replies)
        # Isolate manifest logic from external native contract and Runtime checkout.
        api = SimpleNamespace(**{**vars(s), "complete_tools":lambda row: row["tools"],
                                "hia_mcp_catalog": SimpleNamespace(TOOL_NAMES=("unit-test-only",))})
        contract = SimpleNamespace(verify=lambda tools: self.assertEqual(tools,client4.list_tools()),
                                   catalog_sha256="f"*64)
        old, old_files = gate.V4.discovery(client4,api,candidate,contract)
        new, new_files = gate.discovery(client5,api,candidate,contract)
        self.assertEqual(client4.calls,client5.calls)
        self.assertEqual(old,new)
        self.assertEqual(json.loads(new_files.pop("manifest-pages.json"))["page_count"],1)
        self.assertEqual(old_files,new_files)

    def test_original_cursor_and_utf8_byte_accounting(self):
        chunks = ("a"*65536,"量"*21845,"c")
        expected = "".join(chunks).encode()
        artifact = ref(expected)
        replies = [page(artifact, chunks[0], "continue1"), page(artifact, chunks[1], "continue2"),
                   page(artifact,chunks[2])]
        raw, receipt = self.run_case(replies,artifact)
        self.assertEqual(raw, expected)
        self.assertEqual(receipt["bytes"],131072)
        self.assertEqual([item["response"] for item in receipt["pages"]],replies)
        self.assertEqual([args.get("cursor") for _,args in self.reader.calls],[None,"continue1","continue2"])
        self.assertTrue(all(name == "hia_read" and args["max_bytes"] == 65536
                            and args["artifact"] == artifact for name,args in self.reader.calls))

    def test_artifact_shape_and_identity(self):
        for change in (dict(id=""),dict(id=8),dict(uri="other"),dict(sha256="bad"),dict(extra=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_case([],dict(self.artifact,**change))
            self.assertEqual(self.reader.calls,[])

    def test_no_retry_after_unfinished_or_failed_page(self):
        for status in ("pending","unknown","failed","incomplete"):
            answer = dict(status=status)
            with self.subTest(status=status), self.assertRaises(self.support.IncompleteProbe) as error:
                self.run_case([page(self.artifact,"a","second"),answer])
            recovery = error.exception.recovery
            self.assertEqual(recovery["response"],answer)
            self.assertEqual(recovery["arguments"],self.reader.calls[1][1])
            self.assertEqual(recovery["arguments"]["cursor"],"second")
            self.assertEqual(recovery["retry_action"],"observe_original")
            self.assertEqual(len(self.reader.calls),2)
        with self.assertRaisesRegex(OSError,"closed"):
            self.run_case([page(self.artifact,"a","next"),OSError("closed")])
        self.assertEqual(len(self.reader.calls),2)

    def test_type_artifact_version_encoding_and_digest(self):
        first = page(self.artifact,"a","second")
        for delta in (dict(artifact=ref(b"bc")),dict(content=""),dict(content=3),dict(content="cb"),
                      dict(encoding="hex"),dict(next_cursor="second"),dict(next_cursor=1),
                      dict(next_cursor=""),dict(next_cursor="u"*4097),None):
            item = page(self.artifact,"bc")
            if delta is None:
                item["result"].pop("next_cursor")
            else:
                item["result"].update(delta)
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                self.run_case([first,item])
            self.assertEqual(len(self.reader.calls),2)

    def test_content_limits_use_bytes_and_aggregate_across_reads(self):
        too_big = "量"*21846
        k = ref(too_big.encode())
        with self.assertRaisesRegex(ValueError,"byte bound"):
            self.run_case([page(k,too_big)],k)
        for limit in (dict(MAX_JSON_BYTES=2),dict(MAX_DISCOVERY_PAGES=1)):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                self.run_case([page(self.artifact,"ab","next"),page(self.artifact,"c")],**limit)
            self.assertEqual(len(self.reader.calls),1)
        with self.assertRaisesRegex(ValueError,"byte bound"):
            self.run_case([page(self.artifact,"a","next"),page(self.artifact,"bc")],MAX_JSON_BYTES=2)
        self.run_case([page(self.artifact,"abc")],MAX_JSON_BYTES=3,MAX_DISCOVERY_PAGES=1)
        with self.assertRaisesRegex(ValueError,"budget exhausted"):
            self.meter.call("hia_read",self.reader.calls[0][1])
        self.assertEqual(len(self.reader.calls),1)

    def test_exact_live_limits_and_one_excess(self):
        for size,pages in ((8*1024*1024,128),(512,512)):
            part = "x"*(size//pages)
            k = ref((part*pages).encode())
            replies = [page(k,part,str(i+1) if i+1 < pages else None) for i in range(pages)]
            self.assertEqual(len(self.run_case(replies,k)[0]),size)
            replies[-1]["result"]["next_cursor"] = "excess"
            with self.assertRaisesRegex(ValueError,"budget exhausted"):
                self.run_case(replies,k)
            self.assertEqual(len(self.reader.calls),pages)


if __name__ == "__main__":
    unittest.main()
