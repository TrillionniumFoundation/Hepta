"""Compare separately admitted historical MCP products. No jobs are dispatched here."""
from hashlib import sha256
from pathlib import Path
import json


def read(name, expected):
    raw = (Path(__file__).parent / "modular" / name).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(name)
    return json.loads(raw)


def main():
    first = read("admission3.json", "c6a9dbd6703697f11169a2377ebaf6b5222c5f20b63bab87925390062ac4c5fe")
    pin = "ae2f1523d0780aaaff195fa7767396836e5b55a03038fe6aefb1303a272a7c0d"
    second = read("admission6.json", pin)
    discovery = read("discovery6.json", "dffdbb149de9e615586ff149b4413e4b64c35f54373eebbd4db00eb9c71f6b97")
    for data, target in ((first, "3c734c34ab7e6c222dda95ea4b7b405d59f0fdff"),
                         (second, "8ebc0db8fc1f89b524b6f070c88f0a3582bbd04e")):
        if (data["hepta"] != target or data["roles"] != 64 or not data["all_62_complete_sources_admitted"]
                or data["target_services_executed"] or data["whole_product_native_complete"]):
            raise ValueError("admission")
    if (first["products"] != second["products"] or discovery["hepta"] != second["hepta"]
            or discovery["package_admission_sha256"] != pin
            or discovery["service_sha256"] != second["products"]["service"]["sha256"]):
        raise ValueError("MCP identity")
    cases = {case["test"]: case for case in discovery["cases"]}
    if (cases["reject-wrong-config-pin"]["exit"] != 65
            or cases["first"]["discovery_sha256"] != cases["restart"]["discovery_sha256"]
            or cases["first"]["matching_hia_schemas"] != 12
            or len(cases["first"]["tools"]) != 15
            or len([k for k in cases["first"]["tools"] if k.startswith("hia_")]) != 12
            or any(x["external_connections"] for x in cases.values())
            or discovery["hia_refusal_calls"] != 12 or discovery["local_tool_calls"] != 6
            or discovery["valid_hia_tool_calls"] or discovery["production_activated"]
            or discovery["jobs_dispatched"] or discovery["ssh_exercised"]):
        raise ValueError("MCP scope")
    print("Three historical products agree. 12 HIA and 3 local tools discovered. 0 remote dispatches.")


if __name__ == "__main__":
    main()
