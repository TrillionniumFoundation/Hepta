"""HIA-emitted shared-ELF observer construction; no cached native child or VM."""
from pathlib import Path
from tools.hia_selfhost_native_observer import independent_packer_reference, build_packer
ROOT=Path(__file__).resolve().parents[1]
PACKER=ROOT/'examples/hia_bootstrap/native_elf_observer_packer.hepta'

def independent_reference():
    from tools.generate_hia_native_elf_observer import reference_image
    result=independent_packer_reference(PACKER,reference_image())
    result['loader']='glibc dlopen/dlsym on exact sealed image bytes'
    result['interpreter']='/lib64/ld-linux-x86-64.so.2'
    return result

def build(directory,compiler,reference):
    return build_packer(directory,compiler,reference,PACKER,'native-elf-observer')
