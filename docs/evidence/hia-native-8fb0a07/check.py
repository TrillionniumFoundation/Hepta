"""Check the published 8fb0a07 M3 observation and cross-run object identity."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
HEAD = "8fb0a07b4b2bb60824265679fbc830483d19a9db"
DRIVER = HERE.parent / "hia-native-f94386a/check.py"


def verify():
    current = HERE / "m3.json"
    raw = current.read_bytes()
    if sha256(raw).hexdigest() != "9223ea65fa8a82c81a9ad0091164724e0cd1d22ee410eaadd54efb7f9d1df8a4":
        raise ValueError("M3 projection drift")
    runpy.run_path(str(DRIVER))["check_chain"](current, HEAD)
    old = json.loads((HERE.parent / "hia-native-0833b58/m3.json").read_bytes())
    new = json.loads(raw)
    if old["private_chain_sha256"] == new["private_chain_sha256"] or any(
        a["compiler"] != b["compiler"] or a["worker_calls"] != b["worker_calls"]
        for a, b in zip(old["steps"][-3:], new["steps"][-3:], strict=True)
    ):
        raise ValueError("replay or compiler drift")


if __name__ == "__main__":
    verify()
    print("8fb0a07 M3 installation and three Worker observations agree with 0833b58.")
