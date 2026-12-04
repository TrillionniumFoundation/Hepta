def _native_call(output, label, argv, timeout, report):
    stdout_path, stderr_path = output / (label + ".stdout"), output / (label + ".stderr")
    trace = output / (label + ".exec.trace")
    command = ["/usr/bin/strace", "-D", "-f", "--seccomp-bpf", "-qq",
               "-e", "trace=execve,execveat", "-o", str(trace), "--", *map(str, argv)]
    row = {"label": label, "argv": list(map(str, argv)), "timeout_seconds": timeout,
           "native_descendants_only": False}
    report["calls"].append(row)
    _save(output / "build.json", report)
    started = time.monotonic_ns()
    child = None
    try:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"}, start_new_session=True)
            row["pid"] = child.pid
            _save(output / "build.json", report)
            try:
                child.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                row["timed_out"] = True
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
                raise
        stdout_raw, stderr_raw = stdout_path.read_bytes(), stderr_path.read_bytes()
        _require(child.returncode == 0 and stderr_raw == b"",
                 "native product construction failed: " + label)
        text = trace.read_text()
        execs = [line for line in text.splitlines() if re.search(r"(?:^|\s)execve\(", line)]
        _require(len(execs) == 1 and str(argv[0]) in execs[0]
                 and all("execveat(" not in line or "AT_EMPTY_PATH" in line
                         or "<unfinished ...>" in line for line in text.splitlines()),
                 "native product construction used an unexpected descendant")
        row.update(native_descendants_only=True, execve=1, execveat=text.count("execveat("),
                   trace=_pin(trace.read_bytes()))
        return stdout_raw
    finally:
        row.update(returncode=None if child is None else child.returncode,
                   terminal=child is not None and child.returncode is not None,
                   elapsed_ns=time.monotonic_ns() - started)
        for key, path in (("stdout", stdout_path), ("stderr", stderr_path)):
            if path.exists():
                row[key] = _content_pin(fingerprint(path))
        _save(output / "build.json", report)
