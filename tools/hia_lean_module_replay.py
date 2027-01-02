"""Cold, source-bound Lean modules and lossless finite-case replay.

This is an internal qualification helper, not an execution-authority reader.
The unchanged complete source stays the denominator. Only exact checked model
bodies, imports and the original axiom queries are relocated. Every case shares
one 60-second deadline and one MiB of captured output across all its units.
"""
from __future__ import annotations

from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import time

_CASE_PLANNING = ContextVar("hia_case_planning_facts", default=None)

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


def _scan_case_facts(raw, model_sources):
    """Read the complete immutable proof once, retaining every original fact."""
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
    return {"models": models, "queries": queries, "allowed": tuple(allowed),
            "contexts": contexts, "masked": _blank(masked, directives)}


@contextmanager
def _case_planning():
    """Share only immutable parsing facts within one already-started case."""
    token = _CASE_PLANNING.set({})
    try:
        yield
    finally:
        _CASE_PLANNING.reset(token)


def _case_facts(raw, model_sources):
    cache = _CASE_PLANNING.get()
    # Non-immutable callers retain the original uncached validation path.
    cacheable = (type(raw) is bytes
                 and all(type(name) is str and type(source) is bytes
                         for name, source in model_sources.items()))
    key = (raw, tuple(model_sources.items())) if cacheable else None
    if cache is not None and key is not None and cache.get("key") == key:
        return cache["facts"]
    facts = _scan_case_facts(raw, model_sources)
    if cache is not None and key is not None:
        cache.clear()
        cache.update(key=key, facts=facts)
    return facts


def plan_case(raw, model_sources, *, boundaries=None, unit_bytes=512 * 1024):
    """Plan only complete declarations, preserving every original source byte."""
    facts = _case_facts(raw, model_sources)
    models = [dict(model) for model in facts["models"]]
    queries = [dict(query) for query in facts["queries"]]
    allowed, contexts, masked = facts["allowed"], facts["contexts"], facts["masked"]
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
        # A DAG unit can import several prior declarations, whereas a serial
        # replay imports only its immediate predecessor. Count the actual
        # checked dependency inventory before mapping an original error.
        if process.get("declaration_dependency_organization"):
            dependencies = process["dependency_inventory"][unit["index"]]
            require(unit["dependencies"] == dependencies,
                    "entry refusal declaration dependencies changed")
            header_lines = len(process["model_regions"]) + len(dependencies)
        else:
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
        support = tuple(self.support.items())
        def read_support(relative):
            path = Path(relative)
            require(not path.is_absolute() and ".." not in path.parts, "unsafe support manifest path")
            return _file_digest(self.sysroot / path)
        # No kernel child is active at these before/after observations. Every
        # support byte is read afresh within the original case/gate deadline.
        # Join every submitted read before comparing in the original order;
        # the first original mismatch or read error remains the reported one.
        with ThreadPoolExecutor(max_workers=2, thread_name_prefix="hia_lean_support") as pool:
            futures = [pool.submit(read_support, relative) for relative, _ in support]
        for (relative, expected), future in zip(support, futures):
            require(future.result() == expected, "pinned Lean support changed: " + relative)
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


def _close_all(items, primary=None):
    errors=[]
    for item in items:
        try: item.close()
        except BaseException as error: errors.append(error)
    if primary is not None:
        for error in errors: primary.add_note("close: "+repr(error))
    elif errors:
        for error in errors[1:]: errors[0].add_note("close: "+repr(error))
        raise errors[0]

def _exited_without_reap(child):
    """Keep the original group leader's PID reserved until group cleanup."""
    result = os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    if result is None:
        return None
    require(result.si_pid == child.pid and result.si_code in
            (os.CLD_EXITED, os.CLD_KILLED, os.CLD_DUMPED),
            "original child exit observation differs")
    return result.si_status if result.si_code == os.CLD_EXITED else -result.si_status

