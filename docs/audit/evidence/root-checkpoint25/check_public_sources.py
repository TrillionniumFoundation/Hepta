from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def merkle(t, expected_root):
    assert t.get("truncated") is False
    rows = t["tree"]
    assert len({r["path"] for r in rows}) == len(rows)
    nodes = {"": {}}
    expected = {"": expected_root}
    for row in rows:
        path = row["path"]
        parent, _, name = path.rpartition("/")
        assert path and name and not path.startswith("/") and ".." not in path.split("/")
        assert row["type"] in ("blob", "tree", "commit")
        nodes.setdefault(parent, {})[name] = row
        if row["type"] == "tree":
            nodes.setdefault(path, {})
            expected[path] = row["sha"]
    checked = {}

    def descend(path):
        pieces = []
        for name, row in sorted(nodes[path].items(), key=lambda x: (x[0] + ("/" if x[1]["type"] == "tree" else "")).encode()):
            child = path + "/" + name if path else name
            mode = row["mode"].lstrip("0")
            sha = descend(child) if row["type"] == "tree" else row["sha"]
            pieces.append(mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(sha))
        body = b"".join(pieces)
        sha = hashlib.sha1(b"tree " + str(len(body)).encode() + b"\0" + body).hexdigest()
        assert sha == expected[path], (path, sha, expected[path])
        checked[path] = sha
        return sha

    root = descend("")
    leaves = [r for r in rows if r["type"] != "tree"]
    return {"tree": root, "files": len(leaves), "bytes": sum(r.get("size", 0) for r in leaves),
            "complete_recursive_inventory": True, "independent_merkle_verified": True,
            "subtrees_checked": len(checked)}


def main():
    public = ROOT / "public"
    base = json.loads((public / "v24_sources.json").read_text())
    assert base["root_ref"]["object"]["sha"] == "f505c8c75ff7e71fec6d9092b3ec6960f9fa8ec2"
    for label, sha in [("report", "e0f12dfb114fe9ee3a2cb63daf4b06669c97f7bb"),
                       ("inventory", "ad7924efd0ee9712e726a587220d8bb5d09aa341"),
                       ("progress", "fb4bb072f3db19a8fdc64219306412de1838d305")]:
        content = base[label]["content"].encode()
        assert git_blob(content) == sha == base[label]["sha"]
    v24 = merkle(json.loads((public / "v24tree.txt").read_text()), base["commit"]["tree"]["sha"])
    runtime_commit = json.loads(json.loads((public / "runtimefmtcommit.json").read_text())["result"]["content"])
    runtime_tree = json.loads(json.loads((public / "runtimefmttree.json").read_text())["result"]["content"])
    assert runtime_commit["sha"] == "0ab452df9000a52a7c212a85ff6add51b3a28c05"
    assert [p["sha"] for p in runtime_commit["parents"]] == ["dc0e3bce92f418fc200d835afae9ddc140505b67"]
    runtime = merkle(runtime_tree, runtime_commit["tree"]["sha"])
    assert runtime["files"] == 9753 and runtime["bytes"] == 407280031
    mains = {}
    for name in ("HeptaMain", "RuntimeMain"):
        mains[name] = json.loads(json.loads((public / (name + ".json")).read_text())["result"]["content"])["object"]["sha"]
    result = {"schema":"hepta.root.recovery-source-merkle.v1","audit_base":v24,
              "runtime_format_source":runtime,"observed_main_heads":mains,
              "base_full_public_report_inventory_progress_read":True}
    (ROOT / "SOURCE_MERKLE.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()

