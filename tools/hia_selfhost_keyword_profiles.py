"""Closed source profiles for separate keyword compiler components.

This module imports only the standard library and defines immutable layouts.
It contains no compiler source loader or authoring function.
No profile grants image execution or transfers a historical qualification.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]
V1 = "keyword-modules-v1"
GENERAL = "keyword-modules-v2-general-v9"
PROFILES = (V1, GENERAL)
LIMIT = 1 << 20
HEADER_BYTES, BUCKET_COUNT, BUCKET_BYTES = 64, 33, 16
RECORD_BYTES, KEYWORD_LIMIT = 48, 32
V1_WORDS = tuple(["hia-asm.v1","hepta.hia.program.v8","selfhost","fn","effects","read","write","trap","entry","block","end","ret","jump","branch","value","mode","wrap","function","true","false","u64","usize","u32","u8","bool","readbuf","mutbuf","buffer","chain","u16","i64","isize","i32","i8","i16","unit","const","int.add.wrap","int.sub.wrap","int.mul.wrap","bit.and","bit.or","bit.xor","int.shl.checked","int.shr.checked","compare.eq","compare.ne","compare.lt","compare.le","compare.gt","compare.ge","bool.and","bool.or","bool.not","int.cast","buffer.len","buffer.load","buffer.store","call","selfhost_elf","buffer.swap","bit.not","int.add.checked","int.sub.checked","select","int.mul.checked","int.div.checked","int.rem.checked","int.neg.checked","buffer.fill","buffer.fill_range","buffer.copy","buffer.copy_range","buffer.move_within","borrow.read","borrow.mut","loan.end","alloc","buffer.new","buffer.try_new","owner.move","owner.drop","chain.empty","chain.try_push","chain.pop","chain.is_empty","chain.head_read","chain.head_mut","checked","null","allocation","bounds","division_by_zero","overflow","user","return_loans","selfhost_exec","exports"])
GENERAL_WORDS = tuple(["hia-asm.v1","hepta.hia.program.v6","hepta.hia.program.v7","hepta.hia.program.v8","hepta.hia.program.v9","selfhost","fn","effects","read","write","trap","entry","block","end","ret","jump","branch","value","mode","wrap","function","true","false","u64","usize","u32","u8","bool","readbuf","mutbuf","buffer","chain","u16","i64","isize","i32","i8","i16","unit","const","int.add.wrap","int.sub.wrap","int.mul.wrap","bit.and","bit.or","bit.xor","int.shl.checked","int.shr.checked","compare.eq","compare.ne","compare.lt","compare.le","compare.gt","compare.ge","bool.and","bool.or","bool.not","int.cast","buffer.len","buffer.load","buffer.store","call","selfhost_elf","buffer.swap","bit.not","int.add.checked","int.sub.checked","select","int.mul.checked","int.div.checked","int.rem.checked","int.neg.checked","buffer.fill","buffer.fill_range","buffer.copy","buffer.copy_range","buffer.move_within","borrow.read","borrow.mut","loan.end","alloc","buffer.new","buffer.try_new","owner.move","owner.drop","chain.empty","chain.try_push","chain.pop","chain.is_empty","chain.head_read","chain.head_mut","checked","null","allocation","bounds","division_by_zero","overflow","user","return_loans","selfhost_exec","exports","buffer.load.u64.le","buffer.load.u64.be","buffer.store.u64.le","buffer.store.u64.be","selfhost_flat_u64"])
V1_SOURCE_PATH = "tools/hia_selfhost_keyword_v1_source.json"
V1_SOURCE_SHA256 = "e5a96b6ade9bb77d2b4e0365b8b2a663ed550f4bbf71488255005dc635cce63c"
V1_INPUTS_PATH = "tools/hia_selfhost_keyword_v1_source_inputs.json.gz"
V1_INPUTS_SHA256 = "413750f720572761cb52bb640b2b1c7fce5864e64990cd601df1136a512c8056"
V1_BASELINE_PATH = "examples/hia_bootstrap/retained_keyword_v1/selfhost.hepta"
V1_BASELINE_SHA256 = "db3326d0b5619980a46425ef0a0a3625a6dc524a4581b552d5443bdad70f0cac"

_V1_REGIONS = (
    ("function_records",4096,128*320), ("block_records",45056,1536*320),
    ("SSA_records",536576,2048*16), ("argument_vector",569344,1024),
    ("relative_relocations",570368,12000*24), ("call_graph",858368,128*128),
    ("call_marks",874752,128*8), ("capability_records",875776,2048*24),
    ("loan_pending",924928,1536), ("loan_scratch",926464,16),
    ("loan_queue",926480,2048), ("formal_origins",928528,2048),
    ("block_origins",930576,1536*16), ("SSA_names",955152,2048*24),
    ("block_names",1004304,256*24), ("explicit_exports",1010448,128*48),
)
# v9 has six result-name slots in the former call-graph area. The complete
# old ranges conservatively cover those writes. The three new regions are
# disjoint and end exactly where the general-v9 keyword table begins.
_GENERAL_REGIONS = _V1_REGIONS + (
    ("schema_state",1016592,8), ("scalar_constants",1016600,2048*8),
    ("constant_presence",1032984,2048),
)

@dataclass(frozen=True)
class KeywordProfile:
    name: str
    version: int
    table_start: int
    words: tuple[str, ...]
    component_paths: tuple[tuple[str, str], ...]
    workspace_regions: tuple[tuple[str, int, int], ...]
    core_schema: str

    @property
    def record_count(self):
        return len(self.words)

    @property
    def table_bytes(self):
        return HEADER_BYTES + BUCKET_COUNT * BUCKET_BYTES + self.record_count * RECORD_BYTES

    @property
    def table_end(self):
        return self.table_start + self.table_bytes

    @property
    def record_start(self):
        return self.table_start + HEADER_BYTES + BUCKET_COUNT * BUCKET_BYTES

    @property
    def token_min(self):
        return 300

    @property
    def token_max(self):
        return self.token_min + self.record_count - 1

    @property
    def word_tokens(self):
        return MappingProxyType({word:self.token_min+i for i,word in enumerate(self.words)})

    @property
    def source_paths(self):
        return MappingProxyType(dict(self.component_paths))

    @property
    def table_magic(self):
        return int.from_bytes(b"HIAKWT01" if self.name == V1 else b"HIAKWT02", "little")

    @property
    def frame_magic(self):
        return int.from_bytes(b"HIAKWB01" if self.name == V1 else b"HIAKWB02", "little")

    @property
    def header_words(self):
        return (self.table_magic,self.version,self.table_start,self.table_end,
                BUCKET_COUNT,self.record_count,RECORD_BYTES,KEYWORD_LIMIT)

    @property
    def observer_identity(self):
        return {"profile":self.name,"table_start":self.table_start,
                "table_end":self.table_end,"table_bytes":self.table_bytes,
                "record_count":self.record_count,"token_min":self.token_min,
                "token_max":self.token_max}

    @property
    def build_profile(self):
        return ("selfhost-keyword-modules-v1-linux-x86_64" if self.name == V1 else
                "selfhost-keyword-modules-v2-general-v9-linux-x86_64")

_V1 = KeywordProfile(V1,1,1016592,V1_WORDS,(
    ("initializer","examples/hia_bootstrap/selfhost_keyword_table.hepta"),
    ("semantic","examples/hia_bootstrap/selfhost_keyword_core.hepta"),
    ("packer","examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta"),
),_V1_REGIONS,"hepta.hia.program.v8")
_GENERAL = KeywordProfile(GENERAL,2,1035032,GENERAL_WORDS,(
    ("initializer","examples/hia_bootstrap/selfhost_keyword_v2_table.hepta"),
    ("semantic","examples/hia_bootstrap/selfhost_keyword_v2_core.hepta"),
    ("packer","examples/hia_bootstrap/selfhost_keyword_v2_bundle_packer.hepta"),
),_GENERAL_REGIONS,"hepta.hia.program.v9")

def select(profile=V1):
    if type(profile) is not str or profile not in PROFILES:
        raise ValueError("unknown closed keyword component profile")
    selected = _V1 if profile == V1 else _GENERAL
    if (len(set(selected.words)) != selected.record_count or
            selected.table_end > LIMIT or any(start+size > selected.table_start
            for _,start,size in selected.workspace_regions)):
        raise ValueError("keyword profile inventory or disjoint layout changed")
    return selected

