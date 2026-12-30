# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay the two profile extensions, pin tools before use, never execute fixtures."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import examples

SOURCE = "dcdc8347a3f178e6c267c8a49b2f0223743204bb0920aea3fee6f15f710d3db7"
IMAGE = "c2fa760ba15acab9bf232a49133aed07da7faddd58e24e94e45d964b8a1ed308"
PRIOR = "52feaa4041086612cd166dec937a2850a45f243150b66ebcd5ed79b93f814cc3"
REFERENCE = "b0dbb26b8422dcc0487b90016904bd49e734e536e30dec2d261f761b3dc888a3"


def patch(path, name, dest):
    subprocess.run(["patch","--batch","--silent","--fuzz=0","-o",dest,path],
                   input=(HERE/name).read_bytes(), check=True, timeout=6)


def run(root, runtime, owned, typed, previous, matrix, region, folder, targets, work):
    sys.path[:0] = [str(typed), str(previous), str(root)]
    import verify
    import compile_filters as tools
    import check_json
    from hepta.hia_agent_assembly import assemble_program
    arm, pin, digest, need = tools.arm, tools.pin, tools.digest, tools.need
    pin(typed/"generate.py","91e958de950c1beaa7e946dfb40c079e402eff3e709d57e5b786ac1ed3fbb561")
    pin(typed/"a64.py","5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    patch(typed/"a64.py","abi.patch",work/"wide_reference.py")
    pin(work/"wide_reference.py",REFERENCE)
    sys.path.insert(0,str(work))
    import wide_reference as reference
    patch(typed/"emit.hepta.inc", "slots.patch", work/"wide.hepta.inc")
    src = pin(work/"wide.hepta.inc", SOURCE)
    need(src == subprocess.check_output([sys.executable, "-IB", HERE/"expand.py", root, owned, typed],
                                       timeout=40), "source reconstruction")
    _, model, cli = tools.layout4.setup(root, region)
    pin(folder/"builder", tools.IMAGE)
    new = work/"asm"
    front = work/"frontend"
    for raw, exe, stamp in [(src,new,IMAGE), (pin(targets/"frontend.hepta",verify.TOOLS["frontend"][0]),
                                           front,verify.TOOLS["frontend"][1])]:
        actual = arm(folder/"builder",raw)
        _, text = model(raw)
        need(tools.layout4.image4(cli,text) == actual and digest(actual) == stamp, "image")
        tools.save(exe,actual)

    def checked(data):
        doc = assemble_program(data).as_dict()
        core = arm(front,data)
        need(json.loads(core) == doc, "parse")
        binary = arm(new,core)
        statements, labels, symbols = reference.statements(doc)
        body = reference.clang_text(statements, labels)
        need(binary == reference.expected(body, symbols), "object")
        return binary, dict(source=digest(data), core=digest(core), object=digest(binary), bytes=len(binary),
                            text=digest(body), instructions=len(statements), functions=len(symbols))

    index = json.loads((HERE/"inputs.json").read_bytes())
    results = {}
    for name, stamp in index.items():
        data = pin(runtime/name, stamp)
        _, results[name] = checked(data)
    synthetic = examples.exercise(checked,work,tools)
    inputs = check_json.read_files(root,matrix,folder)
    controls = {}
    for tag, raw in [("too_many_args", examples.case(129,0)[1]), ("edge", examples.large_frame(64))]:
        core = arm(front,raw)
        arm(folder/"admit",core)
        arm(new,core,75)
        controls[tag] = digest(raw)
    previous_objects = json.loads(pin(typed/"results.json",PRIOR))["cases"]
    for n, (name,row) in enumerate(previous_objects.items()):
        raw = pin(root/name, row["raw"])
        if name in inputs:
            core = raw
            if row["route"] in ("enum","task"):
                stage = work/f"case{n}"
                check_json.compare_one(folder, raw, stage)
                core = (stage/"core").read_bytes()
        else:
            core = arm(front,raw)
        need(digest(arm(new,core)) == row["object"], name)
    return dict(image=IMAGE,source=SOURCE,synthetic=synthetic,controls=controls,cases=results,
                preserved=len(previous_objects),prior=PRIOR)


if __name__ == "__main__":
    paths = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
    with TemporaryDirectory() as stage:
        print(json.dumps(run(*paths, Path(stage)), sort_keys=True, indent=2))
