"""Author the complete fifteen-method Slot SQL control graph in HIA.

The host supplies literal Python/SQLite/decision observations only. HIA selects
all branches, cursor continuation, exception handler continuation and final ACK.
No retained Slot method is called by a selected controller.
"""
from __future__ import annotations

import ast
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_slot_operations_protocol import (
    PORT, PORTS, REQUEST_MAGIC, RESULT_MAGIC, STATE_MAGIC, SOURCE_NAME,
)
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_service_context import ContextBuilder

SOURCE_PROFILE = 'hepta.hia.slot-complete-ranges.v1'


PROTOCOL = r'''
def slot_operations(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 128 or length(o) != 96 or length(w) != 192:
        return 4294967293
    if read_word(s, 0) != @REQUEST_MAGIC@:
        return 4294967293
    i = 64
    while i < 128:
        if read_word(s, i) != 0:
            return 4294967293
        i = i + 8
    event = read_word(s, 8)
    if event == 0:
        return initialize(s, o, w)
    if valid_state(w) == 0:
        return 4294967293
    if read_word(s, 40) != get(w, 2) or read_word(s, 48) != get(w, 6) or read_word(s, 56) != get(w, 7):
        return refuse(o, w)
    if read_word(s, 16) != get(w, 4) or read_word(s, 24) != get(w, 3):
        return refuse(o, w)
    observed = read_word(s, 32)
    phase = get(w, 5)
    port = get(w, 3)
    if event == 1:
        if phase != 1 or observed != 0:
            return refuse(o, w)
        set(w, 5, 2)
        seal(w)
        return answer(o, w, 0)
    if event == 2:
        if phase != 2:
            return refuse(o, w)
        if boolean_port(port) == 1:
            if observed > 1:
                return refuse(o, w)
        elif observed != 0:
            return refuse(o, w)
        return succeeded(o, w, observed)
    if event == 3:
        if phase != 2 or observed != 0:
            return refuse(o, w)
        set(w, 12, 1)
        if port == @conditional_call@:
            return advance(o, w, @conditional_error_matches@, 1)
        if get(w, 2) == 6 and get(w, 9) == 1 and port != @conditional_expression_unwind@:
            return advance(o, w, @conditional_expression_unwind@, 1)
        if get(w, 2) == 6 and error_port(port) == 1 and port != @conditional_error_forget@ and port != @conditional_expression_unwind@:
            return advance(o, w, @conditional_error_forget@, 1)
        if get(w, 2) == 10 and get(w, 8) == 1 and port != @adopt_iterator_error_release@:
            return advance(o, w, @adopt_iterator_error_release@, 1)
        if get(w, 2) == 14 and port != @lease_call_unwind@ and (get(w, 9) == 1 or port == @lease_call_open@):
            return advance(o, w, @lease_call_unwind@, 1)
        return advance(o, w, 0, 7)
    if event == 4:
        if port != 0 or observed != 0:
            return refuse(o, w)
        if phase == 6:
            return advance(o, w, 0, 4)
        if phase == 7:
            return advance(o, w, 0, 5)
        return refuse(o, w)
    return refuse(o, w)

def initialize(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    mode = read_word(s, 40)
    first = first_port(mode)
    if first == 0 or read_word(s, 16) != 0 or read_word(s, 24) != 0 or read_word(s, 32) != 0:
        return 4294967293
    if read_word(s, 48) == 0 and read_word(s, 56) == 0:
        return 4294967293
    i = 0
    while i < 192:
        if byte(w, i) != 0:
            return 4294967293
        i = i + 1
    set(w, 0, @STATE_MAGIC@)
    set(w, 1, 1)
    set(w, 2, mode)
    set(w, 3, first)
    set(w, 4, 1)
    set(w, 5, 1)
    set(w, 6, read_word(s, 48))
    set(w, 7, read_word(s, 56))
    seal(w)
    return answer(o, w, 0)

def first_port(mode:u64) -> u64:
    if mode == 1:
        return @init_assign@
    if mode == 2:
        return @execute_connection_same@
    if mode == 3:
        return @call_transition@
    if mode == 4:
        return @snapshot_import@
    if mode == 5:
        return @validate_flag@
    if mode == 6:
        return @conditional_import@
    if mode == 7:
        return @begin_workspace@
    if mode == 8:
        return @evaluation_import@
    if mode == 9:
        return @benefit_import@
    if mode == 10:
        return @adopt_import@
    if mode == 11:
        return @rollback_import@
    if mode == 12:
        return @lease_value_import@
    if mode == 13:
        return @acquire_import@
    if mode == 14:
        return @lease_import@
    if mode == 15:
        return @release_db@
    return 0

def boolean_port(port:u64) -> u64:
    if port == @execute_connection_same@:
        return 1
    if port == @snapshot_row_none@:
        return 1
    if port == @snapshot_action_zero@:
        return 1
    if port == @conditional_is_dict@:
        return 1
    if port == @conditional_error_matches@:
        return 1
    if port == @conditional_error_stale@:
        return 1
    if port == @begin_target_none@:
        return 1
    if port == @evaluation_unhashable@:
        return 1
    if port == @evaluation_allow_truth@:
        return 1
    if port == @adopt_initial@:
        return 1
    if port == @adopt_next@:
        return 1
    if port == @lease_connection_none@:
        return 1
    if port == @lease_row_none@:
        return 1
    if port == @lease_active_type@:
        return 1
    if port == @lease_release_truth@:
        return 1
    return 0

def error_port(port:u64) -> u64:
    if port == @conditional_error_matches@:
        return 1
    if port == @conditional_error_stale@:
        return 1
    if port == @conditional_error_attach@:
        return 1
    if port == @conditional_error_forget@:
        return 1
    if port == @adopt_iterator_error_release@:
        return 1
    if port == @lease_call_unwind@:
        return 1
    if port == @conditional_expression_unwind@:
        return 1
    return 0

def owned_port(mode:u64, port:u64) -> u64:
    if mode == 1:
        if port >= @init_assign@ and port <= @init_assign@:
            return 1
        return 0
    if mode == 2:
        if port >= @execute_connection_same@ and port <= @execute_call@:
            return 1
        return 0
    if mode == 3:
        if port >= @call_transition@ and port <= @call_raise@:
            return 1
        return 0
    if mode == 4:
        if port >= @snapshot_import@ and port <= @snapshot_present_result@:
            return 1
        return 0
    if mode == 5:
        if port >= @validate_flag@ and port <= @validate_result@:
            return 1
        return 0
    if mode == 6:
        if port >= @conditional_import@ and port <= @conditional_expression_unwind@:
            return 1
        return 0
    if mode == 7:
        if port >= @begin_workspace@ and port <= @begin_result@:
            return 1
        return 0
    if mode == 8:
        if port >= @evaluation_import@ and port <= @evaluation_raise@:
            return 1
        return 0
    if mode == 9:
        if port >= @benefit_import@ and port <= @benefit_call@:
            return 1
        return 0
    if mode == 10:
        if port >= @adopt_import@ and port <= @adopt_iterator_error_release@:
            return 1
        return 0
    if mode == 11:
        if port >= @rollback_import@ and port <= @rollback_result@:
            return 1
        return 0
    if mode == 12:
        if port >= @lease_value_import@ and port <= @lease_value_result@:
            return 1
        return 0
    if mode == 13:
        if port >= @acquire_import@ and port <= @acquire_result@:
            return 1
        return 0
    if mode == 14:
        if port >= @lease_import@ and port <= @lease_call_unwind@:
            return 1
        return 0
    if mode == 15:
        if port >= @release_db@ and port <= @release_result@:
            return 1
        return 0
    return 0

def succeeded(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    mode = get(w, 2)
    port = get(w, 3)
    if port == @adopt_iterator@:
        set(w, 8, 1)
    if port == @adopt_iterator_done@ or port == @adopt_iterator_error_release@:
        set(w, 8, 0)
    if port == @conditional_is_dict@:
        set(w, 9, observed)
    if port == @conditional_exact_keys@ or port == @conditional_exact_false@ or port == @conditional_expression_unwind@:
        set(w, 9, 0)
    if port == @lease_call_open@:
        set(w, 9, 1)
    if port == @lease_call_release@ or port == @lease_call_check@ or port == @lease_call_unwind@:
        set(w, 9, 0)
    if mode == 1:
        return mode_1(o, w, observed)
    if mode == 2:
        return mode_2(o, w, observed)
    if mode == 3:
        return mode_3(o, w, observed)
    if mode == 4:
        return mode_4(o, w, observed)
    if mode == 5:
        return mode_5(o, w, observed)
    if mode == 6:
        return mode_6(o, w, observed)
    if mode == 7:
        return mode_7(o, w, observed)
    if mode == 8:
        return mode_8(o, w, observed)
    if mode == 9:
        return mode_9(o, w, observed)
    if mode == 10:
        return mode_10(o, w, observed)
    if mode == 11:
        return mode_11(o, w, observed)
    if mode == 12:
        return mode_12(o, w, observed)
    if mode == 13:
        return mode_13(o, w, observed)
    if mode == 14:
        return mode_14(o, w, observed)
    if mode == 15:
        return mode_15(o, w, observed)
    return refuse(o, w)

def mode_1(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @init_assign@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_2(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @execute_connection_same@:
        if observed == 1:
            return advance(o, w, @execute_call@, 1)
        return advance(o, w, @execute_refuse@, 1)
    if port == @execute_refuse@:
        return advance(o, w, @execute_call@, 1)
    if port == @execute_call@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_3(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @call_transition@:
        return advance(o, w, @call_raise@, 1)
    if port == @call_raise@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_4(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @snapshot_import@:
        return advance(o, w, @snapshot_db@, 1)
    if port == @snapshot_db@:
        return advance(o, w, @snapshot_row@, 1)
    if port == @snapshot_row@:
        return advance(o, w, @snapshot_row_none@, 1)
    if port == @snapshot_row_none@:
        if observed == 1:
            return advance(o, w, @snapshot_absent_call@, 1)
        return advance(o, w, @snapshot_version@, 1)
    if port == @snapshot_absent_call@:
        return advance(o, w, @snapshot_action_zero@, 1)
    if port == @snapshot_version@:
        return advance(o, w, @snapshot_count@, 1)
    if port == @snapshot_count@:
        return advance(o, w, @snapshot_artifact@, 1)
    if port == @snapshot_artifact@:
        return advance(o, w, @snapshot_present_call@, 1)
    if port == @snapshot_present_call@:
        return advance(o, w, @snapshot_action_zero@, 1)
    if port == @snapshot_action_zero@:
        if observed == 1:
            return advance(o, w, @snapshot_absent_result@, 1)
        return advance(o, w, @snapshot_fields@, 1)
    if port == @snapshot_absent_result@:
        return advance(o, w, 0, 6)
    if port == @snapshot_fields@:
        return advance(o, w, @snapshot_present_result@, 1)
    if port == @snapshot_present_result@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_5(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @validate_flag@:
        return advance(o, w, @validate_result@, 1)
    if port == @validate_result@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_6(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @conditional_import@:
        return advance(o, w, @conditional_expected@, 1)
    if port == @conditional_expected@:
        return advance(o, w, @conditional_generation@, 1)
    if port == @conditional_generation@:
        return advance(o, w, @conditional_epoch@, 1)
    if port == @conditional_epoch@:
        return advance(o, w, @conditional_snapshot@, 1)
    if port == @conditional_snapshot@:
        return advance(o, w, @conditional_fields@, 1)
    if port == @conditional_fields@:
        return advance(o, w, @conditional_is_dict@, 1)
    if port == @conditional_is_dict@:
        if observed == 1:
            return advance(o, w, @conditional_exact_keys@, 1)
        return advance(o, w, @conditional_exact_false@, 1)
    if port == @conditional_exact_keys@:
        return advance(o, w, @conditional_call@, 1)
    if port == @conditional_exact_false@:
        return advance(o, w, @conditional_call@, 1)
    if port == @conditional_call@:
        return advance(o, w, @conditional_result@, 1)
    if port == @conditional_result@:
        return advance(o, w, 0, 6)
    if port == @conditional_error_matches@:
        if observed == 1:
            return advance(o, w, @conditional_error_stale@, 1)
        return advance(o, w, 0, 7)
    if port == @conditional_error_stale@:
        if observed == 1:
            return advance(o, w, @conditional_error_attach@, 1)
        return advance(o, w, @conditional_error_forget@, 1)
    if port == @conditional_error_attach@:
        return advance(o, w, @conditional_error_forget@, 1)
    if port == @conditional_error_forget@:
        return advance(o, w, 0, 7)
    if port == @conditional_expression_unwind@:
        return advance(o, w, 0, 7)
    return refuse(o, w)

def mode_7(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @begin_workspace@:
        return advance(o, w, @begin_token@, 1)
    if port == @begin_token@:
        return advance(o, w, @begin_target_none@, 1)
    if port == @begin_target_none@:
        if observed == 1:
            return advance(o, w, @begin_fields_one@, 1)
        return advance(o, w, @begin_fields_two@, 1)
    if port == @begin_fields_one@:
        return advance(o, w, @begin_call_one@, 1)
    if port == @begin_fields_two@:
        return advance(o, w, @begin_call_two@, 1)
    if port == @begin_call_one@:
        return advance(o, w, @begin_result@, 1)
    if port == @begin_call_two@:
        return advance(o, w, @begin_result@, 1)
    if port == @begin_result@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_8(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @evaluation_import@:
        return advance(o, w, @evaluation_first@, 1)
    if port == @evaluation_first@:
        return advance(o, w, @evaluation_second@, 1)
    if port == @evaluation_second@:
        return advance(o, w, @evaluation_third@, 1)
    if port == @evaluation_third@:
        return advance(o, w, @evaluation_outcome@, 1)
    if port == @evaluation_outcome@:
        return advance(o, w, @evaluation_allow@, 1)
    if port == @evaluation_allow@:
        return advance(o, w, @evaluation_transition@, 1)
    if port == @evaluation_transition@:
        return advance(o, w, @evaluation_unhashable@, 1)
    if port == @evaluation_unhashable@:
        if observed == 1:
            return advance(o, w, @evaluation_allow_truth@, 1)
        return advance(o, w, @evaluation_raise@, 1)
    if port == @evaluation_allow_truth@:
        if observed == 1:
            return advance(o, w, @evaluation_membership_allow@, 1)
        return advance(o, w, @evaluation_membership_improved@, 1)
    if port == @evaluation_membership_allow@:
        return advance(o, w, @evaluation_refuse@, 1)
    if port == @evaluation_membership_improved@:
        return advance(o, w, @evaluation_refuse@, 1)
    if port == @evaluation_refuse@:
        return advance(o, w, @evaluation_raise@, 1)
    if port == @evaluation_raise@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_9(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @benefit_import@:
        return advance(o, w, @benefit_call@, 1)
    if port == @benefit_call@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_10(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @adopt_import@:
        return advance(o, w, @adopt_db@, 1)
    if port == @adopt_db@:
        return advance(o, w, @adopt_active@, 1)
    if port == @adopt_active@:
        return advance(o, w, @adopt_plan@, 1)
    if port == @adopt_plan@:
        return advance(o, w, @adopt_initial@, 1)
    if port == @adopt_initial@:
        if observed == 1:
            return advance(o, w, @adopt_insert_slot@, 1)
        return advance(o, w, @adopt_current@, 1)
    if port == @adopt_insert_slot@:
        return advance(o, w, @adopt_insert_baseline@, 1)
    if port == @adopt_insert_baseline@:
        return advance(o, w, @adopt_begin@, 1)
    if port == @adopt_current@:
        return advance(o, w, @adopt_abi@, 1)
    if port == @adopt_abi@:
        return advance(o, w, @adopt_native@, 1)
    if port == @adopt_native@:
        return advance(o, w, @adopt_baseline@, 1)
    if port == @adopt_baseline@:
        return advance(o, w, @adopt_begin@, 1)
    if port == @adopt_begin@:
        return advance(o, w, @adopt_cursor@, 1)
    if port == @adopt_cursor@:
        return advance(o, w, @adopt_iterator@, 1)
    if port == @adopt_iterator@:
        return advance(o, w, @adopt_next@, 1)
    if port == @adopt_next@:
        if observed == 1:
            return advance(o, w, @adopt_iterator_done@, 1)
        return advance(o, w, @adopt_fold@, 1)
    if port == @adopt_fold@:
        return advance(o, w, @adopt_next@, 1)
    if port == @adopt_iterator_done@:
        return advance(o, w, @adopt_final@, 1)
    if port == @adopt_final@:
        return advance(o, w, @adopt_result_fields@, 1)
    if port == @adopt_result_fields@:
        return advance(o, w, @adopt_insert_candidate@, 1)
    if port == @adopt_insert_candidate@:
        return advance(o, w, @adopt_update@, 1)
    if port == @adopt_update@:
        return advance(o, w, @adopt_result@, 1)
    if port == @adopt_result@:
        return advance(o, w, 0, 6)
    if port == @adopt_iterator_error_release@:
        return advance(o, w, 0, 7)
    return refuse(o, w)

def mode_11(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @rollback_import@:
        return advance(o, w, @rollback_db@, 1)
    if port == @rollback_db@:
        return advance(o, w, @rollback_active@, 1)
    if port == @rollback_active@:
        return advance(o, w, @rollback_retained@, 1)
    if port == @rollback_retained@:
        return advance(o, w, @rollback_row_check@, 1)
    if port == @rollback_row_check@:
        return advance(o, w, @rollback_artifact@, 1)
    if port == @rollback_artifact@:
        return advance(o, w, @rollback_native@, 1)
    if port == @rollback_native@:
        return advance(o, w, @rollback_current@, 1)
    if port == @rollback_current@:
        return advance(o, w, @rollback_abi@, 1)
    if port == @rollback_abi@:
        return advance(o, w, @rollback_begin@, 1)
    if port == @rollback_begin@:
        return advance(o, w, @rollback_final@, 1)
    if port == @rollback_final@:
        return advance(o, w, @rollback_result_fields@, 1)
    if port == @rollback_result_fields@:
        return advance(o, w, @rollback_update@, 1)
    if port == @rollback_update@:
        return advance(o, w, @rollback_result@, 1)
    if port == @rollback_result@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_12(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @lease_value_import@:
        return advance(o, w, @lease_value_fields@, 1)
    if port == @lease_value_fields@:
        return advance(o, w, @lease_value_result@, 1)
    if port == @lease_value_result@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_13(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @acquire_import@:
        return advance(o, w, @acquire_db@, 1)
    if port == @acquire_db@:
        return advance(o, w, @acquire_snapshot@, 1)
    if port == @acquire_snapshot@:
        return advance(o, w, @acquire_active@, 1)
    if port == @acquire_active@:
        return advance(o, w, @acquire_native@, 1)
    if port == @acquire_native@:
        return advance(o, w, @acquire_fields@, 1)
    if port == @acquire_fields@:
        return advance(o, w, @acquire_call@, 1)
    if port == @acquire_call@:
        return advance(o, w, @acquire_lease@, 1)
    if port == @acquire_lease@:
        return advance(o, w, @acquire_insert@, 1)
    if port == @acquire_insert@:
        return advance(o, w, @acquire_result@, 1)
    if port == @acquire_result@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def mode_14(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @lease_import@:
        return advance(o, w, @lease_keys@, 1)
    if port == @lease_keys@:
        return advance(o, w, @lease_connection_none@, 1)
    if port == @lease_connection_none@:
        if observed == 1:
            return advance(o, w, @lease_db_store@, 1)
        return advance(o, w, @lease_db_connection@, 1)
    if port == @lease_db_store@:
        return advance(o, w, @lease_row@, 1)
    if port == @lease_db_connection@:
        return advance(o, w, @lease_row@, 1)
    if port == @lease_row@:
        return advance(o, w, @lease_row_none@, 1)
    if port == @lease_row_none@:
        if observed == 1:
            return advance(o, w, @lease_raw_empty@, 1)
        return advance(o, w, @lease_raw_fields@, 1)
    if port == @lease_raw_empty@:
        return advance(o, w, @lease_active_other@, 1)
    if port == @lease_raw_fields@:
        return advance(o, w, @lease_active_type@, 1)
    if port == @lease_active_type@:
        if observed == 1:
            return advance(o, w, @lease_active_int@, 1)
        return advance(o, w, @lease_active_other@, 1)
    if port == @lease_active_int@:
        return advance(o, w, @lease_keys_call@, 1)
    if port == @lease_active_other@:
        return advance(o, w, @lease_keys_call@, 1)
    if port == @lease_keys_call@:
        return advance(o, w, @lease_checked_fields@, 1)
    if port == @lease_checked_fields@:
        return advance(o, w, @lease_artifact@, 1)
    if port == @lease_artifact@:
        return advance(o, w, @lease_claimed@, 1)
    if port == @lease_claimed@:
        return advance(o, w, @lease_call_open@, 1)
    if port == @lease_call_open@:
        return advance(o, w, @lease_release_truth@, 1)
    if port == @lease_release_truth@:
        if observed == 1:
            return advance(o, w, @lease_call_release@, 1)
        return advance(o, w, @lease_call_check@, 1)
    if port == @lease_call_release@:
        return advance(o, w, @lease_result@, 1)
    if port == @lease_call_check@:
        return advance(o, w, @lease_result@, 1)
    if port == @lease_result@:
        return advance(o, w, 0, 6)
    if port == @lease_call_unwind@:
        return advance(o, w, 0, 7)
    return refuse(o, w)

def mode_15(o:mutbuf, w:mutbuf, observed:u64) -> u32:
    port = get(w, 3)
    if port == @release_db@:
        return advance(o, w, @release_lease@, 1)
    if port == @release_lease@:
        return advance(o, w, @release_update@, 1)
    if port == @release_update@:
        return advance(o, w, @release_result@, 1)
    if port == @release_result@:
        return advance(o, w, 0, 6)
    return refuse(o, w)

def valid_state(w:mutbuf) -> u64:
    if get(w, 0) != @STATE_MAGIC@ or get(w, 1) != 1 or first_port(get(w, 2)) == 0:
        return 0
    phase = get(w, 5)
    port = get(w, 3)
    if get(w, 4) == 0 or phase == 0 or phase == 3 or phase > 8:
        return 0
    if get(w, 8) > 1 or get(w, 9) > 1 or get(w, 11) != 0 or get(w, 12) > 1:
        return 0
    if get(w, 2) != 10 and get(w, 8) != 0:
        return 0
    if get(w, 2) != 6 and get(w, 2) != 14 and get(w, 9) != 0:
        return 0
    i = 13
    while i < 24:
        if get(w, i) != 0:
            return 0
        i = i + 1
    if checksum(w) != get(w, 10):
        return 0
    if phase == 1 or phase == 2:
        if owned_port(get(w, 2), port) == 0 or error_port(port) != get(w, 12):
            return 0
    elif port != 0:
        return 0
    if phase == 4 or phase == 6:
        if get(w, 12) != 0:
            return 0
    if phase == 5 or phase == 7:
        if get(w, 12) != 1:
            return 0
    return 1

def advance(o:mutbuf, w:mutbuf, port:u64, phase:u64) -> u32:
    if get(w, 4) == 18446744073709551615:
        return refuse(o, w)
    set(w, 3, port)
    set(w, 4, get(w, 4) + 1)
    set(w, 5, phase)
    seal(w)
    return answer(o, w, 0)

def refuse(o:mutbuf, w:mutbuf) -> u32:
    set(w, 3, 0)
    set(w, 5, 8)
    seal(w)
    return answer(o, w, 1)

def answer(o:mutbuf, w:mutbuf, status:u64) -> u32:
    set(o, 0, @RESULT_MAGIC@)
    set(o, 1, status)
    set(o, 2, get(w, 3))
    set(o, 3, get(w, 4))
    set(o, 4, get(w, 5))
    set(o, 5, get(w, 2))
    set(o, 6, get(w, 12))
    set(o, 7, 0)
    set(o, 8, get(w, 6))
    set(o, 9, get(w, 7))
    set(o, 10, 0)
    set(o, 11, 0)
    return 96

def checksum(w:mutbuf) -> u64:
    value = 1469598103934665603
    i = 0
    while i < 24:
        if i != 10:
            value = ((value << 7) | (value >> 57)) ^ get(w, i)
        i = i + 1
    return value

def seal(w:mutbuf) -> u64:
    value = checksum(w)
    set(w, 10, value)
    return value

def read_word(s:readbuf, index:u64) -> u64:
    value = 0
    i = 0
    while i < 1:
        value = value | (byte(s, index + 0) << (0 * 8))
        value = value | (byte(s, index + 1) << (1 * 8))
        value = value | (byte(s, index + 2) << (2 * 8))
        value = value | (byte(s, index + 3) << (3 * 8))
        value = value | (byte(s, index + 4) << (4 * 8))
        value = value | (byte(s, index + 5) << (5 * 8))
        value = value | (byte(s, index + 6) << (6 * 8))
        value = value | (byte(s, index + 7) << (7 * 8))
        i = i + 1
    return value

def get(w:mutbuf, index:u64) -> u64:
    value = 0
    i = 0
    while i < 1:
        value = value | (byte(w, index * 8 + 0) << (0 * 8))
        value = value | (byte(w, index * 8 + 1) << (1 * 8))
        value = value | (byte(w, index * 8 + 2) << (2 * 8))
        value = value | (byte(w, index * 8 + 3) << (3 * 8))
        value = value | (byte(w, index * 8 + 4) << (4 * 8))
        value = value | (byte(w, index * 8 + 5) << (5 * 8))
        value = value | (byte(w, index * 8 + 6) << (6 * 8))
        value = value | (byte(w, index * 8 + 7) << (7 * 8))
        i = i + 1
    return value

def set(w:mutbuf, index:u64, value:u64) -> u64:
    i = 0
    while i < 1:
        store(w, index * 8 + 0, value >> (0 * 8))
        store(w, index * 8 + 1, value >> (1 * 8))
        store(w, index * 8 + 2, value >> (2 * 8))
        store(w, index * 8 + 3, value >> (3 * 8))
        store(w, index * 8 + 4, value >> (4 * 8))
        store(w, index * 8 + 5, value >> (5 * 8))
        store(w, index * 8 + 6, value >> (6 * 8))
        store(w, index * 8 + 7, value >> (7 * 8))
        i = i + 1
    return value
'''

