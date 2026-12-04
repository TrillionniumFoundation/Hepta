"""Original-byte evidence and a contiguous, nonrenewable cell cost interval.

This module contains no compiler, model transport, native loader or substitute
domain service. A supervisor must additionally bind its full child lifetime;
the last receipt's serialization is not silently called zero-cost work.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import time

from tools.hia_maintenance_judge import model_usage_tokens

PHASES = frozenset(("setup", "discovery", "model", "search", "verification",
                    "emission", "evaluation", "controller", "adoption",
                    "downstream_use", "recovery", "cleanup"))
STATUSES = frozenset(("completed", "rejected", "failed", "timed_out", "unknown"))
MAX_OBJECT = 16 << 20
MAX_BUNDLE = 512 << 20
MAX_OBJECTS = 16384
_DEFAULT_COHORT = object()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return sha256(encoded(value)).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_EVIDENCE: " + message)


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_regular(path, maximum=MAX_OBJECT, *, mode=None):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent,
            "physical absolute evidence path required")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid == os.geteuid() and 0 <= before.st_size <= maximum
                and (mode is None or stat.S_IMODE(before.st_mode) == mode),
                "ordinary owned evidence extent or mode differs")
        parts, offset = [], 0
        while offset < before.st_size:
            part = os.read(descriptor, min(65536, before.st_size - offset))
            require(part, "short complete evidence read")
            parts.append(part)
            offset += len(part)
        require(os.read(descriptor, 1) == b""
                and stamp(before) == stamp(os.fstat(descriptor)) == stamp(path.lstat()),
                "evidence path or complete bytes changed during readback")
        return b"".join(parts)
    finally:
        os.close(descriptor)


def write_new(path, raw, *, mode=0o400):
    path = Path(path)
    require(type(raw) is bytes and path.is_absolute()
            and path.parent.resolve(strict=True) == path.parent,
            "immutable bytes and a physical evidence parent required")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        offset = 0
        while offset < len(raw):
            count = os.write(descriptor, raw[offset:])
            require(count > 0, "short evidence publication")
            offset += count
        os.fchmod(descriptor, mode)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    require(read_regular(path, max(1, len(raw)), mode=mode) == raw,
            "complete published evidence differs")
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


class Evidence:
    """A fresh private, content-addressed bundle; no executable receipts."""

    def __init__(self, root):
        self.root = Path(root).absolute()
        require(self.root.parent.resolve(strict=True) == self.root.parent,
                "physical evidence destination required")
        self.root.mkdir(mode=0o700, exist_ok=False)
        (self.root / "objects").mkdir(mode=0o700)
        self.inventory, self.byte_size = {}, 0

    def put(self, value, *, binary=False):
        raw = value if binary else encoded(value)
        require(type(raw) is bytes and len(raw) <= MAX_OBJECT, "complete evidence object bound")
        key = sha256(raw).hexdigest()
        path = self.root / "objects" / key
        if key not in self.inventory:
            require(len(self.inventory) < MAX_OBJECTS and self.byte_size + len(raw) <= MAX_BUNDLE,
                    "original evidence bundle capacity exhausted")
            write_new(path, raw)
            self.inventory[key] = {"bytes": len(raw), "sha256": key}
            self.byte_size += len(raw)
        else:
            require(read_regular(path, max(1, len(raw)), mode=0o400) == raw,
                    "existing content-addressed object changed")
        return key

    def get(self, key):
        require(type(key) is str and re.fullmatch(r"[0-9a-f]{64}", key), "evidence digest")
        raw = read_regular(self.root / "objects" / key, mode=0o400)
        require(sha256(raw).hexdigest() == key, "complete evidence object digest differs")
        return raw

    def named(self, name, value):
        require(type(name) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", name),
                "simple immutable evidence name")
        write_new(self.root / name, encoded(value) + b"\n")


class CellJournal:
    """Every interval begins at the previous endpoint; overhead cannot vanish."""

    def __init__(self, evidence, *, cell_id, arm, task_id, budget,
                 origin_ns, deadline_ns, boot_id, clock=time.monotonic_ns,
                 scope="learner", cohort=_DEFAULT_COHORT):
        require(type(cell_id) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", cell_id),
                "stable original cell identity")
        require(type(scope) is str and scope in {"learner", "independent_audit"},
                "registered measurement scope")
        if cohort is _DEFAULT_COHORT:
            cohort = "heldout" if scope == "learner" else None
        require((scope == "learner" and type(cohort) is str
                 and cohort in {"calibration", "heldout"})
                or (scope == "independent_audit" and cohort is None),
                "registered learner cohort or no independent-audit cohort required")
        require((scope == "learner" and arm in {"fixed", "greedy", "ordinary", "ndu"})
                or (scope == "independent_audit" and arm is None), "registered arm")
        require(type(task_id) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", task_id),
                "stable original task identity")
        require(type(budget) is dict and set(budget) == {"wall_ns", "model_tokens"}
                and all(type(value) is int for value in budget.values())
                and budget == {"wall_ns": 180_000_000_000,
                               "model_tokens": 32768 if scope == "learner" else 0},
                "original wall and token allowance")
        now = clock()
        require(type(origin_ns) is type(deadline_ns) is type(now) is int
                and 0 <= origin_ns <= now < deadline_ns
                and deadline_ns - origin_ns == budget["wall_ns"],
                "the original supervisor interval is mandatory; child startup cannot renew it")
        actual_boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        require(type(boot_id) is str and boot_id == actual_boot, "original supervisor boot differs")
        self.evidence, self.clock = evidence, clock
        self.cell_id, self.arm, self.task_id = cell_id, arm, task_id
        self.scope, self.cohort = scope, cohort
        self.budget = deepcopy(budget)
        self.origin_ns = self.cursor_ns = origin_ns
        self.deadline_ns = deadline_ns
        self.boot_id = boot_id
        self.entries, self.pending, self.closed = [], None, False
        self.unknown_usage = False
        evidence.named("CELL-ORIGIN.json", {
            "schema": "hepta.hia.maintenance-cell-origin.v3", "cell_id": cell_id,
            "arm": arm, "scope": scope, "cohort": cohort, "task_id": task_id, "origin_ns": self.origin_ns,
            "deadline_ns": self.deadline_ns, "boot_id": self.boot_id, "budget": budget})

    def costs(self):
        now = self.clock()
        require(type(now) is int and now >= self.cursor_ns, "monotonic cost clock regressed")
        known = sum(row["model_tokens"] or 0 for row in self.entries)
        return {"original": deepcopy(self.budget), "observed_wall_ns": now - self.origin_ns,
                "observed_known_model_tokens": known, "model_usage_complete": not self.unknown_usage,
                "remaining_wall_ns": max(0, self.deadline_ns - now),
                "remaining_tokens": None if self.unknown_usage else max(0, self.budget["model_tokens"] - known)}

    def run(self, phase, label, operation, *, cleanup=False, model=False):
        require(not self.closed and self.pending is None and phase in PHASES and callable(operation),
                "one original complete phase at a time")
        before = self.clock()
        require(type(before) is int and before >= self.cursor_ns, "monotonic phase clock regressed")
        require(type(cleanup) is bool and type(model) is bool
                and (not cleanup or phase == "cleanup") and (not model or phase == "model"),
                "phase flags cannot bypass the original deadline or model accounting")
        require(self.scope == "learner" or (not model and phase != "model"),
                "independent audit cannot invoke or fund a provider turn")
        require(type(label) is str and 1 <= len(label.encode()) <= 512, "bounded phase label")
        require(cleanup or before < self.deadline_ns, "original cell deadline expired")
        require(not model or (not self.unknown_usage and self.costs()["remaining_tokens"] > 0),
                "original model usage is unknown or exhausted")
        identity = "event." + str(len(self.entries)).zfill(4)
        intent = {"schema": "hepta.hia.maintenance-phase-intent.v3", "cell_id": self.cell_id,
                  "id": identity, "phase": phase, "label": label,
                  "start_offset_ns": self.cursor_ns - self.origin_ns,
                  "operation_start_offset_ns": before - self.origin_ns,
                  "original_deadline_ns": self.deadline_ns}
        self.pending = self.evidence.put(intent)
        self.evidence.named(identity + ".intent.json", {"intent_sha256": self.pending})
        value, error, status, tokens = None, None, "completed", 0
        try:
            value = operation()
            if model:
                require(type(value) is dict, "provider receipt required")
                tokens = value.get("charged_model_tokens")
                require(tokens is None or type(tokens) is int and tokens >= 0, "exact provider usage")
                if tokens is not None:
                    require(tokens == model_usage_tokens(value.get("usage")),
                            "provider charge must equal complete original inclusive input and output totals")
                if value.get("provider_process_and_usage_settled") is not True:
                    status = "unknown"
                elif value.get("status") != "completed":
                    status = "rejected" if value.get("recoverable_content_rejection") is True else "failed"
        except BaseException as caught:
            error = caught
            status = "unknown"
            if model:
                tokens = None
        endpoint = self.clock()
        require(type(endpoint) is int and endpoint >= before, "monotonic phase endpoint regressed")
        event = {**intent, "schema": "hepta.hia.maintenance-phase-result.v3",
                 "intent_sha256": self.pending, "status": status,
                 "end_offset_ns": endpoint - self.origin_ns, "wall_ns": endpoint - self.cursor_ns,
                 "model_tokens": tokens, "output": value,
                 "error": None if error is None else {"type": type(error).__name__, "message": str(error)[:2048]},
                 "nested_timings_charged_separately": False}
        receipt = self.evidence.put(event)
        self.evidence.named(identity + ".result.json", {"receipt_sha256": receipt})
        self.entries.append({key: event[key] for key in ("id", "phase", "status", "wall_ns", "model_tokens")}
                            | {"receipt_sha256": receipt})
        self.cursor_ns, self.pending = endpoint, None
        self.unknown_usage |= tokens is None or (model and status == "unknown")
        if error is not None:
            raise error
        return value

    def close(self, cleanup=lambda: None):
        try:
            self.run("cleanup", "close original measurement interval", cleanup, cleanup=True)
        finally:
            self.closed = True

    def result(self):
        require(self.closed, "cell measurement interval is not terminal")
        total = sum(row["wall_ns"] for row in self.entries)
        require(total == self.cursor_ns - self.origin_ns, "cell intervals must be contiguous")
        return {"scope": self.scope, "cohort": self.cohort,
                "entries": deepcopy(self.entries), "measured_wall_ns": total,
                "known_model_tokens": sum(row["model_tokens"] or 0 for row in self.entries),
                "model_usage_complete": not self.unknown_usage, "pending_phase": self.pending,
                "original_deadline_ns": self.deadline_ns,
                "child_measurement_within_original_budget": total <= self.budget["wall_ns"]
                    and not self.unknown_usage and sum(row["model_tokens"] or 0 for row in self.entries)
                        <= self.budget["model_tokens"],
                "full_supervisor_lifetime_still_required": True,
                "last_receipt_serialization_is_outside_child_endpoint": True}
