"""Descriptors for the seven routes in the portable scalar builder, no host probing."""
from hashlib import sha1, sha256
from pathlib import Path

BASE = "07f30756022f7d0294c5f7a60255d4495e7be1e9"
ROOT = Path(__file__).resolve().parents[2]
PINS = {
    "experiments/hia_plan_review/hia_plan_review.py": "5c3b8e328f247ba409d06554f7a7dbf0b2db905d",
    "tools/hia_plan_text.py": "7c1ccdf3c3f8747753798d3824df50833179a45f",
    "tools/build_hia_portable_scalar.py": "6a73523557c73d7363def6d4192121c4d4411388",
    "hepta/hia_core_api.py": "8b530b53c9462db769141e9b8b57ae5e8ac452d6",
    "hepta/hia_machine_plan.py": "c4bcc725e132a3844b53a45f86d4fd7b819d4563",
    "hepta/hia_machine_plan_aarch64.py": "bd02263bf65b9fd862775693be4a1c287dbe1a78",
    "hepta/hia_native_byte_abi.py": "1c5e935b9544f824b1f589c36d34c8bf8a3aadce",
    "hepta/hia_machine_x64.py": "18c19c5424406c246ce7ca979a83d91581b839e1",
    "hepta/hia_program_native.py": "67cb639eb41d309898cbcda7a1db42042cb4f4b2",
    "hepta/hia_program_aarch64_direct.py": "29843d951f33542a3d8d166214e0a528bbd6f5f3",
    "hepta/hia_arm64_scalar.py": "e9078de375b9235f32d112d5b6bdcb4ad1375f59",
    "hepta/hia_android_arm64_scalar.py": "14eddeb88d5f86031782eb1f49ed87d65fc644e4",
    "hepta/hia_machine_aarch64_macho.py": "b52726b32a13dfb33c5a3830d740174fd71f06ce",
    "hepta/hia_windows_x64_scalar.py": "497b84801a391bba4622e8f2b31a8b67fcf82826",
    "hepta/hia_agent_assembly.py": "e197a77670b72a37b5e2ec34b8f8b7f76f8c06fa",
    "hepta/hia_source_map.py": "2d6b1af34e17622e682a26e8026e080f64ccdda8"
}

ORIGINS = {
    "profiles": ["hepta/hia_core_api.py",30],
    "membership": ["tools/build_hia_portable_scalar.py",36],
    "ios": ["tools/build_hia_portable_scalar.py",59],
    "windows": ["tools/build_hia_portable_scalar.py",110],
    "android": ["hepta/hia_android_arm64_scalar.py",48],
    "win64": ["hepta/hia_windows_x64_scalar.py",42],
    "arm_scalar": ["hepta/hia_arm64_scalar.py",176],
    "apple_platforms": ["hepta/hia_machine_aarch64_macho.py",21],
    "arm_layout": ["hepta/hia_machine_plan_aarch64.py",12],
    "arm_abi": ["hepta/hia_program_aarch64_direct.py",847],
    "sysv_abi": ["hepta/hia_program_native.py",1078],
    "sysv_regs": ["hepta/hia_program_native.py",63],
    "borrowed": ["hepta/hia_native_byte_abi.py",56],
    "packed_status": ["hepta/hia_native_byte_abi.py",122],
    "registers": ["hepta/hia_machine_plan.py",68],
    "policy": ["tools/hia_plan_text.py",40],
    "budget": ["tools/hia_plan_text.py",196],
    "choices": ["experiments/hia_plan_review/hia_plan_review.py",75],
    "cmov": ["hepta/hia_program_native.py",414],
    "mov32": ["hepta/hia_machine_x64.py",246],
    "imm8": ["hepta/hia_machine_x64.py",284],
}


def evidence():
    """Git IDs are for provenance. Importing the checkout still requires local trust."""
    rows = {}
    for path, oid in PINS.items():
        file = ROOT / path
        if file.is_symlink() or not file.is_file():
            raise ValueError("missing evidence")
        raw = file.read_bytes()
        if sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != oid:
            raise ValueError("evidence changed")
        rows[path] = dict(git_blob=oid, sha256=sha256(raw).hexdigest())
    return rows