# Keep the original first byte operation before each fast path. It preserves
# the original argument evaluation, borrow checks and write-permission failure
# before a whole-word access. Short tails continue with the same seven bytes,
# retaining the original partial-store prefix and first failing operation.
# Word operations cost their defined single VM tick. This implementation does
# not claim identical interruptions under arbitrary smaller step budgets.
WORD_FAST_PATHS = {
    '        value = value | (byte(s, index + 0) << (0 * 8))\n': '''        if length(s) - index >= 8:
            return word_load(s, index)
''',
    '        value = value | (byte(w, index * 8 + 0) << (0 * 8))\n': '''        offset = index * 8
        if length(w) - offset >= 8:
            return word_load(w, offset)
''',
    '        store(w, index * 8 + 0, value >> (0 * 8))\n': '''        offset = index * 8
        if length(w) - offset >= 8:
            word_store(w, offset, value)
            return value
''',
}


def _straight_word_helpers(text):
    for name in ('read_word', 'get', 'set'):
        start = text.index('def ' + name + '(')
        end = text.find('\ndef ', start + 1)
        if end < 0:
            end = len(text)
        block = text[start:end]
        head, body = block.split('\n', 1)
        first = '    i = 0\n    while i < 1:\n' if name == 'set' else '    value = 0\n    i = 0\n    while i < 1:\n'
        if not body.startswith(first):
            raise ValueError('Slot single-pass helper shape differs: ' + name)
        body = body[len(first):]
        if not '        i = i + 1\n    return value' in body:
            raise ValueError('Slot single-pass helper shape differs: ' + name)
        body = body.replace('        i = i + 1\n    return value', '    return value', 1)
        lines = body.splitlines(keepends=True)
        body = ''.join((line[4:] if line.startswith('        ') else line for line in lines))
        if name == 'read_word':
            body = body.replace('value = value | (byte(s, index + 0) << (0 * 8))', 'value = byte(s, index + 0)', 1)
        if name == 'get':
            body = body.replace('value = value | (byte(w, index * 8 + 0) << (0 * 8))', 'value = byte(w, index * 8 + 0)', 1)
        if name == 'set':
            body = body.replace('store(w, index * 8 + 0, value >> (0 * 8))', 'store(w, index * 8 + 0, value >> 0)', 1)
        text = text[:start] + head + '\n' + body + text[end:]
    return text


