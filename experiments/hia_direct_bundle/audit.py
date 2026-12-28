"""Bind standalone packaging transcripts to independently owned direct builds."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
DIRECT = HERE.parent/"hia_wide_direct"
PINS = {
    "boundaries.sh": "d8ac2acf6315d62cf2c41ae6f346e8f31d2aa57c38eed5db0576d5c39a73fe38",
    "controls.log": "4d8037c7a71e7b0a686ef7f93db5af95adc5572e5b7c78ae5000607da37be390",
    "build.sh": "2bfe425ceabb9c359d6abcf973e1f61a4777d246d172b8a54cfca07cfb5f1eed",
    "author.py": "29ed41ded7b55e60b48e9789b64ca0daf24c3d5201fd80e5fbe525b75c8945a3",
    "built.sha256": "6d3d6edb0f0e9e9a250b893565b2242bf0e31e1cd74d93eabc601fcb2b5e08ae",
    "inputs.sha256": "713fa7b09017d3fe2b4426b206bc8076de990ce1615f1cb67932f7b3453da99a",
    "originals.sha256": "767cdec8a49a12fb763539e2bd587b93ce6314f6637fc41bd183c039510b6c93",
    "sources.sha256": "585f01b6f6d89fe081837eedf5dbf89db0da2062ff1a069cf38e5b3cbe26b273",
    "groups.list": "83522589214b2cdf6f40cddd35e08ba6334528606b0831f3ccb4402fe1caeb75",
    "first.log": "1586cb69677c533e59f11fd1e63ed187fcbef3eeff974d57233e60ca0dc8f195",
    "second.log": "2098e3db32f6048f774366f3a6befe06c4e8e28bc649a9fbdbd55eaaaa345f75",
    "../hia_wide_direct/lineage.json": "57e7393d379c8c3536f9004fed24bf17a86cb69758dbd6ddc7af95333b858ac6",
    "../hia_wide_direct/package.json": "bdb1ed8b5c4cadd150f18b0042a92d84febd65f144c649a6ef831f68f078129b",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def files(name):
    return {file:sha for sha, file in (x.split() for x in (HERE/name).read_text().splitlines())}


def audit():
    for name, pin in (PINS | files("sources.sha256")).items():
        require(sha256((HERE/name).read_bytes()).hexdigest() == pin, name)
    lineage = json.loads((DIRECT/"lineage.json").read_bytes())
    products = json.loads((DIRECT/"package.json").read_bytes())["products"]
    bodies = {Path(path).stem+".raw":pin for path,pin in lineage["bodies"].items()}
    require(len(bodies) == 62 and len(lineage["roles"]) == 64, "source roster")
    original = files("originals.sha256")
    require(len(files("inputs.sha256")) == 8 and len(original) == 3 and len(files("built.sha256")) == 10,
            "transport coverage")
    def raw(group, role):
        source = lineage["roles"].get(group+":"+role)
        return Path(source).stem+".raw" if source else role+".elf"
    lines = []
    expected = []
    all_inputs = set()
    for group, calls in (("bridge",4), ("audit",27), ("service",4)):
        observed = products[group]
        packer = raw(group, "packer")
        require(original[packer] == bodies[packer] == observed["packer"]
                and len(observed["cases"]) == calls, "packer " + group)
        parts = [raw(group, role) for role in observed["roles"]]
        all_inputs.update(x for x in [packer]+parts if x.endswith(".raw"))
        lines.append(" ".join([group, packer, observed["packet"], observed["product"], *parts]))
        expected += [observed["packet"]+"  "+group+".packet", observed["product"]+"  "+group+".elf"]
    require(all_inputs == set(bodies) and lines == (HERE/"groups.list").read_text().splitlines(), "ordered inputs")
    for name in ("first.log", "second.log"):
        log = (HERE/name).read_text().splitlines()
        require([x for x in log if re.fullmatch(r"[0-9a-f]{64}  [a-z]+\.(packet|elf)", x)] == expected, name)
        require(log.count("HIA_NATIVE_BUNDLE_PASS 35 application calls, 32 packer refusals, 3 exact products") == 1,
                "missing packaging status")
    require("HIA_FRAME_CONTROLS_PASS 4 exact outputs and 127 refusals" in (HERE/"controls.log").read_text(),
            "boundary coverage")
    replay = (HERE/"second.log").read_text()
    for stage in ("swap", "observation"):
        require(sha256((DIRECT/(stage+".json")).read_bytes()).hexdigest() in replay, stage)
    require("HIA_DIRECT_NATIVE_PASS 62 flat images, 62 ELF objects, 3 metered sources" in replay, "bootstrap")
    print("Verified two HIA packaging runs, 62 images each, three exact ELF files and private release replay.")


if __name__ == "__main__":
    audit()
