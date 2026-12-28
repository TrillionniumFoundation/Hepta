"""Source-only composition for an exact ten-program, object-only HIA pipeline."""
from hashlib import sha256
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
APPROVED = {
    "selfhost": "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35",
    "assembly_core_frontend": "645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e",
    "core_admission": "24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3",
    "core_json_frontend": "10c996531630399d1c635c83bdbcd2fe684c68b23c62d5acd5ab60bb28d1fd65",
    "core_json_cli_packer": "d3c922f86fdfa4cdf80e7ce1c7e8aaef22abb4a25c7a6463493a4661237a012d",
    "core_workspace_pipeline_packer": "7fc8a52b1ad856871306fb393587552fcd6768e1506029426604237995e006b2",
    "sha256": "93e97ac37f91fea4e0fa927f1af3b197bff31fb5f8edd2bfd4e70566fdc23c80",
    "core_admission_cli_packer": "ba385bd1beb49c9067a39ab4bd24c247f387ea743d6658a35c676ff81c6cf747",
    "json_decode": "326431ee0a9ab279ff95a4ac811d3e41e274bcfb8a55da85dd6e5afae94c171a",
    "json_canonical": "a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092",
}


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def subjects(root):
    directory = root / "examples/hia_bootstrap"
    files = {name: (directory / (name + ".hepta")).read_bytes() for name in APPROVED}
    require({k: digest(v) for k, v in files.items()} == APPROVED, "changed support program")
    return files


def source(files):
    """Use only the existing HIA digest and parser bodies. Preserve the original checkout."""
    def functions(name, delta):
        body = files[name].decode("ascii").split("\n", 1)[1]
        return re.sub(r"\bf([0-9]+)\b", lambda m: "f" + str(int(m[1]) + delta), body)
    require({k: digest(v) for k, v in files.items()} == APPROVED, "unknown source")
    parser = functions("assembly_core_frontend", 6)
    # The only changed behavior after the guard is the explicitly chosen object tag.
    # Slot f35 is the original bounded literal emitter f29, with IDs shifted by six.
    old = '  v272:u64 = call(v250,v251,v252,v258,v254) {"function":"f25"}'
    product = (HERE / "object-tag.hepta.inc").read_text(encoding="ascii").rstrip()
    size = "  v287:u64 = int.sub.wrap(v286,v258)"
    header = parser[parser.index("fn f8("):parser.index("fn f9(")]
    require(header.count(old) == header.count(size) == 1, "assembly header changed")
    updated = header.replace(old, product).replace(size, '  v287:u64 = const() {"value":45}')
    return ((HERE / "closed-entry.hepta.inc").read_text(encoding="ascii") + functions("sha256", 1)
            + parser.replace(header, updated) + (HERE / "match.hepta.inc").read_text(encoding="ascii")).encode("ascii")


def rebuilder(files):
    sha = files["sha256"]
    require(digest(sha) == APPROVED["sha256"], "fixed HIA digest required")
    functions = re.sub(r"\bf([0-9]+)\b", lambda m: "f" + str(int(m[1]) + 1), sha.decode("ascii").split("\n", 1)[1])
    return ((HERE / "rebuild-entry.hepta.inc").read_text(encoding="ascii") + functions
            + (HERE / "match.hepta.inc").read_text(encoding="ascii").replace("fn f44(", "fn f6(")).encode("ascii")
