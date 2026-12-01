"""Private public-LLVM phases are routed to the existing preparation role."""
from tools import generate_hia_clang_origin_log_owner as original
from tools.generate_hia_program_llvm_public_prepare_common import write_module
SOURCE=original.SOURCE.replace('    phase=get(w,PHASE)','''    phase=get(w,PHASE)
    if phase>=4000 and phase<=4003:
        return 100
    if phase>=4500 and phase<4600:
        return 101
    if phase==4600:
        return 106''')
def _public_fs_replace(old,new):
 global SOURCE
 assert SOURCE.count(old)==1,old
 SOURCE=SOURCE.replace(old,new)
_public_fs_replace('    if phase>=4500 and phase<4600:','    if phase==4700:\n        return 103\n    if phase>=4500 and phase<4600:')

if __name__=='__main__':write_module('program_llvm_public_inner_owner',SOURCE)
