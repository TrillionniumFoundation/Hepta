"""Verify the original and repeated workspace inventories and the lossless timing records."""
import base64
from hashlib import sha256
import json
import lzma
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "hia_records_flow"
ORIGINAL_BUILD = "38dbb65764793849bc1f855ee0a66d30f6cad9027cfbd6ae2b22e4fdecc343b3"
ORIGINAL_FLOW = "097e14fc9400ee45e3ad9e4cb61263560d4a152574d3cc2eddf69f3425a85512"
BUILD = "6abf9e8576c83d71468b88d9f452b45a8b8746f174a63eab5bb56f0f55cffa6b"
FLOW = "340cfc7f6bc02cd9944cce7a7462f3ff05db9ef9a54a12dc128a4c09fa19abdd"
SUMMARY = "2da61a4558904f676378be1a9f488c63c562d648a616c54d7f3d8b55a8f641a4"
NATIVE = {"rust", "cpp", "plan_rust", "plan_cpp"}


def require(test, why):
    if not test:
        raise ValueError(why)


def load(path, pin):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == pin, path.name)
    return json.loads(raw)


def without(doc, *ignored):
    return {k: v for k, v in doc.items() if k not in ignored}


def check_build(old, new):
    require(without(old, "images", "versions", "code") == without(new, "images", "versions", "code"),
            "different source or settings")
    require(set(old["images"]) == set(new["images"]), "tool names")
    require(without(old["images"], *NATIVE) == without(new["images"], *NATIVE), "changed HIA executable")
    require(set(new["versions"]) == {"cpp", "rust"} and all(new["versions"].values()), "native versions")


def check_flow(old, new):
    variable = ("blocks", "build", "cpu", "siblings")
    require(without(old, *variable) == without(new, *variable), "changed controls, workspaces or requests")
    for index in (0, 1):
        a, b = old["blocks"][index], new["blocks"][index]
        require(a["sha256"] != b["sha256"] and a["start"] != b["start"], "same observations")


def unpack(path, pin):
    compressed = base64.b64decode(b"".join(path.read_bytes().splitlines()), validate=True)
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=96 << 20)
    raw = decoder.decompress(compressed, max_length=4 << 20)
    require(decoder.eof and not decoder.unused_data and sha256(raw).hexdigest() == pin, "timing stream")
    return raw


def main():
    check_build(load(ORIGINAL/"build.json", ORIGINAL_BUILD), load(HERE/"build.json", BUILD))
    flow = load(HERE/"flow.json", FLOW)
    check_flow(load(ORIGINAL/"flow.json", ORIGINAL_FLOW), flow)
    with TemporaryDirectory() as d:
        dest = Path(d)
        runpy.run_path(str(HERE/"prepare.py"))["prepare"](dest/"private")
        analyzer = runpy.run_path(str(dest/"private/analyze_flow.py"))
        (dest/"flow.json").write_bytes((HERE/"flow.json").read_bytes())
        for index, block in enumerate(flow["blocks"]):
            raw = unpack(HERE/f"flow-{index}.csv.xz.b64", block["sha256"])
            (dest/f"flow-{index}.csv").write_bytes(raw)
        summary = analyzer["analyze"](dest, HERE/"build.json", HERE.parent)
        require(summary == load(HERE/"summary.json", SUMMARY), "summary")
        pooled = summary["pooled"]
        require((pooled["commands"], pooled["workspaces"]) == (66240, 8928), "number of jobs")
        for other in ("stock", "rust", "cpp"):
            row = pooled["paired"]["fused/" + other]
            print("fused/" + other, row["ratio"], row["wins"], "wins in", row["passes"], "passes")
        print("PASS 66,240 invocations and 8,928 workspace builds")


if __name__ == "__main__":
    main()
