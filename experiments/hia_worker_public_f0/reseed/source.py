"""Link checked HIA functions from two fixed sources without recompiling their authors."""
from hashlib import sha256
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def digest(raw):
    return sha256(raw).hexdigest()


def require(test, why):
    if not test:
        raise ValueError(why)


def combine(root):
    def read(name, pin):
        raw = (root / "examples/hia_bootstrap" / (name + ".hepta")).read_bytes()
        require(digest(raw) == pin, "changed dependency " + name)
        return raw.decode("ascii")

    sha = read("sha256", "93e97ac37f91fea4e0fa927f1af3b197bff31fb5f8edd2bfd4e70566fdc23c80")
    cli = read("core_json_cli_packer", "d3c922f86fdfa4cdf80e7ce1c7e8aaef22abb4a25c7a6463493a4661237a012d")

    def renumber(functions, offset):
        return re.sub(r"\bf([0-9]+)\b", lambda m: "f" + str(int(m[1]) + offset), functions)

    # Only the existing header emitter and its two stores. No general frame handler.
    header = cli[cli.index("  v131:u64 = "):cli.index("  jump b15(")]
    stores = cli[cli.index("fn f2("):]
    args = "v123:mutbuf,v125:u64,v127:u64,v128:u64"
    src = (HERE / "reseed.hepta").read_text(encoding="ascii").split("fn f1(", 1)[0]
    src += renumber(sha.split("\n", 1)[1], 1)
    src += f"fn f6({args}) -> (u64) effects(read,write,trap) entry(b0)\nblock b0({args})\n"
    src += renumber(header + "  ret(v131)\nend\n" + stores, 5)
    return src.encode("ascii")


def json_filter(raw):
    require(digest(raw) in {"a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092",
                            "326431ee0a9ab279ff95a4ac811d3e41e274bcfb8a55da85dd6e5afae94c171a"},
            "not a fixed JSON helper")
    prefix = (HERE / "json-limits.hepta.inc").read_text(encoding="ascii")
    body = raw.decode("ascii").split("\n", 1)[1]
    return (prefix + re.sub(r"\bf([0-9]+)\b", lambda m: "f" + str(int(m[1]) + 1), body)).encode("ascii")
