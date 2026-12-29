"""Author the native Worker installation owner and its checked source DAG executor.

The development generator reuses the complete native Store release semantics.
Installation invokes only the emitted HIA policies and mechanical Linux adapter.
"""
from pathlib import Path
import argparse,ast,copy,json,re,struct,subprocess,tempfile
from hashlib import sha256
from tools import generate_hia_release_owner as base
from tools.generate_hia_artifact_publication import document
from hepta.hia_agent_assembly import render_assembly
ROOT=Path(__file__).resolve().parents[1]
STAGES=('helpers','report','execution_observation','core_lowering','core_emitter','byte_wrapper','machine_object','profile','identity','read','readonly','native','evaluate_replay','evaluate_intake','evaluate_full','entry','service_slot_lease')

WORKER_POLICY = 'def worker_options(s:readbuf, w:mutbuf, at:u64) -> u64:\n    if at > length(s) or length(s) - at < 72 or uint(s, at) != W_MAGIC_OPTIONS:\n        return 0\n    fd = uint(s, at + 8)\n    size = uint(s, at + 16)\n    if fd < 3 or fd > 2147483647 or uint(s, at + 24) > 1 or size < 8 or size > 131304 or at + 64 + size + choose(uint(s, at + 24) == 1, 48, 0) != length(s):\n        return 0\n    i = 0\n    while i < 10:\n        if fd == uint(s, 24 + i * 8):\n            return 0\n        i = i + 1\n    roots = at + 64\n    count = uint(s, roots)\n    if count > 32:\n        return 0\n    end = roots + size\n    cursor = roots + 8\n    i = 0\n    while i < count:\n        if cursor > end or end - cursor < 8:\n            return 0\n        n = uint(s, cursor)\n        cursor = cursor + 8\n        if n == 0 or n > 4095 or n > end - cursor:\n            return 0\n        if worker_utf8(s, cursor, n) == 0:\n            return 0\n        cursor = cursor + n\n        i = i + 1\n    if cursor != end:\n        return 0\n    put(w, 1800616, uint(s, at + 24))\n    if uint(s, at + 24) == 1:\n        config = uint(s, end + 8)\n        if uint(s, end) != W_MAGIC_CONFIG or config < 3 or config > 2147483647 or config == fd:\n            return 0\n        i = 0\n        while i < 10:\n            if config == uint(s, 24 + i * 8):\n                return 0\n            i = i + 1\n        put(w, 1800600, config)\n        put(w, 1800624, end + 16)\n    put(w, 1800008, at)\n    put(w, 1800016, fd)\n    return 1\n\ndef worker_utf8(s:readbuf, at:u64, size:u64) -> u64:\n    i = 0\n    while i < size:\n        c = byte(s, at + i)\n        if c == 0:\n            return 0\n        if c < 128:\n            i = i + 1\n        else:\n            n = 0\n            if c >= 194 and c <= 223:\n                n = 1\n            elif c >= 224 and c <= 239:\n                n = 2\n            elif c >= 240 and c <= 244:\n                n = 3\n            if n == 0 or n >= size - i:\n                return 0\n            second = byte(s, at + i + 1)\n            if (c == 224 and second < 160) or (c == 237 and second > 159) or (c == 240 and second < 144) or (c == 244 and second > 143):\n                return 0\n            j = 1\n            while j <= n:\n                value = byte(s, at + i + j)\n                if value < 128 or value > 191:\n                    return 0\n                j = j + 1\n            i = i + n + 1\n    return 1\n\ndef worker_admission(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if failed(r):\n        return finish(o, w, 65)\n    if phase == 60:\n        if getn(w, 1224, 4) & 61440 != 32768 or get(w, 1248) == 0 or get(w, 1248) > 536870912:\n            return finish(o, w, 65)\n        put(w, 1800024, get(w, 1248))\n        return call(o, w, 61, 72, get(w, 1800016), 1034, 0, 0, 0, 0, 0)\n    if phase == 61:\n        if r & 15 != 15:\n            return finish(o, w, 65)\n        return hash_view(o, w, get(w, 1800016), 0, get(w, 1800024), 62)\n    if phase == 62:\n        if same_input(s, w, get(w, 1800008) + 32, 4096, 32) == 0:\n            return finish(o, w, 65)\n        copyw(w, 1800032, 4096, 32)\n        hex_digest(w, 1800064)\n        store(w, 1800128, 0)\n        if get(w, 1800616) == 1:\n            return call(o, w, 63, 5, get(w, 1800600), 1200, 0, 0, 0, 0, 12)\n        return call(o, w, 20, 8, uint(s, 32), 0, 0, 0, 0, 0, 0)\n    if phase == 63:\n        if getn(w, 1224, 4) & 61440 != 32768 or get(w, 1248) == 0 or get(w, 1248) > 9223372036854775807:\n            return finish(o, w, 65)\n        put(w, 1800608, get(w, 1248))\n        return call(o, w, 64, 72, get(w, 1800600), 1034, 0, 0, 0, 0, 0)\n    if phase == 64:\n        if r & 15 != 15:\n            return finish(o, w, 65)\n        return hash_view(o, w, get(w, 1800600), 0, get(w, 1800608), 65)\n    if phase == 65:\n        if same_input(s, w, get(w, 1800624), 4096, 32) == 0:\n            return finish(o, w, 65)\n        return call(o, w, 20, 8, uint(s, 32), 0, 0, 0, 0, 0, 0)\n    return finish(o, w, 65)\n\ndef worker_business(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if (phase >= 7100 and phase < 7140) or (phase >= 7300 and phase < 7310):\n        return worker_configuration(s, o, w, phase, r)\n    if phase >= 7140 and phase < 7210:\n        return worker_roots(s, o, w, phase, r)\n    if phase >= 7040 and phase < 7070:\n        return worker_controller(s, o, w, phase, r)\n    if failed(r):\n        return finish(o, w, 74)\n    if phase == 7000:\n        return call(o, w, 7001, 257, uint(s, 96), W_C_PACKAGE, 655360, 0, 0, 0, 12)\n    if phase == 7001:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1800136, r)\n        return call(o, w, 7002, 5, r, 1200, 0, 0, 0, 0, 12)\n    if phase == 7002:\n        if getn(w, 1224, 4) & 61440 != 32768 or get(w, 1248) != get(w, 1800024):\n            return finish(o, w, 65)\n        return hash_view(o, w, get(w, 1800136), 0, get(w, 1800024), 7003)\n    if phase == 7003:\n        if same(w, 1800032, 4096, 32) == 0:\n            return finish(o, w, 65)\n        return call(o, w, 7004, 3, get(w, 1800136), 0, 0, 0, 0, 0, 0)\n    if phase == 7004:\n        return call(o, w, 7005, 258, uint(s, 96), W_C_STORE, 448, 0, 0, 0, 12)\n    if phase == 7005:\n        return call(o, w, 7006, 257, uint(s, 96), W_C_STORE, 720896, 0, 0, 0, 12)\n    if phase == 7006:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1800144, r)\n        put(w, 1800200, r)\n        put(w, 1800240, 1)\n        put(w, 1800248, r)\n        return call(o, w, 7007, 72, get(w, 1800016), 0, 3, 0, 0, 0, 0)\n    if phase == 7007:\n        if r < 3:\n            return finish(o, w, 74)\n        return launch(o, w, get(w, 1530056), r, 32, 3, 7008)\n    if phase == 7008:\n        return call(o, w, 7009, 3, get(w, 144), 0, 0, 0, 0, 0, 0)\n    if phase == 7009:\n        return call(o, w, 7010, 72, get(w, 1800016), 0, 3, 0, 0, 0, 0)\n    if phase == 7010:\n        if r < 3:\n            return finish(o, w, 74)\n        return launch(o, w, get(w, 1530056), r, 33, 3, 7011)\n    if phase == 7011:\n        return call(o, w, 7040, 3, get(w, 144), 0, 0, 0, 0, 0, 0)\n    if phase == 7012:\n        copy(s, w, 6144, get(w, 1800008) + 32, 32)\n        return seal_buffer(o, w, 6144, 32, 7013)\n    if phase == 7013:\n        if worker_register(w, W_C_PACKAGE_PIN, W_L_PACKAGE_PIN) == 0:\n            return finish(o, w, 65)\n        return call(o, w, 7014, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)\n    if phase == 7014:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1800152, r)\n        return call(o, w, 7015, 1, r, get(w, 88), uint(s, 112), 0, 0, 0, 4)\n    if phase == 7015:\n        if r != uint(s, 112):\n            return finish(o, w, 74)\n        return call(o, w, 7016, 72, get(w, 1800152), 1033, 15, 0, 0, 0, 0)\n    if phase == 7016:\n        put(w, 144, get(w, 1800152))\n        put(w, 152, uint(s, 112))\n        if worker_register(w, W_C_INVENTORY, W_L_INVENTORY) == 0:\n            return finish(o, w, 65)\n        put(w, 144, get(w, 1800688))\n        put(w, 152, get(w, 1800696))\n        return resume(s, o, w, 7017)\n    if phase == 7017:\n        if worker_register(w, W_C_ROOTS, W_L_ROOTS) == 0:\n            return finish(o, w, 65)\n        return resume(s, o, w, 7019)\n    if phase == 7019:\n        put(w, 1800000, 1)\n        put(w, 1519984, N_DAGS)\n        return resume(s, o, w, 5000)\n    if phase == 7800:\n        if get(w, 1800616) == 1 and get(w, 1800744) == 0:\n            return resume(s, o, w, 7300)\n        return resume(s, o, w, 7200)\n    if phase == 7801:\n        return call(o, w, 7802, 74, uint(s, 96), 0, 0, 0, 0, 0, 0)\n    if phase == 7802:\n        return call(o, w, 7803, 74, uint(s, 88), 0, 0, 0, 0, 0, 0)\n    if phase == 7803:\n        return resume(s, o, w, 7810)\n    return finish(o, w, 65)\n\ndef worker_register(w:mutbuf, name:u64, size:u64) -> u64:\n    if size == 0 or size > 127 or get(w, 1599904) >= 768 or get(w, 144) < 3 or get(w, 152) > 67108864:\n        return 0\n    i = 0\n    while i < get(w, 1599904):\n        row = 1600000 + i * 160\n        if get(w, row + 16) == size and same(w, row + 32, name, size) == 1:\n            return 0\n        i = i + 1\n    row = 1600000 + get(w, 1599904) * 160\n    put(w, row, get(w, 144))\n    put(w, row + 8, get(w, 152))\n    put(w, row + 16, size)\n    copyw(w, row + 32, name, size)\n    put(w, 1599904, get(w, 1599904) + 1)\n    return 1\n\ndef worker_operation_arg(w:mutbuf, at:u64, operation:u64) -> u64:\n    at = arg(w, at, choose(operation == 32, W_C_INSTALL, W_C_VERIFY), choose(operation == 32, 7, 6))\n    copyw(w, 62000, W_C_FD, 3)\n    size = decimal(w, 62003, get(w, 1800200))\n    at = arg(w, at, 62000, size - 62000)\n    return arg(w, at, 1800064, 64)\n\ndef worker_controller(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if failed(r):\n        return finish(o, w, 74)\n    if phase == 7040:\n        return call(o, w, 7041, 257, get(w, 1800144), 1800064, 720896, 0, 0, 0, 12)\n    if phase == 7041:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1800456, r)\n        return call(o, w, 7042, 258, uint(s, 96), W_C_CONTROLLER_DIR, 448, 0, 0, 0, 12)\n    if phase == 7042:\n        return call(o, w, 7043, 257, uint(s, 96), W_C_CONTROLLER_DIR, 720896, 0, 0, 0, 12)\n    if phase == 7043:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1800464, r)\n        return call(o, w, 7044, 258, uint(s, 40), W_C_CONTROLLER_WORK, 448, 0, 0, 0, 12)\n    if phase == 7044:\n        return call(o, w, 7045, 257, uint(s, 40), W_C_CONTROLLER_WORK, 720896, 0, 0, 0, 12)\n    if phase == 7045:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1800472, r)\n        if worker_product(w, W_C_CONTROLLER, W_L_CONTROLLER) == 0:\n            return finish(o, w, 65)\n        put(w, 1800512, get(w, 1800400))\n        i = 0\n        while i < W_CONTROLLER_REQUEST_BYTES:\n            store(w, 1900000 + i, 0)\n            i = i + 1\n        put(w, 1900000, W_MAGIC_CONTROLLER)\n        put(w, 1900016, uint(s, 16))\n        put(w, 1900024, get(w, 1800456))\n        put(w, 1900032, get(w, 1800464))\n        put(w, 1900040, get(w, 1800472))\n        put(w, 1900048, uint(s, 48))\n        put(w, 1900072, W_CONTROLLER_ROLE_COUNT)\n        put(w, 1800480, 0)\n        return resume(s, o, w, 7046)\n    if phase == 7046:\n        index = get(w, 1800480)\n        if index == W_CONTROLLER_INPUT_COUNT:\n            put(w, 1800240, 6)\n            i = 0\n            while i < 6:\n                put(w, 1800248 + i * 8, get(w, 1900024 + i * 8))\n                i = i + 1\n            return seal_buffer(o, w, 1900000, W_CONTROLLER_REQUEST_BYTES, 7060)\n        if index == 0:\n            return hash_view(o, w, uint(s, 48), 0, get(w, 3000), 7047)\n        row = 1812400 + (index - 1) * 16\n        if worker_product(w, get(w, row), get(w, row + 8)) == 0:\n            return finish(o, w, 65)\n        if index == 1:\n            put(w, 1900056, get(w, 1800400))\n        elif index == 2:\n            put(w, 1900064, get(w, 1800400))\n        return hash_view(o, w, get(w, 1800400), 0, get(w, 1800408), 7047)\n    if phase == 7047:\n        copyw(w, 1900128 + get(w, 1800480) * 32, 4096, 32)\n        put(w, 1800480, get(w, 1800480) + 1)\n        return resume(s, o, w, 7046)\n    if phase == 7060:\n        return launch(o, w, get(w, 1800512), get(w, 144), 0, 3, 7061)\n    if phase == 7061:\n        if get(w, 152) != 96:\n            return finish(o, w, 65)\n        return reading(o, w, get(w, 144), 1900000, 96, 0, 7062)\n    if phase == 7062:\n        if get(w, 1900000) != W_MAGIC_CONTROLLER_OK or get(w, 1900008) != 26 or get(w, 1900016) != W_CONTROLLER_FILE_COUNT or get(w, 1900088) != 0:\n            return finish(o, w, 65)\n        put(w, 1800800, get(w, 144))\n        return resume(s, o, w, 7012)\n    return finish(o, w, 65)\n\ndef worker_product(w:mutbuf, name:u64, size:u64) -> u64:\n    row = find_product(w, name, size)\n    if row != 0:\n        put(w, 1800400, get(w, row))\n        put(w, 1800408, get(w, row + 8))\n        return 1\n    i = 0\n    while i < get(w, 1599904):\n        row = 1600000 + i * 160\n        if get(w, row + 16) == size and same(w, row + 32, name, size) == 1:\n            put(w, 1800400, get(w, row))\n            put(w, 1800408, get(w, row + 8))\n            return 1\n        i = i + 1\n    i = 0\n    while i < 8:\n        row = C_RESOURCE_TABLE + i * 32\n        if get(w, row + 24) == size and same(w, get(w, row + 16), name, size) == 1:\n            put(w, 1800400, get(w, 320000 + i * 16))\n            put(w, 1800408, get(w, 320008 + i * 16))\n            return 1\n        i = i + 1\n    return 0\n\ndef worker_configuration(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if failed(r):\n        return finish(o, w, 74)\n    if phase == 7100:\n        at = get(w, 1800008)\n        copy(s, w, 1840000, at + 64, uint(s, at + 16))\n        return seal_buffer(o, w, 1840000, uint(s, at + 16), 7101)\n    if phase == 7101:\n        put(w, 1800640, get(w, 144))\n        put(w, 1800648, get(w, 152))\n        if get(w, 1800616) == 0:\n            put(w, 1800672, get(w, 144))\n            put(w, 1800680, get(w, 152))\n            return resume(s, o, w, 7140)\n        return capture_request(o, w, capture_kit(s, w, C_FILTER_POLICY, L_FILTER_POLICY, W_C_CONFIG_PACKER, W_L_CONFIG_PACKER, MAGIC_KIT), 7102)\n    if phase == 7102:\n        return launch(o, w, get(w, 120), get(w, 144), 3, 0, 7103)\n    if phase == 7103:\n        put(w, 1800664, get(w, 144))\n        return call(o, w, 7104, 91, get(w, 144), 320, 0, 0, 0, 0, 0)\n    if phase == 7104:\n        at = capture_begin(s, w, MAGIC_MULTI, 3)\n        at = capture_relative(s, w, at, W_C_CONFIG_POLICY, W_L_CONFIG_POLICY, W_C_CONFIG_ALIAS, W_L_CONFIG_ALIAS)\n        if at != 0:\n            at = capture_relative(s, w, at, W_C_CONFIG_JSON, W_L_CONFIG_JSON, W_C_CONFIG_JSON, W_L_CONFIG_JSON)\n        if at != 0:\n            at = capture_relative(s, w, at, C_SHA_SOURCE, L_SHA_SOURCE, C_SHA_SOURCE, L_SHA_SOURCE)\n        return capture_request(o, w, choose(at == 0, 0, at - 393216), 7105)\n    if phase == 7105:\n        return launch(o, w, get(w, 1800664), get(w, 144), 3, 0, 7106)\n    if phase == 7106:\n        if get(w, 152) < 224:\n            return finish(o, w, 65)\n        put(w, 992, get(w, 144))\n        put(w, 1016, get(w, 152))\n        put(w, 1000, 3)\n        put(w, 176, W_C_CONFIG_PRODUCT)\n        put(w, 184, W_L_CONFIG_PRODUCT)\n        return reading(o, w, get(w, 144), 546816, 48, get(w, 152) - 48, 7107)\n    if phase == 7107:\n        if member_footer(w) == 0:\n            return finish(o, w, 65)\n        return reading(o, w, get(w, 992), 49152, 176, 0, 7108)\n    if phase == 7108:\n        if elf_header(w, get(w, 160)) == 0:\n            return finish(o, w, 65)\n        return extract_code(o, w, get(w, 992), get(w, 160), 7109)\n    if phase == 7109:\n        put(w, 1800656, get(w, 144))\n        return call(o, w, 7110, 3, get(w, 992), 0, 0, 0, 0, 0, 0)\n    if phase == 7110:\n        return call(o, w, 7111, 3, get(w, 1800664), 0, 0, 0, 0, 0, 0)\n    if phase == 7111:\n        worker_config_frame(s, w, 1)\n        return seal_buffer(o, w, 1900000, 192, 7112)\n    if phase == 7112:\n        return launch(o, w, get(w, 1800656), get(w, 144), 0, 3, 7113)\n    if phase == 7113:\n        if get(w, 152) < 8 or get(w, 152) > 131304:\n            return finish(o, w, 65)\n        put(w, 1800672, get(w, 144))\n        put(w, 1800680, get(w, 152))\n        return resume(s, o, w, 7140)\n    if phase == 7300:\n        worker_config_frame(s, w, 3)\n        return seal_buffer(o, w, 1900000, 192, 7301)\n    if phase == 7301:\n        return launch(o, w, get(w, 1800656), get(w, 144), 0, 3, 7302)\n    if phase == 7302:\n        if get(w, 152) != 96:\n            return finish(o, w, 65)\n        return reading(o, w, get(w, 144), 1900000, 96, 0, 7303)\n    if phase == 7303:\n        if get(w, 1900000) != W_MAGIC_CONFIG_OK or get(w, 1900008) != 1 or get(w, 1900016) == 0 or get(w, 1900088) != 0:\n            return finish(o, w, 65)\n        copyw(w, 1800768, 1900056, 32)\n        put(w, 1800752, get(w, 144))\n        if worker_product(w, W_C_PROFILE, W_L_PROFILE) == 0:\n            return finish(o, w, 65)\n        return hash_view(o, w, get(w, 1800400), 0, get(w, 1800408), 7304)\n    if phase == 7304:\n        if same(w, 1800768, 4096, 32) == 0:\n            return finish(o, w, 65)\n        return call(o, w, 7305, 3, get(w, 1800752), 0, 0, 0, 0, 0, 0)\n    if phase == 7305:\n        put(w, 1800744, 1)\n        return resume(s, o, w, 7800)\n    return finish(o, w, 65)\n\ndef worker_config_frame(s:readbuf, w:mutbuf, mode:u64) -> u64:\n    i = 0\n    while i < 192:\n        store(w, 1900000 + i, 0)\n        i = i + 1\n    put(w, 1900000, W_MAGIC_CONFIG_REQUEST)\n    put(w, 1900008, mode)\n    put(w, 1900024, uint(s, 16))\n    put(w, 1900032, get(w, 1800600))\n    put(w, 1900040, get(w, 1800640))\n    copy(s, w, 1900128, get(w, 1800624), 32)\n    put(w, 1800240, 2)\n    put(w, 1800248, get(w, 1800600))\n    put(w, 1800256, get(w, 1800640))\n    if mode == 2 or mode == 3:\n        put(w, 1900048, uint(s, 96))\n        put(w, 1900056, uint(s, 48))\n        copy(s, w, 1900160, 128, 32)\n        put(w, 1800240, 4)\n        put(w, 1800264, uint(s, 96))\n        put(w, 1800272, uint(s, 48))\n    if mode == 3:\n        put(w, 1900064, get(w, 1800800))\n        put(w, 1800240, 5)\n        put(w, 1800280, get(w, 1800800))\n    return 0\n\ndef worker_roots(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if failed(r):\n        return finish(o, w, 65)\n    if phase == 7140 or phase == 7200:\n        put(w, 1830032, choose(phase == 7200, 1, 0))\n        return reading(o, w, get(w, 1800672), 1840000, get(w, 1800680), 0, 7141)\n    if phase == 7141:\n        if worker_roots_shape(w) == 0:\n            return finish(o, w, 65)\n        put(w, 1830000, get(w, 1840000))\n        put(w, 1830008, 0)\n        put(w, 1830016, 1840008)\n        put(w, 1830024, 8)\n        if get(w, 1830032) == 0:\n            put(w, 3145728, get(w, 1840000))\n        return resume(s, o, w, 7142)\n    if phase == 7142:\n        i = get(w, 1830008)\n        if i == get(w, 1830000):\n            if get(w, 1830032) == 1:\n                return audit_start(s, o, w, 7801)\n            return seal_buffer(o, w, 3145728, get(w, 1830024), 7154)\n        at = get(w, 1830016)\n        size = get(w, at)\n        copyw(w, 1980000, at + 8, size)\n        store(w, 1980000 + size, 0)\n        put(w, 1830016, at + 8 + size)\n        return call(o, w, 7143, 257, 18446744073709551516, 1980000, 2686976, 0, 0, 0, 12)\n    if phase == 7143:\n        if r < 3:\n            return finish(o, w, 65)\n        put(w, 1830040, r)\n        return call(o, w, 7144, 5, r, 1200, 0, 0, 0, 0, 12)\n    if phase == 7144:\n        if getn(w, 1224, 4) & 61440 != 16384:\n            return finish(o, w, 65)\n        row = 1824000 + get(w, 1830008) * 32\n        if get(w, 1830032) == 1:\n            if get(w, row + 8) != get(w, 1200) or get(w, row + 16) != get(w, 1208):\n                return finish(o, w, 65)\n        else:\n            put(w, row, get(w, 1830040))\n            put(w, row + 8, get(w, 1200))\n            put(w, row + 16, get(w, 1208))\n            put(w, row + 24, get(w, 1830024))\n        copyw(w, 1985000, W_C_PROC_FD, W_L_PROC_FD)\n        size = decimal(w, 1985000 + W_L_PROC_FD, get(w, 1830040))\n        store(w, size, 0)\n        return call(o, w, 7145, 89, 1985000, 1990000, 4096, 0, 0, 0, 15)\n    if phase == 7145:\n        if r == 0 or r > 4095 or byte(w, 1990000) != 47 or worker_utf8_state(w, 1990000, r) == 0:\n            return finish(o, w, 65)\n        put(w, 1830056, r)\n        store(w, 1990000 + r, 0)\n        row = 1824000 + get(w, 1830008) * 32\n        at = 3145728 + get(w, row + 24)\n        if get(w, 1830032) == 1:\n            if get(w, at) != r or same(w, at + 8, 1990000, r) == 0:\n                return finish(o, w, 65)\n            return call(o, w, 7152, 3, get(w, 1830040), 0, 0, 0, 0, 0, 0)\n        put(w, at, r)\n        copyw(w, at + 8, 1990000, r)\n        put(w, 1830024, get(w, 1830024) + 8 + r)\n        return call(o, w, 7146, 257, 18446744073709551516, 1990000, 2686976, 0, 0, 0, 12)\n    if phase == 7146:\n        if r < 3:\n            return finish(o, w, 65)\n        put(w, 1830064, r)\n        return call(o, w, 7147, 5, r, 1200, 0, 0, 0, 0, 12)\n    if phase == 7147:\n        row = 1824000 + get(w, 1830008) * 32\n        if get(w, row + 8) != get(w, 1200) or get(w, row + 16) != get(w, 1208) or getn(w, 1224, 4) & 61440 != 16384:\n            return finish(o, w, 65)\n        return call(o, w, 7152, 3, get(w, 1830064), 0, 0, 0, 0, 0, 0)\n    if phase == 7152:\n        put(w, 1830008, get(w, 1830008) + 1)\n        return resume(s, o, w, 7142)\n    if phase == 7154:\n        put(w, 1800688, get(w, 144))\n        put(w, 1800696, get(w, 152))\n        return resume(s, o, w, 1014)\n    return finish(o, w, 65)\n\ndef worker_roots_shape(w:mutbuf) -> u64:\n    if get(w, 1800680) < 8 or get(w, 1800680) > 131304:\n        return 0\n    end = 1840000 + get(w, 1800680)\n    count = get(w, 1840000)\n    if count > 32:\n        return 0\n    at = 1840008\n    i = 0\n    while i < count:\n        if at > end or end - at < 8:\n            return 0\n        size = get(w, at)\n        at = at + 8\n        if size == 0 or size > 4095 or size > end - at or worker_utf8_state(w, at, size) == 0:\n            return 0\n        at = at + size\n        i = i + 1\n    return choose(at == end, 1, 0)\n\ndef worker_memory_limit(w:mutbuf) -> u64:\n    if get(w, 1800656) >= 3:\n        if get(w, 520) == get(w, 1800656):\n            return 0\n    return 2147483648\n\ndef worker_utf8_state(w:mutbuf, at:u64, size:u64) -> u64:\n    i = 0\n    while i < size:\n        c = byte(w, at + i)\n        if c == 0:\n            return 0\n        if c < 128:\n            i = i + 1\n        else:\n            n = 0\n            if c >= 194 and c <= 223:\n                n = 1\n            elif c >= 224 and c <= 239:\n                n = 2\n            elif c >= 240 and c <= 244:\n                n = 3\n            if n == 0 or n >= size - i:\n                return 0\n            second = byte(w, at + i + 1)\n            if (c == 224 and second < 160) or (c == 237 and second > 159) or (c == 240 and second < 144) or (c == 244 and second > 143):\n                return 0\n            j = 1\n            while j <= n:\n                value = byte(w, at + i + j)\n                if value < 128 or value > 191:\n                    return 0\n                j = j + 1\n            i = i + n + 1\n    return 1\n\ndef worker_result(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if failed(r):\n        return finish(o, w, 74)\n    if phase == 7810:\n        copy(s, w, 1980000, 288, uint(s, 104))\n        store(w, 1980000 + uint(s, 104), 0)\n        return call(o, w, 7811, 262, uint(s, 88), 1980000, 1200, 256, 0, 0, 60)\n    if phase == 7811:\n        if same(w, 1200, 2624, 16) == 0 or getn(w, 1224, 4) & 61440 != 16384:\n            return finish(o, w, 65)\n        return capture_request(o, w, capture_kit(s, w, W_C_RESULT_POLICY, W_L_RESULT_POLICY, C_PACKER_ROLE, L_PACKER_ROLE, MAGIC_KIT), 7812)\n    if phase == 7812:\n        return launch(o, w, get(w, 120), get(w, 144), 3, 0, 7813)\n    if phase == 7813:\n        put(w, 1832000, get(w, 144))\n        return call(o, w, 7814, 91, get(w, 144), 320, 0, 0, 0, 0, 0)\n    if phase == 7814:\n        copyw(w, 1985000, W_C_PROC_FD, W_L_PROC_FD)\n        end = decimal(w, 1985000 + W_L_PROC_FD, uint(s, 96))\n        store(w, end, 0)\n        return call(o, w, 7815, 89, 1985000, 1990000, 4096, 0, 0, 0, 15)\n    if phase == 7815:\n        if r < 2 or r > 4095 or byte(w, 1990000) != 47:\n            return finish(o, w, 65)\n        return seal_buffer(o, w, 1990000, r, 7816)\n    if phase == 7816:\n        put(w, 1832008, get(w, 144))\n        put(w, 1832016, get(w, 152))\n        put(w, 6144, get(w, 1800616))\n        return seal_buffer(o, w, 6144, 8, 7817)\n    if phase == 7817:\n        put(w, 1832024, get(w, 144))\n        view(w, 0, get(w, 1832008), 0, get(w, 1832016))\n        i = 0\n        while i < 9:\n            if worker_result_view(w, i) == 0:\n                return finish(o, w, 65)\n            i = i + 1\n        view(w, 10, get(w, 1800800), 0, 96)\n        view(w, 11, get(w, 1832024), 0, 8)\n        put(w, 6144, W_MAGIC_RESULT)\n        put(w, 6152, 8)\n        put(w, 6160, 0)\n        put(w, 6168, 12)\n        return framed(o, w, 6144, 32, 330000, 12, 7818)\n    if phase == 7818:\n        return launch(o, w, get(w, 1832000), get(w, 144), 3, 0, 7819)\n    if phase == 7819:\n        if get(w, 152) < 2 or get(w, 152) > 262144:\n            return finish(o, w, 65)\n        return copying(o, w, get(w, 144), 1, 0, get(w, 152), 7820)\n    if phase == 7820:\n        return finish(o, w, 0)\n    return finish(o, w, 65)\n\ndef worker_result_view(w:mutbuf, index:u64) -> u64:\n    entry = 1812800 + index * 16\n    name = get(w, entry)\n    size = get(w, entry + 8)\n    i = 0\n    while i < get(w, 1599904):\n        row = 1600000 + i * 160\n        if get(w, row + 16) == size and same(w, row + 32, name, size) == 1:\n            view(w, index + 1, get(w, row), 0, get(w, row + 8))\n            return 1\n        i = i + 1\n    return 0\n'

