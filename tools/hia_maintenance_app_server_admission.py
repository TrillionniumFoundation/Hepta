"""Explicit admission and turn reading for the new app-server study profile.

The caller must already authenticate the original outer 180+3 owner and the
complete study Git tree with its captured-source importer. These helpers do
not admit a Runtime parent, create tasks, start a model, change HOME, or expose
private audit input. The legacy exec provider and its reader remain separate.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha1, sha256
import importlib
import os
from pathlib import Path
import sys
import time

from tools import hia_maintenance_app_server_readback as readback

SCHEMA = "hepta.hia.maintenance-app-server-admission.v1"
ENTRY = "tools.hia_maintenance_app_server_provider"
LEGACY_PROMPT = "tools.hia_maintenance_provider"
SELF = "tools/hia_maintenance_app_server_admission.py"
LEGACY_STORAGE_SOURCE = "tools/hia_macro_codex_provider.py"
LEGACY_STORAGE_GIT = "66ac5dd68847d933989222861bcd93b8afdef711"
FORBIDDEN_CREDENTIAL_ENVIRONMENT = frozenset(("OPENAI_API_KEY", "CODEX_API_KEY", "CHATGPT_API_KEY"))
_SEAL = object()


def require(ok, reason):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_APP_SERVER_ADMISSION: " + reason)


def original_clock(interval):
    require(type(interval) is dict and set(interval) == {"origin_ns", "deadline_ns", "boot_id"},
            "original externally authenticated cell interval")
    start = readback.integer(interval["origin_ns"])
    end = readback.integer(interval["deadline_ns"], 1)
    require(end - start == 180_000_000_000
            and type(interval["boot_id"]) is str
            and interval["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip(),
            "original 180-second same-boot interval")
    now = time.monotonic_ns()
    require(start <= now < end, "original provider admission allowance is exhausted")
    return now


def selected_document(raw, expected_sha256):
    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20
            and sha256(raw).hexdigest() == readback.digest(expected_sha256),
            "complete frozen provider selection bytes")
    value = readback.strict_json(raw)
    require(readback.encoded(value) == raw, "canonical provider selection without a suffix")
    return readback.validate_selection(value)


def environment_matches(normal, actual):
    """Compare supplied values; never inspect a credential value or config file."""
    require(type(normal) is dict and type(normal.get("variables")) is dict,
            "normal-client environment record")
    require(not any(key in actual for key in FORBIDDEN_CREDENTIAL_ENVIRONMENT),
            "an inherited credential must not be serialized by the original owner")
    current = {key: actual[key] for key in readback.ENVIRONMENT_KEYS if key in actual}
    require({"PATH", "HOME"} <= current.keys()
            and all(type(value) is str and value and "\0" not in value for value in current.values())
            and readback.same(current, normal["variables"]),
            "normal HOME/CODEX_HOME and allowed environment values must be inherited unchanged")
    return {"names": sorted(current), "sha256": sha256(readback.encoded(current)).hexdigest(),
            "home_changed": False, "credentials_read": False, "credentials_copied": False}


def _dependencies(raw, *, legacy_storage_only=False):
    """Capture import/call closure; an exact unused legacy CLI is not invoked."""
    tree = ast.parse(raw)
    if legacy_storage_only:
        require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == LEGACY_STORAGE_GIT,
                "only the exact old store_raw helper has this deferred CLI boundary")
        # The new provider imports only store_raw; the unchanged prompt module
        # imports MacroEvents but never invokes the old CodexMacroProvider or
        # its command-line main. Both whole bodies remain in the captured raw
        # source. Their deferred old campaign imports are never executed here.
        tree.body = [node for node in tree.body if not (
            isinstance(node, ast.ClassDef) and node.name == "CodexMacroProvider"
            or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "main")]
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                if name.name.startswith("tools."):
                    result.add(name.name.replace(".", "/") + ".py")
                require(not name.name.startswith("hepta"), "provider closure cannot import installed native code")
        elif isinstance(node, ast.ImportFrom):
            require(not node.level, "provider closure has an unregistered relative import")
            if node.module == "tools":
                for name in node.names:
                    require(name.name != "*", "closed captured import names")
                    result.add("tools/" + name.name + ".py")
            elif node.module and node.module.startswith("tools."):
                result.add(node.module.replace(".", "/") + ".py")
            require(not (node.module or "").startswith("hepta"),
                    "provider closure cannot import installed native code")
    return result


def capture_provider_sources(source_root, source_files, files):
    """Read every project import before the constructor is allowed to run."""
    root = readback.absolute(str(source_root))
    require(type(source_files) is dict, "complete caller-authenticated study inventory")
    pending = {ENTRY.replace(".", "/") + ".py", SELF,
               "tools/hia_selfhost_process_owner.py"}
    if "tools/__init__.py" in source_files:
        pending.add("tools/__init__.py")
    captured = {}
    while pending:
        require(len(captured) + len(pending) <= 32, "bounded explicit provider project source closure")
        name = min(pending); pending.remove(name)
        if name in captured:
            continue
        require(name in source_files and name.startswith("tools/") and name.endswith(".py")
                and len(Path(name).parts) == 2, "provider imported an unregistered project source")
        row = source_files[name]
        require(type(row) is dict and set(row) == {"bytes", "sha256", "git_blob", "mode"},
                "complete original source row")
        readback.integer(row["bytes"], 0, 1 << 20)
        require(type(row["mode"]) is int and row["mode"] in (0o644, 0o755), "source mode")
        raw = files.read(root / name, maximum=1 << 20, mode=row["mode"])
        require(readback.pin(raw) == {key: row[key] for key in ("bytes", "sha256")}
                and sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                == readback.digest(row["git_blob"], 40), "original whole source bytes differ")
        captured[name] = {**readback.pin(raw), "git_blob": row["git_blob"], "mode": row["mode"]}
        pending.update(_dependencies(raw, legacy_storage_only=name == LEGACY_STORAGE_SOURCE) - captured.keys())
    require(captured["tools/hia_selfhost_process_owner.py"]["sha256"] == readback.OWNER_SHA256,
            "original owner implementation changed")
    return captured


def imported_sources(root, captured):
    for name in captured:
        if name.endswith("/__init__.py"):
            module_name = name[:-12].replace("/", ".")
        else:
            module_name = name[:-3].replace("/", ".")
        module = sys.modules.get(module_name)
        if module is not None:
            require(type(getattr(module, "__file__", None)) is str
                    and Path(module.__file__).absolute() == root / name,
                    "provider executed a project module outside the captured study tree")


class ProviderAdmission:
    """One constructor under the original clock; no parent or model authority."""
    def __init__(self, seal, *, provider, files, interval, binding, normal, captured, source_root):
        require(seal is _SEAL, "provider admission requires actual fixed-file reads")
        self.provider = provider
        self._files, self._interval = files, deepcopy(interval)
        self._binding, self._normal = deepcopy(binding), deepcopy(normal)
        self._captured, self._root = deepcopy(captured), source_root
        self._failed = False

    @property
    def binding(self):
        require(not self._failed, "provider admission invalidated")
        return deepcopy(self._binding)

    def check_files(self):
        require(not self._failed, "provider admission invalidated")
        try:
            original_clock(self._interval)
            require(environment_matches(self._normal, os.environ) == self._binding["normal_environment"],
                    "actual normal-client environment changed")
            imported_sources(self._root, self._captured)
            require(self._files.terminal() == self._binding["physical_files"],
                    "complete provider inputs changed after admission")
            original_clock(self._interval)
            return self.binding
        except BaseException:
            self._failed = True
            raise


def admit_app_server_provider(*, selection_raw, selection_sha256, source_root, source_files,
                             original_interval):
    """Construct only the explicit new profile inside an already admitted cell.

    The complete study importer must be active before this function is called.
    The selected normal-client environment must also have been inherited by the
    original outer owner; this function does not set environment variables.
    """
    started = original_clock(original_interval)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
            and sys.platform == "linux" and os.uname().machine == "x86_64",
            "original isolated Linux provider admission")
    selected = selected_document(selection_raw, selection_sha256)
    files = readback.Files(read_deadline_ns=original_interval["deadline_ns"])
    root = readback.absolute(str(source_root))
    captured = capture_provider_sources(root, source_files, files)
    original_clock(original_interval)
    binary, version, normal, seed = readback.native_and_environment(selected, files)
    environment = environment_matches(normal, os.environ)
    imported_sources(root, captured)
    # The caller's captured-source finder, not sys.path fallback, is authority.
    # Full project closure was read above before executing the constructor.
    module = importlib.import_module(ENTRY)
    imported_sources(root, captured)
    original_clock(original_interval)
    provider = module.MaintenanceProvider(binary["path"], selected["model"],
        cli_identity=binary, version_observation=version, state_seed=seed,
        original_deadline_ns=original_interval["deadline_ns"],
        disabled_mcp_servers=selected["disabled_mcp_servers"])
    description = provider.description()
    require(type(description) is dict
            and description.get("original_cell_deadline_ns") == original_interval["deadline_ns"]
            and type(description.get("original_cell_deadline_ns")) is int
            and description.get("disabled_mcp_servers") == selected["disabled_mcp_servers"]
            and description.get("transport") == readback.protocol.SCHEMA
            and description.get("client_profile") == readback.configuration.PROFILE,
            "constructed provider differs from frozen selection")
    files.terminal()
    ended = original_clock(original_interval)
    binding = {"schema": SCHEMA, "selection": readback.pin(selection_raw),
        "profile": selected["profile"], "source_closure": captured,
        "normal_environment": environment,
        "state_preparation_receipt_sha256": seed["preparation_receipt_sha256"],
        "physical_files": files.binding(), "original_interval": deepcopy(original_interval),
        "admission_interval": {"started_ns": started, "ended_ns": ended},
        "complete_bytes_read": files.complete_bytes_read,
        "provider_description": description,
        "source_scope": "provider closure only; complete caller study and parent admissions still required",
        "legacy_storage_only": {"source": LEGACY_STORAGE_SOURCE, "git_blob": LEGACY_STORAGE_GIT,
            "whole_source_captured": True, "old_provider_or_campaign_main_invoked": False},
        "constructor_invocations": 1, "model_turns_submitted_here": 0,
        "parent_qualified": False, "private_audit_authorized": False}
    return ProviderAdmission(_SEAL, provider=provider, files=files, interval=original_interval,
        binding=binding, normal=normal, captured=captured, source_root=root)


def read_app_server_turn(*, cell_root, turn, number, public, grammar, selection,
                         source_root, source_files, original_interval, provider_parent_pid,
                         interpreter, read_deadline_ns, settled_failure=False, expected_calibration=()):
    """Replace only the old exec-layout turn reader in an explicit new profile.

    The caller has already authenticated the complete original cell/outer owner,
    including its cohort, public-only history, exact parent, and original child
    PID. Only the caller's two physically authenticated calibration projections
    may enter expected_calibration; plain serialized feedback grants no right.
    """
    require(type(number) is int and 1 <= number <= 3 and type(turn) is dict
            and type(turn.get("index")) is int and turn["index"] == number
            and type(settled_failure) is bool,
            "original ordered provider turn and known failure status")
    require(type(expected_calibration) in (tuple, list) and len(expected_calibration) in (0, 2),
            "zero calibration inputs or exactly two same-arm closed original calibrations")
    root = readback.absolute(str(cell_root))
    files = readback.Files(read_deadline_ns=read_deadline_ns)
    key = readback.digest(turn.get("receipt_sha256"))
    receipt_raw = files.read(root / "objects" / key, mode=0o400)
    require(sha256(receipt_raw).hexdigest() == key
            and receipt_raw == readback.encoded(turn.get("receipt")),
            "turn differs from complete original provider object")
    actual = readback.strict_json(receipt_raw)
    request_key = readback.digest(actual.get("request_sha256"))
    request_raw = files.read(root / "objects" / request_key, mode=0o400)
    require(sha256(request_raw).hexdigest() == request_key, "original public provider request differs")
    request = readback.strict_json(request_raw)
    prompt_module = importlib.import_module(LEGACY_PROMPT)
    require(Path(prompt_module.__file__).absolute() == Path(source_root) / "tools/hia_maintenance_provider.py",
            "the captured unchanged prompt source is required")
    expected = prompt_module.request_document(public, request["history"],
        request["original_budget_and_observed_costs"], grammar, calibration=expected_calibration)
    require(readback.encoded(expected) == request_raw
            and readback.same(request.get("calibration"), list(expected_calibration)),
            "public prompt included foreign task, feedback, private fields or arm information")
    cap = readback.read_completed_attempt(output=root / ("provider." + str(number)), object_root=root / "objects",
        request_raw=request_raw, receipt_raw=receipt_raw, expected_prompt=prompt_module.prompt_bytes(expected),
        selected=selection, source_root=source_root, source_files=source_files,
        original_interval=original_interval, provider_parent_pid=provider_parent_pid,
        interpreter=interpreter, read_deadline_ns=read_deadline_ns)
    binding = cap.binding
    require(binding["within_original_remaining_allowance"] or
            settled_failure and binding["provider_status"] == "failed",
            "only a closed known failed last turn may retain its real exceeded allowance")
    files.terminal(); cap.check_files()
    return {"charged_model_tokens": binding["usage"]["charged_model_tokens"],
            "model_usage_complete": True, "provider_readback": cap,
            "public_prompt_sha256": sha256(prompt_module.prompt_bytes(expected)).hexdigest(),
            "source_and_original_cell_authentication_required": True,
            "private_audit_authorized": False}