def _bind_initial_word_arguments(fn):
    original_entry = fn['entry']
    names = {p['name'] for p in fn['params']}
    for block in fn['blocks']:
        names.update((p['name'] for p in block['params']))
        names.update((p['name'] for op in block['ops'] for p in op['out']))
    index = max((int(name[1:]) for name in names if name.startswith('v') and name[1:].isdigit())) + 1
    replacements = {p['name']: 'v' + str(index + i) for i, p in enumerate(fn['params'])}
    new_id = 'b' + str(1 + max((int(b['id'][1:]) for b in fn['blocks'])))

    def renamed(value):
        if isinstance(value, str):
            return replacements.get(value, value)
        if isinstance(value, list):
            return [renamed(item) for item in value]
        if isinstance(value, dict):
            return {key: renamed(item) for key, item in value.items()}
        return value
    blocks = renamed(fn['blocks'])
    for block in blocks:
        if block['id'] == original_entry:
            if block['params'] != [dict(p, name=replacements[p['name']]) for p in fn['params']]:
                raise ValueError('Slot entry parameter binding differs')
            block['id'] = new_id
            block['params'] = [dict(p, name=replacements[p['name']]) for p in fn['params']]
        term = block['term']
        edges = [term] if term['op'] == 'jump' else [term['then'], term['else']] if term['op'] == 'branch' else []
        for edge in edges:
            if edge['target'] == original_entry:
                edge['target'] = new_id
    entry = {'id': original_entry, 'params': [dict(parameter) for parameter in fn['params']], 'ops': [], 'term': {'op': 'jump', 'target': new_id, 'args': [p['name'] for p in fn['params']]}}
    fn['blocks'] = [entry, *blocks]
    return fn


