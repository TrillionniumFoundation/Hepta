"""Separate mixed-resource loop profile constants and retained ordinary source authors.

The previous word and forward-CFG profiles and its emitted owners remain unchanged. This module
reuses the exact current budget/prologue and ordinary author capacity checks.
"""
from hepta.hia_current_budgeted_loop_contract import (
    PROFILE, INPUT_SCHEMA, MAGIC, LINK_MAGIC, ABI_MAGIC, ELF_FLAGS,
    NAMESPACE_PREFIX, PUBLIC_PREFIX, MAX_CALL_DEPTH, MAX_CALL_STACK_BYTES,
    CALL_BUDGET,
)
from tools.hia_current_budgeted_word_author import (
    replace_once, definition, replace_definition, current_budget_definitions,
    document,
)
