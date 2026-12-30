"""Offline input binding tests. Mutations are never linked or loaded."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def controls(root,receipt,objects):
    sys.path[:0] = [str(Path(__file__).resolve().parent),str(root)]
    from inputs import manifest, digest, need
    records = manifest(root,receipt,objects)
    tested = []

    def refused(label,why):
        try:
            manifest(src,ledger,obj)
        except ValueError as exc:
            need(why in str(exc),str(exc))
            tested.append(label)
            return
        raise ValueError("failed to reject "+label)

    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        src,obj,ledger = base/"source",base/"objects",base/"ledger.json"
        obj.mkdir()
        ledger.write_bytes(receipt.read_bytes())
        for row,source,binary in records:
            raw = src/row["path"]
            raw.parent.mkdir(parents=True,exist_ok=True)
            raw.write_bytes(source)
            file = obj/(digest(row["path"].encode())+".o")
            file.write_bytes(binary)
        need(manifest(src,ledger,obj)==records,"staged data")
        # Use the final object so the entire preceding set must also be checked.
        ledger.write_bytes(receipt.read_bytes()+b"\n")
        refused("modified receipt","receipt identity")
        ledger.write_bytes(receipt.read_bytes())
        raw.write_bytes(source+b"\n")
        refused("modified source","source identity")
        raw.write_bytes(source)
        file.write_bytes(binary[:64]+bytes([binary[64]^1])+binary[65:])
        refused("changed same-size object","object identity")
        file.write_bytes(binary[:-1])
        refused("truncated object","object identity")
        file.write_bytes(binary)
        other = obj/(row["source_sha256"]+".o")
        file.rename(other)
        refused("source-hash filename","object set")
        other.rename(file)
        other.write_bytes(binary)
        refused("extra object","object set")
        other.unlink()
        need(manifest(src,ledger,obj)==records,"restored data")
    print(f"Rejected {len(tested)} altered inputs before linking")
    for test in tested:
        print(test)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("receipt",type=Path)
    parser.add_argument("objects",type=Path)
    args = parser.parse_args()
    controls(args.root.resolve(),args.receipt.resolve(),args.objects.resolve())
