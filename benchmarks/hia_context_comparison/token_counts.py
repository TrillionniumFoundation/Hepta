"""Count ordinary tokens per file in canonical v1 and compact v2, offline."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def main(args):
    root = args.root.resolve(strict=True)
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(root)]
    from short_view import WORD, shorten
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    import tiktoken
    require(sys.flags.isolated and sys.dont_write_bytecode, "use isolated Python")

    def git(*words):
        return subprocess.check_output(["git", "-C", root, *words])

    def clean():
        require(git("rev-parse", "HEAD").decode().strip() == WORD and not git("status", "--porcelain"),
                "pinned source checkout required")

    clean()
    cache = Path(os.environ["TIKTOKEN_CACHE_DIR"]).resolve(strict=True)
    ranks = sorted(digest(p.read_bytes()) for p in cache.iterdir() if p.is_file())
    require(len(ranks) == 2, "prime a dedicated cache with the two encoding files before replay")
    models = {k: tiktoken.get_encoding(k) for k in ("o200k_base", "cl100k_base")}
    require(ranks == sorted(digest(p.read_bytes()) for p in cache.iterdir() if p.is_file()),
            "encoding cache changed")
    entries, corpus = [], []
    for path in sorted(git("ls-files", "-z", "*.hepta").decode().rstrip("\0").split("\0")):
        raw = (root / path).read_bytes()
        if not raw.lstrip().startswith(b"hia-asm.v1"):
            continue
        original = assemble_program(raw)
        v1 = render_assembly(original)
        shortened, _ = shorten(v1)
        require(assemble_program(shortened).canonical_bytes == original.canonical_bytes, path)
        v2 = shortened.decode("utf-8")
        corpus.append([path, digest(raw), digest(shortened), original.sha256])
        entries.append([[len(model.encode_ordinary(text)) for text in (v1, v2)]
                        for model in models.values()])
        if len(entries) % 50 == 0:
            print(len(entries), flush=True)
    require(len(entries) == 338, "assembly population")
    clean()
    summary = {}
    for idx, name in enumerate(models):
        pairs = [e[idx] for e in entries]
        original, shorter = map(sum, zip(*pairs))
        summary[name] = {"v1": original, "v2": shorter, "reduction": (original - shorter) / original,
                         "fewer": sum(a > b for a, b in pairs), "equal": sum(a == b for a, b in pairs),
                         "more": sum(a < b for a, b in pairs),
                         "median_file_reduction": median((a - b) / a for a, b in pairs)}
    doc = {"driver_sha256": digest(Path(__file__).read_bytes()), "hepta": WORD, "files": len(entries),
           "encodings": list(models), "tiktoken": tiktoken.__version__, "rank_files_sha256": ranks,
           "population_sha256": digest(json.dumps(corpus, separators=(",", ":")).encode()),
           "order": "sorted paths in short-view.json", "counts": entries, "totals": summary,
           "model_inference": False, "chat_template": False}
    with args.output.open("x") as stream:
        json.dump(doc, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")
    print(summary, digest(args.output.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    main(parser.parse_args())
