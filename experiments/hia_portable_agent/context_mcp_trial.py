"""Two isolated SDK sessions for the opt-in HIA planner. All cost samples are synthetic."""
from __future__ import annotations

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


async def session():
    requests = []
    for name, expected in EXAMPLES.items():
        raw = (HERE/name).read_bytes()
        need(pin(raw) == expected, "example identity")
        requests.append(json.loads(raw))
    records, image = requests
    server = HERE/"context_stdio.py"
    with TemporaryDirectory() as cwd:
        params = StdioServerParameters(command=sys.executable, args=["-IB", str(server)],
                                       cwd=cwd, env={"PATH": ""})
        async with stdio_client(params) as streams, ClientSession(*streams) as sdk:
            info = await sdk.initialize()
            tools = (await sdk.list_tools()).tools
            need([t.name for t in tools] == [NAME] and tools[0].annotations.readOnlyHint,
                 "read-only planner only")
            rows = []

            async def call(args, ok, name=NAME):
                reply = await sdk.call_tool(name, args)
                data = reply.structuredContent
                need(bool(reply.isError) != ok, "expected success" if ok else "expected refusal")
                if ok:
                    need(data["status"] == "candidates" and not data["execution_authorized"] and
                         not data["replacement_enabled"] and data["fallback"] == "original", "authority")
                    need(data["adapter_sha256"] == pin(server.read_bytes()) and
                         all(pin((ROOT/path).read_bytes()) == value for path, value in data["sources"].items()),
                         "server source identities")
                    need(json.loads(reply.content[0].text) == data, "structured result")
                elif data is not None:
                    need(data["status"] == "retain" and not data["execution_authorized"] and
                         data["candidates"] == [], "no proposal after refusal")
                rows.append([name, digest(args), ok, digest(data) if data else None])
                return data

            initial = await call(dict(request=records), True)
            need(initial["plan"] == "a-b+c-d+e-f" and len(initial["candidates"]) == 5 and
                 initial["timing_provenance"]["origin"] == "none", "inventory")
            images = await call(dict(request=image), True)
            need(images["plan"] == "sad" and len(images["candidates"]) == 2, "images")
            chosen, = [c for c in initial["candidates"] if c["name"] == "avx2"]
            evidence = dict(timing_key=chosen["timing_key"], pairs_ns=[[1000, 500]]*16,
                            setup_ns=1000, lookup_ns=50)
            timing = dict(origin="synthetic", run_id="fixture-only", clock="synthetic",
                          evidence_sha256=digest(evidence), evidence=evidence)
            simulated = await call(dict(request=records, timing=timing), True)
            provenance = simulated["timing_provenance"]
            need(provenance["origin"] == "synthetic" and not provenance["measured_by_server"] and
                 not provenance["measurements_verified"] and not provenance["report_verified"] and
                 provenance["submission_sha256"] == digest(timing) and
                 simulated["cost"]["suggestion"] == "original" and
                 simulated["cost"]["simulation"] == "avx2", "simulation only")
            for edit in (dict(evidence_sha256="0"*64), dict(report_sha256="0"*64),
                         dict(origin="caller_measured", clock="perf_counter_ns"),
                         dict(clock="monotonic_ns")):
                await call(dict(request=records, timing={**timing, **edit}), False)
            changed = dict(records, workload=dict(records["workload"], cpu="other-cpu"))
            await call(dict(request=changed, timing=timing), False)
            changed = dict(records, contract=dict(records["contract"], final_only=False))
            await call(dict(request=changed), False)
            changed = dict(image, target=dict(image["target"], usable_features=["avx2"]))
            await call(dict(request=changed), False)
            await call(dict(request=records, unknown=True), False)
            await call({}, False, "hia_context_build")
            need(await call(dict(request=records), True) == initial, "repeatability")
            need(not list(Path(cwd).iterdir()), "workspace changes")
            return dict(protocol=info.protocolVersion, methods=[t.name for t in tools],
                        adapter=initial["adapter_sha256"], requests=len(rows),
                        accepted=sum(row[2] for row in rows), refused=sum(not row[2] for row in rows),
                        timing="synthetic only", candidate_execution=False, transcript_sha256=digest(rows))


async def main():
    first, second = await session(), await session()
    need(first == second, "independent SDK sessions")
    print(json.dumps(dict(schema="hepta.hia.context-mcp-trial.v1", sdk=version("mcp"), sessions=2,
                          trial=first), sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    asyncio.run(main())
