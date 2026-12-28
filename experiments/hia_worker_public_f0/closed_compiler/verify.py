"""End-to-end closed-source HIA selector and independent B3 comparison on Linux x86-64."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from policy import APPROVED, digest, require, subjects, source, rebuilder

# Exact source, complete ELF object, code section and executable identities.
OBJECTS = {
    "selfhost": "223fbfbb92e1c1f3eabdef1fb3ba9bef935cd046fe269c6787c90ce60fee3daa",
    "assembly_core_frontend": "96e2394794e84b9e05eb83462f44d839058a07bf027516fba06ee8cd4a8b599c",
    "core_admission": "ae9e6825ee397293caaee57237cbf55067d364ca7e1bb6acda6a27a1d5e722e6",
    "core_json_frontend": "4e34a213a3c21b997da62755f2543a36962ddf7808e0c077b99ced6e5db5496f",
    "core_json_cli_packer": "5180425d8687d93447fe05d983cb76446c30ec00d26c7edd6a0040a57eadd406",
    "core_workspace_pipeline_packer": "018418317c9a7a6fa40397a4761684210e10109ffaca05e5d598a72cc577d5af",
    "sha256": "1c8066c7c9b86900212c5ed6dded2ab4fcaf0901c380daa924f848dd6fe2b082",
    "core_admission_cli_packer": "aef2b489b34cb782d9c482c2ad6e52e2294ba2e944576ca9199d7d5108c90e0a",
    "json_decode": "39716808ec8e33cde08b7d0439f295c68c65ad6919ba787d146fd93406101082",
    "json_canonical": "e99965d9069b740e0aadf3de4f549f7349646908fdda62025e6b378948f0793f",
}
FLAT = {
    "selfhost": "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96",
    "assembly_core_frontend": "bf493b94b0ff3fe54757dd34632185a5675f8901a5d0b630dda67ac82aead323",
    "core_admission": "f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea",
    "core_json_frontend": "d4aadf3c6639cdf9b1d77a314c70b15deb9073b9da3692b2d332157a769792ef",
    "core_json_cli_packer": "c54836ddf191e8fbcfafa546c308321b7b7db6aecd6219cdaaddbbd670752b47",
    "core_workspace_pipeline_packer": "e8e39dc211425182a13dd82ee27055721ae1fb518c79ca1a70de386de8eb7899",
    "sha256": "d06a2f98fa24e75916572b0be1f77c15ba9345b3869655507b9bc9952bbdd875",
    "core_admission_cli_packer": "63444ce0d4c400ff35243718e44995c2fdeaacf814344dad78503e14d6dc7383",
    "json_decode": "8f07d4efaf2c7a7d196916949a8c0a29fe03304dc25a2238fb2e259ec484388c",
    "json_canonical": "0a2c866118d04b41448ecc4558f1f8636c19c0557d9bc9449bc3ece9ef721a7e",
}
SOURCE = {
    "closed": "876b2f21644c70325c9d83135c21241d0720224bb80a065b444c6697450892d0",
    "rebuild": "0a5c20832f4a1741612cfb804bf6f9fbafdf8562278e6de6d779ccb8d65156ca",
    "adapter": "d8602e278ce1a9224abb4042d3083d73503c1e8123dcb3f69d7aa0467f129f36",
}
EXTRA = {
    "closed": "13153d618ed607e61cc34209b6c5ad395b9d0e30f622d53ef9501d84578b426e",
    "rebuild": "728a6c86a3a03ac923b72aa0b6dcd5905c431aad966a1977043c8cb7d24660b5",
    "adapter": "c1433ca5f0a3407a5f204ec38aa504c5a8f20f779cb0209b8455d877d930da39",
}
APPS = {
    "adapter": EXTRA["adapter"],
    "closed": "49d0fe8578ef8747e9168e73ef8ed269e86f1420fb0e54b3c59f7157dd0f3e3d",
    "rebuild": "1e33addd57fe33e16de377414f70f09a59ee1875c262e2084c8c72e459127e22",
    "packer": "ff580dcf73b9c51884f7db4f368e15132b1704564846897b1525155cd8f212c2",
    "pipeline": "e599ca0056a76fe95972b61881d9f8fe4b1d703e47989d22fed6fa1416cb44ae",
}
COMPONENTS = ("core_admission", "core_json_frontend", "selfhost")
PACKER = "core_workspace_pipeline_packer"


def auxiliaries(files):
    from tools.hia_selfhost_names import profile_source
    extras = {"closed": source(files), "rebuild": rebuilder(files),
              "adapter": profile_source(files["core_admission_cli_packer"], "selfhost_exec")}
    require({k: digest(v) for k, v in extras.items()} == SOURCE, "wrong experiment sources")
    return extras


def validate_object(key, raw):
    from hepta.object_symbols import inspect_object_symbols
    from hepta.hia_public_f0 import recheck_public_f0
    require(digest(raw) == OBJECTS[key], "changed object " + key)
    syms = inspect_object_symbols(raw, "ELF64", 62)
    require(syms["defined"] == frozenset({"f0"}) and not syms["undefined"], "unexpected object symbols")
    if key == "selfhost":
        require(recheck_public_f0(raw)["ok"], "wrong complete compiler")
    table, = struct.unpack_from("<Q", raw, 40)
    start, size = struct.unpack_from("<QQ", raw, table + 64 + 24)
    require(start == 64 and digest(raw[start:start+size]) == FLAT[key], "different complete compiler body")
    return size


def negative_sources(files):
    from tools.hia_selfhost_names import profile_source
    for name, raw in files.items():
        # Whitespace alone changes the source identity.
        yield "newline-" + name, raw + b"\n"
    yield "explicit-label", profile_source(files["selfhost"], "selfhost_elf")
    yield "truncated", files["assembly_core_frontend"][:-1]
    yield "different-body", files["selfhost"].replace(b'"value":1048576', b'"value":1048575', 1)
    yield "outside-roster", source(files)


def qualify(work, files, b3, observer):
    from hepta.hia_agent_assembly import assemble_program
    from tools.hia_selfhost_names import profile_source
    from tools.hia_selfhost_native_observer import LIMIT, execute, frame
    from tools.generate_hia_core_admission_cli import MAGIC as FILTER
    from tools.generate_hia_core_workspace_pipeline import MAGIC as PIPE
    from tools.qualify_hia_selfhost_cli import inspect_executable
    import cold_native

    require(digest(observer) == cold_native.OBSERVER_SHA and digest(b3) == FLAT["selfhost"], "cold identity")
    helpers = auxiliaries(files)
    checked = {k: assemble_program(v).sha256 for k, v in {**files, **helpers}.items()}
    checks, calls = [], []

    def compile_fixed(label, raw, pin, fill=90):
        result = execute(observer, frame(b3, raw, LIMIT, LIMIT, fill), cwd=work, _sealed_stdin=True)
        data, at = result.stdout, 24 + len(raw)
        require(result.returncode == 0 and result.stderr == b"" and data[:8] == b"HIAOBR02"
                and len(data) == at + 2 * LIMIT and data[24:at] == raw, "reference source or frame")
        n, = struct.unpack_from("<Q", data, 8)
        output = data[at:at+n]
        require(0 < n <= LIMIT and digest(output) == pin and data[at+n:at+LIMIT] == b"\xa5" * (LIMIT-n),
                "changed reference result " + label)
        checks.append([label, digest(raw), fill, pin])
        return output

    def run(role, image, raw, label, negative=False):
        require(digest(image) == APPS[role], "unreviewed executable " + role)
        inspect_executable(image)
        result = execute(image, raw, cwd=work, timeout=10, _sealed_stdin=True)
        require(result.returncode == (2 if negative else 0) and not result.stderr
                and (not negative or not result.stdout), "bad response " + label)
        calls.append([label, role, digest(raw), result.returncode, len(result.stdout), digest(result.stdout)])
        return result.stdout

    images = {}
    for key, program in helpers.items():
        first = compile_fixed(key, program, EXTRA[key], 0)
        require(first == compile_fixed(key, program, EXTRA[key]), "different helper fills")
        images[key] = first
    for key in (PACKER, "core_admission", "core_json_frontend"):
        images[key] = compile_fixed(key, files[key], FLAT[key])

    def wrap(key):
        code = images[key]
        buf = struct.pack("<QQ", FILTER, len(code)) + code
        result = run("adapter", images["adapter"], buf, "wrap-" + key)
        require(result[489:] == code, "filter did not preserve code")
        return result

    packer, probe, framing = wrap(PACKER), wrap("closed"), wrap("rebuild")
    parts = [images["closed"], images["core_admission"], images["core_json_frontend"], b3]
    bundle = struct.pack("<6Q", PIPE, *map(len, parts), 1) + b"".join(parts)
    pipeline = run("packer", packer, bundle, "initial-pipeline")
    require(pipeline.endswith(b"".join(parts)), "different stage ordering")
    products, inventory = {}, {}
    for key, raw in files.items():
        # Candidate sees only the untouched repository source, in one sealed invocation.
        product = run("pipeline", pipeline, raw, "direct-" + key)
        extent = validate_object(key, product)
        products[key] = product
        # Independent replay only. Neither reference bytes nor probe output feed the candidate.
        wire = run("closed", probe, raw, "observe-parser-" + key)
        control = profile_source(raw, "selfhost_elf")
        wanted = assemble_program(control)
        original = assemble_program(raw).as_dict()
        original["module"] = "selfhost_elf"
        require(json.loads(wire) == wanted.as_dict() == original, "different Core " + key)
        require(compile_fixed("reference-" + key, control, OBJECTS[key]) == product, "B3 disagreement")
        inventory[key] = {"source_sha256": digest(raw), "core_sha256": wanted.sha256,
                          "wire_sha256": digest(wire), "text_bytes": extent, "object_bytes": len(product),
                          "object_sha256": digest(product), "text_sha256": FLAT[key]}

    for label, raw in negative_sources(files):
        run("pipeline", pipeline, raw, "reject-" + label, True)

    # Supply whole newly built objects. The HIA helper alone chooses the sections and writes the frames.
    small = products[PACKER]
    group = images["closed"] + b"".join(products[k] for k in COMPONENTS)
    for label, blob, offsets in (("small", small, (64, -1)), ("group", group, (0, 332076, 849100, 1075068, -1))):
        for index in offsets:
            altered = bytearray(blob)
            altered[index] ^= 1
            run("rebuild", framing, bytes(altered), "reject-%s-%d" % (label, index), True)
    request = run("rebuild", framing, small, "new-packer-frame")
    rebuilt_packer = run("adapter", images["adapter"], request, "new-packer")
    require(rebuilt_packer == packer, "regenerated builder mismatch")
    payload = run("rebuild", framing, group, "new-pipeline-frame")
    require(payload == bundle, "regenerated frame mismatch")
    rebuilt = run("packer", rebuilt_packer, payload, "new-pipeline")
    require(rebuilt == pipeline, "regenerated pipeline mismatch")
    for key, raw in files.items():
        require(run("pipeline", rebuilt, raw, "replay-" + key) == products[key], "new program failed " + key)
    require(sum(row[3] == 2 for row in calls) == 21 and len(calls) == 59, "incomplete case inventory")
    return {"auxiliary_and_input_core": checked, "inventory": inventory, "b3_calls": checks,
            "sealed_calls": calls, "programs": APPS, "positive": 38, "refused": 21,
            "new_elf_bytes": len(rebuilt), "renewed_from_objects": [PACKER, *COMPONENTS]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "run with -I -B")
    os.umask(0o077)
    root = args.root.resolve(strict=True)
    sys.path[:0] = [str(root), str(root / "experiments/hia_pair_select8")]
    import cold_native as cold
    from hepta.hia_program_selfhost import _read

    def identity():
        return {name: digest((HERE / name).read_bytes()) for name in ("policy.py", "verify.py",
                "closed-entry.hepta.inc", "match.hepta.inc", "object-tag.hepta.inc", "rebuild-entry.hepta.inc")}
    pins = identity()
    files = subjects(root)
    roster, captured, b3, observer, _ = cold._capture(args.cold, args.cold_sha256)
    with tempfile.TemporaryDirectory(prefix="hia-closed-source-") as work:
        result = qualify(work, files, b3, observer)
    require(pins == identity() and files == subjects(root) and roster == cold.current_sources()
            and all(_read(v.path, len(v.raw)) == v for v in captured), "inputs changed")
    result.update(schema="hia.public-f0.closed-compiler.v1", status="PASS", drivers=pins,
                  cold_sha256=args.cold_sha256, source_roster=APPROVED, extra_sources=SOURCE,
                  call_columns=["label", "role", "stdin_sha256", "status", "stdout_bytes", "stdout_sha256"],
                  b3_columns=["case", "source_sha256", "workspace_fill", "image_sha256"],
                  worker_changed=False, external_linker=False, semantic_proof=False,
                  execution_authority=False, release_qualified=False)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
