"""Optional fixed fixture preparation using the earlier VM-only HIA reader."""
import argparse
from hashlib import sha256
import lzma
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def need(ok, message):
    if not ok:
        raise ValueError(message)


def checked(path, expected):
    need(path.resolve(strict=True) == path and path.is_file(), "fixture file")
    data = path.read_bytes()
    need(sha256(data).hexdigest() == expected, "fixture identity: " + path.name)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hepta", type=Path, default=HERE.parents[1])
    parser.add_argument("--evidence", type=Path, default=HERE.parent / "hia_context_evidence")
    parser.add_argument("--overlap", type=Path, default=HERE.parent / "hia_overlap")
    parser.add_argument("--output", type=Path, required=True, help="new fixture directory")
    args = parser.parse_args()
    root = args.hepta.resolve(strict=True)
    evidence = args.evidence.resolve(strict=True)
    review = args.overlap.resolve(strict=True)
    folder = evidence / "native-module-composition"
    reader = evidence / "native-module-facts"
    sys.path.insert(0, str(review))
    import overlap

    need(Path(overlap.__file__).resolve() == review / "overlap.py", "policy import")
    core, policy = overlap.policy(root)

    # Undo the two old archive envelopes using three fixed byte ranges.
    # No JSON decoder, record scanner or new shard offsets are involved.
    a, b = [lzma.decompress(checked(folder / name, overlap.FIXTURES[name]), memlimit=32 << 20)
            for name in ("page-1.json.xz", "page-2.json.xz")]
    raw = a[:1722239] + b[14:1683453] + a[-58:]
    need(len(raw) == 3405736 and overlap.digest(raw) == overlap.SOURCE, "full_handoff identity")
    checked(reader / "driver.py", "9a38e68edecd6ae54a9a40084ca2946b6cdb4b9bbcbc2f93531e857621000181")
    code = checked(reader / "facts.hepta",
                   "c9a37877920e5e90537d7786f1a4ffd65d4723d76b56d43ae898d75b3a023322")
    sys.path.insert(0, str(reader))
    import driver
    from hepta.hia_agent_assembly import assemble_program

    need(Path(driver.__file__).resolve() == reader / "driver.py", "metadata reader import")
    program = assemble_program(code)
    need(program.sha256 == driver.PIN == core.verify_program(program.canonical_bytes).sha256,
         "metadata Core")
    status, index, trace = driver.extract(program, raw)
    need(status == 0 and len(trace) == 31 and overlap.digest(index) ==
         "39c663334b73e2468230858cbf6d28355849e4e3dbc6b05abebc4223ad8576b3", "HIA facts")
    # Copy, without decoding, the little-endian size field of each fixed-size
    # metadata record. All sizes have already been calculated by facts.hepta.
    lengths = b"".join(index[pos:pos+8] for pos in range(136, 136 + 310*192, 192))
    need(len(lengths) == 2480 and overlap.digest(lengths) ==
         "185f8be16028e66f0fd2e8b4206fe8472a460401a821b49e4c9e0bf96b79c5c0", "HIA lengths")
    need(overlap.policy(root)[1] == policy, "policy changed")
    args.output.mkdir(mode=0o700)
    for name, data in (("whole.raw", raw), ("facts.lengths", lengths)):
        with (args.output / name).open("xb") as stream:
            stream.write(data)
        print(name, len(data), overlap.digest(data))


if __name__ == "__main__":
    main()
