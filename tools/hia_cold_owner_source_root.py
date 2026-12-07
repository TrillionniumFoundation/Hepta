"""Derive the current cold owner from the unchanged seven historical roots.

This development author never supplies its independent Python-built reference
as a runtime product. The published bytes are exclusively the observed native
packer's stdout, after complete source and image comparisons. All new author
inputs are captured in the preseed receipt and re-read against Git by export.
"""
from hashlib import sha256
import importlib.util
from pathlib import Path
import struct


PRESEED_PATH = "tools/hia_native_cold_preseed.py"
EXPORT_PATH = "tools/export_hia_native_cold_bootstrap.py"
HELPER_PATH = "tools/hia_cold_owner_source_root.py"
AUTHOR_PATH = "tools/generate_hia_cold_replay_owner.py"
ADAPTER_PATH = "tools/hia_cold_replay_owner_syscalls.S"
OWNER_NAME = "hia-cold-process-owner"
OWNER_ROLE = "cold_replay_owner"
PACKER_ROLE = "cold_replay_owner_packer"
ORIGINAL_PRESEED_PIN = (13455, "542021d6abccaf5cdaaec7bbadaf765ec016dc8f1b0ebadd53dc24f8af84015c")
ORIGINAL_EXPORT_PIN = (39524, "12dee97f1224e3d21655b051ed55aee1cf1ff0ae159f5586a077958684b5d358")
HISTORICAL_OWNER_PIN = (169691, "c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6")
ADAPTER_PIN = (2997, "fb9ee2f05627c6e5c59f51cc9c2f0c3bac8cbbad0764d0a46be8b07ff378a55e")
PACKER_SOURCE_PIN = (18767, "38042b0e5789148bd36155d59e986d6a09c5a0821b80755639b968fcb84ab4fc")
CURRENT_PRESEED_PIN = (17142, '60b2c24d6a7592f38cfde3d2c4dd08acfaecd9255401344706ab3c1118e83bdb')
CURRENT_EXPORT_PIN = (48009, '5774c1bd2549576790fe04a1b979dc1a57f87d2a3d8e4d2c927c2088ac7feb5d')
CAPSULE_PIN = (734, 'f989385ac1f8653d6e2039e1de7d2c45e015ca880a8559210f1b0507b6a3f070')
POLICY_HOLE = 426

PRESEED_CHANGES = (('\nclass Builder:',
  '\n'
  '\n'
  'def load_current_owner_helper(source):\n'
  '    """Execute only the complete helper bytes admitted by this source HEAD."""\n'
  '    import os\n'
  '    import stat\n'
  '    from hashlib import sha1\n'
  '    source = Path(source).resolve(strict=True)\n'
  '    name = "tools/hia_cold_owner_source_root.py"\n'
  '    path = source / name\n'
  '    env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",\n'
  '           "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"}\n'
  '\n'
  '    def git(*arguments):\n'
  '        return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", "-C", '
  'str(source),\n'
  '                                        *arguments], env=env, timeout=30)\n'
  '\n'
  '    head = git("rev-parse", "HEAD").decode().strip()\n'
  '    row = git("ls-tree", "-z", head, "--", name)\n'
  '    fields = row.split(b"\\0")\n'
  '    if len(fields) != 2 or fields[1] or b"\\t" not in fields[0]:\n'
  '        raise ValueError("owner helper is not one committed source member")\n'
  '    identity, declared_name = fields[0].split(b"\\t", 1)\n'
  '    mode, kind, blob = identity.split()\n'
  '    if mode != b"100644" or kind != b"blob" or declared_name != name.encode():\n'
  '        raise ValueError("committed owner helper type/mode/path differs")\n'
  '    admitted = git("cat-file", "blob", blob.decode())\n'
  '    if not 1 <= len(admitted) <= 1048576 or sha1(\n'
  '            b"blob " + str(len(admitted)).encode() + b"\\0" + admitted).hexdigest() != '
  'blob.decode():\n'
  '        raise ValueError("committed owner helper Git bytes differ")\n'
  '    for part in (path, *path.parents):\n'
  '        if part == source:\n'
  '            break\n'
  '        if part.is_symlink():\n'
  '            raise ValueError("owner helper source has a symlink component")\n'
  '    stamp = lambda info: (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,\n'
  '                          info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)\n'
  '    before = path.lstat()\n'
  '    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1\n'
  '            or stat.S_IMODE(before.st_mode) != 0o644 or before.st_uid != os.getuid()):\n'
  '        raise ValueError("owner helper source physical identity differs")\n'
  '    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)\n'
  '    try:\n'
  '        opened = os.fstat(descriptor)\n'
  '        with os.fdopen(descriptor, "rb", closefd=False) as stream:\n'
  '            raw = stream.read(1048577)\n'
  '        after = os.fstat(descriptor)\n'
  '    finally:\n'
  '        os.close(descriptor)\n'
  '    if (raw != admitted or stamp(before) != stamp(opened) or stamp(opened) != stamp(after)\n'
  '            or stamp(after) != stamp(path.lstat()) or git("rev-parse", "HEAD").decode().strip() '
  '!= head):\n'
  '        raise ValueError("owner helper source changed during admission")\n'
  '    scope = {"__name__": "_admitted_current_owner_source", "__file__": str(path)}\n'
  '    exec(compile(raw, str(path), "exec"), scope)\n'
  '    if stamp(path.lstat()) != stamp(before):\n'
  '        raise ValueError("owner helper source changed during execution")\n'
  '    return scope["derive_current_owner"], {"path": str(path), **pin(raw),\n'
  '                                         "git_blob": blob.decode(), "source_head": head}\n'
  '\n'
  '\n'
  'class Builder:'),
 ('        historical = list(self.record["initial_roots"])\n',
  '        owner_deriver, owner_helper = load_current_owner_helper(self.source)\n'
  '        owner, owner_derivation = owner_deriver(self)\n'
  '        assert owner_derivation["authoring_inputs"]["tools/hia_cold_owner_source_root.py"] == '
  '{\n'
  '            key: owner_helper[key] for key in ("path", "bytes", "sha256")}\n'
  '        owner_derivation["helper_git_blob"] = owner_helper["git_blob"]\n'
  '        owner_derivation["helper_source_head"] = owner_helper["source_head"]\n'
  '        historical = list(self.record["initial_roots"])\n'),
 ('            raw = driver if row["name"] == "hia-cold-qualification-driver" else '
  'Path(row["path"]).read_bytes()\n'
  '            if row["name"] != "hia-cold-qualification-driver":\n',
  '            raw = (owner if row["name"] == "hia-cold-process-owner" else\n'
  '                   driver if row["name"] == "hia-cold-qualification-driver" else '
  'Path(row["path"]).read_bytes())\n'
  '            if row["name"] not in ("hia-cold-qualification-driver", '
  '"hia-cold-process-owner"):\n'),
 ('                "whole_cold_qualification_claimed": False}}\n        self.save()\n',
  '                "whole_cold_qualification_claimed": False}}\n'
  '        self.record["current_root_derivations"]["hia-cold-process-owner"] = owner_derivation\n'
  '        self.save()\n'))