def _complete_checksum(text):
    """Execute all twenty-three words directly when the complete state fits.

    This is a new HIA source profile. The remaining short-buffer path is the
    complete original checksum loop and still invokes the retained word helper.
    Every operation in either generated path has its actual interpreter tick.
    """
    start = text.index('def checksum(w:mutbuf) -> u64:\n')
    end = text.index('\ndef seal(', start)
    original = text[start:end]
    header, body = original.split('\n', 1)
    expected = PROTOCOL[PROTOCOL.index('def checksum(w:mutbuf) -> u64:\n'):PROTOCOL.index('\ndef seal(')]
    if original != expected:
        raise ValueError('complete original checksum source changed')
    complete = [header, '    if length(w) >= 192:',
                '        value = 1469598103934665603']
    for index in range(24):
        if index != 10:
            complete.append('        value = ((value << 7) | (value >> 57)) ^ word_load(w, ' + str(index * 8) + ')')
    complete.append('        return value')
    return text[:start] + '\n'.join(complete) + '\n' + body + text[end:]


def _complete_zero_scans(text):
    """Keep short scans while reading complete, fixed ranges as actual words."""
    scans = (
        ('    i = 0\n    while i < 192:\n'
         '        if byte(w, i) != 0:\n'
         '            return 4294967293\n'
         '        i = i + 1\n', range(24), 4294967293),
        ('    i = 13\n    while i < 24:\n'
         '        if get(w, i) != 0:\n'
         '            return 0\n'
         '        i = i + 1\n', range(13, 24), 0),
    )
    for original, indices, refused in scans:
        if text.count(original) != 1:
            raise ValueError('complete original zero-scan source changed')
        complete = ['    if length(w) >= 192:']
        for index in indices:
            complete.extend((
                '        if word_load(w, ' + str(index * 8) + ') != 0:',
                '            return ' + str(refused)))
        complete.append('    else:')
        complete.extend('    ' + line for line in original.splitlines())
        text = text.replace(original, '\n'.join(complete) + '\n')
    return text


