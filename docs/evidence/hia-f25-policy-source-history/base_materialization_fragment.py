def complete_tree(rows):
    top = {}
    for row in rows:
        node = top
        pieces = row["path"].split("/")
        assert not row["path"].startswith("/") and all(part not in ("", ".", "..") for part in pieces)
        for part in pieces[:-1]:
            node = node.setdefault(part, {})
        assert pieces[-1] not in node
        assert row["mode"] in ("100644", "100755")
        node[pieces[-1]] = row["mode"], row["git_blob"]
    def encode(node):
        records = []
        for name, value in node.items():
            if isinstance(value, dict):
                records.append((name.encode() + b"/", b"40000 " + name.encode() + b"\0" + bytes.fromhex(encode(value))))
            else:
                mode, oid = value
                records.append((name.encode(), mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(oid)))
        raw = b"".join(value for _, value in sorted(records))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return encode(top)


def comparison_bytes(row):
    assert row["encoding"] in ("utf-8", "base64")
    raw = row["content"].encode("utf-8") if row["encoding"] == "utf-8" else base64.b64decode(row["content"], validate=True)
    assert pin(raw) == row["candidate"]
    return raw


def materialize_f24_objects(payload, output, env, reference_git):
    """Import only exact F24 tree/commit data and nine actual prior source blobs."""
    transfer = payload["f24_base_transfer"]
    assert transfer["head"] == HEAD and transfer["tree"] == TREE
    assert transfer["parent"] == REFERENCE_HEAD
    assert transfer["authored_source"] == str(AUTHORED_SOURCE)
    directory = output / "base-materialization"
    directory.mkdir(mode=0o700, exist_ok=False)
    captures = {}
    for label in ("source_before", "source_after", "actual_report"):
        row = transfer[label]
        path = Path(row["path"])
        assert path.parent == AUTHORED_SOURCE.parent / "source-authoring-v1" / "evidence"
        raw, _ = physical(path)
        assert pin(raw) == row["pin"], label
        write_exact(directory / (label + ".json"), raw)
        captures[label] = data_json(raw)
    before, after, prior = captures["source_before"], captures["source_after"], captures["actual_report"]
    assert len(before) == 8599 and complete_tree(before) == REFERENCE_TREE
    assert len(after) == 8600 and complete_tree(after) == TREE
    assert sum(row["bytes"] for row in after) == 563788399
    assert prior["passed"] is True and prior["base_commit"] == REFERENCE_HEAD and prior["base_tree"] == REFERENCE_TREE
    assert prior["source_before"] == transfer["source_before"]["pin"]
    assert prior["source_after"] == transfer["source_after"]["pin"]
    old_by_path = {row["path"]: row for row in before}
    new_by_path = {row["path"]: row for row in after}
    changed = {name for name in new_by_path if new_by_path[name] != old_by_path.get(name)}
    assert changed == {row["path"] for row in transfer["source_blobs"]} and len(changed) == 9
    assert {row["path"] for row in prior["changed"]} == changed
    imports = []
    for row in transfer["source_blobs"]:
        name = row["path"]
        assert row == new_by_path[name]
        raw, _ = physical(AUTHORED_SOURCE / name)
        assert pin(raw) == {key: row[key] for key in ("bytes", "sha256", "git_blob")}
        result = subprocess.run(["/usr/bin/git", "-C", str(REFERENCE_SOURCE), "hash-object", "-w", "--stdin"],
                                input=raw, env=env, capture_output=True, timeout=60)
        prefix = directory / ("blob-%02d" % len(imports))
        write_exact(prefix.with_suffix(".stdout"), result.stdout)
        write_exact(prefix.with_suffix(".stderr"), result.stderr)
        assert result.returncode == 0 and result.stdout == (row["git_blob"] + "\n").encode() and not result.stderr
        assert physical(AUTHORED_SOURCE / name)[0] == raw
        imports.append({"path": name, **pin(raw), "returncode": result.returncode})
    packed = base64.b64decode(transfer["pack_base64"], validate=True)
    assert pin(packed) == transfer["pack_pin"]
    assert packed[:8] == b"PACK\x00\x00\x00\x02" and hashlib.sha1(packed[:-20]).digest() == packed[-20:]
    count = int.from_bytes(packed[8:12], "big")
    cursor = 12
    objects = []
    for _ in range(count):
        value = packed[cursor]
        cursor += 1
        kind, size, shift = (value >> 4) & 7, value & 15, 4
        while value & 128:
            value = packed[cursor]
            cursor += 1
            size |= (value & 127) << shift
            shift += 7
            assert shift <= 64
        assert kind in (1, 2), "F24 carrier contains only complete commit and tree objects"
        decoder = zlib.decompressobj()
        raw = decoder.decompress(packed[cursor:-20], size + 1)
        assert decoder.eof and not decoder.unconsumed_tail and len(raw) == size
        cursor += len(packed[cursor:-20]) - len(decoder.unused_data)
        typename = b"commit" if kind == 1 else b"tree"
        oid = hashlib.sha1(typename + b" " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        objects.append({"kind": kind, "git_sha": oid, "bytes": size})
        if kind == 1:
            assert oid == HEAD and hashlib.sha256(raw).hexdigest() == transfer["commit_raw_sha256"]
            assert raw.startswith(("tree " + TREE + "\nparent " + REFERENCE_HEAD + "\n").encode())
    assert cursor == len(packed) - 20
    assert [row["git_sha"] for row in objects if row["kind"] == 1] == [HEAD]
    write_exact(directory / "f24-trees-and-commit.pack", packed)
    result = subprocess.run(["/usr/bin/git", "-C", str(REFERENCE_SOURCE), "index-pack", "--strict", "--stdin"],
                            input=packed, env=env, capture_output=True, timeout=60)
    write_exact(directory / "index-pack.stdout", result.stdout)
    write_exact(directory / "index-pack.stderr", result.stderr)
    assert result.returncode == 0 and not result.stderr
    raw = reference_git("cat-file", "commit", HEAD)
    assert hashlib.sha1(b"commit " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == HEAD
    assert hashlib.sha256(raw).hexdigest() == transfer["commit_raw_sha256"]
    assert reference_git("rev-parse", HEAD + "^{tree}").decode().strip() == TREE
    assert reference_git("rev-parse", HEAD + "^").decode().strip() == REFERENCE_HEAD
    write_exact(directory / "f24-commit.raw", raw)
    report = {"schema": "hepta.hia.f24-exact-object-materialization.v1", "head": HEAD, "tree": TREE,
              "parent": REFERENCE_HEAD, "actual_source_blobs": imports, "pack": pin(packed),
              "objects": objects, "native_execution": False, "refs_updated": False}
    save(directory / "report.json", report)
    return report
