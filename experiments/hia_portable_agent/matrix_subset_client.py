"""Limited serial MCP client, revision 2025-11-25. Only two local read-only servers."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace as View

HERE = Path(__file__).resolve().parent
VERSION = "2025-11-25"
PEERS = {
    "sdk": ("matrix_offer_stdio.py", "54b384555114083ba2110fb72d7e111bd5c3bbed"),
    "subset": ("matrix_offer_subset.py", "2a5515258b2f626ef2b795332a25d274c715d08e"),
}


def need(check, label):
    if not check:
        raise ValueError(label)


def peer(kind):
    name, oid = PEERS[kind]
    file = HERE/name
    data = file.read_bytes()
    need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == oid, "server identity")
    return file, sha256(data).hexdigest()


class Client:
    def __init__(self, process):
        self.process = process
        self.number = 0
        self.ready = False

    async def send(self, message):
        raw = json.dumps(message, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")
        self.process.stdin.write(raw+b"\n")
        await self.process.stdin.drain()

    async def invoke(self, method, params):
        need(self.ready or method == "initialize", "initialize first")
        self.number += 1
        key = self.number
        await self.send(dict(jsonrpc="2.0", id=key, method=method, params=params))
        async with asyncio.timeout(30):
            while True:
                raw = await self.process.stdout.readline()
                need(raw.endswith(b"\n"), "unexpected EOF")
                message = json.loads(raw.decode("utf-8"))
                need(message["jsonrpc"] == "2.0", "JSON-RPC revision")
                if message.get("method") == "ping" and "id" in message:
                    await self.send(dict(jsonrpc="2.0", id=message["id"], result={}))
                    continue
                if message.get("method") == "notifications/message" and "id" not in message:
                    continue
                need(type(message["id"]) is int and message["id"] == key and "error" not in message
                     and isinstance(message.get("result"), dict), "expected a correlated result")
                return message["result"]

    async def initialize(self):
        need(not self.ready, "single initialization")
        result = await self.invoke("initialize", dict(protocolVersion=VERSION, capabilities={},
            clientInfo=dict(name="hia-matrix-client-subset", version="1.0.0")))
        need(result["protocolVersion"] == VERSION and "tools" in result["capabilities"], "MCP revision")
        await self.send(dict(jsonrpc="2.0", method="notifications/initialized"))
        self.ready = True
        return View(protocolVersion=VERSION)

    async def list_tools(self):
        obj = await self.invoke("tools/list", {})
        need(obj.get("nextCursor") is None, "expected a single tool page")
        return View(tools=[View(name=t["name"], description=t["description"], inputSchema=t["inputSchema"],
                                annotations=View(**t["annotations"])) for t in obj["tools"]])

    async def call_tool(self, name, arguments):
        data = await self.invoke("tools/call", dict(name=name, arguments=arguments))
        contents = data["content"]
        need(type(data.get("isError", False)) is bool and all(x["type"] == "text" for x in contents),
             "text-only response")
        return View(content=[View(text=x["text"]) for x in contents], isError=data.get("isError", False),
                    structuredContent=data.get("structuredContent"))


@asynccontextmanager
async def session(kind, cwd):
    path, _ = peer(kind)
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-IB", str(path), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        cwd=cwd, env={"PATH": ""}, limit=1 << 17)
    try:
        yield Client(process)
    finally:
        process.stdin.close()
        try:
            status = await asyncio.wait_for(process.wait(), timeout=15)
        except TimeoutError:
            process.kill()
            await process.wait()
            raise
        need(status == 0, "stdio child exit")
