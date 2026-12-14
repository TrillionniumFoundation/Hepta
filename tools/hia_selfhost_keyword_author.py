"""Source-bound author input selection; never imported by native observers."""
from __future__ import annotations
from hashlib import sha256
import json
from tools.hia_selfhost_keyword_profiles import (
    ROOT,V1,GENERAL,select,V1_WORDS,V1_SOURCE_PATH,V1_SOURCE_SHA256,
    V1_INPUTS_PATH,V1_INPUTS_SHA256,V1_BASELINE_PATH,V1_BASELINE_SHA256)

def retained_source_record():
    raw=(ROOT/V1_SOURCE_PATH).read_bytes()
    archive=(ROOT/V1_INPUTS_PATH).read_bytes()
    if (sha256(raw).hexdigest()!=V1_SOURCE_SHA256
            or sha256(archive).hexdigest()!=V1_INPUTS_SHA256):
        raise ValueError("complete retained v1 author source custody changed")
    record=json.loads(raw)
    if (record.get("schema")!="hepta.hia.keyword-v1-retained-author-source.v1"
            or record.get("profile")!=V1
            or record.get("source_head")!="ca4f338b45fec53168f32181b95f82ca24041c8f"
            or tuple(record.get("words",()))!=V1_WORDS
            or record.get("word_tokens")!=dict(select(V1).word_tokens)
            or record.get("native_executed") is not False
            or record.get("qualification_transferred") is not False
            or sha256(record["source_program"].encode()).hexdigest()!=record["source_program_sha256"]):
        raise ValueError("retained complete v1 compiler identity differs")
    return record

def retained_baseline_bytes():
    raw=(ROOT/V1_BASELINE_PATH).read_bytes()
    if len(raw)!=466227 or sha256(raw).hexdigest()!=V1_BASELINE_SHA256:
        raise ValueError("complete retained v1 baseline HIA source differs")
    return raw

def source_text(profile=V1):
    selected=select(profile)
    if profile==V1:
        return retained_source_record()["source_program"]
    from tools import generate_hia_selfhost as author
    if (tuple(author.W)!=selected.words or dict(author.W)!=dict(selected.word_tokens)
            or author.CONST_VALUES!=1016600 or author.CONST_FLAGS!=1032984
            or author.SCHEMA_STATE!=1016592):
        raise ValueError("general-v9 word IDs or constant layout differ from the explicit profile")
    # Use the actual current full parser/checker/emitter. The source digest
    # below and matching-source cold bind its bytes; this is not a historical
    # source identity or a claim that later changes retain qualification.
    return author.source_program(entry_profile="borrowed-u64-v96")

def source_identity(profile=V1):
    selected=select(profile)
    raw=source_text(profile).encode()
    return {"profile":profile,"semantic_author_source_sha256":sha256(raw).hexdigest(),
            "semantic_author_source_bytes":len(raw),"words":list(selected.words),
            "token_min":selected.token_min,"token_max":selected.token_max,
            "table_start":selected.table_start,"table_end":selected.table_end,
            "table_bytes":selected.table_bytes,"core_schema":selected.core_schema,
            "retained_source_commit":("ca4f338b45fec53168f32181b95f82ca24041c8f" if profile==V1 else None),
            "qualification_transferred":False}