EXPORT_CHANGES = (
    ("        if name != 'hia-cold-qualification-driver':\n",
     "        if name not in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):\n"),
    ("    need(set(derivations) == {'hia-cold-qualification-driver'}, 'current root derivation domain differs')\n",
     "    need(set(derivations) == {'hia-cold-qualification-driver', 'hia-cold-process-owner'},\n"
     "         'current root derivation domain differs')\n"),
    ("    return roots, products, derivation, len(calls)\n",
     "    check_owner_derivation(source, directory, seeds, roots, calls, capture)\n"
     "    return roots, products, derivation, len(calls)\n"),
    ("            'current_root_derivation': {'name': 'hia-cold-qualification-driver', **derivation},\n",
     "            'current_root_derivation': {'name': 'hia-cold-qualification-driver', **derivation},\n"
     "            'current_owner_root_derivation': seeds['current_root_derivations']['hia-cold-process-owner'],\n"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def identity(raw):
    return len(raw), sha256(raw).hexdigest()


def _inverse(raw, changes, expected):
    require(type(raw) is bytes, "complete author source bytes required")
    original = raw
    for before, after in reversed(changes):
        before, after = before.encode(), after.encode()
        require(raw.count(after) == 1, "complete author inverse anchor differs")
        raw = raw.replace(after, before, 1)
    require(identity(raw) == expected, "complete original author bytes differ")
    replay = raw
    for before, after in changes:
        before, after = before.encode(), after.encode()
        require(replay.count(before) == 1, "complete author forward anchor differs")
        replay = replay.replace(before, after, 1)
    require(replay == original, "complete author forward replay differs")
    return raw


def preseed_predecessor(raw):
    require(identity(raw) == CURRENT_PRESEED_PIN, "unreviewed complete current preseed")
    return _inverse(raw, PRESEED_CHANGES, ORIGINAL_PRESEED_PIN)


def export_predecessor(raw):
    require(identity(raw) == CURRENT_EXPORT_PIN, "unreviewed complete current bootstrap exporter")
    start = raw.find(b"\ndef check_owner_derivation(")
    end = raw.find(b"\ndef check_preparation(", start)
    require(start >= 0 and end > start and raw.count(b"\ndef check_owner_derivation(") == 1,
            "complete owner readback function boundary differs")
    retained = raw[:start] + raw[end:]
    return _inverse(retained, EXPORT_CHANGES, ORIGINAL_EXPORT_PIN)


def reference_image(prefix, hole, policy):
    require(identity(prefix) == CAPSULE_PIN and hole == POLICY_HOLE,
            "unchanged original owner capsule differs")
    require(type(policy) is bytes and 0 < len(policy) <= 1048576,
            "owner policy extent differs")
    require(176 <= hole <= len(prefix) - 4 and len(prefix) + len(policy) <= 1048576,
            "owner capsule or image extent differs")
    result = bytearray(prefix + policy)
    struct.pack_into("<Q", result, 96, len(result))
    struct.pack_into("<Q", result, 104, len(result))
    struct.pack_into("<I", result, hole, len(prefix) - hole - 4)
    return bytes(result)


def derive_current_owner(builder):
    """Use original native compilation; the reference is comparison-only."""
    root = builder.source
    require(root == Path(root).resolve(strict=True), "selected author source is not physical")
    preseed_raw = (root / PRESEED_PATH).read_bytes()
    previous = preseed_predecessor(preseed_raw)
    authoring_inputs = {}
    captured = {}
    for name in (HELPER_PATH, AUTHOR_PATH, ADAPTER_PATH):
        path = root / name
        require(path.is_file() and not path.is_symlink() and path.stat().st_nlink == 1,
                "owner author input is not a unique regular file: " + name)
        raw = path.read_bytes()
        captured[name] = raw
        authoring_inputs[name] = {"path": str(path), **pin(raw)}
    require(captured[HELPER_PATH] == Path(__file__).read_bytes(), "selected owner helper differs")
    require(identity(captured[ADAPTER_PATH]) == ADAPTER_PIN, "original owner syscall capsule source differs")
    historical = Path(builder.roots[OWNER_NAME]).read_bytes()
    require(identity(historical) == HISTORICAL_OWNER_PIN, "original historical owner differs")
    sources = {}
    for role in (OWNER_ROLE, PACKER_ROLE):
        require(builder.profile(role) == "v1", "owner source requires an unreviewed native profile")
        name = "examples/hia_bootstrap/" + role + ".hepta"
        sources[name] = pin(builder.source_bytes(role))
    require(identity(builder.source_bytes(PACKER_ROLE)) == PACKER_SOURCE_PIN,
            "unchanged original owner packer source differs")
    author_path = root / AUTHOR_PATH
    spec = importlib.util.spec_from_file_location("_current_owner_independent_reference", author_path)
    author = importlib.util.module_from_spec(spec)
    exec(compile(captured[AUTHOR_PATH], str(author_path), "exec"), author.__dict__)
    require(author.ROOT == root, "independent owner author selected another root")
    generated = author.render_assembly(author.document(author.policy_source(), OWNER_ROLE)).encode()
    require(generated == builder.source_bytes(OWNER_ROLE),
            "owner HIA policy differs from its complete current author")
    # The reference capsule comes only from the already admitted historical
    # image. No host assembler is invoked and no reference image is published.
    prefix = bytearray(historical[:CAPSULE_PIN[0]])
    struct.pack_into("<Q", prefix, 96, 0)
    struct.pack_into("<Q", prefix, 104, 0)
    struct.pack_into("<I", prefix, POLICY_HOLE, 0)
    prefix, hole = bytes(prefix), POLICY_HOLE
    require(reference_image(prefix, hole, historical[len(prefix):]) == historical,
            "independent capsule does not rebuild the complete historical owner")
    start = len(builder.record["invocations"])
    policy = builder.flat(OWNER_ROLE, "v1")
    packer = builder.tool(PACKER_ROLE, "v1")
    native_product = builder.framed(packer, "current-process-owner", b"HIACOP01", [policy])
    labels = [row["label"] for row in builder.record["invocations"][start:]]
    expected_labels = [OWNER_ROLE + suffix for suffix in ("-core", "-project", "-flat-v1")]
    expected_labels += [PACKER_ROLE + suffix for suffix in ("-core", "-project", "-flat-v1", "-v1-filter")]
    expected_labels += ["current-process-owner"]
    require(labels == expected_labels, "complete native owner derivation calls differ")
    reference = reference_image(prefix, hole, policy)
    require(native_product == reference, "native and independent complete owner images differ")
    prefix_path = builder.publish("current-process-owner-capsule.bin", prefix, executable=False, inventory=False)
    for name, raw in captured.items():
        require((root / name).read_bytes() == raw, "owner author input changed: " + name)
    require((root / PRESEED_PATH).read_bytes() == preseed_raw, "complete preseed changed")
    return native_product, {
        "schema": "hepta.hia.current-owner-root-derivation.v1",
        "authoring_inputs": authoring_inputs,
        "preseed_predecessor": pin(previous), "sources": sources,
        "policy": pin(policy), "native_profile": "v1", "product": pin(native_product),
        "native_packer": {"path": str(packer), **pin(packer.read_bytes())},
        "reference_capsule": {"path": str(prefix_path), **pin(prefix), "policy_hole": hole},
        "invocation_labels": labels,
        "policy_source_generation_equal": True, "unchanged_packer_source": True,
        "independent_complete_byte_comparison": True,
        "historical_complete_byte_comparison": True, "native_stdout_selected": True,
        "whole_cold_qualification_claimed": False,
    }
