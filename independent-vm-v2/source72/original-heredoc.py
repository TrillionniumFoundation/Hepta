import hashlib, pathlib, subprocess, sys
root = pathlib.Path(sys.argv[1])
report = root / "report.json"
raw = report.read_bytes()
command = [sys.executable, "-I", "-B", "tools/read_hia_service_bootstrap.py",
           "--evidence", str(root), "--report-bytes", str(len(raw)),
           "--report-sha256", hashlib.sha256(raw).hexdigest(),
           "--output", str(root / "independent-readback.json")]
subprocess.run(command, check=True)
if report.read_bytes() != raw:
    raise ValueError("bootstrap producer report changed during independent readback")