def catalog():
    references = evidence()
    from experiments.hia_plan_review import hia_plan_review as review
    from hepta import hia_core_api, hia_machine_plan as plan
    from hepta import hia_native_byte_abi as loans
    from hepta import hia_program_native as x86, hia_program_aarch64_direct as arm
    from hepta import hia_arm64_scalar as apple, hia_android_arm64_scalar as android
    from hepta import hia_windows_x64_scalar as win, hia_machine_aarch64_macho as macho
    from tools import build_hia_portable_scalar as builder, hia_plan_text as m

    # No inference from triple spelling. Object-only routes have no review selector.
    profiles = hia_core_api.build_profiles()
    keep = ("isa", "format", "producer", "core_schemas", "scalar_types",
            "opcodes", "functions", "blocks", "results", "effects", "max_parameters",
            "max_operations", "max_text_bytes", "max_artifact_bytes", "permitted_imports")
    rows = {}

    def add(target, declared, abi, producer, *, flag=None, based_on=None):
        backend = builder.BACKENDS.get(target)
        registered = backend is not None
        if registered and declared["target"] != target:
            raise ValueError("dispatch drift")
        if not registered and any(p["target"] == target for p in profiles.values()):
            raise ValueError("unexpected registration")
        row = dict(object_constraints={k:declared[k] for k in keep if k in declared},
                   via_profile=declared["profile"], constraints_inherited_from=based_on,
                   registered_backend=backend, portable_flag=flag, abi_scope=abi,
                   producer_source="hepta/" + producer + ".py",
                   cpu_features=None, v5_review=None, api_layout_plan=None)
        rows[target] = row
        return row

    def api(t):
        return profiles[builder.BACKENDS[t]]

    native = add(builder.LINUX_X86, api(builder.LINUX_X86), "SysV AMD64 scalar C",
                 "hia_program_native")
    native["argument_registers"] = list(x86._ARG_REGS)
    native["max_frame_bytes"] = x86.MAX_FRAME_BYTES
    native["v5_review"] = dict(
        selector=dict(target=m.TARGET, abi=m.TARGET_LINE.split()[2],
                      isa=api(m.TARGET)["isa"], features=[]),
        backend=m.profile(), max_trials=review.MAX_TRIALS, single_row=True,
        supported_fields=[*m.CHOICES, "place"],
        callee_saved=list(plan.VALUE_REGISTERS), restricted_leaf=list(plan.LEAF_VALUE_REGISTERS),
        allowed_leaf_opcodes=sorted(plan.LEAF_VALUE_OPS), register_types=sorted(plan.VALUE_TYPES),
        borrowed_entry=dict(core_result="u32", public_register="rax",
                            low_32="zero on rejection, otherwise Core u32",
                            high_32={k:getattr(loans, "ABI_"+k)
                                     for k in ("OK","EXTENT","NULL","ADDRESS","ALIAS")},
                            loan_expansion=["pointer", "u64 length"],
                            caller_owns_allocation_validity=True),
        immediate_bounds_inclusive=dict(mov32_if_exact=[0,2**32-1], imm8_if_exact=[-128,127]),
        instruction_scope="global policy, no forced encoding or size change",
        frame_budget_scope="maximum planned local frame, not cumulative stack or wrapper")
    linux = add(builder.LINUX_ARM, api(builder.LINUX_ARM), "AAPCS64 scalar C",
                "hia_program_aarch64_direct")
    linux["max_frame_bytes"] = arm.MAX_FRAME_BYTES
    linux["api_layout_plan"] = api(builder.LINUX_ARM)["machine_plan"]
    add(builder.ANDROID, api(builder.ANDROID),
        android.android_arm64_scalar_object_profile()["abi_scope"], "hia_android_arm64_scalar")
    rows[builder.ANDROID]["object_constraints"]["max_artifact_bytes"] = apple.MAX_OBJECT_BYTES
    for t,platform in ((builder.MAC, "macos"), (builder.IOS, "ios"),
                       (builder.IOS_SIM, "ios-simulator")):
        row = add(t, api(builder.MAC), "effect-free unsigned register scalar ABI",
                  "hia_arm64_scalar", flag="--ios-simulator" if t == builder.IOS_SIM else None,
                  based_on=builder.MAC if t != builder.MAC else None)
        row["object_constraints"]["max_artifact_bytes"] = apple.MAX_OBJECT_BYTES
        number, version = macho.PLATFORMS[platform]
        row["mach_o"] = dict(platform=number, minimum_encoded=version,
                             writer="hepta/hia_machine_aarch64_macho.py")
    windows = win.windows_x64_scalar_object_profile()
    coff = add(builder.WINDOWS, windows, windows["abi"], "hia_windows_x64_scalar",
               flag="--windows-x64")
    coff["object_constraints"].update(max_canonical_core_bytes=win.MAX_SOURCE_BYTES,
                                      max_text_bytes=win.MAX_TEXT_BYTES,
                                      max_artifact_bytes=win.MAX_OBJECT_BYTES)
    coff["portable_validation_requires"] = "z3-solver 4.15.4.0"
    if (len(rows) != 7 or m.TARGET != builder.LINUX_X86 or m.TARGET != x86.TARGET
            or builder.WINDOWS != win.TARGET or builder.MAC != apple.TARGET
            or linux["api_layout_plan"]["register_assignment"] is not False
            or set(builder.BACKENDS) != {m.TARGET, arm.TARGET, android.TARGET, apple.TARGET}):
        raise ValueError("profile boundary changed")
    return dict(evidence=references, origins=ORIGINS, baseline=BASE, implementation_sha256=x86._implementation_hash(),
                targets=rows, scope="portable builder object routes, not all Core backends",
                build_profiles_entry="hepta.hia_core_api.build_profiles",
                opcode_domain="Core operations, not ISA instruction names",
                device_detection=False, profile_is_admission=False, object_execution=False)


