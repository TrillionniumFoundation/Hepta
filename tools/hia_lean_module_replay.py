"""Cold, source-bound Lean modules and lossless finite-case replay.

This is an internal qualification helper, not an execution-authority reader.
The unchanged complete source stays the denominator. Only exact checked model
bodies, imports and the original axiom queries are relocated. Every case shares
one 60-second deadline and one MiB of captured output across all its units.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import time

CASE_SECONDS = 60.0
GATE_SECONDS = 900.0
MAX_SOURCE = 2 << 20
MAX_OUTPUT = 1 << 20
STANDARD_IMPORTS = frozenset({"Lean.Elab.Tactic.Omega"})
ALLOWED_AXIOMS = frozenset({"propext", "Quot.sound", "Classical.choice"})
NAME = r"[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*"
_CODE_MARKERS = re.compile(rb'/-|--|"')
_COMMENT_MARKERS = re.compile(rb"/-|-/")
_STRING_MARKERS = re.compile(rb'["\\]')
_BLANK_NON_NEWLINES = bytes(10 if value == 10 else 32 for value in range(256))
_DELIMITER_MARKERS = re.compile(r"[()\[\]{}⟨⟩⦃⦄]")


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def _file_digest(path):
    # Every check still reads and hashes every pinned byte. Stream the large
    # support libraries rather than allocating a second whole-file copy for
    # every model and case; no metadata or digest cache supplies admission.
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


@dataclass(frozen=True)
class Model:
    name: str
    path: Path
    sha256: str


def _visible(raw):
    """Blank nested comments and string contents without moving byte offsets."""
    data = bytearray(raw)
    index = 0
    while index < len(raw):
        marker = _CODE_MARKERS.search(raw, index)
        if marker is None:
            break
        start, token = marker.start(), marker.group()
        stop = marker.end()
        if token == b"--":
            newline = raw.find(b"\n", stop)
            stop = len(raw) if newline < 0 else newline
        elif token == b"/-":
            depth = 1
            while depth:
                nested = _COMMENT_MARKERS.search(raw, stop)
                require(nested is not None, "unterminated comment or string in complete Lean source")
                depth += 1 if nested.group() == b"/-" else -1
                stop = nested.end()
        else:
            while True:
                quoted = _STRING_MARKERS.search(raw, stop)
                require(quoted is not None, "unterminated comment or string in complete Lean source")
                stop = quoted.end()
                if quoted.group() == b'"':
                    break
                # One escaped byte, including a newline, cannot end a string.
                stop += 1
        data[start:stop] = raw[start:stop].translate(_BLANK_NON_NEWLINES)
        index = stop
    return bytes(data)


def _imports(raw):
    result, offset = [], 0
    for line in _visible(raw).splitlines(keepends=True):
        text = line.decode().strip()
        if re.match(r"^import\b", text):
            require(re.fullmatch(r"import " + NAME + r"(?: " + NAME + r")*", text),
                    "unsupported import syntax in reviewed model")
            result.append((offset, offset + len(line), tuple(text.split()[1:])))
        offset += len(line)
    return result


def inline_model(raw):
    ranges = _imports(raw)
    cursor, parts = 0, []
    for start, stop, _ in ranges:
        parts.append(raw[cursor:start]); cursor = stop
    parts.append(raw[cursor:])
    return b"".join(parts)


def _blank(raw, intervals):
    result = bytearray(raw)
    for start, stop in intervals:
        result[start:stop] = bytes(10 if value == 10 else 32 for value in raw[start:stop])
    return bytes(result)


def _snapshot(frames):
    return tuple((name, tuple(directives)) for name, directives in frames)


def _delimiters(text, stack):
    pairs = {"(": ")", "[": "]", "{": "}", "⟨": "⟩", "⦃": "⦄"}
    for char in _DELIMITER_MARKERS.findall(text):
        if char in pairs:
            stack.append(pairs[char])
        elif char in pairs.values():
            require(stack and stack[-1] == char, "unbalanced finite declaration delimiters")
            stack.pop()


def plan_case(raw, model_sources, *, boundaries=None, unit_bytes=512 * 1024):
    """Plan only complete declarations, preserving every original source byte."""
    require(type(raw) is bytes and 0 < len(raw) <= MAX_SOURCE, "original complete proof exceeds two MiB")
    raw.decode("utf-8")
    require(b"\r" not in raw and raw.endswith(b"\n"), "canonical LF-terminated complete source required")
    models = []
    for name, source in model_sources.items():
        stripped = inline_model(source)
        require(stripped.strip(), "empty reviewed model")
        full_count = raw.count(source)
        require(full_count <= 1, "reviewed model appears more than once in complete source: " + name)
        # The first original model retains its standard import; subsequent
        # exporters remove import lines. Accept only either exact byte form.
        body = source if full_count else stripped
        count = full_count or raw.count(body)
        require(count <= 1, "reviewed model appears more than once in complete source: " + name)
        if count:
            start = raw.index(body)
            require((start == 0 or raw[start - 1] == 10) and body.endswith(b"\n"),
                    "model is not a complete line-aligned source region")
            models.append({"name": name, "start": start, "stop": start + len(body),
                           "inline_sha256": digest(body)})
    models.sort(key=lambda item: item["start"])
    require(all(a["stop"] <= b["start"] for a, b in zip(models, models[1:])), "overlapping model regions")
    masked = _blank(raw, [(m["start"], m["stop"]) for m in models])
    visible = _visible(masked)
    frames, contexts, allowed = [(None, [])], {}, {0, len(raw)}
    directives, queries, offset, first_declaration, delimiters = [], [], 0, None, []
    for line in visible.splitlines(keepends=True):
        contexts[offset] = _snapshot(frames)
        original = raw[offset:offset + len(line)].decode()
        text = line.decode().rstrip("\n").rstrip()
        if not text.strip():
            offset += len(line); continue
        inside_declaration = bool(delimiters)
        _delimiters(text, delimiters)
        if text[0].isspace() or inside_declaration:
            offset += len(line); continue
        namespace = re.fullmatch(r"namespace (" + NAME + r")", text)
        ending = re.fullmatch(r"end(?: (" + NAME + r"))?", text)
        opening = re.fullmatch(r"open " + NAME + r"(?: " + NAME + r")*", text)
        attribute = re.fullmatch(r"attribute \[local irreducible\] " + NAME + r"(?: " + NAME + r")*", text)
        query = re.fullmatch(r"#print axioms (" + NAME + r")", text)
        importing = re.fullmatch(r"import " + NAME + r"(?: " + NAME + r")*", text)
        declaration = re.match(r"^(?:(?:noncomputable )?(?:def|theorem|abbrev|structure|inductive)\s+|example(?:\s|:))", text)
        require(namespace or ending or opening or attribute or query or importing or declaration,
                "unsupported top-level command in finite replay at byte " + str(offset))
        allowed.add(offset)
        if namespace:
            frames.append((namespace.group(1), []))
        elif ending:
            require(len(frames) > 1 and ending.group(1) in (None, frames[-1][0]), "namespace close differs")
            frames.pop()
        elif opening or attribute:
            frames[-1][1].append(original)
        elif importing:
            names = importing.group(0).split()[1:]
            require(len(frames) == 1 and first_declaration is None,
                    "late or namespace-local import cannot be hoisted")
            require(set(names) <= STANDARD_IMPORTS, "complete proof imports a foreign module")
            directives.append((offset, offset + len(line)))
        elif query:
            require(query.group(1).startswith("Hia") and "." in query.group(1),
                    "original axiom query must name its complete Hia declaration")
            queries.append({"name": query.group(1), "start": offset, "stop": offset + len(line), "text": original})
            directives.append((offset, offset + len(line)))
        if declaration and first_declaration is None:
            first_declaration = offset
        offset += len(line)
    contexts[len(raw)] = _snapshot(frames)
    require(len(frames) == 1 and not delimiters, "complete proof has an unclosed namespace or declaration")
    require(queries and len({q["name"] for q in queries}) == len(queries), "original axiom inventory is empty or duplicated")
    for model in models:
        require(len(contexts[model["start"]]) == 1, "a shared model appeared in a case-local namespace")
    allowed = sorted(point for point in allowed if not any(m["start"] < point < m["stop"] for m in models))
    if boundaries is None:
        require(type(unit_bytes) is int and 1 <= unit_bytes <= MAX_SOURCE, "invalid unit byte target")
        boundaries = [0]
        while boundaries[-1] < len(raw):
            start = boundaries[-1]
            choices = [point for point in allowed if start < point <= start + unit_bytes]
            stop = max(choices) if choices else next(point for point in allowed if point > start)
            boundaries.append(stop)
    require(type(boundaries) in (list, tuple) and 2 <= len(boundaries) <= 65,
            "one to sixty-four ordered declaration units required")
    require(all(type(point) is int and point in allowed for point in boundaries)
            and boundaries[0] == 0 and boundaries[-1] == len(raw)
            and all(a < b for a, b in zip(boundaries, boundaries[1:])),
            "unit plan omitted, reordered, overlapped or split original declarations")
    masked = _blank(masked, directives)
    units = [{"start": start, "stop": stop, "before": contexts[start], "after": contexts[stop],
              "original_sha256": digest(raw[start:stop]), "body": masked[start:stop]}
             for start, stop in zip(boundaries, boundaries[1:])]
    return {"source_sha256": digest(raw), "source_bytes": len(raw), "models": models,
            "queries": queries, "units": units, "all_original_bytes_accounted_for": True}


def _preamble(context):
    lines = []
    for name, directives in context:
        if name is not None:
            lines.append("namespace " + name + "\n")
        lines.extend(directives)
    return "".join(lines)


def _closings(context):
    return "".join("end " + name + "\n" for name, _ in reversed(context) if name is not None)



def _audit_original_axioms(log, expected, *, allow_declaration_errors=False):
    matches = re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    matches += [(name, "") for name in re.findall(r"^'([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(matches) == len(expected) and {name for name, _ in matches} == set(expected),
            "complete original axiom inventory was not audited exactly once")
    require(all({x.strip() for x in axioms.split(",") if x.strip()} <= ALLOWED_AXIOMS for _, axioms in matches)
            and "sorryAx" not in log and (allow_declaration_errors or "error:" not in log),
            "unexpected axiom or proof error")


def original_module_error_lines(process, raw):
    """Map checked replay-unit errors back to the complete retained source.

    A failure in an import, restored directive or generated closer is not an
    original declaration failure. The complete source hash, original unit
    regions and newline-preserving replay plan remain part of the evidence.
    """
    require(process["source_sha256"] == digest(raw), "entry refusal source identity changed")
    errors, locations = [], []
    for index, unit in enumerate(process["units"]):
        observed = [int(line) for line in re.findall(r":(\d+):\d+: error:",
            unit["process"]["stdout"] + unit["process"]["stderr"])]
        if not observed:
            continue
        require(not unit["audit"], "entry refusal failed in the final axiom audit")
        audit_start = unit.get("axiom_audit_start_line")
        require(audit_start is None or all(line < audit_start for line in observed),
                "entry refusal failed in the appended axiom audit")
        start, stop = unit["start"], unit["stop"]
        require(digest(raw[start:stop]) == unit["original_sha256"], "entry refusal unit region changed")
        header_lines = len(process["model_regions"]) + int(index > 0)
        header_lines += _preamble(unit["before"]).count("\n")
        body_lines = raw[start:stop].count(b"\n")
        first_original = raw[:start].count(b"\n")
        for line in observed:
            require(header_lines < line <= header_lines + body_lines,
                    "entry refusal failed outside the original source region")
            original = first_original + line - header_lines
            errors.append(original)
            locations.append({"unit": unit["name"], "unit_line": line,
                "original_line": original, "original_start_byte": start,
                "original_stop_byte": stop, "restored_header_lines": header_lines})
    return errors, locations




def original_module_refusal_lines(process, raw):
    """A bounded real kernel refusal, with every original query still audited."""
    require(process["status"] == "FAILED" and process["returncode"] not in (None, 0)
            and process["timed_out"] is False and process["output_limit_exceeded"] is False
            and process["output_decode_error"] is False and process.get("failure_kind") == "kernel_exit"
            and all(unit["process"].get("child_reaped") is True for unit in process["units"]),
            "replay did not complete an original bounded kernel refusal"
            + "; failure_kind=" + str(process.get("failure_kind"))
            + "; failed_unit=" + str(process.get("failed_unit"))
            + "; timed_out=" + str(process.get("timed_out"))
            + "; elapsed_seconds=" + str(process.get("elapsed_seconds")))
    errors, locations = original_module_error_lines(process, raw)
    require(errors, "original kernel refusal has no retained declaration error")
    _audit_original_axioms(process["stdout"] + process["stderr"], process["axiom_inventory"],
                           allow_declaration_errors=True)
    return errors, locations


def _run(command, cwd, environment, deadline, output_budget):
    """Capture shared stdout/stderr bytes and retire this exact helper on failure."""
    started = time.monotonic()
    output = {"stdout": bytearray(), "stderr": bytearray()}
    result = {"command": command, "returncode": None, "timed_out": False,
              "output_limit_exceeded": False, "output_decode_error": False, "child_reaped": False,
              "child_pid": None, "retirement_after_failure_seconds": 0.0,
              "raw_returncode": None, "launched": False, "timeout_reason": None,
              "phase": Path(command[-1]).stem if command[-1].endswith(".lean") else "kernel_process",
              "started_monotonic": started, "deadline_monotonic": deadline,
              "deadline_seconds_remaining_at_start": max(0.0, deadline - started),
              "cleanup_reserve_seconds": 0.25}
    child = None
    try:
        require(output_budget >= 0, "negative remaining output allowance")
        if deadline - started <= 0.25:
            result["timed_out"] = True
            result["timeout_reason"] = "insufficient_budget_before_launch"
            return result
        child = subprocess.Popen(command, cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0, start_new_session=True)
        result["child_pid"] = child.pid
        result["launched"] = True
        io_deadline = deadline - 0.25
        with selectors.DefaultSelector() as selected:
            for name in ("stdout", "stderr"):
                stream = getattr(child, name); os.set_blocking(stream.fileno(), False)
                selected.register(stream, selectors.EVENT_READ, name)
            while selected.get_map():
                remaining = io_deadline - time.monotonic()
                if remaining <= 0:
                    result["timed_out"] = True
                    result["timeout_reason"] = "io_deadline"
                    break
                for key, _ in selected.select(remaining):
                    if time.monotonic() >= io_deadline:
                        result["timed_out"] = True
                        result["timeout_reason"] = "io_deadline"
                        break
                    allowance = output_budget - sum(map(len, output.values()))
                    try:
                        chunk = os.read(key.fd, min(65536, allowance + 1))
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selected.unregister(key.fileobj); key.fileobj.close()
                    else:
                        output[key.data].extend(chunk[:allowance])
                        if len(chunk) > allowance:
                            result["output_limit_exceeded"] = True; break
                if result["timed_out"] or result["output_limit_exceeded"]:
                    break
        if not result["timed_out"] and not result["output_limit_exceeded"]:
            try:
                child.wait(timeout=max(0.001, io_deadline - time.monotonic()))
                result["timed_out"] = time.monotonic() >= io_deadline
                result["returncode"] = None if result["timed_out"] else child.returncode
                if result["timed_out"]:
                    result["timeout_reason"] = "io_deadline_after_exit"
            except subprocess.TimeoutExpired:
                result["timed_out"] = True
                result["timeout_reason"] = "child_wait_deadline"
    finally:
        if child is not None:
            if child.returncode is None:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except OSError:
                    pass
                remaining = deadline - time.monotonic()
                if remaining > 0:
                    try:
                        child.wait(timeout=remaining)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                if child.returncode is None:
                    # The original deadline has already failed. Retire this
                    # held original child after SIGKILL, without authorizing
                    # more Lean execution or accepting a late successful exit.
                    result.update(returncode=None, timed_out=True)
                    result["timeout_reason"] = result["timeout_reason"] or "child_retirement_after_failure"
                    retirement_started = time.monotonic()
                    try:
                        child.wait(timeout=3.0)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                    result["retirement_after_failure_seconds"] = time.monotonic() - retirement_started
            result["child_reaped"] = child.returncode is not None
            result["raw_returncode"] = child.returncode
            for stream in (child.stdout, child.stderr):
                if stream is not None:
                    stream.close()
        try:
            decoded = {name: bytes(value).decode("utf-8") for name, value in output.items()}
        except UnicodeDecodeError:
            decoded = {name: bytes(value).decode("utf-8", "replace") for name, value in output.items()}
            result.update(returncode=None, output_decode_error=True)
        result.update(**decoded, captured_output_bytes=sum(map(len, output.values())),
                      elapsed_seconds=time.monotonic() - started)
        if time.monotonic() > deadline:
            result.update(returncode=None, timed_out=True)
            result["timeout_reason"] = result["timeout_reason"] or "process_deadline_after_retirement_and_decode"
    return result


class ColdModules:
    def __init__(self, executable, directory, models, *, expected_kernel_sha256,
                 support, overall_deadline):
        now = time.monotonic()
        require(now < overall_deadline <= now + GATE_SECONDS, "original absolute gate deadline required")
        self.executable = Path(executable).resolve(strict=True)
        require(_file_digest(self.executable) == expected_kernel_sha256, "pinned Lean binary differs")
        self.kernel_sha256, self.support = expected_kernel_sha256, dict(support)
        require(self.support, "original pinned support manifest is required")
        self.sysroot = self.executable.parent.parent
        self.models, self.model_sources = tuple(models), {}
        known = set(STANDARD_IMPORTS)
        for model in self.models:
            require(re.fullmatch(r"Hia[A-Za-z_0-9]+", model.name) and model.name not in known, "invalid or repeated model name")
            raw = Path(model.path).read_bytes()
            require(0 < len(raw) <= MAX_SOURCE and digest(raw) == model.sha256, "reviewed model source differs: " + model.name)
            require(all(set(names) <= known for _, _, names in _imports(raw)), "model dependency order or scope differs")
            self.model_sources[model.name] = raw; known.add(model.name)
        require(self.models and len(self.models) <= 32, "bounded nonempty fixed model inventory required")
        self.directory = Path(directory).absolute(); self.directory.mkdir(parents=True, exist_ok=False, mode=0o700)
        self.model_directory = self.directory / "models"; self.model_directory.mkdir(mode=0o700)
        self.overall_deadline, self.compiled, self.case_index = overall_deadline, {}, 0
        self.report = {"schema": "hepta.hia.cold-lean-modules.v1", "kernel_sha256": self.kernel_sha256,
            "models": [], "status": "STARTED", "overall_deadline_monotonic": overall_deadline,
            "persistent_cache_reused": False, "kernel_threads": 1}
        self._unchanged()

    def _environment(self, paths):
        environment = dict(os.environ)
        environment.pop("LEAN_SRC_PATH", None)
        environment["LEAN_PATH"] = os.pathsep.join(str(path) for path in paths)
        environment["LEAN_SYSROOT"] = str(self.sysroot)
        return environment

    def _unchanged(self):
        require(_file_digest(self.executable) == self.kernel_sha256, "Lean binary changed")
        for relative, expected in self.support.items():
            path = Path(relative)
            require(not path.is_absolute() and ".." not in path.parts, "unsafe support manifest path")
            require(_file_digest(self.sysroot / path) == expected, "pinned Lean support changed: " + relative)
        for model in self.models:
            require(Path(model.path).read_bytes() == self.model_sources[model.name], "reviewed model changed during replay")
        for relative, expected in self.compiled.items():
            require(_file_digest(self.directory / relative) == expected, "cold compiled module changed")

    def cold_compile(self):
        require(self.report["status"] == "STARTED", "cold model context cannot be rebuilt or reused")
        started, used = time.monotonic(), 0
        try:
            for model in self.models:
                self._unchanged()
                source = self.model_directory / (model.name + ".lean")
                source.write_bytes(self.model_sources[model.name])
                target = source.with_suffix(".olean")
                process = _run([str(self.executable), "-o", str(target), "-DElab.async=false", "-j1", str(source)], self.model_directory,
                    self._environment([self.model_directory]), min(time.monotonic() + CASE_SECONDS, self.overall_deadline),
                    MAX_OUTPUT - used)
                used += process["captured_output_bytes"]
                row = {"name": model.name, "source_sha256": model.sha256, "process": process}
                self.report["models"].append(row)
                require(process["returncode"] == 0 and process["child_reaped"] and not process["timed_out"]
                        and not process["output_limit_exceeded"] and not process["output_decode_error"],
                        "cold model kernel check failed: " + model.name)
                require(source.read_bytes() == self.model_sources[model.name] and target.is_file(), "cold model artifact changed or absent")
                key = str(target.relative_to(self.directory)); self.compiled[key] = _file_digest(target)
                row["olean_sha256"] = self.compiled[key]
            self._unchanged()
            require(time.monotonic() < self.overall_deadline, "original overall gate deadline expired")
            self.report["status"] = "PASS"
        except BaseException:
            self.report["status"] = "FAILED"
            raise
        finally:
            self.report.update(elapsed_seconds=time.monotonic() - started, captured_output_bytes=used)
            write_json(self.directory / "cold-models.json", self.report)
        return self.report

    def check_case(self, source_path, *, boundaries=None, unit_bytes=512 * 1024, append_audit=False,
                   required_models=None):
        started = time.monotonic(); deadline = min(started + CASE_SECONDS, self.overall_deadline)
        require(self.report["status"] == "PASS", "all fixed models must first pass a fresh cold build")
        self._unchanged()
        source_path = Path(source_path).resolve(strict=True); raw = source_path.read_bytes()
        plan = plan_case(raw, self.model_sources, boundaries=boundaries, unit_bytes=unit_bytes)
        # Complete cases retain the entire fixed inventory by default. Local
        # refusal bases name an explicit reviewed dependency-closed subset;
        # the actual proof cannot silently choose a smaller inventory itself.
        required = tuple(model.name for model in self.models) if required_models is None else required_models
        require(type(required) in (tuple, list) and required and all(type(name) is str for name in required),
                "an explicit nonempty model inventory is required")
        require(tuple(required) == tuple(model.name for model in self.models if model.name in required),
                "required model inventory is unknown, duplicated or reordered")
        known = set(STANDARD_IMPORTS)
        for name in required:
            require(all(set(names) <= known for _, _, names in _imports(self.model_sources[name])),
                    "required model inventory is not dependency-closed")
            known.add(name)
        require(len(plan["models"]) == len(required)
                and {row["name"] for row in plan["models"]} == set(required),
                "cold model inventory differs from exact bodies in the original complete proof")
        admission_seconds = time.monotonic() - started
        case = self.directory / ("case_" + str(self.case_index)); self.case_index += 1
        case.mkdir(mode=0o700)
        environment = self._environment([case, self.model_directory])
        imports = "".join("import " + name + "\n" for name in required)
        result = {"returncode": 0, "timed_out": False, "output_limit_exceeded": False,
            "output_decode_error": False, "status": "STARTED", "stdout": "", "stderr": "", "units": [],
            "kernel_threads": 1,
            "phase": source_path.stem,
            "whole_gate_seconds_remaining_at_start": max(0.0, self.overall_deadline - started),
            "source_sha256": plan["source_sha256"], "source_bytes": len(raw), "original_case_seconds": CASE_SECONDS,
            "required_models": list(required),
            "shared_deadline_monotonic": deadline, "all_original_bytes_accounted_for": True,
            "axiom_inventory": [q["name"] for q in plan["queries"]],
            "planned_declaration_units": len(plan["units"]),
            "source_admission_seconds": admission_seconds,
            "deadline_constraint": "whole_gate" if deadline == self.overall_deadline else "case"}
        # The synchronous last declaration unit can also run every original
        # axiom query, avoiding a new process that reloads the complete chain.
        # This changes neither the query inventory nor any shared admission,
        # deadline, output or dependency check. Separate replay stays available.
        append_audit = bool(append_audit and plan["units"])
        result["audit_mode"] = "last_declaration_unit" if append_audit else "separate_unit"
        audit_text = "".join(q["text"] for q in plan["queries"])
        units = plan["units"] if append_audit else plan["units"] + [None]
        used, previous = 0, None
        try:
            for index, unit in enumerate(units):
                name = "HiaReplayUnit" + str(index)
                header = imports + ("import " + previous + "\n" if previous else "")
                includes_audit = unit is None or (append_audit and index == len(units) - 1)
                if unit is None:
                    payload = header.encode()
                else:
                    payload = (header + _preamble(unit["before"])).encode() + unit["body"] + _closings(unit["after"]).encode()
                audit_start_line = payload.count(b"\n") + 1 if includes_audit else None
                if includes_audit:
                    payload += audit_text.encode()
                require(len(payload) <= MAX_SOURCE, "rendered declaration unit exceeds the original source bound")
                source = case / (name + ".lean"); source.write_bytes(payload); target = source.with_suffix(".olean")
                remaining = max(0.0, deadline - time.monotonic())
                process = _run([str(self.executable), "-o", str(target), "-DElab.async=false", "-j1", str(source)], case, environment, deadline, MAX_OUTPUT - used)
                process["deadline_constraint"] = result["deadline_constraint"]
                used += process["captured_output_bytes"]
                result["stdout"] += process["stdout"]; result["stderr"] += process["stderr"]
                row = {"name": name, "audit": unit is None, "source_sha256": digest(payload),
                       "includes_axiom_audit": includes_audit, "axiom_audit_start_line": audit_start_line,
                       "source_bytes": len(payload), "process": process,
                       "case_seconds_remaining_at_start": remaining}
                if unit is not None:
                    row.update(start=unit["start"], stop=unit["stop"], original_sha256=unit["original_sha256"],
                               before=unit["before"], after=unit["after"])
                result["units"].append(row)
                require(source.read_bytes() == payload and source_path.read_bytes() == raw, "proof source changed during replay")
                if process["returncode"] != 0 or process["timed_out"] or process["output_limit_exceeded"] or process["output_decode_error"] or not process["child_reaped"]:
                    result.update(returncode=process["returncode"], timed_out=process["timed_out"],
                                  output_limit_exceeded=process["output_limit_exceeded"],
                                  output_decode_error=process["output_decode_error"], failed_unit=name,
                                  failure_kind=("case_deadline" if process["timed_out"] else
                                                "output_limit" if process["output_limit_exceeded"] else
                                                "output_decode" if process["output_decode_error"] else
                                                "child_not_reaped" if not process["child_reaped"] else
                                                "kernel_exit"))
                    if not process["child_reaped"]:
                        result["returncode"] = None
                    break
                require(target.is_file(), "checked unit did not produce its compiled module")
                row["olean_sha256"] = _file_digest(target)
                self.compiled[str(target.relative_to(self.directory))] = row["olean_sha256"]
                previous = name
            integrity_started = time.monotonic()
            self._unchanged()
            result["final_integrity_seconds"] = time.monotonic() - integrity_started
            if result["returncode"] == 0 and not result["timed_out"] and not result["output_limit_exceeded"] and not result["output_decode_error"]:
                _audit_original_axioms(result["stdout"] + result["stderr"], result["axiom_inventory"])
                result["axiom_audit_complete"] = True
                result["status"] = "PASS"
            else:
                result["status"] = "FAILED"
        except BaseException as error:
            result.update(returncode=None, status="FAILED", error={"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            result.update(elapsed_seconds=time.monotonic() - started, captured_output_bytes=used,
                          model_regions=plan["models"], command=[row["process"]["command"] for row in result["units"]],
                          kernel_seconds=sum(row["process"].get("elapsed_seconds", 0.0) for row in result["units"]))
            if time.monotonic() > deadline:
                result.update(returncode=None, timed_out=True, status="FAILED")
                result.setdefault("failure_kind", "case_deadline")
            write_json(case / "process.json", result)
        return result