def run_batch(commands,cwd,environment,deadline,output_budget,*,refill=None,completed=None):
    """At most two original groups share one absolute deadline and byte allowance."""
    require(type(commands) is list and 1<=len(commands)<=2,"one or two commands required")
    require(type(output_budget) is int and output_budget>=0,"negative remaining output allowance")
    require((refill is None)==(completed is None)and(refill is None or(callable(refill)and callable(completed))),"paired bounded refill callbacks required")
    commands=list(commands);retired=set()
    started=time.monotonic();io_deadline=deadline-0.25
    children=[];streams=[];results=[];exit_codes=[];selected=selectors.DefaultSelector()
    primary=None;stop_reason=None;used=0
    def add_result(argv):
        exit_codes.append(None)
        results.append({"command":argv,"returncode":None,"raw_returncode":None,
            "timed_out":False,"output_limit_exceeded":False,"output_decode_error":False,
            "child_reaped":False,"child_pid":None,"launched":False,
            "started_monotonic":None,"deadline_monotonic":deadline,
            "exit_observed_monotonic":None,"streams_eof_observed_monotonic":None,
            "cleanup_reserve_seconds":0.25,"retirement_after_failure_seconds":0.0,
            "stdout":"","stderr":"","captured_output_bytes":0,"elapsed_seconds":0.0,
            "_raw":{"stdout":bytearray(),"stderr":bytearray()}})
    for argv in commands:add_result(argv)
    def launch(index):
        if time.monotonic()>=io_deadline:return False
        child_started=time.monotonic()
        child=subprocess.Popen(commands[index],cwd=cwd,env=environment,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,start_new_session=True)
        children.append(child)
        results[index].update(child_pid=child.pid,launched=True,started_monotonic=child_started,
            deadline_seconds_remaining_at_start=deadline-child_started)
        for name in ("stdout","stderr"):
            stream=getattr(child,name);streams.append(stream);os.set_blocking(stream.fileno(),False)
            selected.register(stream,selectors.EVENT_READ,(index,name))
        return True
    try:
        if started>=io_deadline:
            stop_reason="insufficient_budget_before_launch"
        else:
            for index in range(len(commands)):
                if not launch(index):
                    stop_reason="io_deadline_before_launch";break
            while stop_reason is None:
                now=time.monotonic()
                if now>=io_deadline:
                    stop_reason="io_deadline";break
                for index,child in enumerate(children):
                    if index in retired:continue
                    code=_exited_without_reap(child)
                    if code is not None:
                        exit_codes[index]=code
                        results[index]["raw_returncode"]=code
                        if results[index]["exit_observed_monotonic"] is None:
                            results[index]["exit_observed_monotonic"]=time.monotonic()
                        if code!=0:
                            stop_reason="kernel_exit";break
                if stop_reason is not None:break
                if refill is not None:
                    for index,child in enumerate(children):
                        if index in retired or exit_codes[index]!=0:continue
                        if any(key.data[0]==index for key in selected.get_map().values()):continue
                        # Hold the original leader until both streams are at
                        # EOF, then reap it before making its slot reusable.
                        child.wait(timeout=max(0.001,deadline-time.monotonic()))
                        require(child.returncode==0,"completed kernel leader changed exit")
                        row=results[index]
                        try:
                            decoded={name:bytes(value).decode("utf-8")for name,value in row["_raw"].items()}
                        except UnicodeDecodeError:
                            row["output_decode_error"]=True;stop_reason="output_decode";break
                        row.update(decoded,returncode=0,raw_returncode=0,child_reaped=True,
                            output_capture_complete=True,batch_stop_reason=None,timeout_reason=None,
                            sibling_failure_retirement=False,
                            elapsed_seconds=time.monotonic()-row["started_monotonic"],
                            captured_output_bytes=sum(len(value)for value in row["_raw"].values()))
                        del row["_raw"];retired.add(index)
                        completed(index,row)
                    if stop_reason is not None:break
                    while len(children)-len(retired)<2:
                        if time.monotonic()>=io_deadline:
                            stop_reason="io_deadline_before_refill";break
                        argv=refill()
                        if argv is None:break
                        require(type(argv)is list and argv and all(type(value)is str for value in argv),
                                "refilled command must be an explicit argv")
                        require(len(commands)<64,"bounded declaration queue exceeded")
                        commands.append(argv);add_result(argv)
                        if not launch(len(commands)-1):
                            stop_reason="io_deadline_before_refill";break
                    if stop_reason is not None:break
                if not selected.get_map() and all(exit_codes[index] is not None for index in range(len(children))):
                    break
                # EOF can precede the leader's exit by a short interval.
                # Keep the leader held, but do not delay each dependent unit
                # by the ordinary live-output poll once both pipes are closed.
                awaiting_exit=any(results[index]["streams_eof_observed_monotonic"] is not None
                    and exit_codes[index] is None
                    for index in range(len(children)) if index not in retired)
                poll_seconds=0.005 if awaiting_exit else 0.05
                for key,_ in selected.select(min(poll_seconds,max(0.0,io_deadline-time.monotonic()))):
                    if time.monotonic()>=io_deadline:
                        stop_reason="io_deadline";break
                    index,name=key.data;allowance=output_budget-used
                    try:chunk=os.read(key.fd,min(65536,allowance+1))
                    except BlockingIOError:continue
                    if not chunk:
                        selected.unregister(key.fileobj)
                        if not any(other.data[0]==index for other in selected.get_map().values()):
                            results[index]["streams_eof_observed_monotonic"]=time.monotonic()
                        continue
                    kept=chunk[:allowance];results[index]["_raw"][name].extend(kept);used+=len(kept)
                    if len(chunk)>allowance:
                        results[index]["output_limit_exceeded"]=True
                        stop_reason="output_limit";break
    except BaseException as error:
        primary=error;stop_reason="owner_exception"
    finally:
        failure=stop_reason is not None
        for child in children:
            if child.returncode is None and failure:
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                except BaseException as error:
                    if primary is None:primary=error
                    else:primary.add_note("original group signal: "+repr(error))
        original_cleanup_deadline=deadline
        for child in children:
            if child.returncode is None:
                try:child.wait(timeout=max(0.001,original_cleanup_deadline-time.monotonic()))
                except subprocess.TimeoutExpired:pass
                except BaseException as error:
                    if primary is None:primary=error
                    else:primary.add_note("original child wait: "+repr(error))
        if any(child.returncode is None for child in children):
            stop_reason=stop_reason or "child_retirement_after_failure"
            retirement_started=time.monotonic();retirement_deadline=retirement_started+3.0
            for child in children:
                if child.returncode is None:
                    try:os.killpg(child.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    except BaseException as error:
                        if primary is None:primary=error
                        else:primary.add_note("late original group signal: "+repr(error))
                    try:child.wait(timeout=max(0.001,retirement_deadline-time.monotonic()))
                    except subprocess.TimeoutExpired:pass
                    except BaseException as error:
                        if primary is None:primary=error
                        else:primary.add_note("late original child wait: "+repr(error))
            retirement=time.monotonic()-retirement_started
            for result in results:result["retirement_after_failure_seconds"]=retirement
        drain_incomplete=False
        try:
            if failure and selected.get_map():
                drain_deadline=min(max(deadline,time.monotonic()+0.25),time.monotonic()+3.0)
                while selected.get_map():
                    if time.monotonic()>=drain_deadline:
                        drain_incomplete=True;break
                    events=selected.select(min(0.05,max(0.0,drain_deadline-time.monotonic())))
                    for key,_ in events:
                        index,name=key.data;allowance=output_budget-used
                        try:chunk=os.read(key.fd,min(65536,allowance+1))
                        except BlockingIOError:continue
                        except BaseException as error:
                            if primary is None:primary=error
                            else:primary.add_note("final output drain: "+repr(error))
                            selected.unregister(key.fileobj);drain_incomplete=True;continue
                        if not chunk:
                            selected.unregister(key.fileobj)
                            if not any(other.data[0]==index for other in selected.get_map().values()):
                                results[index]["streams_eof_observed_monotonic"]=time.monotonic()
                            continue
                        kept=chunk[:allowance];results[index]["_raw"][name].extend(kept);used+=len(kept)
                        if len(chunk)>allowance:
                            results[index]["output_limit_exceeded"]=True
                            selected.unregister(key.fileobj);drain_incomplete=True
        except BaseException as error:
            drain_incomplete=True
            if primary is None:primary=error
            else:primary.add_note("final output drain: "+repr(error))
        now=time.monotonic()
        deadline_failure=bool(stop_reason and ("deadline" in stop_reason or "budget" in stop_reason or "retirement" in stop_reason)) or now>deadline
        for index,result in enumerate(results):
            if index in retired:continue
            if index<len(children):
                child=children[index];result["raw_returncode"]=child.returncode;result["child_reaped"]=child.returncode is not None
            result["timed_out"]=deadline_failure
            result["timeout_reason"]=stop_reason if deadline_failure else None
            result["batch_stop_reason"]=stop_reason
            result["output_capture_complete"]=not drain_incomplete
            result["sibling_failure_retirement"]=stop_reason=="kernel_exit" and result["raw_returncode"]==-signal.SIGKILL
            result["returncode"]=result["raw_returncode"] if not failure and not deadline_failure else None
            if stop_reason=="kernel_exit" and result["raw_returncode"] not in (None,0,-signal.SIGKILL):result["returncode"]=result["raw_returncode"]
            if result["started_monotonic"] is not None:result["elapsed_seconds"]=now-result["started_monotonic"]
            result["captured_output_bytes"]=sum(len(x) for x in result["_raw"].values())
            try:
                for name,value in result["_raw"].items():result[name]=bytes(value).decode("utf-8")
            except UnicodeDecodeError:
                result["output_decode_error"]=True;result["returncode"]=None
                for name,value in result["_raw"].items():result[name]=bytes(value).decode("utf-8","replace")
            del result["_raw"]
        try:_close_all([selected,*streams],primary)
        except BaseException as error:primary=error
    if primary is not None:raise primary
    require(used==sum(row["captured_output_bytes"] for row in results) and used<=output_budget,"shared output accounting differs")
    return results

def validate_dependencies(dependencies,count):
    require(type(dependencies) is list and len(dependencies)==count,"complete dependency inventory required")
    for index,deps in enumerate(dependencies):
        require(type(deps) is list and all(type(i) is int for i in deps),"dependency indices must be integers")
        require(deps==sorted(set(deps)) and all(0<=i<index for i in deps),"dependencies must be unique earlier units")
    return dependencies

def resource_declaration_dag(raw, model_sources, control_namespace):
    """Separate the explicit control and heap declarations, retaining all bytes."""
    require(type(control_namespace) is str and re.fullmatch(NAME, control_namespace),
            "an explicit control namespace is required")
    old = plan_case(raw, model_sources)
    def position(token):
        require(raw.count(token) == 1, "one original declaration marker is required")
        return raw.index(token)
    control = position(("namespace " + control_namespace + "\n").encode())
    heap = position(b"namespace HiaActualObservedHeap\n")
    bridge = position(b"theorem observed_same_run_complete_and_heap :")
    memory = position(b"namespace HiaActualMemoryEvents\n")
    require(control < heap < bridge < memory < len(raw), "original resource regions differ")
    cuts = [unit["stop"] for unit in old["units"][:-1]]
    control_cuts = [0] + ([cut for cut in cuts if cut < heap] if heap > 512*1024 else []) + [heap]
    heap_cuts = [heap] + ([cut for cut in cuts if heap < cut < bridge] if bridge-heap > 512*1024 else []) + [bridge]
    suffix_cuts = [memory] + ([cut for cut in cuts if memory < cut] if len(raw)-memory > 512*1024 else []) + [len(raw)]
    boundaries = control_cuts + heap_cuts[1:] + [memory] + suffix_cuts[1:]
    plan = plan_case(raw, model_sources, boundaries=boundaries)
    require(plan["queries"] == old["queries"] and plan["models"] == old["models"]
            and plan["source_sha256"] == old["source_sha256"], "original proof inventory changed")
    require(b"".join(raw[a:b] for a,b in zip(boundaries,boundaries[1:])) == raw,
            "original proof intervals are not complete")
    nc, nh = len(control_cuts)-1, len(heap_cuts)-1
    for unit in plan["units"][nc:nc+nh]:
        require(control_namespace not in _visible(unit["body"]).decode()
                and all(control_namespace not in text for _,directives in unit["before"]
                        for text in directives),
                "heap declaration region is not independent of control declarations")
    dependencies = [[index-1] if index else [] for index in range(nc)]
    dependencies += [[nc+index-1] if index else [] for index in range(nh)]
    bridge_index = nc+nh
    dependencies.append([nc-1,nc+nh-1])
    suffix_count = len(suffix_cuts)-1
    first_suffix = plan["units"][bridge_index+1]
    bridge_used = "observed_same_run_complete_and_heap" in _visible(first_suffix["body"]).decode()
    for index in range(suffix_count):
        if index == 0:
            dependencies.append([bridge_index] if suffix_count == 1 or bridge_used
                                else [nc-1,nc+nh-1])
        else:
            dependencies.append(sorted({bridge_index, bridge_index+index}))
    validate_dependencies(dependencies, len(plan["units"]))
    return boundaries, dependencies


def _sample_declaration_boundaries(raw, model_sources):
    """Keep complete declarations; theorem-led sample groups use smaller chunks."""
    whole = plan_case(raw, model_sources, boundaries=[0, len(raw)])
    visible = _visible(whole["units"][0]["body"])
    frames, cuts, previous, seen, offset, samples = [], [0], None, False, 0, 0
    target_bytes = 128 * 1024
    scopes, scope = [None], 0
    for line in visible.splitlines(keepends=True):
        text = line.decode().rstrip()
        opening = re.fullmatch(r"namespace (" + NAME + r")", text)
        ending = re.fullmatch(r"end(?: (" + NAME + r"))?", text)
        if opening:
            frames.append(opening.group(1)); scope += 1
        elif ending:
            require(frames and ending.group(1) in (None, frames[-1]),
                    "sample organization namespace differs")
            frames.pop(); scope += 1
        else:
            declaration = re.match(
                r"^(?:noncomputable )?(?:def|theorem|abbrev)\s+"
                r"([A-Za-z_][A-Za-z_0-9']*(?:\.[A-Za-z_][A-Za-z_0-9']*)*)(?=\s|[:({]|$)", text)
            if declaration:
                sample = re.match(r"sample_[0-9]+_", declaration.group(1).split(".")[-1])
                family = sample.group() if sample else None
                samples += int(sample is not None)
                key = (tuple(frames), family)
                if not seen:
                    scopes[0] = scope
                if not seen or key != previous:
                    target_bytes = (64 if text.startswith(("theorem ", "noncomputable theorem ")) else 128) * 1024
                if seen and (key != previous or offset - cuts[-1] >= target_bytes):
                    cuts.append(offset); scopes.append(scope)
                previous, seen = key, True
        offset += len(line)
    require(not frames, "sample organization has an unclosed namespace")
    if not samples:
        return None
    if len(cuts) > 64:
        # Alternating small helper/sample declarations need not force a
        # fallback to large original units. Coalesce only adjacent cuts in
        # one uninterrupted namespace scope; keep every declaration whole.
        merged, merged_scopes = [cuts[0]], [scopes[0]]
        for point, current_scope in zip(cuts[1:], scopes[1:]):
            if current_scope != merged_scopes[-1] or point - merged[-1] >= 64 * 1024:
                merged.append(point); merged_scopes.append(current_scope)
        cuts = merged
    if len(cuts) > 64:
        return None
    cuts.append(len(raw))
    plan_case(raw, model_sources, boundaries=cuts)
    return cuts


def _declaration_schedule_costs(plan, dependencies):
    """Prioritize a long dependent chain without changing its checked inputs."""
    validate_dependencies(dependencies, len(plan["units"]))
    following = [[] for _ in dependencies]
    for index, row in enumerate(dependencies):
        for dependency in row:
            following[dependency].append(index)
    costs = [0] * len(dependencies)
    for index in range(len(dependencies) - 1, -1, -1):
        costs[index] = max(1, len(plan["units"][index]["body"].strip())) + max(
            (costs[child] for child in following[index]), default=0)
    return costs


def _memory_witness_boundaries(raw, model_sources, boundaries, required_boundaries):
    """Keep complete occurrence witnesses together; retain the full original audit."""
    original = plan_case(raw, model_sources, boundaries=boundaries)
    visible = _visible(plan_case(raw, model_sources, boundaries=[0, len(raw)])["units"][0]["body"])
    opening, closing = b"namespace HiaActualMemoryEvents\n", b"end HiaActualMemoryEvents\n"
    if visible.count(opening) != 1 or visible.count(closing) != 1:
        return list(boundaries)
    start, stop = visible.index(opening), visible.index(closing)
    if start >= stop:
        return list(boundaries)
    action_matches = list(re.finditer(
        rb"(?m)^theorem sample_([0-9]+)_action_length_0 :", visible[start:stop]))
    samples = [int(match.group(1)) for match in action_matches]
    if samples != list(range(len(samples))) or len(samples) < 2:
        return list(boundaries)
    last_actions = start + action_matches[-1].start()
    sample = str(samples[-1]).encode()
    aggregate_marker = b"def sample_" + sample + b"_memory_prefix_0 :"
    if visible[start:stop].count(aggregate_marker) != 1:
        return list(boundaries)
    aggregate = visible.index(aggregate_marker, start, stop)
    occurrences = [match.start() for match in re.finditer(
        rb"(?m)^theorem sample_" + sample + rb"_events_at_[0-9]+ :", visible)
        if last_actions < match.start() < aggregate]
    if len(occurrences) < 3:
        return list(boundaries)
    # A byte-only cut between an event witness and its later anchored/value
    # declarations introduces an avoidable cross-unit dependency. Keep those
    # complete occurrence regions together, without assuming independence:
    # the original complete lexical dependency pass still follows this plan.
    cuts = {point for point in boundaries if not occurrences[0] < point < aggregate}
    cuts.update((last_actions, occurrences[0], occurrences[1], aggregate))
    current = occurrences[1]
    for point in occurrences[2:]:
        if point - current >= 64 * 1024:
            cuts.add(point)
            current = point
    cuts.update(point for point in required_boundaries if point in occurrences)
    cuts = sorted(cuts)
    if len(cuts) > 65:
        return list(boundaries)
    planned = plan_case(raw, model_sources, boundaries=cuts)
    require(planned["models"] == original["models"] and planned["queries"] == original["queries"]
            and planned["source_sha256"] == original["source_sha256"]
            and b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])) == raw,
            "memory witness organization changed the complete original proof")
    return cuts


