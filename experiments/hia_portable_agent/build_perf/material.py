"""Supply explicit HIA-batch entry points on top of pinned complete bootstrap source."""
import argparse
import hashlib
from pathlib import Path

FILES = {
    "full": ("d905493762243253d28c1d6222875a9a3a92cf60bddfbb151b7078f89941e7c2", "full_profile"),
    "shape": ("cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6", "translate"),
}
BACKENDS = {
    "full": "98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905",
    "shape": "6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b",
}
REPEAT = "75cafe5efb78dd411b09ec52d17e872ba565bc15c82713097d41667755918638"
HERE = Path(__file__).resolve().parent


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def need(condition, problem):
    if not condition:
        raise ValueError(problem)


def material(key, path):
    template, target = FILES[key]
    raw = path.read_bytes()
    common = (HERE/"repeat.hia.inc").read_bytes()
    need(digest(raw) == template and digest(common) == REPEAT, "source identities")
    header, body = raw.split(b"\n", 1)
    before = b'  result:u32 = call(source,o3,w3) {"function":"g0"}\n'
    after = before.replace(b'"g0"', b'"agent_stage"')
    need(body.count(before) == 1 and b'fn agent_' not in body, "unique machine handoff")
    need(common.count(b'"agent_target"') == 2, "ordinary and staged entry")
    wired = common.replace(b'"agent_target"', b'"'+target.encode()+b'"')
    return header + b"\n" + wired + body.replace(before, after)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=FILES)
    parser.add_argument("source", type=Path)
    parser.add_argument("product", type=Path)
    options = parser.parse_args()
    image = material(options.profile, options.source)
    with options.product.open("xb") as stream:
        stream.write(image)
    print(digest(image), options.product)