def _complete_reserved_request(text):
    """Read only the eight words after the existing exact request-size check."""
    prefix = ('def slot_operations(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n'
              '    if length(s) != 128 or length(o) != 96 or length(w) != 192:\n'
              '        return 4294967293\n')
    original = ('    i = 64\n    while i < 128:\n'
                '        if read_word(s, i) != 0:\n'
                '            return 4294967293\n'
                '        i = i + 8\n')
    if text.count(prefix) != 1 or text.count(original) != 1:
        raise ValueError('complete request range proof changed')
    replacement = []
    for offset in range(64, 128, 8):
        replacement.extend(('    if word_load(s, ' + str(offset) + ') != 0:',
                            '        return 4294967293'))
    return text.replace(original, '\n'.join(replacement) + '\n')


def _complete_state_reader(text):
    """Keep the original validator for short states, with literal full reads."""
    start = text.index('def valid_state(w:mutbuf) -> u64:\n')
    end = text.index('\ndef advance(', start)
    original = text[start:end]
    node = ast.parse(original).body[0]
    class CompleteReads(ast.NodeTransformer):
        count = 0
        def visit_Call(self, call):
            if (isinstance(call.func, ast.Name) and call.func.id == 'get'
                    and len(call.args) == 2 and not call.keywords
                    and isinstance(call.args[0], ast.Name) and call.args[0].id == 'w'
                    and isinstance(call.args[1], ast.Constant)
                    and type(call.args[1].value) is int):
                index = call.args[1].value
                if not 0 <= index < 24:
                    raise ValueError('complete state literal read escaped its range')
                self.count += 1
                return ast.Call(func=ast.Name(id='word_load', ctx=ast.Load()),
                    args=[call.args[0], ast.Constant(value=index * 8)], keywords=[])
            return self.generic_visit(call)
    transform = CompleteReads()
    node = transform.visit(node)
    if transform.count != 20:
        raise ValueError('complete state literal-read inventory changed')
    current = ast.unparse(ast.fix_missing_locations(node))
    header, body = original.split('\n', 1)
    _, complete_body = current.split('\n', 1)
    replacement = (header + '\n    if length(w) >= 192:\n'
        + '\n'.join('    ' + line for line in complete_body.splitlines())
        + '\n' + body)
    return text[:start] + replacement + text[end:]