def _initial_definition_boundaries(raw, model_sources, boundaries):
    """Separate a large initial table from its proofs without dropping either."""
    original = plan_case(raw, model_sources, boundaries=boundaries)
    if len(boundaries) >= 65:
        return list(boundaries)
    first = original["units"][0]
    visible = _visible(first["body"])
    if sum(len(line.strip()) for line in visible.splitlines()) < 32 * 1024:
        return list(boundaries)
    facts = _case_facts(raw, model_sources)
    allowed = set(facts["allowed"])
    run_start, selected, offset = None, None, first["start"]
    for line in visible.splitlines(keepends=True):
        text = line.decode().rstrip()
        if offset in allowed and text and not text[0].isspace():
            definition = re.match(r"^(?:noncomputable )?(?:def|abbrev)\s+", text)
            theorem = re.match(r"^(?:noncomputable )?theorem\s+", text)
            if definition:
                if run_start is None:
                    run_start = offset
            elif theorem:
                if (run_start is not None and offset - run_start >= 4 * 1024
                        and facts["contexts"][run_start] == facts["contexts"][offset]):
                    selected = offset
                    break
                run_start = None
            else:
                run_start = None
        offset += len(line)
    if selected is None:
        return list(boundaries)
    cuts = sorted(set(boundaries) | {selected})
    planned = plan_case(raw, model_sources, boundaries=cuts)
    require(planned["models"] == original["models"] and planned["queries"] == original["queries"]
            and planned["source_sha256"] == original["source_sha256"]
            and b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])) == raw,
            "initial table organization changed the complete original proof")
    return cuts


