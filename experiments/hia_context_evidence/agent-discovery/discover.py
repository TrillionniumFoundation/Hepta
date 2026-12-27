from hashlib import sha256
import json
from wire_client import require


def discover(client, runtime):
    info = client.discover()
    manifest = client.manifest
    catalog = client.resource("tool_catalog")
    # The local Runtime schema is used only after the live Worker has supplied its own.
    require(sha256((runtime/"src/mcp/hia_tool_catalog.json").read_bytes()).hexdigest() ==
            manifest["resources"]["tool_catalog"]["sha256"] == info["catalog_sha256"],
            "Worker and Runtime catalogs differ")
    client.schemas = {item["name"]: item for item in catalog["tools"]}
    for name in ("examples","verification_examples","plan_schema","assembly_grammar","core_language"):
        client.resource(name)
    sample = client.resources["examples"]
    language = client.call("hia_describe",{"section":"language", "language_schema":sample["core"]["schema"]})
    opcodes, = [x for x in language["language_catalogs"] if x["id"]==sample["core"]["schema"]]
    ref, = [r for r in language["resources"] if r["sha256"]==opcodes["sha256"]]
    client.resources["opcodes"] = json.loads(client.read(ref))
    client.resource("machine_plan_guide")
    client.resource("objective_schema")
    return info