def _complete_entry_readers(text):
    """Lower literal reads only after the entry's unchanged exact-size guard."""
    start = text.index('def slot_operations(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n')
    end = text.index('\ndef initialize(', start)
    node = ast.parse(text[start:end]).body[0]
    expected = ast.parse(
        'if length(s) != 128 or length(o) != 96 or length(w) != 192:\n'
        '    return 4294967293\n').body[0]
    if ast.dump(node.body[0], include_attributes=False) != ast.dump(expected, include_attributes=False):
        raise ValueError('complete entry buffer extent proof changed')
    class CompleteReads(ast.NodeTransformer):
        count = 0
        def visit_Call(self, call):
            if (isinstance(call.func, ast.Name) and call.func.id in ('get', 'read_word')
                    and len(call.args) == 2 and not call.keywords
                    and isinstance(call.args[0], ast.Name)
                    and isinstance(call.args[1], ast.Constant)
                    and type(call.args[1].value) is int):
                helper, buffer, index = call.func.id, call.args[0].id, call.args[1].value
                offset = index * 8 if helper == 'get' else index
                if (helper, buffer) not in (('get', 'w'), ('read_word', 's')):
                    raise ValueError('complete entry read uses an unproved buffer')
                extent = 192 if buffer == 'w' else 128
                if not 0 <= offset <= extent - 8:
                    raise ValueError('complete entry literal read escaped its range')
                self.count += 1
                return ast.Call(func=ast.Name(id='word_load', ctx=ast.Load()),
                    args=[call.args[0], ast.Constant(value=offset)], keywords=[])
            return self.generic_visit(call)
    transform = CompleteReads()
    node.body[1:] = [transform.visit(statement) for statement in node.body[1:]]
    if transform.count != 22:
        raise ValueError('complete entry literal-read inventory changed')
    return text[:start] + ast.unparse(ast.fix_missing_locations(node)) + '\n' + text[end:]