def refine_declaration_dag(raw, model_sources, boundaries, dependencies, *, unit_bytes=None):
    """Organize complete declarations; keep all original bytes and the final audit."""
    original = plan_case(raw, model_sources, boundaries=boundaries)
    validate_dependencies(dependencies, len(original["units"]))
    original_ancestors = []
    for row in dependencies:
        complete = set(row)
        for owner in row:
            complete.update(original_ancestors[owner])
        original_ancestors.append(complete)
    require(original_ancestors[-1] == set(range(len(original["units"]) - 1)),
            "original final axiom audit must retain every declaration unit")
    if unit_bytes is None:
        # Small cases keep their original organization. Large sample groups
        # split only at complete declarations; original contexts and reference
        # dependencies still govern every resulting unit.
        cuts = (_sample_declaration_boundaries(raw, model_sources)
                if len(raw) > 512 * 1024 else None)
        if cuts is None:
            cuts = list(boundaries)
        if len(raw) > 512 * 1024:
            cuts = _memory_witness_boundaries(raw, model_sources, cuts, boundaries)
        cuts = _initial_definition_boundaries(raw, model_sources, cuts)
    else:
        fine = plan_case(raw, model_sources, unit_bytes=unit_bytes)
        cuts = sorted(set(boundaries) | {unit["stop"] for unit in fine["units"]})
    if cuts == list(boundaries):
        return list(boundaries), [list(row) for row in dependencies]
    planned = plan_case(raw, model_sources, boundaries=cuts)
    require(planned["models"] == original["models"]
            and planned["queries"] == original["queries"]
            and planned["source_sha256"] == original["source_sha256"]
            and b"".join(raw[a:b] for a, b in zip(cuts, cuts[1:])) == raw,
            "refined declaration organization changed the complete original proof")
    visible = [_visible(unit["body"]).decode() for unit in planned["units"]]
    owners = {}
    # Only explicit named declarations participate. Models remain the exact
    # cold-compiled originals; no inferred constructor/instance name is omitted.
    declaration = re.compile(
        r"^(?:noncomputable )?(?:def|theorem|abbrev)\s+"
        r"([A-Za-z_][A-Za-z_0-9']*(?:\.[A-Za-z_][A-Za-z_0-9']*)*)(?=\s|[:({]|$)")
    namespace_owners = {}
    for index, text in enumerate(visible):
        frames = [name for name, _ in planned["units"][index]["before"] if name is not None]
        for line in text.splitlines():
            opening = re.fullmatch(r"namespace (" + NAME + r")", line.rstrip())
            ending = re.fullmatch(r"end(?: (" + NAME + r"))?", line.rstrip())
            if opening:
                frames.append(opening.group(1))
            elif ending:
                require(frames and ending.group(1) in (None, frames[-1]),
                        "namespace ownership scope differs")
                frames.pop()
            elif re.match(r"^(?:noncomputable )?(?:def|theorem|abbrev|structure|inductive|example)(?:\s|:)", line):
                match = declaration.match(line)
                require(match is not None,
                        "refined replay requires explicit named scalar declarations")
                owners.setdefault(match.group(1).split(".")[-1], set()).add(index)
                qualified = ".".join([*frames, match.group(1)]).split(".")
                for width in range(1, len(qualified)):
                    namespace_owners.setdefault(".".join(qualified[:width]), index)
        require(frames == [name for name, _ in planned["units"][index]["after"] if name is not None],
                "namespace ownership endpoint differs")
    graph, ancestors = [], []
    for index, (unit, text) in enumerate(zip(planned["units"], visible)):
        restored = "".join(line for _, directives in unit["before"] for line in directives)
        names = set(re.findall(r"[A-Za-z_][A-Za-z_0-9']*", text + restored))
        # Qualified and unqualified occurrences both retain their earlier
        # owners. Ambiguous short names conservatively retain every scope.
        direct = {owner for name in names for owner in owners.get(name, ()) if owner < index}
        # A restored open also requires its namespace to exist, even
        # when this unit does not name any constant from that namespace.
        opened = {name for line in (text + "\n" + restored).splitlines()
                  if re.fullmatch(r"open " + NAME + r"(?: " + NAME + r")*", line.rstrip())
                  for name in line.split()[1:]}
        direct.update(owner for namespace, owner in namespace_owners.items()
                      if owner < index and any(namespace == name or namespace.endswith("." + name)
                                               for name in opened))
        if index == len(planned["units"]) - 1:
            direct.update(range(index))
        complete = set(direct)
        for owner in direct:
            complete.update(ancestors[owner])
        reduced = set(direct)
        for owner in direct:
            reduced.difference_update(ancestors[owner])
        graph.append(sorted(reduced))
        ancestors.append(complete)
    validate_dependencies(graph, len(planned["units"]))
    require(ancestors[-1] == set(range(len(planned["units"]) - 1)),
            "refined final axiom audit must import every original declaration")
    return cuts, graph


