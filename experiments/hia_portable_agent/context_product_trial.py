"""Discover, plan, emit and independently check each advertised sample over stdio."""
from base64 import b64decode
from copy import deepcopy
import asyncio
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = "hia_context_plan"
EXAMPLES = {"context-records.json": "d5b2a46695ca30647fcd72acfe1c51b5ca8bf8e34e35bf1154605d73dd5f70b6", "context-images.json": "93f047459f3a192aa5c618499af62af5caf7ad7eb40db55b0421e3f97d8b41ab"}


def need(ok, label):
    if not ok:
        raise ValueError(label)


def pin(data):
    return sha256(data).hexdigest()


def digest(obj):
    return pin(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii"))



TOOLS = ["hia_context_guide", NAME, "hia_context_build", "hia_context_check"]
X = "f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a"
FRAMES = "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db"


async def session(compiler, identity):
    need(pin(compiler.read_bytes()) == identity, "compiler identity")
    server = HERE/"context_product_stdio.py"
    with TemporaryDirectory() as cwd:
        params = StdioServerParameters(command=sys.executable,
                  args=["-IB", str(server), "--compiler", str(compiler)], cwd=cwd, env={"PATH": ""})
        async with stdio_client(params) as streams, ClientSession(*streams) as sdk:
            info = await sdk.initialize()
            tools = (await sdk.list_tools()).tools
            need([t.name for t in tools] == TOOLS, "tool discovery")
            need([t.annotations.readOnlyHint for t in tools] == [True, True, False, False], "tool effects")
            rows, products = [], []

            async def call(index, args, status):
                name = TOOLS[index] if index < len(TOOLS) else "hia_context_run"
                reply = await sdk.call_tool(name, args)
                data = reply.structuredContent
                need(bool(reply.isError) == (status == "retain"), "unexpected result for " + name + " " +
                     str(len(rows)) + " " + str(reply.content[0].text)[:170])
                if status != "retain" or data is not None:
                    need(data["status"] == status and data["fallback"] == "original" and
                         not data["execution_authorized"] and not data["replacement_enabled"] and
                         not data["product_executed"], "authority")
                    need(data["service_sha256"] == pin(server.read_bytes()) and
                         data["actual_compiler"] == identity and all(pin((HERE/k).read_bytes()) == h
                         for k, h in data["dependencies"].items()), "service identities")
                    need(json.loads(reply.content[0].text) == data, "result agreement")
                if status == "retain":
                    need(not data or ("product" not in data and not data["candidates"]), "refusal")
                rows.append([name, digest(args), status, digest(data) if data else None])
                return data

            tutorial = await call(0, {}, "guide")
            need({a["name"]: a["sha256"] for a in tutorial["examples"]} == EXAMPLES, "examples")
            for example in tutorial["examples"]:
                req = example["request"]
                raw = (HERE/example["name"]).read_bytes()
                need(pin(raw) == example["sha256"] and req == json.loads(raw), "discovery bytes")
                proposal = await call(1, {"request": req}, "candidates")
                for candidate in proposal["candidates"]:
                    selection = dict(request=req, proof_key=candidate["proof_key"],
                                     timing_key=candidate["timing_key"])
                    first = await call(2, selection, "built")
                    product = first["product"]
                    receipt = product["receipt"]
                    need(first["product_sha256"] == digest(product) and
                         first["receipt_sha256"] == digest(receipt), "product digests")
                    need(receipt["request_sha256"] == digest(req) and receipt["compiler"] == identity and
                         receipt["reference"] == candidate["reference"] and
                         receipt["proof_key"] == candidate["proof_key"] and
                         receipt["timing_key"] == candidate["timing_key"] and
                         receipt["plan"] == candidate["name"] and not receipt["execution_authorized"] and
                         not receipt["replacement_enabled"], "receipt")
                    for key in ("object", "image"):
                        data = b64decode(product[key+"_b64"], validate=True)
                        need(len(data) == receipt[key+"_bytes"] and
                             pin(data) == candidate["reference"][key+"_sha256"], "client byte check")
                    verified = await call(3, dict(selection, product=product), "matched")
                    need(verified["product_sha256"] == first["product_sha256"] and
                         verified["receipt_sha256"] == first["receipt_sha256"], "comparison")
                    products.append(digest(dict(product, receipt={k: v for k, v in receipt.items()
                                                                  if k != "compiler"})))
                for key in ("proof_key", "timing_key"):
                    await call(2, {**selection, key: "0"*64}, "retain")
                changed = deepcopy(selection)
                changed["request"]["workload"]["calls"] += 1
                await call(2, changed, "retain")
                await call(3, dict(changed, product=product), "retain")
                for key in ("object_b64", "image_b64", "receipt"):
                    edited = deepcopy(product)
                    if key == "receipt":
                        edited[key]["object_bytes"] += 1
                    else:
                        edited[key] = edited[key][4:]
                    await call(3, dict(selection, product=edited), "retain")
                await call(2, dict(selection, compiler="alternative"), "retain")
                need(await call(2, selection, "built") == first, "repeat after refusal")
            await call(4, {}, "retain")
            need(len(products) == len(set(products)) == 7, "sample coverage")
            need(not list(Path(cwd).iterdir()), "session working directory")
            return dict(protocol=info.protocolVersion, compiler=identity, methods=TOOLS,
                        service=pin(server.read_bytes()), requests=len(rows), products=len(products),
                        accepted=sum(r[2] != "retain" for r in rows), refused=sum(r[2] == "retain" for r in rows),
                        cross_compiler_index=digest(products), transcript_sha256=digest(rows))


async def main():
    need(len(sys.argv) == 3, "usage: context_product_trial.py X FRAMES")
    runs = []
    for source, expected in zip(sys.argv[1:], (X, FRAMES), strict=True):
        compiler = Path(source).resolve(strict=True)
        first = await session(compiler, expected)
        need(await session(compiler, expected) == first, "cold restart")
        runs.append(first)
    need(runs[0]["cross_compiler_index"] == runs[1]["cross_compiler_index"], "compiler agreement")
    print(json.dumps(dict(schema="hepta.hia.context-product-mcp-trial.v1", sdk=version("mcp"),
                           sessions_per_compiler=2, runs=runs, driver=pin(Path(__file__).read_bytes()),
                           candidate_execution=False, deployed=False), sort_keys=True, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