def source_program(*, word_memory=True):
    if type(word_memory) is not bool:
        raise ValueError('Slot word-memory authoring selection must be an exact bool')
    text = PROTOCOL
    if word_memory:
        for first_byte, fast_path in WORD_FAST_PATHS.items():
            if text.count(first_byte) != 1:
                raise ValueError('Slot original first-byte operation changed')
            text = text.replace(first_byte, first_byte + fast_path)
    values = {**PORT, 'REQUEST_MAGIC': REQUEST_MAGIC, 'RESULT_MAGIC': RESULT_MAGIC,
              'STATE_MAGIC': STATE_MAGIC, 'MAX_PORT': len(PORTS)}
    source = re.sub(r'@([A-Za-z_][A-Za-z_0-9]*)@', lambda match: str(values[match[1]]), text)
    return _complete_entry_readers(_complete_state_reader(_complete_reserved_request(
        _complete_zero_scans(_complete_checksum(_straight_word_helpers(source)))))) if word_memory else source


class SlotBuilder(ContextBuilder):
    def expr(self, node):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == 'word_store'):
            if len(node.args) != 3 or node.keywords:
                raise ValueError('Slot word store requires exactly three ordered operands')
            args = [self.expr(value) for value in node.args]
            return self.op('buffer.store.u64.le',
                           [args[0], self.cast(args[1], 'usize'), self.cast(args[2], 'u64')])
        return super().expr(node)


def document(*, word_memory=True):
    nodes = ast.parse(source_program(word_memory=word_memory)).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = SlotBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
                          'params': [builder.param(value) for value in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    document = compact_authoring_cfg({'schema': 'hepta.hia.program.v9' if word_memory else 'hepta.hia.program.v8',
                                  'module': 'slot_operations', 'functions': functions})
    if word_memory:
        # The old loop's first edge bound every argument before scalar work.
        # Keep that boundary explicitly while removing the loop itself.
        word_functions = {names[name] for name in ('read_word', 'get', 'set')}
        for function in document['functions']:
            if function['name'] in word_functions:
                _bind_initial_word_arguments(function)
    return document


if __name__ == '__main__':
    path = ROOT / SOURCE_NAME
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)