class DagColdModules(ColdModules):
    def check_dag_case(self,source_path,*,boundaries=None,dependencies=None,case_started=None,expected_source=None,
                       declaration_plan=None,final_refusal=False):
        entered=time.monotonic()
        require(case_started is None or (type(case_started) in (int,float) and 0<case_started<=entered),
                "case origin must be a finite original monotonic observation")
        started=entered if case_started is None else case_started
        deadline=min(started+CASE_SECONDS,self.overall_deadline)
        require(self.report["status"]=="PASS","all fixed models must first pass a fresh cold build")
        self._unchanged()
        source_path=Path(source_path).resolve(strict=True);raw=source_path.read_bytes()
        require(expected_source is None or (type(expected_source) is bytes and raw==expected_source),
                "proof changed after dependency planning")
        plan=plan_case(raw,self.model_sources,boundaries=boundaries)
        required=tuple(model.name for model in self.models)
        require(len(plan["models"])==len(required) and {m["name"] for m in plan["models"]}==set(required),"complete original model inventory differs")
        require(type(final_refusal) is bool,"final refusal selection must be boolean")
        if declaration_plan is not None:
            require(boundaries is None and dependencies is None and callable(declaration_plan),
                    "one complete declaration planner is required")
            boundaries,dependencies=declaration_plan(raw,self.model_sources)
            organized=plan_case(raw,self.model_sources,boundaries=boundaries)
            require(organized["models"]==plan["models"] and organized["queries"]==plan["queries"]
                    and organized["source_sha256"]==plan["source_sha256"],
                    "declaration planning changed the complete original proof inventory")
            plan=organized
        validate_dependencies(dependencies,len(plan["units"]))
        final=len(plan["units"])-1
        ancestors=set(dependencies[final]);pending=list(ancestors)
        while pending:
            for dep in dependencies[pending.pop()]:
                if dep not in ancestors:ancestors.add(dep);pending.append(dep)
        require(ancestors==set(range(final)),"final original axiom audit must import every declaration unit")
        if final_refusal:
            require(final>0 and dependencies[final]==[final-1],
                    "final refusal must import only the complete prior prefix")
        case=self.directory/("case_"+str(self.case_index));self.case_index+=1;case.mkdir(mode=0o700)
        environment=self._environment([case,self.model_directory])
        result={"returncode":0,"timed_out":False,"output_limit_exceeded":False,"output_decode_error":False,
            "status":"STARTED","stdout":"","stderr":"","units":[],"kernel_threads":1,"max_live_children":2,
            "phase":source_path.stem,"whole_gate_seconds_remaining_at_start":max(0.0,self.overall_deadline-started),
            "source_sha256":plan["source_sha256"],"source_bytes":len(raw),"original_case_seconds":CASE_SECONDS,
            "required_models":list(required),"shared_deadline_monotonic":deadline,
            "all_original_bytes_accounted_for":True,"axiom_inventory":[q["name"] for q in plan["queries"]],
            "planned_declaration_units":len(plan["units"]),"source_admission_seconds":time.monotonic()-started,
            "audit_mode":"last_declaration_unit","dependency_inventory":dependencies,"declaration_dependency_organization":True}
        used=0;finished=set();issued=set();rows={};jobs=[]
        schedule_costs=_declaration_schedule_costs(plan,dependencies)
        def next_command():
            ready=[i for i in range(len(plan["units"]))
                   if i not in issued and all(d in finished for d in dependencies[i])]
            if not ready:return None
            index=min(ready,key=lambda i:(-schedule_costs[i],i))
            unit=plan["units"][index];name="HiaReplayUnit"+str(index)
            header="".join("import "+name+"\n" for name in required)+"".join("import HiaReplayUnit"+str(d)+"\n" for d in dependencies[index])
            payload=(header+_preamble(unit["before"])).encode()+unit["body"]+_closings(unit["after"]).encode()
            audit_line=payload.count(b"\n")+1 if index==final else None
            if index==final:payload+="".join(q["text"] for q in plan["queries"]).encode()
            require(len(payload)<=MAX_SOURCE,"rendered declaration unit exceeds original bound")
            source=case/(name+".lean");source.write_bytes(payload);target=source.with_suffix(".olean")
            jobs.append((index,source,target,payload,unit,audit_line));issued.add(index)
            return [str(self.executable),"-o",str(target),"-DElab.async=false","-j1",str(source)]
        def retain_process(ordinal,process):
            nonlocal used
            index,source,target,payload,unit,audit_line=jobs[ordinal]
            if index in rows:return
            used+=process["captured_output_bytes"]
            row={"name":"HiaReplayUnit"+str(index),"index":index,"dependencies":dependencies[index],"audit":False,
                "includes_axiom_audit":index==final,"axiom_audit_start_line":audit_line,
                "source_sha256":digest(payload),"source_bytes":len(payload),"process":process,
                "start":unit["start"],"stop":unit["stop"],"original_sha256":unit["original_sha256"],
                "before":unit["before"],"after":unit["after"]}
            rows[index]=row
            require(source.read_bytes()==payload and source_path.read_bytes()==raw,"proof source changed during replay")
            if process["returncode"]==0 and not process["timed_out"] and not process["output_limit_exceeded"] and not process["output_decode_error"] and process["child_reaped"]:
                require(target.is_file(),"checked declaration unit omitted its module")
                row["olean_sha256"]=_file_digest(target);self.compiled[str(target.relative_to(self.directory))]=row["olean_sha256"]
                finished.add(index)
        try:
            initial=[]
            for _ in range(2):
                command=next_command()
                if command is None:break
                initial.append(command)
            require(initial,"no ready declaration unit")
            processes=run_batch(initial,case,environment,deadline,MAX_OUTPUT,
                                refill=next_command,completed=retain_process)
            for ordinal,process in enumerate(processes):retain_process(ordinal,process)
            if len(finished)!=len(plan["units"]):
                result.update(returncode=None,status="FAILED",failure_kind="declaration_batch_failed")
                # A refusal is observable only after every positive unit has
                # completed. The final unit has one prefix import, preserving
                # the original source-line mapping and complete axiom audit.
                if final_refusal and finished==set(range(final)) and set(rows)==set(range(final+1)):
                    refusal=rows[final]["process"]
                    if (type(refusal["returncode"]) is int and refusal["returncode"]>0
                            and refusal.get("raw_returncode")==refusal["returncode"]
                            and refusal.get("batch_stop_reason")=="kernel_exit"
                            and refusal.get("output_capture_complete") is True
                            and refusal.get("sibling_failure_retirement") is False
                            and all(row["process"]["child_reaped"]
                                    and not row["process"]["timed_out"]
                                    and not row["process"]["output_limit_exceeded"]
                                    and not row["process"]["output_decode_error"] for row in rows.values())):
                        result.update(returncode=refusal["returncode"],failure_kind="kernel_exit",
                                      failed_unit=rows[final]["name"])
            result["units"]=[rows[i] for i in sorted(rows)]
            result["stdout"]="".join(row["process"]["stdout"] for row in result["units"])
            result["stderr"]="".join(row["process"]["stderr"] for row in result["units"])
            result["timed_out"]=any(row["process"]["timed_out"] for row in result["units"])
            result["output_limit_exceeded"]=any(row["process"]["output_limit_exceeded"] for row in result["units"])
            result["output_decode_error"]=any(row["process"]["output_decode_error"] for row in result["units"])
            integrity_started=time.monotonic();self._unchanged();result["final_integrity_seconds"]=time.monotonic()-integrity_started
            if len(finished)==len(plan["units"]) and result["returncode"]==0:
                _audit_original_axioms(result["stdout"]+result["stderr"],result["axiom_inventory"])
                result.update(axiom_audit_complete=True,status="PASS")
        except BaseException as error:
            result.update(returncode=None,status="FAILED",error={"type":type(error).__name__,"message":str(error)})
            raise
        finally:
            result["units"]=[rows[i] for i in sorted(rows)]
            result.update(elapsed_seconds=time.monotonic()-started,captured_output_bytes=used,model_regions=plan["models"],
                command=[row["process"]["command"] for row in result["units"]],
                kernel_seconds=sum(row["process"]["elapsed_seconds"] for row in result["units"]))
            if time.monotonic()>deadline:result.update(returncode=None,timed_out=True,status="FAILED",failure_kind="case_deadline")
            write_json(case/"process.json",result)
        return result

    def check_resource_case(self, source_path, *, control_namespace):
        started = time.monotonic()
        with _case_planning():
            raw = Path(source_path).read_bytes()
            boundaries, dependencies = resource_declaration_dag(raw, self.model_sources, control_namespace)
            boundaries, dependencies = refine_declaration_dag(raw, self.model_sources, boundaries, dependencies)
            return self.check_dag_case(source_path, boundaries=boundaries, dependencies=dependencies,
                                       case_started=started, expected_source=raw)
