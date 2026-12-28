"""Make a small offline source bundle for a separate NDK host."""
from pathlib import Path
import argparse
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import runner
import image


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    args = p.parse_args()
    for abi in runner.TARGETS:
        runner.objects(abi)
    paths = [image.ROOT/"hepta"/(stem+".py") for stem in (
        "__init__", "hia_arm64_object_format", "hia_machine_aarch64_elf", "hia_machine_elf",
        "hia_native_helpers", "hia_core_lowering_native", "hia_machine_object_native",
        "hia_loaded_source", "hia_native_admission_io", "hia_json_preflight_native",
        "hia_machine_object_selection")]
    paths.extend([image.ROOT/"benchmarks/hia_checked_plan/minimum.hepta",
                  image.ARM/"matrix.json", image.ARM/"native12.json", image.ARM/"reference.json"])
    paths.extend(HERE/name for name in ("runner.c","runner.py","image.py","build.py",
                                        "AndroidManifest.xml","Acceptance.java","PairSmoke.java"))
    with tarfile.open(args.output,"x:gz") as archive:
        for path in paths:
            archive.add(path,arcname=path.relative_to(image.ROOT).as_posix(),recursive=False)
    print(image.digest(args.output.read_bytes()))


if __name__ == "__main__":
    main()
