"""Preserve the public call's real primary exception until final delivery."""
from tools import generate_hia_clang_value_cleanup_error as original
from tools.generate_hia_program_llvm_public_owner_common import write_module
SOURCE=original.SOURCE
old='''        if get(w,A_REFS+index*32+24)==1:
            put(w,A_CLEAN_INDEX,index)'''
new='''        keep=index==15 and get(w,PU_STATE)!=0 and get(w,A_MODE)!=2
        if get(w,A_REFS+index*32+24)==1 and keep==False:
            put(w,A_CLEAN_INDEX,index)'''
assert SOURCE.count(old)==1
SOURCE=SOURCE.replace(old,new)
if __name__=='__main__':write_module('program_llvm_public_cleanup',SOURCE)