WORKER_DAG = 'def worker_path(w:mutbuf) -> u64:\n    name = get(w, 1500072)\n    size = get(w, 1500080)\n    if size == 0 or size > 127 or get(w, 1599904) >= 768 or byte(w, name) == 47 or byte(w, name + size - 1) == 47:\n        return 0\n    i = 0\n    start = 0\n    while i <= size:\n        if i == size or byte(w, name + i) == 47:\n            count = i - start\n            if count == 0 or (count == 1 and byte(w, name + start) == 46) or (count == 2 and byte(w, name + start) == 46 and byte(w, name + start + 1) == 46):\n                return 0\n            start = i + 1\n        elif plain(byte(w, name + i)) == 0:\n            return 0\n        i = i + 1\n    if size >= 6 and getn(w, name, 6) == 52112758109299:\n        return 0\n    i = 0\n    while i < get(w, 1599904):\n        row = 1600000 + i * 160\n        if get(w, row + 16) == size and same(w, row + 32, name, size) == 1:\n            return 0\n        i = i + 1\n    copyw(w, 1820400, name, size)\n    store(w, 1820400 + size, 0)\n    put(w, 1820032, 0)\n    put(w, 1820040, size)\n    return 1\n\ndef worker_publish(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if phase != 5905 and failed(r):\n        return finish(o, w, 74)\n    if phase == 5900:\n        row = dag_handle(w, dag_arg(w, 0))\n        mode = dag_arg(w, 1)\n        if get(w, 1500064) != 3 or row == 0 or (mode != 256 and mode != 320) or worker_path(w) == 0:\n            return finish(o, w, 65)\n        put(w, 1820000, mode)\n        return extract_view(o, w, get(w, row), get(w, row + 8), get(w, row + 16), 5901)\n    if phase == 5901:\n        put(w, 1820016, get(w, 144))\n        put(w, 1820024, get(w, 152))\n        expected = dag_arg(w, 2)\n        if expected != 0:\n            row = dag_handle(w, expected)\n            if row == 0 or get(w, row + 16) != 32:\n                return finish(o, w, 65)\n            return reading(o, w, get(w, row), 1820200, 32, get(w, row + 8), 5920)\n        return call(o, w, 5902, 72, uint(s, 96), 0, 3, 0, 0, 0, 0)\n    if phase == 5920:\n        return hash_view(o, w, get(w, 1820016), 0, get(w, 1820024), 5921)\n    if phase == 5921:\n        if same(w, 1820200, 4096, 32) == 0:\n            return finish(o, w, 65)\n        return call(o, w, 5902, 72, uint(s, 96), 0, 3, 0, 0, 0, 0)\n    if phase == 5902:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1820008, r)\n        return resume(s, o, w, 5903)\n    if phase == 5903:\n        at = get(w, 1820032)\n        end = at\n        while end < get(w, 1820040) and byte(w, 1820400 + end) != 47:\n            end = end + 1\n        count = end - at\n        copyw(w, 1820600, 1820400 + at, count)\n        store(w, 1820600 + count, 0)\n        put(w, 1820048, end + 1)\n        if end == get(w, 1820040):\n            return call(o, w, 5910, 257, get(w, 1820008), C_DOT, 4259842, 384, 0, 0, 12)\n        return call(o, w, 5905, 258, get(w, 1820008), 1820600, 448, 0, 0, 0, 12)\n    if phase == 5905:\n        if r != 0 and r != 18446744073709551599:\n            return finish(o, w, 74)\n        return call(o, w, 5906, 257, get(w, 1820008), 1820600, 720896, 0, 0, 0, 12)\n    if phase == 5906:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1820056, r)\n        return call(o, w, 5907, 5, r, 1200, 0, 0, 0, 0, 12)\n    if phase == 5907:\n        if getn(w, 1224, 4) & 61440 != 16384 or getn(w, 1224, 4) & 63 != 0 or getn(w, 1228, 4) != get(w, 24):\n            return finish(o, w, 65)\n        return call(o, w, 5908, 74, get(w, 1820008), 0, 0, 0, 0, 0, 0)\n    if phase == 5908:\n        return call(o, w, 5909, 3, get(w, 1820008), 0, 0, 0, 0, 0, 0)\n    if phase == 5909:\n        put(w, 1820008, get(w, 1820056))\n        put(w, 1820032, get(w, 1820048))\n        return resume(s, o, w, 5903)\n    if phase == 5910:\n        if r < 3:\n            return finish(o, w, 74)\n        put(w, 1820064, r)\n        return copying(o, w, get(w, 1820016), r, 0, get(w, 1820024), 5911)\n    if phase == 5911:\n        return call(o, w, 5912, 91, get(w, 1820064), get(w, 1820000), 0, 0, 0, 0, 0)\n    if phase == 5912:\n        return call(o, w, 5913, 74, get(w, 1820064), 0, 0, 0, 0, 0, 0)\n    if phase == 5913:\n        return call(o, w, 5914, 265, get(w, 1820064), C_EMPTY, get(w, 1820008), 1820600, 4096, 0, 204)\n    if phase == 5914:\n        return call(o, w, 5915, 74, get(w, 1820008), 0, 0, 0, 0, 0, 0)\n    if phase == 5915:\n        return call(o, w, 5916, 3, get(w, 1820064), 0, 0, 0, 0, 0, 0)\n    if phase == 5916:\n        return call(o, w, 5917, 3, get(w, 1820008), 0, 0, 0, 0, 0, 0)\n    if phase == 5917:\n        row = 1600000 + get(w, 1599904) * 160\n        put(w, row, get(w, 1820016))\n        put(w, row + 8, get(w, 1820024))\n        put(w, row + 16, get(w, 1500080))\n        copyw(w, row + 32, get(w, 1500072), get(w, 1500080))\n        put(w, 1599904, get(w, 1599904) + 1)\n        return dag_commit(o, w, 0)\n    return finish(o, w, 65)\n\ndef worker_retain(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if failed(r):\n        return finish(o, w, 74)\n    if phase == 5890:\n        row = dag_handle(w, dag_arg(w, 0))\n        if get(w, 1500064) != 1 or row == 0 or worker_path(w) == 0:\n            return finish(o, w, 65)\n        return extract_view(o, w, get(w, row), get(w, row + 8), get(w, row + 16), 5891)\n    if phase == 5891:\n        row = 1600000 + get(w, 1599904) * 160\n        put(w, row, get(w, 144))\n        put(w, row + 8, get(w, 152))\n        put(w, row + 16, get(w, 1500080))\n        copyw(w, row + 32, get(w, 1500072), get(w, 1500080))\n        put(w, 1599904, get(w, 1599904) + 1)\n        return dag_commit(o, w, 0)\n    return finish(o, w, 65)\n\ndef worker_drop(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if failed(r):\n        return finish(o, w, 74)\n    if phase == 5870:\n        if get(w, 1500064) == 0 or get(w, 1500064) > 128 or get(w, 1500080) != 0:\n            return finish(o, w, 65)\n        put(w, 1820100, 0)\n    if phase != 5870 and phase != 5871:\n        return finish(o, w, 65)\n    while get(w, 1820100) < get(w, 1500064):\n        row = dag_handle(w, dag_arg(w, get(w, 1820100)))\n        if row == 0:\n            return finish(o, w, 65)\n        fd = get(w, row)\n        own = get(w, row + 56)\n        put(w, row, 0)\n        put(w, row + 56, 0)\n        put(w, 1820100, get(w, 1820100) + 1)\n        if own == 1:\n            other = worker_alias(w, fd)\n            if other != 0:\n                put(w, other + 56, 1)\n            else:\n                return call(o, w, 5871, 3, fd, 0, 0, 0, 0, 0, 0)\n    return dag_commit(o, w, 0)\n\ndef worker_alias(w:mutbuf, fd:u64) -> u64:\n    i = 1\n    while i <= 2048:\n        row = 1048576 + i * 64\n        if get(w, row) == fd:\n            return row\n        i = i + 1\n    return 0\n'
def worker_template():
    with tempfile.TemporaryDirectory(prefix='hia-release-owner-author-') as tmp:
        obj, raw = Path(tmp) / 'adapter.o', Path(tmp) / 'adapter.bin'
        subprocess.run(['as', '--64', str(ROOT / 'tools/hia_worker_install_owner_syscalls.S'), '-o', str(obj)], check=True, capture_output=True)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', str(obj), str(raw)], check=True, capture_output=True)
        symbols = {name: int(address, 16) for address, _, name in
                   (line.split() for line in subprocess.check_output(['nm', '-n', str(obj)], text=True).splitlines())}
        if symbols['_start'] != 0 or 'R_X86_64' in subprocess.check_output(['objdump', '-r', str(obj)], text=True):
            raise ValueError('release-owner capsule has unresolved relocations')
        code = raw.read_bytes()
    header = (b'\x7fELF\x02\x01\x01' + bytes(9)
              + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
              + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
              + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    return header + code, {name: 176 + symbols[name] for name in ('policy_hole', 'stage_hole', 'sha_hole')}


TEXT={
 'PACKAGE':b'store.hiapack','STORE':b'store','FD':b'fd:','INSTALL':b'install','VERIFY':b'verify',
 'CONTROLLER':b'hia-controller-install','CONTROLLER_DIR':b'controller','CONTROLLER_WORK':b'worker-controller',
 'RUNTIME_CONFIG':b'worker-runtime-config.bin', 'PROFILE':b'worker.json', 'PROC_FD':b'/proc/self/fd/',
 'CONFIG_POLICY':b'worker_config_bind.hepta','CONFIG_PACKER':b'worker_config_bind_packer.hepta',
 'RESULT_POLICY':b'source_worker_install_bind.hepta',
 'CONFIG_JSON':b'worker_config_json.hepta','CONFIG_ALIAS':b'hia-worker-config-bind.hepta','CONFIG_PRODUCT':b'hia-worker-config-bind',
 'PACKAGE_PIN':b'worker-package-pin.bin','INVENTORY':b'worker-source-inventory.bin','ROOTS':b'worker-roots.bin',
 'SUCCESS_A':b'{"schema":"hepta.hia.native-worker-install.v1","package_sha256":"',
 'SUCCESS_B':b'","installed":true,"source_attested":true}\n',
}

def replace_once(text,old,new):
    if text.count(old)!=1:raise ValueError(('Worker composition anchor',old,text.count(old)))
    return text.replace(old,new)

WORKER_RUNNER_CHILD = '''def runner_child(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if failed(r) or phase == 153:
        return finish(o, w, 127)
    if phase == 150:
        return call(o, w, 151, 110, 0, 0, 0, 0, 0, 0, 0)
    if phase == 151:
        if r != get(w, 16):
            return finish(o, w, 127)
        if get(w, 544) == 3:
            if get(w, 1800240) == 0 or get(w, 1800240) > 6:
                return finish(o, w, 127)
            put(w, 1800304, 0)
            return resume(s, o, w, 154)
        return call(o, w, 152, 33, get(w, 584), 0, 0, 0, 0, 0, 0)
    if phase == 154:
        index = get(w, 1800304)
        if index == get(w, 1800240):
            return call(o, w, 152, 33, get(w, 584), 0, 0, 0, 0, 0, 0)
        fd = get(w, 1800248 + index * 8)
        if fd < 3 or fd > 2147483647:
            return finish(o, w, 127)
        return call(o, w, 155, 72, fd, 1, 0, 0, 0, 0, 0)
    if phase == 155:
        fd = get(w, 1800248 + get(w, 1800304) * 8)
        return call(o, w, 156, 72, fd, 2, r & 18446744073709551614, 0, 0, 0, 0)
    if phase == 156:
        if r != 0:
            return finish(o, w, 127)
        put(w, 1800304, get(w, 1800304) + 1)
        return resume(s, o, w, 154)
    if phase != 152:
        return finish(o, w, 127)
    return call(o, w, 153, 322, get(w, 232), C_EMPTY, 4000, 4056, 4096, 0, 252)
'''

def release_alias_source():
    """Only fixed MCP and workspace destinations may alias a retained product.

    Initial release members and later DAG products keep their original names.
    Exactly one source across both registries must match the complete view.
    Physical output uses
    the fixed destination; the added registry row uses a reserved logical name
    that ordinary publication cannot create. Existing no-replace publication
    and its complete digest check remain the only file-writing path.
    """
    from tools.hia_worker_installation_declarations import RELEASE_ALIASES, ALL_WORKSPACE_ALIASES
    choices=[]
    for source,name,mode in (*RELEASE_ALIASES,*ALL_WORKSPACE_ALIASES):
        payload=(source+'\0'+name).encode('ascii')
        checks=[]
        for at in range(0,len(payload),8):
            part=payload[at:at+8]
            checks.append('(getn(w, name + %d, %d) ^ %d)' % (at,len(part),int.from_bytes(part,'little')))
        # OR of every XOR is zero exactly when every complete payload word
        # matches. The length check precedes every read; no hash substitutes
        # for bytes and no chain of short-circuit blocks consumes the compiler
        # allowance that the complete unchanged Store policy also needs.
        choices.append('    if size == %d:\n        difference = ' % len(payload)+ ' | '.join(checks)+'\n'
                       '        source_size = choose(difference == 0, %d, source_size)\n'
                       '        destination_size = choose(difference == 0, %d, destination_size)\n'
                       '        required_mode = choose(difference == 0, %d, required_mode)\n' %
                       (len(source),len(name),mode))
    prefix=b'@mcp-file/'
    first=int.from_bytes(prefix[:8],'little');last=int.from_bytes(prefix[8:],'little')
    return '''def worker_release_alias(w:mutbuf) -> u64:
    name = get(w, 1500072)
    size = get(w, 1500080)
    operation = get(w, 1500048)
    arguments = get(w, 1500064)
    count = get(w, 1599904)
    base_count = get(w, 104)
    if operation != 23 or arguments != 3 or count >= 768 or base_count > 256:
        return 0
    source_size = 0
    destination_size = 0
    required_mode = 0
'''+''.join(choices)+'''
    mode = dag_arg(w, 1)
    if source_size == 0 or mode != required_mode:
        return 0
    selected = dag_handle(w, dag_arg(w, 0))
    expected = dag_handle(w, dag_arg(w, 2))
    selected_offset = get(w, selected + 8)
    selected_size = get(w, selected + 16)
    expected_size = get(w, expected + 16)
    if selected == 0 or expected == 0 or selected_offset != 0 or selected_size == 0 or expected_size != 32:
        return 0
    destination = name + source_size + 1
    source = 0
    source_count = 0
    duplicate = 0
    i = 0
    while i < base_count:
        row = 294912 + i * 32
        row_size = get(w, row + 24)
        source_matches = same(w, get(w, row + 16), name, source_size)
        selected_source = row_size == source_size and source_matches == 1
        source_count = source_count + choose(selected_source, 1, 0)
        source = choose(selected_source, row, source)
        i = i + 1
    i = 0
    while i < count:
        row = 1600000 + i * 160
        row_size = get(w, row + 16)
        source_matches = same(w, row + 32, name, source_size)
        first = getn(w, row + 32, 8)
        last = getn(w, row + 40, 2)
        destination_matches = same(w, row + 42, destination, destination_size)
        selected_source = row_size == source_size and source_matches == 1
        source_count = source_count + choose(selected_source, 1, 0)
        source = choose(selected_source, row, source)
        duplicate = duplicate | choose(row_size == destination_size + 10 and first == PREFIX_FIRST and last == PREFIX_LAST and destination_matches == 1, 1, 0)
        i = i + 1
    source_fd = get(w, source)
    selected_fd = get(w, selected)
    source_bytes = get(w, source + 8)
    if source_count != 1 or duplicate != 0 or source_fd != selected_fd or source_bytes != selected_size:
        return 0
    copyw(w, 1820400, destination, destination_size)
    store(w, 1820400 + destination_size, 0)
    put(w, 1820032, 0)
    put(w, 1820040, destination_size)
    put(w, 1821000, PREFIX_FIRST)
    put(w, 1821008, PREFIX_LAST)
    copyw(w, 1821010, destination, destination_size)
    put(w, 1500072, 1821000)
    put(w, 1500080, destination_size + 10)
    return 1
'''.replace('PREFIX_FIRST',str(first)).replace('PREFIX_LAST',str(last))


def raw_policies(protocol='03'):
    policy=base.POLICY
    begin=base.POLICY.index('def runner_child(')
    end=base.POLICY.index('\ndef ',begin+1)
    policy=replace_once(policy,base.POLICY[begin:end],WORKER_RUNNER_CHILD)
    policy=replace_once(policy,'def business(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if failed(r):\n','def business(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if phase >= 7810 and phase < 7900:\n        return worker_result(s, o, w, phase, r)\n    if phase >= 7000:\n        return 5\n    if failed(r) and (phase != 5905 or r != 18446744073709551599):\n')
    policy=replace_once(policy,'length(s) > 1048576 or uint(s, 0) != MAGIC_OWNER','length(s) > 2097152 or uint(s, 0) != MAGIC_OWNER')
    policy=replace_once(policy,'    if phase == 0:\n','    if phase >= 60 and phase < 70:\n        return 5\n    if phase == 0:\n')
    policy=replace_once(policy,'    return call(o, w, 20, 8, uint(s, 32), 0, 0, 0, 0, 0, 0)\n','    return call(o, w, 60, 5, get(w, 1800016), 1200, 0, 0, 0, 0, 12)\n')
    policy=replace_once(policy,'    if 288 + n + uint(s, 112) != length(s):\n','    if 288 + n + uint(s, 112) > length(s):\n')
    policy=replace_once(policy,'    return choose(at == length(s), 1, 0)\n','    if at != 288 + n + uint(s, 112):\n        return 0\n    return worker_options(s, w, at)\n')
    policy=replace_once(policy,'        return copying(o, w, get(w, 144), 1, 0, get(w, 152), 4005)\n','        return call(o, w, 7000, 3, get(w, 144), 0, 0, 0, 0, 0, 0)\n')
    policy=replace_once(policy,'choose(get(w, 536) >= 17, 3, 2)','choose(get(w, 536) >= 32, 4, choose(get(w, 536) >= 17, 3, 2))')
    policy=replace_once(policy,'    put(w, 608, at - 458752)\n','    if get(w, 544) == 3:\n        put(w, at, MAGIC_PASS)\n        put(w, at + 8, get(w, 1800240))\n        i = 0\n        while i < get(w, 1800240):\n            put(w, at + 16 + i * 8, get(w, 1800248 + i * 8))\n            i = i + 1\n        at = at + 16 + get(w, 1800240) * 8\n    put(w, 608, at - 458752)\n')
    policy=replace_once(policy,'def operation_arg(w:mutbuf, at:u64, operation:u64) -> u64:\n','def operation_arg(w:mutbuf, at:u64, operation:u64) -> u64:\n    if operation == 32 or operation == 33:\n        return worker_operation_arg(w, at, operation)\n')
    policy=replace_once(policy,'    if phase == 4312:\n        return resume(s, o, w, 1014)\n','    if phase == 4312:\n        return resume(s, o, w, 7100)\n')
    policy=replace_once(policy,'    put(w, at + 112, 2147483648)\n','    put(w, at + 112, worker_memory_limit(w))\n')
    policy+='\n'+WORKER_POLICY
    dag=base.DAG_POLICY
    dag=replace_once(dag,'def dag(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n','def dag(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:\n    if phase >= 60 and phase < 70:\n        return worker_admission(s, o, w, phase, r)\n    if phase >= 7000:\n        if get(w, 1800704) == 0:\n            worker_constants(w)\n            put(w, 1800704, 1)\n        return worker_business(s, o, w, phase, r)\n')
    dag=replace_once(dag,'    if phase >= 5600:\n','    if phase == 5870 or phase == 5871:\n        return worker_drop(s, o, w, phase, r)\n    if phase == 5890 or phase == 5891:\n        return worker_retain(s, o, w, phase, r)\n    if phase >= 5900:\n        return worker_publish(s, o, w, phase, r)\n    if phase >= 5600:\n')
    dag=replace_once(dag,'        if get(w, 1519984) == N_DAGS:\n','        if get(w, 1800000) == 1 and get(w, 1519984) == '+str(len(base.RELEASE_DAGS)+len(STAGES))+':\n            return resume(s, o, w, 7800)\n        if get(w, 1800000) == 0 and get(w, 1519984) == N_DAGS:\n')
    dag=replace_once(dag,'        path = C_DAG_PATHS + get(w, 1519984) * 16\n','        path = C_DAG_PATHS + get(w, 1519984) * 16\n        if get(w, 1800000) == 1:\n            path = 1812000 + (get(w, 1519984) - N_DAGS) * 16\n')
    # Extend execution only. The base planner must fall back for Worker
    # operations, whose explicit drop can transfer ownership and reuse IDs.
    begin=dag.index('def dag_node(')
    end=dag.index('\ndef ',begin+1)
    node=dag[begin:end]
    node=replace_once(node,'op > 19','op > 22')
    node=replace_once(node,'    if op >= 7 and op <= 10:\n','    if (op >= 7 and op <= 10) or op == 20 or op == 21 or op == 22:\n')
    dag=dag[:begin]+node+dag[end:]
    dag=replace_once(dag,'    if op == 1:\n','    if op == 22:\n        return worker_drop(s, o, w, 5870, 0)\n    if op == 21:\n        return worker_retain(s, o, w, 5890, 0)\n    if op == 20:\n        return worker_publish(s, o, w, 5900, 0)\n    if op == 1:\n')
    dag+='\n'+WORKER_DAG
    if protocol=='03':
        dag=replace_once(dag,'op > 22','op > 23')
        dag=replace_once(dag,'or op == 21 or op == 22:\n','or op == 21 or op == 22 or op == 23:\n')
        dag=replace_once(dag,'    if op == 22:\n','    if op == 23:\n        return worker_publish(s, o, w, 5900, 0)\n    if op == 22:\n')
        dag=replace_once(dag,
            '        if get(w, 1500064) != 3 or row == 0 or (mode != 256 and mode != 320) or worker_path(w) == 0:\n            return finish(o, w, 65)\n',
            '        if get(w, 1500064) != 3 or row == 0 or (mode != 256 and mode != 320):\n            return finish(o, w, 65)\n'
            '        if get(w, 1500048) == 23:\n            if worker_release_alias(w) == 0:\n                return finish(o, w, 65)\n'
            '        elif worker_path(w) == 0:\n            return finish(o, w, 65)\n')
        dag+='\n'+release_alias_source()
    return policy,dag

def constant_source(protocol="03"):
    from tools.hia_worker_installation_declarations import protocol as selected_protocol
    selected = selected_protocol(protocol)
    rows=[];words={};cursor=1808000
    def add(name,raw):
        nonlocal cursor
        words['W_C_'+name]=cursor;words['W_L_'+name]=len(raw)
        for at in range(0,len(raw)+1,8):rows.append('    put(w, %d, %d)'%(cursor+at,int.from_bytes((raw+b'\0')[at:at+8].ljust(8,b'\0'),'little')))
        cursor=(cursor+len(raw)+16)&~7
        return words['W_C_'+name],len(raw)
    for name,raw in TEXT.items():add(name,raw)
    for i,kind in enumerate(STAGES):
        pos,size=add('STAGE_'+str(i),('examples/hia_bootstrap/'+selected.install_stem+'_'+kind+'.hiastd').encode())
        rows.extend(('    put(w, %d, %d)'%(1812000+i*16,pos),'    put(w, %d, %d)'%(1812008+i*16,size)))
    if cursor>=1812000:raise ValueError('Worker constants overlap the stage table')
    from tools.hia_worker_installation_declarations import CONTROLLER_ROLES as ROLES
    controller_roles=('hia-directory-package-build','hia-release',*ROLES)
    words.update(W_CONTROLLER_ROLE_COUNT=len(ROLES),W_CONTROLLER_FILE_COUNT=len(ROLES)+1,
                 W_CONTROLLER_INPUT_COUNT=len(ROLES)+3,W_CONTROLLER_REQUEST_BYTES=224+len(ROLES)*32)
    assert 1812400+len(controller_roles)*16<=1812800
    for i,name in enumerate(controller_roles):
        pos,size=add('CONTROLLER_ROLE_'+str(i),name.encode())
        rows.extend(('    put(w, %d, %d)'%(1812400+i*16,pos),'    put(w, %d, %d)'%(1812408+i*16,size)))
    if cursor>=1812000:raise ValueError('Worker constants overlap the stage table')
    for i,name in enumerate(('worker-package-pin.bin','worker.json','hia-agent-worker','read-worker.json','readonly-worker.json','native-worker.json','evaluate-replay-worker.json','evaluate-intake-worker.json','evaluate-full-worker.json')):
        pos,size=add('RESULT_NAME_'+str(i),name.encode())
        rows.extend(('    put(w, %d, %d)'%(1812800+i*16,pos),'    put(w, %d, %d)'%(1812808+i*16,size)))
    if cursor>=1812000:raise ValueError('Worker result constants overlap the stage table')
    words['W_MAGIC_RESULT']=int.from_bytes(b'HIAWIB01','little')
    words['W_MAGIC_CONTROLLER']=int.from_bytes(b'HIACTI01','little')
    words['W_MAGIC_CONTROLLER_OK']=int.from_bytes(b'HIACTO01','little')
    words['W_MAGIC_CONFIG']=int.from_bytes(b'HIAWCF01','little')
    words['W_MAGIC_CONFIG_REQUEST']=int.from_bytes(b'HIAWCB01','little')
    words['W_MAGIC_CONFIG_OK']=int.from_bytes(b'HIAWCO01','little')
    words['W_MAGIC_OPTIONS']=int.from_bytes(selected.options_magic,'little')
    return words,'\ndef worker_constants(w:mutbuf) -> u64:\n'+'\n'.join(rows)+'\n    return 0\n'

def compact_owner_constants(source):
    """Keep every shared-state word write while reducing constant-call sites."""
    nodes = ast.parse(source).body
    functions = {node.name: node for node in nodes if isinstance(node, ast.FunctionDef)}
    if 'worker_constant_pair' in functions:
        raise ValueError('Worker constant-pair helper already exists')
    constants = functions['constants']
    if len(constants.args.args) != 1 or constants.args.args[0].arg != 'w':
        raise ValueError('Worker constant initializer signature differs')

    def write(statement):
        if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
            return None
        call = statement.value
        if not isinstance(call.func, ast.Name) or call.func.id != 'put' or call.keywords or len(call.args) != 3:
            return None
        target, address, value = call.args
        if not isinstance(target, ast.Name) or target.id != 'w':
            return None
        if not all(isinstance(item, ast.Constant) and type(item.value) is int for item in (address, value)):
            return None
        if address.value < 0 or address.value >= (1 << 64) - 8 or address.value % 8 or not 0 <= value.value < (1 << 64):
            return None
        return address.value, value.value

    previous_end = constants.lineno
    for statement in constants.body:
        if statement.lineno <= previous_end:
            raise ValueError('Worker constant initializer statements share a line')
        previous_end = statement.end_lineno
    lines = source.splitlines()
    replacement = [lines[constants.lineno - 1]]
    index = 0
    pairs = 0
    while index < len(constants.body):
        statement = constants.body[index]
        first = write(statement)
        second = write(constants.body[index + 1]) if index + 1 < len(constants.body) else None
        if first is not None and second is not None and second[0] == first[0] + 8:
            replacement.append('    worker_constant_pair(w, %d, %d, %d)' % (first[0], first[1], second[1]))
            index += 2
            pairs += 1
        else:
            replacement.extend(lines[statement.lineno - 1:statement.end_lineno])
            index += 1
    if pairs == 0:
        raise ValueError('Worker constants contain no adjacent literal word writes')
    original = ast.get_source_segment(source, constants)
    source = replace_once(source, original, '\n'.join(replacement))
    return source + '\n\ndef worker_constant_pair(w:mutbuf, at:u64, first:u64, second:u64) -> u64:\n    put(w, at, first)\n    put(w, at + 8, second)\n    return 0\n'


def compact_artifact_header(source):
    """Name fixed, total workspace reads inside eight unchanged header guards.

    The stage ABI already requires a complete 4 MiB workspace. This exact
    function reads only fixed offsets 49176..49503 and never writes. Reading
    each guard's words before its pure comparison preserves every result;
    later guards are still reached only after the preceding guard succeeds.
    The normal author's existing scalar-boolean lowering then fits the original
    1536-block compiler bound. No supplied program or compiler is transformed.
    """
    functions={node.name:node for node in ast.parse(source).body}
    function=functions['artifact_header']
    original=ast.get_source_segment(source,function)
    if sha256(original.encode()).hexdigest()!='2007c40558a935df0ea89ccc850549ecee2beff497fb5e9fead9b8d28c13ac9b':
        raise ValueError('fixed Worker artifact header source differs')
    rewritten=copy.deepcopy(function);body=[];reads=0
    for statement in rewritten.body[:-1]:
        if not isinstance(statement,ast.If) or statement.orelse or not isinstance(statement.test,ast.BoolOp):
            raise ValueError('fixed Worker artifact header guard differs')
        assignments=[]
        class Fields(ast.NodeTransformer):
            def visit_Call(self,node):
                nonlocal reads
                if (not isinstance(node.func,ast.Name) or node.func.id not in ('get','getn') or node.keywords
                        or len(node.args)!=(2 if node.func.id=='get' else 3)
                        or not isinstance(node.args[0],ast.Name) or node.args[0].id!='w'
                        or any(not isinstance(arg,ast.Constant) or type(arg.value)is not int for arg in node.args[1:])):
                    raise ValueError('artifact header read is not a fixed workspace field')
                at=node.args[1].value;width=8 if node.func.id=='get' else node.args[2].value
                if width not in (4,8) or not 49176<=at<=49504-width:
                    raise ValueError('artifact header read exceeds its original fixed field span')
                name='artifact_field_'+str(reads);reads+=1
                assignments.append(ast.Assign(targets=[ast.Name(id=name,ctx=ast.Store())],value=copy.deepcopy(node)))
                return ast.Name(id=name,ctx=ast.Load())
        statement.test=Fields().visit(statement.test)
        body.extend(assignments);body.append(statement)
    if len(rewritten.body)!=9 or reads!=25:
        raise ValueError('fixed Worker artifact header inventory differs')
    rewritten.body=body+[rewritten.body[-1]]
    replacement=ast.unparse(ast.fix_missing_locations(rewritten))
    return replace_once(source,original,replacement)


def _policy_source(*,stage=False,protocol="03",compact_header=True):
    policy,dag=raw_policies(protocol);words,constants=constant_source(protocol);old=(base.POLICY,base.DAG_POLICY,base.MAGICS['OWNER'])
    base.POLICY=policy+constants;base.DAG_POLICY=dag;base.MAGICS['OWNER']=b'HIAWIN01'
    try:source=base.policy_source(stage=stage)
    finally:base.POLICY,base.DAG_POLICY,base.MAGICS['OWNER']=old
    for name,value in words.items():source=re.sub(r'\b'+name+r'\b',str(value),source)
    if re.search(r'\bW_[A-Z_]+\b',source):raise ValueError('unresolved Worker constants')
    # Every retained protocol has the same fixed, read-only artifact guards.
    # Their unbound legacy form exceeds the original 1536-block compiler limit
    # after current authoring. Keep it available only to equivalence controls.
    if stage and compact_header:
        source=compact_artifact_header(source)
    if not stage:
        source=compact_owner_constants(source)
        nodes=ast.parse(source).body;functions={n.name:n for n in nodes};needed={'advance'};pending=['advance']
        while pending:
            name=pending.pop()
            for node in ast.walk(functions[name]):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in functions and node.func.id not in needed:
                    needed.add(node.func.id);pending.append(node.func.id)
        source='\n\n'.join(ast.get_source_segment(source,n) for n in nodes if n.name in needed)+'\n'
    return source

def packer_source():
    old=base.template;base.template=worker_template
    try:return base.packer_source().replace(str(int.from_bytes(b'HIAOWPK1','little')),str(int.from_bytes(b'HIAWIPK1','little')))
    finally:base.template=old

def policy_source(*, stage=False, protocol="03", compact_header=True,
                  source_plan=None, current_core_inventory=False):
    from tools.hia_release_source_plan import configured_owner
    with configured_owner(base, ROOT, source_plan, current_core_inventory=current_core_inventory):
        return _policy_source(stage=stage, protocol=protocol, compact_header=compact_header)


def main():
    from tools.hia_worker_installation_declarations import protocol, PROTOCOLS, canonical_module
    from tools.hia_release_source_plan import configured_owner, output_directory, write_author_output
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true');p.add_argument('--protocol',choices=PROTOCOLS,default='03')
    p.add_argument('--source-plan');p.add_argument('--current-core-inventory',action='store_true')
    p.add_argument('--output-directory');p.add_argument('--output-stem');a=p.parse_args()
    selected=protocol(a.protocol)
    if a.output_stem is not None and (a.output_directory is None or a.output_stem!='current_'+selected.install_stem):
        p.error('--output-stem requires the exact current protocol stem and an external output directory')
    destination=output_directory(ROOT,a.source_plan,a.output_directory,checking=a.check)
    with configured_owner(base,ROOT,a.source_plan,current_core_inventory=a.current_core_inventory):
        for name,source in ((selected.install_stem+'_owner',policy_source(protocol=a.protocol)),(selected.install_stem+'_dag',policy_source(stage=True,protocol=a.protocol)),(selected.install_stem+'_owner_packer',packer_source())):
            doc=document(source,canonical_module(a.protocol,name));raw=render_assembly(doc).encode()
            stem=a.output_stem or (('current_' if a.output_directory else '')+selected.install_stem)
            path=destination/(stem+name[len(selected.install_stem):]+'.hepta')
            write_author_output(path,raw,checking=a.check,exclusive=bool(a.output_directory))
            print(json.dumps({'name':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'functions':len(doc['functions']),'maximum_block_parameters':max(len(b['params']) for f in doc['functions'] for b in f['blocks'])}))

if __name__=='__main__':main()
