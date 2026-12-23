"""Replay exact refusal sources with one freshly checked invariant prefix.

Only a byte-identical, closed prefix may be imported. The complete original
source remains the evidence denominator, and every changed declaration still
runs in the original kernel with its original line number. No persistent cache
or serialized success receipt supplies admission.
"""
from __future__ import annotations

from pathlib import Path
import re
import time

from tools.hia_capability_trace import require
from tools import hia_lean_module_replay as modules
from tools.qualify_hia_capability_trace import file_digest, lean_failure_message, run_lean


class CheckedPrefix:
    NAME = "HiaCountedRefusalPrefix"

    def __init__(self, executable, directory, raw, model_sources, *, overall_deadline,
                 retain_bytes, retain_json, retained):
        self.executable = Path(executable)
        self.directory = Path(directory).absolute()
        self.raw = raw
        plan = modules.plan_case(raw, model_sources, boundaries=[0, len(raw)])
        # Unlike ordinary model replay, importing the whole prefix must also
        # preserve lexical directives in the models themselves. Inspect the
        # unmasked bytes so a new model-level `open` cannot disappear silently.
        scope = modules.plan_case(raw, {}, boundaries=[0, len(raw)])
        require(scope["units"][0]["after"] == ((None, ()),),
                "shared refusal prefix must end with no open namespace or local directives")
        self.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
        self.source = self.directory / (self.NAME + ".lean")
        self.target = self.source.with_suffix(".olean")
        self.retain_bytes, self.retain_json, self.retained = retain_bytes, retain_json, retained
        self.deadline, self.index = overall_deadline, 0
        self.source_identity = retain_bytes(self.source, raw, retained)
        self.process = run_lean(self.executable, self.source, deadline=overall_deadline,
                                module_output=self.target)
        retain_json(self.directory / "prefix-process.json", self.process, retained)
        require(self.process["returncode"] == 0 and not self.process["timed_out"],
                lean_failure_message(self.process, "original kernel refused the shared refusal prefix"))
        log = self.process["stdout"] + self.process["stderr"]
        expected = [row["name"] for row in plan["queries"]]
        matches = re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
        matches += [(name, "") for name in re.findall(
            r"^'([^']+)' does not depend on any axioms$", log, re.M)]
        require(len(matches) == len(expected) and {name for name, _ in matches} == set(expected),
                "shared refusal prefix axiom inventory differs")
        require(all({p.strip() for p in axioms.split(",") if p.strip()} <= modules.ALLOWED_AXIOMS
                    for _, axioms in matches) and "sorryAx" not in log and "error:" not in log,
                "shared refusal prefix has an unexpected axiom or proof error")
        require(self.target.is_file(), "shared refusal prefix produced no compiled module")
        self.compiled_digest = file_digest(self.target)
        retain_bytes(self.target, self.target.read_bytes(), retained)
        self._unchanged()
        self.manifest = {"schema": "hepta.hia.same-run-refusal-prefix.v1",
            "source": self.source_identity, "olean_sha256": self.compiled_digest,
            "axiom_inventory": expected, "axiom_audit_complete": True,
            "persistent_cache_reused": False, "original_source_required_for_each_check": True,
            "prefix_kernel_seconds": self.process["elapsed_seconds"]}
        retain_json(self.directory / "prefix.json", self.manifest, retained)

    def _unchanged(self):
        require(self.source.read_bytes() == self.raw, "shared refusal prefix source changed")
        require(file_digest(self.target) == self.compiled_digest, "shared refusal compiled prefix changed")

    def check(self, source):
        started = time.monotonic()
        source = Path(source)
        raw = source.read_bytes()
        require(0 < len(raw) <= modules.MAX_SOURCE and raw.endswith(b"\n") and b"\r" not in raw,
                "original refusal source exceeds its byte or newline profile")
        require(raw.startswith(self.raw) and len(raw) > len(self.raw),
                "refusal source lost its exact checked prefix")
        self._unchanged()
        prefix_lines = self.raw.count(b"\n")
        require(prefix_lines >= 1, "shared refusal prefix has no complete source line")
        # Blank only the imported original prefix; every suffix byte and source
        # line stays unchanged. An import failure is at line 1 and therefore
        # cannot qualify as a refusal at a later changed declaration.
        payload = ("import " + self.NAME + "\n").encode() + b"\n" * (prefix_lines - 1) + raw[len(self.raw):]
        replay = self.directory / ("replay_" + str(self.index) + ".lean")
        self.index += 1
        replay_identity = self.retain_bytes(replay, payload, self.retained)
        process = run_lean(self.executable, replay, deadline=self.deadline,
                           import_paths=(self.directory,))
        require(source.read_bytes() == raw and replay.read_bytes() == payload,
                "original or replayed refusal source changed during kernel check")
        self._unchanged()
        # Axiom output from the checked shared prefix is attached explicitly;
        # the per-case process only elaborates the unchanged original suffix.
        process["kernel_stdout"] = process["stdout"]
        process["kernel_stderr"] = process["stderr"]
        process["stdout"] = self.process["stdout"] + process["stdout"]
        process["stderr"] = self.process["stderr"] + process["stderr"]
        require(len(process["stdout"].encode()) + len(process["stderr"].encode()) <= modules.MAX_OUTPUT,
                "original refusal output budget exceeded")
        process.update(phase=source.stem, kernel_seconds=process["elapsed_seconds"],
                       elapsed_seconds=time.monotonic() - started,
                       shared_prefix={"source": self.source_identity, "olean_sha256": self.compiled_digest,
                           "same_run_kernel_checked": True, "prefix_axiom_output_attached": True,
                           "original_source_sha256": modules.digest(raw), "original_source_bytes": len(raw),
                           "replay_source": replay_identity, "original_suffix_start_byte": len(self.raw),
                           "original_error_line_numbers_preserved": True,
                           "all_original_bytes_accounted_for": True})
        if time.monotonic() > self.deadline:
            process.update(returncode=None, timed_out=True,
                           timeout_reason=process["timeout_reason"] or "whole_gate_deadline_after_integrity")
        return process
