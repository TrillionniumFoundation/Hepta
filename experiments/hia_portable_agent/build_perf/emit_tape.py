"""Build explicit HIA node-table consumers with the frozen large compiler. No fixture execution."""
from pathlib import Path
import argparse
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import material_tape as mt
import qualify_repeat as kit

GENERATOR = "53679ff153582fac1cfcdb2dcb683459f285a746e2c6b6827e68f6902dd209a5"
QUALIFY = "42edc9dbcad2cf164b95ec14b72039d6038b2786152edf6974335ea9d8b143f7"
LABELS = {
    "full": "3c091a1f211e0f3323c8bf3b5a2683085fff4b4cb2604f60b3847d912584b174",
    "full.audit": "f9847b7de506bea89e76f760cfafd4bb86700f809754281d06b863e9509e706e",
    "shape": "5b5a4c42c3a81d1e413dc7bea46f084e726a52717ba225b8b245b6ee4551bb8f",
    "shape.audit": "483cf3c5fc890aaec2972f76f4c71ace990635b200e79c7f9b6bb8379595fc12",
}


def source(opts, label):
    kit.checked(HERE/"material_tape.py", GENERATOR)
    kit.checked(HERE/"qualify_repeat.py", QUALIFY)
    kit.checked(HERE/"material.py", kit.MATERIAL)
    role = label.partition(".")[0]
    original = kit.checked(kit.template(opts, role), mt.SOURCES[role])
    variant = mt.project(role,original,label.endswith(".audit"))
    kit.need(kit.digest(variant)==LABELS[label], "generated HIA source")
    return variant


def build(opts, label, folder):
    raw = source(opts, label)
    compiler = kit.regular(opts)["full"]
    kit.checked(compiler, kit.BACKENDS["full"])
    status, result = kit.run(compiler,raw)
    kit.need(status==0 and result.startswith(b"\x7fELF"), "compiler output "+label)
    signature = kit.digest(result)
    with (folder/label).open("xb") as f:
        f.write(result)
    kit.checked(folder/label,signature)
    (folder/label).chmod(0o500)
    return dict(source=LABELS[label],source_size=len(raw),image=signature,image_size=len(result))


def report(opts):
    opts.work.mkdir(mode=0o700)
    data = {}
    for key in LABELS:
        data[key] = build(opts,key,opts.work)
        print(key,data[key],file=sys.stderr,flush=True)
    return dict(schema="hepta.hia.agent-node-table.build.v1",images=data,base=kit.BACKENDS,
                transform=GENERATOR,trace=mt.TRACE,driver=kit.digest(Path(__file__).read_bytes()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",type=Path,required=True)
    parser.add_argument("--standalone",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--replay",type=Path)
    opts=parser.parse_args()
    raw = kit.wire(report(opts))+b"\n"
    if opts.replay:
        kit.need(raw==opts.replay.read_bytes(), "independent generation")
    sys.stdout.buffer.write(raw)


if __name__=="__main__":
    main()
