"""Run the actual context MCP service. Emit only replayable JSON to stdout."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEAD = "9628db1b819d5b7c1d2ea5fdb2836c347795802a"
# Trusted fixture pins are separate from every MCP response.
WRAP = "38ff2d394d09b1566d0b9a181400c2cbdd320c7c0d3faf8c98ec6a94f55943dc"
REFERENCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
OBJECT = "33633e17df5689d8999dfd7551f2305e5c3c0a7bf2cd234d9b962a4e68d3d4ed"
CHUNK = "fac11f63457fda2f0556bbc0bda78094c85e08ce1a389d03193694f143c91645"
DUP = "2630d80e79f754d757943b86a1bc922c25bdc68e7a0d33f6aefe1d6ac8e1150d"
VERSION = "2025-06-18"
CONTEXT = "hia_context_contracts"
EXPAND = "hia_context_expand"
PREFIX = "hepta_preview_"
ZERO = "0" * 64


def digest(text):
    return sha256(text.encode()).hexdigest()


def wire(obj):
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":"))


def need(condition, why):
    if not condition:
        raise ValueError(why)


def unique(items):
    result = dict(items)
    need(len(result) == len(items), "duplicate key")
    return result


def take(text, span):
    start, end = span["byte_start"], span["byte_end"]
    data = text.encode()
    need(0 <= start < end <= len(data), "bad byte span")
    piece = data[start:end].decode()
    line = text.splitlines(keepends=True)[span["line"]-1]
    need(span["line"] == span["end_line"] and
         line[span["column"]-1:span["end_column"]-1] == piece, "column and byte offsets disagree")
    return piece


def timeout(*_):
    raise TimeoutError("MCP client deadline")


class Client:
    def __init__(self, root):
        self.frames, self.controls = [], {}
        self.proc = subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", str(HERE / "context.py"), "--checkout", str(root)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.names = {}

    def close(self):
        self.proc.stdin.close()
        try:
            need(self.proc.wait(timeout=55) == 0 and not self.proc.stdout.read(), "unclean MCP shutdown")
        finally:
            if self.proc.poll() is None:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            self.proc.stdout.close()

    def rpc(self, label, method, params, notify=False):
        req = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            req["id"] = len(self.frames)+1
        frame = {"label": label, "request": deepcopy(req)}
        self.frames.append(frame)
        signal.alarm(65)
        try:
            self.proc.stdin.write(wire(req).encode()+b"\n")
            self.proc.stdin.flush()
            if notify:
                return None
            data = self.proc.stdout.readline(2*1024*1024)
        finally:
            signal.alarm(0)
        need(data.endswith(b"\n"), f"{label} truncated response")
        answer = json.loads(data.decode(), object_pairs_hook=unique)
        frame["response"] = answer
        need(answer["jsonrpc"] == "2.0" and answer["id"] == req["id"] and
             ("error" in answer) != ("result" in answer), f"{label} response envelope")
        return answer

    def start(self):
        ack = self.rpc("start", "initialize", {
            "protocolVersion": VERSION, "capabilities": {},
            "clientInfo": {"name": "weighted-replay", "version": "1.0"}})["result"]
        need(ack["protocolVersion"] == VERSION and ack["serverInfo"]["name"] == "hepta-context-study",
             "initialization")
        self.rpc("ready", "notifications/initialized", {}, notify=True)
        rows = self.rpc("list", "tools/list", {})["result"]["tools"]
        self.names = {i["name"]: i for i in rows}
        need(len(self.names) == len(rows) == 8 and all(
            i["annotations"]["readOnlyHint"] is True and not i["inputSchema"]["additionalProperties"]
            and i["outputSchema"]["properties"]["hepta"]["const"] == HEAD for i in rows), "catalog")

    def call(self, label, tool, args, negative=None):
        name = tool if tool in self.names else PREFIX+tool
        need(name in self.names, f"missing {tool}")
        answer = self.rpc(label, "tools/call", {"name": name, "arguments": args})
        if negative == -32602:
            need(answer.get("error", {}).get("code") == negative, f"expected protocol refusal {label}")
            self.controls[label] = negative
            return None
        result = answer["result"]
        body = result["structuredContent"]
        need(result["content"] == [{"type": "text", "text": wire(body)}] and
             body["schema"] == "hia.read-only-agent-contract.v1" and body["hepta"] == HEAD and
             all(body[key] is False for key in ("executed", "published", "deployment_authority")) and
             result["isError"] is (negative is not None) and body["ok"] is (negative is None),
             f"{label} envelope or result mismatch {body.get('diagnostic', {}).get('code')}")
        if negative is not None:
            diag = body["diagnostic"]
            need(diag["code"] == negative and "result" not in body, f"{label} {diag['code']}")
            self.controls[label] = negative
            return diag
        need("diagnostic" not in body, f"{label} ambiguous output")
        return body["result"]


def workflow(c):
    c.start()
    catalog = c.call("discover", "catalog", {"opcode": "int.add.wrap"})
    ctx = c.call("scope", CONTEXT, {})
    native = catalog["profiles"]["native"]
    plans, proof = ctx["machine_plan_choices"], ctx["proof_contract"]
    need(native["opcode_declared"] and plans == native["machine_plan_choices"] and
         "int.add.wrap" in plans["restricted_leaf_whitelist"] and
         not ctx["machine_plan_submission"] and not ctx["proof_run"] and
         not ctx["official_syntax_extension"] and proof["all_statuses_require_scope"] and
         not any(proof[k] for k in ("global_safety_proved", "execution_authority_granted",
                                     "sample_tests_are_proofs", "unscoped_legacy_receipts_accepted")),
         "contract scope")
    case = ctx["example"]["arguments"]
    compact = case["source"]
    initial = catalog["mcp_example"]["arguments"]
    original = initial["source"]
    target = {k: initial[k] for k in ("backend", "target")}
    need(catalog["mcp_example"]["name"] == PREFIX+"inspect" and ctx["example"]["name"] == EXPAND
         and digest(original) == REFERENCE == ctx["example_expanded_sha256"]
         and digest(compact) == case["expected_source_sha256"] == WRAP
         and case["expected_core_sha256"] == CORE, "fixture pins")

    def change(text):
        return {**case, "source": text, "expected_source_sha256": digest(text)}

    expanded = c.call("expand", EXPAND, case)
    mapping = expanded["mapping"]
    need(expanded["core_checked"] and expanded["assembly"] == original and
         expanded["trial_sha256"] == ctx["trial_sha256"] and mapping["source_sha256"] == WRAP and
         mapping["expanded_sha256"] == REFERENCE and mapping["core_sha256"] == CORE and
         mapping["mapping_grants_admission"] is False, "roundtrip")
    plus, = [op for op in mapping["operators"] if op["symbol"] and take(compact, op["symbol"]) == "+"]
    path = plus["path"]
    instruction, = [pair for pair in mapping["pairs"] if pair["authored"]["path"] == path]
    need(initial["core_path"] == path and take(compact, instruction["authored"]) == "total = product + bias"
         and take(original, instruction["expanded"]) == "total:u64 = int.add.wrap(product,bias)", "path")
    inspected = c.call("map", "inspect", {**initial, "source": expanded["assembly"], "core_path": path})
    subject, loc = inspected["subject"], inspected["location"]
    obj = loc["object_location"]
    code, = obj["node"]["locations"]
    need(subject["source_sha256"] == obj["source_sha256"] == REFERENCE and
         subject["core_sha256"] == obj["core_sha256"] == CORE and
         subject["object_sha256"] == obj["object_sha256"] == OBJECT and
         loc["source_span"] == obj["node"]["source"] == instruction["expanded"] and
         obj["node"]["path"] == path and obj["machine_plan_sha256"] is None and
         obj["mapping_grants_admission"] is False and code["bytes_sha256"] == CHUNK and
         code["section_name"] == ".text" and
         0 <= code["section_offset_start"] < code["section_offset_end"] <= subject["text_bytes"] and
         0 <= code["object_file_offset_start"] < code["object_file_offset_end"] <= subject["object_bytes"] and
         code["section_offset_end"]-code["section_offset_start"] ==
         code["object_file_offset_end"]-code["object_file_offset_start"] == 24, "machine binding")
    c.call("no-plan-fields", "inspect", {**initial, "machine_plan": {"schema": plans["schemas"][-1]}}, -32602)
    c.call("no-profile-fields", CONTEXT, {"profile": "native"}, -32602)
    c.call("no-path-fields", EXPAND, {**case, "path": "module.hepta"}, -32602)
    c.call("missing-core", EXPAND, {k: v for k, v in case.items() if k != "expected_core_sha256"}, -32602)
    c.call("raw-sugar-is-not-ordinary", "inspect", {**target, "source": compact}, "E_ASSEMBLY")
    c.call("ordinary-is-not-trial", EXPAND, change(original), "E_WRAP_REQUIRED")
    c.call("forbid-implicit-precedence", EXPAND, change(compact.replace("+ bias", "+ bias * gain")), "E_WRAP_SYNTAX")
    c.call("stale-wrap", EXPAND, {**case, "source": compact+"\n"}, "E_AUTHORED_SOURCE")
    altered = compact.replace("product + bias", "product - bias")
    c.call("valid-but-different-core", EXPAND, change(altered), "E_CORE_BINDING")
    different = c.call("check-altered-core", "inspect", {**initial, "source": original.replace("int.add.", "int.sub.")})
    need(different["subject"]["core_sha256"] != CORE and different["subject"]["object_sha256"] != OBJECT,
         "changed semantics incorrectly bound")
    duplicate = (HERE.parent / "syntax-trial/duplicate.wrap").read_bytes().decode()
    need(digest(duplicate) == DUP, "duplicate fixture")
    dupe = c.call("duplicate-utf8-crlf", EXPAND, change(duplicate), "E_EXPANDED_ASSEMBLY")["authored"]
    need(dupe["code"] == "E_HIA_SSA" and dupe["line"] == 7 and dupe["related"][0]["line"] == 6
         and take(duplicate, dupe["span"]) == take(duplicate, dupe["related"][0]) == "product",
         "related location")

    typo = compact.replace("product + bias", "prdouct + bias")
    rejection = c.call("bad-use", EXPAND, change(typo), "E_EXPANDED_ASSEMBLY")
    bad = rejection["rejected_expansion"]
    detail = rejection["authored"]
    need(rejection["core_checked"] is False and digest(bad) == rejection["rejected_sha256"]
         and detail["source_sha256"] == digest(typo) and detail["span"]["path"] == path and
         take(typo, detail["span"]) == "total = prdouct + bias", "SSA refusal")
    failed = {**target, "source": bad}
    actual = c.call("confirm-rejection", "inspect", failed, "E_ASSEMBLY")
    need(actual["official"]["diagnostic"] == detail["official_expanded_diagnostic"], "diagnostic mismatch")
    repair = {**failed, "reference": original, "expected_core_sha256": CORE}
    c.call("no-reference", "repair", {**failed, "expected_core_sha256": CORE}, "E_NO_EXACT_REPAIR")
    c.call("wrong-core", "repair", {**repair, "expected_core_sha256": ZERO}, "E_REFERENCE")
    c.call("valid-already", "repair", {**repair, "source": original}, "E_ALREADY_VALID")
    offered = c.call("propose", "repair", repair)
    proposal = offered["proposal"]
    token, = [row for row in mapping["pairs"] if row["expanded"]["kind"] == "value_use" and
              row["expanded"]["path"].startswith(path+"/args/") and
              all(row["expanded"][k] == proposal[k] for k in ("byte_start", "byte_end"))]
    authored = token["authored"]
    need(proposal["expected_source_sha256"] == digest(bad) and proposal["reference_sha256"] == REFERENCE
         and proposal["expected_core_sha256"] == CORE and proposal["kind"] == "value_use"
         and proposal["candidate"] == subject and offered["candidate_location"] == loc
         and offered["original_accepted"] is False and offered["official"] == actual["official"]
         and take(typo, authored) == take(bad, token["expanded"]) == proposal["before"] == "prdouct"
         and take(compact, authored) == take(original, token["expanded"]) == proposal["after"] == "product",
         "proposal binding")
    # Position reuse here is safe only after proving the entire source differs by this exact swap.
    fixed = typo.encode()[:authored["byte_start"]]+proposal["after"].encode()+typo.encode()[authored["byte_end"]:]
    baseline = bad.encode()[:proposal["byte_start"]]+proposal["after"].encode()+bad.encode()[proposal["byte_end"]:]
    need(fixed == compact.encode() and baseline == original.encode(), "non-local edit")
    apply = {**repair, "proposal": proposal}
    forged = deepcopy(apply)
    forged["proposal"]["candidate"]["object_sha256"] = ZERO
    c.call("foreign-object", "apply", forged, "E_STALE_EDIT")
    c.call("stale-source", "apply", {**apply, "source": bad+"\n"}, "E_STALE_EDIT")
    changed = c.call("apply", "apply", apply)
    need(changed == {**offered, "candidate_source": original}, "proposal/apply mismatch")
    checked = c.call("expand-after-repair", EXPAND, change(fixed.decode()))
    need(checked == expanded and checked["assembly"] == changed["candidate_source"], "re-expansion")
    after = c.call("recheck", "inspect", {**initial, "source": changed["candidate_source"]})
    need(inspected == after, "candidate recheck")
    package = {**target, "source": changed["candidate_source"], "exports": ["weighted"]}
    prepared = c.call("package", "package", package)
    bundle = prepared["bundle"]
    checked = c.call("validate", "validate_package", {**package, "bundle": bundle})
    need(checked == prepared and checked["subject"] == subject and bundle["core_sha256"] == CORE
         and checked["interface_checked"] and checked["package_parsed"]
         and not checked["graph_linked"] and not checked["lock_generated"], "package recheck")
    tamper = deepcopy(bundle)
    tamper["manifest"]["modules"][0]["path"] = "different.hepta"
    c.call("renamed-module", "validate_package", {**package, "bundle": tamper}, "E_PACKAGE_CHANGED")
    return {"source": WRAP, "expanded": REFERENCE, "core": CORE, "object": OBJECT,
            "operator": plus, "instruction": instruction, "machine": code,
            "authored_edit": {"span": authored, "before": proposal["before"], "after": proposal["after"],
                              "expected_source_sha256": digest(typo), "result_sha256": digest(fixed.decode())},
            "interface_sha256": bundle["interface_sha256"], "proof_run": False,
            "executed": False, "published": False, "deployment_authority": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--checkout", type=Path, required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__, "use -I -S -B")
    signal.signal(signal.SIGALRM, timeout)
    client = Client(args.checkout)
    try:
        summary = workflow(client)
    finally:
        client.close()
    record = {"schema": "hia.context-replay.v1", "hepta": HEAD, "summary": summary,
              "negative": client.controls, "frames": client.frames}
    out = json.dumps(record, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True)
    need(str(HERE) not in out and str(args.checkout) not in out, "local path in evidence")
    print(out)


if __name__ == "__main__":
    main()