def scalar_gate(target, program):
    """Only the exact domain checks called by the scalar producers, before lowering."""
    from hepta import hia_arm64_scalar as apple, hia_windows_x64_scalar as win
    from tools import build_hia_portable_scalar as b
    if target in (b.LINUX_X86, b.LINUX_ARM):
        return None
    try:
        if target == b.WINDOWS:
            checked, _, _ = win._admit(program.canonical_bytes)
        elif target in (b.MAC, b.IOS, b.IOS_SIM, b.ANDROID):
            checked, _, _ = apple._checked_scalar(program)
        else:
            raise ValueError("unknown route")
    except (win.WindowsX64ScalarRejected, apple.MacOSArm64ScalarRejected) as exc:
        return dict(accepted=False, message=str(exc))
    if program.canonical_bytes != checked.canonical_bytes:
        raise ValueError("scalar gate changed Core")
    return dict(accepted=True)


def screen(catalog, program, nodes):
    """Report declared conflicts with parser spans, never infer a successful object."""
    doc = program.as_dict()
    positions = {node["path"]:node for node in nodes}
    results = {}
    for target, row in catalog["targets"].items():
        c = row["object_constraints"]
        problems = []
        if doc["schema"] not in c["core_schemas"]:
            problems.append(dict(code="E_CORE_SCHEMA", actual=doc["schema"],
                                 allowed=c["core_schemas"], path="/schema"))
        for i, fn in enumerate(doc["functions"]):
            for j, block in enumerate(fn["blocks"]):
                for k, op in enumerate(block["ops"]):
                    if op["op"] not in c["opcodes"]:
                        path = f"/functions/{i}/blocks/{j}/ops/{k}"
                        problems.append(dict(code="E_OPCODE", opcode=op["op"], origin=positions[path]))
        results[target] = dict(scalar_domain_check=scalar_gate(target, program),
                               declaration_conflicts=problems[:16], conflicts_total=len(problems),
                               object_checked=False)
    return results
